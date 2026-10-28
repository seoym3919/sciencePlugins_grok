---
name: generate-theory-manuscript
description: Authors a publication-grade LaTeX academic research paper (.tex) from extracted code theory and compiles it to PDF via pdflatex.
argument-hint: "<file> [--compile]"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:generate-theory-manuscript

Takes the reverse-engineered mathematical models, continuous governing equations, discretization stencils, dimensional groups, and BibTeX citations extracted from code, and automatically authors a camera-ready LaTeX academic paper (`theory_manuscript.tex`), compiling it directly to PDF via `pdflatex`.

## Usage

Generate and compile theory paper:
```text
/theoryextractor:generate-theory-manuscript simulation.cu --compile
```

Run via CLI:
```bash
python3 "<plugin-root>/scripts/manuscript_generator.py" solver.cpp --compile --out paper.tex
```

## Symbols and figures (checked)

Every display equation in the manuscript is followed by a `description` block that explains each of its symbols with its meaning and SI unit, and equations with geometry (Kepler's equation, the N-body force, the Lane--Emden profile, Fresnel reflection, radiative transfer, the Earth's horizon, the BRDF angles, ABCD matrices, finite-difference stencils) get a TikZ figure drawn from the exact relation, with a caption, a reference in the text and a description of every labelled symbol. The generator runs `check_equation_symbols.py` on what it wrote, prints `Equation-symbol check: PASS|FAIL`, and exits with status 1 on FAIL. A symbol the glossary (`scripts/symbol_glossary.py`) does not know is written as an `UNDEFINED` placeholder that fails the check: establish its meaning from the code or the literature and add it; do not invent one. `--draft` accepts a draft that still has gaps. Say the symbols are explained only after the check passes. See the `check-equation-symbols` skill.

## Manuscript Structure

- **Title & Abstract**: Problem description, detected language, and summary of deduced continuous systems.
- **Section 1: Introduction & Source Inventory**: Executable functions and parameter metadata.
- **Section 2: Continuous Governing Equations**: Exact PDEs/ODEs in formal LaTeX with physical regimes and conserved quantities.
- **Section 3: Discretization Stencils & Truncation Errors**: Asymptotic orders $\mathcal{O}(\Delta x^p)$ and numerical dissipation vs. dispersion.
- **Section 4: Buckingham $\Pi$ Scaling Analysis**: Nullspace dimension and dimensionless invariant numbers.
- **Section 5: Literature Provenance**: Canonical BibTeX citations of seminal papers.
