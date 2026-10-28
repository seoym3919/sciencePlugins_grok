---
name: roundtrip-verify
description: Numerically verify that legacy code and a refactored or extracted physics implementation agree over a parameter sweep. Use after refactoring or reverse-engineering scientific code.
argument-hint: "--legacy FILE.py:func --refactored FILE.py:func (--inputs FILE.json | --random=lo:hi,...)"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:roundtrip-verify

Checks numerical equivalence between a legacy implementation and a refactored modular one on the inputs you supply (agreement on those inputs, not a proof for all inputs).

## Usage

The script decides; do not judge equivalence by reading numbers yourself. Both functions are called on the
same inputs, which you supply:

```bash
# explicit trials: a JSON list, one item per trial (a list of arguments, or a single number)
python3 "<plugin-root>/scripts/roundtrip_verifier.py" --legacy old.py:f --refactored new.py:f --inputs trials.json --tol 1e-12

# or seeded uniform samples, one lo:hi range per positional argument (default seed 42, 50 trials)
python3 "<plugin-root>/scripts/roundtrip_verifier.py" --legacy old.py:f --refactored new.py:f --random=-5:5,0.1:3 --seed 42
```

Give exactly one of `--inputs` or `--random`. A range that starts with `-` must be written `--random=-5:5,...`.
Choose ranges inside the physical domain of the function; do not guess them. `--report` and `--json` save the
verdict (the JSON also holds the seed and a hash of the inputs).

`--self-test` checks the verifier itself on built-in functions, including negative controls that must be
rejected. **It does not verify your code.**

## Verdict, exit status and what to report

- **Pass rule:** each trial, on its own, satisfies `|refactored - legacy| <= atol + rtol*|legacy|` (rtol is `--tol`, default 1e-12; atol 0), the float64 ULP budget, and the zero sign bit. A trial that returns no numbers fails. Pooled relative L2 and Linf are printed and are not the verdict.
- **Reproducibility:** each function is called twice. A difference at atol 0 and rtol 0, including +0 versus -0, is "not reproducible".
- **Probes:** `--random` also evaluates a fixed set (the all-lo corner, the value just below each hi, a zero where the range contains 0, and ±2^k for k = 0..7 where that value lies in range). `inputs_sha256` stays the hash of the random trials. `probes_sha256` is the hash of that fixed set.
- **Always a failure:** no inputs, a function that raises, outputs of different length, no output values, any NaN or Inf, or a trial that is not reproducible.
- **Exit status:** 0 compared and equivalent; 1 compared and different (or a function failed); 2 nothing compared
  (missing or invalid arguments, or a pass whose evidence could not be recorded); 3 verdict withheld (see below).
- **Report to the user:** say "equivalent" only if the exit status was 0, and quote the status, the number of points
  and trials, and the norms. Equivalence holds only on the inputs tested.

## Stronger: produce the outputs instead of trusting files

This script compares two output files it is given. For a guarantee that the reference really came from the legacy implementation and the port's
output from the port, use the scienceStack plugin's manifest feature: a `compare` check in `reference-checks.json` with
`ref_from` (compile and run the legacy code, sources and inputs pinned by SHA-256, the committed reference must reproduce) and
`test_from` (run the port). See `/sciencestack:check-against-reference`, "Building both sides". Its steps are commands: run only a
manifest you trust.

## Evidence log and exit status 3

Every comparison is appended as one line to `./.verification/log.jsonl` (`--evidence-dir` or `$VERIFICATION_EVIDENCE_DIR` to move it,
`--no-evidence` to skip it): the verdict, the tolerance, and the SHA-256 of both function files and the inputs file. Lines are hash-chained; check them with
`python3 "<plugin-root>/scripts/verification_evidence.py" verify`.

- **Exit 3, verdict withheld:** the tolerance is looser than in the previous *failed* run of the same legacy/refactored pair (including a dropped numeric key) and the primary files did not change. Fix the code. A `--justify` sentence is recorded and does not release the verdict. Release needs `tolerance-approvals.json` (schema `verification-tolerance-approvals/1`) naming the check key, the SHA-256 of the previous failed log line, the old tolerance, the new tolerance, and a reason of at least 10 characters. If a primary file did change, the run is allowed and only flagged. Repeating the command does not release it, and files named with `--subject` cannot release it. A new `--evidence-dir` starts an empty history; a clean re-run in CI is the gate.
- If the log cannot be written, a pass becomes exit 2 (a pass without evidence is not a pass); a failure stays 1.
- Before telling the user the result is equivalent, `python3 "<plugin-root>/scripts/verification_evidence.py" fresh --subject <file>`
  must exit 0: the latest record for that file is a pass and the file is unchanged since. A stale or missing record is not evidence.
- The log is a local file: anything running as the user can rewrite all of it, and a truncated tail is not detected. A clean re-run in CI
  is the only unforgeable gate.

## How It Works

1. **Parameter Phase Space Sampling**:
   Evaluates legacy and refactored functions over identical coordinate grids or Monte-Carlo physical regimes.

2. **Error Norm Calculation**:
   - Relative $L_2$ error:
     $$\text{Rel } L_2 = \frac{\| \mathbf{y}_{\text{legacy}} - \mathbf{y}_{\text{refactored}} \|_2}{\| \mathbf{y}_{\text{legacy}} \|_2 + \varepsilon}$$
   - Relative $L_\infty$ error:
     $$\text{Rel } L_\infty = \frac{\max | \mathbf{y}_{\text{legacy}} - \mathbf{y}_{\text{refactored}} |}{\max | \mathbf{y}_{\text{legacy}} | + \varepsilon}$$

3. **Certificate Generation**:
   Writes a markdown report of the elementwise verdict, the ULP budget, and the zero sign bit. The relative $L_2$ and $L_\infty$ formulas above are printed in that report and are not the pass rule.
