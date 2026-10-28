#!/usr/bin/env python3
r"""
stencil_analyzer.py - Numerical Discretization Stencil Decompiler.

Performs symbolic Taylor-series expansion on discrete finite difference
and finite volume stencils to reconstruct:
1. The continuous differential operator in LaTeX (e.g., \frac{\partial^2 u}{\partial x^2}).
2. Leading-order truncation error and asymptotic convergence rate O(h^p).
3. Numerical dissipation vs. dispersion properties.
4. Matching against canonical numerical schemes (Central, Upwind, Lax-Wendroff, Leapfrog).
"""

from __future__ import annotations
import math
import sys
import re
import argparse
from typing import Dict, List, Tuple, Any


def factorial(n: int) -> int:
    return math.factorial(n)


def analyze_1d_stencil(
    weights: Dict[int, float],
    dx_power: int = 1,
    max_order: int = 6
) -> Dict[str, Any]:
    r"""
    Expand stencil \sum_{k} w_k u(x + k \Delta x) in Taylor series around x.

    Parameters
    ----------
    weights : Dict[int, float]
        Dictionary mapping integer offset k to coefficient w_k.
        Example: {-1: -0.5, 1: 0.5} for central difference.
    dx_power : int
        Denominator power of \Delta x (e.g. 1 for \Delta x, 2 for \Delta x^2).
    max_order : int
        Maximum derivative order to expand in Taylor series.

    Returns
    -------
    Dict[str, Any]
        Dictionary containing continuous operator, order, truncation error, and LaTeX.
    """
    # Taylor expansion: u(x + k*h) = \sum_{m=0}^M \frac{(k*h)^m}{m!} u^{(m)}(x)
    # Stencil sum: \sum_k w_k u(x + k*h) = \sum_{m=0}^M \left[ \sum_k w_k \frac{k^m}{m!} \right] h^m u^{(m)}(x)

    coeffs = {}
    for m in range(max_order + 1):
        total = 0.0
        for k, w in weights.items():
            total += w * (k ** m)
        coeffs[m] = total / factorial(m)

    # Divide by h^{dx_power}:
    # Effective term for derivative m has power h^{m - dx_power}
    effective_terms = {}
    for m, c in coeffs.items():
        if abs(c) > 1e-12:
            effective_terms[m] = c

    if not effective_terms:
        return {
            "operator_order": 0,
            "continuous_operator": "0",
            "latex_operator": "0",
            "truncation_order": 0,
            "truncation_error_term": "0",
            "is_consistent": False
        }

    # Find the primary target derivative order
    # Typically this is the lowest non-zero order m >= dx_power
    target_m = None
    for m in sorted(effective_terms.keys()):
        if m >= dx_power and abs(effective_terms[m]) > 1e-12:
            target_m = m
            break

    if target_m is None:
        target_m = min(effective_terms.keys())

    target_coeff = effective_terms[target_m]

    # Check for consistency: terms with m < dx_power must be zero!
    spurious_terms = [m for m in effective_terms.keys() if m < dx_power]
    is_consistent = (len(spurious_terms) == 0) and (abs(target_coeff - 1.0) < 0.05 or abs(target_coeff) > 1e-4)

    # Next non-zero term after target_m gives truncation error
    trunc_m = None
    trunc_coeff = None
    for m in sorted(effective_terms.keys()):
        if m > target_m and abs(effective_terms[m]) > 1e-12:
            trunc_m = m
            trunc_coeff = effective_terms[m]
            break

    # Truncation error order in h: p = trunc_m - dx_power
    trunc_order = (trunc_m - dx_power) if trunc_m is not None else 0

    # LaTeX representations
    derivative_names = {
        0: "u",
        1: r"\frac{\partial u}{\partial x}",
        2: r"\frac{\partial^2 u}{\partial x^2}",
        3: r"\frac{\partial^3 u}{\partial x^3}",
        4: r"\frac{\partial^4 u}{\partial x^4}"
    }

    op_latex = derivative_names.get(target_m, f"\\frac{{\\partial^{target_m} u}}{{\\partial x^{target_m}}}")
    if abs(target_coeff - 1.0) > 1e-6:
        op_latex = f"{target_coeff:.3g} {op_latex}"

    # Dissipation vs Dispersion
    nature = "Exact / Higher-order"
    if trunc_m is not None:
        # If the leading error derivative order (trunc_m - target_m) is odd -> dispersion
        # If even -> dissipation (artificial diffusion)
        error_diff = trunc_m - target_m
        if error_diff % 2 == 1:
            nature = f"Dispersive (phase error via d^{trunc_m}u/dx^{trunc_m})"
        else:
            nature = f"Dissipative (artificial diffusion via d^{trunc_m}u/dx^{trunc_m})"

    return {
        "target_derivative_order": target_m,
        "operator_coefficient": target_coeff,
        "continuous_operator": f"d^{target_m}u/dx^{target_m}",
        "latex_operator": op_latex,
        "is_consistent": is_consistent,
        "truncation_order": trunc_order,
        "leading_error_power": f"O(h^{trunc_order})" if trunc_order > 0 else "Exact",
        "leading_error_coefficient": trunc_coeff,
        "error_derivative_order": trunc_m,
        "numerical_nature": nature,
        "taylor_coefficients": {f"d^{m}u/dx^{m}": round(c, 6) for m, c in effective_terms.items()}
    }


