#!/usr/bin/env python3
r"""
constant_matcher.py - Physical, Astronomical, and Mathematical Constant Identifier.

Scans code files or literal values to reverse engineer physical constants,
astronomical parameters, unit conversions, and dimensionless scaling factors.

Database sources:
- CODATA 2022 recommended values of fundamental physical constants.
- IAU 2015 resolution B3 / astronomical system of units.
"""

from __future__ import annotations
import re
import math
import sys
import argparse
from typing import List, Dict, Any, Optional, Tuple


# =============================================================================
# Constant Database
# =============================================================================

CONSTANTS_DB = [
    # Fundamental Physical Constants (CODATA 2022)
    {
        "name": "Speed of light in vacuum",
        "symbol": "c",
        "latex": "c",
        "value": 299792458.0,
        "units": "m s^-1",
        "category": "fundamental",
        "domain": "electrodynamics / relativity"
    },
    {
        "name": "Speed of light in vacuum (cgs)",
        "symbol": "c_cgs",
        "latex": "c",
        "value": 2.99792458e10,
        "units": "cm s^-1",
        "category": "fundamental",
        "domain": "electrodynamics / relativity"
    },
    {
        "name": "Newtonian constant of gravitation (SI)",
        "symbol": "G",
        "latex": "G",
        "value": 6.67430e-11,
        "units": "m^3 kg^-1 s^-2",
        "category": "fundamental",
        "domain": "gravitation / astrophysics"
    },
    {
        "name": "Newtonian constant of gravitation (cgs)",
        "symbol": "G_cgs",
        "latex": "G",
        "value": 6.67430e-8,
        "units": "dyn cm^2 g^-2",
        "category": "fundamental",
        "domain": "gravitation / astrophysics"
    },
    {
        "name": "Planck constant (SI)",
        "symbol": "h",
        "latex": "h",
        "value": 6.62607015e-34,
        "units": "J s",
        "category": "fundamental",
        "domain": "quantum mechanics"
    },
    {
        "name": "Planck constant (cgs)",
        "symbol": "h_cgs",
        "latex": "h",
        "value": 6.62607015e-27,
        "units": "erg s",
        "category": "fundamental",
        "domain": "quantum mechanics"
    },
    {
        "name": "Reduced Planck constant (SI)",
        "symbol": "hbar",
        "latex": r"\hbar",
        "value": 1.054571817e-34,
        "units": "J s",
        "category": "fundamental",
        "domain": "quantum mechanics"
    },
    {
        "name": "Reduced Planck constant (cgs)",
        "symbol": "hbar_cgs",
        "latex": r"\hbar",
        "value": 1.054571817e-27,
        "units": "erg s",
        "category": "fundamental",
        "domain": "quantum mechanics"
    },
    {
        "name": "Boltzmann constant (SI)",
        "symbol": "k_B",
        "latex": "k_B",
        "value": 1.380649e-23,
        "units": "J K^-1",
        "category": "fundamental",
        "domain": "thermodynamics / statistical mechanics"
    },
    {
        "name": "Boltzmann constant (cgs)",
        "symbol": "k_B_cgs",
        "latex": "k_B",
        "value": 1.380649e-16,
        "units": "erg K^-1",
        "category": "fundamental",
        "domain": "thermodynamics / statistical mechanics"
    },
    {
        "name": "Stefan-Boltzmann constant (SI)",
        "symbol": "sigma_sb",
        "latex": r"\sigma_{\text{SB}}",
        "value": 5.670374419e-8,
        "units": "W m^-2 K^-4",
        "category": "fundamental",
        "domain": "radiation / stellar atmospheres"
    },
    {
        "name": "Stefan-Boltzmann constant (cgs)",
        "symbol": "sigma_sb_cgs",
        "latex": r"\sigma_{\text{SB}}",
        "value": 5.670374419e-5,
        "units": "erg cm^-2 s^-1 K^-4",
        "category": "fundamental",
        "domain": "radiation / stellar atmospheres"
    },
    {
        "name": "Radiation constant a = 4*sigma/c (SI)",
        "symbol": "a_rad",
        "latex": "a = 4\\sigma/c",
        "value": 7.56573325e-16,
        "units": "J m^-3 K^-4",
        "category": "fundamental",
        "domain": "radiation / astrophysics"
    },
    {
        "name": "Radiation constant a = 4*sigma/c (cgs)",
        "symbol": "a_rad_cgs",
        "latex": "a = 4\\sigma/c",
        "value": 7.56573325e-15,
        "units": "erg cm^-3 K^-4",
        "category": "fundamental",
        "domain": "radiation / astrophysics"
    },
    {
        "name": "Elementary charge (SI)",
        "symbol": "e",
        "latex": "e",
        "value": 1.602176634e-19,
        "units": "C",
        "category": "fundamental",
        "domain": "electrodynamics"
    },
    {
        "name": "Elementary charge (esu/cgs)",
        "symbol": "e_esu",
        "latex": "e",
        "value": 4.8032047e-10,
        "units": "esu / statC",
        "category": "fundamental",
        "domain": "plasma / atomic physics"
    },
    {
        "name": "Electron mass (SI)",
        "symbol": "m_e",
        "latex": "m_e",
        "value": 9.1093837e-31,
        "units": "kg",
        "category": "atomic",
        "domain": "quantum / atomic physics"
    },
    {
        "name": "Electron mass (cgs)",
        "symbol": "m_e_cgs",
        "latex": "m_e",
        "value": 9.1093837e-28,
        "units": "g",
        "category": "atomic",
        "domain": "quantum / atomic physics"
    },
    {
        "name": "Proton mass (SI)",
        "symbol": "m_p",
        "latex": "m_p",
        "value": 1.67262192e-27,
        "units": "kg",
        "category": "atomic",
        "domain": "nuclear / astrophysics"
    },
    {
        "name": "Proton mass (cgs)",
        "symbol": "m_p_cgs",
        "latex": "m_p",
        "value": 1.67262192e-24,
        "units": "g",
        "category": "atomic",
        "domain": "nuclear / astrophysics"
    },
    {
        "name": "Neutron mass (SI)",
        "symbol": "m_n",
        "latex": "m_n",
        "value": 1.6749275e-27,
        "units": "kg",
        "category": "atomic",
        "domain": "nuclear physics"
    },
    {
        "name": "Atomic mass unit (dalton, SI)",
        "symbol": "u",
        "latex": "u",
        "value": 1.6605390666e-27,
        "units": "kg",
        "category": "atomic",
        "domain": "chemistry / nuclear physics"
    },
    {
        "name": "Avogadro constant",
        "symbol": "N_A",
        "latex": "N_A",
        "value": 6.02214076e23,
        "units": "mol^-1",
        "category": "fundamental",
        "domain": "chemistry / thermodynamics"
    },
    {
        "name": "Molar gas constant",
        "symbol": "R_gas",
        "latex": "R",
        "value": 8.314462618,
        "units": "J mol^-1 K^-1",
        "category": "thermodynamics",
        "domain": "gas dynamics"
    },
    {
        "name": "Molar gas constant (cgs)",
        "symbol": "R_gas_cgs",
        "latex": "R",
        "value": 8.314462618e7,
        "units": "erg mol^-1 K^-1",
        "category": "thermodynamics",
        "domain": "gas dynamics"
    },
    {
        "name": "Fine-structure constant",
        "symbol": "alpha",
        "latex": r"\alpha",
        "value": 0.0072973525693,
        "units": "dimensionless",
        "category": "fundamental",
        "domain": "QED / atomic physics"
    },
    {
        "name": "Inverse fine-structure constant",
        "symbol": "1/alpha",
        "latex": r"1/\alpha",
        "value": 137.035999084,
        "units": "dimensionless",
        "category": "fundamental",
        "domain": "QED / atomic physics"
    },
    {
        "name": "Thomson scattering cross section (SI)",
        "symbol": "sigma_T",
        "latex": r"\sigma_T",
        "value": 6.6524587e-29,
        "units": "m^2",
        "category": "atomic",
        "domain": "radiative transfer / astrophysics"
    },
    {
        "name": "Thomson scattering cross section (cgs)",
        "symbol": "sigma_T_cgs",
        "latex": r"\sigma_T",
        "value": 6.6524587e-25,
        "units": "cm^2",
        "category": "atomic",
        "domain": "radiative transfer / astrophysics"
    },
    {
        "name": "Standard acceleration of gravity",
        "symbol": "g_0",
        "latex": "g_0",
        "value": 9.80665,
        "units": "m s^-2",
        "category": "terrestrial",
        "domain": "mechanics / fluid statics"
    },
    {
        "name": "Standard atmosphere pressure",
        "symbol": "P_0",
        "latex": "P_0",
        "value": 101325.0,
        "units": "Pa",
        "category": "terrestrial",
        "domain": "gas dynamics / thermodynamics"
    },

    # Astronomical Constants (IAU 2015 / Astropy / NASA)
    {
        "name": "Solar mass (SI)",
        "symbol": "M_sun",
        "latex": r"M_\odot",
        "value": 1.98847e30,
        "units": "kg",
        "category": "astronomical",
        "domain": "stellar astrophysics"
    },
    {
        "name": "Solar mass (cgs)",
        "symbol": "M_sun_cgs",
        "latex": r"M_\odot",
        "value": 1.98847e33,
        "units": "g",
        "category": "astronomical",
        "domain": "stellar astrophysics"
    },
    {
        "name": "Solar radius (SI)",
        "symbol": "R_sun",
        "latex": r"R_\odot",
        "value": 6.957e8,
        "units": "m",
        "category": "astronomical",
        "domain": "stellar astrophysics"
    },
    {
        "name": "Solar radius (cgs)",
        "symbol": "R_sun_cgs",
        "latex": r"R_\odot",
        "value": 6.957e10,
        "units": "cm",
        "category": "astronomical",
        "domain": "stellar astrophysics"
    },
    {
        "name": "Solar luminosity (SI)",
        "symbol": "L_sun",
        "latex": r"L_\odot",
        "value": 3.828e26,
        "units": "W",
        "category": "astronomical",
        "domain": "stellar astrophysics"
    },
    {
        "name": "Solar luminosity (cgs)",
        "symbol": "L_sun_cgs",
        "latex": r"L_\odot",
        "value": 3.828e33,
        "units": "erg s^-1",
        "category": "astronomical",
        "domain": "stellar astrophysics"
    },
    {
        "name": "Astronomical Unit (SI)",
        "symbol": "AU",
        "latex": r"\text{AU}",
        "value": 1.495978707e11,
        "units": "m",
        "category": "astronomical",
        "domain": "celestial mechanics / planetary science"
    },
    {
        "name": "Astronomical Unit (cgs)",
        "symbol": "AU_cgs",
        "latex": r"\text{AU}",
        "value": 1.495978707e13,
        "units": "cm",
        "category": "astronomical",
        "domain": "celestial mechanics / planetary science"
    },
    {
        "name": "Parsec (SI)",
        "symbol": "pc",
        "latex": r"\text{pc}",
        "value": 3.085677581e16,
        "units": "m",
        "category": "astronomical",
        "domain": "galactic astronomy / cosmology"
    },
    {
        "name": "Parsec (cgs)",
        "symbol": "pc_cgs",
        "latex": r"\text{pc}",
        "value": 3.085677581e18,
        "units": "cm",
        "category": "astronomical",
        "domain": "galactic astronomy / cosmology"
    },
    {
        "name": "Light year (SI)",
        "symbol": "ly",
        "latex": r"\text{ly}",
        "value": 9.460730472e15,
        "units": "m",
        "category": "astronomical",
        "domain": "astrophysics"
    },
    {
        "name": "Earth mass (SI)",
        "symbol": "M_earth",
        "latex": r"M_\oplus",
        "value": 5.9722e24,
        "units": "kg",
        "category": "astronomical",
        "domain": "geophysics / planetary science"
    },
    {
        "name": "Earth equatorial radius (SI)",
        "symbol": "R_earth",
        "latex": r"R_\oplus",
        "value": 6.378137e6,
        "units": "m",
        "category": "astronomical",
        "domain": "geophysics / planetary science"
    },
    {
        "name": "Jupiter mass (SI)",
        "symbol": "M_jup",
        "latex": r"M_{\text{Jup}}",
        "value": 1.89813e27,
        "units": "kg",
        "category": "astronomical",
        "domain": "exoplanets / planetary science"
    },
    {
        "name": "Julian year in seconds",
        "symbol": "yr_julian",
        "latex": r"t_{\text{yr}}",
        "value": 31557600.0,
        "units": "s",
        "category": "astronomical",
        "domain": "orbital time scale"
    },
    {
        "name": "Sidereal day in seconds",
        "symbol": "day_sidereal",
        "latex": r"t_{\text{day}}",
        "value": 86164.0905,
        "units": "s",
        "category": "astronomical",
        "domain": "celestial rotation"
    },
    {
        "name": "Standard solar day in seconds",
        "symbol": "day_solar",
        "latex": r"t_{\text{day}}",
        "value": 86400.0,
        "units": "s",
        "category": "astronomical",
        "domain": "mechanics / time scale"
    },

    # Radiometry, Optics, Remote Sensing, & Astronomical Observation Constants
    {
        "name": "Wien displacement constant (wavelength)",
        "symbol": "b_wien",
        "latex": "b",
        "value": 2.897771955e-3,
        "units": "m K",
        "category": "fundamental",
        "domain": "radiometry / astrophysics"
    },
    {
        "name": "Total solar irradiance / Solar constant S_0",
        "symbol": "S_0",
        "latex": "S_0",
        "value": 1361.0,
        "units": "W m^-2",
        "category": "astronomical",
        "domain": "remote sensing / solar physics"
    },
    {
        "name": "Jansky spectral flux density unit (SI)",
        "symbol": "Jy",
        "latex": r"\text{Jy}",
        "value": 1.0e-26,
        "units": "W m^-2 Hz^-1",
        "category": "astronomical",
        "domain": "radio astronomy / observational astronomy"
    },
    {
        "name": "AB magnitude zero-point spectral flux density (SI)",
        "symbol": "f_nu_AB",
        "latex": r"f_{\nu, 0}^{\text{AB}}",
        "value": 3.631e-23,
        "units": "W m^-2 Hz^-1",
        "category": "astronomical",
        "domain": "astronomical observations / photometry"
    },
    {
        "name": "Rayleigh circular aperture diffraction factor (1.21966989)",
        "symbol": "rayleigh_factor",
        "latex": r"1.21966989 \dots",
        "value": 1.2196698917112998,
        "units": "dimensionless",
        "category": "optical",
        "domain": "optics / diffraction"
    },
    {
        "name": "Standard refractive index of air at STP",
        "symbol": "n_air",
        "latex": "n_{\\text{air}}",
        "value": 1.000293,
        "units": "dimensionless",
        "category": "optical",
        "domain": "optics / atmospheric refraction"
    },
    {
        "name": "Hubble constant H_0 (Planck 2018, s^-1)",
        "symbol": "H_0",
        "latex": "H_0",
        "value": 2.184e-18,
        "units": "s^-1",
        "category": "cosmological",
        "domain": "cosmology / observational astrophysics"
    },
    {
        "name": "Standard acceleration due to Earth gravity",
        "symbol": "g_0",
        "latex": "g_0",
        "value": 9.80665,
        "units": "m s^-2",
        "category": "geodetic",
        "domain": "geophysics / remote sensing"
    },
    # Earthshine & Straylight Optomechanical Constants
    {
        "name": "Planet Earth average Bond albedo",
        "symbol": "A_earth",
        "latex": r"A_\oplus",
        "value": 0.306,
        "units": "dimensionless",
        "category": "astronomical",
        "domain": "earthshine / planetary radiometry"
    },
    {
        "name": "Planet Earth effective radiating temperature",
        "symbol": "T_eff_earth",
        "latex": r"T_{\text{eff},\oplus}",
        "value": 255.0,
        "units": "K",
        "category": "planetary",
        "domain": "earthshine / thermal infrared"
    },
    {
        "name": "Planet Earth thermal infrared radiant exitance M_IR",
        "symbol": "M_IR_earth",
        "latex": r"M_{\text{IR},\oplus}",
        "value": 239.0,
        "units": "W m^-2",
        "category": "planetary",
        "domain": "earthshine / thermal infrared"
    },
    {
        "name": "Mean Earth-Moon center-to-center distance",
        "symbol": "d_EM",
        "latex": r"d_{\text{EM}}",
        "value": 3.844e8,
        "units": "m",
        "category": "astronomical",
        "domain": "astrometry / lunar earthshine"
    },
    {
        "name": "Space telescope super-polished mirror micro-roughness (1 nm)",
        "symbol": "sigma_rms_mirror",
        "latex": r"\sigma_{\text{rms}}",
        "value": 1.0e-9,
        "units": "m",
        "category": "optical",
        "domain": "optics / straylight / TIS"
    },

    # Mathematical Constants & Standard Geometric Factors
    {
        "name": "Archimedes' constant pi",
        "symbol": "pi",
        "latex": r"\pi",
        "value": math.pi,
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "geometry / analysis"
    },
    {
        "name": "Two pi (tau / circle angle)",
        "symbol": "2*pi",
        "latex": r"2\pi",
        "value": 2.0 * math.pi,
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "angular frequency / circles"
    },
    {
        "name": "Four pi (sphere solid angle)",
        "symbol": "4*pi",
        "latex": r"4\pi",
        "value": 4.0 * math.pi,
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "spherical flux / solid angle"
    },
    {
        "name": "Four-thirds pi (sphere volume coefficient)",
        "symbol": "(4/3)*pi",
        "latex": r"\frac{4}{3}\pi",
        "value": (4.0 / 3.0) * math.pi,
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "sphere volume"
    },
    {
        "name": "Pi over two",
        "symbol": "pi/2",
        "latex": r"\pi/2",
        "value": math.pi / 2.0,
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "quadrature / trigonometry"
    },
    {
        "name": "Square root of 2",
        "symbol": "sqrt(2)",
        "latex": r"\sqrt{2}",
        "value": math.sqrt(2.0),
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "geometry"
    },
    {
        "name": "One over square root of 2",
        "symbol": "1/sqrt(2)",
        "latex": r"1/\sqrt{2}",
        "value": 1.0 / math.sqrt(2.0),
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "RMS / normalization"
    },
    {
        "name": "Square root of 4*pi (Gaussian/spherical)",
        "symbol": "sqrt(4*pi)",
        "latex": r"\sqrt{4\pi}",
        "value": math.sqrt(4.0 * math.pi),
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "spherical harmonics normalization"
    },
    {
        "name": "One over square root of 2*pi (Gaussian normalizer)",
        "symbol": "1/sqrt(2*pi)",
        "latex": r"1/\sqrt{2\pi}",
        "value": 1.0 / math.sqrt(2.0 * math.pi),
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "normal distribution / Fourier transform"
    },
    {
        "name": "Euler's number e",
        "symbol": "e_base",
        "latex": "e",
        "value": math.e,
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "exponential growth"
    },
    {
        "name": "Natural logarithm of 2",
        "symbol": "ln(2)",
        "latex": r"\ln(2)",
        "value": math.log(2.0),
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "half-life / information entropy"
    },
    {
        "name": "Euler-Mascheroni constant",
        "symbol": "gamma_euler",
        "latex": r"\gamma_E",
        "value": 0.5772156649015329,
        "units": "dimensionless",
        "category": "mathematical",
        "domain": "analysis / asymptotics"
    },
    {
        "name": "Degrees to radians factor",
        "symbol": "deg_to_rad",
        "latex": r"\pi/180",
        "value": math.pi / 180.0,
        "units": "rad deg^-1",
        "category": "angular conversion",
        "domain": "coordinate astronomy"
    },
    {
        "name": "Radians to degrees factor",
        "symbol": "rad_to_deg",
        "latex": r"180/\pi",
        "value": 180.0 / math.pi,
        "units": "deg rad^-1",
        "category": "angular conversion",
        "domain": "coordinate astronomy"
    },
    {
        "name": "Arcseconds to radians factor",
        "symbol": "arcsec_to_rad",
        "latex": r"\pi/(180 \times 3600)",
        "value": math.pi / (180.0 * 3600.0),
        "units": "rad arcsec^-1",
        "category": "angular conversion",
        "domain": "astrometry / parallax"
    },
    {
        "name": "Radians to arcseconds factor",
        "symbol": "rad_to_arcsec",
        "latex": r"(180 \times 3600)/\pi",
        "value": (180.0 * 3600.0) / math.pi,
        "units": "arcsec rad^-1",
        "category": "angular conversion",
        "domain": "astrometry / parallax"
    },

    # Canonical Fluid / Physical Ratios
    {
        "name": "Monatomic ideal gas adiabatic index (5/3)",
        "symbol": "gamma_monatomic",
        "latex": r"\gamma = 5/3",
        "value": 5.0 / 3.0,
        "units": "dimensionless",
        "category": "fluid ratio",
        "domain": "hydrodynamics / astrophysics"
    },
    {
        "name": "Diatomic ideal gas adiabatic index (7/5 = 1.4)",
        "symbol": "gamma_diatomic",
        "latex": r"\gamma = 7/5",
        "value": 1.4,
        "units": "dimensionless",
        "category": "fluid ratio",
        "domain": "aerodynamics / atmospheric science"
    },
    {
        "name": "Relativistic / radiation adiabatic index (4/3)",
        "symbol": "gamma_relativistic",
        "latex": r"\gamma = 4/3",
        "value": 4.0 / 3.0,
        "units": "dimensionless",
        "category": "fluid ratio",
        "domain": "relativistic hydrodynamics / white dwarfs"
    }
]


