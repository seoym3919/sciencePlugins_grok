#!/usr/bin/env python3
r"""
buckingham_pi.py - Automated Dimensional Analysis and Buckingham Pi-Theorem Engine.

Given a list of physical quantities and constants in a scientific codebase:
1. Assembles the dimensional matrix A in fundamental SI dimensions [M, L, T, Theta, I].
2. Computes the kernel / nullspace ker(A) to find independent dimensionless Pi-groups.
3. Recognizes canonical dimensionless numbers in astrophysics, fluid dynamics, and thermodynamics:
   - Reynolds (Re), Mach (Ma), Courant (CFL), Rayleigh (Ra), Froude (Fr), Prandtl (Pr), Knudsen (Kn).
   - Jeans parameter (R_J), Rossby (Ro), Plasma Beta (beta), Virial parameter (alpha_vir).
"""

from __future__ import annotations
import math
import sys
import argparse
from fractions import Fraction
from typing import List, Dict, Tuple, Any, Optional


# =============================================================================
# Fundamental Dimensional Signatures [M, L, T, Theta, I]
# =============================================================================

DIMENSION_SYMBOLS = ["M", "L", "T", "Theta", "I"]

STANDARD_DIMENSIONS: Dict[str, Dict[str, Any]] = {
    # Geometric & Kinematic
    "length": {"dim": [0, 1, 0, 0, 0], "units": "m", "symbols": ["L", "x", "y", "z", "r", "R", "d", "dx", "dr"]},
    "time": {"dim": [0, 0, 1, 0, 0], "units": "s", "symbols": ["t", "dt", "tau", "period"]},
    "velocity": {"dim": [0, 1, -1, 0, 0], "units": "m s^-1", "symbols": ["v", "u", "w", "c", "c_s", "v_esc", "v_orb"]},
    "acceleration": {"dim": [0, 1, -2, 0, 0], "units": "m s^-2", "symbols": ["a", "g", "acc"]},
    "angular_velocity": {"dim": [0, 0, -1, 0, 0], "units": "s^-1", "symbols": ["omega", "Omega", "freq"]},
    "area": {"dim": [0, 2, 0, 0, 0], "units": "m^2", "symbols": ["A", "area"]},
    "volume": {"dim": [0, 3, 0, 0, 0], "units": "m^3", "symbols": ["V", "vol"]},

    # Dynamic & Thermodynamic
    "mass": {"dim": [1, 0, 0, 0, 0], "units": "kg", "symbols": ["m", "M", "M_sun", "M_earth", "mass"]},
    "density": {"dim": [1, -3, 0, 0, 0], "units": "kg m^-3", "symbols": ["rho", "density"]},
    "force": {"dim": [1, 1, -2, 0, 0], "units": "N", "symbols": ["F", "force"]},
    "pressure": {"dim": [1, -1, -2, 0, 0], "units": "Pa", "symbols": ["P", "p", "pressure"]},
    "energy": {"dim": [1, 2, -2, 0, 0], "units": "J", "symbols": ["E", "U", "V_pot", "T_kin", "energy"]},
    "power": {"dim": [1, 2, -3, 0, 0], "units": "W", "symbols": ["P_pow", "L_lum", "luminosity"]},
    "temperature": {"dim": [0, 0, 0, 1, 0], "units": "K", "symbols": ["T", "temp"]},

    # Transport & Viscous Properties
    "dynamic_viscosity": {"dim": [1, -1, -1, 0, 0], "units": "Pa s", "symbols": ["mu", "visc_dyn"]},
    "kinematic_viscosity": {"dim": [0, 2, -1, 0, 0], "units": "m^2 s^-1", "symbols": ["nu", "visc_kin", "alpha_diff"]},
    "thermal_conductivity": {"dim": [1, 1, -3, -1, 0], "units": "W m^-1 K^-1", "symbols": ["k_th", "kappa_th"]},
    "specific_heat": {"dim": [0, 2, -2, -1, 0], "units": "J kg^-1 K^-1", "symbols": ["c_p", "c_v"]},

    # Fundamental Constants
    "gravitational_constant": {"dim": [-1, 3, -2, 0, 0], "units": "m^3 kg^-1 s^-2", "symbols": ["G", "G_const"]},
    "boltzmann_constant": {"dim": [1, 2, -2, -1, 0], "units": "J K^-1", "symbols": ["k_B", "k_boltzmann"]},
    "planck_constant": {"dim": [1, 2, -1, 0, 0], "units": "J s", "symbols": ["h", "hbar"]},
    "stefan_boltzmann": {"dim": [1, 0, -3, -4, 0], "units": "W m^-2 K^-4", "symbols": ["sigma_sb", "sigma_SB"]},

    # Electromagnetism
    "charge": {"dim": [0, 0, 1, 0, 1], "units": "C", "symbols": ["q", "e", "charge"]},
    "electric_field": {"dim": [1, 1, -3, 0, -1], "units": "V m^-1", "symbols": ["E_field"]},
    "magnetic_field": {"dim": [1, 0, -2, 0, -1], "units": "T", "symbols": ["B", "B_field"]}
}


