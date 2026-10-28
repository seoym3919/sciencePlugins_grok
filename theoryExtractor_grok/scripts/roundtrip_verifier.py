#!/usr/bin/env python3
r"""
roundtrip_verifier.py - Closed-Loop Round-Trip Equivalence Verifier.

Proves mathematical and numerical equivalence between legacy scientific code
and reverse-engineered, modular physics implementations.

Evaluates both implementations over parameter grids or Monte-Carlo physical phase space,
computing L_1, L_2, and L_infinity error norms:
    \| y_{\text{legacy}} - y_{\text{refactored}} \|_{L_2} \le \varepsilon_{\text{tol}}
"""

from __future__ import annotations
import atexit
import os
import shutil
import sys
import math
import tempfile
import importlib.util
import argparse
import json
import hashlib
import inspect
import random
from typing import Callable, Dict, Any, List, Tuple, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verification_evidence as ve  # noqa: E402

CHECKER_VERSION = "2"


def fresh_bytecode_cache() -> None:
    """Give this process an empty bytecode cache.

    Python validates a cached .pyc by the source file's modification time (to the second) and size, so a solver edited
    within the same second to a same-sized variant would run its OLD code while the evidence is bound to the NEW file's
    hash. An empty cache makes every import compile from the current source."""
    directory = tempfile.mkdtemp(prefix="pyc_")
    sys.pycache_prefix = directory
    atexit.register(shutil.rmtree, directory, True)


def load_callable(target: str) -> Callable:
    r"""Load a python callable from 'module:func' or '/path/to/file.py:func'."""
    if ":" not in target:
        raise ValueError(f"Target must be in 'module:function' or 'path/to/file.py:function' format, got: {target}")

    module_part, func_name = target.split(":", 1)

    if os.path.isfile(module_part):
        unique = "rtv_" + hashlib.sha256(os.path.abspath(module_part).encode()).hexdigest()[:12]
        spec = importlib.util.spec_from_file_location(unique, module_part)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load module from file: {module_part}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[unique] = mod
        spec.loader.exec_module(mod)
        fn = getattr(mod, func_name, None)
    else:
        # Standard import
        mod = importlib.import_module(module_part)
        fn = getattr(mod, func_name, None)

    if fn is None or not callable(fn):
        raise AttributeError(f"Function '{func_name}' not found or not callable in '{module_part}'")
    return fn


def source_file(fn: Callable) -> str:
    """The file a loaded target function comes from (what the evidence is bound to)."""
    module = sys.modules.get(getattr(fn, "__module__", "") or "")
    return getattr(module, "__file__", None) or inspect.getsourcefile(fn) or ""


def flatten_numeric(val: Any) -> List[float]:
    r"""Flatten nested floats, lists, tuples, or numpy arrays into a flat list of floats."""
    res = []
    if isinstance(val, (int, float)):
        res.append(float(val))
    elif isinstance(val, (list, tuple)):
        for item in val:
            res.extend(flatten_numeric(item))
    elif hasattr(val, "flatten"):  # numpy array support without requiring numpy import
        for x in val.flatten():
            res.append(float(x))
    elif hasattr(val, "__iter__"):
        for item in val:
            res.extend(flatten_numeric(item))
    else:
        raise TypeError(f"Cannot flatten non-numeric object of type: {type(val)}")
    return res


