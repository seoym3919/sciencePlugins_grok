#!/usr/bin/env python3
r"""
reverse_theory_cli.py - Master Scientific Theory Reverse-Engineering Scanner.

Extracts continuous governing mathematical equations (LaTeX), physical regimes,
coordinate systems, discrete stencil differential operators, conserved Noether invariants,
and literature provenance from scientific code across ANY language (Python, Fortran,
C/C++, CUDA/HIP, Julia, MATLAB/Octave, Rust, R).
"""

from __future__ import annotations
import os
import sys
import argparse
from pathlib import Path
from typing import List, Dict, Any, Optional

from multi_lang_parser import parse_source_file
from constant_matcher import find_constant_matches
from equation_deducer import deduce_continuous_equations, format_deduced_equations_markdown
from stencil_analyzer import decompile_stencils_from_metadata
from symplectic_decompiler import analyze_code_for_integrator
from bibtex_exporter import find_matching_citations
from buckingham_pi import analyze_dimensions
import codebase_theory_scanner
import manuscript_generator
import manuscript_common
import docstring_reconstructor


def run_integrated_self_test() -> bool:
    r"""Run test suite across all theoryExtractor subsystems."""
    print("======================================================================")
    print("theoryExtractor Polyglot Scientific Intelligence Full Self-Test Suite")
    print("======================================================================\n")

    # 1. Polyglot parser
    print("[1/6] Testing Universal Polyglot Parser across 8 Languages...")
    import multi_lang_parser
    multi_lang_parser.run_self_test()
    print("  -> Passed!")

    # 2. Continuous Equation Deducer
    print("[2/6] Testing Continuous Governing Equation Deduction Engine...")
    import equation_deducer
    equation_deducer.run_self_test()
    print("  -> Passed!")

    # 3. Discretization Stencil Analyzer
    print("[3/6] Testing Symbolic Stencil Decompiler & Taylor Expansion...")
    from stencil_analyzer import decompile_code_stencil_expression
    st_res = decompile_code_stencil_expression("lap = (u[i+1] - 2.0*u[i] + u[i-1]) / (dx*dx)")
    assert st_res is not None and "\\frac{\\partial^2 u}{\\partial x^2}" in st_res["latex_operator"]
    print("  -> Passed!")

    # 4. Codebase-wide scanner
    print("[4/6] Testing Codebase-Wide Multi-File Scanner...")
    codebase_theory_scanner.run_self_test()
    print("  -> Passed!")

    # 5. LaTeX Manuscript Generator & Compiler
    print("[5/6] Testing Automated LaTeX Manuscript Generator & Compiler...")
    manuscript_generator.run_self_test()
    print("  -> Passed!")

    # 6. Docstring Reconstructor
    print("[6/7] Testing Docstring & Doxygen Reconstructor...")
    docstring_reconstructor.run_self_test()
    print("  -> Passed!")

    # 7. Earthshine Radiometry & Straylight Rejection Engine
    print("[7/7] Testing Earthshine Radiometry & Optomechanical Straylight Engine...")
    import earthshine_straylight_calculator
    earthshine_straylight_calculator.run_self_test()
    print("  -> Passed!")

    print("\n======================================================================")
    print("All 7 theoryExtractor Subsystems Successfully Verified!")
    print("======================================================================")
    return True


