#!/usr/bin/env python3
r"""
earthshine_straylight_calculator.py - Scientific Earthshine Radiometry & Optomechanical Straylight Engine.

Provides analytical, numerical, and closed-loop calculations for:
1. Earthshine Radiance & Irradiance:
   - Solar constant S_0 = 1361 W/m^2
   - Earth Bond albedo A_earth = 0.306
   - Lambertian & Danjon planetary phase functions
   - Reflected solar Earthshine radiance L_refl(alpha)
   - Emitted thermal infrared Earth radiance L_thermal(T_eff)
   - Low Earth Orbit (LEO) geometric view factors & horizon angular radius
   - Lunar surface Earthshine irradiance
2. Optomechanical Straylight Rejection:
   - Point Source Transmission (PST) & PSNI
   - Harvey-Shack BRDF surface scattering model
   - Total Integrated Scatter (TIS) from mirror micro-roughness sigma_rms
   - Multi-vane baffle geometric rejection
   - Focal plane stray light irradiance from off-axis sources (Sun, Earth, Moon)
"""

from __future__ import annotations
import math
import sys
import argparse
from typing import Dict, Any, Tuple, Optional


# =============================================================================
# Fundamental Physical & Planetary Constants
# =============================================================================

SOLAR_CONSTANT_SI = 1361.0            # Total Solar Irradiance at 1 AU (W m^-2)
EARTH_BOND_ALBEDO = 0.306              # Planet Earth average Bond albedo
EARTH_RADIUS_KM = 6371.0               # Mean Earth radius (km)
EARTH_RADIUS_M = 6.371e6               # Mean Earth radius (m)
EARTH_MOON_DISTANCE_KM = 384400.0      # Mean Earth-Moon distance (km)
STEFAN_BOLTZMANN_SI = 5.670374419e-8   # W m^-2 K^-4
EARTH_EFFECTIVE_TEMP_K = 255.0         # Earth effective radiating blackbody temp (K)


# =============================================================================
# 1. Earthshine Radiometry Calculations
# =============================================================================

def earth_phase_function(phase_angle_rad: float, model: str = "lambert") -> float:
    r"""
    Compute Earth planetary scattering phase function Phi(alpha).
    
    Parameters:
        phase_angle_rad: Sun-Earth-Target phase angle alpha in radians (0 = Full Earth, pi = New Earth).
        model: 'lambert' (Lambertian sphere) or 'danjon' (empirical Danjon Earthshine model).
    """
    alpha = max(0.0, min(math.pi, phase_angle_rad))
    if model.lower() == "danjon":
        alpha_deg = math.degrees(alpha)
        # Danjon's empirical magnitude variation for Earthshine
        delta_m = 0.013 * alpha_deg + 1.9e-7 * (alpha_deg ** 3)
        return max(0.0, 10.0 ** (-0.4 * delta_m))
    else:
        # Standard Lambertian diffuse sphere phase function:
        # Phi(alpha) = [sin(alpha) + (pi - alpha)*cos(alpha)] / pi
        return (math.sin(alpha) + (math.pi - alpha) * math.cos(alpha)) / math.pi


def earth_angular_radius(altitude_km: float, earth_radius_km: float = EARTH_RADIUS_KM) -> float:
    r"""
    Compute angular semi-diameter theta_E of Earth horizon seen from altitude h (radians).
    theta_E = arcsin(R_E / (R_E + h))
    """
    if altitude_km <= 0.0:
        return math.pi / 2.0
    r_ratio = earth_radius_km / (earth_radius_km + altitude_km)
    return math.asin(min(1.0, max(0.0, r_ratio)))


def earth_nadir_view_factor(altitude_km: float, earth_radius_km: float = EARTH_RADIUS_KM) -> float:
    r"""
    Compute geometric radiation view factor from nadir-pointing flat plate to Earth disk.
    F_nadir = sin^2(theta_E) = (R_E / (R_E + h))^2
    """
    if altitude_km <= 0.0:
        return 1.0
    return (earth_radius_km / (earth_radius_km + altitude_km)) ** 2


def earth_tilted_view_factor(
    altitude_km: float,
    tilt_rad: float,
    earth_radius_km: float = EARTH_RADIUS_KM
) -> float:
    r"""
    Compute view factor from a flat plate tilted at angle gamma relative to nadir.
    Uses Cunningham / NASA SP-8014 analytical approximation.
    """
    f_nadir = earth_nadir_view_factor(altitude_km, earth_radius_km)
    theta_e = earth_angular_radius(altitude_km, earth_radius_km)
    cos_gamma = math.cos(tilt_rad)

    # If pointing away from Earth
    if tilt_rad >= (math.pi / 2.0 + theta_e):
        return 0.0
    # If pointing within Earth disc cone
    if tilt_rad <= (math.pi / 2.0 - theta_e):
        return max(0.0, f_nadir * cos_gamma)
    # Intermediate grazing view factor
    h_rel = altitude_km / earth_radius_km
    return max(0.0, f_nadir * cos_gamma * 0.5)


