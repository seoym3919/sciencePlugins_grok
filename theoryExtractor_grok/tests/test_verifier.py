"""Tests for scripts/roundtrip_verifier.py: comparing two functions must be real, and a wrong refactoring must
make the CLI exit non-zero.

Run (from the plugin root):  python3 -B -m unittest discover -s tests -v

Exit codes under test: 0 = compared and equivalent, 1 = compared and different (or a function failed),
2 = nothing was compared (missing or invalid arguments). Test functions are simple closed-form expressions whose
equivalence or difference is known by construction; the tolerance (1e-12) is the plugin default and is never
loosened by a test to make it pass.
"""

import contextlib
import io
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFIER = ROOT / "scripts" / "roundtrip_verifier.py"
sys.path.insert(0, str(ROOT / "scripts"))

import roundtrip_verifier as rv  # noqa: E402
import verification_evidence as ve  # noqa: E402


def tolerance_at(rtol):
    lim = ve.limits("float64", rtol=rtol)
    return {"rtol": lim["rtol"], "atol": lim["atol"], "max_ulp": lim["max_ulp"]}


def write_approval(directory: Path, rtol: float, reason: str):
    log = directory / ".verification" / "log.jsonl"
    records, _problems = ve.read_log(log)
    previous = next(r for r in reversed(records) if r.get("exit_status") != 3 and r.get("passed") is False)
    payload = {"schema": ve.APPROVAL_SCHEMA, "approvals": [{
        "key": previous["key"], "prev": previous["_line"], "old_tolerance": previous["tolerance"],
        "new_tolerance": tolerance_at(rtol), "reason": reason}]}
    (log.parent / "tolerance-approvals.json").write_text(json.dumps(payload))

LEGACY = "def f(x, y):\n    return [2.0 * x + y, x * y]\n"
SAME = "def f(x, y):\n    return [y + x + x, y * x]\n"                  # algebraically equal, different rounding order
WRONG = "def f(x, y):\n    return [2.0 * x + y + 1e-6, x * y]\n"         # off by 1e-6 by construction
NAN = "def f(x, y):\n    return [float('nan'), x * y]\n"
RAISES = "def f(x, y):\n    raise RuntimeError('boom')\n"
SHORT = "def f(x, y):\n    return [2.0 * x + y]\n"
NOTHING = "def f(x, y):\n    return []\n"