# =============================================================================
# 2D Multi-Index Stencil Analyzer
# =============================================================================

def analyze_2d_stencil(
    weights: Dict[Tuple[int, int], float],
    dx_power: int = 2,
    max_order: int = 4
) -> Dict[str, Any]:
    r"""
    Expand 2D stencil \sum_{k_x, k_y} w_{k_x, k_y} u(x + k_x h, y + k_y h) in Taylor series.
    Assumes isotropic grid spacing h_x = h_y = h.
    """
    coeffs: Dict[Tuple[int, int], float] = {}

    for mx in range(max_order + 1):
        for my in range(max_order + 1 - mx):
            total = 0.0
            for (kx, ky), w in weights.items():
                total += w * (kx ** mx) * (ky ** my)
            c = total / (factorial(mx) * factorial(my))
            if abs(c) > 1e-12:
                coeffs[(mx, my)] = c

    # Find effective operator (terms with mx + my == dx_power)
    primary_terms = {k: v for k, v in coeffs.items() if (k[0] + k[1]) == dx_power}
    trunc_terms = {k: v for k, v in coeffs.items() if (k[0] + k[1]) > dx_power}

    # Detect Canonical Operators
    latex_parts = []
    is_laplacian = False
    trunc_order = min([k[0] + k[1] - dx_power for k in trunc_terms.keys()]) if trunc_terms else 0

    c_xx = primary_terms.get((2, 0), 0.0)
    c_yy = primary_terms.get((0, 2), 0.0)
    c_xy = primary_terms.get((1, 1), 0.0)
    c_x = primary_terms.get((1, 0), 0.0)
    c_y = primary_terms.get((0, 1), 0.0)

    if dx_power == 2:
        if abs(c_xx - c_yy) < 1e-5 and abs(c_xx - 1.0) < 1e-5 and abs(c_xy) < 1e-5:
            op_name = "2D Laplacian Operator"
            op_latex = r"\nabla^2 u = \frac{\partial^2 u}{\partial x^2} + \frac{\partial^2 u}{\partial y^2}"
            is_laplacian = True
        elif abs(c_xy - 1.0) < 1e-5 and abs(c_xx) < 1e-5 and abs(c_yy) < 1e-5:
            op_name = "2D Mixed Cross Derivative"
            op_latex = r"\frac{\partial^2 u}{\partial x \partial y}"
        else:
            op_name = "General 2D Second-Order Operator"
            op_latex = f"{c_xx:.2g} \\partial_{{xx}}u + {c_xy:.2g} \\partial_{{xy}}u + {c_yy:.2g} \\partial_{{yy}}u"
    elif dx_power == 1:
        op_name = "2D First-Order Directional / Gradient Operator"
        op_latex = f"{c_x:.2g} \\frac{{\\partial u}}{{\\partial x}} + {c_y:.2g} \\frac{{\\partial u}}{{\\partial y}}"
    else:
        op_name = f"2D Operator (Order {dx_power})"
        op_latex = r"\mathcal{L}_{2D}(u)"

    # Dissipation vs Dispersion for 2D
    nature = "Exact"
    if trunc_terms:
        min_trunc_order = min([k[0] + k[1] for k in trunc_terms.keys()])
        if (min_trunc_order - dx_power) % 2 == 1:
            nature = f"Dispersive (asymmetric phase error, O(h^{trunc_order}))"
        else:
            nature = f"Dissipative (isotropic numerical diffusion, O(h^{trunc_order}))"

    return {
        "operator_name": op_name,
        "latex_operator": op_latex,
        "is_laplacian": is_laplacian,
        "truncation_order": trunc_order,
        "leading_error_power": f"O(h^{trunc_order})" if trunc_order > 0 else "Exact",
        "numerical_nature": nature,
        "taylor_terms": {f"d^{{{mx+my}}}u / (dx^{mx} dy^{my})": round(val, 6) for (mx, my), val in coeffs.items()}
    }