# =============================================================================
# Canonical Non-Dimensional Numbers in Computational Physics & Astronomy
# =============================================================================

KNOWN_PI_GROUPS = [
    {
        "name": "Reynolds Number",
        "symbol": "Re",
        "latex": r"\text{Re} = \frac{\rho U L}{\mu} = \frac{U L}{\nu}",
        "domain": "fluid mechanics",
        "interpretation": "Ratio of inertial forces to viscous forces"
    },
    {
        "name": "Mach Number",
        "symbol": "Ma",
        "latex": r"\text{Ma} = \frac{v}{c_s}",
        "domain": "gas dynamics / acoustics",
        "interpretation": "Ratio of flow speed to local speed of sound"
    },
    {
        "name": "Courant-Friedrichs-Lewy Number",
        "symbol": "CFL",
        "latex": r"\text{CFL} = \frac{u \Delta t}{\Delta x}",
        "domain": "hyperbolic PDEs / numerical stability",
        "interpretation": "Ratio of numerical advective domain to physical wave speed"
    },
    {
        "name": "Froude Number",
        "symbol": "Fr",
        "latex": r"\text{Fr} = \frac{U}{\sqrt{g L}}",
        "domain": "free-surface hydrodynamics",
        "interpretation": "Ratio of flow inertia to external gravitational field"
    },
    {
        "name": "Rayleigh Number",
        "symbol": "Ra",
        "latex": r"\text{Ra} = \frac{g \beta \Delta T L^3}{\nu \alpha}",
        "domain": "buoyancy-driven convection / stellar envelopes",
        "interpretation": "Ratio of buoyancy forces to thermal/viscous dissipation"
    },
    {
        "name": "Prandtl Number",
        "symbol": "Pr",
        "latex": r"\text{Pr} = \frac{\nu}{\alpha} = \frac{\mu c_p}{k}",
        "domain": "convective heat transfer",
        "interpretation": "Ratio of momentum diffusivity to thermal diffusivity"
    },
    {
        "name": "Knudsen Number",
        "symbol": "Kn",
        "latex": r"\text{Kn} = \frac{\lambda}{L}",
        "domain": "kinetic theory / rarefied gas dynamics",
        "interpretation": "Ratio of molecular mean free path to physical scale length"
    },
    {
        "name": "Rossby Number",
        "symbol": "Ro",
        "latex": r"\text{Ro} = \frac{U}{2 \Omega L}",
        "domain": "astrophysical geophysical fluid dynamics",
        "interpretation": "Ratio of inertial force to Coriolis rotational force"
    },
    {
        "name": "Plasma Beta",
        "symbol": "beta",
        "latex": r"\beta = \frac{8\pi P}{B^2} = \frac{P_{\text{thermal}}}{P_{\text{magnetic}}}",
        "domain": "magnetohydrodynamics (MHD) / astrophysics",
        "interpretation": "Ratio of plasma thermal gas pressure to magnetic field pressure"
    },
    {
        "name": "Jeans Length Ratio",
        "symbol": "L / R_J",
        "latex": r"\frac{L}{R_J} = L \sqrt{\frac{G \rho}{c_s^2}}",
        "domain": "star formation / gravitational instability",
        "interpretation": "Ratio of cloud size to critical Jeans gravitational collapse scale"
    },
    {
        "name": "Virial Parameter",
        "symbol": "alpha_vir",
        "latex": r"\alpha_{\text{vir}} = \frac{5 \sigma_v^2 R}{G M}",
        "domain": "molecular clouds / cluster dynamics",
        "interpretation": "Ratio of kinetic energy to gravitational binding energy"
    },
    {
        "name": "Fresnel Number",
        "symbol": "N_F",
        "latex": r"N_F = \frac{a^2}{\lambda L}",
        "domain": "optics / diffraction",
        "interpretation": "Diffraction regime indicator (N_F << 1 Fraunhofer far-field, N_F >= 1 Fresnel near-field)"
    },
    {
        "name": "Optical Focal Ratio / F-Number",
        "symbol": "F/#",
        "latex": r"N = \frac{f}{D}",
        "domain": "optics / imaging systems / photography",
        "interpretation": "Ratio of optical system focal length to entrance pupil diameter"
    },
    {
        "name": "Optical Depth / Attenuation Parameter",
        "symbol": "tau",
        "latex": r"\tau = \kappa \rho L = \int \alpha_\nu \, ds",
        "domain": "radiative transfer / atmospheric optics",
        "interpretation": "Dimensionless measure of opacity and electromagnetic radiation attenuation"
    },
    {
        "name": "Normalized Difference Spectral Ratio (NDVI)",
        "symbol": "NDVI",
        "latex": r"\Pi_{\text{NDVI}} = \frac{\rho_2 - \rho_1}{\rho_2 + \rho_1}",
        "domain": "remote sensing / spectral radiometry",
        "interpretation": "Dimensionless normalized difference of multispectral reflectances"
    },
    {
        "name": "Point Source Transmission (PST)",
        "symbol": "PST",
        "latex": r"\text{PST}(\theta) = \frac{E_{\text{det}}(\theta)}{E_{\text{inc}}(\theta)}",
        "domain": "optics / straylight / space telescopes",
        "interpretation": "Dimensionless off-axis attenuation factor from entrance aperture to focal plane detector"
    },
    {
        "name": "Earth Orbital View Factor",
        "symbol": "F_view",
        "latex": r"F_{\text{nadir}} = \left( \frac{R_\oplus}{R_\oplus + h} \right)^2",
        "domain": "astrophysics / earthshine / satellite thermal control",
        "interpretation": "Dimensionless radiative view factor from nadir spacecraft surface to Earth disc"
    },
    {
        "name": "Total Integrated Scatter (TIS)",
        "symbol": "TIS",
        "latex": r"\text{TIS} = \left( \frac{4\pi \sigma_{\text{rms}} \cos\theta}{\lambda} \right)^2",
        "domain": "optics / mirror scattering / straylight",
        "interpretation": "Fraction of specular beam scattered into non-specular diffuse angles by micro-roughness"
    }
]


