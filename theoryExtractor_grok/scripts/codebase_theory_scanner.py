#!/usr/bin/env python3
r"""
codebase_theory_scanner.py - Codebase-Wide Multi-File Scientific Theory Extraction Scanner.

Scans an entire multi-language scientific repository, aggregates mathematical primitives across modules,
deduces cross-module continuous physics architectures, and generates a comprehensive Mathematical
Specification Document (CODEBASE_THEORY_SPEC.md) and camera-ready LaTeX manuscript.
"""

from __future__ import annotations
import os
import sys
import subprocess
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

from multi_lang_parser import parse_source_file
from constant_matcher import find_constant_matches
from equation_deducer import deduce_continuous_equations, format_deduced_equations_markdown
from stencil_analyzer import decompile_stencils_from_metadata
from symplectic_decompiler import analyze_code_for_integrator
from buckingham_pi import analyze_dimensions
from bibtex_exporter import find_matching_citations
import manuscript_common as mcommon


SUPPORTED_EXTENSIONS = {
    ".py", ".pyw",
    ".f", ".f90", ".for", ".f95", ".f03", ".f08",
    ".c", ".cpp", ".cc", ".cxx", ".h", ".hpp",
    ".cu", ".cuh", ".hip",
    ".jl",
    ".m",
    ".rs",
    ".r", ".R"
}

IGNORED_DIRECTORIES = {
    ".git", ".svn", ".hg", "__pycache__", ".pytest_cache",
    ".venv", "venv", "env", "node_modules", "build", "dist",
    ".idea", ".vscode", "egg-info"
}