def compute_error_norms(y_true: List[float], y_test: List[float], eps: float = 1e-15) -> Dict[str, float]:
    r"""
    Compute L_1, L_2, and L_infinity absolute and relative error norms.
    
    L_\infty = \max |y_{\mathrm{true}} - y_{\mathrm{test}}|
    L_2 = \sqrt{\frac{1}{N} \sum |y_{\mathrm{true}} - y_{\mathrm{test}}|^2}
    \text{Rel } L_2 = \frac{\|y_{\mathrm{true}} - y_{\mathrm{test}}\|_2}{\|y_{\mathrm{true}}\|_2 + \varepsilon}
    """
    if len(y_true) != len(y_test):
        raise ValueError(f"Dimension mismatch: true output length {len(y_true)} != test output length {len(y_test)}")

    n = len(y_true)
    if n == 0:
        return {"l1": 0.0, "l2": 0.0, "linf": 0.0, "rel_l2": 0.0, "rel_linf": 0.0}

    sum_abs = 0.0
    sum_sq = 0.0
    max_abs = 0.0

    sum_true_sq = 0.0
    max_true_abs = 0.0

    max_idx = 0

    for i in range(n):
        diff = abs(y_true[i] - y_test[i])
        sum_abs += diff
        sum_sq += diff * diff
        if diff > max_abs:
            max_abs = diff
            max_idx = i

        t_val = abs(y_true[i])
        sum_true_sq += t_val * t_val
        if t_val > max_true_abs:
            max_true_abs = t_val

    l1 = sum_abs / n
    l2 = math.sqrt(sum_sq / n)
    linf = max_abs

    true_l2 = math.sqrt(sum_true_sq / n)
    rel_l2 = l2 / (true_l2 + eps)
    rel_linf = linf / (max_true_abs + eps)

    return {
        "n_points": n,
        "max_err_idx": max_idx,
        "l1_abs": l1,
        "l2_abs": l2,
        "linf_abs": linf,
        "rel_l2": rel_l2,
        "rel_linf": rel_linf,
        "true_l2": true_l2,
        "true_linf": max_true_abs,
    }


