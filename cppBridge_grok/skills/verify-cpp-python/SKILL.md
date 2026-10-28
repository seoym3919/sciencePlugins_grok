---
name: verify-cpp-python
description: Closed-loop numerical equivalence check of translated Python against C/C++ reference output (elementwise atol + rtol, ULP and sign bit). Use after any C/C++ to Python translation, or when asked to prove a translation is correct. Completeness of the whole port is port_completeness.py.
argument-hint: "--ref REF.npy --test TEST.npy [--tol 1e-12]"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /cppbridge:verify-cpp-python

Numerically verifies the mathematical equivalence of translated Python routines against the original C/C++ reference outputs across multidimensional parameter sweeps.

## Usage

Run verification:
```text
/cppbridge:verify-cpp-python --ref ref_c_output.npy --test py_output.npy --tol 1e-12
```

Run CLI verifier with Markdown report:
```bash
python3 "<plugin-root>/scripts/cpp_python_verifier.py" --ref ref_c_output.npy --test py_output.npy --tol 1e-12 --report verification_report.md
```

## Verdict, exit status and what to report

The script decides; do not judge equivalence by reading numbers yourself. A numeric pass is not a complete port. Every equation translated, every function unit tested, and one regression of the whole mathematics is `<plugin-root>/scripts/port_completeness.py`. Only exit 0 from that command completes the port (rules/directives.md item 4). That regression and those unit tests pass only when the values are bitwise identical. If they differ, investigate the translation instead of widening a tolerance.

- **Pass rule:** every element satisfies `|test - ref| <= atol + rtol*|ref|` (rtol is `--tol`, default 1e-12 for float64; atol default 0), the IEEE-754 ULP distance is within `max_ulp` (default `ceil(rtol / 2^-52)`, or 8 ULPs for float32 when `--tol` is omitted), and +0 versus -0 fails. Shape and float width must match. Values are compared in index order (C and F arrays with the same logical values agree). Relative L2 and Linf are printed and are not the verdict.
- **Always a failure:** shape or dtype mismatch, empty arrays, any NaN or Inf.
- **Sources:** a numeric pass must also name `--ref-source`, `--test-source` and `--inputs`. Those files are evidence subjects. A numeric mismatch is still exit 1. A numeric match without them is exit 2 and is not recorded as a pass.
- **Exit status:** 0 compared and equal; 1 compared and different; 2 nothing compared (missing arguments, unreadable files, unbound sources on a numeric match).
- **Report to the user:** say "equivalent" only if the exit status was 0, and quote the status, the point count and the norms. `--self-test` checks the verifier itself and says nothing about a translation.

## Stronger: produce the outputs instead of trusting files

This script compares two output files it is given. For a guarantee that the reference really came from the C/C++ program and the port's
output from the port, use the scienceStack plugin's manifest feature: a `compare` check in `reference-checks.json` with
`ref_from` (compile and run the legacy code, sources and inputs pinned by SHA-256, the committed reference must reproduce) and
`test_from` (run the port). See `/sciencestack:check-against-reference`, "Building both sides". Its steps are commands: run only a
manifest you trust.

## Evidence log and exit status 3

Every comparison is appended as one line to `./.verification/log.jsonl` (`--evidence-dir` or `$VERIFICATION_EVIDENCE_DIR` to move it,
`--no-evidence` to skip it): the verdict, the tolerance, and the SHA-256 of both files compared. Lines are hash-chained; check them with
`python3 "<plugin-root>/scripts/verification_evidence.py" verify`.

- **Exit 3, verdict withheld:** the tolerance is looser than in the previous *failed* run of the same comparison (a larger rtol, atol or max_ulp, or a numeric tolerance key that was dropped) and the primary files did not change. Fix the code. A `--justify` sentence is recorded and does not release the verdict. Release needs `tolerance-approvals.json` (schema `verification-tolerance-approvals/1`) naming the check key, the SHA-256 of the previous failed log line, the old tolerance, the new tolerance, and a reason of at least 10 characters. If a primary file did change, the run is allowed and only flagged. Repeating the command does not release it, and files named with `--subject` make the evidence stale when they change but cannot release it. A new `--evidence-dir` starts an empty history; a local log cannot prevent that, so a clean re-run in CI is the gate.
- If the log cannot be written, a pass becomes exit 2 (a pass without evidence is not a pass); a failure stays 1.
- Before telling the user the result is equivalent, `python3 "<plugin-root>/scripts/verification_evidence.py" fresh --subject <file>`
  must exit 0: the latest record for that file is a pass and the file is unchanged since. A stale or missing record is not evidence.
- The log is a local file: anything running as the user can rewrite all of it, and a truncated tail is not detected. A clean re-run in CI
  is the only unforgeable gate.

## Error Metric Formulations

1. **Max Absolute Error ($L_\infty$ Norm)**:
   $$L_\infty = \max_i |y_{\mathrm{cpp}, i} - y_{\mathrm{py}, i}|$$

2. **Root-Mean-Square Error ($L_2$ Norm)**:
   $$L_2 = \sqrt{\frac{1}{N} \sum_{i=1}^N |y_{\mathrm{cpp}, i} - y_{\mathrm{py}, i}|^2}$$

3. **Relative Error Norm**:
   $$\text{Rel } L_2 = \frac{\|y_{\mathrm{cpp}} - y_{\mathrm{py}}\|_2}{\|y_{\mathrm{cpp}}\|_2 + \epsilon}$$

   Relative L2 is printed. It is not the pass rule.
