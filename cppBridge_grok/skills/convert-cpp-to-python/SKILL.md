---
name: convert-cpp-to-python
description: Converts C/C++ codebases into vectorized scientific Python packages (NumPy/SciPy/Numba/Dataclasses) or pybind11 C-extensions.
argument-hint: "[directory|file] [--out-dir DIR] [--pybind11]"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /cppbridge:convert-cpp-to-python

Translates entire C/C++ codebase directories, repositories, or individual source files into modern, typed Python using NumPy arrays, Python dataclasses, and vectorized expressions or native pybind11 C-extensions.
Bundled sub-skills live at `../<name>/SKILL.md` (`bind-pybind11`, `benchmark-cpp-python`, `decompile-printf`, `decompile-stl`, `depointerize`, `link-cpp-project`, `modernize-boost`, `modernize-linalg`, `struct-to-dataclass`, `transpile-openmp`, `vectorize-loops`, `verify-cpp-python`).

## Usage

Modernize an entire C/C++ codebase directory to a Python package:
```text
/cppbridge:convert-cpp-to-python [directory] --out-dir modernized_pkg
```

Modernize an entire C/C++ codebase directory to pybind11 native extensions:
```text
/cppbridge:convert-cpp-to-python [directory] --pybind11 --module-name my_native_pkg
```

Translate an individual C/C++ file:
```text
/cppbridge:convert-cpp-to-python solver.c --out solver.py --report report.md
```

## Codebase Workflow

1. **Directory-Wide Ingestion & Header Linker**:
   Recursively discovers all `.c`, `.cpp`, `.cc`, `.h`, and `.hpp` files across the codebase directory.
2. **Multi-File Topological Dependency DAG**:
   Builds the `#include` Directed Acyclic Graph via `<plugin-root>/scripts/header_linker.py`, ensuring header structures and core types are transpiled before numerical kernels and solvers.
3. **Automated De-Pointerization & Memory Architecture**:
   Replaces `malloc`, `calloc`, and `new[]` with contiguous `np.zeros` or `np.empty` buffers via `<plugin-root>/scripts/pointer_analyzer.py`.
4. **Hybrid Static + Semantic LLM Code Synthesis**:
   - Run `<plugin-root>/scripts/cpp_bridge_cli.py` to generate the topological Python package scaffold (`__init__.py`) or `pybind11` module (`bindings.cpp` + `setup.py`), `@dataclass` / `np.dtype` models, and pointer hazard reports.
   - Refine complex mathematical kernels semantically (via the `cpp-to-python-architect` subagent on Opus) rather than relying solely on regex line-by-line transpilation, replacing scalar loops with vectorized NumPy/SciPy or `@njit(parallel=True)` (`prange`) kernels.
5. **Package Generation & Closed-Loop Verification**:
   Emit `CODEBASE_TRANSLATION_REPORT.md`. Compare original and translated outputs with `<plugin-root>/scripts/cpp_python_verifier.py` (rules/directives.md item 3).
   Then run `<plugin-root>/scripts/port_completeness.py --original ORIGINAL --translated TRANSLATED --unit-tests TESTS --evidence-log .verification/log.jsonl`. The port is complete only when that command exits 0: every equation is translated, the regression record is bitwise identical, and every function other than `main` has a bitwise unit test (rules/directives.md item 4). If the values differ, investigate the translation instead of widening a tolerance.