class CodebaseTheoryScanner:
    r"""
    Autonomous scanner that recursively traverses an entire codebase directory,
    extracts polyglot routines, stencils, constants, and integrators, and deduces
    the unified continuous mathematical formulation of the software system.
    """

    def __init__(
        self,
        root_dir: str | Path,
        user_prior: Optional[str] = None,
        user_domain: Optional[str] = None
    ):
        self.root_dir = Path(root_dir).resolve()
        self.user_prior = user_prior
        self.user_domain = user_domain
        self.files_scanned: List[Path] = []
        self.all_routines: List[Dict[str, Any]] = []
        self.all_constants: List[Dict[str, Any]] = []
        self.all_stencils: List[Dict[str, Any]] = []
        self.all_equations: List[Dict[str, Any]] = []
        self.all_integrators: List[Dict[str, Any]] = []
        self.all_variables: List[str] = []
        self.subsystems: Dict[str, List[Dict[str, Any]]] = {}

    def scan(self) -> CodebaseTheoryScanner:
        r"""Recursively scan directory for scientific source files."""
        self.files_scanned.clear()
        self.all_routines.clear()
        self.all_constants.clear()
        self.all_stencils.clear()
        self.all_equations.clear()
        self.all_integrators.clear()
        self.all_variables.clear()
        self.subsystems.clear()

        for root, dirs, files in os.walk(self.root_dir):
            # Prune ignored directories in-place
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRECTORIES and not d.startswith('.')]

            for f in sorted(files):
                p = Path(root) / f
                if p.suffix.lower() in SUPPORTED_EXTENSIONS:
                    self.files_scanned.append(p)
                    self._process_file(p)

        self._classify_subsystems()
        return self

    def _process_file(self, filepath: Path):
        try:
            content = filepath.read_text(encoding="utf-8", errors="replace")
            meta = parse_source_file(str(filepath))
        except Exception:
            return

        try:
            rel_path = filepath.relative_to(self.root_dir)
        except ValueError:
            rel_path = filepath.name

        # 1. Routines & Parameters
        for fn in meta.get("functions", []):
            fn_copy = dict(fn)
            fn_copy["file"] = str(rel_path)
            self.all_routines.append(fn_copy)
            for a in fn.get("args", []):
                clean_a = a.strip().lower()
                if clean_a and clean_a not in self.all_variables and clean_a not in ("self", "cls"):
                    self.all_variables.append(clean_a)

        # 2. Physical & Astronomical Constants
        for c in meta.get("constants", []):
            val = c.get("value", 0.0)
            matches = find_constant_matches(val, rel_tol=0.01)
            if matches:
                top = matches[0]
                self.all_constants.append({
                    "file": str(rel_path),
                    "line": c.get("line", 1),
                    "literal": c.get("literal", ""),
                    "name": top["name"],
                    "symbol": top["symbol"],
                    "latex": top["latex"],
                    "units": top["units"],
                    "error": top["relative_error"]
                })
            else:
                self.all_constants.append({
                    "file": str(rel_path),
                    "line": c.get("line", 1),
                    "literal": c.get("literal", ""),
                    "name": "Numerical Parameter",
                    "symbol": "c",
                    "latex": "c",
                    "units": "dimensionless",
                    "error": 0.0
                })

        # 3. Continuous Equations (prior-conditioned if prior provided)
        eqs = deduce_continuous_equations(
            content,
            parsed_meta=meta,
            user_prior=self.user_prior,
            user_domain=self.user_domain
        )
        for eq in eqs:
            if not any(existing["id"] == eq["id"] for existing in self.all_equations):
                eq_copy = dict(eq)
                eq_copy["discovered_in"] = str(rel_path)
                self.all_equations.append(eq_copy)

        # 4. Discretization Stencils
        stencils = meta.get("stencils", [])
        if stencils:
            dec_stencils = decompile_stencils_from_metadata(stencils)
            for ds in dec_stencils:
                ds["file"] = str(rel_path)
                self.all_stencils.append(ds)

        # 5. Symplectic Integrators
        int_res = analyze_code_for_integrator(content)
        if int_res.get("matched"):
            m = dict(int_res["matched"])
            m["file"] = str(rel_path)
            self.all_integrators.append(m)

    def _classify_subsystems(self):
        r"""Group discovered equations and routines into physical subsystems."""
        for eq in self.all_equations:
            cat = eq.get("category", "General Physics")
            if cat not in self.subsystems:
                self.subsystems[cat] = []
            self.subsystems[cat].append(eq)

    def generate_specification_markdown(self) -> str:
        r"""Synthesize full codebase theory specification document in Markdown."""
        lines = [
            f"# Codebase Mathematical Specification: `{self.root_dir.name}`",
            "",
            "## 1. Executive Summary & Codebase Architecture",
            f"- **Target Codebase Root**: `{self.root_dir}`",
            f"- **Scientific Source Files Discovered**: {len(self.files_scanned)}",
            f"- **Routines & Computational Kernels Extracted**: {len(self.all_routines)}",
            f"- **Physical & Astronomical Constants Identified**: {len(self.all_constants)}",
            f"- **Continuous Mathematical Systems Deducible**: {len(self.all_equations)}",
            f"- **Active Physical Subsystems**: {len(self.subsystems)}"
        ]

        if self.user_prior or self.user_domain:
            lines.extend([
                "",
                "> [!NOTE]",
                "> **Bayesian Theoretical Prior Conditioning Active Across Codebase**:"
            ])
            if self.user_domain:
                lines.append(f"> - **Scientific Domain Prior**: `{self.user_domain}`")
            if self.user_prior:
                lines.append(f"> - **Theoretical Expectation / Model**: `{self.user_prior}`")
            lines.append("> *Prior conditioning actively sharpens multi-file hypothesis scoring and continuous equation matching.*")

        # Multi-Module Subsystem Architecture Table
        if self.subsystems:
            lines.extend([
                "",
                "### Physical Subsystems & Cross-Module Pipeline",
                "",
                "| Physical Subsystem | Deduced Continuous Models | Discovered In Files |",
                "|---|---|---|"
            ])
            for cat, eq_list in self.subsystems.items():
                eq_names = ", ".join(e["name"] for e in eq_list)
                files = ", ".join(f"`{e.get('discovered_in', '-')}`" for e in eq_list)
                lines.append(f"| **{cat}** | {eq_names} | {files} |")
            lines.append("")

        lines.extend([
            "",
            "## 2. Deduced Continuous Governing Mathematical Equations",
            ""
        ])

        if self.all_equations:
            lines.append(format_deduced_equations_markdown(self.all_equations))
        else:
            lines.append("*No canonical continuous differential equations confidently matched across codebase files.*\n")

        # Discretization Stencils
        lines.append("## 3. Discretization Stencils & Differential Operators\n")
        if self.all_stencils:
            lines.append("| File | Scheme Name | Continuous Operator | Truncation Error | Numerical Nature |")
            lines.append("|---|---|:---:|:---:|---|")
            for st in self.all_stencils:
                lines.append(
                    f"| `{st['file']}` | {st.get('scheme_name', 'Finite Difference')} | "
                    f"${st.get('latex_operator', '-')}$ | ${st.get('leading_error_power', '-')}$ | "
                    f"{st.get('numerical_nature', 'Standard')} |"
                )
            lines.append("")
        else:
            lines.append("*No discrete spatial finite-difference stencils detected.*\n")

        # Time Steppers and Symplectic Integrators
        lines.append("## 4. Geometric & Symplectic Time-Stepping Schemes\n")
        if self.all_integrators:
            lines.append("| File | Detected Scheme | Order | Symplectic? | Conserved Shadow Hamiltonian |")
            lines.append("|---|---|:---:|:---:|---|")
            for it in self.all_integrators:
                sym_str = "YES (Area-Preserving)" if it["is_symplectic"] else "NO"
                lines.append(f"| `{it['file']}` | **{it['name']}** | $O(\\Delta t^{it['order']})$ | {sym_str} | ${it.get('shadow_hamiltonian', '-').strip('$')}$ |")
            lines.append("")
        else:
            lines.append("*No multi-stage symplectic splitting schemes detected.*\n")

        # Constants
        lines.append("## 5. Physical Constants & Parameters Inventory\n")
        if self.all_constants:
            lines.append("| File | Line | Literal | Constant Name | Symbol | LaTeX | Units |")
            lines.append("|---|:---:|---|---|:---:|:---:|:---:|")
            for c in self.all_constants[:30]:
                lines.append(f"| `{c['file']}` | {c['line']} | `{c['literal']}` | {c['name']} | `{c['symbol']}` | ${c['latex']}$ | `{c['units']}` |")
            if len(self.all_constants) > 30:
                lines.append(f"\n*...and {len(self.all_constants) - 30} additional parameters.*")
            lines.append("")
        else:
            lines.append("*No non-trivial physical constants detected (codebase may use non-dimensionalized simulation units).*\n")

        # Global Buckingham Pi
        if self.all_variables:
            pi_res = analyze_dimensions(self.all_variables[:20])
            if "error" not in pi_res and pi_res.get("pi_groups"):
                lines.append("## 6. Global Buckingham $\\Pi$ Dimensionless Scaling Invariants\n")
                lines.append(f"- **Total Variables Extracted Across Codebase**: `{len(self.all_variables)}`")
                lines.append(f"- **Analyzed Dimension Set**: `{', '.join(pi_res.get('variables', []))}`")
                lines.append(f"- **Independent Invariant Groups (Nullspace Rank)**: {pi_res.get('num_pi_groups', 0)}\n")
                lines.append("| $\\Pi$ Group | Plain Formula | Continuous LaTeX Invariant | Recognized Analogue |")
                lines.append("|:---:|---|:---:|---|")
                for g in pi_res["pi_groups"]:
                    analogue = g.get("canonical_match", {}).get("name", "Scale Invariant Ratio") if g.get("canonical_match") else "Scale Invariant Ratio"
                    lines.append(f"| $\\Pi_{{{g['index']}}}$ | `{g['plain_formula']}` | ${g['latex_formula']}$ | {analogue} |")
                lines.append("")

        # Citations
        citations = []
        for eq in self.all_equations:
            citations.extend(eq.get("citations", []))
        matched_cites = find_matching_citations(citations)
        lines.append("## 7. Canonical Literature Provenance & BibTeX\n")
        if matched_cites:
            for mc in matched_cites[:8]:
                lines.append(f"- **Paper / Textbook**: `{mc['key']}` (Match relevance: {mc['score']})")
                lines.append(f"```bibtex\n{mc['bibtex']}\n```")
            lines.append("")
        else:
            lines.append("*No specific seminal papers matched to codebase patterns.*\n")

        # Recommendations
        lines.append("## 8. Codebase Modernization & Theory Recommendations\n")
        lines.append("1. **Continuous Documentation**: Enrich source files with continuous LaTeX docstrings via `python3 scripts/reverse_theory_cli.py <dir> --reconstruct`.")
        lines.append("2. **Author Academic Manuscript**: Author camera-ready research paper via `python3 scripts/reverse_theory_cli.py <dir> --manuscript`.")
        lines.append("3. **Physics Decoupling**: Extract stateless equations of state and forces into a standalone `physics/` module.")
        lines.append("4. **Conserved Invariants**: Ensure time steppers preserve phase space symplecticity and Noetherian charges.\n")

        return "\n".join(lines)

    def generate_latex_manuscript(self) -> Tuple[str, str]:
        r"""
        Generate comprehensive codebase-wide LaTeX manuscript (.tex) and BibTeX (.bib).
        """
        safe_name = self.root_dir.name.replace('_', r'\_')
        title = f"Reverse-Engineered Theoretical Foundations and Continuous Mathematical Formulation of the \\texttt{{{safe_name}}} Codebase"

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
            f"This academic monograph documents the continuous mathematical formulations, governing partial and ordinary differential equations (PDEs/ODEs), dimensional invariants, and numerical discretization schemes reverse-engineered from the scientific codebase \\texttt{{{safe_name}}}. Across {len(self.files_scanned)} source files and {len(self.all_routines)} computational routines, discrete algorithms were analyzed using symbolic Taylor stencil expansion, Buckingham $\\Pi$ dimensional null space extraction, and physical constant detection to re-establish continuous theory and literature provenance.",
            r"\end{abstract}",
            "",
            r"\section{Codebase Architecture and Module Inventory}",
            f"The codebase \\texttt{{{safe_name}}} comprises {len(self.files_scanned)} scientific source files and {len(self.all_routines)} routines. The discovered files and their theoretical roles include:",
            r"\begin{itemize}"
        ]

        for p in self.files_scanned[:40]:
            try:
                rel = p.relative_to(self.root_dir)
            except ValueError:
                rel = p.name
            safe_file = str(rel).replace('_', r'\_')
            tex.append(f"  \\item \\texttt{{{safe_file}}}")
        if len(self.files_scanned) > 40:
            tex.append(f"  \\item \\textit{{...and {len(self.files_scanned)-40} additional source files.}}")
        tex.append(r"\end{itemize}")

        if self.subsystems:
            tex.extend([
                "",
                r"\subsection{Physical Subsystem Decomposition}",
                r"The codebase spans the following coupled physical domains:",
                r"\begin{itemize}"
            ])
            for cat, eq_list in self.subsystems.items():
                eq_names = mcommon.tex_text(", ".join(e["name"] for e in eq_list))
                tex.append(f"  \\item \\textbf{{{cat}}}: {eq_names}")
            tex.append(r"\end{itemize}")

        # Continuous Equations
        tex.extend([
            "",
            r"\section{Continuous Governing Mathematical Equations}"
        ])

        if self.all_equations:
            for eq in self.all_equations:
                eq_lines, _ = mcommon.equation_lines(eq, module=str(eq.get('discovered_in', '')))
                tex.extend(eq_lines)
        else:
            tex.append(r"No canonical continuous equations confidently deduced.")

        # Discretization Stencils
        if self.all_stencils:
            tex.extend([
                "",
                r"\section{Discretization Stencils and Truncation Errors}",
                r"\begin{table}[h!]",
                r"\centering",
                r"\small",
                r"\begin{tabular}{lllll}",
                r"\toprule",
                r"\textbf{File} & \textbf{Scheme} & \textbf{Continuous Operator} & \textbf{Error} & \textbf{Nature} \\",
                r"\midrule"
            ])
            for st in self.all_stencils[:15]:
                f_safe = st['file'].replace('_', r'\_')
                tex.append(f"\\texttt{{{f_safe}}} & {st.get('scheme_name', '-')} & ${st.get('latex_operator', '-')}$ & ${st.get('leading_error_power', '-')}$ & {st.get('numerical_nature', '-')} \\\\")
            tex.extend([
                r"\bottomrule",
                r"\end{tabular}",
                r"\caption{Discretization stencils decompiled into continuous operators.}",
                r"\end{table}"
            ])
            tex.extend(mcommon.stencil_extras(self.all_stencils[:15])[0])

        # Symplectic Integrators
        if self.all_integrators:
            tex.extend([
                "",
                r"\section{Geometric Integration and Conserved Shadow Hamiltonians}",
                r"\begin{itemize}"
            ])
            for it in self.all_integrators:
                f_safe = it['file'].replace('_', r'\_')
                tex.append(f"  \\item \\textbf{{{it['name']}}} in \\texttt{{{f_safe}}}: Order $\\mathcal{{O}}(\\Delta t^{{{it['order']}}})$, Symplectic: {it['is_symplectic']}. Shadow Hamiltonian: ${it.get('shadow_hamiltonian', '-').strip('$')}$.")
            tex.append(r"\end{itemize}")

        # Dimensional Invariants
        if self.all_variables:
            pi_res = analyze_dimensions(self.all_variables[:20])
            if "error" not in pi_res and pi_res.get("pi_groups"):
                tex.extend([
                    "",
                    r"\section{Dimensional Scaling and Buckingham $\Pi$ Groups}",
                    f"Solving the rational null space across fundamental dimensions $[M, L, T, \\Theta, I]$ for {len(pi_res['variables'])} codebase variables yields {pi_res['num_pi_groups']} dimensionless scaling invariants:",
                    r"\begin{itemize}"
                ])
                for g in pi_res["pi_groups"]:
                    analogue = g.get("canonical_match", {}).get("name", "Invariant Ratio") if g.get("canonical_match") else "Invariant Ratio"
                    tex.append(f"  \\item $\\Pi_{{{g['index']}}} = {mcommon.formula_math(g['latex_formula'])}$ ({analogue})")
                tex.append(r"\end{itemize}")
                tex.extend(mcommon.pi_extras(pi_res)[0])

        # Bibliography & Citations
        citations = []
        for eq in self.all_equations:
            citations.extend(eq.get("citations", []))
        matched_cites = find_matching_citations(citations)
        bib_entries = [mc["bibtex"] for mc in matched_cites]

        tex.extend([
            "",
            r"\section{Literature Provenance and References}",
            r"The deduced models correspond to canonical formulations in theoretical and computational physics literature:"
        ])
        if matched_cites:
            tex.append(r"\begin{itemize}")
            for mc in matched_cites:
                tex.append(f"  \\item \\textbf{{{mc['key']}}}: Relevant equation matched from seminal literature.")
            tex.append(r"\end{itemize}")

        tex.extend([
            "",
            r"\end{document}"
        ])

        return "\n".join(tex), "\n\n".join(bib_entries)


