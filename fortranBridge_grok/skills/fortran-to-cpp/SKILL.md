---
name: fortran-to-cpp
description: Translates Fortran subroutines and functions into C++17/20 (std::vector, 0-based subscripts, goto-preserving control flow) as a verified scaffold, then refines it toward cache-friendly loops, std::span and Eigen.
argument-hint: "<file.f> [--out FILE.cpp]"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /fortranbridge:fortran-to-cpp

Translates Fortran routines into idiomatic, zero-overhead C++17/20.

## Usage

```text
/fortranbridge:fortran-to-cpp kernel.f --out kernel.cpp
```

Or via CLI:

```bash
python3 "<plugin-root>/scripts/fortran_bridge_cli.py" kernel.f --target cpp --out kernel.cpp
```

## Features

- **0-Based Indexing**: Converts 1-based Fortran arrays `A(I)` to 0-based C++ `a[i]`.
- **Loop Order**: The scaffold keeps the Fortran loop order. During semantic refinement, interchange nested loops so the innermost loop is contiguous in row-major memory, only where the result is unchanged (re-run the verifier).
- **COMMON Block Encapsulation**: Shared state is bundled into clean C++ structs.
- **Pass-by-Reference**: `INTENT(IN)` arrays become `const std::vector<T>&`, modified scalars become `T&`. Refinement may switch arrays to `std::span<T>`.
- **Standard Math Headers**: Maps Fortran intrinsics (`DSQRT`, `DABS`, `DATAN2`) to `<cmath>` and `<algorithm>`.
