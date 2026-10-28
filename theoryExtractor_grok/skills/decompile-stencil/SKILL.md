---
name: decompile-stencil
description: Reverse-engineer a finite-difference or finite-volume stencil into its continuous differential operator with truncation-error order. Use when asked which PDE operator a stencil approximates.
argument-hint: "<stencil expression or file>"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:decompile-stencil

Takes discrete spatial or temporal update stencils from code and reverse engineers the continuous differential equation, truncation error order, and dissipation/dispersion characteristics.

## Usage

Provide the discrete weights and spacing denominator, or point to a code loop:

```text
/theoryextractor:decompile-stencil -1:1, 0:-2, 1:1 / dx^2
```

```text
/theoryextractor:decompile-stencil Examine lines 45-60 of solver.py and decompile the advection-diffusion stencil.
```

## How it works

1. **Symbolic Taylor Expansion**:
   Expands each discrete neighbor $u(x + k\Delta x)$ in Taylor series around $x$:
   $$u(x + k\Delta x) = u(x) + k\Delta x u'(x) + \frac{k^2\Delta x^2}{2} u''(x) + \dots$$
2. **Operator Recovery**:
   Sums the stencil weights to extract the lowest-order non-vanishing derivative ($\frac{\partial u}{\partial x}$, $\frac{\partial^2 u}{\partial x^2}$, etc.).
3. **Truncation Error Analysis**:
   Extracts leading error terms to determine asymptotic convergence order ($O(\Delta x)$, $O(\Delta x^2)$, $O(\Delta x^4)$).
4. **Dissipation & Dispersion Classification**:
   - Even-order leading error $\implies$ Artificial numerical dissipation.
   - Odd-order leading error $\implies$ Spurious numerical dispersion.
