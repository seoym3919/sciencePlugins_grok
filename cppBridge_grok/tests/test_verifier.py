"""Tests for scripts/cpp_python_verifier.py: a wrong translation must make the CLI exit non-zero.

Run (from the plugin root):  python3 -B -m unittest discover -s tests -v

Exit codes under test: 0 = compared and equal within tolerance, 1 = compared and failed, 2 = nothing compared
(missing arguments or unreadable files). Reference arrays are generated here with fixed values; the tolerance
(1e-12) is the plugin's documented default and is never loosened by a test to make it pass.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
VERIFIER = ROOT / "scripts" / "cpp_python_verifier.py"
sys.path.insert(0, str(ROOT / "scripts"))
import verification_evidence as ve  # noqa: E402


def bind_sources(directory: Path):
    names = ("ref_source.c", "test_source.py", "inputs.deck")
    for name in names:
        path = directory / name
        if not path.exists():
            path.write_text(name + "\n")
    return ["--ref-source", str(directory / "ref_source.c"), "--test-source", str(directory / "test_source.py"),
            "--inputs", str(directory / "inputs.deck")]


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
    path = log.parent / "tolerance-approvals.json"
    path.write_text(json.dumps(payload))
    return path


class VerifierCli(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.ref = np.sin(np.linspace(0.0, 2.0 * np.pi, 1000))

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, ref, test, *extra, suffix=".npy"):
        ref_path, test_path = self.dir / ("ref" + suffix), self.dir / ("test" + suffix)
        for path, data in ((ref_path, ref), (test_path, test)):
            if suffix == ".npy":
                np.save(path, data)
            else:
                np.savetxt(path, data, fmt="%.17e")
        env = dict(os.environ, VERIFICATION_EVIDENCE_DIR=str(self.dir / ".verification"))   # never write into the repo
        return subprocess.run([sys.executable, str(VERIFIER), "--ref", str(ref_path), "--test", str(test_path),
                               *bind_sources(self.dir), *extra],
                              capture_output=True, text=True, env=env)

    def test_identical_passes(self):
        self.assertEqual(self.run_cli(self.ref, self.ref.copy()).returncode, 0)

    def test_rounding_noise_passes(self):
        noisy = self.ref * (1.0 + 1e-14)
        self.assertEqual(self.run_cli(self.ref, noisy).returncode, 0)

    def test_wrong_translation_fails(self):
        done = self.run_cli(self.ref, self.ref + 1e-3)
        self.assertEqual(done.returncode, 1)
        self.assertIn("FAILED", done.stdout)

    def test_shape_mismatch_fails(self):
        done = self.run_cli(self.ref, self.ref[:-1])
        self.assertEqual(done.returncode, 1)
        self.assertIn("Shape mismatch", done.stdout)

    def test_nan_and_inf_fail(self):
        for bad in (np.nan, np.inf, -np.inf):
            test = self.ref.copy()
            test[3] = bad
            done = self.run_cli(self.ref, test)
            self.assertEqual(done.returncode, 1, bad)
            self.assertIn("Non-finite", done.stdout)             # an explicit reason, not an accident of NaN comparisons
        both = self.run_cli(np.full(10, np.nan), np.full(10, np.nan))   # NaN == NaN is not agreement
        self.assertEqual(both.returncode, 1)
        self.assertIn("Non-finite", both.stdout)

    def test_empty_fails(self):
        done = self.run_cli(np.array([]), np.array([]))
        self.assertEqual(done.returncode, 1)
        self.assertIn("Empty arrays", done.stdout)
        self.assertNotIn("Traceback", done.stderr)

    def test_local_error_is_not_hidden_by_rms(self):
        """One element off by 5e-10 in a million ones: Rel L2 = 5e-13 would pass, Rel Linf = 5e-10 must fail."""
        ref = np.ones(1_000_000)
        test = ref.copy()
        test[17] += 5e-10
        self.assertEqual(self.run_cli(ref, test).returncode, 1)

    def test_zero_reference_must_match_at_the_default_atol(self):
        """atol defaults to 0, so a near-zero reference no longer absorbs 1e-13 through an absolute fallback."""
        zeros = np.zeros(100)
        self.assertEqual(self.run_cli(zeros, zeros).returncode, 0)
        self.assertEqual(self.run_cli(zeros, zeros + 1e-13).returncode, 1)

    def test_negative_zero_fails_even_though_the_values_compare_equal(self):
        done = self.run_cli(np.zeros(4), np.full(4, -0.0))
        self.assertEqual(done.returncode, 1)
        self.assertIn("FAILED", done.stdout)

    def test_same_logical_values_pass_in_either_memory_order(self):
        matrix = np.array([[0.0, 1000.0, 2000.0], [1.0, 1001.0, 2001.0]])
        self.assertEqual(self.run_cli(np.array(matrix, order="C"), np.array(matrix, order="F")).returncode, 0)
        flat_c = np.array([0.0, 1000.0, 2000.0, 1.0, 1001.0, 2001.0])
        flat_f = np.array([0.0, 1.0, 1000.0, 1001.0, 2000.0, 2001.0])
        self.assertEqual(self.run_cli(flat_c, flat_f).returncode, 1)

    def test_a_numeric_pass_without_bound_sources_is_not_accepted(self):
        ref, test = self.dir / "ref.npy", self.dir / "test.npy"
        np.save(ref, self.ref)
        np.save(test, self.ref.copy())
        env = dict(os.environ, VERIFICATION_EVIDENCE_DIR=str(self.dir / ".verification"))
        done = subprocess.run([sys.executable, str(VERIFIER), "--ref", str(ref), "--test", str(test)],
                              capture_output=True, text=True, env=env)
        self.assertEqual(done.returncode, 2)
        self.assertIn("Nothing was accepted", done.stderr)
        self.assertFalse((self.dir / ".verification" / "log.jsonl").exists())

    def test_tolerance_option_is_honoured_both_ways(self):
        """A flat +1e-9 on an O(1) reference is inside rtol 1e-6 and outside the default 1e-12.
        The sine fixture includes exact zeros, where atol 0 rejects any absolute noise."""
        ref = np.linspace(1.0, 2.0, 1000)
        test = ref + 1e-9
        self.assertEqual(self.run_cli(ref, test, "--no-evidence").returncode, 1)
        self.assertEqual(self.run_cli(ref, test, "--tol", "1e-6", "--no-evidence").returncode, 0)

    def test_text_files_work(self):
        self.assertEqual(self.run_cli(self.ref, self.ref.copy(), suffix=".txt").returncode, 0)
        self.assertEqual(self.run_cli(self.ref, self.ref + 1e-3, suffix=".txt").returncode, 1)

    def test_report_is_written_and_says_failed(self):
        report = self.dir / "report.md"
        self.run_cli(self.ref, self.ref + 1e-3, "--report", str(report))
        self.assertIn("FAILED", report.read_text())

    def test_usage_and_unreadable_input_exit_two_without_traceback(self):
        none = subprocess.run([sys.executable, str(VERIFIER)], capture_output=True, text=True)
        half = subprocess.run([sys.executable, str(VERIFIER), "--ref", "x.npy"], capture_output=True, text=True)
        missing = subprocess.run([sys.executable, str(VERIFIER), "--ref", str(self.dir / "no.npy"),
                                  "--test", str(self.dir / "no2.npy")], capture_output=True, text=True)
        for done in (none, half, missing):
            self.assertEqual(done.returncode, 2)
            self.assertNotIn("Traceback", done.stderr)

    def test_self_test_passes(self):
        self.assertEqual(subprocess.run([sys.executable, str(VERIFIER), "--self-test"], capture_output=True).returncode, 0)


class EvidenceCli(unittest.TestCase):
    """Every comparison is appended to the evidence log; a tolerance loosened after a failure on unchanged files is withheld."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.ref = np.linspace(1.0, 2.0, 200)                               # bounded away from zero
        np.save(self.dir / "ref.npy", self.ref)
        np.save(self.dir / "test.npy", self.ref + 1e-9)                    # fails at 1e-12, passes at 1e-6

    def tearDown(self):
        self._tmp.cleanup()

    def cli(self, *extra):
        env = dict(os.environ, VERIFICATION_EVIDENCE_DIR=str(self.dir / ".verification"))
        return subprocess.run([sys.executable, str(VERIFIER), "--ref", str(self.dir / "ref.npy"),
                               "--test", str(self.dir / "test.npy"), *bind_sources(self.dir), *extra],
                              capture_output=True, text=True, env=env)

    def records(self):
        return [json.loads(line) for line in (self.dir / ".verification" / "log.jsonl").read_text().splitlines()]

    def test_a_run_is_recorded_with_the_hashes_of_both_files(self):
        self.assertEqual(self.cli("--tol", "1e-6").returncode, 0)
        (record,) = self.records()
        self.assertEqual((record["tool"], record["plugin"], record["kind"]), ("cpp_python_verifier", "cppbridge", "compare"))
        self.assertEqual((record["passed"], record["exit_status"], record["tolerance"]), (True, 0, tolerance_at(1e-6)))
        names = ("ref.npy", "test.npy", "ref_source.c", "test_source.py", "inputs.deck")
        expected = {name: hashlib.sha256((self.dir / name).read_bytes()).hexdigest() for name in names}
        self.assertEqual({s["path"]: s["sha256"] for s in record["subjects"]}, expected)

    def test_a_failure_is_recorded_as_one(self):
        self.assertEqual(self.cli().returncode, 1)
        self.assertEqual((self.records()[0]["passed"], self.records()[0]["exit_status"]), (False, 1))

    def test_loosening_after_a_failure_on_unchanged_files_is_withheld(self):
        self.assertEqual(self.cli().returncode, 1)
        done = self.cli("--tol", "1e-6")
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn("verdict withheld", done.stderr)
        self.assertIn("Verdict withheld", done.stdout)
        self.assertIn("withheld", self.records()[-1]["flags"])

    def test_rerunning_a_withheld_command_stays_withheld(self):
        """Regression: the withheld run was logged with passed=true, so repeating the command used to return 0."""
        self.assertEqual(self.cli().returncode, 1)
        for _ in range(3):
            self.assertEqual(self.cli("--tol", "1e-6").returncode, 3)

    def test_a_throwaway_extra_subject_cannot_release_it(self):
        """Regression: a changing file named with --subject used to make the files look changed."""
        self.assertEqual(self.cli().returncode, 1)
        throwaway = Path(tempfile.mkdtemp()) / "noise.txt"
        throwaway.write_text(str(os.getpid()))
        self.assertEqual(self.cli("--tol", "1e-6", "--subject", str(throwaway)).returncode, 3)

    def test_a_sentence_does_not_release_a_loosened_tolerance(self):
        self.cli()
        done = self.cli("--tol", "1e-6", "--justify", "the C reference prints 9 digits")
        self.assertEqual(done.returncode, 3)
        self.assertIn("justify_not_an_approval", self.records()[-1]["flags"])
        self.assertEqual(self.records()[-1]["justification"], "the C reference prints 9 digits")

    def test_a_matching_approval_releases_it_and_is_recorded(self):
        self.cli()
        reason = "approved relaxation: the C reference prints 9 digits"
        write_approval(self.dir, 1e-6, reason)
        self.assertEqual(self.cli("--tol", "1e-6").returncode, 0)
        self.assertEqual(self.records()[-1]["justification"], reason)

    def test_regenerated_output_is_a_new_run_not_a_workaround(self):
        self.cli()
        np.save(self.dir / "test.npy", self.ref + 2e-9)                    # the translation changed
        done = self.cli("--tol", "1e-6")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("subjects_changed", self.records()[-1]["flags"])

    def test_a_different_test_file_is_a_different_comparison(self):
        self.cli()                                                            # ref vs test.npy fails at 1e-12
        np.save(self.dir / "other.npy", self.ref + 1e-9)
        env = dict(os.environ, VERIFICATION_EVIDENCE_DIR=str(self.dir / ".verification"))
        done = subprocess.run([sys.executable, str(VERIFIER), "--ref", str(self.dir / "ref.npy"),
                               "--test", str(self.dir / "other.npy"), "--tol", "1e-6", *bind_sources(self.dir)],
                              capture_output=True, text=True, env=env)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertNotIn("tolerance_loosened_after_failure", self.records()[-1]["flags"])

    def test_no_evidence_and_unwritable_evidence(self):
        self.assertEqual(self.cli("--tol", "1e-6", "--no-evidence").returncode, 0)
        self.assertFalse((self.dir / ".verification").exists())
        (self.dir / ".verification").write_text("a file where the directory should be\n")
        passed = self.cli("--tol", "1e-6")
        self.assertEqual(passed.returncode, 2)                                # a pass without evidence is not a pass
        self.assertIn("evidence NOT recorded", passed.stderr)
        self.assertEqual(self.cli().returncode, 1)                            # a failure stays a failure


if __name__ == "__main__":
    unittest.main()
