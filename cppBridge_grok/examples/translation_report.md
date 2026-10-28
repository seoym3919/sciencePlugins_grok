# cppBridge Modernization Report: `nbody_simulation.c`

## 1. Executive Summary
- **Source File**: `examples/nbody_simulation.c`
- **Source Lines**: 75
- **Generated Python Lines**: 72
- **Target**: Modern Scientific Python (NumPy, Dataclasses, Type Annotations)

## 2. Memory Architecture & De-Pointerization
| Pointer Variable | C/C++ Allocation | Transpiled Python Structure |
|---|---|---|
| `acc` | `malloc` | `acc = np.zeros(n * 3, dtype=np.float64)` |

## 3. Data Model & Class Translations
| C/C++ Type | Struct Name | Python Representation | NumPy Dtype |
|---|---|---|---|
| `struct` | `Body` | `@dataclass class Body` | `body_dtype` |

## 4. Numerical Correctness Directives
> [!TIP]
> Compare the C output with the Python output elementwise (absolute tolerance, relative tolerance, ULP budget, and the sign of zero). `--self-test` checks the verifier, not this translation. A complete port also requires `scripts/port_completeness.py` to exit 0, with a bitwise unit test and a regression at atol 0 and max_ulp 0. If the values differ, investigate the translation.
> ```bash
> python3 scripts/cpp_python_verifier.py --ref c_out.npy --test py_out.npy \
>     --ref-source nbody_simulation.c --test-source nbody_simulation.py --inputs inputs.txt
> python3 scripts/port_completeness.py --original nbody_simulation.c \
>     --translated nbody_simulation.py --unit-tests tests --evidence-log .verification/log.jsonl
> ```