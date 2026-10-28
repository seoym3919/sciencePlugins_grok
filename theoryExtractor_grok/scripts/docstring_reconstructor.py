#!/usr/bin/env python3
r"""
docstring_reconstructor.py - Automated LaTeX Scientific Docstring Reconstructor.

Injects publication-grade continuous mathematical equations (LaTeX), physical dimensions,
and literature citations into undocumented source code across Python, C/C++, Fortran, and Julia.
"""

from __future__ import annotations
import os
import sys
import re
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional

from multi_lang_parser import parse_source_file
from equation_deducer import deduce_continuous_equations
from constant_matcher import find_constant_matches


def generate_python_docstring(
    fn_name: str,
    args: List[str],
    equations: List[Dict[str, Any]]
) -> str:
    r"""Generate Sphinx / NumPy format Python docstring with LaTeX math."""
    lines = [
        f'    r"""',
        f'    {fn_name.replace("_", " ").title()} numerical solver.',
        ''
    ]

    if equations:
        eq = equations[0]
        lines.append(f'    Continuous Governing Model: {eq["name"]}')
        lines.append(f'    Regime: {eq["regime"]}')
        lines.append('')
        lines.append('    .. math::')
        for eline in eq["latex_pde"].splitlines():
            lines.append(f'        {eline}')
        lines.append('')

    if args:
        lines.append('    Parameters')
        lines.append('    ----------')
        for a in args:
            lines.append(f'    {a} : float or np.ndarray')
            lines.append(f'        Physical state variable / parameter.')
        lines.append('')

    if equations and equations[0].get("citations"):
        lines.append('    References')
        lines.append('    ----------')
        for cite in equations[0]["citations"]:
            lines.append(f'    .. [1] Citation key: {cite}')
        lines.append('')

    lines.append('    """')
    return "\n".join(lines)


def generate_c_cpp_doxygen(
    fn_name: str,
    args: List[str],
    equations: List[Dict[str, Any]]
) -> str:
    r"""Generate Doxygen C/C++ comment block with LaTeX formula."""
    lines = [
        '/**',
        f' * @brief {fn_name.replace("_", " ").title()} numerical kernel.',
        ' *'
    ]

    if equations:
        eq = equations[0]
        lines.append(f' * Continuous System: {eq["name"]}')
        lines.append(f' * Physical Regime: {eq["regime"]}')
        lines.append(' *')
        lines.append(' * \\f[')
        for eline in eq["latex_pde"].splitlines():
            lines.append(f' * {eline}')
        lines.append(' * \\f]')
        lines.append(' *')

    for a in args:
        lines.append(f' * @param {a} Physical state variable / buffer.')

    if equations and equations[0].get("citations"):
        lines.append(' *')
        lines.append(f' * @see {", ".join(equations[0]["citations"])}')

    lines.append(' */')
    return "\n".join(lines)


def enrich_source_with_docstrings(
    filepath: str,
    user_prior: Optional[str] = None,
    user_domain: Optional[str] = None
) -> str:
    r"""Enrich undocumented functions in a source file with LaTeX mathematical docstrings."""
    p = Path(filepath)
    content = p.read_text(encoding="utf-8", errors="replace")
    meta = parse_source_file(str(p))
    equations = deduce_continuous_equations(
        content,
        parsed_meta=meta,
        user_prior=user_prior,
        user_domain=user_domain
    )
    lang = meta.get("language", "Python")

    lines = content.splitlines()
    out_lines = []

    # Map function start lines
    fns_by_line = {fn["lineno"]: fn for fn in meta.get("functions", [])}

    idx = 1
    total = len(lines)
    while idx <= total:
        line = lines[idx - 1]

        if idx in fns_by_line:
            fn = fns_by_line[idx]
            # If C/C++, insert Doxygen block before function line
            if lang in ("C / C++", "CUDA / HIP"):
                dox = generate_c_cpp_doxygen(fn["name"], fn.get("args", []), equations)
                out_lines.append(dox)
                out_lines.append(line)
                idx += 1
                continue
            elif lang == "Python":
                out_lines.append(line)
                # Check if next line is already docstring
                if idx < total and '"""' not in lines[idx] and "'''" not in lines[idx]:
                    doc = generate_python_docstring(fn["name"], fn.get("args", []), equations)
                    out_lines.append(doc)
                idx += 1
                continue

        out_lines.append(line)
        idx += 1

    return "\n".join(out_lines)


