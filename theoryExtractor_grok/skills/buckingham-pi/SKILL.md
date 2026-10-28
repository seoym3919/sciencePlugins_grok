---
name: buckingham-pi
description: Buckingham Pi dimensional analysis: exact dimensionless groups for a set of physical variables. Use when asked for dimensionless numbers, scaling laws, or non-dimensionalization.
argument-hint: "<symbols...>"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:buckingham-pi

Computes exact dimensional null spaces using rational arithmetic to deduce non-dimensional scaling invariants from physical parameters and variable signatures.

## Usage

Provide variable names or physical parameter lists:

```text
/theoryextractor:buckingham-pi rho v L mu
```

Or run directly via command line:

```bash
python3 "<plugin-root>/scripts/buckingham_pi.py" rho v L mu
python3 "<plugin-root>/scripts/buckingham_pi.py" G M r v
```

## How It Works

1. **Dimensional Basis Formulation**:
   Each physical quantity $q_j$ is mapped to its exponent vector over SI base dimensions $[M, L, T, \Theta, I]$:
   $$[q_j] = M^{d_{1j}} L^{d_{2j}} T^{d_{3j}} \Theta^{d_{4j}} I^{d_{5j}}$$

2. **Rational Null-Space Computation**:
   Constructs the $5 \times n$ dimensional matrix $D_{ij}$ and computes its exact kernel $\ker(D)$ over the field of rational numbers $\mathbb{Q}$ using Reduced Row Echelon Form (RREF):
   $$\sum_{j=1}^n D_{ij} \alpha_j = 0, \quad \forall i \in \{1, \dots, 5\}$$

3. **Continuous Invariant Construction**:
   Transforms each basis vector $\boldsymbol{\alpha}$ into a normalized dimensionless $\Pi$-group:
   $$\Pi_k = \prod_{j=1}^n q_j^{\alpha_j}$$

4. **Canonical Dimensionless Catalog Matching**:
   Compares derived $\Pi$-groups against canonical dimensionless numbers:
   - Reynolds Number: $\mathrm{Re} = \frac{\rho v L}{\mu}$
   - Mach Number: $\mathrm{Ma} = \frac{v}{c_s}$
   - Courant-Friedrichs-Lewy Number: $\mathrm{CFL} = \frac{v \Delta t}{\Delta x}$
   - Jeans Non-Dimensional Mass / Length: $\Pi_{\text{Jeans}} = \frac{G \rho L^2}{c_s^2}$
   - Gravitational Virial Ratio: $\Pi_{\text{virial}} = \frac{G M}{r v^2}$
   - Plasma Beta: $\beta = \frac{2 \mu_0 P}{B^2}$