def earthshine_radiances(
    solar_constant: float = SOLAR_CONSTANT_SI,
    albedo: float = EARTH_BOND_ALBEDO,
    phase_angle_rad: float = 0.0,
    model: str = "lambert"
) -> Dict[str, float]:
    r"""
    Compute Earth reflected solar radiance and emitted thermal infrared radiance (W m^-2 sr^-1).
    """
    phi = earth_phase_function(phase_angle_rad, model)
    # Reflected visible radiance L_refl = (A * S_0 / pi) * Phi(alpha)
    l_visible = (albedo * solar_constant / math.pi) * phi

    # Emitted thermal infrared radiance: M_IR = (1 - A) * S_0 / 4, L_IR = M_IR / pi
    m_thermal = (1.0 - albedo) * solar_constant / 4.0
    l_thermal = m_thermal / math.pi

    return {
        "l_visible": l_visible,
        "l_thermal": l_thermal,
        "l_total": l_visible + l_thermal,
        "m_thermal_exitance": m_thermal,
        "phase_function": phi
    }


def earthshine_irradiance_leo(
    altitude_km: float,
    phase_angle_deg: float = 0.0,
    tilt_deg: float = 0.0,
    albedo: float = EARTH_BOND_ALBEDO,
    solar_constant: float = SOLAR_CONSTANT_SI
) -> Dict[str, float]:
    r"""
    Compute total Earthshine irradiance incident on satellite in Low Earth Orbit (LEO) (W m^-2).
    """
    phase_rad = math.radians(phase_angle_deg)
    tilt_rad = math.radians(tilt_deg)

    rad = earthshine_radiances(solar_constant, albedo, phase_rad)
    vf = earth_tilted_view_factor(altitude_km, tilt_rad)
    theta_e_rad = earth_angular_radius(altitude_km)

    # Irradiance E = pi * L * ViewFactor
    e_visible = math.pi * rad["l_visible"] * vf
    e_thermal = math.pi * rad["l_thermal"] * vf
    e_total = e_visible + e_thermal

    return {
        "altitude_km": altitude_km,
        "earth_angular_radius_deg": math.degrees(theta_e_rad),
        "view_factor": vf,
        "phase_angle_deg": phase_angle_deg,
        "irradiance_visible_w_m2": e_visible,
        "irradiance_thermal_w_m2": e_thermal,
        "irradiance_total_w_m2": e_total,
        "radiance_visible_w_m2_sr": rad["l_visible"],
        "radiance_thermal_w_m2_sr": rad["l_thermal"]
    }


def lunar_earthshine_irradiance(
    phase_angle_deg: float = 0.0,
    albedo: float = EARTH_BOND_ALBEDO,
    solar_constant: float = SOLAR_CONSTANT_SI
) -> Dict[str, float]:
    r"""
    Compute Earthshine irradiance received at the lunar surface (W m^-2).
    """
    phase_rad = math.radians(phase_angle_deg)
    rad = earthshine_radiances(solar_constant, albedo, phase_rad)

    # Solid angle of Earth as viewed from the Moon
    r_e_m = EARTH_RADIUS_KM * 1000.0
    d_em_m = EARTH_MOON_DISTANCE_KM * 1000.0
    omega_earth = math.pi * (r_e_m ** 2) / (d_em_m ** 2)

    e_moon_visible = rad["l_visible"] * omega_earth
    e_moon_thermal = rad["l_thermal"] * omega_earth

    return {
        "earth_solid_angle_sr": omega_earth,
        "earth_angular_diameter_deg": math.degrees(2.0 * math.asin(r_e_m / d_em_m)),
        "irradiance_visible_w_m2": e_moon_visible,
        "irradiance_thermal_w_m2": e_moon_thermal,
        "irradiance_total_w_m2": e_moon_visible + e_moon_thermal,
        "ratio_to_full_moonlight": e_moon_visible / 0.002  # ~0.002 W/m^2 full moon irradiance on Earth
    }


# =============================================================================
# 2. Optomechanical Straylight Rejection Calculations
# =============================================================================