def run_self_test() -> bool:
    r"""Test codebase theory scanner across a multi-language mock repository."""
    print("Running codebase_theory_scanner self-test...")
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        td = Path(tmpdir)
        # 1. Fortran file with gravity
        (td / "gravity.f90").write_text("""
        SUBROUTINE NBODY_FORCES(POS, MASS, ACC, N)
          DOUBLE PRECISION POS(N,3), MASS(N), ACC(N,3), G, SOFTENING
          G = 6.67430D-11
          SOFTENING = 0.001D0
        END SUBROUTINE
        """)
        # 2. Python file with heat equation stencil
        (td / "diffusion.py").write_text("""
        def step_heat(u, dx, dt, alpha=1.48e-5):
            lap = (u[2:] - 2*u[1:-1] + u[:-2]) / (dx**2)
            return u[1:-1] + dt * alpha * lap
        """)
        # 3. C++ file with Leapfrog integrator
        (td / "integrator.cpp").write_text("""
        void leapfrog(double* q, double* v, double dt, int n) {
            for (int i = 0; i < n; ++i) {
                q[i] += 0.5 * dt * v[i];
                v[i] += dt * 1.0;
                q[i] += 0.5 * dt * v[i];
            }
        }
        """)

        scanner = CodebaseTheoryScanner(td)
        scanner.scan()
        assert len(scanner.files_scanned) == 3, f"Expected 3 files, got {len(scanner.files_scanned)}"
        assert len(scanner.all_constants) >= 2, "Expected constants from Fortran and Python"
        assert len(scanner.all_equations) >= 1, "Expected deduced physical equations"

        spec_md = scanner.generate_specification_markdown()
        assert "# Codebase Mathematical Specification" in spec_md
        assert "Gravitational N-Body" in spec_md or "Heat Conduction" in spec_md

        tex, _ = scanner.generate_latex_manuscript()
        assert "\\documentclass" in tex
        assert "\\begin{document}" in tex

    print("codebase_theory_scanner self-test passed successfully!")
    return True


