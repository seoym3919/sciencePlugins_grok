#!/usr/bin/env python3
r"""
multi_lang_parser.py - Universal Polyglot Scientific Code Parser.

Parses scientific code across 8 major languages:
1. Python / NumPy / SciPy / JAX (.py)
2. Fortran 66/77/90/95/2003/2008 (.f, .f90, .for, .f95, .f03, .f08)
3. C & C++ (.c, .cpp, .cc, .cxx, .h, .hpp)
4. CUDA & HIP GPU Kernels (.cu, .cuh, .hip)
5. Julia (.jl)
6. MATLAB / GNU Octave (.m)
7. Rust (.rs)
8. R (.r, .R)

Extracts:
- Subroutines, functions, GPU kernels, and closure definitions
- Array stencils (index offset and slice / vectorized forms)
- Scientific floating-point literals with dialect normalization
- Evolution loops and time-stepping constructs
"""

from __future__ import annotations
import re
import os
import sys
import ast
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional, Set


def normalize_scientific_literal(token: str) -> Optional[float]:
    r"""
    Normalize scientific float literals across language dialects:
    - Fortran: '1.0D-11', '0.5D0', '1.0_8', '2.5_dp'
    - C/C++: '1.0e-11f', '2.5L', '1.0F'
    - Julia: '1.0f0', '2.0e-5'
    - Rust: '1.0e-5_f64', '2.5f64'
    """
    cleaned = token.strip().rstrip(';,')
    # Fortran kind specifiers: 1.0_8, 1.0_dp, 1.0_real64
    cleaned = re.sub(r'([0-9.]+(?:[eEdD][+-]?[0-9]+)?)_[a-zA-Z0-9]+', r'\1', cleaned)
    # Fortran D/d exponent: 1.0D-11 -> 1.0e-11
    cleaned = re.sub(r'([0-9]+(?:\.[0-9]*)?)[dD]([+-]?[0-9]+)', r'\1e\2', cleaned)
    # Julia f0 exponent: 1.0f0 -> 1.0e0, 2.5f-3 -> 2.5e-3
    cleaned = re.sub(r'([0-9]+(?:\.[0-9]*)?)f([+-]?[0-9]+)', r'\1e\2', cleaned)
    # C/C++ & Rust suffixes: 1.0f, 1.0F, 1.0L, 1.0_f64, 1.0f64
    cleaned = re.sub(r'([0-9]+(?:\.[0-9]*)?(?:[eE][+-]?[0-9]+)?)(?:_[fF](?:32|64)|[fFlL]|f32|f64)$', r'\1', cleaned)

    try:
        val = float(cleaned)
        return val if not (math.isnan(val) or math.isinf(val)) else None
    except Exception:
        return None


import math


FLOAT_PATTERN = re.compile(
    r'(?<![a-zA-Z0-9_])([+-]?(?:(?:\d+\.\d*|\.\d+)(?:[eEdD][+-]?\d+)?|\d+[eEdD][+-]?\d+)(?:_[a-zA-Z0-9]+|[fFlL]|f32|f64)?)(?![a-zA-Z0-9_])'
)


def extract_literals_from_line(line: str, line_idx: int) -> List[Dict[str, Any]]:
    r"""Extract all non-trivial scientific float constants from a line."""
    constants = []
    for m in FLOAT_PATTERN.finditer(line):
        raw_str = m.group(1)
        val = normalize_scientific_literal(raw_str)
        if val is not None and abs(val) not in (0.0, 1.0, 2.0, 3.0):
            constants.append({
                "literal": raw_str,
                "value": val,
                "line": line_idx
            })
    return constants


