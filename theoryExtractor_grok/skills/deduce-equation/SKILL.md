---
name: deduce-equation
description: Deduces continuous governing mathematical equations (PDEs/ODEs in LaTeX), physical regimes, and conserved Noether invariants from code across any scientific language.
argument-hint: "<file_or_dir> [--domain D] [--prior P]"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:deduce-equation

Analyzes discrete numerical code across Python, Fortran, C/C++, CUDA, Julia, MATLAB, Rust, or R to extract the exact continuous partial or ordinary differential equation (PDE/ODE) in publication-grade LaTeX ($.. math::$ or `\begin{equation} ... \end{equation}`).

## Usage

### 1. Autonomous Zero-Shot Deduction (No Prior Required)
Operates 100% autonomously bottom-up from syntax, finite-difference stencils, and physical constants:
```text
/theoryextractor:deduce-equation solver.f90
```

CLI execution:
```bash
python3 "<plugin-root>/scripts/reverse_theory_cli.py" solver.f90
```

### 2. Prior-Guided Deduction (Sharpening with Theoretical Context)
When code uses non-dimensional simulation units ($G = c = 1$), obfuscated variable names (`q1, w_arr`), or specific approximations, provide a domain hint or theoretical prior to condition Bayesian hypothesis scoring:
```bash
python3 "<plugin-root>/scripts/reverse_theory_cli.py" solver.f90 --domain "Astrophysics" --prior "Galactic N-body dynamics with softening"
```
Or for multi-file codebases:
```bash
python3 "<plugin-root>/scripts/codebase_theory_scanner.py" src/ --domain "Fluid Dynamics" --prior "Incompressible Navier-Stokes turbulence"
```

## Explaining the symbols

When the deduced equations are written into LaTeX, every symbol is explained in a where-block after the equation (meaning and SI unit) and geometric equations get a figure; see the `check-equation-symbols` skill and run `check_equation_symbols.py` on the file.

## Supported Canonical Physical Systems (34+ Systems)

- **Earthshine & Spacecraft Radiometry**: Diffuse Planetary Solar Reflection ($A_\oplus = 0.306$), Thermal Infrared Exitance ($T_{\text{eff}} = 255$ K), Lambert & Danjon Earth Phase Functions ($\Phi_\oplus(\alpha)$), LEO Spacecraft Nadir/Tilted View Factors ($F_{\text{nadir}} = [R_\oplus/(R_\oplus+h)]^2$), Lunar Surface Earthshine Irradiance.
- **Optomechanical Stray Light & Baffles**: Point Source Transmission ($\text{PST}(\theta) = E_{\text{det}}/E_{\text{inc}}$), Point Source Normalized Irradiance (PSNI), Harvey-Shack BRDF Surface Scattering ($\text{BSDF} = b_0 [1 + (\Delta\beta/L)^2]^{s/2}$), Total Integrated Scatter ($\text{TIS} \approx [4\pi\sigma_{\text{rms}}\cos\theta/\lambda]^2$), Multi-Vane Baffle Attenuation.
- **Astronomical Observations & Astrometry**: Pogson's Photometric Magnitude Relation ($m_1 - m_2 = -2.5\log_{10}(F_1/F_2)$), Distance Modulus with Interstellar Extinction ($m - M = 5\log_{10} d_L - 5 + A_\lambda$), Atmospheric Extinction & Bouguer Airmass Law ($m_{\text{obs}} = m_0 + k X(z)$), Astrometric Annual Parallax, Proper Motion, and Relativistic Aberration.
- **Optics & Imaging Systems**: Fraunhofer Circular Aperture Diffraction & Airy Disk PSF ($I(\theta) = I_0 [2 J_1(x)/x]^2$), Rayleigh Resolution Criterion ($\theta_{\text{min}} = 1.22 \lambda / D$), Fourier Optics Incoherent Convolution & Modulation Transfer Function (OTF/MTF), Paraxial ABCD Ray Transfer Matrix & Thick Lensmaker Equation, Fresnel Reflection/Transmission Equations & Brewster Polarizing Angle, Van Cittert-Zernike Mutual Coherence Theorem & Aperture Synthesis Interferometry.
- **Remote Sensing & Earth Observation**: Bidirectional Reflectance Distribution Function (BRDF, Hapke Regolith Model, Ross-Thick Li-Sparse Kernel), Spectral Vegetation Radiometry (Normalized Difference Vegetation Index NDVI, Enhanced Vegetation Index EVI), Thermal Infrared Split-Window Land Surface Temperature (LST), Synthetic Aperture Radar (SAR) Radar Range Equation & Decibel Backscatter ($\sigma^0, \gamma^0$), Rayleigh Dipolar & Mie Aerosol Scattering.
- **Radiometry & Photometry**: Planck's Law of Blackbody Radiation ($B_\lambda(\lambda, T)$), Stefan-Boltzmann Law ($F = \sigma_{\text{SB}} T^4$), Wien Displacement Law ($\lambda_{\text{peak}} T = b$), Radiative Transfer Equation (RTE, $\mu \frac{d I_\nu}{d\tau_\nu} = I_\nu - S_\nu$), Conservation of Optical Étendue ($G = A \Omega \cos\theta$) and Basic Radiance ($L/n^2$).
- **Astrophysics & Gravitation**: $N$-Body Poisson Gravity with Plummer/Hernquist Softening, Kepler Two-Body Problem, Lane-Emden Stellar Structure Polytrope, Schwarzschild Relativistic Geodesics, Jeans Instability, Virial Theorem.
- **Fluid Dynamics & CFD**: Compressible/Incompressible Navier-Stokes, Euler Equations of Gas Dynamics, Viscous and Inviscid Burgers' Equation, Korteweg-de Vries (KdV) Soliton Dynamics, Linear Advection-Diffusion, Sod Shock Tube EoS.
- **Electrodynamics & Plasma**: Maxwell's Equations, Relativistic Lorentz Force Boris Particle Mover, Vlasov-Poisson, Ideal Magnetohydrodynamics (MHD).
- **Quantum & Condensed Matter**: Time-Dependent Schrödinger Equation, Allen-Cahn / Ginzburg-Landau Reaction-Diffusion Phase Field, Classical Wave Equation, Heat Diffusion.

## Output Metadata

- Continuous PDE/ODE in formal LaTeX
- Physical regime (incompressible vs. compressible, viscous vs. inviscid, adiabatic vs. isothermal, collisionless)
- Conserved Noether invariants (Energy $E$, Linear Momentum $\mathbf{P}$, Angular Momentum $\mathbf{L}$, Symplectic 2-form $\omega$)
- Canonical literature citations
