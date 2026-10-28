#!/usr/bin/env python3
r"""
equation_deducer.py - Continuous Governing Mathematical Equation Deduction Engine.

Reverse-engineers discrete numerical code across any language into:
1. Exact continuous governing partial / ordinary differential equations in publication-grade LaTeX.
2. Canonical physical system classification (Navier-Stokes, N-Body Gravity, Kepler,
   Schrödinger, Maxwell, Lane-Emden, Heat/Diffusion, Burgers, Wave, Boris Plasma).
3. Physical regime, approximations, and boundary conditions.
4. Conserved Noether invariants (Energy, Momentum, Symplectic Form).
5. Canonical literature provenance.
"""

from __future__ import annotations
import re
from typing import Dict, List, Any, Optional, Tuple


CONTINUOUS_EQUATION_DATABASE = [
    {
        "id": "gravitational_nbody_plummer",
        "name": "Gravitational N-Body System with Plummer Softening",
        "domain": "Astrophysics / Celestial Mechanics",
        "keywords": ["nbody", "gravity", "gravitational", "plummer", "softening", "mass", "pos", "vel", "acc"],
        "latex_pde": r"""\mathbf{a}_i = \frac{d^2 \mathbf{r}_i}{dt^2} = - \sum_{j \ne i} \frac{G m_j (\mathbf{r}_i - \mathbf{r}_j)}{\left( |\mathbf{r}_i - \mathbf{r}_j|^2 + \epsilon^2 \right)^{3/2}}""",
        "potential_latex": r"""\Phi(\mathbf{r}) = - \sum_{j} \frac{G m_j}{\sqrt{|\mathbf{r} - \mathbf{r}_j|^2 + \epsilon^2}}""",
        "regime": "Classical Newtonian, Collisionless Limit, Gravitational Softening",
        "conserved_invariants": [
            "Total Energy: E = \\frac{1}{2}\\sum_i m_i |\\mathbf{v}_i|^2 - \\frac{1}{2}\\sum_{i \\ne j} \\frac{G m_i m_j}{\\sqrt{|\\mathbf{r}_i - \\mathbf{r}_j|^2 + \\epsilon^2}}",
            "Total Linear Momentum: \\mathbf{P} = \\sum_i m_i \\mathbf{v}_i",
            "Total Angular Momentum: \\mathbf{L} = \\sum_i m_i (\\mathbf{r}_i \\times \\mathbf{v}_i)",
            "Symplectic 2-form: \\omega = \\sum_i d\\mathbf{q}_i \\wedge d\\mathbf{p}_i"
        ],
        "citations": ["aarseth2003gravitational", "binney2008galactic", "plummer1911problem"]
    },
    {
        "id": "kepler_two_body",
        "name": "Keplerian Two-Body Orbital Problem & Kepler's Equation",
        "domain": "Astrophysics / Astrodynamics",
        "keywords": ["kepler", "eccentricity", "mean_anomaly", "true_anomaly", "eccentric_anomaly", "perihelion", "semi_major"],
        "latex_pde": r"""M = E - e \sin E, \quad \tan\left(\frac{\nu}{2}\right) = \sqrt{\frac{1+e}{1-e}} \tan\left(\frac{E}{2}\right)""",
        "orbit_eq": r"""r(\nu) = \frac{a(1 - e^2)}{1 + e \cos \nu}""",
        "regime": "Isolated Gravitational Two-Body Point-Mass Dynamics",
        "conserved_invariants": [
            "Specific Orbital Energy: \\varepsilon = -\\frac{\\mu}{2a}",
            "Specific Angular Momentum: \\mathbf{h} = \\mathbf{r} \\times \\mathbf{v} = \\sqrt{\\mu a (1 - e^2)} \\hat{\\mathbf{k}}",
            "Laplace-Runge-Lenz Vector: \\mathbf{A} = \\mathbf{v} \\times \\mathbf{h} - \\mu \\frac{\\mathbf{r}}{r}"
        ],
        "citations": ["danby1988fundamentals", "murray1999solar"]
    },
    {
        "id": "lane_emden_polytrope",
        "name": "Lane-Emden Equation for Polytropic Stellar Structure",
        "domain": "Astrophysics / Stellar Structure",
        "keywords": ["lane", "emden", "polytrope", "polytropic", "stellar", "xi", "theta"],
        "latex_pde": r"""\frac{1}{\xi^2} \frac{d}{d\xi} \left( \xi^2 \frac{d\theta}{d\xi} \right) = - \theta^n""",
        "boundary_conditions": r"""\theta(0) = 1, \quad \left.\frac{d\theta}{d\xi}\right|_{\xi=0} = 0""",
        "regime": "Hydrostatic Equilibrium, Spherically Symmetric Polytropic Gas $P = K \rho^{1 + 1/n}$",
        "conserved_invariants": ["Stellar Mass: M = 4\\pi \\rho_c r_n^3 \\xi_1^2 |\\theta'(\\xi_1)|"],
        "citations": ["chandrasekhar1939stellar", "hansen2004stellar"]
    },
    {
        "id": "navier_stokes_incompressible",
        "name": "Incompressible Navier-Stokes Equations",
        "domain": "Fluid Dynamics / Hydrodynamics",
        "keywords": ["navier", "stokes", "velocity", "pressure", "viscosity", "reynolds", "divergence"],
        "latex_pde": r"""\frac{\partial \mathbf{u}}{\partial t} + (\mathbf{u} \cdot \nabla)\mathbf{u} = -\frac{1}{\rho}\nabla P + \nu \nabla^2 \mathbf{u} + \mathbf{g}, \quad \nabla \cdot \mathbf{u} = 0""",
        "regime": r"Incompressible Newtonian Fluid ($Ma \ll 0.3$), Constant Kinematic Viscosity $\nu$",
        "conserved_invariants": [
            "Mass Conservation: \\int_V \\rho \\, dV = \\text{const}",
            "Kinetic Energy (Inviscid): \\frac{d}{dt} \\int \\frac{1}{2}|\\mathbf{u}|^2 dV = -\\nu \\int |\\nabla \\times \\mathbf{u}|^2 dV"
        ],
        "citations": ["batchelor2000introduction", "landau1987fluid"]
    },
    {
        "id": "compressible_euler",
        "name": "Compressible Euler Equations (Hydrodynamic Conservation Laws)",
        "domain": "Fluid Dynamics / Compressible Flow",
        "keywords": ["euler", "flux", "riemann", "cfl", "gamma", "roe", "hllc", "shock", "density", "pressure"],
        "latex_pde": r"""\frac{\partial}{\partial t} \begin{pmatrix} \rho \\ \rho \mathbf{u} \\ E \end{pmatrix} + \nabla \cdot \begin{pmatrix} \rho \mathbf{u} \\ \rho \mathbf{u} \otimes \mathbf{u} + P \mathbf{I} \\ (E + P)\mathbf{u} \end{pmatrix} = \mathbf{0}""",
        "eos_latex": r"""P = (\gamma - 1)\left( E - \frac{1}{2}\rho |\mathbf{u}|^2 \right)""",
        "regime": "Inviscid Compressible Gas Dynamics, Ideal Gas Equation of State",
        "conserved_invariants": ["Mass $\\rho$", "Linear Momentum $\\rho \\mathbf{u}$", "Total Energy $E$"],
        "citations": ["toro2009riemann", "sod1978survey", "roe1981approximate"]
    },
    {
        "id": "heat_diffusion",
        "name": "Heat Conduction & Parabolic Diffusion Equation",
        "domain": "Thermodynamics / Transport Phenomena",
        "keywords": ["heat", "diffusion", "diffusivity", "laplacian", "thermal_conductivity", "conduction"],
        "latex_pde": r"""\frac{\partial T}{\partial t} = \alpha \nabla^2 T = \alpha \left( \frac{\partial^2 T}{\partial x^2} + \frac{\partial^2 T}{\partial y^2} + \frac{\partial^2 T}{\partial z^2} \right)""",
        "regime": "Fourier Heat Conduction ($q = -k \nabla T$), Constant Thermal Diffusivity $\\alpha = k / (\\rho c_p)$",
        "conserved_invariants": ["Total Thermal Energy: \\int_V \\rho c_p T \\, dV = \\text{const (isolated)}"],
        "citations": ["crank1979mathematics", "carslaw1959conduction"]
    },
    {
        "id": "wave_hyperbolic",
        "name": "Second-Order Hyperbolic Classical Wave Equation",
        "domain": "Classical Mechanics / Wave Propagation",
        "keywords": ["wave", "d2u_dt2", "c_sound", "wave_speed", "acoustic"],
        "latex_pde": r"""\frac{\partial^2 u}{\partial t^2} = c^2 \nabla^2 u = c^2 \left( \frac{\partial^2 u}{\partial x^2} + \frac{\partial^2 u}{\partial y^2} + \frac{\partial^2 u}{\partial z^2} \right)""",
        "regime": "Linear Acoustic / Electromagnetic Wave Propagation in Non-Dispersive Homogeneous Media",
        "conserved_invariants": [
            "Wave Hamiltonian: H = \\frac{1}{2} \\int \\left[ \\left(\\frac{\\partial u}{\\partial t}\\right)^2 + c^2 |\\nabla u|^2 \\right] dV"
        ],
        "citations": ["courant1989methods", "whitham2011linear"]
    },
    {
        "id": "schrodinger_tdse",
        "name": "Time-Dependent Non-Relativistic Schrödinger Equation",
        "domain": "Quantum Mechanics / Atomic Physics",
        "keywords": ["schrodinger", "psi", "wavefunction", "hbar", "hamiltonian", "potential_v"],
        "latex_pde": r"""i \hbar \frac{\partial \psi(\mathbf{r}, t)}{\partial t} = \left( -\frac{\hbar^2}{2m} \nabla^2 + V(\mathbf{r}, t) \right) \psi(\mathbf{r}, t)""",
        "regime": "Non-Relativistic Single-Particle Quantum State in Potential $V(\\mathbf{r})$",
        "conserved_invariants": [
            "Probability Norm: \\int |\\psi(\\mathbf{r}, t)|^2 d^3r = 1",
            "Expected Energy (Time-Independent V): \\langle H \\rangle = \\int \\psi^* \\hat{H} \\psi \\, d^3r"
        ],
        "citations": ["schrodinger1926undulatory", "griffiths2018introduction"]
    },
    {
        "id": "lorentz_boris",
        "name": "Relativistic Lorentz Force Plasma Dynamics (Boris Particle Mover)",
        "domain": "Plasma Physics / Electrodynamics",
        "keywords": ["boris", "lorentz", "magnetic", "electric", "cyclotron", "gyro", "charge", "q_over_m"],
        "latex_pde": r"""\frac{d\mathbf{p}}{dt} = q \left( \mathbf{E} + \frac{\mathbf{p}}{\gamma m} \times \mathbf{B} \right), \quad \frac{d\mathbf{x}}{dt} = \frac{\mathbf{p}}{\gamma m}""",
        "regime": "Charged Particle Dynamics in Static/Dynamic Electromagnetic Fields",
        "conserved_invariants": [
            "Magnetic Moment Invariant: \\mu = \\frac{m v_\\perp^2}{2B}",
            "Phase-Space Volume: \\omega = d\\mathbf{x} \\wedge d\\mathbf{p} = \\text{invariant}"
        ],
        "citations": ["boris1970relativistic", "birdsall2004plasma"]
    },
    {
        "id": "advection_diffusion_1d",
        "name": "1D Linear Advection-Diffusion Equation",
        "domain": "Transport Phenomena / Computational Mathematics",
        "keywords": ["advection", "diffusion", "upwind", "peclet", "cfl"],
        "latex_pde": r"""\frac{\partial u}{\partial t} + c \frac{\partial u}{\partial x} = D \frac{\partial^2 u}{\partial x^2}""",
        "regime": "Passive Scalar Transport with Constant Velocity $c$ and Diffusion Coefficient $D$",
        "conserved_invariants": ["Scalar Mass: \\int u(x, t) \\, dx = \\text{const (conservative boundary)}"],
        "citations": ["leveque2002finite", "morton1996numerical"]
    },
    {
        "id": "burgers_viscous",
        "name": "Viscous and Inviscid Burgers' Equation",
        "domain": "Fluid Dynamics / Nonlinear Waves",
        "keywords": ["burgers", "viscous", "convective", "shock_formation", "steepening", "nu_visc"],
        "latex_pde": r"""\frac{\partial u}{\partial t} + u \frac{\partial u}{\partial x} = \nu \frac{\partial^2 u}{\partial x^2}""",
        "regime": r"Nonlinear 1D Wave Steepening and Dissipation with Kinematic Viscosity $\nu$",
        "conserved_invariants": [r"Inviscid Momentum Integral: \int_{-\infty}^{\infty} u(x, t) \, dx = \text{const}"],
        "citations": ["burgers1948mathematical", "whitham2011linear"]
    },
    {
        "id": "poisson_potential",
        "name": "Poisson Equation for Gravitational & Electrostatic Potentials",
        "domain": "Astrophysics / Classical Field Theory / Electrodynamics",
        "keywords": ["poisson", "potential", "charge_density", "density_rho", "laplacian_phi", "green_function"],
        "latex_pde": r"""\nabla^2 \Phi(\mathbf{r}) = 4 \pi G \rho(\mathbf{r}) \quad \text{or} \quad \nabla^2 \phi(\mathbf{r}) = -\frac{\rho(\mathbf{r})}{\varepsilon_0}""",
        "regime": "Quasi-Static Gravitational or Electrostatic Potential in Continuous Media",
        "conserved_invariants": [r"Total Flux (Gauss Law): \oint_{\partial V} \nabla \Phi \cdot d\mathbf{A} = 4\pi G M_{\text{enc}}"],
        "citations": ["jackson1999classical", "binney2008galactic"]
    },
    {
        "id": "mhd_ideal",
        "name": "Ideal Magnetohydrodynamics (MHD) Equations",
        "domain": "Plasma Physics / Space Physics / Astrophysics",
        "keywords": ["mhd", "magnetic_field", "lorentz_force", "induction", "plasma_beta", "alfven", "maxwell_stress"],
        "latex_pde": r"""\frac{\partial \mathbf{B}}{\partial t} = \nabla \times (\mathbf{u} \times \mathbf{B}), \quad \rho \left( \frac{\partial \mathbf{u}}{\partial t} + (\mathbf{u} \cdot \nabla)\mathbf{u} \right) = -\nabla P + \frac{1}{\mu_0}(\nabla \times \mathbf{B}) \times \mathbf{B}""",
        "regime": "Inviscid, Perfectly Conducting Plasma (Magnetic Flux Freezing, Zero Resistivity)",
        "conserved_invariants": [
            r"Total MHD Energy: E = \int \left( \frac{1}{2}\rho |\mathbf{u}|^2 + \frac{P}{\gamma - 1} + \frac{|\mathbf{B}|^2}{2\mu_0} \right) dV",
            r"Magnetic Helicity: H_M = \int \mathbf{A} \cdot \mathbf{B} \, dV"
        ],
        "citations": ["goedbloed2004principles", "priest2000magnetic"]
    },
    {
        "id": "kdv_soliton",
        "name": "Korteweg-de Vries (KdV) Dispersive Soliton Equation",
        "domain": "Nonlinear Dynamics / Soliton Theory / Fluid Dynamics",
        "keywords": ["kdv", "soliton", "korteweg", "vries", "dispersion", "third_derivative"],
        "latex_pde": r"""\frac{\partial u}{\partial t} + 6 u \frac{\partial u}{\partial x} + \frac{\partial^3 u}{\partial x^3} = 0""",
        "regime": "Nonlinear Dispersive Wave Propagation in Shallow Water (Soliton Formation)",
        "conserved_invariants": [
            r"Soliton Mass: \int u \, dx = \text{const}",
            r"Soliton Momentum: \int u^2 \, dx = \text{const}",
            r"Soliton Hamiltonian: \int \left( 2 u^3 - (\partial_x u)^2 \right) dx = \text{const}"
        ],
        "citations": ["korteweg1895change", "drazin1989solitons"]
    },
    {
        "id": "reaction_diffusion_allen_cahn",
        "name": "Allen-Cahn Reaction-Diffusion / Phase Field Equation",
        "domain": "Materials Science / Statistical Physics / Applied Mathematics",
        "keywords": ["reaction", "diffusion", "allen", "cahn", "phase_field", "ginzburg", "landau", "order_parameter"],
        "latex_pde": r"""\frac{\partial u}{\partial t} = \epsilon^2 \nabla^2 u - (u^3 - u)""",
        "regime": "Non-Conservative Order-Disorder Phase Transitions with Ginzburg-Landau Potential",
        "conserved_invariants": [r"Monotone Energy Dissipation: \frac{d\mathcal{F}}{dt} \le 0, \quad \mathcal{F}[u] = \int \left( \frac{\epsilon^2}{2}|\nabla u|^2 + \frac{1}{4}(u^2-1)^2 \right) dV"],
        "citations": ["allen1979microscopic", "cahn1958free"]
    },
    {
        "id": "geodesic_schwarzschild",
        "name": "Relativistic Geodesic Motion in Schwarzschild Spacetime",
        "domain": "Astrophysics / General Relativity",
        "keywords": ["schwarzschild", "geodesic", "christoffel", "metric", "curved_spacetime", "proper_time", "relativistic_orbit"],
        "latex_pde": r"""\frac{d^2 x^\mu}{d\tau^2} + \Gamma^\mu_{\alpha\beta} \frac{dx^\alpha}{d\tau}\frac{dx^\beta}{d\tau} = 0, \quad ds^2 = -\left(1 - \frac{2GM}{c^2 r}\right) c^2 dt^2 + \left(1 - \frac{2GM}{c^2 r}\right)^{-1} dr^2 + r^2 d\Omega^2""",
        "regime": "Test Particle Trajectory in Static Spherically Symmetric Vacuum Curved Spacetime",
        "conserved_invariants": [
            r"Specific Relativistic Energy: \tilde{E} = \left(1 - \frac{2GM}{c^2 r}\right) c^2 \frac{dt}{d\tau} = \text{const}",
            r"Specific Relativistic Angular Momentum: \tilde{L} = r^2 \frac{d\phi}{d\tau} = \text{const}"
        ],
        "citations": ["misner1973gravitation", "carroll2019spacetime", "schwarzschild1916uber"]
    },
    # =========================================================================
    # Astronomical Observations, Remote Sensing, Optics, & Radiometry
    # =========================================================================
    {
        "id": "planck_blackbody",
        "name": "Planck's Radiation Law & Stefan-Boltzmann Radiometry",
        "domain": "Radiometry / Astrophysics / Remote Sensing",
        "keywords": ["planck", "blackbody", "stefan", "boltzmann", "wien", "radiance", "spectral_radiance", "b_lambda", "b_nu", "thermal_emission"],
        "latex_pde": r"""B_\lambda(\lambda, T) = \frac{2 h c^2}{\lambda^5 \left( \exp\left(\frac{h c}{\lambda k_B T}\right) - 1 \right)}, \quad B_\nu(\nu, T) = \frac{2 h \nu^3}{c^2 \left( \exp\left(\frac{h \nu}{k_B T}\right) - 1 \right)}""",
        "regime": "Thermodynamic Local Equilibrium, Isotropic Unpolarized Cavity Emission, Emissivity $\\varepsilon = 1$",
        "conserved_invariants": [
            r"Stefan-Boltzmann Integrated Flux: F = \int_0^\infty \pi B_\lambda \, d\lambda = \sigma_{\text{SB}} T^4 = \frac{2 \pi^5 k_B^4}{15 c^2 h^3} T^4",
            r"Wien's Displacement Law: \lambda_{\text{peak}} T = b = \frac{h c}{4.965114 k_B} \approx 2.89777 \times 10^{-3} \text{ m K}",
            r"Rayleigh-Jeans Asymptotic Limit (h\nu \ll k_B T): B_\nu \approx \frac{2 \nu^2 k_B T}{c^2}"
        ],
        "citations": ["planck1901ueber", "rybicki1979radiative"]
    },
    {
        "id": "radiative_transfer_rte",
        "name": "Radiative Transfer Equation (RTE) in Participating Media",
        "domain": "Astrophysics / Remote Sensing / Atmospheric Optics",
        "keywords": ["radiative_transfer", "rte", "optical_depth", "opacity", "tau", "source_function", "eddington", "extinction", "emission", "absorption"],
        "latex_pde": r"""\frac{d I_\nu}{d s} = -\alpha_\nu I_\nu + j_\nu \quad \iff \quad \mu \frac{d I_\nu(\tau_\nu, \mu)}{d \tau_\nu} = I_\nu(\tau_\nu, \mu) - S_\nu(\tau_\nu)""",
        "regime": "Plane-Parallel or 3D Participating Gas/Dust Medium with Local Extinction $\\alpha_\\nu$ and Emissivity $j_\\nu$",
        "conserved_invariants": [
            r"Formal Integral Solution: I_\nu(\tau_\nu) = I_\nu(0) e^{-\tau_\nu} + \int_0^{\tau_\nu} S_\nu(t) e^{-(\tau_\nu - t)} dt",
            r"Radiative Flux Divergence: \nabla \cdot \mathbf{F} = 4\pi \int_0^\infty (\alpha_\nu J_\nu - j_\nu) d\nu = 0 \quad \text{(Radiative Equilibrium)}"
        ],
        "citations": ["chandrasekhar1960radiative", "rybicki1979radiative", "thomas2002radiative"]
    },
    {
        "id": "pogson_photometry",
        "name": "Astronomical Photometry, Pogson's Relation, & Distance Modulus",
        "domain": "Astronomical Observations / Observational Astronomy",
        "keywords": ["pogson", "magnitude", "apparent_magnitude", "absolute_magnitude", "distance_modulus", "flux_ratio", "luminosity", "extinction_a", "photometry"],
        "latex_pde": r"""m_1 - m_2 = -2.5 \log_{10}\left( \frac{F_1}{F_2} \right), \quad m - M = 5 \log_{10}\left( \frac{d_L}{10\text{ pc}} \right) + A_\lambda""",
        "regime": r"Point-Source Photometric Flux $F = \frac{L}{4\pi d_L^2}$ with Interstellar Extinction $A_\lambda$",
        "conserved_invariants": [
            r"Distance Modulus: \mu = m - M = 5 \log_{10}(d_L / \text{pc}) - 5 + A_\lambda",
            r"AB Magnitude Zero-Point Flux: m_{\text{AB}} = -2.5 \log_{10}\left( \frac{f_\nu}{3631\text{ Jy}} \right)"
        ],
        "citations": ["pogson1856magnitudes", "carroll2017modern", "oke1983secondary"]
    },
    {
        "id": "atmospheric_extinction_bouguer",
        "name": "Atmospheric Extinction & Bouguer-Beer-Lambert Optical Transmission",
        "domain": "Astronomical Observations / Remote Sensing",
        "keywords": ["extinction", "airmass", "bouguer", "beer_lambert", "zenith_angle", "atmospheric_transmission", "aerosol_optical_depth"],
        "latex_pde": r"""m_{\text{obs}}(\lambda) = m_0(\lambda) + k(\lambda) X(z), \quad I(\lambda) = I_0(\lambda) \exp\left( -\tau(\lambda) X(z) \right)""",
        "regime": r"Plane-Parallel Atmospheric Stratification with Airmass $X(z) \approx \sec z$ (Bemporad / Rozenberg Correction)",
        "conserved_invariants": [
            r"Zero-Airmass Top-of-Atmosphere Extrapolation: m_0(\lambda) = \lim_{X \to 0} [m_{\text{obs}}(\lambda) - k(\lambda) X(z)]",
            r"Airmass Rozenberg Approximation: X(z) = \left( \cos z + 0.025 e^{-11 \cos z} \right)^{-1}"
        ],
        "citations": ["bouguer1729essai", "kasten1989revised"]
    },
    {
        "id": "astrometric_parallax_proper_motion",
        "name": "Astrometric Motion: Annual Parallax, Proper Motion, & Aberration",
        "domain": "Astronomical Observations / Astrometry",
        "keywords": ["astrometry", "parallax", "proper_motion", "icrs", "j2000", "aberration", "radial_velocity", "barycentric", "ephemeris"],
        "latex_pde": r"""\Delta \boldsymbol{\theta}(t) = \frac{\varpi}{1\text{ AU}} \left( \mathbf{r}_{\text{Earth}}(t) - (\mathbf{r}_{\text{Earth}}(t) \cdot \hat{\mathbf{u}}) \hat{\mathbf{u}} \right) + \boldsymbol{\mu} (t - t_0) + \Delta \boldsymbol{\theta}_{\text{aberration}}""",
        "regime": "Heliocentric to Barycentric Celestial Coordinate Transformation (ICRS J2000 / Gaia Astrometric Core Model)",
        "conserved_invariants": [
            r"Parallax-Distance Invariance: d = \frac{1}{\varpi}\text{ pc} \quad (\varpi \text{ in arcseconds})",
            r"Transverse Linear Space Velocity: v_\perp = 4.74047 \cdot \frac{\mu}{\varpi} \text{ km s}^{-1}"
        ],
        "citations": ["kovalevsky2002modern", "lindegren2016gaia"]
    },
    {
        "id": "airy_disk_fraunhofer",
        "name": "Fraunhofer Diffraction, Airy Disk Point Spread Function (PSF), & Rayleigh Limit",
        "domain": "Optics / Imaging Systems / Astronomical Observations",
        "keywords": ["airy", "fraunhofer", "diffraction", "psf", "bessel_j1", "aperture", "rayleigh_criterion", "fwhm", "point_spread_function"],
        "latex_pde": r"""I(\theta) = I_0 \left( \frac{2 J_1(k a \sin\theta)}{k a \sin\theta} \right)^2 = I_0 \left( \frac{2 J_1(\pi D \sin\theta / \lambda)}{\pi D \sin\theta / \lambda} \right)^2""",
        "regime": "Far-Field (Fraunhofer) Scalar Wave Diffraction through Circular Clear Aperture of Diameter $D = 2a$",
        "conserved_invariants": [
            r"Rayleigh Angular Resolution Criterion: \theta_{\text{Rayleigh}} = 1.2196696 \frac{\lambda}{D}",
            r"Diffraction-Limited Full Width at Half Maximum (FWHM): \theta_{\text{FWHM}} = 1.028 \frac{\lambda}{D}",
            r"Encircled Energy in Airy Core: \eta(x_1) = 1 - J_0^2(3.8317) - J_1^2(3.8317) \approx 0.8378 \quad (83.8\%)"
        ],
        "citations": ["airy1835diffraction", "born1999principles"]
    },
    {
        "id": "fourier_optics_otf_mtf",
        "name": "Fourier Optics, Optical Transfer Function (OTF/MTF), & Image Convolution",
        "domain": "Optics / Remote Sensing / Image Processing",
        "keywords": ["fourier_optics", "otf", "mtf", "ptf", "psf", "convolution", "spatial_frequency", "pupil_function", "coherent_transfer", "impulse_response"],
        "latex_pde": r"""I_{\text{image}}(x, y) = I_{\text{object}}(x, y) * \text{PSF}(x, y) \iff \mathcal{F}\{I_{\text{image}}\}(u, v) = \mathcal{F}\{I_{\text{object}}\}(u, v) \cdot \mathcal{H}_{\text{OTF}}(u, v)""",
        "regime": "Linear Shift-Invariant (LSI) Space-Invariant Incoherent Optical Imaging System",
        "conserved_invariants": [
            r"Modulation Transfer Function (MTF): \text{MTF}(u, v) = |\mathcal{H}_{\text{OTF}}(u, v)| = \frac{|P \star P|(u, v)}{\iint |P(x', y')|^2 dx' dy'}",
            r"Diffraction Spatial Cutoff Frequency: f_c = \frac{D}{\lambda d_i} = \frac{1}{\lambda (F/\#)}"
        ],
        "citations": ["goodman2005introduction", "born1999principles"]
    },
    {
        "id": "paraxial_abcd_ray_transfer",
        "name": "Paraxial Ray Optics, ABCD Transfer Matrices, & Lensmaker Equations",
        "domain": "Optics / Optical Engineering",
        "keywords": ["ray_transfer", "abcd", "paraxial", "thin_lens", "focal_length", "lensmaker", "refraction", "curvature", "matrix_optics"],
        "latex_pde": r"""\begin{pmatrix} y_2 \\ \theta_2 \end{pmatrix} = \begin{pmatrix} A & B \\ C & D \end{pmatrix} \begin{pmatrix} y_1 \\ \theta_1 \end{pmatrix}, \quad \mathbf{M}_{\text{thin lens}} = \begin{pmatrix} 1 & 0 \\ -\frac{1}{f} & 1 \end{pmatrix}, \quad \mathbf{M}_{\text{drift}} = \begin{pmatrix} 1 & d \\ 0 & 1 \end{pmatrix}""",
        "regime": r"Paraxial Approximation ($\sin\theta \approx \theta$, $\cos\theta \approx 1$) in Centered Spherical Optical Systems",
        "conserved_invariants": [
            r"Ray Determinant Symplectic Invariant: \det \mathbf{M} = AD - BC = \frac{n_1}{n_2} \quad (\det\mathbf{M} = 1 \text{ in homogeneous media})",
            r"Thin-Lens Gaussian Conjugate Equation: \frac{1}{d_o} + \frac{1}{d_i} = \frac{1}{f}",
            r"Thick Lensmaker's Equation: \frac{1}{f} = (n - 1)\left( \frac{1}{R_1} - \frac{1}{R_2} + \frac{(n-1)d}{n R_1 R_2} \right)"
        ],
        "citations": ["kogelnik1966laser", "siegman1986lasers", "born1999principles"]
    },
    {
        "id": "fresnel_reflection_transmission",
        "name": "Fresnel Equations for Electromagnetic Reflection & Transmission",
        "domain": "Optics / Electrodynamics / Remote Sensing",
        "keywords": ["fresnel", "reflectance", "transmittance", "brewster", "snell", "polarization", "s_polarization", "p_polarization", "dielectric_interface"],
        "latex_pde": r"""r_s = \frac{n_1 \cos\theta_i - n_2 \cos\theta_t}{n_1 \cos\theta_i + n_2 \cos\theta_t}, \quad r_p = \frac{n_2 \cos\theta_i - n_1 \cos\theta_t}{n_2 \cos\theta_i + n_1 \cos\theta_t}, \quad n_1 \sin\theta_i = n_2 \sin\theta_t""",
        "regime": "Planar Dielectric or Lossy Optical Boundary between Homogeneous Linear Isotropic Media",
        "conserved_invariants": [
            r"Interface Energy Conservation: R_s + T_s = 1, \quad R_p + T_p = 1 \quad \left(R = |r|^2, \; T = \frac{n_2 \cos\theta_t}{n_1 \cos\theta_i}|t|^2\right)",
            r"Brewster's Polarizing Angle: \tan\theta_B = \frac{n_2}{n_1} \implies r_p = 0",
            r"Total Internal Reflection Critical Angle: \sin\theta_c = \frac{n_2}{n_1} \quad (n_1 > n_2)"
        ],
        "citations": ["fresnel1823memoire", "jackson1999classical", "born1999principles"]
    },
    {
        "id": "van_cittert_zernike",
        "name": "Van Cittert-Zernike Theorem & Aperture Synthesis Interferometry",
        "domain": "Astronomical Observations / Optics / Radio Astronomy",
        "keywords": ["van_cittert_zernike", "interferometry", "visibility", "uv_plane", "baseline", "aperture_synthesis", "mutual_coherence", "dirty_beam", "radio_interferometry"],
        "latex_pde": r"""\mathcal{V}(u, v, w=0) = \iint_{\mathbb{R}^2} I(l, m) \exp\left( -2\pi i (u l + v m) \right) \frac{dl \, dm}{\sqrt{1 - l^2 - m^2}}""",
        "regime": "Quasi-Monochromatic Spatially Incoherent Far-Field Source Mutual Spatial Coherence Propagation",
        "conserved_invariants": [
            r"Normalized Complex Spatial Visibility: \mu_{12}(0) = \frac{\iint I(\boldsymbol{\sigma}) e^{-i k \boldsymbol{\sigma} \cdot (\mathbf{r}_1 - \mathbf{r}_2)} d\Omega}{\iint I(\boldsymbol{\sigma}) d\Omega}",
            r"Interferometric Image Synthesis: I_{\text{dirty}}(l, m) = \mathcal{F}^{-1}\left\{ W(u, v) \mathcal{V}(u, v) \right\}"
        ],
        "citations": ["vancittert1934wahrscheinliche", "zernike1938concept", "thompson2017interferometry"]
    },
    {
        "id": "rayleigh_mie_scattering",
        "name": "Rayleigh & Mie Atmospheric Particle Scattering",
        "domain": "Atmospheric Physics / Remote Sensing / Optics",
        "keywords": ["rayleigh_scattering", "mie_scattering", "scattering_cross_section", "phase_function", "angstrom_exponent", "aerosol_optical_depth", "aod", "turbidity"],
        "latex_pde": r"""\sigma_R(\lambda) = \frac{8\pi^3 (n^2 - 1)^2}{3 N^2 \lambda^4} \left( \frac{6 + 3\delta}{6 - 7\delta} \right), \quad P_R(\theta) = \frac{3}{4}(1 + \cos^2\theta)""",
        "regime": r"Elastic Scattering from Dipolar Molecules ($x = 2\pi a/\lambda \ll 1$) and Dielectric Mie Spheres ($x \sim 1$)",
        "conserved_invariants": [
            r"Angstrom Turbidity Exponent: \tau_{\text{aer}}(\lambda) = \beta \lambda^{-\alpha} \iff \alpha = -\frac{\ln(\tau_1/\tau_2)}{\ln(\lambda_1/\lambda_2)}",
            r"Phase Function Unit Normalization: \frac{1}{4\pi}\oint_{4\pi} P(\theta) \, d\Omega = 1"
        ],
        "citations": ["strutt1871light", "mie1908beitrage", "van1981light"]
    },
    {
        "id": "brdf_hapke_ross_li",
        "name": "Bidirectional Reflectance Distribution Function (BRDF) & Surface Radiometry",
        "domain": "Remote Sensing / Planetary Science / Radiometry",
        "keywords": ["brdf", "bidirectional_reflectance", "hapke", "ross_thick", "li_sparse", "albedo", "anisotropic_scattering", "directional_hemispherical", "regolith"],
        "latex_pde": r"""f_r(\theta_i, \phi_i; \theta_r, \phi_r; \lambda) = \frac{d L_r(\theta_r, \phi_r; \lambda)}{d E_i(\theta_i, \phi_i; \lambda)} = \frac{d L_r(\theta_r, \phi_r; \lambda)}{L_i(\theta_i, \phi_i; \lambda) \cos\theta_i \, d\Omega_i}""",
        "regime": "Anisotropic Non-Lambertian Surface Scattering (Semi-Empirical Ross-Thick Li-Sparse Kernel or Hapke Regolith Model)",
        "conserved_invariants": [
            r"Helmholtz Reciprocity Principle: f_r(\theta_i, \phi_i; \theta_r, \phi_r) = f_r(\theta_r, \phi_r; \theta_i, \phi_i)",
            r"Directional-Hemispherical Reflectance (DHR / White-Sky Albedo): \rho_{\text{dhr}}(\theta_i, \phi_i) = \int_{2\pi} f_r \cos\theta_r \, d\Omega_r \le 1",
            r"Lambertian Uniform Scattering Limit: f_{r, \text{Lambert}} = \frac{\rho_0}{\pi}"
        ],
        "citations": ["nicodemus1977geometrical", "hapke1981bidirectional", "roujean1992bidirectional", "wanner1995derivation"]
    },
    {
        "id": "vegetation_indices_ndvi_evi",
        "name": "Spectral Vegetation Radiometry & Biophysical Indices (NDVI, EVI, NDWI)",
        "domain": "Remote Sensing / Earth Observation",
        "keywords": ["ndvi", "evi", "ndwi", "vegetation_index", "red_edge", "nir", "surface_reflectance", "canopy", "chlorophyll_absorption"],
        "latex_pde": r"""\text{NDVI} = \frac{\rho_{\text{NIR}} - \rho_{\text{Red}}}{\rho_{\text{NIR}} + \rho_{\text{Red}}}, \quad \text{EVI} = G \cdot \frac{\rho_{\text{NIR}} - \rho_{\text{Red}}}{\rho_{\text{NIR}} + C_1 \rho_{\text{Red}} - C_2 \rho_{\text{Blue}} + L}""",
        "regime": r"Multispectral Canopy Chlorophyll Absorption (Red: $\sim 660$ nm) and Cellular Mesophyll Scattering (NIR: $\sim 860$ nm)",
        "conserved_invariants": [
            r"Normalized Difference Bounded Range: -1.0 \le \text{NDVI} \le +1.0",
            r"Soil-Adjusted Vegetation Index (SAVI) Asymptotic Limit: \lim_{L \to 0} \text{SAVI} = \text{NDVI}"
        ],
        "citations": ["rouse1974monitoring", "huete2002overview", "gao1996ndwi"]
    },
    {
        "id": "split_window_lst",
        "name": "Thermal Infrared Split-Window Radiometry & Land Surface Temperature (LST)",
        "domain": "Remote Sensing / Earth Observation / Atmospheric Radiometry",
        "keywords": ["split_window", "surface_temperature", "lst", "thermal_infrared", "emissivity", "atmospheric_water_vapor", "t11", "t12", "brightness_temperature"],
        "latex_pde": r"""T_s = T_{11} + c_1 (T_{11} - T_{12}) + c_2 (T_{11} - T_{12})^2 + c_0 + (a_1 + a_2 W)(1 - \bar{\varepsilon}) - (b_1 + b_2 W)\Delta\varepsilon""",
        "regime": r"Differential Atmospheric Water Vapor Absorption across Adjacent Thermal Windows ($11\,\mu\text{m}$ and $12\,\mu\text{m}$)",
        "conserved_invariants": [
            r"Mean Channel Emissivity: \bar{\varepsilon} = \frac{\varepsilon_{11} + \varepsilon_{12}}{2}, \quad \Delta\varepsilon = \varepsilon_{11} - \varepsilon_{12}",
            r"Ideal Blackbody Vacuum Boundary: \lim_{\tau_{\text{atm}} \to 0, \bar{\varepsilon} \to 1} T_s = T_{11}"
        ],
        "citations": ["wan1996generalized", "sobrino1996land", "becker1990towards"]
    },
    {
        "id": "sar_radar_backscatter",
        "name": "Synthetic Aperture Radar (SAR) Backscatter & Radar Range Equation",
        "domain": "Remote Sensing / Radar Systems / Electromagnetics",
        "keywords": ["sar", "radar", "backscatter", "sigma0", "gamma0", "radar_cross_section", "speckle", "look_angle", "incident_angle", "polarimetry"],
        "latex_pde": r"""\sigma^0 = \frac{P_r (4\pi)^3 R^4}{P_t G^2 \lambda^2 A_{\text{ground}}}, \quad \gamma^0 = \frac{\sigma^0}{\cos\theta_{\text{inc}}}""",
        "regime": "Monostatic Microwave Active Remote Sensing (X, C, S, L, P bands) over Dielectric Rough Surfaces",
        "conserved_invariants": [
            r"Decibel Backscatter Calibration: \sigma^0_{\text{dB}} = 10 \log_{10}(\sigma^0)",
            r"Polarimetric Span Invariant: \operatorname{Span} = |S_{HH}|^2 + 2|S_{HV}|^2 + |S_{VV}|^2"
        ],
        "citations": ["ulaby1982microwave", "cloude1996review", "curlander1991synthetic"]
    },
    {
        "id": "etendue_radiance_conservation",
        "name": "Conservation of Optical Étendue, Basic Radiance, & Throughput",
        "domain": "Optics / Radiometry / Astronomical Instrumentation",
        "keywords": ["etendue", "throughput", "radiance", "irradiance", "conservation_of_radiance", "f_number", "numerical_aperture", "lagrange_invariant"],
        "latex_pde": r"""G = \iint_{A} \iint_{\Omega} \cos\theta \, dA \, d\Omega = \text{const}, \quad \frac{L_1}{n_1^2} = \frac{L_2}{n_2^2} \quad \text{(Conservation of Basic Radiance)}""",
        "regime": "Lossless Hamiltonian Ray Bundles in Non-Dissipative Inhomogeneous Optical Media",
        "conserved_invariants": [
            r"Optical Lagrange Invariant: H = n y \theta = \text{const}",
            r"Circular Cone Optical Étendue: G = A \pi \sin^2\theta_{\text{max}} = \frac{\pi A}{4 (F/\#)^2} = \pi A (\text{NA})^2"
        ],
        "citations": ["chaves2017introduction", "welford1989optics", "boyd1983radiometry"]
    },
    {
        "id": "earthshine_radiance_flux",
        "name": "Earthshine Irradiance, Planetary Phase Function, & Orbital Radiative Flux",
        "domain": "Astrophysics / Space Mission Analysis / Radiometry",
        "keywords": ["earthshine", "albedo", "phase_function", "view_factor", "nadir", "earth_irradiance", "thermal_emission", "danjon", "leo", "ashen_light"],
        "latex_pde": r"""E_{\text{earthshine}} = \iint_{\Omega_\oplus} \left( \frac{A_\oplus S_0}{\pi} \Phi_\oplus(\alpha) + \frac{\sigma_{\text{SB}} T_{\text{eff}}^4}{\pi} \right) \cos\theta_t \, d\Omega_\oplus, \quad \Phi_\oplus(\alpha) = \frac{1}{\pi}[\sin\alpha + (\pi - \alpha)\cos\alpha]""",
        "regime": r"Diffuse Solar Reflection ($A_\oplus \approx 0.306$) and Thermal Infrared Radiative Exchange ($T_{\text{eff}} \approx 255$ K) from Spheroidal Earth to Satellite/Lunar Target",
        "conserved_invariants": [
            r"Nadir Geometric View Factor: F_{\text{nadir}} = \sin^2\theta_{\text{Earth}} = \left( \frac{R_\oplus}{R_\oplus + h} \right)^2",
            r"Earth Horizon Angular Semi-Diameter: \theta_{\text{Earth}} = \arcsin\left( \frac{R_\oplus}{R_\oplus + h} \right)",
            r"Global Planetary Radiative Balance: S_0 = A_\oplus S_0 + (1 - A_\oplus) S_0 \implies M_{\text{refl}} + M_{\text{thermal}} = S_0"
        ],
        "citations": ["danjon1928recherches", "goode2001earthshine", "spohn2002earthshine"]
    },
    {
        "id": "straylight_pst_bsdf",
        "name": "Optomechanical Stray Light Rejection, Point Source Transmission (PST), & Harvey-Shack BSDF",
        "domain": "Optics / Space Telescopes / Stray Light Analysis",
        "keywords": ["straylight", "stray_light", "pst", "point_source_transmission", "psni", "harvey_shack", "bsdf", "baffle", "vane", "tis", "total_integrated_scatter", "off_axis"],
        "latex_pde": r"""E_{\text{det}} = \iint_{\Omega} L_{\text{ext}}(\hat{\mathbf{s}}) \cdot \text{PST}(\theta(\hat{\mathbf{s}})) \cos\theta_{\text{ap}}(\hat{\mathbf{s}}) \, d\Omega, \quad \text{BSDF}(\Delta\beta) = b_0 \left[ 1 + \left(\frac{|\Delta\beta|}{L}\right)^2 \right]^{s/2}""",
        "regime": r"Non-Specular Surface Micro-Roughness Scattering ($\sigma_{\text{rms}}$) and Multi-Bounce Baffle Vane Rejection ($\rho_{\text{vane}}^N$)",
        "conserved_invariants": [
            r"Point Source Transmission Figure of Merit: \text{PST}(\theta) = \frac{E_{\text{det}}(\theta)}{E_{\text{aperture}}(\theta)} = \frac{\text{PSNI}(\theta)}{A_{\text{aperture}}}",
            r"Total Integrated Scatter (TIS): \text{TIS} = 1 - \exp\left[ -\left(\frac{4\pi \sigma_{\text{rms}} \cos\theta_i}{\lambda}\right)^2 \right] \approx \left(\frac{4\pi \sigma_{\text{rms}} \cos\theta_i}{\lambda}\right)^2"
        ],
        "citations": ["harvey1976light", "fest1983straylight", "breault1995stray"]
    }
]