# =============================================================================
# Matching Logic
# =============================================================================

def find_constant_matches(target_value: float, rel_tol: float = 0.005) -> List[Dict[str, Any]]:
    r"""Find all constants matching a target value within a relative tolerance."""
    if target_value == 0.0:
        return []

    abs_target = abs(target_value)
    matches = []

    for const in CONSTANTS_DB:
        val = const["value"]
        if val == 0.0:
            continue

        rel_diff = abs(abs_target - abs(val)) / abs(val)
        if rel_diff <= rel_tol:
            m = dict(const)
            m["matched_value"] = target_value
            m["relative_error"] = rel_diff
            m["exact_match"] = (rel_diff < 1e-12)
            matches.append(m)

    matches.sort(key=lambda x: x["relative_error"])
    return matches


def extract_numbers_from_text(code_text: str) -> List[Tuple[float, str, int]]:
    r"""
    Extract numeric float/scientific literals from source code.
    Returns list of (numeric_value, raw_string, line_number).
    """
    # Regex for floating point numbers with optional exponent
    pattern = re.compile(
        r'(?<![a-zA-Z0-9_])'                      # Not part of an identifier
        r'([+-]?(?:(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+))'  # Floating point
        r'(?![a-zA-Z0-9_])'
    )

    results = []
    lines = code_text.splitlines()

    for line_idx, line in enumerate(lines, 1):
        # Ignore comments
        stripped = line.strip()
        if stripped.startswith(('#', '//', '/*', '*', '!')):
            continue

        # Remove string literals to avoid false matches
        clean_line = re.sub(r'([\'"]).*?\1', '', line)

        for match in pattern.finditer(clean_line):
            raw_str = match.group(1)
            try:
                val = float(raw_str)
                # Ignore trivial integer-like small values 0, 1, 2, -1 unless explicitly fractional
                if abs(val) in (0.0, 1.0, 2.0, 3.0, 10.0, 100.0) and ('e' not in raw_str.lower() and '.' not in raw_str):
                    continue
                results.append((val, raw_str, line_idx))
            except ValueError:
                continue

    return results