class RoundtripCli(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.inputs = self.dir / "inputs.json"
        self.inputs.write_text(json.dumps([[0.5, 1.5], [2.0, -3.0], [10.0, 0.25], [-1.0, 4.0]]))

    def tearDown(self):
        self._tmp.cleanup()

    def target(self, name, source):
        path = self.dir / (name + ".py")
        path.write_text(source)
        return "%s:f" % path

    def cli(self, *args):
        env = dict(os.environ, VERIFICATION_EVIDENCE_DIR=str(self.dir / ".verification"))   # never write into the repo
        return subprocess.run([sys.executable, str(VERIFIER), *args], capture_output=True, text=True, env=env)

    def run_pair(self, refactored_source, *extra, legacy_source=LEGACY):
        return self.cli("--legacy", self.target("legacy", legacy_source),
                        "--refactored", self.target("refactored", refactored_source), *extra)

    def test_equivalent_functions_pass(self):
        self.assertEqual(self.run_pair(SAME, "--inputs", str(self.inputs)).returncode, 0)

    def test_wrong_refactoring_fails(self):
        """The bug this guards against: the CLI used to load both functions and exit 0 without comparing them."""
        done = self.run_pair(WRONG, "--inputs", str(self.inputs))
        self.assertEqual(done.returncode, 1)
        self.assertIn("FAILED", done.stdout)

    def test_random_sampling_detects_wrong_and_accepts_same(self):
        self.assertEqual(self.run_pair(SAME, "--random=-5:5,0.1:3").returncode, 0)
        self.assertEqual(self.run_pair(WRONG, "--random=-5:5,0.1:3").returncode, 1)

    def test_random_sampling_is_reproducible_and_seed_dependent(self):
        a, b, c = (self.dir / n for n in ("a.json", "b.json", "c.json"))
        self.run_pair(WRONG, "--random=-5:5,0.1:3", "--seed", "7", "--json", str(a))
        self.run_pair(WRONG, "--random=-5:5,0.1:3", "--seed", "7", "--json", str(b))
        self.run_pair(WRONG, "--random=-5:5,0.1:3", "--seed", "8", "--json", str(c))
        ra, rb, rc = (json.loads(p.read_text()) for p in (a, b, c))
        self.assertEqual(ra["inputs_sha256"], rb["inputs_sha256"])
        self.assertEqual(ra["norms"], rb["norms"])
        self.assertNotEqual(ra["inputs_sha256"], rc["inputs_sha256"])
        self.assertEqual(ra["probes_sha256"], rb["probes_sha256"])
        self.assertEqual(ra["probes_sha256"], rc["probes_sha256"])
        self.assertEqual(len(ra["probes_sha256"]), 64)

    def test_function_that_raises_fails_with_reason(self):
        done = self.run_pair(RAISES, "--inputs", str(self.inputs))
        self.assertEqual(done.returncode, 1)
        self.assertIn("RuntimeError: boom", done.stdout)
        self.assertNotIn("Traceback", done.stderr)

    def test_nan_output_fails(self):
        done = self.run_pair(NAN, "--inputs", str(self.inputs))
        self.assertEqual(done.returncode, 1)
        self.assertIn("non-finite", done.stdout)

    def test_output_length_difference_fails(self):
        self.assertEqual(self.run_pair(SHORT, "--inputs", str(self.inputs)).returncode, 1)

    def test_a_function_that_changes_between_calls_is_not_reproducible(self):
        flicker = "def f(x, y):\n    f.n = getattr(f, 'n', 0) + 1\n    return [2.0 * x + y + (0.0 if f.n % 2 else 1.0)]\n"
        done = self.run_pair(flicker, "--inputs", str(self.inputs), "--no-evidence")
        self.assertEqual(done.returncode, 1)
        self.assertIn("not reproducible", done.stdout)

    def test_functions_returning_nothing_fail(self):
        done = self.run_pair(NOTHING, "--inputs", str(self.inputs), legacy_source=NOTHING)
        self.assertEqual(done.returncode, 1)
        self.assertIn("nothing was compared", done.stdout)

    def test_no_inputs_given_exits_two(self):
        done = self.run_pair(SAME)
        self.assertEqual(done.returncode, 2)
        self.assertIn("nothing was compared", done.stderr)

    def test_random_range_starting_with_minus_needs_the_equals_form(self):
        """argparse reads a bare '-5:5,...' as an option; the help text and docs say to use --random=-5:5,..."""
        self.assertEqual(self.run_pair(SAME, "--random=-5:5,0.1:3").returncode, 0)
        self.assertEqual(self.run_pair(SAME, "--random", "-5:5,0.1:3").returncode, 2)

    def test_both_input_modes_given_exits_two(self):
        self.assertEqual(self.run_pair(SAME, "--inputs", str(self.inputs), "--random", "0:1,0:1").returncode, 2)

    def test_bad_arguments_exit_two_without_traceback(self):
        legacy = self.target("legacy", LEGACY)
        good = self.target("good", SAME)
        empty = self.dir / "empty.json"
        empty.write_text("[]")
        garbage = self.dir / "garbage.json"
        garbage.write_text("{not json")
        strings = self.dir / "strings.json"
        strings.write_text('["a"]')
        cases = [
            [],                                                                     # no targets at all
            ["--legacy", legacy],                                                   # refactored missing
            ["--legacy", legacy, "--refactored", good, "--inputs", str(empty)],     # empty trial list
            ["--legacy", legacy, "--refactored", good, "--inputs", str(garbage)],
            ["--legacy", legacy, "--refactored", good, "--inputs", str(strings)],
            ["--legacy", legacy, "--refactored", good, "--inputs", str(self.dir / "missing.json")],
            ["--legacy", legacy, "--refactored", good, "--random", "3:1"],          # lo >= hi
            ["--legacy", legacy, "--refactored", good, "--random", "a:b"],
            ["--legacy", legacy, "--refactored", good, "--random", "0:1,0:1", "--trials", "0"],
            ["--legacy", legacy, "--refactored", good, "--random", "0:1,0:1", "--tol", "0"],
            ["--legacy", str(self.dir / "nope.py") + ":f", "--refactored", good, "--random", "0:1,0:1"],
            ["--legacy", legacy, "--refactored", legacy.replace(":f", ":missing"), "--random", "0:1,0:1"],
            ["--legacy", "nocolon", "--refactored", good, "--random", "0:1,0:1"],
        ]
        for args in cases:
            done = self.cli(*args)
            self.assertEqual(done.returncode, 2, args)
            self.assertNotIn("Traceback", done.stderr, args)

    def test_target_file_that_crashes_on_import_exits_two(self):
        bad = self.target("crash", "raise SystemError('at import')\ndef f(x, y):\n    return 1.0\n")
        done = self.cli("--legacy", bad, "--refactored", bad, "--random", "0:1,0:1")
        self.assertEqual(done.returncode, 2)

    def test_a_same_sized_edit_with_the_same_mtime_runs_the_new_code(self):
        """Regression: a cached .pyc is validated by mtime (seconds) and size, so the OLD function used to run."""
        same = "def f(x, y):\n    return [2.0 * x + y, x * y]\n"
        other = "def f(x, y):\n    return [2.0 * x + y, x * y +9]\n"
        same = same.replace("x * y]", "x * y +0]")                               # same length as `other`
        self.assertEqual(len(same), len(other))
        legacy = self.target("legacy", LEGACY)
        refactored_path = self.dir / "refactored.py"
        refactored_path.write_text(same)
        args = ("--legacy", legacy, "--refactored", "%s:f" % refactored_path, "--inputs", str(self.inputs), "--no-evidence")
        self.assertEqual(self.cli(*args).returncode, 0)
        stamp = refactored_path.stat()
        refactored_path.write_text(other)
        os.utime(refactored_path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertEqual(self.cli(*args).returncode, 1)

    def test_two_files_do_not_shadow_each_other(self):
        """Both targets used to be loaded under one module name, so a second file could replace the first."""
        done = self.run_pair(WRONG, "--inputs", str(self.inputs))
        self.assertEqual(done.returncode, 1)            # if the second file replaced the first, both would match

    def test_report_and_json_are_written_with_the_verdict(self):
        report, record = self.dir / "r.md", self.dir / "r.json"
        self.run_pair(WRONG, "--inputs", str(self.inputs), "--report", str(report), "--json", str(record))
        self.assertIn("FAILED", report.read_text())
        data = json.loads(record.read_text())
        self.assertIs(data["passed"], False)
        self.assertEqual(data["num_trials"], 4)
        self.assertEqual(len(data["inputs_sha256"]), 64)

    def test_tolerance_option_is_honoured_both_ways(self):
        self.assertEqual(self.run_pair(WRONG, "--inputs", str(self.inputs), "--no-evidence").returncode, 1)
        self.assertEqual(self.run_pair(WRONG, "--inputs", str(self.inputs), "--tol", "1e-3", "--no-evidence").returncode, 0)

    def test_local_error_not_hidden_by_rms(self):
        n = 1_000_000
        good = lambda x: [1.0] * n
        bad = lambda x: [1.0] * (n - 1) + [1.0 + 5e-10]
        result = rv.verify_equivalence(good, bad, [[0.0]])
        self.assertLessEqual(result["norms"]["rel_l2"], 1e-12)
        self.assertFalse(result["passed"])             # rel Linf = 5e-10

    def test_no_inputs_is_an_explicit_failure(self):
        result = rv.verify_equivalence(lambda x: x, lambda x: x, [])
        self.assertFalse(result["passed"])
        self.assertIn("No test inputs", result["error"])

    def test_two_target_files_keep_separate_module_identities(self):
        """Loading both files under one module name makes the first file's late lookups (typing.get_type_hints,
        dataclasses) resolve in the second file, which breaks code that is in fact equivalent."""
        legacy = ("from __future__ import annotations\nimport typing\nfrom dataclasses import dataclass\n"
                  "class Unit:\n    pass\n@dataclass\nclass P:\n    x: Unit\n"
                  "def f(x, y):\n    typing.get_type_hints(P)\n    return [x + y]\n")
        refactored = "def f(x, y):\n    return [x + y]\n"
        done = self.run_pair(refactored, "--inputs", str(self.inputs), legacy_source=legacy)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_self_test_fails_when_a_negative_control_is_accepted(self):
        original, argv = rv.self_test_controls, sys.argv
        rv.self_test_controls = lambda: {"pretend": {"passed": True}}
        sys.argv = ["roundtrip_verifier.py", "--self-test"]
        try:
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as caught:
                rv.main()
        finally:
            rv.self_test_controls, sys.argv = original, argv
        self.assertEqual(caught.exception.code, 1)

    def test_self_test_passes_and_its_controls_reject(self):
        done = self.cli("--self-test")
        self.assertEqual(done.returncode, 0)
        self.assertIn("does NOT verify your code", done.stdout)
        for label, outcome in rv.self_test_controls().items():
            self.assertFalse(outcome["passed"], label)


class EvidenceCli(unittest.TestCase):
    """Every comparison is appended to the evidence log; a tolerance loosened after a failure on unchanged files is withheld."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.legacy, self.refactored, self.inputs = (self.dir / n for n in ("legacy.py", "refactored.py", "inputs.json"))
        self.legacy.write_text(LEGACY)
        self.refactored.write_text(WRONG)                                   # off by 1e-6: fails at 1e-12, passes at 1e-3
        self.inputs.write_text(json.dumps([[0.5, 1.5], [2.0, -3.0], [10.0, 0.25]]))

    def tearDown(self):
        self._tmp.cleanup()

    def cli(self, *extra):
        env = dict(os.environ, VERIFICATION_EVIDENCE_DIR=str(self.dir / ".verification"))
        return subprocess.run([sys.executable, str(VERIFIER), "--legacy", "%s:f" % self.legacy,
                               "--refactored", "%s:f" % self.refactored, "--inputs", str(self.inputs), *extra],
                              capture_output=True, text=True, env=env)

    def records(self):
        return [json.loads(line) for line in (self.dir / ".verification" / "log.jsonl").read_text().splitlines()]

    def test_a_run_is_recorded_with_the_hashes_of_both_functions_and_the_inputs(self):
        self.assertEqual(self.cli("--tol", "1e-3").returncode, 0)
        (record,) = self.records()
        self.assertEqual((record["tool"], record["plugin"], record["kind"]), ("roundtrip_verifier", "theoryextractor", "roundtrip"))
        self.assertEqual((record["passed"], record["exit_status"], record["tolerance"]), (True, 0, tolerance_at(1e-3)))
        expected = {n: hashlib.sha256((self.dir / n).read_bytes()).hexdigest() for n in ("legacy.py", "refactored.py", "inputs.json")}
        self.assertEqual({s["path"]: s["sha256"] for s in record["subjects"]}, expected)
        self.assertEqual((record["detail"]["trials"], len(record["detail"]["inputs_sha256"])), (3, 64))

    def test_a_failure_is_recorded_as_one(self):
        self.assertEqual(self.cli().returncode, 1)
        self.assertEqual((self.records()[0]["passed"], self.records()[0]["exit_status"]), (False, 1))

    def test_loosening_after_a_failure_on_unchanged_files_is_withheld(self):
        self.assertEqual(self.cli().returncode, 1)
        done = self.cli("--tol", "1e-3")
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn("verdict withheld", done.stderr)
        self.assertIn("Verdict withheld", done.stdout)
        self.assertIn("withheld", self.records()[-1]["flags"])

    def test_rerunning_a_withheld_command_stays_withheld(self):
        """Regression: the withheld run was logged with passed=true, so repeating the command used to return 0."""
        self.assertEqual(self.cli().returncode, 1)
        for _ in range(3):
            self.assertEqual(self.cli("--tol", "1e-3").returncode, 3)

    def test_a_throwaway_extra_subject_cannot_release_it(self):
        """Regression: a changing file named with --subject used to make the files look changed."""
        self.assertEqual(self.cli().returncode, 1)
        throwaway = Path(tempfile.mkdtemp()) / "noise.txt"
        throwaway.write_text(str(os.getpid()))
        self.assertEqual(self.cli("--tol", "1e-3", "--subject", str(throwaway)).returncode, 3)

    def test_a_sentence_does_not_release_a_loosened_tolerance(self):
        self.cli()
        done = self.cli("--tol", "1e-3", "--justify", "legacy code is single precision")
        self.assertEqual(done.returncode, 3)
        self.assertIn("justify_not_an_approval", self.records()[-1]["flags"])

    def test_a_matching_approval_releases_it_and_is_recorded(self):
        self.cli()
        reason = "approved relaxation: legacy code is single precision"
        write_approval(self.dir, 1e-3, reason)
        self.assertEqual(self.cli("--tol", "1e-3").returncode, 0)
        self.assertEqual(self.records()[-1]["justification"], reason)

    def test_editing_the_refactored_function_is_a_fix_not_a_workaround(self):
        self.cli()
        self.refactored.write_text(WRONG.replace("1e-6", "2e-6"))
        done = self.cli("--tol", "1e-3")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("subjects_changed", self.records()[-1]["flags"])

    def test_a_different_function_pair_is_a_different_check(self):
        """Two functions in the same files must not share one history."""
        self.legacy.write_text(LEGACY + "def g(x, y):\n    return [2.0 * x + y, x * y]\n")
        self.refactored.write_text(WRONG + "def g(x, y):\n    return [2.0 * x + y + 1e-6, x * y]\n")
        self.cli()                                                            # f vs f fails at 1e-12
        env = dict(os.environ, VERIFICATION_EVIDENCE_DIR=str(self.dir / ".verification"))
        done = subprocess.run([sys.executable, str(VERIFIER), "--legacy", "%s:g" % self.legacy,
                               "--refactored", "%s:g" % self.refactored, "--inputs", str(self.inputs), "--tol", "1e-3"],
                              capture_output=True, text=True, env=env)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertNotIn("tolerance_loosened_after_failure", self.records()[-1]["flags"])

    def test_changing_only_the_inputs_file_counts_as_a_change(self):
        self.cli()
        self.inputs.write_text(json.dumps([[0.5, 1.5], [2.0, -3.0]]))
        self.assertEqual(self.cli("--tol", "1e-3").returncode, 0)

    def test_no_evidence_and_unwritable_evidence(self):
        self.assertEqual(self.cli("--tol", "1e-3", "--no-evidence").returncode, 0)
        self.assertFalse((self.dir / ".verification").exists())
        (self.dir / ".verification").write_text("a file where the directory should be\n")
        passed = self.cli("--tol", "1e-3")
        self.assertEqual(passed.returncode, 2)                                # a pass without evidence is not a pass
        self.assertIn("evidence NOT recorded", passed.stderr)
        self.assertEqual(self.cli().returncode, 1)                            # a failure stays a failure

    def test_the_self_test_records_nothing(self):
        env = dict(os.environ, VERIFICATION_EVIDENCE_DIR=str(self.dir / ".verification"))
        subprocess.run([sys.executable, str(VERIFIER), "--self-test"], capture_output=True, env=env)
        self.assertFalse((self.dir / ".verification").exists())


if __name__ == "__main__":
    unittest.main()