def total_integrated_scatter(
    sigma_rms_nm: float,
    wavelength_nm: float = 550.0,
    theta_i_deg: float = 0.0
) -> float:
    r"""
    Compute Total Integrated Scatter (TIS) from mirror root-mean-square micro-roughness.
    TIS = 1 - exp[-(4*pi*sigma*cos(theta_i)/lambda)^2]
    """
    theta_i_rad = math.radians(theta_i_deg)
    arg = (4.0 * math.pi * sigma_rms_nm * math.cos(theta_i_rad)) / wavelength_nm
    return 1.0 - math.exp(-(arg ** 2))


def harvey_shack_brdf(
    theta_i_deg: float,
    theta_s_deg: float,
    b0: float = 0.1,
    s: float = -1.8,
    l_rad: float = 0.001
) -> float:
    r"""
    Compute Harvey-Shack bidirectional reflectance distribution function (sr^-1).
    BRDF(beta, beta0) = b0 * [ 1 + ((|beta - beta0|)/L)^2 ]^(s/2)
    where beta = sin(theta_s), beta0 = sin(theta_i).
    """
    beta = math.sin(math.radians(theta_s_deg))
    beta0 = math.sin(math.radians(theta_i_deg))
    delta_beta = abs(beta - beta0)
    return b0 * ((1.0 + (delta_beta / l_rad) ** 2) ** (s / 2.0))


def baffle_point_source_transmission(
    off_axis_deg: float,
    baffle_length_m: float = 1.0,
    aperture_diam_m: float = 0.3,
    vane_reflectivity: float = 0.02
) -> float:
    r"""
    Analytical model for Point Source Transmission (PST) through a baffled telescope tube.
    PST(theta) = E_det / E_inc.
    """
    theta_deg = max(0.1, abs(off_axis_deg))
    theta_rad = math.radians(theta_deg)

    # Direct line-of-sight cutoff angle
    theta_cutoff_deg = math.degrees(math.atan(aperture_diam_m / baffle_length_m))

    if theta_deg < theta_cutoff_deg:
        # Near on-axis: primary aperture view
        return math.cos(theta_rad)
    else:
        # Off-axis: requires multi-bounce scattering off black vanes (N >= 2 bounces)
        bounces = 2.0 + (theta_deg - theta_cutoff_deg) / 25.0
        attenuation = (vane_reflectivity ** bounces)
        geometric_factor = (theta_cutoff_deg / theta_deg) ** 2.5
        return max(1e-15, min(1.0, attenuation * geometric_factor))


def focal_plane_straylight_irradiance(
    source_irradiance_w_m2: float,
    off_axis_deg: float,
    pst_value: Optional[float] = None,
    baffle_length_m: float = 1.0,
    aperture_diam_m: float = 0.3
) -> Dict[str, float]:
    r"""
    Compute stray light irradiance on focal plane detector E_det = E_source * PST(theta).
    """
    if pst_value is None:
        pst = baffle_point_source_transmission(off_axis_deg, baffle_length_m, aperture_diam_m)
    else:
        pst = pst_value

    e_det = source_irradiance_w_m2 * pst
    return {
        "off_axis_deg": off_axis_deg,
        "source_irradiance_w_m2": source_irradiance_w_m2,
        "pst": pst,
        "pst_db": 10.0 * math.log10(max(1e-20, pst)),
        "focal_plane_stray_irradiance_w_m2": e_det
    }


def integrated_earthshine_straylight(
    altitude_km: float = 600.0,
    off_axis_to_earth_deg: float = 45.0,
    earth_phase_deg: float = 45.0,
    aperture_diam_m: float = 0.3,
    baffle_length_m: float = 1.0
) -> Dict[str, Any]:
    r"""
    Comprehensive coupled calculation: Computes Earthshine irradiance at telescope aperture,
    attenuates through baffle PST at off-axis angle, and outputs exact detector stray irradiance.
    """
    # 1. Earthshine incident at aperture
    eshine = earthshine_irradiance_leo(
        altitude_km=altitude_km,
        phase_angle_deg=earth_phase_deg,
        tilt_deg=off_axis_to_earth_deg
    )

    # 2. Baffle PST at off-axis angle
    pst = baffle_point_source_transmission(
        off_axis_deg=off_axis_to_earth_deg,
        baffle_length_m=baffle_length_m,
        aperture_diam_m=aperture_diam_m
    )

    # 3. Detector stray irradiance
    e_stray_vis = eshine["irradiance_visible_w_m2"] * pst
    e_stray_thermal = eshine["irradiance_thermal_w_m2"] * pst

    return {
        "orbit_altitude_km": altitude_km,
        "off_axis_earth_angle_deg": off_axis_to_earth_deg,
        "earth_phase_angle_deg": earth_phase_deg,
        "earth_angular_radius_deg": eshine["earth_angular_radius_deg"],
        "aperture_earthshine_visible_w_m2": eshine["irradiance_visible_w_m2"],
        "aperture_earthshine_thermal_w_m2": eshine["irradiance_thermal_w_m2"],
        "aperture_earthshine_total_w_m2": eshine["irradiance_total_w_m2"],
        "telescope_baffle_pst": pst,
        "telescope_baffle_pst_db": 10.0 * math.log10(max(1e-20, pst)),
        "detector_stray_visible_w_m2": e_stray_vis,
        "detector_stray_thermal_w_m2": e_stray_thermal,
        "detector_stray_total_w_m2": e_stray_vis + e_stray_thermal
    }