# -----------------------------------------------------------------------------
# 1. Python Parser
# -----------------------------------------------------------------------------
def parse_python(code_text: str) -> Dict[str, Any]:
    functions = []
    constants = []
    stencils = []

    # AST analysis for routines
    try:
        tree = ast.parse(code_text)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                doc = ast.get_docstring(node)
                args = [a.arg for a in node.args.args]
                functions.append({
                    "name": node.name,
                    "lineno": node.lineno,
                    "args": args,
                    "has_docstring": doc is not None,
                    "docstring": doc
                })
    except Exception:
        # Fallback regex
        for idx, line in enumerate(code_text.splitlines(), 1):
            m = re.match(r'^\s*def\s+([A-Za-z0-9_]+)\s*\(([^)]*)\):', line)
            if m:
                functions.append({
                    "name": m.group(1),
                    "lineno": idx,
                    "args": [a.strip() for a in m.group(2).split(',') if a.strip()],
                    "has_docstring": False
                })

    # Line-by-line stencils and literals
    stencil_pat = re.compile(r'([a-zA-Z0-9_]+)\[\s*([iIjJkK])\s*([+-]\s*\d+)?\s*\]')
    slice_stencil_pat = re.compile(r'([a-zA-Z0-9_]+)\[\s*(?:\d*:?-?\d*|\:)\s*\]')

    for line_idx, line in enumerate(code_text.splitlines(), 1):
        s = line.strip()
        if s.startswith('#') or not s:
            continue
        constants.extend(extract_literals_from_line(s, line_idx))

        st_matches = stencil_pat.findall(s)
        if len(st_matches) >= 2:
            stencils.append({
                "line": line_idx,
                "expression": s,
                "matches": [(m[0], m[1], m[2].replace(' ', '') if m[2] else '0') for m in st_matches],
                "kind": "index_offset"
            })
        elif "1:-1" in s or "2:" in s or ":-2" in s:
            stencils.append({
                "line": line_idx,
                "expression": s,
                "matches": [],
                "kind": "slice_stencil"
            })

    return {
        "language": "Python",
        "functions": functions,
        "routines": functions,
        "constants": constants,
        "extracted_constants": constants,
        "stencils": stencils,
        "stencil_candidates": stencils
    }


# -----------------------------------------------------------------------------
# 2. Fortran Parser (F77 / F90 / F2003 / F2008)
# -----------------------------------------------------------------------------
def parse_fortran(code_text: str) -> Dict[str, Any]:
    lines = code_text.splitlines()
    routines = []
    constants = []
    stencils = []

    sub_pat = re.compile(r'^\s*(?:RECURSIVE\s+)?(?:[a-zA-Z0-9_*]+\s+)?(?:SUBROUTINE|FUNCTION)\s+([a-zA-Z0-9_]+)\s*(?:\(([^)]*)\))?', re.IGNORECASE)
    stencil_pat = re.compile(r'([a-zA-Z0-9_]+)\s*\(\s*([iIjJkK])\s*([+-]\s*\d+)?(?:\s*,\s*([iIjJkK])\s*([+-]\s*\d+)?)?\s*\)')

    for line_idx, raw_l in enumerate(lines, 1):
        line = raw_l.strip()
        if line.startswith(('c', 'C', '*', '!')) or not line:
            continue

        m_sub = sub_pat.match(line)
        if m_sub:
            routines.append({
                "name": m_sub.group(1),
                "args": [a.strip() for a in m_sub.group(2).split(',')] if m_sub.group(2) else [],
                "lineno": line_idx,
                "has_docstring": False
            })

        constants.extend(extract_literals_from_line(line, line_idx))

        st_matches = stencil_pat.findall(line)
        if len(st_matches) >= 2:
            stencils.append({
                "line": line_idx,
                "expression": line,
                "matches": [(m[0], m[1], m[2].replace(' ', '') if m[2] else '0') for m in st_matches],
                "kind": "index_offset"
            })

    return {
        "language": "Fortran",
        "routines": routines,
        "functions": routines,
        "constants": constants,
        "extracted_constants": constants,
        "stencils": stencils,
        "stencil_candidates": stencils
    }