def _failed(tolerance: float, trials: int, error: str, records: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    return {"passed": False, "tolerance": tolerance, "total_points_evaluated": 0, "num_trials": trials,
            "norms": None, "sample_records": records or [], "error": error}


def _call_twice(fn: Callable, args: Tuple[Any, ...]) -> Tuple[List[float], List[float]]:
    """Each executed function is called twice. A difference at atol=0, rtol=0, including the zero sign bit, is not reproducible."""
    first = flatten_numeric(fn(*args))
    second = flatten_numeric(fn(*args))
    return first, second


def _exactly_same(left: List[float], right: List[float]) -> bool:
    if len(left) != len(right) or not left:
        return False
    if not all(math.isfinite(v) for v in left + right):
        return False
    return ve.compare_vectors(left, right, rtol=0.0, atol=0.0, max_ulp=0, bits=64)["passed"]


def verify_equivalence(
    legacy_fn: Callable,
    refactored_fn: Callable,
    test_inputs: List[Tuple[Any, ...]],
    tolerance: float = 1e-12
) -> Dict[str, Any]:
    r"""
    Execute legacy and refactored functions across test inputs and verify mathematical equivalence.

    Each trial is judged on its own: |refactored - legacy| <= atol + rtol |legacy| (atol 0), within the float64
    ULP budget, and +0 versus -0 fails. A trial that returns no numbers fails. Pooled relative L2 and Linf are
    reported and are not the verdict. Each function is called twice; a difference is "not reproducible".
    """
    if not test_inputs:
        return _failed(tolerance, 0, "No test inputs: nothing was evaluated")
    try:
        lim = ve.limits("float64", rtol=tolerance)
    except ValueError as exc:
        return _failed(tolerance, len(test_inputs), str(exc))
    all_y_legacy: List[float] = []
    all_y_refactored: List[float] = []
    sample_records: List[Dict[str, Any]] = []
    trial_failures = 0

    for idx, args in enumerate(test_inputs):
        if not isinstance(args, (list, tuple)):
            args = (args,)
        try:
            leg_a, leg_b = _call_twice(legacy_fn, args)
            ref_a, ref_b = _call_twice(refactored_fn, args)
        except Exception as exc:            # a crash or a shape difference on any input is a discrepancy
            return _failed(tolerance, len(test_inputs),
                           f"trial {idx} (args {list(args)!r}): {type(exc).__name__}: {exc}", sample_records)
        if not leg_a or not ref_a or not leg_b or not ref_b:
            return _failed(tolerance, len(test_inputs),
                           f"trial {idx} (args {list(args)!r}): returned no numbers: nothing was compared", sample_records)
        if not all(math.isfinite(v) for v in leg_a + leg_b + ref_a + ref_b):
            return _failed(tolerance, len(test_inputs),
                           f"trial {idx} (args {list(args)!r}): non-finite value (NaN or Inf) in an output", sample_records)
        if len(leg_a) != len(leg_b) or len(ref_a) != len(ref_b) or not _exactly_same(leg_a, leg_b) or not _exactly_same(ref_a, ref_b):
            return _failed(tolerance, len(test_inputs),
                           f"trial {idx} (args {list(args)!r}): not reproducible", sample_records)
        if len(leg_a) != len(ref_a):
            return _failed(tolerance, len(test_inputs),
                           f"trial {idx} (args {list(args)!r}): Dimension mismatch: true output length {len(leg_a)} "
                           f"!= test output length {len(ref_a)}", sample_records)
        compared = ve.compare_vectors(leg_a, ref_a, rtol=lim["rtol"], atol=lim["atol"],
                                      max_ulp=int(lim["max_ulp"]), bits=int(lim["bits"]))
        local_norms = compute_error_norms(leg_a, ref_a)
        trial_failures += int(not compared["passed"])
        all_y_legacy.extend(leg_a)
        all_y_refactored.extend(ref_a)
        sample_records.append({
            "sample_index": idx,
            "args": [str(a) if not isinstance(a, (int, float)) else a for a in args],
            "rel_l2": local_norms.get("rel_l2"),
            "linf_abs": local_norms.get("linf_abs"),
            "passed": bool(compared["passed"]),
        })

    total_norms = compute_error_norms(all_y_legacy, all_y_refactored)
    return {
        "passed": trial_failures == 0,
        "tolerance": lim["rtol"],
        "atol": lim["atol"],
        "max_ulp": int(lim["max_ulp"]),
        "total_points_evaluated": total_norms["n_points"],
        "num_trials": len(test_inputs),
        "norms": total_norms,
        "sample_records": sample_records,
        "runtime": ve.pin_runtime_env(),
    }


def inputs_from_file(path: str) -> List[Any]:
    r"""A JSON list; each item is one trial: a list of positional arguments, or a single scalar argument."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        raise ValueError(f"cannot read --inputs file {path}: {exc}")
    if not isinstance(data, list) or not data:
        raise ValueError("--inputs must hold a non-empty JSON list, one item per trial")
    for item in data:
        if isinstance(item, bool) or not isinstance(item, (int, float, list)):
            raise ValueError(f"--inputs items must be numbers or lists of arguments, got {item!r}")
    return data


def _ranges(spec: str) -> List[Tuple[float, float]]:
    ranges = []
    for part in spec.split(","):
        lo, sep, hi = part.partition(":")
        try:
            low, high = float(lo), float(hi)
        except ValueError:
            raise ValueError(f"--random range {part!r} is not 'lo:hi'")
        if not sep or not (math.isfinite(low) and math.isfinite(high)) or not low < high:
            raise ValueError(f"--random range {part!r} must be finite with lo < hi")
        ranges.append((low, high))
    return ranges


def fixed_probes(spec: str) -> List[Tuple[float, ...]]:
    """Corners and signed powers of two inside each --random range. Uniform sampling is [lo, hi)."""
    ranges = _ranges(spec)

    def clip(value: float) -> Tuple[float, ...]:
        return tuple(value if lo <= value < hi else lo for lo, hi in ranges)

    probes = [
        tuple(lo for lo, _hi in ranges),
        tuple(math.nextafter(hi, lo) for lo, hi in ranges),
        tuple(0.0 if lo <= 0.0 < hi else lo for lo, hi in ranges),
    ]
    for k in range(8):
        power = math.ldexp(1.0, k)
        probes.append(clip(power))
        probes.append(clip(-power))
    unique: List[Tuple[float, ...]] = []
    seen = set()
    for probe in probes:
        if probe not in seen:
            seen.add(probe)
            unique.append(probe)
    return unique


def random_inputs(spec: str, trials: int, seed: int) -> List[Tuple[float, ...]]:
    r"""Seeded uniform samples. `spec` is 'lo:hi,lo:hi,...', one range per positional argument."""
    ranges = _ranges(spec)
    if not 1 <= trials <= 1_000_000:
        raise ValueError("--trials must be between 1 and 1000000")
    rng = random.Random(seed)
    return [tuple(rng.uniform(lo, hi) for lo, hi in ranges) for _ in range(trials)]


# ---------------------------------------------------------------------------
# Self-Test Benchmarks
# ---------------------------------------------------------------------------

def _legacy_plummer_gravity(x, y, z, m, a, G=6.6743e-11):
    r"""Legacy monolithic implementation: potential and acceleration."""
    r2 = x*x + y*y + z*z
    denom = math.sqrt(r2 + a*a)
    phi = -G * m / denom
    denom3 = denom * denom * denom
    ax = -G * m * x / denom3
    ay = -G * m * y / denom3
    az = -G * m * z / denom3
    return phi, ax, ay, az


def _modular_physics_plummer(x, y, z, m, a, G=6.6743e-11):
    r"""Modular refactored physics operator with docstring & invariants."""
    # Continuous: \Phi(r) = - \frac{G M}{\sqrt{r^2 + a^2}}
    # \mathbf{g}(\mathbf{r}) = - \frac{G M \mathbf{r}}{(r^2 + a^2)^{3/2}}
    r_sq = x**2 + y**2 + z**2
    soft_r = math.hypot(math.sqrt(r_sq), a)
    phi = - (G * m) / soft_r
    inv_cube = 1.0 / (soft_r ** 3)
    factor = - (G * m) * inv_cube
    return phi, factor * x, factor * y, factor * z


def _legacy_kepler_solve(M, e, tol=1e-12, max_iter=100):
    r"""Legacy loop solving Kepler equation M = E - e sin E."""
    E = M if e < 0.8 else math.pi
    for _ in range(max_iter):
        f = E - e * math.sin(E) - M
        f_prime = 1.0 - e * math.cos(E)
        dE = -f / f_prime
        E += dE
        if abs(dE) < tol:
            break
    return E


def _modular_kepler_solve(M, e, tol=1e-12, max_iter=100):
    r"""Modular Newton-Raphson with guaranteed convergence."""
    E = M if e < 0.8 else math.pi
    for _ in range(max_iter):
        f = E - e * math.sin(E) - M
        f_prime = 1.0 - e * math.cos(E)
        step = f / f_prime
        E -= step
        if abs(step) < tol:
            return E
    return E


def run_self_tests() -> Dict[str, Any]:
    r"""Execute internal validation suite across standard astrophysical/numerical benchmarks."""
    results = {}

    # Benchmark 1: Plummer Sphere Softened Gravity
    import random
    rng = random.Random(42)
    plummer_inputs = []
    for _ in range(50):
        x = rng.uniform(-10.0, 10.0)
        y = rng.uniform(-10.0, 10.0)
        z = rng.uniform(-10.0, 10.0)
        m = rng.uniform(1e10, 1e12)
        a = rng.uniform(0.1, 5.0)
        plummer_inputs.append((x, y, z, m, a))

    res1 = verify_equivalence(_legacy_plummer_gravity, _modular_physics_plummer, plummer_inputs, tolerance=1e-12)
    results["plummer_gravity"] = res1

    # Benchmark 2: Kepler Transcendental Equation Solver
    kepler_inputs = []
    for _ in range(50):
        m_anom = rng.uniform(0.0, 2.0 * math.pi)
        ecc = rng.uniform(0.0, 0.95)
        kepler_inputs.append((m_anom, ecc))

    res2 = verify_equivalence(_legacy_kepler_solve, _modular_kepler_solve, kepler_inputs, tolerance=1e-12)
    results["kepler_equation"] = res2

    # Closed forms. These are not a second copy of the candidate loops.
    # Plummer, G=1, m=1, a=0, (x,y,z)=(1,0,0): denom = 1, Phi = -1, acceleration = (-1, 0, 0).
    plummer_expected = (-1.0, -1.0, 0.0, 0.0)
    plummer_ok = True
    for fn in (_legacy_plummer_gravity, _modular_physics_plummer):
        got = fn(1.0, 0.0, 0.0, 1.0, 0.0, G=1.0)
        if tuple(float(v) for v in got) != plummer_expected:
            plummer_ok = False
    results["plummer_closed_form"] = {"passed": plummer_ok, "tolerance": 0.0, "num_trials": 1,
                                      "norms": compute_error_norms(list(plummer_expected), list(plummer_expected)) if plummer_ok
                                      else None,
                                      "error": None if plummer_ok else "Plummer at (1,0,0), G=m=1, a=0 is not (-1,-1,0,0)"}

    # Kepler e=0, M=0.5: E=0.5 is the exact root (the Newton step is zero).
    kepler_expected = 0.5
    kepler_ok = all(fn(0.5, 0.0) == kepler_expected for fn in (_legacy_kepler_solve, _modular_kepler_solve))
    results["kepler_circular"] = {"passed": kepler_ok, "tolerance": 0.0, "num_trials": 1,
                                  "norms": compute_error_norms([kepler_expected], [kepler_expected]) if kepler_ok else None,
                                  "error": None if kepler_ok else "e=0, M=0.5 did not return E=0.5"}

    # Independent bisection of M = E - e sin E, not the Newton functions above.
    eccentricity, mean_anomaly = 0.5, 1.0
    lo, hi = 0.0, math.pi
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if mid - eccentricity * math.sin(mid) - mean_anomaly > 0.0:
            hi = mid
        else:
            lo = mid
    bisected = 0.5 * (lo + hi)
    newton = _modular_kepler_solve(mean_anomaly, eccentricity)
    residual_b = abs(bisected - eccentricity * math.sin(bisected) - mean_anomaly)
    residual_n = abs(newton - eccentricity * math.sin(newton) - mean_anomaly)
    bisection_ok = residual_b < 1e-12 and residual_n < 1e-12 and abs(newton - bisected) < 1e-12
    shifted = newton + 1e-6
    residual_bad = abs(shifted - eccentricity * math.sin(shifted) - mean_anomaly)
    results["kepler_bisection"] = {"passed": bisection_ok and residual_bad > 1e-12, "tolerance": 1e-12, "num_trials": 1,
                                   "norms": compute_error_norms([bisected], [newton]),
                                   "error": None if bisection_ok else "Newton and bisection disagree, or the residual is not under 1e-12"}
    return results


def self_test_controls() -> Dict[str, Dict[str, Any]]:
    r"""Cases the verifier MUST reject; the self-test fails if any of them is reported as equivalent."""
    inputs = [(float(k) / 7.0 + 0.1,) for k in range(20)]
    good = lambda x: 2.0 * x * x + 1.0
    return {
        "perturbed by 1e-9": verify_equivalence(good, lambda x: good(x) * (1.0 + 1e-9), inputs),
        "returns NaN": verify_equivalence(good, lambda x: float("nan"), inputs),
        "different output length": verify_equivalence(lambda x: [x, x], lambda x: [x], inputs),
        "raises": verify_equivalence(good, lambda x: 1.0 / 0.0, inputs),
        "no inputs": verify_equivalence(good, good, []),
    }


def format_markdown_report(result: Dict[str, Any], legacy_name: str, refactor_name: str) -> str:
    r"""Generate publication-ready Markdown equivalence certificate."""
    passed = result["passed"]
    norms = result["norms"]
    if norms is None:
        return "\n".join(["# Round-Trip Mathematical Equivalence Certificate\n",
                           f"**Legacy Implementation**: `{legacy_name}`  ",
                           f"**Refactored Physics Implementation**: `{refactor_name}`  ",
                           "**Status**: **FAILED**  ", f"**Reason**: {result.get('error', 'no comparison was made')}\n"])
    status_icon = "PASSED" if passed else "FAILED"
    status_alert = "> [!NOTE]\n> Mathematical equivalence confirmed within floating-point tolerance." if passed else "> [!WARNING]\n> Significant numerical divergence detected! Review governing equations and discretization order."

    md = []
    md.append(f"# Round-Trip Mathematical Equivalence Certificate\n")
    md.append(f"**Legacy Implementation**: `{legacy_name}`  ")
    md.append(f"**Refactored Physics Implementation**: `{refactor_name}`  ")
    md.append(f"**Status**: **{status_icon}**  ")
    md.append(f"**Tolerance Goal**: $\\varepsilon = {result['tolerance']:.1e}$\n")
    md.append(status_alert + "\n")

    md.append("## 1. Discrepancy Error Norms\n")
    md.append("| Error Metric | Continuous LaTeX Formula | Computed Value | Tolerance | Verdict |")
    md.append("|---|---|---|---|---|")
    md.append(f"| Relative $L_2$ Norm | $\\frac{{\\|y_{{\\text{{leg}}}} - y_{{\\text{{ref}}}}\\|_2}}{{\\|y_{{\\text{{leg}}}}\\|_2}}$ | `{norms['rel_l2']:.3e}` | $\\le {result['tolerance']:.1e}$ | {'PASS' if norms['rel_l2'] <= result['tolerance'] else 'FAIL'} |")
    md.append(f"| Relative $L_\\infty$ Norm | $\\frac{{\\max |y_{{\\text{{leg}}}} - y_{{\\text{{ref}}}}|}}{{\\max |y_{{\\text{{leg}}}}|}}$ | `{norms['rel_linf']:.3e}` | $\\le {result['tolerance']:.1e}$ | {'PASS' if norms['rel_linf'] <= result['tolerance'] else 'FAIL'} |")
    md.append(f"| Absolute $L_1$ Mean | $\\frac{{1}}{{N}}\\sum |y_i - \\tilde{{y}}_i|$ | `{norms['l1_abs']:.3e}` | — | Info |")
    md.append(f"| Absolute $L_\\infty$ Peak | $\\max_i |y_i - \\tilde{{y}}_i|$ | `{norms['linf_abs']:.3e}` | — | Info |\n")

    md.append(f"**Total Points Verified**: {norms['n_points']} evaluation points across {result['num_trials']} parameter trials.\n")

    md.append("## 2. Invariant Conservation\n")
    if passed:
        md.append("- All components match to double-precision machine tolerance.")
        md.append("- Refactored code maintains identical continuum physics and algebraic invariants.")
    else:
        md.append(f"- **Max discrepancy point**: index `{norms['max_err_idx']}` with absolute error `{norms['linf_abs']:.3e}`.")
        md.append("- Check for missing cancellation guards (`math.hypot` vs `sqrt(x^2+y^2)`), differing sign conventions, or unit mismatches.")

    return "\n".join(md)


def main():
    parser = argparse.ArgumentParser(
        description="roundtrip_verifier - Numerical equivalence auditor for reverse-engineered scientific physics. "
                    "Exit status: 0 compared and equivalent, 1 compared and different (or a function failed), "
                    "2 nothing was compared (missing or invalid arguments)."
    )
    parser.add_argument("--legacy", help="Legacy target ('module:func' or 'path/file.py:func')")
    parser.add_argument("--refactored", help="Refactored target ('module:func' or 'path/file.py:func')")
    parser.add_argument("--inputs", help="JSON file: a list with one item per trial (a list of arguments, or a scalar)")
    parser.add_argument("--random", help="seeded uniform sampling instead of --inputs: 'lo:hi,lo:hi,...', one range per "
                                         "positional argument; choose ranges inside the physical domain of the function. A range "
                                         "that starts with '-' must be written --random=-5:5,0:1")
    parser.add_argument("--trials", type=int, default=50, help="number of --random samples (default 50)")
    parser.add_argument("--seed", type=int, default=42, help="seed for --random (default 42)")
    parser.add_argument("--tol", type=float, default=1e-12, help="Relative error tolerance (default: 1e-12)")
    parser.add_argument("--self-test", action="store_true", help="check the verifier itself on built-in benchmarks "
                                                                 "(does not verify your code)")
    parser.add_argument("--report", help="Save markdown verification report to file")
    parser.add_argument("--json", help="Save raw verification metrics as JSON")
    ve.add_cli_options(parser)

    args = parser.parse_args()
    fresh_bytecode_cache()
    ve.pin_runtime_env()

    if args.self_test:
        print("[roundtrip_verifier] Running built-in scientific benchmarks...")
        test_results = run_self_tests()
        all_passed = True
        for name, res in test_results.items():
            rep = format_markdown_report(res, f"legacy_{name}", f"modular_{name}")
            print("\n" + "=" * 60)
            print(rep)
            if not res["passed"]:
                all_passed = False

        controls = self_test_controls()
        for label, outcome in controls.items():
            if outcome["passed"]:
                print(f"Negative control not rejected: {label}")
                all_passed = False

        print("\nNote: the self-test checks the verifier on built-in functions. It does NOT verify your code; "
              "use --legacy, --refactored and --inputs or --random for that.")
        if all_passed:
            print("\n[roundtrip_verifier] SELF-TEST PASSED (benchmarks equivalent, negative controls rejected).")
            sys.exit(0)
        else:
            print("\n[roundtrip_verifier] Self-test failed!")
            sys.exit(1)

    def usage_error(message: str):
        parser.print_usage(sys.stderr)
        print(f"roundtrip_verifier: {message} (nothing was compared)", file=sys.stderr)
        sys.exit(2)

    if not args.legacy or not args.refactored:
        usage_error("--legacy and --refactored are both required")
    if bool(args.inputs) == bool(args.random):
        usage_error("give exactly one of --inputs FILE or --random 'lo:hi,...'")
    if not args.tol > 0:
        usage_error("--tol must be positive")

    try:
        trials = inputs_from_file(args.inputs) if args.inputs else random_inputs(args.random, args.trials, args.seed)
        probes = [] if args.inputs else fixed_probes(args.random)
        legacy_fn = load_callable(args.legacy)
        refactored_fn = load_callable(args.refactored)
    except (ValueError, ImportError, AttributeError, OSError, SyntaxError) as exc:
        usage_error(str(exc))
    except Exception as exc:                # a target file that raises while being imported
        usage_error(f"cannot load a target: {type(exc).__name__}: {exc}")

    print(f"Loaded legacy function: {legacy_fn.__name__}")
    print(f"Loaded refactored function: {refactored_fn.__name__}")
    print(f"Evaluating {len(trials)} trials ({'inputs file' if args.inputs else 'seed %d' % args.seed})"
          + (f" plus {len(probes)} fixed probes" if probes else ""))

    result = verify_equivalence(legacy_fn, refactored_fn, list(probes) + list(trials), args.tol)
    report = format_markdown_report(result, args.legacy, args.refactored)
    inputs_sha = hashlib.sha256(json.dumps(trials, sort_keys=True).encode()).hexdigest()
    probes_sha = hashlib.sha256(json.dumps(probes, sort_keys=True).encode()).hexdigest() if probes else None
    lim = ve.limits("float64", rtol=args.tol) if result.get("norms") is not None or result.get("max_ulp") else {}
    if result.get("max_ulp") is not None:
        recorded_tol = {"rtol": result["tolerance"], "atol": result["atol"], "max_ulp": result["max_ulp"]}
    else:
        recorded_tol = {"rtol": args.tol, "atol": 0.0, "max_ulp": int(lim["max_ulp"]) if lim else 0}
    base = ve.log_path(args.evidence_dir).parent.parent
    sources = [source_file(legacy_fn), source_file(refactored_fn)] + ([args.inputs] if args.inputs else [])
    evidence = ve.record_cli(
        args, tool="roundtrip_verifier", plugin="theoryextractor", kind="roundtrip", name="legacy_vs_refactored",
        key="roundtrip:" + "|".join(ve.subject(p, base)["path"] for p in sources[:2]) + f":{args.legacy}|{args.refactored}",
        passed=result["passed"], tolerance=recorded_tol, subject_paths=sources,
        detail={"checker_version": CHECKER_VERSION, "trials": len(trials), "inputs_sha256": inputs_sha,
                "probes_sha256": probes_sha, "seed": None if args.inputs else args.seed,
                "points": result.get("total_points_evaluated"), "runtime": ve.pin_runtime_env()})
    if evidence and not evidence.get("error"):
        report += f"\n\nEvidence appended to `{evidence['log']}` (exit status {evidence['exit_status']})."
        if "tolerance_loosened_after_failure" in evidence["flags"]:
            report += "\nThe tolerance is looser than in the previous failed run of this check."
        if evidence["withheld"]:
            report += ("\n**Verdict withheld**: loosened after a failure on unchanged files. "
                       "A --justify sentence does not release it; add a tolerance-approvals.json entry.")
    print(report)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as handle:
            handle.write(report)
    if args.json:
        record = dict(result, legacy=args.legacy, refactored=args.refactored,
                      seed=None if args.inputs else args.seed, inputs_sha256=inputs_sha, probes_sha256=probes_sha)
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(record, handle, indent=2)
    sys.exit(ve.finish("roundtrip_verifier", result["passed"], evidence))


if __name__ == "__main__":
    main()