def main():
    parser = argparse.ArgumentParser(description="Codebase-Wide Multi-File Theory Scanner")
    parser.add_argument("dir", nargs="?", default=".", help="Root directory of the codebase to scan (default: '.')")
    parser.add_argument("--prior", "--context", dest="prior", help="User theoretical prior, expected physical model, or context")
    parser.add_argument("--domain", help="Scientific domain hint (e.g. 'Astrophysics', 'Fluid Dynamics')")
    parser.add_argument("--out", help="Output path for CODEBASE_THEORY_SPEC.md")
    parser.add_argument("--manuscript", action="store_true", help="Generate codebase-wide LaTeX manuscript (.tex) and PDF")
    parser.add_argument("--self-test", action="store_true", help="Run self-test validation")

    args = parser.parse_args()

    if args.self_test:
        success = run_self_test()
        sys.exit(0 if success else 1)

    scanner = CodebaseTheoryScanner(
        args.dir,
        user_prior=args.prior,
        user_domain=args.domain
    )
    scanner.scan()
    spec = scanner.generate_specification_markdown()

    out_f = args.out or (Path(args.dir) / "CODEBASE_THEORY_SPEC.md")
    Path(out_f).write_text(spec, encoding="utf-8")
    print(f"Codebase theory specification written to: {out_f}")

    if args.manuscript:
        tex_content, _ = scanner.generate_latex_manuscript()
        tex_path = Path(args.dir) / "CODEBASE_THEORY_MANUSCRIPT.tex"
        tex_path.write_text(tex_content, encoding="utf-8")
        print(f"Codebase LaTeX manuscript written to: {tex_path}")
        try:
            cmd = ["pdflatex", "-interaction=nonstopmode", str(tex_path.name)]
            subprocess.run(cmd, cwd=str(tex_path.parent), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            pdf_path = tex_path.with_suffix(".pdf")
            if pdf_path.exists():
                print(f"Compiled codebase theory PDF manuscript: {pdf_path}")
        except Exception:
            pass


if __name__ == "__main__":
    main()
