---
name: check-equation-symbols
description: Check that every symbol of every display equation in a LaTeX file is explained next to the equation, and that figures are captioned, referenced and described. Use before saying a theory manuscript, derivation or specification is finished.
argument-hint: "FILE.tex [FILE.tex ...]"
---

`<plugin-root>` is the absolute path of this plugin: two directories above this file, the directory that contains `skills/` and `scripts/`. Grok does not export that path to ordinary shell commands. `$GROK_PLUGIN_ROOT` is set only for this plugin's hooks.

# /theoryextractor:check-equation-symbols

A manuscript that shows an equation without saying what its letters mean is not finished. This check is a script, not a judgement: it reads the LaTeX and fails if any symbol of any display equation has no explanation.

## The rule

Every display equation (`equation`, `align`, `gather`, `multline`, `eqnarray`, `\[ \]`, `$$ $$`) is followed by a `description` block, the "where" block, that explains each symbol the equation uses:

```latex
\begin{equation}
  E = m c^2
\end{equation}
where
\begin{description}
  \item[$E$] rest energy of the body (J)
  \item[$m$] mass of the body (kg)
  \item[$c$] speed of light in vacuum (m\,s$^{-1}$)
\end{description}
```

- Each entry says what the quantity is and gives its SI unit, or says "dimensionless".
- A Latin or Greek letter, a decorated letter (`\mathbf{r}`, `\hat{u}`, `\mathcal{F}`), an operator symbol (`\nabla`, `\partial`, `\hbar`, `\infty`) and a named quantity (`\text{NDVI}`, `\operatorname{Span}`) are symbols. Digits, `\frac`, `\sqrt`, `\sum`, `\int`, `\sin`, `\exp`, `\ln` and the relation signs are not.
- A subscript that labels a quantity is part of the symbol: `T_{11}` and `T_{12}` each need an entry. A subscript that is an index (`\mathbf{r}_i`) is covered by an entry for `\mathbf{r}_i` or for `\mathbf{r}`; the index letters (`i`, `j`) then need an entry of their own.
- One where-block may follow a short run of display equations (at most 5 by default) that have none of their own; it must explain the union of their symbols.
- A figure needs a caption that says what it shows, a `\label` that the text refers to with `\ref`, and a description of each symbol its drawing labels.
- Inline math in prose is not inspected.

## Usage

```bash
python3 "<plugin-root>/scripts/check_equation_symbols.py" paper.tex [--max-group N] [--json]
```

Exit status: 0 every equation and figure passes; 1 a problem (an undefined symbol, a missing where-block, a placeholder, a figure without caption or reference); 2 nothing was checked (unreadable file, no display equation or figure). Say that a document's symbols are explained only for exit status 0, and quote the number of equations and figures checked. `--self-test` checks the checker on built-in documents; it does not check your document.

The manuscript generators (`manuscript_generator.py`, `reverse_theory_cli.py --manuscript`) run this check on what they write and exit with status 1 when it fails; `--draft` accepts a draft that still has gaps.

## When an entry cannot be written

Never invent a meaning. The generators take meanings from `scripts/symbol_glossary.py`; a symbol with no entry there is written as an explicit `UNDEFINED` placeholder, which fails the check. To resolve it, establish the meaning from the code (a comment, a docstring, a variable name that the code uses consistently) or from the cited literature, say which in the entry, and add the entry. If the meaning is a guess, write the guess as a guess ("probably the central density, inferred from the variable name `rho_c`, not confirmed") and tell the user. Do not paper over a gap with a vague word to make the check pass.

## Figures for geometry

Where an equation names angles, positions, directions, coordinate systems, a domain or a grid, draw them. `scripts/geometry_figures.py` provides TikZ figures drawn from the exact relations for Kepler's equation, the softened N-body force, the Lane--Emden profile, the Fresnel interface, the radiative-transfer slab, the Earth's horizon seen from a satellite, the BRDF angles, the ABCD ray transfer and finite-difference stencils. For other geometry write TikZ in the same pattern: compute coordinates from the stated relation, label every quantity the equation uses, say in the caption which numbers the drawing uses and that it is illustrative, refer to it from the text, and compile and look at it.
