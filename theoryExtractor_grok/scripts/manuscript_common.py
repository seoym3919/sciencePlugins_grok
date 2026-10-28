#!/usr/bin/env python3
r"""
manuscript_common.py - what both manuscript generators share: equations whose every symbol is explained, and figures.

manuscript_generator.py (one source file) and codebase_theory_scanner.py (a whole codebase) both write their equations with
equation_lines(), their discretization and dimensional-analysis tables with stencil_extras() and pi_extras(), and verify the
result with verify(). The rules they enforce are those of check_equation_symbols.py:

  * every display equation is followed by a `description` block that explains each of its symbols (meaning and SI unit);
  * a symbol that has no entry in symbol_glossary.py is written as an explicit placeholder, which makes the check fail
    (a generator never makes up a meaning);
  * an equation whose symbols are geometric gets a figure from geometry_figures.py, referred to in the text and described
    symbol by symbol.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

import geometry_figures as gf
import latex_symbols as ls
import symbol_glossary as sg

PREAMBLE_EXTRA = [r"\usepackage{tikz}", r"\usetikzlibrary{arrows.meta,calc}"]
Entry = Tuple[List[str], str]


def tex_text(text: str) -> str:
    """Escape the characters that are special in LaTeX text (not in math)."""
    return re.sub(r"([&%#_])", r"\\\1", text)


def entries_to_definitions(entries: Sequence[Entry]) -> List[ls.Definition]:
    defs = []
    for heads, description in entries:
        atoms = [ls.extract_atoms(h)[0] for h in heads if ls.extract_atoms(h)]
        defs.append(ls.Definition(atoms, ", ".join(heads), description))
    return defs


def where_block(pieces: Sequence[str], entries: Sequence[Entry], lead: str = "where") -> Tuple[List[str], List[str]]:
    """The where-block for pieces of math: (lines, keys of the symbols that had no entry).

    Only entries that explain a symbol of the math are written; a symbol with no entry gets a placeholder item."""
    needed = ls.required_symbols(*pieces)
    defs = entries_to_definitions(entries)
    missing, used = ls.resolve(needed, defs)
    lines = [lead, r"\begin{description}"]
    for index in used:
        heads, description = entries[index]
        lines.append("  \\item[" + ", ".join(f"${h}$" for h in heads) + "] " + description)
    for atom in missing:
        lines.append(f"  \\item[${atom.key}$] \\textbf{{[{ls.PLACEHOLDER} --- explain this symbol]}}")
    lines.append(r"\end{description}")
    return lines, [a.key for a in missing]


def _inline_name(name: str) -> str:
    """Prose name of an invariant; a parenthesised piece that contains a backslash is math and is put in $...$."""
    out, last = [], 0
    for m in re.finditer(r"\(([^()]*)\)", name):
        out.append(tex_text(name[last:m.start()]))
        out.append(f"(${m.group(1)}$)" if "\\" in m.group(1) else tex_text(m.group(0)))
        last = m.end()
    out.append(tex_text(name[last:]))
    return "".join(out)


def invariant_item(text: str) -> str:
    """One \\item for a `conserved_invariants` string: a named display equation, or text with inline math."""
    parts = sg.split_invariant(text)
    if parts["inline"]:
        return "  \\item " + re.sub(r"\$(.+?)\$", lambda m: f"${m.group(1)}$", text)
    name = _inline_name(str(parts["name"]))
    body = parts["math"][0]
    return f"  \\item {name + ':' if name else ''}\n  \\[ {body} \\]"


def equation_lines(eq: Dict[str, Any], heading: str = "subsection", module: Optional[str] = None) -> Tuple[List[str], List[str]]:
    """LaTeX for one deduced equation with its invariants, where-block and figure; also the symbols left unexplained."""
    eq_id = str(eq.get("id", ""))
    entries = list(sg.glossary_for(eq_id))
    figure = gf.figure_for(eq_id)
    lines = [f"\\{heading}{{{tex_text(str(eq['name']))}}}", f"\\textbf{{Physical Regime:}} {eq['regime']}\\\\"]
    if module:
        lines.append(f"\\textbf{{Discovered in Module:}} \\texttt{{{tex_text(module)}}}\\\\")
    if figure:
        lines.append(f"The geometry behind the symbols is drawn in Figure~\\ref{{fig:{eq_id}}}.")
    lines += [r"\begin{equation}", str(eq["latex_pde"]), r"\end{equation}"]
    if eq.get("orbit_eq"):
        lines += [r"The orbit in polar form about the focus:", r"\begin{equation}", str(eq["orbit_eq"]), r"\end{equation}"]
    invariants = [str(i) for i in eq.get("conserved_invariants", [])]
    if invariants:
        lines += [r"\textbf{Conserved quantities and limits:}", r"\begin{itemize}"]
        lines += [invariant_item(i) for i in invariants]
        lines.append(r"\end{itemize}")
    block, missing = where_block(sg.equation_math(eq), entries)
    lines += block
    if figure:
        lines.append(figure)
    return lines, missing


# --------------------------------------------------------------------------------------------------------------
# Tables: finite-difference stencils and dimensionless groups
# --------------------------------------------------------------------------------------------------------------

def stencil_extras(stencils: Sequence[Dict[str, Any]], limit: int = 3) -> Tuple[List[str], List[str]]:
    """After the stencil table: the explanation of its symbols and one grid figure per distinct canonical scheme."""
    pieces = []
    for s in stencils:
        pieces.append(str(s.get("latex_operator", "")))
        pieces.append(str(s.get("leading_error_power", "")))
    block, missing = where_block([p for p in pieces if p and p != "-"], sg.STENCIL_GLOSSARY, lead="Symbols of the table:")
    lines = block
    figures = []
    seen = set()
    for s in stencils:
        match = s.get("canonical_match") or {}
        name = match.get("name")
        if name and name not in seen and len(figures) < limit:
            seen.add(name)
            figures.append((name, match["weights"], match["order"]))
    if figures:
        refs = ", ".join(f"\\ref{{fig:stencil_{k}}}" for k in range(len(figures)))
        lines.append(f"The grid points each scheme reads are drawn in Figure{'s' if len(figures) > 1 else ''}~{refs}.")
        for k, (name, weights, order) in enumerate(figures):
            lines.append(gf.stencil_figure(name, {int(o): float(w) for o, w in weights.items()}, int(order), f"stencil_{k}"))
    return lines, missing


def units_tex(units: str) -> str:
    """'m s^-1' -> 'm\\,s$^{-1}$'."""
    text = re.sub(r"\^(-?\d+)", r"$^{\1}$", units)
    return text.replace(" ", r"\,")


def quantity_of(name: str) -> Tuple[str, str]:
    """(quantity name, units) of a variable name known to buckingham_pi, as (text, text) - ('', '') when unknown."""
    import buckingham_pi as bp
    clean = name.strip()
    for category, data in bp.STANDARD_DIMENSIONS.items():
        if clean in data["symbols"] or clean.lower() == category:
            return category.replace("_", " "), data["units"]
    return "", ""


def identifier_math(name: str) -> str:
    """A code identifier as math: one letter stays a letter, longer names become \\mathit{name} (underscores dropped)."""
    return name if len(name) == 1 else f"\\mathit{{{name.replace('_', '')}}}"


def formula_math(latex_formula: str) -> str:
    """Rewrite the identifiers in a Buckingham group formula (rho, mu, k_B, ...) so each reads as one named symbol."""
    return re.sub(r"(?<![\\A-Za-z])([A-Za-z][A-Za-z0-9_]+)(?![A-Za-z0-9_])", lambda m: identifier_math(m.group(1)), latex_formula)


def pi_extras(pi_data: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """After the Pi-group table: what each group and each variable in it is."""
    entries: List[Entry] = []
    pieces: List[str] = []
    for g in pi_data.get("pi_groups", []):
        pieces.append(f"\\Pi_{{{g['index']}}}")
        pieces.append(formula_math(g["latex_formula"]))
        entries.append(([f"\\Pi_{{{g['index']}}}"], "dimensionless group built from the variables below (dimensionless)"))
    for var in pi_data.get("variables", []):
        quantity, units = quantity_of(var)
        code = f"code identifier \\texttt{{{tex_text(var)}}}"
        if quantity:
            entries.append(([identifier_math(var)], f"{quantity} ({units_tex(units)}); {code}"))
    block, missing = where_block(pieces, entries, lead="Symbols of the table:")
    return block, missing


def verify(tex: str) -> Dict[str, Any]:
    """The check_equation_symbols verdict for a generated manuscript."""
    return ls.check_tex(tex)


def verdict_line(report: Dict[str, Any]) -> str:
    state = "PASS" if report["ok"] else "FAIL"
    return (f"Equation-symbol check: {state} ({report['equations']} display equation(s), {report['figures']} figure(s), "
            f"{len(report['problems'])} problem(s))")