# =============================================================================
# Curvilinear Coordinate Metric Recognizer
# =============================================================================

CURVILINEAR_PATTERNS = [
    {
        "name": "Spherical Coordinates (Radial Diffusion / Heat Equation)",
        "coordinates": "Spherical (r, theta, phi)",
        "metric_factors": "h_r = 1, h_theta = r, h_phi = r * sin(theta)",
        "continuous_pde": r"\frac{1}{r^2} \frac{\partial}{\partial r}\left(r^2 \frac{\partial u}{\partial r}\right) = \frac{\partial^2 u}{\partial r^2} + \frac{2}{r}\frac{\partial u}{\partial r}",
        "domain": "stellar structure / globular clusters / spherically symmetric accretion"
    },
    {
        "name": "Cylindrical Coordinates (Radial Diffusion / Thin Disk)",
        "coordinates": "Cylindrical (R, phi, z)",
        "metric_factors": "h_R = 1, h_phi = R, h_z = 1",
        "continuous_pde": r"\frac{1}{R} \frac{\partial}{\partial R}\left(R \frac{\partial u}{\partial R}\right) = \frac{\partial^2 u}{\partial R^2} + \frac{1}{R}\frac{\partial u}{\partial R}",
        "domain": "accretion disks / protoplanetary disks / galactic rotation"
    }
]


def detect_curvilinear_metric(code_text: str) -> Optional[Dict[str, Any]]:
    r"""Detect whether code implements spherical or cylindrical curvilinear differential operators."""
    code_lower = code_text.lower()
    if ("1/r**2" in code_lower or "1.0 / (r*r)" in code_lower or "2.0/r" in code_lower or "2/r" in code_lower) and ("dr" in code_lower or "diff" in code_lower):
        return CURVILINEAR_PATTERNS[0]
    elif ("1/r" in code_lower or "1.0 / r" in code_lower) and ("dphi" in code_lower or "dz" in code_lower or "disk" in code_lower):
        return CURVILINEAR_PATTERNS[1]
    return None

CANONICAL_SCHEMES = [
    {
        "name": "Standard 2nd-Order Central Difference (1st Derivative)",
        "weights": {-1: -0.5, 1: 0.5},
        "dx_power": 1,
        "latex": r"\frac{u_{i+1} - u_{i-1}}{2\Delta x} \approx \frac{\partial u}{\partial x}",
        "order": 2
    },
    {
        "name": "Standard 2nd-Order Central Difference (Laplacian / 2nd Derivative)",
        "weights": {-1: 1.0, 0: -2.0, 1: 1.0},
        "dx_power": 2,
        "latex": r"\frac{u_{i+1} - 2u_i + u_{i-1}}{\Delta x^2} \approx \frac{\partial^2 u}{\partial x^2}",
        "order": 2
    },
    {
        "name": "1st-Order Upwind / Backward Difference",
        "weights": {-1: -1.0, 0: 1.0},
        "dx_power": 1,
        "latex": r"\frac{u_i - u_{i-1}}{\Delta x} \approx \frac{\partial u}{\partial x}",
        "order": 1
    },
    {
        "name": "1st-Order Forward Difference",
        "weights": {0: -1.0, 1: 1.0},
        "dx_power": 1,
        "latex": r"\frac{u_{i+1} - u_i}{\Delta x} \approx \frac{\partial u}{\partial x}",
        "order": 1
    },
    {
        "name": "4th-Order Central Difference (1st Derivative)",
        "weights": {-2: 1.0/12.0, -1: -2.0/3.0, 1: 2.0/3.0, 2: -1.0/12.0},
        "dx_power": 1,
        "latex": r"\frac{-u_{i+2} + 8u_{i+1} - 8u_{i-1} + u_{i-2}}{12\Delta x} \approx \frac{\partial u}{\partial x}",
        "order": 4
    },
    {
        "name": "4th-Order Central Difference (2nd Derivative)",
        "weights": {-2: -1.0/12.0, -1: 4.0/3.0, 0: -2.5, 1: 4.0/3.0, 2: -1.0/12.0},
        "dx_power": 2,
        "latex": r"\frac{-u_{i+2} + 16u_{i+1} - 30u_i + 16u_{i-1} - u_{i-2}}{12\Delta x^2} \approx \frac{\partial^2 u}{\partial x^2}",
        "order": 4
    }
]


