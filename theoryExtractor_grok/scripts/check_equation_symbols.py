#!/usr/bin/env python3
r"""
check_equation_symbols.py - fail unless every symbol of every display equation in a LaTeX file is explained.

    python3 check_equation_symbols.py paper.tex [more.tex ...] [--max-group N] [--json]

The rule (see latex_symbols.py for the exact definition of "symbol" and "explained"): each display equation is followed by a
`description` block whose \item[$symbol$] entries explain every symbol it uses, with a real explanation (not a placeholder),
and every figure has a caption, a label the text refers to, and a description of each symbol its drawing labels.

Exit status: 0 every equation and figure passes; 1 at least one problem (an undefined symbol, a missing where-block, a
placeholder, a figure without caption or reference); 2 nothing was checked (a file cannot be read or contains no display
equation or figure). Say a manuscript's symbols are explained only for exit status 0, and quote the number of equations.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import latex_symbols as ls


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check that every symbol of every display equation is explained.")
    parser.add_argument("files", nargs="*", help="LaTeX files to check")
    parser.add_argument("--max-group", type=int, default=ls.DEFAULT_MAX_GROUP,
                        help="most consecutive display equations that may share one where-block (default %(default)s)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--self-test", action="store_true", help="check the checker on built-in good and bad documents")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.files:
        parser.print_help()
        return 2
    status, results = 0, []
    for name in args.files:
        try:
            tex = Path(name).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"{name}: cannot read ({exc}); nothing checked", file=sys.stderr)
            status = max(status, 2)
            continue
        report = ls.check_tex(tex, args.max_group)
        report["file"] = name
        results.append(report)
        if not report["equations"] and not report["figures"]:
            status = max(status, 2)
        elif report["problems"]:
            status = max(status, 1)
    if args.json:
        print(json.dumps(results, indent=1))
    else:
        for r in results:
            verdict = "PASS" if r["ok"] else ("NOTHING CHECKED" if not r["equations"] and not r["figures"] else "FAIL")
            print(f"{r['file']}: {verdict} ({r['equations']} display equation(s), {r['figures']} figure(s), {len(r['problems'])} problem(s))")
            for p in r["problems"]:
                print(f"  line {p['line']}: {p['kind']}: {p['detail']}")
    return status


def self_test() -> int:
    good = r"""
\begin{equation} E = m c^2 \end{equation}
where
\begin{description}
  \item[$E$] rest energy of the body
  \item[$m$] mass of the body
  \item[$c$] speed of light in vacuum
\end{description}
"""
    bad = good.replace(r"\item[$c$] speed of light in vacuum", "")
    ok = ls.check_tex(good)
    ko = ls.check_tex(bad)
    assert ok["ok"] and ok["equations"] == 1, ok
    assert not ko["ok"] and ko["problems"][0]["detail"] == "c", ko
    print("check_equation_symbols self-test passed (this checks the checker, not your document)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