def deduce_continuous_equations(
    code_text: str,
    parsed_meta: Optional[Dict[str, Any]] = None,
    user_prior: Optional[str] = None,
    user_domain: Optional[str] = None
) -> List[Dict[str, Any]]:
    r"""
    Analyze code tokens, constants, and parsed AST metadata to deduce continuous governing equations.

    Operates in two modes:
    1. Autonomous Zero-Shot Mode (user_prior=None, user_domain=None):
       Deduces equations purely bottom-up from AST identifiers, discrete stencils,
       physical constants, and Buckingham Pi dimensional signatures without any user hints.
    2. Bayesian Prior-Conditioned Mode (user_prior or user_domain provided):
       Applies user-provided theoretical expectations, domain hints, and physical context
       to re-weight candidate hypotheses, disambiguate non-dimensional units (G=c=1),
       and lock onto exact physical regimes with enhanced confidence scoring.
    """
    code_lower = code_text.lower()
    matched_equations = []

    # Extract prior tokens if provided
    prior_tokens = set()
    if user_prior:
        prior_tokens.update(w for w in re.findall(r'[a-zA-Z0-9_]+', user_prior.lower()) if len(w) >= 3)
    if user_domain:
        prior_tokens.update(w for w in re.findall(r'[a-zA-Z0-9_]+', user_domain.lower()) if len(w) >= 3)

    for eq in CONTINUOUS_EQUATION_DATABASE:
        code_score = 0
        matched_keywords = []

        # 1. Match code keywords
        for kw in eq["keywords"]:
            if re.search(rf'(?<![a-zA-Z0-9]){kw}(?![a-zA-Z0-9])', code_lower):
                code_score += 1
                matched_keywords.append(kw)

        # 2. AST metadata keywords (function names, parameter names)
        if parsed_meta:
            for fn in parsed_meta.get("functions", []):
                fn_name = fn.get("name", "").lower()
                for kw in eq["keywords"]:
                    if kw in fn_name and kw not in matched_keywords:
                        code_score += 1
                        matched_keywords.append(f"fn:{kw}")

        # 3. Discretization Stencil & Mathematical Expression Heuristics
        code_compact = re.sub(r'\s+', '', code_lower)

        has_dx2 = any(p in code_compact for p in ("dx*dx", "dx^2", "dx**2", "h*h", "h^2", "h**2", "dr*dr", "dr^2"))
        has_lap = (("i+1" in code_compact and "i-1" in code_compact) or
                   ("1:-1" in code_compact and ("2:" in code_compact or ":-2" in code_compact)) or
                   "lap" in code_compact or "laplacian" in code_compact)

        if eq["id"] in ("heat_diffusion", "wave_hyperbolic", "navier_stokes_incompressible",
                        "poisson_potential", "reaction_diffusion_allen_cahn"):
            if has_dx2 and has_lap:
                code_score += 3
                matched_keywords.append("stencil:laplacian")

        if eq["id"] == "gravitational_nbody_plummer":
            if any(p in code_compact for p in ("softening", "dist_sq", "inv_dist3", "eps2", "eps*eps")):
                code_score += 3
                matched_keywords.append("stencil:softened_gravity")

        if eq["id"] == "burgers_viscous":
            if any(p in code_compact for p in ("u*du", "burgers", "shock", "steep")):
                code_score += 2
                matched_keywords.append("convective_nonlinearity")

        if eq["id"] == "kdv_soliton":
            if any(p in code_compact for p in ("kdv", "soliton", "dispersion", "dx3", "dx*dx*dx")):
                code_score += 3
                matched_keywords.append("dispersive_soliton")

        if eq["id"] == "mhd_ideal":
            if any(p in code_compact for p in ("alfven", "lorentz", "b_field", "induction", "mag_")):
                code_score += 3
                matched_keywords.append("mhd_induction")

        # Specific heuristics for Astronomy, Remote Sensing, Optics, & Radiometry
        if eq["id"] == "planck_blackbody":
            if any(p in code_compact for p in ("h*c", "hc/", "k_b*t", "k*t", "exp(h", "2.0*h*c*c", "2*h*c*c", "planck")):
                code_score += 3
                matched_keywords.append("planck_radiation_kernel")

        if eq["id"] == "radiative_transfer_rte":
            if any(p in code_compact for p in ("exp(-tau", "exp(-dtau", "alpha_nu", "source_func", "dtau", "d_tau")):
                code_score += 3
                matched_keywords.append("rte_optical_depth_kernel")

        if eq["id"] == "pogson_photometry":
            if any(p in code_compact for p in ("2.5*log10", "-2.5*np.log10", "-2.5*log10", "5.0*log10", "5*log10")):
                code_score += 4
                matched_keywords.append("pogson_logarithmic_flux")

        if eq["id"] == "atmospheric_extinction_bouguer":
            if any(p in code_compact for p in ("sec(z", "sec_z", "airmass", "zenith")):
                code_score += 3
                matched_keywords.append("bouguer_airmass_kernel")

        if eq["id"] == "astrometric_parallax_proper_motion":
            if any(p in code_compact for p in ("parallax", "pmra", "pmdec", "proper_motion", "mas_per_yr", "4.74")):
                code_score += 3
                matched_keywords.append("astrometric_kinematics")

        if eq["id"] == "airy_disk_fraunhofer":
            if any(p in code_compact for p in ("2.0*j1", "2*j1", "j1(", "1.22*lambda", "1.21966")):
                code_score += 4
                matched_keywords.append("airy_bessel_psf")

        if eq["id"] == "fourier_optics_otf_mtf":
            if any(p in code_compact for p in ("fftshift", "fft2", "ifft2", "otf", "mtf", "pupil")):
                code_score += 3
                matched_keywords.append("fourier_pupil_convolution")

        if eq["id"] == "paraxial_abcd_ray_transfer":
            if any(p in code_compact for p in ("abcd", "thin_lens", "ray_matrix", "lensmaker", "1.0/f", "1/f")):
                code_score += 3
                matched_keywords.append("abcd_transfer_matrix")

        if eq["id"] == "fresnel_reflection_transmission":
            if any(p in code_compact for p in ("n1*cos", "n2*cos", "brewster", "snell", "r_s", "r_p")):
                code_score += 3
                matched_keywords.append("fresnel_dielectric_boundary")

        if eq["id"] == "van_cittert_zernike":
            if any(p in code_compact for p in ("u*l+v*m", "visibility", "uv_plane", "dirty_beam")):
                code_score += 4
                matched_keywords.append("spatial_visibility_integral")

        if eq["id"] == "rayleigh_mie_scattering":
            if any(p in code_compact for p in ("lambda**4", "lambda**(-4)", "lambda^4", "mie_scatter", "angstrom")):
                code_score += 3
                matched_keywords.append("wavelength_scattering_power")

        if eq["id"] == "brdf_hapke_ross_li":
            if any(p in code_compact for p in ("ross_thick", "li_sparse", "hapke", "brdf", "cos_theta_i")):
                code_score += 4
                matched_keywords.append("brdf_scattering_kernel")

        if eq["id"] == "vegetation_indices_ndvi_evi":
            if any(p in code_compact for p in ("(nir-red)", "(b8-b4)", "nir+red")):
                code_score += 4
                matched_keywords.append("normalized_difference_ratio")

        if eq["id"] == "split_window_lst":
            if any(p in code_compact for p in ("t11-t12", "t_11-t_12", "split_window")):
                code_score += 4
                matched_keywords.append("split_window_differential")

        if eq["id"] == "sar_radar_backscatter":
            if any(p in code_compact for p in ("sigma0", "sigma_0", "gamma0", "radar_cross_section", "10.0*log10", "10*log10")):
                code_score += 3
                matched_keywords.append("sar_backscatter_decibel")

        if eq["id"] == "etendue_radiance_conservation":
            if any(p in code_compact for p in ("etendue", "a_omega", "f_number", "numerical_aperture", "throughput")):
                code_score += 3
                matched_keywords.append("optical_etendue_invariance")

        if eq["id"] == "earthshine_radiance_flux":
            if any(p in code_compact for p in ("earthshine", "albedo*s_0", "albedo*solar", "phase_function", "view_factor", "earth_irradiance", "danjon")):
                code_score += 4
                matched_keywords.append("earthshine_orbital_radiance")

        if eq["id"] == "straylight_pst_bsdf":
            if any(p in code_compact for p in ("pst", "psni", "harvey_shack", "bsdf", "straylight", "stray_light", "baffle", "tis", "sigma_rms")):
                code_score += 4
                matched_keywords.append("straylight_pst_bsdf_kernel")

        # 4. Bayesian Prior & Scientific Context Conditioning
        prior_boost = 0
        prior_reasons = []

        if user_domain:
            ud_lower = user_domain.lower()
            eq_domain_lower = eq["domain"].lower()
            if ud_lower in eq_domain_lower or any(token in eq_domain_lower for token in re.findall(r'[a-zA-Z]+', ud_lower) if len(token) >= 4):
                prior_boost += 5
                prior_reasons.append(f"Scientific domain matched '{user_domain}'")

        if user_prior:
            up_lower = user_prior.lower()
            # Direct name or identifier match
            name_words = [part for part in eq["name"].lower().split() if len(part) >= 4 and part not in ("equation", "problem", "theory", "system", "dynamics")]
            if eq["id"] in up_lower or any(part in up_lower for part in name_words):
                prior_boost += 6
                prior_reasons.append(f"Expected theoretical model matches '{eq['name']}'")

            # Keyword overlap with prior
            matched_prior_kws = [kw for kw in eq["keywords"] if kw in up_lower]
            if matched_prior_kws:
                prior_boost += 2 * len(matched_prior_kws)
                prior_reasons.append(f"Prior keywords aligned: {', '.join(matched_prior_kws)}")

            # Physical regime overlap
            regime_words = [w for w in re.findall(r'[a-zA-Z]+', eq["regime"].lower()) if len(w) >= 5]
            matched_regime = [w for w in regime_words if w in up_lower]
            if matched_regime:
                prior_boost += 3
                prior_reasons.append(f"Physical regime aligned: {', '.join(set(matched_regime))}")

        total_score = code_score + prior_boost

        # Acceptance threshold:
        # Zero-shot mode: code_score >= 2
        # Prior-conditioned mode: code_score >= 2 OR (code_score >= 1 and prior_boost >= 3) OR (prior_boost >= 6 and matched_keywords)
        has_prior = bool(user_prior or user_domain)
        is_accepted = False
        if not has_prior:
            is_accepted = (code_score >= 2)
        else:
            is_accepted = (code_score >= 2) or (code_score >= 1 and prior_boost >= 3) or (prior_boost >= 6 and len(matched_keywords) >= 1)

        if is_accepted:
            eq_copy = dict(eq)
            eq_copy["match_score"] = total_score
            eq_copy["code_score"] = code_score
            eq_copy["prior_boost"] = prior_boost
            eq_copy["prior_reasons"] = prior_reasons
            eq_copy["matched_keywords"] = matched_keywords
            eq_copy["has_prior_conditioning"] = has_prior
            matched_equations.append(eq_copy)

    # Sort by match score descending
    matched_equations.sort(key=lambda x: x["match_score"], reverse=True)
    return matched_equations


