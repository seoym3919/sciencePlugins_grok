---
name: audit-indexing
description: Audit translated code for 1-based vs 0-based indexing errors, slice bounds and memory layout against the original Fortran. Use after translating Fortran, or when asked to check for off-by-one errors.
argument-hint: "<original.f> <translated_file>"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /fortranbridge:audit-indexing

Scans translated C++ and Python code against the original Fortran source to detect:
1. **Off-by-One Errors**: Unconverted 1-based subscripts (`a[1]` instead of `a[0]`).
2. **Loop Bounds Inconsistencies**: Loops running up to `<= n` instead of `< n`.
3. **Non-Standard Fortran Bounds**: Arrays declared with negative or custom lower bounds (`DIMENSION A(-5:5)`).
4. **Strided Memory Access**: Multidimensional loops accessing memory across cache strides rather than contiguously.

## Usage

```text
/fortranbridge:audit-indexing Compare original orbit.f with translated orbit.cpp and audit all array indices.
```