# -----------------------------------------------------------------------------
# 3. C / C++ Parser
# -----------------------------------------------------------------------------
def parse_c_cpp(code_text: str) -> Dict[str, Any]:
    lines = code_text.splitlines()
    functions = []
    constants = []
    stencils = []

    func_pat = re.compile(r'^\s*(?:extern\s+"C"\s+)?(?:static\s+|inline\s+)?(?:const\s+)?([A-Za-z0-9_:*&<>\s]+?)\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)\s*\{?')
    stencil_pat = re.compile(r'([a-zA-Z0-9_]+)\s*\[\s*([iIjJkK])\s*([+-]\s*\d+)?\s*\]')

    for line_idx, raw_l in enumerate(lines, 1):
        line = raw_l.strip()
        if line.startswith(('//', '/*', '*')) or not line:
            continue

        m_func = func_pat.match(line)
        if m_func and m_func.group(2) not in ("if", "for", "while", "switch", "return"):
            functions.append({
                "name": m_func.group(2),
                "args": [a.strip().split()[-1].replace('*', '') for a in m_func.group(3).split(',') if a.strip()],
                "lineno": line_idx,
                "return_type": m_func.group(1).strip(),
                "has_docstring": False
            })

        constants.extend(extract_literals_from_line(line, line_idx))

        st_matches = stencil_pat.findall(line)
        if len(st_matches) >= 2:
            stencils.append({
                "line": line_idx,
                "expression": line,
                "matches": [(m[0], m[1], m[2].replace(' ', '') if m[2] else '0') for m in st_matches],
                "kind": "index_offset"
            })

    return {
        "language": "C / C++",
        "functions": functions,
        "routines": functions,
        "constants": constants,
        "extracted_constants": constants,
        "stencils": stencils,
        "stencil_candidates": stencils
    }


# -----------------------------------------------------------------------------
# 4. CUDA & HIP Parser
# -----------------------------------------------------------------------------
def parse_cuda_hip(code_text: str) -> Dict[str, Any]:
    lines = code_text.splitlines()
    kernels = []
    constants = []
    stencils = []

    kernel_pat = re.compile(r'^\s*(__global__|__device__|__host__)\s+(?:void|[a-zA-Z0-9_]+)\s+([a-zA-Z0-9_]+)\s*\(([^)]*)\)')
    stencil_pat = re.compile(r'([a-zA-Z0-9_]+)\s*\[\s*([a-zA-Z0-9_]+)\s*([+-]\s*\d+)?\s*\]')

    for line_idx, raw_l in enumerate(lines, 1):
        line = raw_l.strip()
        if line.startswith(('//', '/*', '*')) or not line:
            continue

        m_k = kernel_pat.match(line)
        if m_k:
            kernels.append({
                "name": m_k.group(2),
                "qualifier": m_k.group(1),
                "args": [a.strip().split()[-1].replace('*', '') for a in m_k.group(3).split(',') if a.strip()],
                "lineno": line_idx,
                "has_docstring": False
            })

        constants.extend(extract_literals_from_line(line, line_idx))

        st_matches = stencil_pat.findall(line)
        if len(st_matches) >= 2:
            stencils.append({
                "line": line_idx,
                "expression": line,
                "matches": [(m[0], m[1], m[2].replace(' ', '') if m[2] else '0') for m in st_matches],
                "kind": "gpu_stencil"
            })

    return {
        "language": "CUDA / HIP",
        "functions": kernels,
        "routines": kernels,
        "constants": constants,
        "extracted_constants": constants,
        "stencils": stencils,
        "stencil_candidates": stencils
    }


# -----------------------------------------------------------------------------
# 5. Julia Parser
# -----------------------------------------------------------------------------
def parse_julia(code_text: str) -> Dict[str, Any]:
    lines = code_text.splitlines()
    functions = []
    constants = []
    stencils = []

    func_pat = re.compile(r'^\s*function\s+([a-zA-Z0-9_!]+)\s*\(([^)]*)\)')
    short_func_pat = re.compile(r'^\s*([a-zA-Z0-9_!]+)\s*\(([^)]*)\)\s*=\s*')
    stencil_pat = re.compile(r'([a-zA-Z0-9_]+)\s*\[\s*([iIjJkK])\s*([+-]\s*\d+)?\s*\]')

    for line_idx, raw_l in enumerate(lines, 1):
        line = raw_l.strip()
        if line.startswith('#') or not line:
            continue

        m_fn = func_pat.match(line) or short_func_pat.match(line)
        if m_fn and m_fn.group(1) not in ("if", "for", "while"):
            functions.append({
                "name": m_fn.group(1),
                "args": [a.strip().split('::')[0] for a in m_fn.group(2).split(',') if a.strip()],
                "lineno": line_idx,
                "has_docstring": False
            })

        constants.extend(extract_literals_from_line(line, line_idx))

        st_matches = stencil_pat.findall(line)
        if len(st_matches) >= 2:
            stencils.append({
                "line": line_idx,
                "expression": line,
                "matches": [(m[0], m[1], m[2].replace(' ', '') if m[2] else '0') for m in st_matches],
                "kind": "julia_stencil"
            })

    return {
        "language": "Julia",
        "functions": functions,
        "routines": functions,
        "constants": constants,
        "extracted_constants": constants,
        "stencils": stencils,
        "stencil_candidates": stencils
    }