# =============================================================================
# Exact Rational Linear Algebra for Nullspace (Kernel)
# =============================================================================

def lookup_dimension(name: str) -> Optional[List[int]]:
    r"""Look up the dimensional vector [M, L, T, Theta, I] for a symbol or name."""
    name_clean = name.strip()
    for category, data in STANDARD_DIMENSIONS.items():
        if name_clean in data["symbols"] or name_clean.lower() == category:
            return data["dim"]
    return None


def rref_rational(matrix: List[List[Fraction]]) -> Tuple[List[List[Fraction]], List[int]]:
    r"""Compute Reduced Row Echelon Form (RREF) of a rational matrix."""
    if not matrix or not matrix[0]:
        return matrix, []

    A = [row[:] for row in matrix]
    nrows = len(A)
    ncols = len(A[0])
    pivot_cols = []
    r = 0

    for c in range(ncols):
        if r >= nrows:
            break
        # Find pivot in column c
        pivot = r
        while pivot < nrows and A[pivot][c] == 0:
            pivot += 1
        if pivot == nrows:
            continue

        # Swap rows
        A[r], A[pivot] = A[pivot], A[r]

        # Normalize pivot row
        pv_val = A[r][c]
        A[r] = [val / pv_val for val in A[r]]

        # Eliminate other rows
        for i in range(nrows):
            if i != r and A[i][c] != 0:
                factor = A[i][c]
                A[i] = [A[i][j] - factor * A[r][j] for j in range(ncols)]

        pivot_cols.append(c)
        r += 1

    return A, pivot_cols