def decompile_code_stencil_expression(expr: str) -> Optional[Dict[str, Any]]:
    r"""
    Inspect a raw discrete code expression from any language (Python, Fortran, C++, Julia, MATLAB)
    and decompile it into its continuous differential operator and truncation error via Taylor expansion.
    """
    clean = expr.strip().lower()

    # Determine denominator power
    dx_pow = 1
    if any(p in clean for p in ("dx*dx", "dx^2", "dx**2", "h*h", "h^2", "h**2", "dr*dr", "dr^2")):
        dx_pow = 2
    elif any(p in clean for p in ("dx^3", "dx**3")):
        dx_pow = 3
    elif any(p in clean for p in ("dx^4", "dx**4")):
        dx_pow = 4

    weights = None

    # Check for 2D 5-point star Laplacian: u[i+1][j] + u[i-1][j] + u[i][j+1] + u[i][j-1] - 4*u[i][j]
    is_2d_star = any(p in clean for p in ("j+1", "j-1")) and any(p in clean for p in ("i+1", "i-1")) and ("4" in clean or "4.0" in clean)
    if is_2d_star:
        w_2d = {(0, 1): 1.0, (0, -1): 1.0, (1, 0): 1.0, (-1, 0): 1.0, (0, 0): -4.0}
        analysis_2d = analyze_2d_stencil(w_2d, dx_power=2)
        analysis_2d["raw_expression"] = expr
        analysis_2d["scheme_name"] = "Standard 5-Point 2D Laplacian Stencil"
        return analysis_2d

    # 1D standard patterns:
    # 1. 2nd-order Laplacian: u[i+1] - 2*u[i] + u[i-1] or slices u[2:] - 2*u[1:-1] + u[:-2]
    has_center_2 = bool(re.search(r'2(?:\.0)?(?:d0)?\s*\*?\s*[a-zA-Z0-9_]+(?:\(|\[|\b)', clean)) and ("2*u[1:-1]" in clean or "2*u[i]" in clean or "2.0*u[i]" in clean or "2.0d0*u(i)" in clean or "2*u" in clean or "2.0*u" in clean)
    if (("i+1" in clean or "2:" in clean) and ("i-1" in clean or ":-2" in clean)) and has_center_2:
        weights = {-1: 1.0, 0: -2.0, 1: 1.0}
        dx_pow = 2
    # 2. Central difference: (u[i+1] - u[i-1]) / (2*dx)
    elif ("i+1" in clean or "1:" in clean) and ("i-1" in clean or ":-1" in clean):
        weights = {-1: -0.5, 1: 0.5}
        dx_pow = 1
    # 3. Forward difference: u[i+1] - u[i]
    elif ("i+1" in clean) and ("i" in clean) and ("-" in clean):
        weights = {0: -1.0, 1: 1.0}
        dx_pow = 1
    # 4. Backward difference: u[i] - u[i-1]
    elif ("i-1" in clean) and ("i" in clean) and ("-" in clean):
        weights = {-1: -1.0, 0: 1.0}
        dx_pow = 1

    if weights:
        analysis = analyze_1d_stencil(weights, dx_power=dx_pow)
        canonical = match_canonical_scheme(weights, dx_pow)
        analysis["raw_expression"] = expr
        analysis["canonical_match"] = canonical
        analysis["scheme_name"] = canonical["name"] if canonical else "Custom Finite Difference Stencil"
        return analysis

    return None


