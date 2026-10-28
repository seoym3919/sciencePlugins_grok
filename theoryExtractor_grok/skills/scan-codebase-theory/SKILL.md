---
name: scan-codebase-theory
description: Scans multi-file scientific repositories recursively to aggregate equations, stencils, constants, and dimensional groups into a unified mathematical specification.
argument-hint: "<directory> [--out FILE]"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:scan-codebase-theory

Traverses an entire scientific codebase or directory across polyglot languages (Python, Fortran, C/C++, CUDA, Julia, MATLAB, Rust, R), aggregates mathematical models across modules, and synthesizes a comprehensive codebase mathematical specification document (`CODEBASE_THEORY_SPEC.md`).

## Usage

Scan a repository or directory in chat:
```text
/theoryextractor:scan-codebase-theory [directory] --out CODEBASE_THEORY_SPEC.md
```

Run via CLI directly:
```bash
# Scan directory and generate specification
python3 "<plugin-root>/scripts/reverse_theory_cli.py" /path/to/repo --out CODEBASE_THEORY_SPEC.md

# Scan directory with prior conditioning and author LaTeX manuscript
python3 "<plugin-root>/scripts/reverse_theory_cli.py" /path/to/repo \
  --domain "Astrophysics" \
  --prior "Galactic dynamics with Plummer potential" \
  --manuscript
```

## Features

- **Polyglot Traversal**: Recursively scans `.py`, `.f`, `.f90`, `.c`, `.cpp`, `.cu`, `.jl`, `.m`, `.rs`, and `.r` files while ignoring vendor and cache directories.
- **Cross-Module Physics Synthesis**: Connects separate geometry, equation of state, force potential, and time stepper modules into coupled physical subsystems.
- **Whole-Repository Theory Specification**: Formats mathematical equations, discretization stencils, dimensional $\Pi$ groups, constants, and literature citations.
