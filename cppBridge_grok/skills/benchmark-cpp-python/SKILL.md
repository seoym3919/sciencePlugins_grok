---
name: benchmark-cpp-python
description: Benchmarks execution runtimes across scalar Python, vectorized NumPy, and Numba JIT, generating speedup metrics and Markdown comparison tables.
argument-hint: "[python_file]"
disable-model-invocation: true
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /cppbridge:benchmark-cpp-python

Runs micro-benchmarks comparing scalar Python baseline execution against vectorized NumPy and Numba JIT kernels across increasing problem dimensions ($N=10^3, 10^4, 10^6$).

## Usage

Run benchmarks:
```text
/cppbridge:benchmark-cpp-python
```

Run CLI benchmark:
```bash
python3 "<plugin-root>/scripts/cpp_bridge_cli.py" --benchmark
```

## Metrics Output

Outputs formatted Markdown tables with:
- Problem size ($N$)
- Scalar execution time (ms/s)
- Vectorized execution time (ms/s)
- Speedup multiplier ($50\times$--$300\times$)