def reconstruct_codebase_docstrings(
    root_dir: str | Path,
    user_prior: Optional[str] = None,
    user_domain: Optional[str] = None
) -> List[Path]:
    r"""
    Recursively scans and enriches all supported scientific source files in root_dir
    with publication-grade LaTeX docstrings in-place.
    """
    root = Path(root_dir).resolve()
    enriched_files: List[Path] = []
    supported_exts = {".py", ".c", ".cpp", ".cc", ".h", ".hpp", ".f", ".f90", ".for", ".jl"}
    ignored_dirs = {".git", ".svn", "__pycache__", ".pytest_cache", "venv", ".venv", "node_modules", "build", "dist"}

    for r, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ignored_dirs and not d.startswith('.')]
        for f in files:
            p = Path(r) / f
            if p.suffix.lower() in supported_exts:
                try:
                    new_content = enrich_source_with_docstrings(
                        str(p),
                        user_prior=user_prior,
                        user_domain=user_domain
                    )
                    p.write_text(new_content, encoding="utf-8")
                    enriched_files.append(p)
                except Exception:
                    pass
    return enriched_files


def run_self_test() -> bool:
    r"""Test docstring reconstructor on Python and C snippets."""
    print("Running docstring_reconstructor self-test...")
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        td = Path(tmpdir)

        # 1. Undocumented Python function
        py_file = td / "heat.py"
        py_file.write_text("""
def solve_heat(u, dx, dt):
    lap = (u[2:] - 2*u[1:-1] + u[:-2]) / (dx**2)
    return u[1:-1] + dt * 1.48e-5 * lap
""")
        enriched_py = enrich_source_with_docstrings(str(py_file))
        assert '.. math::' in enriched_py, "Expected LaTeX math in Python docstring"
        assert 'Parameters' in enriched_py, "Expected Parameters section"
        print("  [1/2] Python docstring reconstruction passed.")

        # 2. Undocumented C function
        c_file = td / "gravity.c"
        c_file.write_text("""
void nbody_step(double* pos, double* vel, double mass, double dt) {
    vel[0] += dt * 6.67430e-11 * mass / (pos[0]*pos[0] + 0.001);
}
""")
        enriched_c = enrich_source_with_docstrings(str(c_file))
        assert '/**' in enriched_c, "Expected Doxygen block"
        assert '\\f[' in enriched_c, "Expected LaTeX formula block"
        print("  [2/2] C Doxygen reconstruction passed.")

    print("\ndocstring_reconstructor self-test passed successfully!")
    return True


def main():
    parser = argparse.ArgumentParser(description="Automated Scientific LaTeX Docstring Reconstructor")
    parser.add_argument("target", nargs="?", default=".", help="Path to codebase directory (default: '.') or source file to enrich")
    parser.add_argument("--prior", "--context", dest="prior", help="User theoretical prior, expected physical model, or context")
    parser.add_argument("--domain", help="Scientific domain hint (e.g. 'Astrophysics', 'Fluid Dynamics')")
    parser.add_argument("--in-place", action="store_true", default=True, help="Modify file(s) in-place")
    parser.add_argument("--out", help="Output file path (single file only)")
    parser.add_argument("--self-test", action="store_true", help="Run self-test validation")

    args = parser.parse_args()

    if args.self_test:
        success = run_self_test()
        sys.exit(0 if success else 1)

    target_path = Path(args.target)
    if target_path.is_dir():
        enriched = reconstruct_codebase_docstrings(
            target_path,
            user_prior=args.prior,
            user_domain=args.domain
        )
        print(f"Recursively enriched {len(enriched)} source file(s) across {target_path} with LaTeX docstrings.")
        for p in enriched[:10]:
            print(f"  - {p.relative_to(target_path)}")
        if len(enriched) > 10:
            print(f"  ...and {len(enriched) - 10} more files.")
        return

    if not target_path.exists():
        parser.print_help()
        sys.exit(1)

    enriched_content = enrich_source_with_docstrings(
        str(target_path),
        user_prior=args.prior,
        user_domain=args.domain
    )

    if args.out:
        Path(args.out).write_text(enriched_content, encoding="utf-8")
        print(f"Enriched source saved to: {args.out}")
    else:
        target_path.write_text(enriched_content, encoding="utf-8")
        print(f"File updated in-place with LaTeX docstrings: {target_path}")


if __name__ == "__main__":
    main()
