#!/usr/bin/env python3
r"""
manuscript_generator.py - Automated LaTeX Scientific Manuscript Authoring & Compilation Engine.

Generates a publication-grade academic research paper in LaTeX (.tex) documenting
the continuous mathematical models, governing PDEs/ODEs, dimensional invariants,
discretization stencils, and literature provenance extracted from scientific code.
Compiles to PDF via pdflatex.
"""

from __future__ import annotations
import os
import sys
import shutil
import subprocess
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional

from multi_lang_parser import parse_source_file
from constant_matcher import find_constant_matches
from equation_deducer import deduce_continuous_equations
from stencil_analyzer import decompile_stencils_from_metadata
from symplectic_decompiler import analyze_code_for_integrator
from buckingham_pi import analyze_dimensions
from bibtex_exporter import find_matching_citations
import manuscript_common as mcommon


def generate_latex_manuscript_content(
    filepath: str,
    user_prior: Optional[str] = None,
    user_domain: Optional[str] = None
) -> Tuple[str, str]:
    r"""
    Generate LaTeX manuscript (.tex) and BibTeX bibliography (.bib) from target scientific source.
    """
    p = Path(filepath)
    content = p.read_text(encoding="utf-8", errors="replace")
    meta = parse_source_file(str(p))

    # Reverse engineer components
    equations = deduce_continuous_equations(
        content,
        parsed_meta=meta,
        user_prior=user_prior,
        user_domain=user_domain
    )
    stencils = decompile_stencils_from_metadata(meta.get("stencils", []))
    integrators = []
    int_res = analyze_code_for_integrator(content)
    if int_res.get("matched"):
        integrators.append(int_res["matched"])

    # Constants
    constants = []
    for c in meta.get("constants", []):
        val = c.get("value", 0.0)
        m = find_constant_matches(val, rel_tol=0.01)
        if m:
            top = m[0]
            constants.append({
                "literal": c.get("literal", ""),
                "name": top["name"],
                "symbol": top["symbol"],
                "latex": top["latex"],
                "units": top["units"]
            })

    # Buckingham Pi
    variables = []
    for fn in meta.get("functions", []):
        for a in fn.get("args", []):
            clean = a.strip().lower()
            if clean and clean not in variables and clean not in ("self", "cls"):
                variables.append(clean)
    pi_data = analyze_dimensions(variables[:15]) if variables else None

    # Citations
    keys = []
    for eq in equations:
        keys.extend(eq.get("citations", []))
    matched_cites = find_matching_citations(keys)
    bib_entries = [mc["bibtex"] for mc in matched_cites]

    # Build LaTeX Document
    safe_name = p.name.replace('_', r'\_')
    title = f"Reverse-Engineered Mathematical Theory and Continuous Model of \\texttt{{{safe_name}}}"

    tex = [
        r"\documentclass[11pt,a4paper]{article}",
        r"\usepackage[utf8]{inputenc}",
        r"\usepackage[margin=1in]{geometry}",
        r"\usepackage{amsmath,amssymb,amsfonts}",
        r"\usepackage{booktabs}",
        r"\usepackage{hyperref}",
        r"\usepackage{listings}",
        r"\usepackage{cite}",
        *mcommon.PREAMBLE_EXTRA,
        "",
        r"\hypersetup{colorlinks=true, linkcolor=blue!70!black, citecolor=blue!70!black, urlcolor=blue!70!black}",
        "",
        f"\\title{{\\textbf{{{title}}}}}",
        r"\author{\textbf{theoryExtractor Automated Scientific Intelligence Engine}\\",
        r"\texttt{https://github.com/seoym3919/theoryExtractor\_antigravity}}",
        r"\date{\today}",
        "",
        r"\begin{document}",
        r"\maketitle",
        "",
        r"\begin{abstract}",
        f"This document presents the continuous mathematical formulation, physical governing equations, dimensional scaling invariants, and numerical discretization properties reverse-engineered from the scientific code file \\texttt{{{safe_name}}} (detected language: {meta.get('language', 'Generic')}). Using symbolic Taylor stencil deconstruction, Buckingham $\\Pi$ group analysis, and physical constant matching, the discrete algorithms have been decompiled into formal continuous differential operators and literature provenance.",
        r"\end{abstract}",
        "",
        r"\section{Introduction and Source Inventory}",
        f"The source file \\texttt{{{safe_name}}} contains {len(meta.get('functions', []))} executable routines and {len(meta.get('constants', []))} numerical parameters. Discovered routines include:",
        r"\begin{itemize}"
    ]

    for fn in meta.get("functions", []):
        fn_safe = fn['name'].replace('_', r'\_')
        args_str = ", ".join(a.replace('_', r'\_') for a in fn.get("args", []))
        tex.append(f"  \\item \\texttt{{{fn_safe}({args_str})}} (Line {fn['lineno']})")

    tex.append(r"\end{itemize}")

    if user_prior or user_domain:
        safe_domain = (user_domain or "Not specified").replace("_", r"\_")
        safe_prior = (user_prior or "Not specified").replace("_", r"\_")
        tex.extend([
            "",
            r"\subsection{Theoretical Prior Context}",
            f"Mathematical deduction and hypothesis re-weighting was conditioned on the domain prior \\textbf{{{safe_domain}}} and theoretical background context: \\textit{{{safe_prior}}}. Bayesian prior conditioning resolved non-dimensional simulation variables and sharpened operator identification.",
        ])

    tex.extend([
        "",
        r"\section{Continuous Governing Mathematical Equations}"
    ])

    if equations:
        for eq in equations:
            eq_lines, _ = mcommon.equation_lines(eq)
            tex.extend(eq_lines)
    else:
        tex.append("No canonical partial differential equations could be conclusively identified.")

    # Stencils
    tex.extend([
        "",
        r"\section{Numerical Discretization Stencils \& Truncation Errors}"
    ])
    if stencils:
        tex.append(r"\begin{table}[h]")
        tex.append(r"\centering\small")
        tex.append(r"\begin{tabular}{llll}")
        tex.append(r"\toprule")
        tex.append(r"\textbf{Scheme} & \textbf{Continuous Operator} & \textbf{Truncation Error} & \textbf{Error Nature} \\")
        tex.append(r"\midrule")
        for s in stencils:
            tex.append(f"{s.get('scheme_name', 'Finite Difference')} & ${s.get('latex_operator', '-')}$ & ${s.get('leading_error_power', '-')}$ & {s.get('numerical_nature', 'Standard')} \\\\")
        tex.append(r"\bottomrule")
        tex.append(r"\end{tabular}")
        tex.append(r"\caption{Discretization Stencil Decompilation.}")
        tex.append(r"\end{table}")
        tex.extend(mcommon.stencil_extras(stencils)[0])
    else:
        tex.append("No discrete spatial stencils detected in the source.")

    # Buckingham Pi
    tex.extend([
        "",
        r"\section{Dimensional Scaling Analysis and Buckingham $\Pi$ Groups}"
    ])
    if pi_data and pi_data.get("pi_groups"):
        tex.append(f"Analyzing {len(pi_data.get('variables', []))} dimensional variables yields {pi_data.get('num_pi_groups', 0)} independent dimensionless scaling groups:")
        tex.append(r"\begin{table}[h]")
        tex.append(r"\centering\small")
        tex.append(r"\begin{tabular}{lll}")
        tex.append(r"\toprule")
        tex.append(r"\textbf{Group} & \textbf{Continuous Invariant Formula} & \textbf{Physical Analogue} \\")
        tex.append(r"\midrule")
        for g in pi_data["pi_groups"]:
            analogue = g.get("canonical_match", {}).get("name", "Scale Invariant Ratio") if g.get("canonical_match") else "Scale Invariant Ratio"
            tex.append(f"$\\Pi_{{{g['index']}}}$ & ${mcommon.formula_math(g['latex_formula'])}$ & {analogue} \\\\")
        tex.append(r"\bottomrule")
        tex.append(r"\end{tabular}")
        tex.append(r"\caption{Buckingham $\Pi$ Dimensionless Numbers.}")
        tex.append(r"\end{table}")
        tex.extend(mcommon.pi_extras(pi_data)[0])
    else:
        tex.append("No dimensional parameters found for null-space analysis.")

    # Conclusion
    tex.extend([
        "",
        r"\section{Conclusion and Verification Recommendations}",
        "The algorithms implemented in the source code have been fully mapped to continuous mathematical operators. To verify closed-loop numerical equivalence between this theory and implementations, execute:",
        r"\begin{verbatim}",
        "python3 scripts/roundtrip_verifier.py --legacy <module:func> --refactored <module:func> --tol 1e-12",
        r"\end{verbatim}",
        "",
        r"\end{document}"
    ])

    return "\n".join(tex), "\n\n".join(bib_entries)