def decompile_stencils_from_metadata(stencils_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    r"""Batch decompile all candidate stencils found in code."""
    decompiled = []
    seen_schemes = set()

    for item in stencils_meta:
        expr = item.get("expression", "")
        res = decompile_code_stencil_expression(expr)
        if res:
            scheme = res.get("scheme_name", "")
            if scheme not in seen_schemes:
                seen_schemes.add(scheme)
                res["line"] = item.get("line", 1)
                decompiled.append(res)

    return decompiled


def match_canonical_scheme(weights: Dict[int, float], dx_power: int) -> Optional[Dict[str, Any]]:
    r"""Match input weights against canonical finite difference stencils."""
    for scheme in CANONICAL_SCHEMES:
        if scheme["dx_power"] != dx_power:
            continue
        sw = scheme["weights"]
        all_keys = set(weights.keys()).union(set(sw.keys()))
        match = True
        for k in all_keys:
            w1 = weights.get(k, 0.0)
            w2 = sw.get(k, 0.0)
            if abs(w1 - w2) > 1e-5:
                match = False
                break
        if match:
            return scheme
    return None


# =============================================================================
# CLI Interface
# =============================================================================

def parse_stencil_string(s: str) -> Tuple[Any, int, bool]:
    r"""
    Parse a stencil string.
    1D: "-1:-0.5, 1:0.5 / dx" or "-1:1, 0:-2, 1:1 / dx^2"
    2D: "(0,1):1, (0,-1):1, (1,0):1, (-1,0):1, (0,0):-4 / dx^2"
    Returns: (weights_dict, dx_power, is_2d)
    """
    dx_power = 1
    if "/" in s:
        parts = s.split("/")
        stencil_part = parts[0]
        denom = parts[1].strip().lower()
        if "^2" in denom or "**2" in denom:
            dx_power = 2
        elif "^3" in denom or "**3" in denom:
            dx_power = 3
        elif "^4" in denom or "**4" in denom:
            dx_power = 4
    else:
        stencil_part = s

    is_2d = "(" in stencil_part

    if is_2d:
        weights_2d = {}
        tokens = re.findall(r'\(([-+]?\d+)\s*,\s*([-+]?\d+)\)\s*:\s*([-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?)', stencil_part)
        for kx_str, ky_str, w_str in tokens:
            weights_2d[(int(kx_str), int(ky_str))] = float(w_str)
        return weights_2d, dx_power, True
    else:
        weights_1d = {}
        tokens = stencil_part.split(",")
        for token in tokens:
            token = token.strip()
            if not token:
                continue
            k_str, w_str = token.split(":")
            weights_1d[int(k_str.strip())] = float(w_str.strip())
        return weights_1d, dx_power, False


def main():
    parser = argparse.ArgumentParser(
        description="theoryExtractor Stencil Decompiler - Reconstruct continuous PDEs from 1D and 2D discrete stencils."
    )
    parser.add_argument(
        "stencil",
        help="Stencil specification. Example: '-1:1, 0:-2, 1:1 / dx^2' or '(0,1):1, (0,-1):1, (1,0):1, (-1,0):1, (0,0):-4 / dx^2'"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output analysis in JSON format."
    )

    args = parser.parse_args()

    try:
        weights, dx_pow, is_2d = parse_stencil_string(args.stencil)
    except Exception as e:
        print(f"Error parsing stencil string: {e}")
        print("1D Format example: '-1:-0.5, 1:0.5 / dx' or '-1:1, 0:-2, 1:1 / dx^2'")
        print("2D Format example: '(0,1):1, (0,-1):1, (1,0):1, (-1,0):1, (0,0):-4 / dx^2'")
        sys.exit(1)

    if is_2d:
        analysis = analyze_2d_stencil(weights, dx_power=dx_pow)
        if args.json:
            import json
            print(json.dumps(analysis, indent=2))
            return

        print("\n[theoryExtractor 2D Stencil Decompiler]")
        print("=" * 80)
        print(f"Input 2D Stencil: {weights} / dx^{dx_pow}")
        print(f"Decompiled Operator:       {analysis['operator_name']}")
        print(f"Continuous LaTeX:          ${analysis['latex_operator']}$")
        print(f"Asymptotic Convergence:    {analysis['leading_error_power']}")
        print(f"Numerical Nature:          {analysis['numerical_nature']}")
        print("\nTaylor Series Coefficients:")
        for term, coeff in analysis["taylor_terms"].items():
            print(f"  {term:<28}: {coeff:+.6f}")
        print("=" * 80 + "\n")
        return

    analysis = analyze_1d_stencil(weights, dx_power=dx_pow)
    canonical = match_canonical_scheme(weights, dx_pow)

    if args.json:
        import json
        out = {"analysis": analysis, "canonical_match": canonical}
        print(json.dumps(out, indent=2))
        return

    print("\n[theoryExtractor 1D Stencil Decompiler]")
    print("=" * 80)
    print(f"Input Stencil: {weights} / dx^{dx_pow}")
    if canonical:
        print(f"Canonical Match: {canonical['name']}")
        print(f"Canonical LaTeX: ${canonical['latex']}$")

    print(f"\nDecompiled Continuous Operator: ${analysis['latex_operator']}$")
    print(f"Consistency Check:             {'PASS (Consistent)' if analysis['is_consistent'] else 'FAIL (Inconsistent)'}")
    print(f"Asymptotic Convergence Order:  {analysis['leading_error_power']}")
    print(f"Numerical Error Behavior:      {analysis['numerical_nature']}")
    print("\nTaylor Series Coefficients:")
    for term, coeff in analysis["taylor_coefficients"].items():
        print(f"  {term:<16}: {coeff:+.6f}")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
