# cppBridge: C/C++ to Scientific Python Modernization Engine

![Grok Plugin](https://img.shields.io/badge/Grok-Plugin%20v0.2.0-blue.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**cppBridge** is a Grok plugin engineered to **translate and modernize legacy and modern C/C++ codebases, directories, and routines (C89, C99, C11, C++11, C++17, C++20) into idiomatic, vectorized scientific Python (NumPy, SciPy, Numba, Dataclasses) or accelerated pybind11 C-extensions.**

It operates on entire codebase directories by default, automating the most complex aspects of C/C++ to Python migration:
- **Directory-Wide Include DAG Linking**: Resolves internal `#include` dependencies and generates complete Python packages (`__init__.py`).
- **Raw Pointer De-Pointerization**: `malloc`, `calloc`, and `new[]` $\to$ `np.zeros` / `np.empty`.
- **Pointer Arithmetic Decompilation**: `*(ptr + i)` $\to$ `ptr[i]`, `&arr[i]` $\to$ `arr[i:]`.
- **Struct & Class Modernization**: C `struct` and C++ `class` $\to$ `@dataclass` + contiguous `np.dtype`.
- **OpenMP Multithreading**: `#pragma omp parallel for` $\to$ `@njit(parallel=True)` + `numba.prange`.
- **C++ STL Containers**: `std::vector`, `std::array`, `std::map`, `std::pair` $\to$ NumPy / Python native types.
- **Linear Algebra**: BLAS (`dgemm`, `ddot`, `dnrm2`), LAPACK (`dgesv`), and Eigen (`MatrixXd`, `Vector3d`, `.solve()`) $\to$ `numpy.linalg` / `scipy.linalg`.
- **Boost C++ Libraries**: `boost::math` special functions $\to$ `scipy.special`, `boost::multi_array` $\to$ `np.ndarray`, `boost::random` $\to$ `np.random`.
- **Formatted I/O Decompilation**: `printf`, `sprintf`, `fprintf`, and `std::cout` $\to$ Python 3 f-strings.
- **Closed-Loop Verification**: Elementwise numerical equivalence at the verifier's default budget, plus `scripts/port_completeness.py`, which requires every equation to be translated, every function to have a bitwise-identical unit test, and one bitwise-identical regression of the whole original mathematics. If those values differ, investigate the translation.

---

## 1. Installation & How to Use

### Installation

Install this directory as a Grok plugin:

```bash
grok plugin validate /home/seo3919/AI_skills/cppBridge_grok
grok plugin install /home/seo3919/AI_skills/cppBridge_grok --trust
```

`grok plugin install` turns the plugin on. Skills, agents, hooks, and MCP servers load after the folder is trusted. Confirm with `grok plugin list` and `grok plugin details cppbridge`. When a skill name is ambiguous it shows as `/cppbridge:<skill>`. For one process only, without installing, use `grok agent --plugin-dir /home/seo3919/AI_skills/cppBridge_grok stdio`.

`<plugin-root>` in skills and agents is this directory. Resolve it from the file you are reading: two directories above a `skills/<name>/SKILL.md`, or the parent of `agents/`. `$GROK_PLUGIN_ROOT` is set for plugin hooks, not for ordinary shell commands.


---

### How to Use

#### Method A: Interactive Slash Commands in Grok

In the Grok session, interact directly with C/C++ modernization skills targeting directories or files:

| Command | Action & Modernization Capability | Example Prompt |
| :--- | :--- | :--- |
| **`/cppbridge:convert-cpp-to-python`** | **Master codebase-wide command**: translates an entire C/C++ directory or file into a structured Python package with full reports. | `/cppbridge:convert-cpp-to-python [directory] --out-dir modernized_pkg` |
| **`/cppbridge:link-cpp-project`** | Analyzes `#include` DAGs, computes topological build order, and generates a packaged Python library. | `/cppbridge:link-cpp-project /path/to/cpp_src/` |
| **`/cppbridge:bind-pybind11`** | Generates zero-copy C++ `pybind11` extension wrappers (`py::array_t`) and `setup.py` across codebase. | `/cppbridge:bind-pybind11 src/ --module-name native_solver` |
| **`/cppbridge:depointerize`** | Audits raw pointers (`malloc`, `free`, `*ptr`) and converts them to safe NumPy arrays and slices. | `/cppbridge:depointerize src/` |
| **`/cppbridge:vectorize-loops`** | Converts scalar for-loops and mutations into vectorized NumPy expressions or Numba `@njit`. | `/cppbridge:vectorize-loops src/kernels/` |
| **`/cppbridge:struct-to-dataclass`** | Converts C structs and C++ classes into Python `@dataclass` models and companion `np.dtype`. | `/cppbridge:struct-to-dataclass include/types.h` |
| **`/cppbridge:transpile-openmp`** | Maps `#pragma omp parallel for` directly into `@njit(parallel=True)` with `numba.prange`. | `/cppbridge:transpile-openmp src/` |
| **`/cppbridge:decompile-stl`** | Maps STL containers (`vector`, `array`, `map`, `pair`) and algorithms to Python/NumPy. | `/cppbridge:decompile-stl src/` |
| **`/cppbridge:modernize-linalg`** | Maps BLAS/LAPACK and Eigen matrix routines to `numpy.linalg` and `scipy.linalg`. | `/cppbridge:modernize-linalg src/math/` |
| **`/cppbridge:modernize-boost`** | Maps `boost::math` special functions and `boost::multi_array` to SciPy and NumPy. | `/cppbridge:modernize-boost src/special_functions/` |
| **`/cppbridge:decompile-printf`** | Converts `printf`, `sprintf`, `fprintf`, and `std::cout` chains into Python 3 f-strings. | `/cppbridge:decompile-printf src/logger.cpp` |
| **`/cppbridge:benchmark-cpp-python`** | Measures speedups and benchmarks scalar Python vs. vectorized NumPy vs. Numba JIT. | `/cppbridge:benchmark-cpp-python solver.py` |
| **`/cppbridge:verify-cpp-python`** | Closed-loop equivalence tester: compares the C/C++ output with the Python output (`.npy` or text) elementwise (`atol + rtol\|ref\|`, ULP budget, zero sign bit; rtol default `1e-12`). A pass must name the reference source, the translated source and the inputs. Each run is logged with file hashes (`.verification/log.jsonl`); a tolerance loosened after a failure on unchanged files is withheld (exit 3) until a tolerance-approvals file names that failed line. | `/cppbridge:verify-cpp-python --ref c_out.npy --test py_out.npy` |

#### Method B: Subagent Autonomous Orchestration

Grok automatically delegates tasks to the consolidated C/C++ modernization subagent:
- **`cpp-to-python-architect`** (inherits the session model): Master translation coordinator. Ingests entire directories, coordinates multi-file DAG linking, eliminates raw pointers, vectorizes loops into NumPy/Numba, and converts structs/classes into Python `@dataclass` models.

#### Method C: Standalone Zero-Token CLI (Offline Execution)

Modernize codebases directly in your terminal at zero LLM token cost:

```bash
# 1. Modernize entire C/C++ codebase directory into structured Python package
python3 scripts/cpp_bridge_cli.py /path/to/cpp_repo

# 2. Modernize entire codebase to native pybind11 extension module with zero-copy NumPy buffers
python3 scripts/cpp_bridge_cli.py /path/to/cpp_repo --pybind11 --module-name my_native_pkg

# 3. Modernize an individual C/C++ file with modernization report
python3 scripts/cpp_bridge_cli.py -i examples/nbody_simulation.c -o examples/nbody_simulation.py --report examples/translation_report.md

# 4. Analyze multi-file include DAG and build topological sequence
python3 scripts/header_linker.py /path/to/cpp_project

# 5. Run full 12-subsystem verification suite
python3 scripts/cpp_bridge_cli.py --self-test
```

---

## 2. Architecture & Translation Pipeline

```
   C / C++ Source (C89 / C99 / C11 / C++11 / C++17 / C++20)
              │
              ├──► [cpp_to_python_transpiler] ──► AST, Function Headers & Control Flow
              │
              ├──► [pointer_analyzer]         ──► malloc/calloc/new[] -> np.zeros / np.empty
              │                                   *(ptr + i) -> ptr[i], &arr[i] -> arr[i:]
              │
              ├──► [struct_transpiler]        ──► struct / class -> @dataclass & np.dtype
              │
              ├──► [openmp_transpiler]        ──► #pragma omp -> @njit(parallel=True) + prange
              │
              ├──► [stl_decompiler]           ──► std::vector/map/pair -> NumPy / dict / tuple
              │
              ├──► [linalg_modernizer]        ──► BLAS / LAPACK / Eigen -> numpy.linalg
              │
              ├──► [boost_modernizer]         ──► boost::math/multi_array -> scipy.special
              │
              ├──► [loop_vectorizer_engine]   ──► Scalar loops -> Vectorized NumPy / Numba
              │
              ├──► [header_linker]            ──► #include DAG Linker & Python Package Generator
              │
              ├──► [pybind11_generator]       ──► Native C++ Pybind11 Zero-Copy NumPy Wrappers
              │
              ├──► [cpp_python_benchmarker]   ──► Scalar vs. NumPy vs. Numba Performance Profiler
              │
              ├──► [cpp_python_verifier]      ──► Elementwise equivalence, then port_completeness.py
              │
              └──► Modern Scientific Python Module (.py) / Native C-Extension (.so)
```

---

## 3. Specialized Subagents

| Subagent | Recommended Model | Primary Role |
|---|---|---|
| [`cpp-to-python-architect`](./agents/cpp-to-python-architect.md) | inherits the session model | Lead translation architect. Directs codebase decomposition, pointer elimination, NumPy/Numba vectorization, `@dataclass` OOP modernization, and pybind11 packaging. |

---

## 4. Scope & Limitations of the Bundled Transpiler

`cpp_to_python_transpiler.py` tokenizes the source and translates a structured subset; every emitted statement is validated with Python's parser, and anything it cannot translate becomes `raise NotImplementedError('cppBridge: ...')` instead of being guessed or dropped.

| Supported | Not translated |
| :--- | :--- |
| Free functions (multi-line headers, `const` / `unsigned` / reference parameters), `#define` constants | `switch`, `goto`, labels |
| `for` (any `<`, `<=`, `>`, `>=` bound with `++`, `--`, `+=`, `-=`), `while`, `do`-`while`, `if` / `else if` / `else`, with or without braces | Classes with methods, templates, operator overloading, lambdas |
| Declarations (scalars, `a[N][M]`, initializer lists, `std::vector`, `std::array`, `std::map`), `malloc` / `calloc` / `new[]` / `free` | Multi-statement macros, `sizeof` on types, pointer-to-pointer |
| `printf` / `cout`, ternary, casts, math functions and `M_PI`, structs -> `@dataclass` | Compound expressions that Python cannot parse after conversion |
| Pointer outputs (`*out = v` -> `out[0] = v`), by-reference scalars (`int &k` -> 1-element array), `#pragma omp parallel for` -> `prange` + `@njit` | |

Semantics worth knowing: C integer division truncates toward zero (`/` between int-typed operands becomes `int(a / b)`; operands of unknown type are treated as float); C `for` bounds are re-evaluated every iteration while Python `range` evaluates them once; pointer parameters are NumPy arrays (no aliasing / offset views). The CLI exits with code 3 if the generated Python does not parse and reports the number of untranslated constructs on stderr.

## 5. Tests

```bash
python3 -B -m unittest discover -s tests -v   # 29 tests: tokenizer, expressions, numerics, shipped example, CLI, documented flags
```

Manual: [`docs/cppBridge_manual.pdf`](./docs/cppBridge_manual.pdf) (LaTeX source alongside).

## 6. License

MIT License. Designed and maintained by `seoym3919` as part of the scientific ecosystem alongside `scienceStack`, `theoryExtractor`, and `fortranBridge`.
