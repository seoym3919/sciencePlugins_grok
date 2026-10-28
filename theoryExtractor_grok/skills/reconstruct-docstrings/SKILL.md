---
name: reconstruct-docstrings
description: Generate publication-grade LaTeX docstrings, literature citations, and variable dimension tables directly from extracted theories to enrich undocumented code.
argument-hint: "<directory>"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:reconstruct-docstrings

Generates and inserts publication-quality docstrings conforming to `scienceStack` into legacy or undocumented functions.

## Output Specification

Generated docstrings include:
1. **Governing Continuous Equation**: Stated in continuous LaTeX ($.. math::$ or raw docstrings).
2. **Canonical Literature Reference**: Paper or textbook title, author, year, chapter, and equation number.
3. **Coordinate Systems & Sign Conventions**: Explaining active coordinates and sign definitions.
4. **Parameter Table**:
   - Math symbol ($\rho, \nu, \mathbf{a}$)
   - Identifier name in code
   - Physical dimensions ($[M]^a [L]^b [T]^c$)
   - Units (SI or CGS)
   - Domain bounds ($r > 0$, $T \ge 0$)