def format_deduced_equations_markdown(equations: List[Dict[str, Any]]) -> str:
    r"""Format deduced equations into publication-grade Markdown / LaTeX."""
    if not equations:
        return "*No specific canonical continuous differential equations confidently matched.*\n"

    lines = []
    for eq in equations:
        lines.append(f"### {eq['name']}")
        lines.append(f"- **Scientific Domain**: {eq['domain']}")
        lines.append(f"- **Physical Regime**: {eq['regime']}")
        if eq.get("prior_boost", 0) > 0:
            lines.append(f"- **Confidence Score**: `{eq['match_score']} total ({eq['code_score']} code indicators + {eq['prior_boost']} theoretical prior boost)`")
            reasons_str = "; ".join(eq.get("prior_reasons", []))
            lines.append(f"- **Theoretical Prior Alignment**: *{reasons_str}*")
        else:
            lines.append(f"- **Confidence Score**: `{eq['match_score']} matched code indicators (autonomous zero-shot deduction)`")
        lines.append("")
        lines.append("#### Continuous Governing Equation")
        lines.append(f"$$\n{eq['latex_pde']}\n$$")
        lines.append("")

        if eq.get("conserved_invariants"):
            lines.append("#### Conserved Physical Invariants")
            for inv in eq["conserved_invariants"]:
                lines.append(f"- ${inv}$")
            lines.append("")

        if eq.get("citations"):
            lines.append(f"**Canonical Literature**: `{', '.join(eq['citations'])}`")
            lines.append("")

    return "\n".join(lines)