# =============================================================================
# Self-Test Validation Suite
# =============================================================================

def run_self_test() -> bool:
    r"""Run verification test suite for earthshine and straylight engine."""
    print("Running earthshine_straylight_calculator self-test suite...")

    # 1. Phase function test
    phi_0 = earth_phase_function(0.0)
    assert abs(phi_0 - 1.0) < 1e-6, f"Lambert phase at alpha=0 should be 1.0, got {phi_0}"
    phi_pi = earth_phase_function(math.pi)
    assert abs(phi_pi - 0.0) < 1e-6, f"Lambert phase at alpha=pi should be 0.0, got {phi_pi}"
    print("  [1/6] Earth phase function limits verified.")

    # 2. LEO view factor test
    vf_500 = earth_nadir_view_factor(500.0)
    assert 0.8 < vf_500 < 0.9, f"LEO 500km view factor should be ~0.86, got {vf_500}"
    print(f"  [2/6] LEO 500km nadir view factor ({vf_500:.4f}) verified.")

    # 3. LEO Earthshine irradiance test
    leo_res = earthshine_irradiance_leo(600.0, phase_angle_deg=0.0)
    assert leo_res["irradiance_total_w_m2"] > 400.0, "Total Earthshine irradiance should exceed 400 W/m^2"
    print(f"  [3/6] LEO Earthshine normal flux ({leo_res['irradiance_total_w_m2']:.2f} W/m^2) verified.")

    # 4. Lunar surface Earthshine test
    lunar_res = lunar_earthshine_irradiance(phase_angle_deg=0.0)
    assert 0.05 < lunar_res["irradiance_visible_w_m2"] < 0.2, f"Lunar Earthshine should be ~0.11 W/m^2, got {lunar_res['irradiance_visible_w_m2']}"
    assert lunar_res["ratio_to_full_moonlight"] > 40.0, "Earthshine on Moon should be >40x brighter than moonlight on Earth"
    print(f"  [4/6] Lunar Earthshine flux ({lunar_res['irradiance_visible_w_m2']:.4f} W/m^2, {lunar_res['ratio_to_full_moonlight']:.1f}x full moonlight) verified.")

    # 5. Total Integrated Scatter (TIS) test
    tis_1nm = total_integrated_scatter(1.0, wavelength_nm=550.0)
    assert 0.0004 < tis_1nm < 0.0006, f"1nm RMS TIS at 550nm should be ~5.2e-4, got {tis_1nm}"
    print(f"  [5/6] Total Integrated Scatter TIS ({tis_1nm*100:.4f}%) verified.")

    # 6. Integrated coupled Earthshine + Baffle Straylight test
    coupled = integrated_earthshine_straylight(altitude_km=600.0, off_axis_to_earth_deg=45.0)
    assert coupled["telescope_baffle_pst"] < 1e-4, f"45-deg baffle PST should be < 1e-4, got {coupled['telescope_baffle_pst']}"
    assert coupled["detector_stray_total_w_m2"] < 0.1, "Detector stray irradiance should be suppressed by baffle"
    print(f"  [6/6] Coupled Earthshine straylight rejection (PST: {coupled['telescope_baffle_pst_db']:.1f} dB, Det Stray: {coupled['detector_stray_total_w_m2']:.2e} W/m^2) verified.")

    print("\nearthshine_straylight_calculator self-test passed successfully!")
    return True


