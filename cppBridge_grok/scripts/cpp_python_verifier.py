#!/usr/bin/env python3
r"""
cpp_python_verifier.py - Closed-Loop Mathematical Verification Engine for C/C++ -> Python.

Computes:
1. L_infinity norm: max_i |y_cpp[i] - y_py[i]|
2. L_2 norm: sqrt( 1/N * sum_i |y_cpp[i] - y_py[i]|^2 )
3. Relative L_2 error: ||y_cpp - y_py||_2 / (||y_cpp||_2 + eps)
4. Bitwise floating-point difference (ULP)
5. Asserts equivalence within strict tolerances (L_2 < 1e-12 for float64).
"""

from __future__ import annotations
import argparse
import math
import os
import sys
import numpy as np
from typing import Dict, Any, Optional, Sequence

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verification_evidence as ve  # noqa: E402


def _failure(name: str, reason: str) -> Dict[str, Any]:
    return {
        "name": name, "passed": False, "error": reason, "n_points": 0, "criterion": "none",
        "l_inf": float("inf"), "l_2": float("inf"), "rel_l2": float("inf"), "rel_linf": float("inf"),
    }


CHECKER_VERSION = "2"


def load_numeric(path: str) -> Dict[str, Any]:
    """Logical array: C-order values, shape, dtype (float32 or float64) and memory order."""
    if path.endswith(".npy"):
        arr = np.load(path)
        if not np.issubdtype(arr.dtype, np.floating):
            raise ValueError(f"{path}: expected a floating-point array, got {arr.dtype}")
        if arr.dtype == np.float32:
            dtype = "float32"
        elif arr.dtype == np.float64:
            dtype = "float64"
        else:
            raise ValueError(f"{path}: only float32 and float64 arrays are compared, got {arr.dtype}")
        order = "F" if arr.flags.f_contiguous and not arr.flags.c_contiguous else "C"
        logical = np.ascontiguousarray(arr)
        return {"values": [float(x) for x in logical.reshape(-1)], "shape": list(arr.shape),
                "dtype": dtype, "order": order}
    data = np.loadtxt(path)
    data = np.asarray(data, dtype=np.float64)
    if data.ndim == 0:
        data = data.reshape(1)
    return {"values": [float(x) for x in data.reshape(-1)], "shape": list(data.shape), "dtype": "float64", "order": "C"}


