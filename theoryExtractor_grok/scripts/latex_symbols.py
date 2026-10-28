#!/usr/bin/env python3
r"""
latex_symbols.py - which symbols does a LaTeX equation use, and does the text explain every one of them?

Used by check_equation_symbols.py and by the manuscript generators. Standard library only.

THE RULE (checked, not advised): every display equation (equation, align, gather, multline, eqnarray, \[ \], $$ $$) must be
followed by a "where" block, a `description` list, that explains every symbol the equation uses:

    \begin{equation} E = m c^2 \end{equation}
    where
    \begin{description}
      \item[$E$] rest energy of the body (J)
      \item[$m$] mass of the body (kg)
      \item[$c$] speed of light in vacuum (m\,s$^{-1}$)
    \end{description}

One where-block may follow a short run of consecutive display equations (default at most 5) that have none of their own; it
must then explain the union of their symbols. Inline math in prose is not inspected.

WHAT COUNTS AS A SYMBOL (everything that carries meaning and is not pure structure):
  * a Latin letter, a Greek letter, or a command such as \nabla, \partial, \hbar, \infty, each with its decoration
    (\mathbf{r}, \hat{u}, \boldsymbol{\theta}, \mathcal{F}, \mathbb{R}, \bar{x}, \dot{q}, ...);
  * a named quantity written as \text{NDVI} or \operatorname{Span} (an upper-case acronym; lower-case words and units such
    as \text{or}, \text{const}, \text{pc} are prose);
  * a subscript that LABELS a quantity (T_{11}, E_{\text{eff}}, I_0) is part of the symbol, so T_{11} and T_{12} each need
    their own entry; a subscript that is an INDEX (a letter such as i or \mu) is not, but the index letter itself is a
    symbol and needs an entry (`i, j`: particle labels). Numeric superscripts and exponents (x^2, x^{3/2}) are not symbols.
NOT symbols: \frac, \sqrt, \left, \right, spacing, digits, + - = and the other relations and operators, \sum \int \prod
(limits and integrands are still read), and the standard functions \sin \cos \exp \log \ln and their relatives.

COVERAGE: a definition `\item[$\mathbf{r}_i$]` covers the symbol \mathbf{r} with any index; `\item[$T_{11}$]` covers only T_{11}.
A definition needs a real explanation (at least one word of three letters outside math, such as 'time (s)') and must not be a placeholder.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

PLACEHOLDER = "UNDEFINED"
MIN_DESCRIPTION_WORDS = 1
DEFAULT_MAX_GROUP = 5

DECORATORS = {"mathbf", "boldsymbol", "bm", "hat", "vec", "bar", "tilde", "dot", "ddot", "mathcal", "mathbb", "mathscr",
              "widehat", "widetilde", "overline", "underline", "mathit", "mathrm", "mathsf", "mathfrak", "check", "acute"}
NAMED_WRAPPERS = {"operatorname", "text", "textrm", "mbox", "textit", "textbf", "textsf"}
FUNCTIONS = {"sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh", "exp", "log",
             "ln", "lg", "lim", "limsup", "liminf", "max", "min", "sup", "inf", "det", "dim", "ker", "arg", "deg", "gcd",
             "Pr", "mod", "bmod", "pmod"}
STRUCTURE = {"frac", "dfrac", "tfrac", "sqrt", "left", "right", "big", "Big", "bigg", "Bigg", "quad", "qquad", "cdot", "cdots",
             "ldots", "dots", "vdots", "ddots", "times", "otimes", "oplus", "pm", "mp", "approx", "sim", "simeq", "equiv", "propto",
             "le", "leq", "ge", "geq", "ne", "neq", "ll", "gg", "to", "rightarrow", "leftarrow", "Rightarrow", "Leftarrow",
             "implies", "iff", "mapsto", "in", "notin", "subset", "subseteq", "cup", "cap", "forall", "exists", "sum", "prod",
             "int", "iint", "iiint", "oint", "limits", "nolimits", "displaystyle", "textstyle", "nonumber", "notag", "label",
             "tag", "hline", "cr", "lvert", "rvert", "lVert", "rVert", "langle", "rangle", "lfloor", "rfloor", "lceil", "rceil",
             "mid", "colon", "backslash", "not", "stackrel", "overset", "underset", "substack", "phantom", "hphantom",
             "vphantom", "mathop", "mathbin", "mathrel", "mathpunct", "mathopen", "mathclose", "boxed", "binom", "choose",
             "cdotp", "longrightarrow", "longleftarrow", "Longrightarrow", "Longleftarrow", "leftrightarrow", "Leftrightarrow", "uparrow", "downarrow", "hookrightarrow", "ast", "star", "circ", "bullet", "prime", "perp", "parallel", "wedge", "vee", "land", "lor", "neg"}
UNIT_TEXT = {"pc", "AU", "K", "nm", "m", "s", "W", "Hz", "J", "N", "Pa", "kg", "mol", "cd", "A", "V", "eV", "keV", "MeV",
             "GeV", "yr", "kpc", "Mpc", "Gpc", "km", "cm", "mm", "kelvin", "rad", "deg", "sr", "mag"}
SPACING = set(",;:! >") | {"quad", "qquad"}

_COMMAND = re.compile(r"\\([A-Za-z]+|.)", re.S)


@dataclass(frozen=True)
class Atom:
    """One symbol: a decorated base, an optional LABEL subscript (T_{11}, E_{\\text{eff}}: part of the symbol's identity) or an
    optional INDEX subscript (r_i, u_{i+1}: a family member, whose index letters are themselves symbols)."""
    base: str
    label: str = ""
    index: str = ""

    @property
    def key(self) -> str:
        sub = self.label or self.index
        return self.base + (f"_{{{sub}}}" if sub else "")


def _strip_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", text)


def _group(text: str, pos: int) -> Tuple[str, int]:
    """The braced group starting at text[pos] == '{' (without braces) and the index after it."""
    depth = 0
    for i in range(pos, len(text)):
        c = text[i]
        if c == "\\":
            continue
        if c == "{" and text[i - 1:i] != "\\":
            depth += 1
        elif c == "}" and text[i - 1:i] != "\\":
            depth -= 1
            if depth == 0:
                return text[pos + 1:i], i + 1
    return text[pos + 1:], len(text)


def _argument(text: str, pos: int) -> Tuple[str, int]:
    """A command argument at pos: a braced group, a command, or one character."""
    while pos < len(text) and text[pos] == " ":
        pos += 1
    if pos >= len(text):
        return "", pos
    if text[pos] == "{":
        return _group(text, pos)
    if text[pos] == "\\":
        m = _COMMAND.match(text, pos)
        return m.group(0), m.end()
    return text[pos], pos + 1


GREEK = {"alpha", "beta", "gamma", "delta", "epsilon", "varepsilon", "zeta", "eta", "theta", "vartheta", "iota", "kappa",
         "lambda", "mu", "nu", "xi", "pi", "varpi", "rho", "varrho", "sigma", "varsigma", "tau", "upsilon", "phi", "varphi",
         "chi", "psi", "omega", "Gamma", "Delta", "Theta", "Lambda", "Xi", "Pi", "Sigma", "Upsilon", "Phi", "Psi", "Omega"}
_WRAPPED = re.compile(r"\\(?:text|mathrm|operatorname|textrm|mbox|mathit)\b")


def _classify_sub(arg: str) -> Tuple[str, str]:
    """(label, index) of a subscript argument: exactly one of them is non-empty (or both empty for no content)."""
    s = re.sub(r"\s+", " ", arg.strip())
    if not s:
        return "", ""
    if re.fullmatch(r"[0-9.]+", s) or _WRAPPED.search(s) or re.fullmatch(r"[A-Za-z]{3,}|[A-Z]{2,}", s):
        return _label_of(s), ""
    m = re.fullmatch(r"\\([A-Za-z]+)", s)
    if m and m.group(1) not in GREEK:
        return s, ""                                            # e.g. A_\oplus, T_\odot
    if re.search(r"[A-Za-z]", s):
        return "", s.replace(" ", "")                           # i, ij, i+1, \mu, i,j
    return s, ""


def _label_of(arg: str) -> str:
    arg = arg.strip()
    m = re.fullmatch(r"\\(?:text|mathrm|operatorname|textrm|mbox|mathit)\s*\{([^{}]*)\}", arg)
    if m:
        arg = m.group(1)
    return re.sub(r"\s+", " ", arg.replace("{", "").replace("}", "")).strip()


def _numeric(arg: str) -> bool:
    return not re.search(r"[A-Za-z]", arg)


def extract_atoms(math: str) -> List[Atom]:
    """Every symbol used by a piece of math, in order of appearance, without duplicates."""
    found: List[Atom] = []
    _scan(_strip_comments(math), found)
    seen: Set[Atom] = set()
    out = []
    for atom in found:
        if atom not in seen:
            seen.add(atom)
            out.append(atom)
    return out


def _scan(text: str, out: List[Atom]) -> None:
    pos = 0
    n = len(text)
    while pos < n:
        c = text[pos]
        if c == "\\":
            m = _COMMAND.match(text, pos)
            name, pos = m.group(1), m.end()
            if name in ("begin", "end"):
                _, pos = _argument(text, pos)
            elif name == "\\" or name in STRUCTURE or name in FUNCTIONS or (len(name) == 1 and not name.isalpha()):
                continue
            elif name in ("text", "textrm", "mbox", "textit", "textbf", "textsf", "operatorname"):
                arg, pos = _argument(text, pos)
                pos = _scripts(text, pos, _named(arg, name), out)
            elif name in DECORATORS:
                arg, pos = _argument(text, pos)
                inner: List[Atom] = []
                _scan(arg, inner)
                word = re.sub(r"\s+", "", arg)
                if name in ("mathrm", "mathit", "mathsf") and re.fullmatch(r"[A-Za-z]{2,}", word):
                    base = Atom(f"\\{name}{{{word}}}")
                elif inner:
                    base = Atom(f"\\{name}{{{inner[0].base}}}", inner[0].label, inner[0].index)
                else:
                    continue
                pos = _scripts(text, pos, base, out)
            else:
                pos = _scripts(text, pos, Atom(f"\\{name}"), out)
        elif c.isalpha():
            pos = _scripts(text, pos + 1, Atom(c), out)
        elif c in "^_":
            pos = _scripts(text, pos, None, out)            # a bare script (e.g. after a closing brace): read its argument
        else:
            pos += 1


def _named(arg: str, wrapper: str) -> Optional[Atom]:
    word = arg.strip()
    if wrapper == "operatorname":
        return Atom(f"\\operatorname{{{word}}}") if word and word not in FUNCTIONS else None
    if re.fullmatch(r"[A-Z][A-Za-z]*[A-Z][A-Za-z]*", word) and word not in UNIT_TEXT:
        return Atom(f"\\text{{{word}}}")
    return None


def _scripts(text: str, pos: int, base: Optional[Atom], out: List[Atom]) -> int:
    """Read the sub/superscripts after a base; emit the base with its subscript and the symbols inside superscripts."""
    label = index = ""
    inner: List[Atom] = []
    while pos < len(text):
        probe = pos
        while probe < len(text) and text[probe] == " ":
            probe += 1
        if probe < len(text) and text[probe] in "^_":
            kind = text[probe]
            arg, pos = _argument(text, probe + 1)
            if kind == "_":
                if base is None:
                    _scan(arg, inner)                           # a script on \\sum, \\int, ...: its content is math
                else:
                    label, index = _classify_sub(arg)
                    if not label and not index and arg.strip():
                        _scan(arg, inner)
            elif not _numeric(arg):
                _scan(arg, inner)
        elif pos < len(text) and text[pos] == "'":
            pos += 1
        else:
            break
    if base is not None:
        out.append(Atom(base.base, label or base.label, "" if label or base.label else index))
    out.extend(inner)
    return pos


# --------------------------------------------------------------------------------------------------------------
# Reading a LaTeX document
# --------------------------------------------------------------------------------------------------------------

DISPLAY_ENVS = ("equation", "align", "gather", "multline", "eqnarray", "flalign", "alignat", "displaymath")
_ENV = re.compile(r"\\begin\{(" + "|".join(DISPLAY_ENVS) + r")(\*?)\}(.*?)\\end\{\1\2\}", re.S)
_BRACKET = re.compile(r"\\\[(.*?)\\\]", re.S)
_DOLLARS = re.compile(r"(?<!\\)\$\$(.*?)(?<!\\)\$\$", re.S)
_SECTION = re.compile(r"\\(?:part|chapter|section|subsection|subsubsection|paragraph|subparagraph)\*?\s*[\[{]")
_DESCRIPTION = re.compile(r"\\begin\{description\}(?:\[[^\]]*\])?(.*?)\\end\{description\}", re.S)


@dataclass
class Equation:
    start: int
    end: int
    body: str
    line: int
    atoms: List[Atom]


@dataclass
class Definition:
    atoms: List[Atom]
    text: str
    description: str


def display_equations(tex: str) -> List[Equation]:
    tex = _strip_comments(tex)
    spans = []
    for regex in (_ENV, _BRACKET, _DOLLARS):
        for m in regex.finditer(tex):
            body = m.group(3) if regex is _ENV else m.group(1)
            spans.append((m.start(), m.end(), body))
    spans.sort()
    out, last_end = [], -1
    for start, end, body in spans:
        if start < last_end:
            continue                                            # nested in an already-matched span
        last_end = end
        out.append(Equation(start, end, body, tex.count("\n", 0, start) + 1, extract_atoms(body)))
    return out


def parse_definitions(block: str) -> List[Definition]:
    """The `\\item[...]` entries of a description block."""
    defs = []
    for m in re.finditer(r"\\item\s*\[", block):
        depth, i = 1, m.end()
        while i < len(block) and depth:
            depth += {"[": 1, "]": -1}.get(block[i], 0)
            i += 1
        head = block[m.end():i - 1]
        rest = block[i:]
        nxt = re.search(r"\\item\b|\\end\{description\}", rest)
        description = (rest[:nxt.start()] if nxt else rest).strip()
        pieces = re.findall(r"(?<!\\)\$(.+?)(?<!\\)\$", head) or [head]
        atoms: List[Atom] = []
        for piece in pieces:
            first = extract_atoms(piece)
            if first:
                atoms.append(_defined_atom(first))
        defs.append(Definition(atoms, head, description))
    return defs


def _defined_atom(atoms: List[Atom]) -> Atom:
    """The atom an entry defines: the first one (index letters inside its subscript are not defined by it)."""
    return atoms[0]


def description_words(description: str) -> int:
    """Words of at least three letters outside math and commands: 'time (s)' has one, 'x' or '(m)' has none."""
    plain = re.sub(r"\$[^$]*\$", " ", description)
    plain = re.sub(r"\\[A-Za-z]+\*?(\{[^{}]*\})?", " ", plain)
    return len(re.findall(r"[A-Za-z]{3,}", plain))


def resolve(atoms: List[Atom], defs: List[Definition]) -> Tuple[List[Atom], List[int]]:
    """Coverage of `atoms` by `defs`: (the atoms no usable definition covers, indices of the definitions that cover something).

    A labelled symbol needs its own entry. A symbol with an index (r_i) is covered by an entry with that very index or by a
    generic entry (r); in the generic case the index letters need entries too."""
    usable = [(i, a) for i, d in enumerate(defs) if d.description and PLACEHOLDER not in d.description
              and description_words(d.description) >= MIN_DESCRIPTION_WORDS for a in d.atoms]
    missing: List[Atom] = []
    used: List[int] = []
    queue = list(atoms)
    seen: Set[Atom] = set()
    while queue:
        atom = queue.pop(0)
        if atom in seen:
            continue
        seen.add(atom)
        if atom.label:
            hits = [i for i, g in usable if g.base == atom.base and g.label == atom.label]
        elif atom.index:
            hits = [i for i, g in usable if g.base == atom.base and not g.label and g.index == atom.index]
            if not hits:
                hits = [i for i, g in usable if g.base == atom.base and not g.label and not g.index]
                if hits:
                    queue.extend(extract_atoms(atom.index))
        else:
            hits = [i for i, g in usable if g.base == atom.base and not g.label and not g.index]
        if hits:
            used.extend(i for i in hits if i not in used)
        else:
            missing.append(atom)
    return missing, sorted(used)


def undefined_in(atoms: List[Atom], defs: List[Definition]) -> List[Atom]:
    return resolve(atoms, defs)[0]


def check_tex(tex: str, max_group: int = DEFAULT_MAX_GROUP) -> Dict[str, object]:
    """Check a LaTeX document. Returns {"equations": n, "problems": [...], "ok": bool}."""
    clean = _strip_comments(tex)
    equations = display_equations(clean)
    problems: List[Dict[str, object]] = []
    group: List[Equation] = []

    def close(blocks_defs: Optional[List[Definition]], limit: int) -> None:
        nonlocal group
        if not group:
            return
        needed: List[Atom] = []
        for eq in group:
            for a in eq.atoms:
                if a not in needed:
                    needed.append(a)
        first = group[0]
        if blocks_defs is None:
            problems.append({"line": first.line, "kind": "no-where-block",
                             "detail": f"{len(group)} display equation(s) without a following description block that explains "
                                       f"their symbols ({', '.join(a.key for a in needed[:8])}{' ...' if len(needed) > 8 else ''})"})
        else:
            if len(group) > max_group:
                problems.append({"line": first.line, "kind": "group-too-long",
                                 "detail": f"{len(group)} consecutive display equations share one where-block (limit {max_group})"})
            for atom in undefined_in(needed, blocks_defs):
                problems.append({"line": first.line, "kind": "undefined-symbol", "detail": atom.key})
            for d in blocks_defs:
                if PLACEHOLDER in d.description:
                    problems.append({"line": first.line, "kind": "placeholder", "detail": d.text})
                elif d.description and description_words(d.description) < MIN_DESCRIPTION_WORDS:
                    problems.append({"line": first.line, "kind": "empty-definition", "detail": d.text})
        group = []

    for index, eq in enumerate(equations):
        group.append(eq)
        following = equations[index + 1].start if index + 1 < len(equations) else len(clean)
        window = clean[eq.end:following]
        stop = _SECTION.search(window)
        if stop:
            window = window[:stop.start()]
        block = _DESCRIPTION.search(window)
        if block:
            close(parse_definitions(block.group(0)), max_group)
        elif stop or index + 1 == len(equations):
            close(None, max_group)
    figures = check_figures(clean)
    problems.extend(figures["problems"])
    return {"equations": len(equations), "figures": figures["figures"], "problems": problems,
            "ok": bool(equations or figures["figures"]) and not problems}


_FIGURE = re.compile(r"\\begin\{(figure\*?)\}(.*?)\\end\{\1\}", re.S)


def check_figures(clean_tex: str) -> Dict[str, object]:
    """Every figure needs a caption, a label that the text refers to, and (when its drawing carries math labels) a
    description block that explains each labelled symbol, placed inside the figure or right after it."""
    problems: List[Dict[str, object]] = []
    count = 0
    for m in _FIGURE.finditer(clean_tex):
        count += 1
        body, line = m.group(2), clean_tex.count("\n", 0, m.start()) + 1
        caption = re.search(r"\\caption\s*(?:\[[^\]]*\])?\s*\{", body)
        if not caption or description_words(_group(body, caption.end() - 1)[0]) < 3:
            problems.append({"line": line, "kind": "figure-no-caption", "detail": "a figure needs a caption that says what it shows"})
        label = re.search(r"\\label\{([^}]+)\}", body)
        if not label:
            problems.append({"line": line, "kind": "figure-no-label", "detail": "a figure needs a \\label so the text can refer to it"})
        elif not re.search(r"\\(?:auto|c|C)?ref\{" + re.escape(label.group(1)) + r"\}", clean_tex[:m.start()] + clean_tex[m.end():]):
            problems.append({"line": line, "kind": "figure-unreferenced", "detail": f"no \\ref{{{label.group(1)}}} in the text"})
        drawing = re.search(r"\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}", body, re.S)
        if drawing:
            needed = required_symbols(*re.findall(r"(?<!\\)\$(.+?)(?<!\\)\$", drawing.group(0)))
            if needed:
                tail = clean_tex[m.end():]
                stop = re.search(r"\\begin\{(?:figure|equation|align)|" + _SECTION.pattern, tail)
                window = body[drawing.end():] + (tail[:stop.start()] if stop else tail)
                block = _DESCRIPTION.search(window)
                defs = parse_definitions(block.group(0)) if block else []
                for atom in undefined_in(needed, defs):
                    problems.append({"line": line, "kind": "figure-undefined-symbol", "detail": atom.key})
    return {"figures": count, "problems": problems}


def required_symbols(*maths: str) -> List[Atom]:
    """The union of the symbols of several pieces of math (for generators that build a where-block)."""
    out: List[Atom] = []
    for m in maths:
        for a in extract_atoms(m):
            if a not in out:
                out.append(a)
    return out
