---
name: reverse-theory
description: Reverse-engineers scientific codebases into continuous LaTeX equations, stencil Taylor expansions, Buckingham Pi invariants, CODATA/IAU constants, and PDF research manuscripts.
argument-hint: "<file_or_dir>"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:reverse-theory

Reverse-engineers an entire codebase or repository directory (or individual module) back to its theoretical origins, continuous mathematical formulations, physical subsystems, and canonical literature provenance.
Bundled sub-skills live at `../<name>/SKILL.md` (`buckingham-pi`, `decompile-stencil`, `decompile-symplectic`, `deduce-equation`, `deduce-physics-model`, `generate-theory-manuscript`, `identify-constants`, `reconstruct-docstrings`, `roundtrip-verify`, `scan-codebase-theory`).

## When to use

- Handed an undocumented scientific codebase, simulation repository, or complex algorithm directory across Python, Fortran, C/C++, CUDA, Julia, MATLAB, Rust, or R.
- Needing to reconstruct the continuous mathematical governing equations (PDEs/ODEs), physical subsystems, and inter-module dependencies across the whole project.
- Preparing a comprehensive mathematical specification (`CODEBASE_THEORY_SPEC.md`) or camera-ready academic research paper (`CODEBASE_THEORY_MANUSCRIPT.pdf`) for the repository.
- Reconstructing in-place publication-grade LaTeX docstrings throughout all source files in the codebase.
- Extracting global Buckingham $\Pi$ dimensionless scaling invariants across coupled variables.

## Execution Workflow

1. **Target Identification (Directory-First)**:
   - Identify target codebase directory (defaults to current working directory `.` or specified directory `src/`).
   - If user specifies an isolated file, single-file mode is supported, but codebase-wide multi-file analysis is the primary operating mode.

2. **Recursive Codebase Analysis & Static Engine**:
   - Run the autonomous reverse-engineering engine over the directory:
     ```bash
     python3 "<plugin-root>/scripts/reverse_theory_cli.py" <directory> \
       --domain "<Domain Hint>" \
       --prior "<Expected Physical Model / Context>" \
       --out <directory>/CODEBASE_THEORY_SPEC.md
     ```
   - Optional codebase-wide generation flags:
     - `--manuscript`: Authors and compiles a complete academic research paper (`CODEBASE_THEORY_MANUSCRIPT.pdf`). Every symbol of every display equation is explained next to it and geometry is drawn; the run prints `Equation-symbol check: PASS|FAIL` and exits with status 1 on FAIL (`--draft` accepts a draft).
     - `--reconstruct`: Recursively injects continuous LaTeX docstrings into all source files in-place.

3. **Theoretical Architecture Synthesis (Spawn `theory-extractor`)**:
   - Spawn a subagent with `subagent_type` `theoryextractor:theory-extractor` (it inherits the session model) and give it the target directory and generated `CODEBASE_THEORY_SPEC.md`.
   - `theory-extractor` synthesizes:
     - The coupled system of governing continuous PDEs/ODEs in LaTeX across modules.
     - The physical subsystem decomposition and cross-module physics pipeline.
     - Global conserved quantities & Noetherian invariants (energy, mass, symplecticity).
     - Global Buckingham $\Pi$ scaling groups across all codebase variables.
     - Complete consolidated BibTeX bibliography for the repository.

4. **Check the LaTeX you write yourself**: every LaTeX file you deliver must pass `python3 "<plugin-root>/scripts/check_equation_symbols.py" <file.tex>` (exit status 0) before you call it finished: a where-block explaining each symbol after each display equation, and figures for geometry. See the `check-equation-symbols` skill.

5. **Produce Artifacts**:
   - Save the markdown specification to the project root as `CODEBASE_THEORY_SPEC.md`.