def scan_file_for_constants(filepath: str, rel_tol: float = 0.005) -> Dict[str, Any]:
    r"""Scan a file and return all identified physical, astronomical, and mathematical constants."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except Exception as e:
        return {"error": f"Failed to read file: {e}"}

    extracted = extract_numbers_from_text(content)
    identified = []
    unidentified = []

    seen_values = set()

    for val, raw_str, line_no in extracted:
        rounded_key = round(val, 8)
        if rounded_key in seen_values:
            continue
        seen_values.add(rounded_key)

        matches = find_constant_matches(val, rel_tol=rel_tol)
        if matches:
            best_match = matches[0]
            identified.append({
                "literal": raw_str,
                "value": val,
                "line": line_no,
                "name": best_match["name"],
                "symbol": best_match["symbol"],
                "latex": best_match["latex"],
                "expected_value": best_match["value"],
                "units": best_match["units"],
                "category": best_match["category"],
                "domain": best_match["domain"],
                "relative_error": best_match["relative_error"],
                "alternatives": [m["name"] for m in matches[1:3]]
            })
        else:
            unidentified.append({
                "literal": raw_str,
                "value": val,
                "line": line_no
            })

    return {
        "filepath": filepath,
        "total_literals_found": len(extracted),
        "identified_constants": identified,
        "unidentified_literals": unidentified[:20]  # Cap to top 20
    }


# =============================================================================
# CLI Interface
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="theoryExtractor Constant Matcher - Identify physical & astronomical constants in source code."
    )
    parser.add_argument("file_or_value", help="Path to source code file OR numeric value to test.")
    parser.add_argument(
        "--tol", type=float, default=0.005,
        help="Relative tolerance for match (default: 0.005 = 0.5%%)."
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output in JSON format."
    )

    args = parser.parse_args()

    # Try numeric argument first
    try:
        numeric_val = float(args.file_or_value)
        matches = find_constant_matches(numeric_val, rel_tol=args.tol)
        if not matches:
            print(f"No known physical/astronomical constant matched {numeric_val} (within {args.tol*100}%).")
            sys.exit(0)

        print(f"\n[Constant Matcher] Matches for literal: {numeric_val}")
        print("=" * 80)
        for i, m in enumerate(matches, 1):
            err_str = f"{m['relative_error']*100:.4f}%" if not m['exact_match'] else "EXACT"
            print(f"{i}. {m['name']} ({m['symbol']} / ${m['latex']}$)")
            print(f"   Value: {m['value']} {m['units']}  [Error: {err_str}]")
            print(f"   Domain: {m['domain']}")
            print()
        sys.exit(0)
    except ValueError:
        pass

    # Treat as file path
    results = scan_file_for_constants(args.file_or_value, rel_tol=args.tol)
    if "error" in results:
        print(f"Error: {results['error']}")
        sys.exit(1)

    if args.json:
        import json
        print(json.dumps(results, indent=2))
        return

    identified = results["identified_constants"]
    print(f"\n[theoryExtractor Constant Audit] File: {args.file_or_value}")
    print(f"Scanned {results['total_literals_found']} numeric literals; identified {len(identified)} embedded constants.\n")
    print("=" * 90)
    print(f"{'Line':<6} {'Literal':<14} {'Symbol':<10} {'Name':<32} {'Units':<18} {'Error'}")
    print("-" * 90)

    for item in identified:
        err = f"{item['relative_error']*100:.3f}%" if item['relative_error'] > 1e-10 else "exact"
        print(f"{item['line']:<6} {item['literal']:<14} {item['symbol']:<10} {item['name'][:30]:<32} {item['units']:<18} {err}")

    print("=" * 90)


if __name__ == "__main__":
    main()
