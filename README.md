# sciencePlugins_grok

Private Grok plugins for scientific code. Each directory is one plugin.

| Directory | Plugin name | What it does |
|---|---|---|
| `theoryExtractor_grok` | `theoryextractor` | Recover continuous equations, constants, and a theory manuscript from a codebase. |
| `cppBridge_grok` | `cppbridge` | Translate C and C++ scientific code into NumPy, Numba, or pybind11, then check equivalence. |
| `fortranBridge_grok` | `fortranbridge` | Translate Fortran into C++ or scientific Python, then check equivalence. |
| `scienceStack_grok` | `sciencestack` | Scientific coding workflow: equation provenance, numerical checks, and verification hooks. |

Install one from a clone of this repository:

```bash
grok plugin validate ./theoryExtractor_grok
grok plugin install ./theoryExtractor_grok --trust
```

Use the same two commands with `cppBridge_grok`, `fortranBridge_grok`, or `scienceStack_grok`. `grok plugin validate` checks the manifest before install.