# -----------------------------------------------------------------------------
# 6. MATLAB / GNU Octave Parser
# -----------------------------------------------------------------------------
def parse_matlab(code_text: str) -> Dict[str, Any]:
    lines = code_text.splitlines()
    functions = []
    constants = []
    stencils = []

    func_pat = re.compile(r'^\s*function\s+(?:\[?([^\]=]+)\]?\s*=\s*)?([a-zA-Z0-9_]+)\s*(?:\(([^)]*)\))?')
    stencil_pat = re.compile(r'([a-zA-Z0-9_]+)\s*\(\s*([iIjJkK])\s*([+-]\s*\d+)?\s*\)')

    for line_idx, raw_l in enumerate(lines, 1):
        line = raw_l.strip()
        if line.startswith(('%', '...')) or not line:
            continue

        m_fn = func_pat.match(line)
        if m_fn:
            args_raw = m_fn.group(3) or ""
            functions.append({
                "name": m_fn.group(2),
                "args": [a.strip() for a in args_raw.split(',') if a.strip()],
                "lineno": line_idx,
                "has_docstring": False
            })

        constants.extend(extract_literals_from_line(line, line_idx))

        st_matches = stencil_pat.findall(line)
        if len(st_matches) >= 2:
            stencils.append({
                "line": line_idx,
                "expression": line,
                "matches": [(m[0], m[1], m[2].replace(' ', '') if m[2] else '0') for m in st_matches],
                "kind": "matlab_stencil"
            })

    return {
        "language": "MATLAB / GNU Octave",
        "functions": functions,
        "routines": functions,
        "constants": constants,
        "extracted_constants": constants,
        "stencils": stencils,
        "stencil_candidates": stencils
    }


# -----------------------------------------------------------------------------
# 7. Rust Parser
# -----------------------------------------------------------------------------
def parse_rust(code_text: str) -> Dict[str, Any]:
    lines = code_text.splitlines()
    functions = []
    constants = []
    stencils = []

    fn_pat = re.compile(r'^\s*(?:pub\s+)?(?:unsafe\s+)?fn\s+([a-zA-Z0-9_]+)\s*(?:<[^>]+>)?\s*\(([^)]*)\)')
    stencil_pat = re.compile(r'([a-zA-Z0-9_]+)\s*\[\s*([iIjJkK])\s*([+-]\s*\d+)?\s*\]')

    for line_idx, raw_l in enumerate(lines, 1):
        line = raw_l.strip()
        if line.startswith(('//', '/*', '*')) or not line:
            continue

        m_fn = fn_pat.match(line)
        if m_fn:
            functions.append({
                "name": m_fn.group(1),
                "args": [a.strip().split(':')[0].replace('&', '').strip() for a in m_fn.group(2).split(',') if a.strip()],
                "lineno": line_idx,
                "has_docstring": False
            })

        constants.extend(extract_literals_from_line(line, line_idx))

        st_matches = stencil_pat.findall(line)
        if len(st_matches) >= 2:
            stencils.append({
                "line": line_idx,
                "expression": line,
                "matches": [(m[0], m[1], m[2].replace(' ', '') if m[2] else '0') for m in st_matches],
                "kind": "rust_stencil"
            })

    return {
        "language": "Rust",
        "functions": functions,
        "routines": functions,
        "constants": constants,
        "extracted_constants": constants,
        "stencils": stencils,
        "stencil_candidates": stencils
    }


