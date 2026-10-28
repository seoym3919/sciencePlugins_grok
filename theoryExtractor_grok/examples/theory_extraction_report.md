# Theory Extraction Brief: `legacy_astronomy_code.py`

**Target Source File**: `examples/legacy_astronomy_code.py`  
**Analyzed Functions**: 3  
**Embedded Constants Identified**: 2

## 1. Inferred Scientific Domains & Physical Models

- **Domain**: Celestial Mechanics / Astrophysics
- **Physics Model**: Plummer Softened Gravitational Potential
- **Coordinate Frame**: Likely Cartesian (x, y, z)

## 2. Reverse-Engineered Embedded Constants

| Line | Literal | Matched Constant | Symbol | LaTeX | Units | Error |
|---|---|---|---|---|---|---|
| 15 | `6.6743e-11` | Newtonian constant of gravitation (SI) | `G` | $G$ | `m^3 kg^-1 s^-2` | Exact |
| 34 | `1.6666667` | Monatomic ideal gas adiabatic index (5/3) | `gamma_monatomic` | $\gamma = 5/3$ | `dimensionless` | 0.000% |

## 3. Function & Kernel Inventory

| Function | Line | Signature Parameters | Docstring Status |
|---|---|---|---|
| `calc_grav` | 6 | `p1, p2, m2` | **MISSING (Needs Provenance)** |
| `solve_orb` | 18 | `m_anom, ecc` | **MISSING (Needs Provenance)** |
| `compute_eos` | 31 | `d` | **MISSING (Needs Provenance)** |

## 4. Reverse-Engineering Recommendations

1. **Reconstruct Continuous Equations**: Generate formal LaTeX docstrings for all undocumented functions.
2. **Named Physical Constants**: Replace raw numeric literals with named physical constants or config parameters.
3. **Physics Modularity**: Decouple physical force/rate calculations from time-stepping loops.