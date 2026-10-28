---
name: encapsulate-common
description: Encapsulates Fortran COMMON blocks and EQUIVALENCE statements into modern C++ classes/structs and Python dataclasses.
argument-hint: "<file>"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /fortranbridge:encapsulate-common

Analyzes all subroutines in a Fortran file or project to detect shared `COMMON /NAME/` blocks and `EQUIVALENCE` aliases, converting them into thread-safe, encapsulated state structures.

## Usage

```text
/fortranbridge:encapsulate-common Extract all COMMON blocks in simulation.f into C++ structs.
```

Or via CLI:

```bash
python3 "<plugin-root>/scripts/common_block_analyzer.py" simulation.f
```