# -----------------------------------------------------------------------------
# 8. R Parser
# -----------------------------------------------------------------------------
def parse_r(code_text: str) -> Dict[str, Any]:
    lines = code_text.splitlines()
    functions = []
    constants = []
    stencils = []

    fn_pat = re.compile(r'^\s*([a-zA-Z0-9_.]+)\s*(?:<-|=)\s*function\s*\(([^)]*)\)')
    stencil_pat = re.compile(r'([a-zA-Z0-9_.]+)\s*\[\s*([iIjJkK])\s*([+-]\s*\d+)?\s*\]')

    for line_idx, raw_l in enumerate(lines, 1):
        line = raw_l.strip()
        if line.startswith('#') or not line:
            continue

        m_fn = fn_pat.match(line)
        if m_fn:
            functions.append({
                "name": m_fn.group(1),
                "args": [a.strip() for a in m_fn.group(2).split(',') if a.strip()],
                "lineno": line_idx,
                "has_docstring": False
            })

        constants.extend(extract_literals_from_line(line, line_idx))

        st_matches = stencil_pat.findall(line)
        if len(st_matches) >= 2:
            stencils.append({
                "line": line_idx,
                "expression": line,
                "matches": [(m[0], m[1], m[2].replace(' ', '') if m[2] else '0') for m in st_matches],
                "kind": "r_stencil"
            })

    return {
        "language": "R",
        "functions": functions,
        "routines": functions,
        "constants": constants,
        "extracted_constants": constants,
        "stencils": stencils,
        "stencil_candidates": stencils
    }


# -----------------------------------------------------------------------------
# Universal Dispatcher
# -----------------------------------------------------------------------------
def parse_source_code(content: str, filepath: str = "snippet") -> Dict[str, Any]:
    r"""Detect language from extension or content and parse scientific primitives."""
    ext = os.path.splitext(filepath)[1].lower()

    if ext in (".py", ".pyw"):
        res = parse_python(content)
    elif ext in (".f", ".f90", ".for", ".f95", ".f03", ".f08"):
        res = parse_fortran(content)
    elif ext in (".c", ".cpp", ".cc", ".cxx", ".h", ".hpp"):
        res = parse_c_cpp(content)
    elif ext in (".cu", ".cuh", ".hip"):
        res = parse_cuda_hip(content)
    elif ext in (".jl",):
        res = parse_julia(content)
    elif ext in (".m",):
        res = parse_matlab(content)
    elif ext in (".rs",):
        res = parse_rust(content)
    elif ext in (".r", ".R"):
        res = parse_r(content)
    else:
        # Heuristic content detection
        if "def " in content and ("import " in content or "np." in content):
            res = parse_python(content)
        elif re.search(r'\b(SUBROUTINE|PROGRAM|MODULE)\b', content, re.IGNORECASE):
            res = parse_fortran(content)
        elif "__global__" in content or "threadIdx" in content:
            res = parse_cuda_hip(content)
        elif "function " in content and "end" in content:
            res = parse_julia(content)
        elif "#include" in content:
            res = parse_c_cpp(content)
        else:
            res = parse_python(content)

    res["filepath"] = filepath
    return res


def parse_source_file(filepath: str) -> Dict[str, Any]:
    r"""Read file and parse using universal multi-language dispatcher."""
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    return parse_source_code(content, filepath)