def generate_theory_extraction_report(
    filepath: str,
    user_prior: Optional[str] = None,
    user_domain: Optional[str] = None
) -> str:
    r"""Generate comprehensive Markdown Theory Extraction Brief for any scientific code file."""
    p = Path(filepath)
    if not p.exists():
        return f"File not found: {filepath}"

    content = p.read_text(encoding="utf-8", errors="replace")
    parsed = parse_source_file(str(p))

    routines = parsed.get("functions", []) or parsed.get("routines", [])
    raw_constants = parsed.get("constants", [])

    # 1. Match Physical Constants
    constants = []
    for c in raw_constants:
        val = c.get("value", 0.0)
        matches = find_constant_matches(val, rel_tol=0.01)
        if matches:
            top = matches[0]
            constants.append({
                "literal": c.get("literal", ""),
                "line": c.get("line", 1),
                "name": top["name"],
                "symbol": top["symbol"],
                "latex": top["latex"],
                "units": top["units"],
                "relative_error": top["relative_error"]
            })

    # 2. Continuous Governing Equations (Bayesian prior-conditioned if provided)
    equations = deduce_continuous_equations(
        content,
        parsed_meta=parsed,
        user_prior=user_prior,
        user_domain=user_domain
    )

    # 3. Discretization Stencils & Continuous Differential Operators
    stencils = decompile_stencils_from_metadata(parsed.get("stencils", []))

    # 4. Time Stepping & Symplectic Integrators
    integrators = []
    int_res = analyze_code_for_integrator(content)
    if int_res.get("matched"):
        m = dict(int_res["matched"])
        m["confidence"] = int_res.get("confidence", "High")
        integrators.append(m)

    # 5. Buckingham Pi Dimensional Scaling
    all_args = []
    for fn in routines:
        for a in fn.get("args", []):
            clean_a = a.strip().lower()
            if clean_a and clean_a not in all_args and clean_a not in ("self", "cls"):
                all_args.append(clean_a)
    pi_data = analyze_dimensions(all_args[:15]) if all_args else None

    # Assemble Report
    report = [
        f"# Theory Extraction Brief: `{p.name}`\n",
        f"**Target Source File**: `{p.resolve()}`  ",
        f"**Detected Scientific Language**: {parsed.get('language', 'Generic')}  ",
        f"**Analyzed Functions / Kernels**: {len(routines)}  ",
        f"**Physical Constants Identified**: {len(constants)}  ",
        f"**Discovered Continuous Equations**: {len(equations)}\n"
    ]

    # Prior Conditioning Note
    if user_prior or user_domain:
        report.append("> [!NOTE]")
        report.append("> **Bayesian Theoretical Prior Conditioning Active**:")
        if user_domain:
            report.append(f"> - **Scientific Domain Hint**: `{user_domain}`")
        if user_prior:
            report.append(f"> - **Expected Physics / Theoretical Context**: `{user_prior}`")
        report.append("> *Prior conditioning actively sharpens hypothesis scoring, resolves non-dimensional simulation units ($G=c=1$), and guides literature provenance.*\n")

    report.append("## 1. Deduced Continuous Governing Mathematical Equations\n")

    if equations:
        report.append(format_deduced_equations_markdown(equations))
    else:
        report.append("*No canonical continuous differential equations confidently matched.*\n")

    # Stencils
    report.append("## 2. Discretization Stencils & Continuous Differential Operators\n")
    if stencils:
        report.append("| Line | Discretization Scheme | Continuous Differential Operator | Truncation Error | Numerical Behavior |")
        report.append("|:---:|---|:---:|:---:|---|")
        for st in stencils:
            report.append(
                f"| {st.get('line', 1)} | **{st.get('scheme_name', 'Finite Difference')}** | "
                f"${st.get('latex_operator', '-')}$ | ${st.get('leading_error_power', '-')}$ | "
                f"{st.get('numerical_nature', 'Standard')} |"
            )
        report.append("")
    else:
        report.append("*No discrete spatial finite-difference stencils detected.*\n")

    # Time Stepping
    report.append("## 3. Time Stepping & Geometric Integrator Classification\n")
    if integrators:
        report.append("| Line | Detected Scheme | Formal Order | Symplectic? | Conserved Shadow Hamiltonian $\\widetilde{H}$ |")
        report.append("|:---:|---|:---:|:---:|---|")
        for sc in integrators:
            sym_str = "YES (Area-Preserving)" if sc["is_symplectic"] else "NO (Secular Drift)"
            report.append(f"| {sc.get('start_line', 1)} | **{sc['name']}** | $O(\\Delta t^{sc['order']})$ | {sym_str} | ${sc.get('shadow_hamiltonian', '-').strip('$')}$ |")
        report.append("")
    else:
        report.append("*No multi-stage symplectic splitting schemes detected.*\n")

    # Buckingham Pi
    if pi_data and pi_data.get("pi_groups"):
        report.append("## 4. Buckingham $\\Pi$ Dimensionless Scaling Invariants\n")
        report.append(f"**Physical variables recognized**: `{', '.join(pi_data.get('variables', []))}`  ")
        report.append(f"**Nullspace rank**: {pi_data.get('num_pi_groups', 0)} independent invariant group(s)\n")
        report.append("| $\\Pi$ Group | Plain Formula | Continuous LaTeX Invariant | Recognized Analogue |")
        report.append("|:---:|---|:---:|---|")
        for g in pi_data["pi_groups"]:
            analogue = g.get("canonical_match", {}).get("name", "Scale Invariant Ratio") if g.get("canonical_match") else "Scale Invariant Ratio"
            report.append(f"| $\\Pi_{{{g['index']}}}$ | `{g['plain_formula']}` | ${g['latex_formula']}$ | {analogue} |")
        report.append("")

    # Constants
    report.append("## 5. Physical Constants & Astronomical Parameters\n")
    if constants:
        report.append("| Line | Literal | Matched Constant | Symbol | LaTeX | Units | Relative Error |")
        report.append("|:---:|---|---|:---:|:---:|:---:|:---:|")
        for c in constants:
            err = c.get('relative_error', 0.0)
            err_str = f"{err*100:.3f}%" if err > 1e-10 else "Exact"
            report.append(f"| {c['line']} | `{c['literal']}` | {c['name']} | `{c.get('symbol', 'c')}` | ${c.get('latex', 'c')}$ | `{c.get('units', '-')}` | {err_str} |")
        report.append("")
    else:
        report.append("*No recognizable physical/astronomical constants detected (code may use non-dimensionalized units).*\n")

    # Functions
    report.append("## 6. Function & Kernel Inventory\n")
    if routines:
        report.append("| Function | Line | Signature Parameters | Docstring Status |")
        report.append("|---|:---:|---|---|")
        for fn in routines:
            doc_status = "Present" if fn.get("has_docstring") else "**MISSING (Needs Provenance)**"
            report.append(f"| `{fn['name']}` | {fn['lineno']} | `{', '.join(fn.get('args', []))}` | {doc_status} |")
        report.append("")

    # Citations
    citation_keys = []
    for eq in equations:
        citation_keys.extend(eq.get("citations", []))
    matched_cites = find_matching_citations(citation_keys)
    report.append("## 7. Canonical Literature Provenance & BibTeX\n")
    if matched_cites:
        for mc in matched_cites[:5]:
            report.append(f"- **Key**: `{mc['key']}` (Match score: {mc['score']})")
            report.append(f"```bibtex\n{mc['bibtex']}\n```")
        report.append("")
    else:
        report.append("*No specific seminal papers matched to code patterns.*\n")

    # Recommendations
    report.append("## 8. Reverse-Engineering Recommendations\n")
    report.append("1. **Reconstruct Continuous Equations**: Generate formal LaTeX docstrings via `scripts/docstring_reconstructor.py`.")
    report.append("2. **Named Physical Constants**: Replace raw numeric literals with named physical constants or config parameters.")
    report.append("3. **Author Research Manuscript**: Generate camera-ready PDF via `scripts/manuscript_generator.py --compile`.")
    report.append("4. **Equivalence Proof**: Run `scripts/roundtrip_verifier.py` to confirm $L_2$ relative error $< 10^{-12}$.\n")

    return "\n".join(report)


