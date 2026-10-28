---
name: fortran-to-python
description: Translates Fortran subroutines and functions into vectorized scientific Python (NumPy, SciPy, Numba) with clean multi-value returns and dataclass state models.
argument-hint: "<file.f> [--out FILE.py]"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /fortranbridge:fortran-to-python

Translates Fortran routines into idiomatic scientific Python with vectorized NumPy expressions.

## Usage

```text
/fortranbridge:fortran-to-python solver.f --out solver.py
```

Or via CLI:

```bash
python3 "<plugin-root>/scripts/fortran_bridge_cli.py" solver.f --target python --out solver.py
```

## Features

- **Vectorized Array Expressions**: Replaces scalar `DO` loops with contiguous NumPy array operations (`c = a + b`).
- **State Dataclasses**: Replaces `COMMON /NAME/` blocks with `@dataclass` state objects.
- **Pythonic Returns**: Replaces mutating output pointer arguments with multiple returned values: `return x_new, converged`.
- **Numba Ready**: Compatible with `@njit(fastmath=True)` for near-Fortran execution speed.