def compute_numerical_error(
    ref_vals,
    test_vals,
    tolerance: Optional[float] = None,
    name: str = "output",
    atol: Optional[float] = None,
    max_ulp: Optional[int] = None,
    ref_meta: Optional[Dict[str, Any]] = None,
    test_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    r"""Elementwise |test - ref| <= atol + rtol |ref|, plus a dtype ULP budget and a zero sign-bit check.

    rtol is `tolerance` (float64 default 1e-12; float32 default 8 * 2^-23 when tolerance is omitted).
    A shape or dtype mismatch, an empty array, or any NaN/Inf is a failure. Pooled relative L2 and Linf
    are reported and are not the verdict: a large component must not hide a wrong small one.
    """
    if ref_meta is None or test_meta is None:
        ref = np.asarray(ref_vals, dtype=np.float64).reshape(-1)
        test = np.asarray(test_vals, dtype=np.float64).reshape(-1)
        ref_meta = {"values": [float(x) for x in ref], "shape": list(ref.shape), "dtype": "float64", "order": "C"}
        test_meta = {"values": [float(x) for x in test], "shape": list(test.shape), "dtype": "float64", "order": "C"}
    if ref_meta["shape"] != test_meta["shape"]:
        return _failure(name, f"Shape mismatch: reference {tuple(ref_meta['shape'])} vs test {tuple(test_meta['shape'])}")
    if ref_meta["dtype"] != test_meta["dtype"]:
        return _failure(name, f"dtype mismatch: reference {ref_meta['dtype']} vs test {test_meta['dtype']}")
    ref_list, test_list = ref_meta["values"], test_meta["values"]
    if not ref_list:
        return _failure(name, "Empty arrays: nothing was compared")
    if not all(math.isfinite(v) for v in ref_list + test_list):
        return _failure(name, "Non-finite values (NaN or Inf) in the reference or the test output")
    try:
        lim = ve.limits(ref_meta["dtype"], rtol=tolerance, atol=atol, max_ulp=max_ulp)
    except ValueError as exc:
        return _failure(name, str(exc))
    compared = ve.compare_vectors(ref_list, test_list, rtol=lim["rtol"], atol=lim["atol"],
                                  max_ulp=int(lim["max_ulp"]), bits=int(lim["bits"]))
    diff = [abs(a - b) for a, b in zip(ref_list, test_list)]
    l_inf = max(diff)
    l_2 = math.sqrt(sum(d * d for d in diff) / len(diff))
    ref_norm = math.sqrt(sum(v * v for v in ref_list) / len(ref_list))
    ref_max = max(abs(v) for v in ref_list)
    return {
        "name": name, "passed": bool(compared["passed"]), "criterion": "elementwise atol + rtol*|ref|, ULP and sign bit",
        "n_points": len(ref_list), "l_inf": l_inf, "l_2": l_2, "rel_l2": l_2 / (ref_norm + 1e-15),
        "rel_linf": l_inf / (ref_max + 1e-15), "tolerance": lim["rtol"], "atol": lim["atol"],
        "max_ulp": int(lim["max_ulp"]), "max_ulp_seen": compared["max_ulp_seen"],
        "signbit_mismatches": compared["signbit_mismatches"], "points_outside_tolerance": compared["points_outside_tolerance"],
        "max_diff_idx": compared["worst_index"], "ref_val_at_max": compared["worst_ref"],
        "test_val_at_max": compared["worst_test"], "worst_allowed": compared["worst_allowed"],
        "shape": list(ref_meta["shape"]), "dtype": ref_meta["dtype"],
        "ref_order": ref_meta["order"], "test_order": test_meta["order"], "limits": lim,
    }


def format_verification_report(results: list[Dict[str, Any]]) -> str:
    r"""Generate a formatted Markdown report of the verification results."""
    lines = [
        "# cppBridge Verification Report: C/C++ vs. Python Output Equivalence",
        "",
        "| Variable | Status | N Points | $L_\\infty$ Max Diff | $L_2$ RMS Diff | Rel $L_2$ Error | Rel $L_\\infty$ Error | Tolerance |",
        "|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|"
    ]

    all_passed = True
    for r in results:
        status_icon = "PASSED" if r["passed"] else "FAILED"
        if not r["passed"]:
            all_passed = False
        lines.append(
            f"| `{r['name']}` | **{status_icon}** | {r.get('n_points', 'N/A')} | "
            f"`{r['l_inf']:.4e}` | `{r['l_2']:.4e}` | `{r['rel_l2']:.4e}` | `{r['rel_linf']:.4e}` | "
            f"`{r.get('tolerance', 1e-12):.1e}` |"
        )
        if r.get("error"):
            lines.append(f"|  | {r['error']} |  |  |  |  |  |  |")

    lines.append("")
    if all_passed:
        lines.append("> [!TIP]")
        lines.append("> **Equivalence Verified**: all compared outputs agree with the reference within the stated tolerance.")
    else:
        lines.append("> [!CAUTION]")
        lines.append("> **Verification Failed**: Discrepancies exceed acceptable tolerance limits.")

    return "\n".join(lines)


def run_self_test() -> bool:
    r"""Execute a self-test validating the error calculation engine."""
    print("Running cpp_python_verifier self-test...")
    n = 1000
    ref_exact = np.sin(np.linspace(0, 2 * np.pi, n))
    checks = []

    res1 = compute_numerical_error(ref_exact, ref_exact.copy(), 1e-12, "exact_sine")
    checks.append(res1["passed"] and res1["l_inf"] == 0.0 and res1["max_ulp_seen"] == 0)

    res2 = compute_numerical_error(ref_exact, ref_exact * (1.0 + 1e-14), 1e-12, "relative_1e-14")
    checks.append(res2["passed"])

    res3 = compute_numerical_error(ref_exact, ref_exact + 0.01, 1e-12, "bad_sine")
    checks.append(not res3["passed"])

    long_ref = np.ones(1_000_000)
    long_bad = long_ref.copy()
    long_bad[0] += 5e-10
    res4 = compute_numerical_error(long_ref, long_bad, 1e-12, "local_error_in_long_array")
    checks.append(res4["rel_l2"] <= 1e-12 and not res4["passed"])

    mixed_ref, mixed_bad = np.array([1e6, 1e-6]), np.array([1e6, 2e-6])
    res_mixed = compute_numerical_error(mixed_ref, mixed_bad, 1e-12, "small_component")
    checks.append(not res_mixed["passed"] and res_mixed["max_diff_idx"] == 1)

    res5 = compute_numerical_error(ref_exact, np.full(n, np.nan), 1e-12, "nan_output")
    checks.append(not res5["passed"])

    res_sign = compute_numerical_error(np.zeros(4), np.full(4, -0.0), 1e-12, "negative_zero")
    checks.append(not res_sign["passed"] and res_sign["signbit_mismatches"] == 4)

    one = np.array([1.0], dtype=np.float32)
    bits = one.view(np.uint32)[0] + np.uint32(1)
    successor = np.array([bits.view(np.float32)], dtype=np.float32)
    res_f32 = compute_numerical_error(None, None, None, "float32_one_ulp",
                                      ref_meta=load_numeric_from_array(one),
                                      test_meta=load_numeric_from_array(successor))
    checks.append(res_f32["passed"] and res_f32["max_ulp_seen"] == 1)
    far = np.array([(bits + np.uint32(100)).view(np.float32)], dtype=np.float32)
    res_f32_far = compute_numerical_error(None, None, None, "float32_100_ulps",
                                          ref_meta=load_numeric_from_array(one),
                                          test_meta=load_numeric_from_array(far))
    checks.append(not res_f32_far["passed"])

    report = format_verification_report([res1, res2, res3, res4, res_mixed, res5, res_sign, res_f32, res_f32_far])
    print(report)
    if not all(checks):
        print("\nSelf-test failed.")
        return False
    print("\nSelf-test successfully passed!")
    return True


def load_numeric_from_array(arr: np.ndarray) -> Dict[str, Any]:
    path_dtype = "float32" if arr.dtype == np.float32 else "float64"
    order = "F" if arr.flags.f_contiguous and not arr.flags.c_contiguous else "C"
    logical = np.ascontiguousarray(arr)
    return {"values": [float(x) for x in logical.reshape(-1)], "shape": list(arr.shape),
            "dtype": path_dtype, "order": order}


def main():
    parser = argparse.ArgumentParser(description="Closed-Loop C/C++ to Python Verification Engine")
    parser.add_argument("--self-test", action="store_true", help="Run self-test validation")
    parser.add_argument("--ref", type=str, help="Path to reference C/C++ output (.npy or .txt)")
    parser.add_argument("--test", type=str, help="Path to Python output (.npy or .txt)")
    parser.add_argument("--tol", type=float, default=None, help="relative tolerance (float64 default 1e-12; "
                        "float32 default 8 * 2^-23 when omitted)")
    parser.add_argument("--atol", type=float, default=None, help="absolute tolerance (default 0)")
    parser.add_argument("--max-ulp", type=int, default=None, help="ULP budget (default: ceil(rtol / machine epsilon), "
                        "or 8 for float32 when --tol is omitted)")
    parser.add_argument("--ref-source", help="reference program or source file the --ref dump came from")
    parser.add_argument("--test-source", help="translated program or source file the --test dump came from")
    parser.add_argument("--inputs", help="input deck both programs ran on")
    parser.add_argument("--report", type=str, help="Path to save Markdown report")
    ve.add_cli_options(parser)

    args = parser.parse_args()
    ve.pin_runtime_env()

    if args.self_test:
        success = run_self_test()
        sys.exit(0 if success else 1)

    if not args.ref or not args.test:
        parser.print_help()
        sys.exit(2)                    # exit 1 is reserved for "compared and failed"; 2 means nothing was compared

    try:
        ref_meta, test_meta = load_numeric(args.ref), load_numeric(args.test)
    except (OSError, ValueError) as exc:
        print(f"cpp_python_verifier: cannot read the input files: {exc}", file=sys.stderr)
        sys.exit(2)

    res = compute_numerical_error(None, None, args.tol, "simulation_output", args.atol, args.max_ulp, ref_meta, test_meta)
    if res.get("error") and res["n_points"] == 0 and "must be" in res["error"]:
        print(f"cpp_python_verifier: {res['error']}", file=sys.stderr)
        sys.exit(2)
    report = format_verification_report([res])
    missing = [flag for flag, value in (("--ref-source", args.ref_source), ("--test-source", args.test_source),
                                         ("--inputs", args.inputs)) if not value]
    for flag, value in (("--ref-source", args.ref_source), ("--test-source", args.test_source), ("--inputs", args.inputs)):
        if value and not os.path.isfile(value):
            print(f"cpp_python_verifier: {flag} is not a file: {value}", file=sys.stderr)
            sys.exit(2)
    if missing and res["passed"]:
        print(report)
        print("cpp_python_verifier: a pass must name --ref-source, --test-source and --inputs "
              f"(missing {', '.join(missing)}). Nothing was accepted.", file=sys.stderr)
        sys.exit(2)
    bound = [args.ref, args.test] + [p for p in (args.ref_source, args.test_source, args.inputs) if p]
    base = ve.log_path(args.evidence_dir).parent.parent
    lim = res.get("limits") or {}
    evidence = ve.record_cli(
        args, tool="cpp_python_verifier", plugin="cppbridge", kind="compare", name="simulation_output",
        key="compare:" + "|".join(ve.subject(p, base)["path"] for p in (args.ref, args.test)), passed=res["passed"],
        tolerance={"rtol": lim.get("rtol", args.tol), "atol": lim.get("atol", 0.0), "max_ulp": lim.get("max_ulp", 0)},
        subject_paths=bound,
        detail={"checker_version": CHECKER_VERSION, "n_points": res.get("n_points"), "shape": res.get("shape"),
                "dtype": res.get("dtype"), "ref_order": res.get("ref_order"), "test_order": res.get("test_order"),
                "rel_l2": res["rel_l2"], "rel_linf": res["rel_linf"], "max_ulp_seen": res.get("max_ulp_seen"),
                "signbit_mismatches": res.get("signbit_mismatches"), "worst_index": res.get("max_diff_idx"),
                "worst_ref": res.get("ref_val_at_max"), "worst_test": res.get("test_val_at_max"),
                "worst_allowed": res.get("worst_allowed"), "runtime": ve.pin_runtime_env()})
    if evidence and not evidence.get("error"):
        report += f"\n\nEvidence appended to `{evidence['log']}` (exit status {evidence['exit_status']})."
        if "tolerance_loosened_after_failure" in evidence["flags"]:
            report += "\nThe tolerance is looser than in the previous failed run of this comparison."
        if evidence["withheld"]:
            report += "\n**Verdict withheld**: loosened after a failure on unchanged files. " \
                      "A --justify sentence does not release it; add a tolerance-approvals.json entry."
    print(report)

    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\nReport written to {args.report}")

    sys.exit(ve.finish("cpp_python_verifier", res["passed"], evidence))


if __name__ == "__main__":
    main()