def compute_nullspace(matrix: List[List[int]]) -> List[List[int]]:
    r"""Compute integer basis vectors for the nullspace of an integer matrix."""
    nrows = len(matrix)
    ncols = len(matrix[0])

    # Convert to Fraction
    A_frac = [[Fraction(matrix[i][j]) for j in range(ncols)] for i in range(nrows)]
    R, pivot_cols = rref_rational(A_frac)

    free_cols = [c for c in range(ncols) if c not in pivot_cols]
    null_basis = []

    for free_c in free_cols:
        vec = [Fraction(0)] * ncols
        vec[free_c] = Fraction(1)
        for r_idx, piv_c in enumerate(pivot_cols):
            vec[piv_c] = -R[r_idx][free_c]

        # Convert to smallest integers
        denoms = [f.denominator for f in vec]
        # LCM of denominators
        lcm_val = 1
        for d in denoms:
            lcm_val = (lcm_val * d) // math.gcd(lcm_val, d)

        int_vec = [int(f * lcm_val) for f in vec]

        # Reduce by GCD
        gcd_val = 0
        for x in int_vec:
            gcd_val = math.gcd(gcd_val, abs(x))
        if gcd_val > 1:
            int_vec = [x // gcd_val for x in int_vec]

        # Ensure first non-zero is positive
        for x in int_vec:
            if x != 0:
                if x < 0:
                    int_vec = [-val for val in int_vec]
                break

        null_basis.append(int_vec)

    return null_basis


def format_pi_group(symbols: List[str], exponents: List[int]) -> Tuple[str, str]:
    r"""Format a Pi group as a plain string and LaTeX expression."""
    numerators = []
    denominators = []

    for sym, exp in zip(symbols, exponents):
        if exp == 0:
            continue
        elif exp > 0:
            if exp == 1:
                numerators.append(sym)
            else:
                numerators.append(f"{sym}^{exp}")
        else:
            abs_exp = -exp
            if abs_exp == 1:
                denominators.append(sym)
            else:
                denominators.append(f"{sym}^{abs_exp}")

    num_str = " * ".join(numerators) if numerators else "1"
    den_str = " * ".join(denominators) if denominators else ""

    plain_expr = f"{num_str} / ({den_str})" if denominators else num_str

    # LaTeX expression
    num_latex = " ".join(numerators) if numerators else "1"
    if denominators:
        den_latex = " ".join(denominators)
        latex_expr = f"\\frac{{{num_latex}}}{{{den_latex}}}"
    else:
        latex_expr = num_latex

    return plain_expr, latex_expr


# =============================================================================
# Core Analysis Engine
# =============================================================================

def analyze_dimensions(variables: List[str]) -> Dict[str, Any]:
    r"""Perform Buckingham Pi dimensional analysis on a list of variable names/symbols."""
    recognized_vars = []
    unrecognized_vars = []
    dim_matrix = [[] for _ in range(5)]

    for v in variables:
        dim = lookup_dimension(v)
        if dim is not None:
            recognized_vars.append(v)
            for row_idx in range(5):
                dim_matrix[row_idx].append(dim[row_idx])
        else:
            unrecognized_vars.append(v)

    if not recognized_vars:
        return {
            "error": "No recognized physical variables supplied.",
            "unrecognized": unrecognized_vars
        }

    # Compute nullspace
    null_vectors = compute_nullspace(dim_matrix)
    n_vars = len(recognized_vars)
    n_dims = 5
    rank = n_vars - len(null_vectors)

    pi_groups = []
    for idx, vec in enumerate(null_vectors, 1):
        plain_str, latex_str = format_pi_group(recognized_vars, vec)
        pi_groups.append({
            "index": idx,
            "exponents": vec,
            "plain_formula": plain_str,
            "latex_formula": latex_str
        })

    # Check for known canonical matches
    matched_canonical = []
    recog_set = set(recognized_vars)
    for kg in KNOWN_PI_GROUPS:
        # Simple heuristic check based on symbol overlap
        if kg["symbol"] == "Re" and len({"U", "v", "L", "rho", "mu"}.intersection(recog_set)) >= 3:
            matched_canonical.append(kg)
        elif kg["symbol"] == "Ma" and ({"v", "c_s"}.issubset(recog_set) or {"u", "c_s"}.issubset(recog_set)):
            matched_canonical.append(kg)
        elif kg["symbol"] == "CFL" and {"u", "dt", "dx"}.issubset(recog_set):
            matched_canonical.append(kg)
        elif kg["symbol"] == "beta" and {"P", "B"}.issubset(recog_set):
            matched_canonical.append(kg)
        elif "Jeans" in kg["name"] and {"G", "rho", "c_s"}.issubset(recog_set):
            matched_canonical.append(kg)

    return {
        "variables": recognized_vars,
        "unrecognized": unrecognized_vars,
        "n_variables": n_vars,
        "dimensional_rank": rank,
        "num_pi_groups": len(pi_groups),
        "pi_groups": pi_groups,
        "matched_canonical_numbers": matched_canonical
    }


# =============================================================================
# CLI Interface
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="theoryExtractor Buckingham Pi Engine - Deduce dimensionless groups and non-dimensional scaling."
    )
    parser.add_argument(
        "variables", nargs="+",
        help="List of physical variable or constant symbols (e.g. rho v L mu G M r dt dx)."
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output results in JSON format."
    )

    args = parser.parse_args()
    results = analyze_dimensions(args.variables)

    if args.json:
        import json
        print(json.dumps(results, indent=2))
        return

    if "error" in results:
        print(f"Error: {results['error']}")
        sys.exit(1)

    print("\n" + "=" * 80)
    print(" [theoryExtractor] Buckingham Pi Dimensional Analysis & Non-Dimensional Groups")
    print("=" * 80)
    print(f"Physical Variables Analyzed: {', '.join(results['variables'])}")
    if results['unrecognized']:
        print(f"Unrecognized Symbols:       {', '.join(results['unrecognized'])}")
    print(f"Dimensional Matrix Rank:    {results['dimensional_rank']} (Fundamental SI bases)")
    print(f"Independent Pi Groups:      {results['num_pi_groups']}\n")

    print("-" * 80)
    print("Deduce Dimensionless Groups:")
    print("-" * 80)
    for pi in results["pi_groups"]:
        print(f"  Pi_{pi['index']} = {pi['plain_formula']}")
        print(f"       LaTeX: $\\Pi_{{{pi['index']}}} = {pi['latex_formula']}$")

    if results["matched_canonical_numbers"]:
        print("\n" + "-" * 80)
        print("Recognized Canonical Dimensionless Numbers in Astrophysical / Fluid Context:")
        print("-" * 80)
        for kg in results["matched_canonical_numbers"]:
            print(f"- {kg['name']} ({kg['symbol']}):")
            print(f"  LaTeX: ${kg['latex']}$")
            print(f"  Physics Domain: {kg['domain']}")
            print(f"  Meaning: {kg['interpretation']}\n")

    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