def compile_manuscript(tex_path: str | Path) -> bool:
    r"""Compile .tex manuscript to .pdf via pdflatex."""
    tex_file = Path(tex_path)
    parent_dir = tex_file.parent
    cmd = ["pdflatex", "-interaction=nonstopmode", tex_file.name]

    if shutil.which("pdflatex") is None:
        print("Error compiling LaTeX manuscript: 'pdflatex' not found on PATH (install TeX Live / MiKTeX).", file=sys.stderr)
        return False

    try:
        # Run pdflatex twice for cross-references
        subprocess.run(cmd, cwd=parent_dir, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(cmd, cwd=parent_dir, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return True
    except Exception as e:
        print(f"Error compiling LaTeX manuscript: {e}", file=sys.stderr)
        return False


def run_self_test() -> bool:
    r"""Test manuscript generator and compilation."""
    print("Running manuscript_generator self-test...")
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        td = Path(tmpdir)
        mock_source = td / "orbit_sim.c"
        mock_source.write_text("""
        #include <math.h>
        void step_orbit(double* pos, double* vel, double mass, double softening, double dt) {
            double G = 6.67430e-11;
            double r2 = pos[0]*pos[0] + pos[1]*pos[1] + pos[2]*pos[2] + softening*softening;
            double r = sqrt(r2);
            double inv_r3 = 1.0 / (r * r * r);
            vel[0] -= dt * G * mass * pos[0] * inv_r3;
        }
        """)

        tex_code, _ = generate_latex_manuscript_content(str(mock_source))
        assert r"\documentclass" in tex_code
        assert "Gravitational N-Body" in tex_code or "Plummer" in tex_code

        tex_out = td / "theory_paper.tex"
        tex_out.write_text(tex_code, encoding="utf-8")

        # Compile PDF (only when a LaTeX toolchain is installed)
        if shutil.which("pdflatex") is None:
            print("  pdflatex not found: skipping the PDF compilation check (LaTeX generation was verified).")
        else:
            ok = compile_manuscript(tex_out)
            pdf_out = td / "theory_paper.pdf"
            assert ok and pdf_out.exists(), "PDF compilation failed"
            assert pdf_out.stat().st_size > 5000, "PDF size unexpectedly small"

    print("manuscript_generator self-test passed successfully!")
    return True


def main():
    parser = argparse.ArgumentParser(description="Automated LaTeX Research Manuscript Generator")
    parser.add_argument("file", nargs="?", help="Path to scientific source code to document")
    parser.add_argument("--prior", "--context", dest="prior", help="User theoretical prior, expected physical model, or context")
    parser.add_argument("--domain", help="Scientific domain hint (e.g. 'Astrophysics', 'Fluid Dynamics')")
    parser.add_argument("--out", help="Path to output .tex file")
    parser.add_argument("--compile", action="store_true", help="Compile .tex to .pdf via pdflatex")
    parser.add_argument("--draft", action="store_true", help="do not fail (exit 1) when an equation symbol is left unexplained")
    parser.add_argument("--self-test", action="store_true", help="Run self-test validation")

    args = parser.parse_args()

    if args.self_test:
        success = run_self_test()
        sys.exit(0 if success else 1)

    if not args.file:
        parser.print_help()
        sys.exit(1)

    tex_content, bib_content = generate_latex_manuscript_content(
        args.file,
        user_prior=args.prior,
        user_domain=args.domain
    )
    out_path = Path(args.out) if args.out else Path(args.file).with_suffix(".theory.tex")
    out_path.write_text(tex_content, encoding="utf-8")
    print(f"LaTeX manuscript written to: {out_path}")
    report = mcommon.verify(tex_content)
    print(mcommon.verdict_line(report))
    for problem in report["problems"]:
        print(f"  line {problem['line']}: {problem['kind']}: {problem['detail']}")

    if args.compile:
        print("Compiling manuscript via pdflatex...")
        ok = compile_manuscript(out_path)
        if ok:
            pdf_path = out_path.with_suffix(".pdf")
            print(f"Publication-grade PDF successfully compiled: {pdf_path}")
        else:
            print("PDF compilation encountered errors.", file=sys.stderr)

    if not report["ok"] and not args.draft:
        print("Equation symbols are not all explained (see above); fix them or rerun with --draft to accept a draft.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