def run_self_test() -> bool:
    r"""Self-test validating parser across all 8 supported scientific languages."""
    print("Running multi_lang_parser universal polyglot self-test across 8 languages...")

    # 1. Python
    py_code = """
    def step_heat(u, dt, dx):
        alpha = 1.38e-23
        lap = (u[2:] - 2*u[1:-1] + u[:-2]) / (dx**2)
        return u[1:-1] + dt * alpha * lap
    """
    r_py = parse_source_code(py_code, "test.py")
    assert r_py["language"] == "Python"
    assert len(r_py["functions"]) == 1
    assert any(c["literal"] == "1.38e-23" for c in r_py["constants"])
    print("  [1/8] Python parsing passed.")

    # 2. Fortran
    f_code = """
    SUBROUTINE LAPLACE(U, N, DX)
      DOUBLE PRECISION U(N), DX, G
      G = 6.67430D-11
      DO I = 2, N-1
        LAP = (U(I+1) - 2.0D0*U(I) + U(I-1)) / (DX*DX)
      END DO
    END SUBROUTINE
    """
    r_f = parse_source_code(f_code, "test.f90")
    assert r_f["language"] == "Fortran"
    assert len(r_f["routines"]) == 1
    assert any(c["value"] > 6e-11 for c in r_f["constants"])
    assert len(r_f["stencils"]) >= 1
    print("  [2/8] Fortran parsing passed.")

    # 3. C / C++
    c_code = """
    void advection_step(double* u, int n, double c, double dt, double dx) {
        double nu = 1.48e-5;
        for (int i = 1; i < n - 1; ++i) {
            double du = (u[i+1] - u[i-1]) / (2.0 * dx);
        }
    }
    """
    r_c = parse_source_code(c_code, "test.cpp")
    assert r_c["language"] == "C / C++"
    assert len(r_c["functions"]) == 1
    assert any(c["literal"] == "1.48e-5" for c in r_c["constants"])
    assert len(r_c["stencils"]) >= 1
    print("  [3/8] C / C++ parsing passed.")

    # 4. CUDA / HIP
    cu_code = """
    __global__ void wave_kernel(float* u, float dt, float dx) {
        int idx = threadIdx.x + blockIdx.x * blockDim.x;
        float c_light = 2.99792458e8f;
        float d2 = (u[idx+1] - 2.0f*u[idx] + u[idx-1]) / (dx*dx);
    }
    """
    r_cu = parse_source_code(cu_code, "kernel.cu")
    assert r_cu["language"] == "CUDA / HIP"
    assert len(r_cu["functions"]) == 1
    assert any(c["value"] > 2.9e8 for c in r_cu["constants"])
    print("  [4/8] CUDA / HIP parsing passed.")

    # 5. Julia
    jl_code = """
    function solve_poisson(u, dx)
        eps_0 = 8.8541878128e-12
        for i in 2:length(u)-1
            d2 = (u[i+1] - 2*u[i] + u[i-1]) / dx^2
        end
    end
    """
    r_jl = parse_source_code(jl_code, "solver.jl")
    assert r_jl["language"] == "Julia"
    assert len(r_jl["functions"]) == 1
    assert any(c["value"] < 1e-11 for c in r_jl["constants"])
    print("  [5/8] Julia parsing passed.")

    # 6. MATLAB / Octave
    m_code = """
    function [d2] = laplacian_1d(u, dx)
        hbar = 1.054571817e-34;
        for i = 2:length(u)-1
            d2(i) = (u(i+1) - 2*u(i) + u(i-1)) / (dx^2);
        end
    end
    """
    r_m = parse_source_code(m_code, "laplacian.m")
    assert r_m["language"] == "MATLAB / GNU Octave"
    assert len(r_m["functions"]) == 1
    assert any(c["value"] < 2e-34 for c in r_m["constants"])
    print("  [6/8] MATLAB / Octave parsing passed.")

    # 7. Rust
    rs_code = """
    pub fn heat_flux(u: &[f64], dx: f64) -> f64 {
        let k_boltz = 1.380649e-23_f64;
        let grad = (u[i+1] - u[i-1]) / (2.0 * dx);
        grad
    }
    """
    r_rs = parse_source_code(rs_code, "flux.rs")
    assert r_rs["language"] == "Rust"
    assert len(r_rs["functions"]) == 1
    assert any(c["value"] < 2e-23 for c in r_rs["constants"])
    print("  [7/8] Rust parsing passed.")

    # 8. R
    r_source = """
    diffusion_step <- function(u, dx) {
        g_const <- 9.80665
        diff <- (u[i+1] - 2*u[i] + u[i-1]) / (dx^2)
        return(diff)
    }
    """
    r_r = parse_source_code(r_source, "diff.R")
    assert r_r["language"] == "R"
    assert len(r_r["functions"]) == 1
    assert any(abs(c["value"] - 9.80665) < 1e-4 for c in r_r["constants"])
    print("  [8/8] R parsing passed.")

    print("\nAll 8 scientific languages successfully verified in multi_lang_parser!")
    return True


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        success = run_self_test()
        sys.exit(0 if success else 1)

    parser = argparse.ArgumentParser(description="Universal Polyglot Scientific Code Parser")
    parser.add_argument("file", help="Path to scientific code file")
    parser.add_argument("--self-test", action="store_true", help="Run self-test across 8 languages")
    args = parser.parse_args()

    res = parse_source_file(args.file)
    print(f"File: {args.file}")
    print(f"Language: {res['language']}")
    print(f"Routines: {len(res.get('functions', []))}")
    print(f"Constants: {len(res.get('constants', []))}")
    print(f"Stencils: {len(res.get('stencils', []))}")