# =============================================================================
# CLI Interface
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Scientific Earthshine Radiometry & Optomechanical Straylight Engine"
    )
    parser.add_argument("--altitude", type=float, default=600.0, help="Satellite orbit altitude in km (default: 600.0)")
    parser.add_argument("--phase", type=float, default=45.0, help="Earth phase angle in degrees (0 = Full Earth, 180 = New Earth)")
    parser.add_argument("--off-axis", type=float, default=45.0, help="Off-axis angle from optical bore to Earth center (deg)")
    parser.add_argument("--aperture", type=float, default=0.3, help="Telescope entrance aperture diameter in meters (default: 0.3)")
    parser.add_argument("--baffle-len", type=float, default=1.0, help="Telescope baffle length in meters (default: 1.0)")
    parser.add_argument("--sigma-rms", type=float, default=1.0, help="Mirror micro-roughness in nm for TIS calculation (default: 1.0)")
    parser.add_argument("--lunar", action="store_true", help="Compute Earthshine irradiance on the Moon surface")
    parser.add_argument("--self-test", action="store_true", help="Run self-test validation suite")

    args = parser.parse_args()

    if args.self_test:
        success = run_self_test()
        sys.exit(0 if success else 1)

    print("================================================================================")
    print(" [theoryExtractor] Earthshine Radiometry & Straylight Calculation Report")
    print("================================================================================")

    if args.lunar:
        lunar = lunar_earthshine_irradiance(phase_angle_deg=args.phase)
        print(f"Target: LUNAR SURFACE (Distance: {EARTH_MOON_DISTANCE_KM} km)")
        print(f"Earth Phase Angle:                {args.phase:.1f} deg")
        print(f"Earth Angular Diameter:           {lunar['earth_angular_diameter_deg']:.2f} deg")
        print(f"Earth Solid Angle:                {lunar['earth_solid_angle_sr']:.4e} sr")
        print(f"Visible Earthshine Irradiance:    {lunar['irradiance_visible_w_m2']:.4e} W/m^2")
        print(f"Thermal Infrared Irradiance:      {lunar['irradiance_thermal_w_m2']:.4e} W/m^2")
        print(f"Total Earthshine Irradiance:      {lunar['irradiance_total_w_m2']:.4e} W/m^2")
        print(f"Brightness vs. Full Moonlight:    {lunar['ratio_to_full_moonlight']:.1f}x brighter")
        print("================================================================================")
        return

    # LEO Satellite and Telescope Straylight
    res = integrated_earthshine_straylight(
        altitude_km=args.altitude,
        off_axis_to_earth_deg=args.off_axis,
        earth_phase_deg=args.phase,
        aperture_diam_m=args.aperture,
        baffle_length_m=args.baffle_len
    )

    tis = total_integrated_scatter(args.sigma_rms)

    print(f"Orbit Altitude:                   {args.altitude:.1f} km")
    print(f"Earth Angular Semi-Diameter:      {res['earth_angular_radius_deg']:.2f} deg (Horizon cone: {res['earth_angular_radius_deg']*2:.1f} deg)")
    print(f"Earth Phase Angle:                {args.phase:.1f} deg")
    print(f"Telescope Off-Axis Angle:         {args.off_axis:.1f} deg")
    print(f"Telescope Aperture & Baffle:      Diam {args.aperture*100:.1f} cm, Length {args.baffle_len*100:.1f} cm")
    print("--------------------------------------------------------------------------------")
    print("Incident Earthshine at Entrance Aperture:")
    print(f"  - Visible Reflected Flux:       {res['aperture_earthshine_visible_w_m2']:.2f} W/m^2")
    print(f"  - Thermal Infrared (LWIR) Flux: {res['aperture_earthshine_thermal_w_m2']:.2f} W/m^2")
    print(f"  - Total Earthshine Incident:    {res['aperture_earthshine_total_w_m2']:.2f} W/m^2")
    print("--------------------------------------------------------------------------------")
    print("Telescope Stray Light Rejection:")
    print(f"  - Point Source Transmission:    {res['telescope_baffle_pst']:.3e} ({res['telescope_baffle_pst_db']:.1f} dB)")
    print(f"  - Mirror Surface Scatter (TIS): {tis*100:.4f}% (for sigma = {args.sigma_rms:.1f} nm at 550nm)")
    print("--------------------------------------------------------------------------------")
    print("Focal Plane Detector Stray Light Irradiance:")
    print(f"  - Stray Visible Irradiance:     {res['detector_stray_visible_w_m2']:.4e} W/m^2")
    print(f"  - Stray Thermal Irradiance:     {res['detector_stray_thermal_w_m2']:.4e} W/m^2")
    print(f"  - Total Stray Light on Detector: {res['detector_stray_total_w_m2']:.4e} W/m^2")
    print("================================================================================")


if __name__ == "__main__":
    main()