def main():
    parser = argparse.ArgumentParser(
        description="theoryExtractor: Universal Scientific Theory Reverse-Engineering Engine (Codebase-Wide & Directory-First)"
    )
    parser.add_argument("target", nargs="?", default=".", help="Path to codebase directory (default: '.') or individual source file to reverse engineer")
    parser.add_argument("--out", help="Path to save markdown theory specification or report")
    parser.add_argument("--prior", "--context", dest="prior", help="User theoretical prior, expected physical model, or scientific context (e.g. 'galactic N-body dynamics', 'compressible gas dynamics')")
    parser.add_argument("--domain", help="Scientific domain hint (e.g. 'Astrophysics', 'Fluid Dynamics', 'Optics & Radiometry', 'Quantum Mechanics')")
    parser.add_argument("--codebase", help="Explicit path to codebase directory to scan (alias for target directory)")
    parser.add_argument("--manuscript", action="store_true", help="Generate publication-grade LaTeX manuscript (.tex) and compile to PDF")
    parser.add_argument("--draft", action="store_true", help="with --manuscript: do not fail (exit 1) when an equation symbol is left unexplained")
    parser.add_argument("--reconstruct", action="store_true", help="Reconstruct source files throughout codebase with LaTeX docstrings in-place")
    parser.add_argument("--earthshine", action="store_true", help="Calculate Earthshine radiometry (LEO or Lunar surface)")
    parser.add_argument("--straylight", action="store_true", help="Calculate telescope stray light rejection & focal plane irradiance")
    parser.add_argument("--altitude", type=float, default=600.0, help="Satellite orbit altitude in km for Earthshine calculation (default: 600.0)")
    parser.add_argument("--phase", type=float, default=45.0, help="Earth phase angle in degrees (default: 45.0)")
    parser.add_argument("--off-axis", type=float, default=45.0, help="Telescope off-axis angle from optical axis to Earth (deg)")
    parser.add_argument("--self-test", action="store_true", help="Run full self-test suite across all subsystems")

    args = parser.parse_args()
    symbols_ok = True

    if args.self_test:
        success = run_integrated_self_test()
        sys.exit(0 if success else 1)

    if args.earthshine or args.straylight:
        import earthshine_straylight_calculator
        res = earthshine_straylight_calculator.integrated_earthshine_straylight(
            altitude_km=args.altitude,
            off_axis_to_earth_deg=args.off_axis,
            earth_phase_deg=args.phase
        )
        print("================================================================================")
        print(" [theoryExtractor] Earthshine Radiometry & Straylight Calculation Summary")
        print("================================================================================")
        print(f"Satellite Orbit Altitude:         {args.altitude:.1f} km")
        print(f"Earth Angular Semi-Diameter:      {res['earth_angular_radius_deg']:.2f} deg")
        print(f"Earth Phase Angle:                {args.phase:.1f} deg")
        print(f"Telescope Off-Axis Angle:         {args.off_axis:.1f} deg")
        print("--------------------------------------------------------------------------------")
        print(f"Aperture Incident Visible Flux:   {res['aperture_earthshine_visible_w_m2']:.2f} W/m^2")
        print(f"Aperture Incident Thermal Flux:   {res['aperture_earthshine_thermal_w_m2']:.2f} W/m^2")
        print(f"Total Aperture Incident Flux:     {res['aperture_earthshine_total_w_m2']:.2f} W/m^2")
        print("--------------------------------------------------------------------------------")
        print(f"Telescope Baffle PST:             {res['telescope_baffle_pst']:.3e} ({res['telescope_baffle_pst_db']:.1f} dB)")
        print(f"Focal Plane Stray Irradiance:     {res['detector_stray_total_w_m2']:.4e} W/m^2")
        print("================================================================================")
        return

    raw_target = args.codebase if args.codebase else args.target
    target_path = Path(raw_target)

    if not target_path.exists():
        print(f"Error: Target path '{raw_target}' does not exist.")
        sys.exit(1)

    # DIRECTORY / CODEBASE MODE (PRIMARY MODE)
    if target_path.is_dir():
        print("================================================================================")
        print(f" [theoryExtractor] Scanning Codebase Directory: {target_path.resolve()}")
        print("================================================================================")
        scanner = codebase_theory_scanner.CodebaseTheoryScanner(
            target_path,
            user_prior=args.prior,
            user_domain=args.domain
        )
        scanner.scan()
        spec = scanner.generate_specification_markdown()
        out_f = args.out or (target_path / "CODEBASE_THEORY_SPEC.md")
        Path(out_f).write_text(spec, encoding="utf-8")

        print(f"Discovered scientific source files:           {len(scanner.files_scanned)}")
        print(f"Extracted computational routines & kernels:   {len(scanner.all_routines)}")
        print(f"Deduced continuous mathematical systems:      {len(scanner.all_equations)}")
        print(f"Identified physical & astronomical constants: {len(scanner.all_constants)}")
        print(f"Discovered spatial discretization stencils:   {len(scanner.all_stencils)}")
        print(f"Classified symplectic/geometric time-steppers:{len(scanner.all_integrators)}")
        print(f"Active coupled physical subsystems:           {len(scanner.subsystems)}")
        print("--------------------------------------------------------------------------------")
        print(f"Codebase theory specification written to:     {out_f}")

        if args.manuscript:
            tex_content, bib_content = scanner.generate_latex_manuscript()
            tex_path = target_path / "CODEBASE_THEORY_MANUSCRIPT.tex"
            tex_path.write_text(tex_content, encoding="utf-8")
            print(f"Generated codebase LaTeX manuscript:          {tex_path}")
            report = manuscript_common.verify(tex_content)
            print(manuscript_common.verdict_line(report))
            for problem in report["problems"]:
                print(f"  line {problem['line']}: {problem['kind']}: {problem['detail']}")
            symbols_ok = symbols_ok and report["ok"]
            if manuscript_generator.compile_manuscript(tex_path):
                print(f"Compiled codebase theory PDF manuscript:      {tex_path.with_suffix('.pdf')}")

        if args.reconstruct:
            enriched = docstring_reconstructor.reconstruct_codebase_docstrings(
                target_path,
                user_prior=args.prior,
                user_domain=args.domain
            )
            print(f"Recursively enriched {len(enriched)} source files across codebase with LaTeX docstrings.")
        print("================================================================================")
        return

    # SINGLE FILE MODE (FALLBACK)
    report = generate_theory_extraction_report(
        str(target_path),
        user_prior=args.prior,
        user_domain=args.domain
    )
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Theory report saved to: {args.out}")
    else:
        print(report)

    if args.reconstruct:
        enriched = docstring_reconstructor.enrich_source_with_docstrings(
            str(target_path),
            user_prior=args.prior,
            user_domain=args.domain
        )
        target_path.write_text(enriched, encoding="utf-8")
        print(f"Reconstructed source code in-place with LaTeX docstrings: {target_path}")

    if args.manuscript:
        tex_content, _ = manuscript_generator.generate_latex_manuscript_content(
            str(target_path),
            user_prior=args.prior,
            user_domain=args.domain
        )
        tex_path = target_path.with_suffix(".theory.tex")
        tex_path.write_text(tex_content, encoding="utf-8")
        print(f"Generated LaTeX manuscript: {tex_path}")
        report = manuscript_common.verify(tex_content)
        print(manuscript_common.verdict_line(report))
        for problem in report["problems"]:
            print(f"  line {problem['line']}: {problem['kind']}: {problem['detail']}")
        symbols_ok = symbols_ok and report["ok"]
        ok = manuscript_generator.compile_manuscript(tex_path)
        if ok:
            print(f"Compiled publication-grade PDF: {tex_path.with_suffix('.pdf')}")


    if args.manuscript and not symbols_ok and not args.draft:
        print("Manuscript symbols are not all explained (see above); fix them or rerun with --draft to accept a draft.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
