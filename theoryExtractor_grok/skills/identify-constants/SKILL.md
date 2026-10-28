---
name: identify-constants
description: Find numeric literals and magic numbers in code and match them to CODATA / IAU physical and astronomical constants. Use when asked what a constant in code is, or to audit constants and units.
argument-hint: "<file_or_dir>"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:identify-constants

Identifies the physical, astronomical, and mathematical origin of numeric literals and magic numbers in code.

## Usage

```text
/theoryextractor:identify-constants src/physics/orbits.py
```

```text
/theoryextractor:identify-constants 6.6743e-11
```

## Database Coverage

- **Fundamental Constants (CODATA 2022)**: $c, G, h, \hbar, k_B, \sigma_{\text{SB}}, a_{\text{rad}}, e, m_e, m_p, N_A, R_{\text{gas}}, \alpha, \sigma_T, g_0, P_0$ in both SI and CGS.
- **Astronomical Constants (IAU 2015)**: $M_\odot, R_\odot, L_\odot, \text{AU}, \text{pc}, \text{ly}, M_\oplus, R_\oplus, M_{\text{Jup}}, t_{\text{yr}}, t_{\text{day}}$.
- **Fluid & Thermodynamic Ratios**: Adiabatic indices $\gamma \in \{5/3, 7/5, 4/3\}$, gas constant ratios.
- **Mathematical & Normalization Factors**: $\pi, 2\pi, 4\pi, \frac{4}{3}\pi, \sqrt{2}, \frac{1}{\sqrt{2}}, \frac{1}{\sqrt{2\pi}}, e, \ln(2), \gamma_E$.
- **Coordinate & Angular Conversions**: Degrees $\leftrightarrow$ Radians ($\pi/180$), Arcseconds $\leftrightarrow$ Radians ($\pi/(180 \times 3600)$).
