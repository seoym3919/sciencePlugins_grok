---
name: deduce-physics-model
description: Analyze equations and variable interactions in code to deduce underlying physical regimes, equations of state, force potentials, and physical validity boundaries.
argument-hint: "<file_or_dir>"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:deduce-physics-model

Inspects scientific routines to identify the high-level physical theory, constitutive equations, and thermodynamic regimes.

## Capabilities

1. **Equation of State (EOS) Deduction**:
   - Detects whether gas dynamics assumes isothermal ($P = c_s^2 \rho$), adiabatic/polytropic ($P = K \rho^\gamma$), ideal gas ($P = (\gamma-1)\rho e$), or degenerate Fermi gas.
2. **Potential & Force Laws**:
   - Deduces whether gravitational forces use point-mass Keplerian potentials, Plummer softened potentials ($V = -GM/\sqrt{r^2+\epsilon^2}$), Hernquist/Jaffe profiles, or NFW dark matter halos.
3. **Conservation & Symplectic Laws**:
   - Identifies whether the scheme is Hamiltonian and preserves symplectic 2-forms (Verlet/Leapfrog) or dissipative (implicit Euler, artificial viscosity).
4. **Physical Regime & Bounds**:
   - Highlights domain approximations:
     - Non-relativistic ($v \ll c$) vs. relativistic ($v \approx c$).
     - Collisionless / Vlasov-Poisson vs. collisional / Boltzmann.
     - Thin-disk ($H/R \ll 1$) vs. 3D geometry.
     - Electrostatic vs. full electrodynamic.
