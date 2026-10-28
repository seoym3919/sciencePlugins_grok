# fortranBridge: Fortran to Modern C++ & Python Translation Engine

![Grok Plugin](https://img.shields.io/badge/Grok-Plugin%20v0.1.0-blue.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**fortranBridge** is a Grok plugin engineered to **translate legacy and modern Fortran codebases, directories, and routines (FORTRAN 66/77/90/95/2003) into idiomatic, high-performance C++ (C++17/20) and vectorized scientific Python (NumPy, SciPy, Numba).**

It operates on entire codebase directories by default, automating the most error-prone aspects of scientific code migration: **topological dependency linking (`MODULE`, `USE`, `CALL`), 1-based to 0-based array subscript offsets, COMMON block encapsulation, spaghetti GOTO deconstruction, CMakeLists.txt/Python package generation, and closed-loop equivalence verification. `scripts/port_completeness.py` requires every equation to be translated, every procedure to have a bitwise-identical unit test, and one bitwise-identical regression of the whole original mathematics. If those values differ, investigate the translation.**

---

## 1. Installation & How to Use

### Installation

Install this directory as a Grok plugin:

```bash
grok plugin validate /home/seo3919/AI_skills/fortranBridge_grok
grok plugin install /home/seo3919/AI_skills/fortranBridge_grok --trust
```

`grok plugin install` turns the plugin on. Skills, agents, hooks, and MCP servers load after the folder is trusted. Confirm with `grok plugin list` and `grok plugin details fortranbridge`. When a skill name is ambiguous it shows as `/fortranbridge:<skill>`. For one process only, without installing, use `grok agent --plugin-dir /home/seo3919/AI_skills/fortranBridge_grok stdio`.

`<plugin-root>` in skills and agents is this directory. Resolve it from the file you are reading: two directories above a `skills/<name>/SKILL.md`, or the parent of `agents/`. `$GROK_PLUGIN_ROOT` is set for plugin hooks, not for ordinary shell commands.


---

### How to Use

#### Method A: Interactive Slash Commands in Grok

In the Grok session, interact directly with Fortran translation and auditing skills targeting entire directories or files:

| Command | Action & Modernization Capability | Example Prompt |
| :--- | :--- | :--- |
| **`/fortranbridge:translate-fortran`** | **Master codebase-wide translation**: converts an entire directory or routine to modern C++ or Python. | `/fortranbridge:translate-fortran [directory] --target cpp` |
| **`/fortranbridge:fortran-to-cpp`** | Ports Fortran to a C++17/20 `std::vector` scaffold (0-based subscripts, `goto`-preserving control flow), then refines it. | `/fortranbridge:fortran-to-cpp src/ --out-dir cpp_src/` |
| **`/fortranbridge:fortran-to-python`** | Ports Fortran to vectorized scientific Python with `@dataclass` state and NumPy arrays. | `/fortranbridge:fortran-to-python src/ --out-dir py_pkg/` |
| **`/fortranbridge:link-project`** | Computes topological dependency DAGs from `MODULE`/`USE` and generates `CMakeLists.txt`. | `/fortranbridge:link-project /path/to/fortran_project` |
| **`/fortranbridge:audit-indexing`** | Rigorous numerical audit of 1-based vs 0-based subscripts, memory layout, and slice ranges across files. | `/fortranbridge:audit-indexing Audit array subscripts across src/` |
| **`/fortranbridge:encapsulate-common`**| Encapsulates legacy `COMMON` blocks and `EQUIVALENCE` into thread-safe structs/dataclasses. | `/fortranbridge:encapsulate-common src/` |
| **`/fortranbridge:restructure-goto`** | De-spaghettifies backward loops, computed `GOTO`s, and arithmetic `IF`s into structured control flow. | `/fortranbridge:restructure-goto legacy_solver.f` |
| **`/fortranbridge:verify-translation`**| Compares the Fortran program's output file with the translation's output (text with Fortran `D` exponents, or `.npy`) elementwise (`atol + rtol\|ref\|`, ULP budget, zero sign bit; rtol default `1e-12`). A pass must name the Fortran source, the translated source and the inputs. Each run is logged with file hashes (`.verification/log.jsonl`); a tolerance loosened after a failure on unchanged files is withheld (exit 3) until a tolerance-approvals file names that failed line. | `/fortranbridge:verify-translation --ref fortran.out --test python.out` |
| **`/fortranbridge:decompile-format`** | Translates Fortran `FORMAT` descriptors into C++20 `std::format` and Python f-strings. | `/fortranbridge:decompile-format 100 FORMAT(1X, 'E=', 1PE15.7)` |
| **`/fortranbridge:infer-intents`** | Performs dataflow analysis to infer parameter intents (`const T&` in C++, return tuples in Python). | `/fortranbridge:infer-intents src/` |

#### Method B: Subagent Autonomous Orchestration

Grok automatically delegates tasks across specialized subagents:
- **`fortran-translator`** (inherits the session model): Master translation coordinator. Ingests entire directories, coordinates multi-file DAG linking, and modernizes Fortran into C++17/20 or vectorized Python.
- **`indexing-auditor`** (inherits the session model): Mathematical and numerical offset auditor. Equivalence is the elementwise verifier; a complete port also requires `port_completeness.py`.

#### Method C: Standalone Zero-Token CLI (Offline Execution)

Translate and audit codebases directly in your terminal at zero LLM token cost:

```bash
# 1. Modernize entire Fortran codebase directory to modern C++ with CMakeLists.txt
python3 scripts/fortran_bridge_cli.py /path/to/fortran_repo --target cpp

# 2. Modernize entire Fortran codebase directory to vectorized Python with __init__.py
python3 scripts/fortran_bridge_cli.py /path/to/fortran_repo --target python --out-dir modernized_py

# 3. Modernize an individual Fortran file
python3 scripts/fortran_bridge_cli.py orbit.f --target cpp --out orbit.cpp

# 4. Analyze multi-file project dependencies and generate CMakeLists.txt
python3 scripts/project_linker.py /path/to/fortran_project

# 5. Run numerical equivalence self-test suite
python3 scripts/translation_verifier.py --self-test      # checks the verifier itself, not a translation
python3 scripts/translation_verifier.py --ref fortran.out --test translated.out   # verifies a translation
```

---

## 2. The Challenge of Fortran Modernization

Decades of mission-critical scientific software exist in legacy Fortran. Manual porting typically introduces severe bugs:
- **Off-by-One Disasters**: Fortran defaults to 1-based indexing (`A(1)`), whereas C++ and Python are 0-based (`a[0]`).
- **Memory Stride Degradation**: Fortran is column-major (`order='F'`), whereas C/C++ is row-major (`order='C'`). Naively ported nested loops cause massive CPU cache thrashing.
- **Global `COMMON` Bloat**: Shared memory blocks bypass function interfaces, creating unthread-safe global state.
- **Spaghetti Control Flow**: Arithmetic `IF (A-B) 10, 20, 30` and computed `GOTO (10, 20, 30) I` defeat structured programming.

**fortranBridge eliminates these hazards.**

---

## 3. Architecture & Translation Pipeline

```
   Legacy Fortran (F66 / F77 / F90 / F95 / F2003)
              │
              ├──► [fortran_lexer]           ──► Normalizes Fixed/Free Format & Statement AST
              │
              ├──► [common_block_analyzer]   ──► Encapsulates COMMON -> C++ Structs / Python Dataclasses
              │
              ├──► [equivalence_analyzer]    ──► EQUIVALENCE analysis (analysis only; the emitters do not translate EQUIVALENCE)
              │
              ├──► [goto_restructurer]       ──► Replaces GOTOs -> While Loops & Switches
              │
              ├──► [intent_analyzer]         ──► Infers INTENT(IN/OUT) -> const T& & Return Tuples
              │
              ├──► [format_decompiler]       ──► FORMAT Descriptors -> C++20 std::format / f-strings
              │
              ├──► [project_linker]          ──► Multi-File DAG Linker & CMakeLists.txt Generator
              │
              ├──► [parallel_modernizer]     ──► !$OMP / DO CONCURRENT -> #pragma omp / Numba prange
              │
              ├──► [fortran_to_cpp]          ──► Emits C++17/20 (std::vector, goto-preserving), <cmath>
              │
              ├──► [fortran_to_python]       ──► Emits Vectorized NumPy & Type Annotations
              │
              ├──► [f2py_harness]            ──► Automated Direct f2py vs. Python Assertions
              │
              └──► [indexing-auditor]        ──► Validates 0-based bounds; port_completeness.py checks the whole port
```

---

## 4. Specialized Subagents

| Subagent | Model | Role |
|---|---|---|
| [`fortran-translator`](./agents/fortran-translator.md) | inherits the session model | Lead translation architect. Manages AST decomposition, C++17/20 & vectorized Python generation, interface intents, and multi-file workflows. |
| [`indexing-auditor`](./agents/indexing-auditor.md) | inherits the session model | Mathematical and numerical auditor. Verifies 0-based offsets and memory stride order. |

---

## 5. Translation Walkthrough Example

This is the real output of `python3 scripts/fortran_bridge_cli.py examples/legacy_orbit.f --target both` (the files are in [`examples/`](./examples/)).

### Input: Legacy FORTRAN 77 Orbital Stepper (`examples/legacy_orbit.f`)
```fortran
C     ==================================================================
C     LEGACY ASTRONOMICAL ORBIT PROPAGATOR (FORTRAN 77)
C     ==================================================================
      SUBROUTINE PROPAGATE_ORBIT(R0, V0, DT, GM, RF, VF, N_STEPS)
      IMPLICIT DOUBLE PRECISION (A-H, O-Z)
      INTEGER N_STEPS, STEP, I
      DIMENSION R0(3), V0(3), RF(3), VF(3), R_CURR(3), V_CURR(3)
      COMMON /ORBIT_STATE/ ECC, SEMI_MAJOR, INCLINATION, ENERGY
      PARAMETER (TOL = 1.0D-14, SOFTENING = 1.0D-6)

C     INITIALIZE STATE VECTORS (1-BASED INDEXING)
      DO 10 I = 1, 3
         R_CURR(I) = R0(I)
         V_CURR(I) = V0(I)
 10   CONTINUE

C     PROPAGATION LOOP
      DO 100 STEP = 1, N_STEPS
         R_MAG = DSQRT(R_CURR(1)**2 + R_CURR(2)**2 + R_CURR(3)**2 + SOFTENING**2)
         IF (R_MAG .LT. 1.0D-4) GO TO 999

         ACC_FAC = -GM / (R_MAG * R_MAG * R_MAG)

C        DRIFT-KICK INTEGRATION STEP
         DO 50 I = 1, 3
            V_CURR(I) = V_CURR(I) + DT * ACC_FAC * R_CURR(I)
            R_CURR(I) = R_CURR(I) + DT * V_CURR(I)
 50      CONTINUE
 100  CONTINUE

C     COPY FINAL RESULTS
      DO 150 I = 1, 3
         RF(I) = R_CURR(I)
         VF(I) = V_CURR(I)
 150  CONTINUE

C     COMPUTE CONSERVED SPECIFIC ENERGY
      V_SQ = V_CURR(1)**2 + V_CURR(2)**2 + V_CURR(3)**2
      ENERGY = 0.5D0 * V_SQ - GM / R_MAG
      RETURN

 999  PRINT *, 'FATAL: SINGULAR CLOSE ENCOUNTER DETECTED'
      RETURN
      END
```

### Output 1: C++17 (`examples/legacy_orbit.cpp`)
```cpp
// ============================================================================
// Translated from FORTRAN to Modern C++17/20 by fortranBridge
// Scaffold: review every `throw std::logic_error` (constructs that were not
// translated) and verify numerically against the Fortran reference before use.
// ============================================================================

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

// Encapsulated Fortran COMMON block: /ORBIT_STATE/
struct OrbitStateBlock {
    double ecc{0};
    double semi_major{0};
    double inclination{0};
    double energy{0};
};

void propagate_orbit(std::vector<double>& r0, std::vector<double>& v0, double dt, double gm, std::vector<double>& rf, std::vector<double>& vf, int n_steps, OrbitStateBlock& orbit_state_common) {
    // Translated from Fortran SUBROUTINE propagate_orbit.
    constexpr double tol = 1.0e-14;
    constexpr double softening = 1.0e-6;
    int step{};
    int i{};
    std::vector<double> r_curr(3);
    std::vector<double> v_curr(3);
    double r_mag{};
    double acc_fac{};
    double v_sq{};
    for (i = 1; i <= 3; ++i) {
        r_curr[i - 1] = r0[i - 1];
        v_curr[i - 1] = v0[i - 1];
    }
    for (step = 1; step <= n_steps; ++step) {
        r_mag = std::sqrt((r_curr[0] * r_curr[0]) + (r_curr[1] * r_curr[1]) + (r_curr[2] * r_curr[2]) + (softening * softening));
        if (r_mag < 1.0e-4) {
            goto label_999;
        }
        acc_fac = -gm / (r_mag * r_mag * r_mag);
        for (i = 1; i <= 3; ++i) {
            v_curr[i - 1] = v_curr[i - 1] + dt * acc_fac * r_curr[i - 1];
            r_curr[i - 1] = r_curr[i - 1] + dt * v_curr[i - 1];
        }
    }
    for (i = 1; i <= 3; ++i) {
        rf[i - 1] = r_curr[i - 1];
        vf[i - 1] = v_curr[i - 1];
    }
    v_sq = (v_curr[0] * v_curr[0]) + (v_curr[1] * v_curr[1]) + (v_curr[2] * v_curr[2]);
    orbit_state_common.energy = 0.5 * v_sq - gm / r_mag;
    return;
    label_999: ;
    std::cout << "FATAL: SINGULAR CLOSE ENCOUNTER DETECTED" << std::endl;
    return;
}
```

### Output 2: Python / NumPy (`examples/legacy_orbit.py`)
```python
# ============================================================================
# Translated from FORTRAN to Modern Python / NumPy by fortranBridge
# Scaffold: review every `raise NotImplementedError` (constructs that were not
# translated) and verify numerically against the Fortran reference before use.
# ============================================================================
from __future__ import annotations
from dataclasses import dataclass, field
import math
import numpy as np


# Encapsulated Fortran COMMON block: /ORBIT_STATE/
@dataclass
class OrbitStateBlock:
    ecc: float = 0.0
    semi_major: float = 0.0
    inclination: float = 0.0
    energy: float = 0.0


def propagate_orbit(r0: np.ndarray, v0: np.ndarray, dt: float, gm: float, rf: np.ndarray, vf: np.ndarray, n_steps: int, orbit_state_common: OrbitStateBlock):
    r"""Translated from Fortran SUBROUTINE propagate_orbit."""
    r_curr = np.zeros(3, dtype=np.float64)
    v_curr = np.zeros(3, dtype=np.float64)
    tol = 1.0e-14
    softening = 1.0e-6
    for i in range(1, 4):
        r_curr[i - 1] = r0[i - 1]
        v_curr[i - 1] = v0[i - 1]
    for step in range(1, n_steps + 1):
        r_mag = math.sqrt(r_curr[0] ** 2 + r_curr[1] ** 2 + r_curr[2] ** 2 + softening ** 2)
        if r_mag < 1.0e-4:
            raise NotImplementedError('fortranBridge: GO TO is not translated; restructure the control flow first (restructure-goto skill): GO TO 999')
        acc_fac = -gm / (r_mag * r_mag * r_mag)
        for i in range(1, 4):
            v_curr[i - 1] = v_curr[i - 1] + dt * acc_fac * r_curr[i - 1]
            r_curr[i - 1] = r_curr[i - 1] + dt * v_curr[i - 1]
    for i in range(1, 4):
        rf[i - 1] = r_curr[i - 1]
        vf[i - 1] = v_curr[i - 1]
    v_sq = v_curr[0] ** 2 + v_curr[1] ** 2 + v_curr[2] ** 2
    orbit_state_common.energy = 0.5 * v_sq - gm / r_mag
    return
    # fortran label 999
    print('FATAL: SINGULAR CLOSE ENCOUNTER DETECTED')
    return
```

Notes on this output:
- The `GO TO 999` error exit is kept as a `goto` in C++. In Python it becomes `raise NotImplementedError(...)` (run `/fortranbridge:restructure-goto` to turn it into structured control flow) rather than being silently dropped.
- Both outputs are a verified *scaffold*. The `fortran-translator` subagent then vectorizes loops, restructures control flow and runs `translation_verifier.py`.

---

## 6. Interoperability with Ecosystem Plugins

- **scienceStack**: Forward-engineers high-order scientific solvers and symplectic integrators from first-principles continuous physics.
- **theoryExtractor**: Disassembles unannotated code into continuous PDEs, dimensional null spaces, and literature citations.
- **fortranBridge**: Ports legacy Fortran models directly into modern C++ or Python for seamless integration with both stacks.

---

## 7. Scope & Limitations of the Bundled Translators

`fortran_to_python.py` and `fortran_to_cpp.py` share one front end (`fortran_semantics.py`: expression parser, symbol table, static typing). They translate a structured subset and **fail loudly** on the rest.

| Supported | Not translated (emitted as `raise NotImplementedError` / `throw std::logic_error`) |
| :--- | :--- |
| SUBROUTINE / FUNCTION / PROGRAM (several per file), fixed and free form | `GO TO`, computed `GO TO`, arithmetic `IF` (Python only; C++ keeps `goto`) |
| Typed declarations, implicit typing, `DIMENSION`, non-unit lower bounds, `PARAMETER` | `DATA`, `EQUIVALENCE`, formatted / file I/O (`FORMAT`, `READ`, `WRITE` to units) |
| `DO`, `DO WHILE`, `EXIT`, `CYCLE`, `IF / ELSE IF / ELSE`, one-line `IF` | Array sections and whole-array expressions (C++), derived types, `MODULE` / `USE`, pointers |
| `CALL` (scalar results returned / passed by reference), `COMMON`, intrinsics, `PRINT *` | |

Semantics worth knowing: integer division truncates as in Fortran; `INTENT(OUT)` scalars are returned in Python (`mean, var = stats(n, x)`); the Fortran loop variable keeps its Fortran value and subscripts carry the `-1` shift; C++ re-evaluates DO bounds each iteration. C++ output is checked for structure only (no compiler is invoked by the tests).

The CLI validates every output: Python must parse (exit code 3 otherwise) and the number of untranslated constructs is reported on stderr.

## 8. Tests

```bash
python3 -B -m unittest discover -s tests -v   # 43 tests: parser, lexer, numerics vs NumPy, C++ structure, CLI, documented flags
```

Manual: [`docs/fortranBridge_manual.pdf`](./docs/fortranBridge_manual.pdf) (LaTeX source alongside).

## 9. License

MIT License. Designed and maintained by `seoym3919` as part of the scientific ecosystem alongside `scienceStack`, `theoryExtractor`, and `cppBridge`.