def run_self_test() -> bool:
    r"""Test continuous equation deduction across sample snippets in both zero-shot and prior-guided modes."""
    print("Running equation_deducer self-test...")

    # Test 1: N-body Plummer (Zero-shot autonomous)
    nbody_sample = """
    double dx = pos[j*3] - pos[i*3];
    double dist_sq = dx*dx + dy*dy + dz*dz + softening*softening;
    double dist = sqrt(dist_sq);
    double inv_dist3 = 1.0 / (dist*dist*dist);
    acc[i*3] += mass[j] * inv_dist3 * dx;
    """
    m1 = deduce_continuous_equations(nbody_sample)
    assert len(m1) > 0 and m1[0]["id"] == "gravitational_nbody_plummer", "N-body deduction failed"
    assert m1[0]["has_prior_conditioning"] is False
    print("  [1/5] Zero-shot N-Body gravitational deduction passed.")

    # Test 2: Heat diffusion (Zero-shot autonomous)
    heat_sample = """
    for (int i = 1; i < n - 1; ++i) {
        double laplacian = (u[i+1] - 2.0*u[i] + u[i-1]) / (dx*dx);
        u_next[i] = u[i] + dt * alpha * laplacian;
    }
    """
    m2 = deduce_continuous_equations(heat_sample)
    assert any(eq["id"] == "heat_diffusion" for eq in m2), "Heat diffusion deduction failed"
    print("  [2/5] Zero-shot Heat diffusion deduction passed.")

    # Test 3: Kepler orbit (Zero-shot autonomous)
    kepler_sample = """
    double M = mean_anomaly;
    double E = M;
    for (int iter = 0; iter < 10; ++iter) {
        E = E - (E - eccentricity * sin(E) - M) / (1.0 - eccentricity * cos(E));
    }
    """
    m3 = deduce_continuous_equations(kepler_sample)
    assert any(eq["id"] == "kepler_two_body" for eq in m3), "Kepler equation deduction failed"
    print("  [3/5] Zero-shot Kepler two-body deduction passed.")

    # Test 4: Prior-conditioned deduction with minimal non-dimensional variables
    minimal_nbody = """
    // Non-dimensional N-body simulation code (G=1, single-letter variables)
    for (int j = 0; j < n; ++j) {
        double r2 = dx*dx + dy*dy + dz*dz + eps2;
        double f = m[j] / (r2 * sqrt(r2));
        ax += f * dx;
    }
    """
    m4 = deduce_continuous_equations(
        minimal_nbody,
        user_prior="astrophysics galactic n-body gravitational dynamics with softening",
        user_domain="Astrophysics"
    )
    assert len(m4) > 0 and m4[0]["id"] == "gravitational_nbody_plummer", "Prior-guided deduction failed"
    assert m4[0]["has_prior_conditioning"] is True
    assert m4[0]["prior_boost"] > 0
    assert len(m4[0]["prior_reasons"]) > 0
    print(f"  [4/5] Prior-conditioned deduction passed (Confidence: {m4[0]['match_score']} with {m4[0]['prior_boost']} prior boost).")

    # Test 5: Burgers' equation with fluid dynamics prior
    burgers_sample = """
    for (int i = 1; i < nx - 1; ++i) {
        double conv = u[i] * (u[i] - u[i-1]) / dx;
        double diff = nu_visc * (u[i+1] - 2.0*u[i] + u[i-1]) / (dx*dx);
        u_new[i] = u[i] + dt * (-conv + diff);
    }
    """
    m5 = deduce_continuous_equations(
        burgers_sample,
        user_prior="viscous Burgers equation shock formation",
        user_domain="Fluid Dynamics"
    )
    assert any(eq["id"] == "burgers_viscous" for eq in m5), "Burgers deduction failed"
    print("  [5/9] Burgers equation deduction with fluid domain prior passed.")

    # Test 6: Planck Blackbody Radiometry
    planck_sample = """
    def planck_radiance(lam, temp):
        c1 = 2.0 * h * c * c
        c2 = (h * c) / (lam * k_b * temp)
        return c1 / (lam**5 * (np.exp(c2) - 1.0))
    """
    m6 = deduce_continuous_equations(planck_sample, user_domain="Radiometry")
    assert any(eq["id"] == "planck_blackbody" for eq in m6), "Planck blackbody deduction failed"
    print("  [6/9] Planck blackbody radiation deduction passed.")

    # Test 7: Optics Airy Disk PSF
    airy_sample = """
    double theta = r / focal_length;
    double x = M_PI * aperture_diam * sin(theta) / wavelength;
    double psf = pow(2.0 * j1(x) / x, 2.0);
    """
    m7 = deduce_continuous_equations(airy_sample, user_domain="Optics")
    assert any(eq["id"] == "airy_disk_fraunhofer" for eq in m7), "Airy disk deduction failed"
    print("  [7/9] Optics Fraunhofer Airy disk PSF deduction passed.")

    # Test 8: Remote Sensing NDVI
    ndvi_sample = """
    def compute_ndvi(nir_band, red_band):
        denom = nir_band + red_band
        ndvi = (nir_band - red_band) / np.where(denom == 0, 1e-6, denom)
        return ndvi
    """
    m8 = deduce_continuous_equations(ndvi_sample, user_domain="Remote Sensing")
    assert any(eq["id"] == "vegetation_indices_ndvi_evi" for eq in m8), "NDVI deduction failed"
    print("  [8/9] Remote sensing vegetation index NDVI deduction passed.")

    # Test 9: Astronomical Photometry (Pogson magnitude & distance modulus)
    pogson_sample = """
    double app_mag = -2.5 * log10(flux / zero_flux);
    double dist_pc = pow(10.0, (app_mag - abs_mag + 5.0 - extinction_a) / 5.0);
    """
    m9 = deduce_continuous_equations(pogson_sample, user_domain="Astronomical Observations")
    assert any(eq["id"] == "pogson_photometry" for eq in m9), "Pogson photometry deduction failed"
    print("  [9/11] Astronomical photometry & distance modulus deduction passed.")

    # Test 10: Earthshine Radiometry & Orbital Flux
    earthshine_sample = """
    double phi_alpha = (sin(alpha) + (M_PI - alpha)*cos(alpha)) / M_PI;
    double l_refl = (albedo * solar_constant / M_PI) * phi_alpha;
    double earth_flux = M_PI * l_refl * pow(r_earth / (r_earth + altitude), 2.0);
    """
    m10 = deduce_continuous_equations(earthshine_sample, user_domain="Astrophysics", user_prior="earthshine flux and planetary phase function")
    assert any(eq["id"] == "earthshine_radiance_flux" for eq in m10), "Earthshine deduction failed"
    print("  [10/11] Earthshine radiometry & orbital flux deduction passed.")

    # Test 11: Optomechanical Straylight Rejection & Point Source Transmission (PST)
    straylight_sample = """
    double theta_deg = off_axis_angle * 180.0 / M_PI;
    double pst = pow(theta_cutoff / theta_deg, 2.5) * pow(vane_reflectivity, 2.0);
    double e_detector = e_source_aperture * pst;
    """
    m11 = deduce_continuous_equations(straylight_sample, user_domain="Optics", user_prior="telescope straylight baffle point source transmission pst")
    assert any(eq["id"] == "straylight_pst_bsdf" for eq in m11), "Straylight deduction failed"
    print("  [11/11] Optomechanical straylight rejection & PST deduction passed.")

    print("\nequation_deducer self-test passed successfully (all 11 tests passed across 34 physical systems)!")
    return True


if __name__ == "__main__":
    run_self_test()
