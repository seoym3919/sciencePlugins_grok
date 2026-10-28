# theoryExtractor: Universal Scientific Theory & Equation Decompiler

![Grok Plugin](https://img.shields.io/badge/Grok-Plugin%20v0.2.0-blue.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**theoryExtractor** is a Grok plugin engineered to **reverse-engineer scientific codebases and directories across ANY programming language back to their continuous governing mathematical equations (LaTeX), physical regimes, coordinate frames, conserved Noether invariants, and literature provenance.**

It operates as an automated theoretical physicist and numerical analyst across the entire codebase—recursively discovering simulation routines in **Python, Fortran, C/C++, CUDA/HIP, Julia, MATLAB/Octave, Rust, and R**, mapping cross-module physics pipelines, and synthesizing publication-grade mathematical models and camera-ready LaTeX research papers.

---

## 1. Installation & How to Use

### Installation

Install this directory as a Grok plugin:

```bash
grok plugin validate /home/seo3919/AI_skills/theoryExtractor_grok
grok plugin install /home/seo3919/AI_skills/theoryExtractor_grok --trust
```

`grok plugin install` turns the plugin on. Skills, agents, hooks, and MCP servers load after the folder is trusted. Confirm with `grok plugin list` and `grok plugin details theoryextractor`. When a skill name is ambiguous it shows as `/theoryextractor:<skill>`. For one process only, without installing, use `grok agent --plugin-dir /home/seo3919/AI_skills/theoryExtractor_grok stdio`.

`<plugin-root>` in skills and agents is this directory. Resolve it from the file you are reading: two directories above a `skills/<name>/SKILL.md`, or the parent of `agents/`. `$GROK_PLUGIN_ROOT` is set for plugin hooks, not for ordinary shell commands.


---

### How to Use

#### Method A: Interactive Slash Commands in Grok

In the Grok session, trigger specialized reverse-engineering workflows directly over directories or modules:

| Command | Action & Capabilities | Example Prompt |
| :--- | :--- | :--- |
| **`/theoryextractor:reverse-theory`** | **Master codebase-wide command**: reverse-engineers an entire directory/repository (or module), mapping physical subsystems, continuous equations, and citations. | `/theoryextractor:reverse-theory [directory] --out CODEBASE_THEORY_SPEC.md` |
| **`/theoryextractor:scan-codebase-theory`** | Scans multi-file repositories recursively and synthesizes a unified `CODEBASE_THEORY_SPEC.md`. | `/theoryextractor:scan-codebase-theory src/` |
| **`/theoryextractor:deduce-equation`** | Deduces continuous governing equations across 34+ physical systems in LaTeX. | `/theoryextractor:deduce-equation src/nbody/ --domain "Astrophysics"` |
| **`/theoryextractor:decompile-stencil`** | Symbolic Taylor expansions on finite-difference stencils to derive continuous differential operators ($\nabla^2 u$) and $\mathcal{O}(\Delta x^p)$ truncation error. | `/theoryextractor:decompile-stencil src/kernels/laplacian.cu` |
| **`/theoryextractor:identify-constants`** | Matches numeric literals and magic ratios against 150+ CODATA 2022 and IAU 2015 constants across files. | `/theoryextractor:identify-constants src/radiation/` |
| **`/theoryextractor:buckingham-pi`** | Solves dimensional null spaces over $[M, L, T, \Theta, I]$ to extract dimensionless invariants ($Re, Ma, CFL, Ro$) across codebase variables. | `/theoryextractor:buckingham-pi Analyze all variables in fluid_solver/` |
| **`/theoryextractor:decompile-symplectic`** | Classifies time-steppers and deduces conserved Baker-Campbell-Hausdorff (BCH) Shadow Hamiltonians $\widetilde{H}$. | `/theoryextractor:decompile-symplectic src/integrators/leapfrog.cpp` |
| **`/theoryextractor:generate-theory-manuscript`**| Authors a camera-ready academic research paper (`.tex`) and compiles it to PDF via `pdflatex`. | `/theoryextractor:generate-theory-manuscript src/ --manuscript` |
| **`/theoryextractor:reconstruct-docstrings`** | Enriches undocumented code throughout the directory with publication-grade LaTeX docstrings in-place. | `/theoryextractor:reconstruct-docstrings src/ --reconstruct` |
| **`/theoryextractor:roundtrip-verify`** | Evaluates a legacy and a refactored function on the same inputs (a JSON file, or seeded random samples plus fixed probes) one trial at a time (elementwise atol + rtol, ULP and sign bit; rtol default `1e-12`) and calls each function twice. Each run is logged with file hashes (`.verification/log.jsonl`); a tolerance loosened after a failure on unchanged files is withheld (exit 3) until a tolerance-approvals file names that failed line. | `/theoryextractor:roundtrip-verify --legacy old.py:f --refactored new.py:f --inputs trials.json` |
| **`/theoryextractor:deduce-physics-model`** | Analyzes variable interactions to deduce physical regimes, EOS, and validity boundaries. | `/theoryextractor:deduce-physics-model src/eos/` |

#### Method B: Subagent Autonomous Orchestration

Grok automatically routes complex reverse-engineering prompts to the consolidated theoretical subagent:
- **`theory-extractor`** (inherits the session model): Lead theoretical reverse-engineering coordinator. Traverses directories, connects cross-module physics, executes symbolic stencil Taylor expansions and CODATA/IAU constant matching, and synthesizes whole-codebase mathematical specifications.

#### Method C: Standalone Zero-Token CLI (Offline Execution)

Run reverse-engineering engines directly in the terminal targeting directories or files at zero LLM token cost:

```bash
# 1. Reverse engineer entire codebase directory (generates CODEBASE_THEORY_SPEC.md)
python3 scripts/reverse_theory_cli.py /path/to/codebase

# 2. Codebase-wide reverse engineering with domain hints and PDF manuscript compilation
python3 scripts/reverse_theory_cli.py /path/to/codebase \
  --domain "Astrophysics" \
  --prior "Galactic N-body dynamics with Plummer softening" \
  --manuscript

# 3. Recursively enrich all scientific source files across the codebase with LaTeX docstrings in-place
python3 scripts/reverse_theory_cli.py /path/to/codebase --reconstruct

# 4. Reverse engineer a specific isolated source file
python3 scripts/reverse_theory_cli.py simulation.cu --out theory_report.md

# 5. Earthshine Radiometry & Telescope Stray Light Calculations
python3 scripts/earthshine_straylight_calculator.py \
  --altitude 550 --phase 30 --off-axis 45 \
  --aperture 0.3 --baffle-len 1.0 --sigma-rms 1.2

# 6. Run full 7-subsystem self-test suite
python3 scripts/reverse_theory_cli.py --self-test

# 7. Check that every symbol of every display equation in a LaTeX file is explained
python3 scripts/check_equation_symbols.py paper.tex       # exit 0 pass, 1 problem, 2 nothing checked
```

#### Every symbol explained, geometry drawn

A theory manuscript that shows an equation without saying what its letters mean is not finished, so this is checked by a script, not left to the author:

- Each display equation is followed by a `description` block ("where ...") that explains every symbol with its meaning and SI unit. Latin and Greek letters, decorated letters (`\mathbf{r}`, `\hat{u}`), operators such as `\nabla` and `\partial`, and named quantities (`\text{NDVI}`) all count; a labelled subscript (`T_{11}`) is part of the symbol; an index (`\mathbf{r}_i`) is covered by a generic entry once `i` is explained too.
- Equations whose symbols are geometric get a TikZ figure drawn from the exact relation (Kepler's equation, the N-body force, the Lane--Emden profile, Fresnel reflection, radiative transfer, the Earth's horizon seen from a satellite, the BRDF angles, ABCD ray transfer, finite-difference stencils): captioned, referred to in the text, and with a description of every labelled symbol.
- `manuscript_generator.py` and `reverse_theory_cli.py --manuscript` take the meanings from `scripts/symbol_glossary.py` (all 34 deducible equations, their conserved quantities, the stencil and Buckingham-Pi tables), run `scripts/check_equation_symbols.py` on what they wrote, print `Equation-symbol check: PASS|FAIL` and exit with status 1 on FAIL. A symbol the glossary does not know becomes an explicit `UNDEFINED` placeholder that fails the check: a generator never makes up a meaning.
- The generators' `--draft` flag accepts a draft that still has gaps (exit status 0, the failure is still printed).
- For LaTeX written by hand, the `theory-extractor` agent and the `check-equation-symbols` skill require the same and the same check.

The check reads the LaTeX; it cannot judge whether an explanation is *correct*. The glossary texts are written definitions with SI units, reviewed by hand, and the geometry figures are tested against the relations they draw (Kepler's anomaly relations, Snell's law, the horizon angle, the exact $n=1$ Lane--Emden solution). Inline math in prose is not inspected. `docs/theoryExtractor_manual.tex` itself predates the rule and does not yet pass it.

---

## 2. The Problem: The "Lost Theory" Crisis

In computational science, astrophysics, fluid dynamics, climate modeling, and numerical simulation, decades of production code suffer from **theoretical amnesia**:
- Cryptic identifiers (`q1, fac3, x_tmp, c_0`) replace clear physical symbols ($\mathbf{r}, \kappa, \rho, \boldsymbol{\sigma}$).
- Magic numeric literals (`6.6743e-11`, `1.989e30`, `5.67e-8`, `1.6666667`) are hard-coded without units or physical names.
- Discretization stencils hide the continuous partial differential equations (PDEs) they were meant to approximate.
- Implicit physical assumptions (e.g. polytropic equations of state, thin-disk approximations, collisionless Vlasov-Poisson dynamics, non-relativistic limits) remain undocumented.

**theoryExtractor solves this.** It recursively traverses codebases, detects physical constants across modules, performs symbolic Taylor expansions on stencils, deduces continuous mathematical equations in formal LaTeX, and cross-references canonical literature citations.

---

## 3. Core Capabilities & Polyglot Architecture

```
   Polyglot Scientific Codebase / Directory (Python, Fortran, C/C++, CUDA, Julia, MATLAB, Rust, R)
                                      │
                                      ▼
                        [scripts/codebase_theory_scanner.py]
            Extracts Multi-File Routines, Array Stencils, Floats, and Evolution Loops
                                      │
        ┌─────────────────────────────┼─────────────────────────────┐
        │                             │                             │
        ▼                             ▼                             ▼
[constant_matcher]           [equation_deducer]            [stencil_analyzer]
Matches 150+ CODATA/IAU      Deduces Continuous PDEs/ODEs  Symbolic Taylor Expansion
Constants ($G, c, k_B$)      Across 34+ Physical Systems   $\nabla^2 u, O(\Delta x^p)$
        │                             │                             │
        ├─────────────────────────────┼─────────────────────────────┤
        ▼                             ▼                             ▼
 [buckingham_pi]            [symplectic_decompiler]       [bibtex_exporter]
Dimensionless Scaling       Conserved Shadow              Seminal Textbooks
Groups ($Re, Ma, CFL$)      Hamiltonian $\widetilde{H}$   & Paper Citations
        │                             │                             │
        └─────────────────────────────┼─────────────────────────────┘
                                      │
        ┌─────────────────────────────┴─────────────────────────────┐
        │                                                           │
        ▼                                                           ▼
[manuscript_generator]                                [codebase_theory_scanner]
Authors Camera-Ready LaTeX Research Paper             Whole-Repository Theory Specification
Compiled via pdflatex to PDF                          Generates CODEBASE_THEORY_SPEC.md
```

---

## 4. Universal Polyglot Support (8 Languages)

| Language | Extensions | Analyzed Primitives |
|---|---|---|
| **Python / NumPy / JAX** | `.py`, `.pyw` | Function ASTs, vector slice stencils (`u[1:-1]`, `np.gradient`), float literals |
| **Fortran (66/77/90/95/2003/2008)** | `.f`, `.f90`, `.for`, `.f95`, `.f03`, `.f08` | Subroutines, modules, column-major stencils `U(I+1, J)`, kind specifiers (`1.0D-11`, `1.0_8`) |
| **C & C++ (C89 through C++20)** | `.c`, `.cpp`, `.cc`, `.cxx`, `.h`, `.hpp` | Function definitions, pointer offsets (`*(u+i)`), OpenMP loops, Eigen/Boost |
| **CUDA & HIP GPU Kernels** | `.cu`, `.cuh`, `.hip` | `__global__ void` kernels, `threadIdx`, `blockIdx`, global/shared memory indexing |
| **Julia** | `.jl` | Functions, `@views`, `@inbounds`, multiple dispatch, 1-based stencils |
| **MATLAB / GNU Octave** | `.m` | `function [out] = ...`, 1-based indexing, end slices `u(2:end-1)`, element-wise `.*` |
| **Rust** | `.rs` | Functions `fn`, `ndarray`, `nalgebra`, float suffixes (`1.0e-5_f64`) |
| **R** | `.r`, `.R` | Functions `<- function(...)`, vector indexing |

---

## 5. Supported Continuous Systems Database (34+ Systems)

1. **Astrophysics & Gravitation**: Newtonian Gravitation, Plummer Potential, Hernquist Sphere, Navarro-Frenk-White (NFW) Profile, Keplerian Two-Body Orbit, Lane-Emden Polytrope.
2. **Astronomical Observations & Remote Sensing**: Planck Blackbody Radiance, Lambert-Beer Atmospheric Extinction, Atmospheric Optical Depth ($\tau$), Rayleigh-Jeans Law, Stefan-Boltzmann Flux.
3. **Optics, Radiometry & Straylight**: Rayleigh Scattering Cross-Section, Thin Lens Lensmaker Formula, Numerical Aperture ($NA$), Airy Disk Angular Resolution ($\theta = 1.22 \lambda / D$), Lunar Phase Irradiance, Earthshine Top-of-Atmosphere Radiance, Harvey-Shack Optical Surface Scattering, Telescope Off-Axis Stray Light Rejection.
4. **Fluid & Gas Dynamics**: Incompressible Navier-Stokes, Euler Gas Dynamics Equations, Viscous Burgers' Equation, Heat Conduction / Thermal Diffusion.
5. **Wave & Plasma Physics**: Acoustic Wave Equation, 1D/2D Advection Equation, Maxwell's Equations, Klein-Gordon Relativistic Field.
6. **Quantum & Celestial Mechanics**: Time-Dependent Schrödinger Equation, Symplectic Leapfrog / Verlet BCH Conserved Hamiltonian.

---

## 6. Tests

```bash
python3 -B -m unittest discover -s tests -v   # Buckingham Pi (Re, pendulum, Kepler), stencil truncation orders, CODATA matching, integrator classification, CLI, documented flags, the symbol check, the glossary of all 34 equations, the geometry figures, the manuscript generators
```

Reference values: standard dimensional analysis; Taylor-series truncation coefficients (1/12 for the central second difference, 1/6 for the first); CODATA 2018 `G`.

Manual: [`docs/theoryExtractor_manual.pdf`](./docs/theoryExtractor_manual.pdf) (LaTeX source alongside).

## 7. License

MIT License. Designed and maintained by `seoym3919` as part of the scientific ecosystem alongside `scienceStack`, `fortranBridge`, and `cppBridge`.
