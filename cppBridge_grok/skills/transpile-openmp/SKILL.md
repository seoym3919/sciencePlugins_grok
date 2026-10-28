---
name: transpile-openmp
description: Decompiles C/C++ OpenMP multithreading pragmas (#pragma omp parallel for, critical, atomic) into Python Numba prange and multithreaded runtime routines.
argument-hint: "<file_or_dir>"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /cppbridge:transpile-openmp

Translates shared-memory OpenMP directives from C and C++ codes into multithreaded Python using Numba `@njit(parallel=True)` with `numba.prange` or Python `threading` / `multiprocessing` constructs.

## Usage

Decompile OpenMP pragmas in a file:
```text
/cppbridge:transpile-openmp parallel_solver.cpp
```

## Supported Pragmas

| C/C++ OpenMP Directive | Modern Python / Numba Representation |
|---|---|
| `#pragma omp parallel for` | `@njit(parallel=True)` + `for i in prange(n):` |
| `#pragma omp critical` | `with _omp_lock:` (`threading.Lock()`) |
| `#pragma omp atomic` | Atomic in-place updates |
| `omp_get_thread_num()` | `numba.get_thread_id()` |
| `omp_get_num_threads()` | `numba.get_num_threads()` |
