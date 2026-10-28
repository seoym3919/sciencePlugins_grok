"""Tests for latex_symbols.py and check_equation_symbols.py: every symbol of every display equation must be explained.

Run (from the plugin root):  python3 -B -m unittest discover -s tests -v

No numerical reference values are involved: the expected symbol sets below are read off the LaTeX by hand.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import latex_symbols as ls  # noqa: E402


def keys(math):
    return [a.key for a in ls.extract_atoms(math)]


def doc(equation, items, env="equation"):
    body = "\n".join(f"  \\item[${s}$] {d}" for s, d in items)
    return f"\\begin{{{env}}}\n{equation}\n\\end{{{env}}}\nwhere\n\\begin{{description}}\n{body}\n\\end{{description}}\n"


class Extraction(unittest.TestCase):
    def test_letters_greek_and_decorations(self):
        self.assertEqual(keys(r"E = m c^2"), ["E", "m", "c"])
        self.assertEqual(keys(r"\mathbf{F} = -\nabla \Phi"), ["\\mathbf{F}", "\\nabla", "\\Phi"])
        self.assertEqual(keys(r"\hat{\mathbf{u}} \cdot \boldsymbol{\theta}"), ["\\hat{\\mathbf{u}}", "\\boldsymbol{\\theta}"])
        self.assertEqual(keys(r"i \hbar \partial_t \psi"), ["i", "\\hbar", "\\partial_{t}", "\\psi"])

    def test_structure_functions_and_numbers_are_not_symbols(self):
        self.assertEqual(keys(r"\frac{1}{2} \left( 3 + \sqrt{4} \right) \sin 2 \exp \ln \log \quad \implies \approx"), [])
        self.assertEqual(keys(r"\begin{pmatrix} 1 & 0 \\ 0 & 1 \end{pmatrix}"), [])

    def test_exponents_are_not_symbols_but_letters_in_them_are(self):
        self.assertEqual(keys(r"x^2 + x^{3/2} + x^{-1}"), ["x"])
        self.assertEqual(keys(r"\theta^n"), ["\\theta", "n"])
        self.assertEqual(keys(r"x^\mu"), ["x", "\\mu"])
        self.assertEqual(keys(r"\sigma^0"), ["\\sigma"])

    def test_label_subscripts_are_part_of_the_symbol(self):
        self.assertEqual(keys(r"T_{11} - T_{12}"), ["T_{11}", "T_{12}"])
        self.assertEqual(keys(r"\rho_{\text{NIR}}"), ["\\rho_{NIR}"])
        self.assertEqual(keys(r"E_0 + A_\oplus"), ["E_{0}", "A_{\\oplus}"])
        self.assertEqual(keys(r"\mathbf{M}_{\text{thin lens}}"), ["\\mathbf{M}_{thin lens}"])

    def test_plain_word_subscripts_are_labels_and_short_ones_are_indices(self):
        atoms = {a.base + (a.label or a.index): a for a in ls.extract_atoms(r"\rho_{NIR} + k_{ij} + T_{eff} + E_{SB}")}
        self.assertEqual(atoms["\\rhoNIR"].label, "NIR")
        self.assertEqual(atoms["Teff"].label, "eff")
        self.assertEqual(atoms["ESB"].label, "SB")
        self.assertEqual((atoms["kij"].label, atoms["kij"].index), ("", "ij"))

    def test_index_subscripts_are_a_family_member(self):
        atoms = ls.extract_atoms(r"\mathbf{r}_i - \mathbf{r}_j")
        self.assertEqual([(a.base, a.label, a.index) for a in atoms], [("\\mathbf{r}", "", "i"), ("\\mathbf{r}", "", "j")])

    def test_scripts_on_big_operators_are_read(self):
        self.assertEqual(keys(r"\sum_{j \ne i} f_j"), ["j", "i", "f_{j}"])
        self.assertEqual(keys(r"\int_0^\infty g(x)\,dx"), ["\\infty", "g", "x", "d"])

    def test_named_quantities_and_units(self):
        self.assertEqual(keys(r"\text{NDVI} = a"), ["\\text{NDVI}", "a"])
        self.assertEqual(keys(r"d_L / 10\text{ pc} \quad \text{or} \quad \text{const} \quad 1\text{ AU}"), ["d_{L}"])
        self.assertEqual(keys(r"\operatorname{Span} + \operatorname{sinc}"), ["\\operatorname{Span}", "\\operatorname{sinc}"])
        self.assertEqual(keys(r"\sin \operatorname{arcsin}"), [])

    def test_comments_are_ignored(self):
        self.assertEqual(keys("a % b + c"), ["a"])


class Rule(unittest.TestCase):
    def test_a_fully_explained_equation_passes(self):
        tex = doc("E = m c^2", [("E", "rest energy of the body"), ("m", "mass of the body"), ("c", "speed of light in vacuum")])
        result = ls.check_tex(tex)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["equations"], 1)

    def test_a_missing_symbol_fails_and_is_named(self):
        tex = doc("E = m c^2", [("E", "rest energy of the body"), ("m", "mass of the body")])
        result = ls.check_tex(tex)
        self.assertFalse(result["ok"])
        self.assertEqual([(p["kind"], p["detail"]) for p in result["problems"]], [("undefined-symbol", "c")])

    def test_no_where_block_fails(self):
        result = ls.check_tex("\\begin{equation} a = b \\end{equation}\n\\section{Next}\n")
        self.assertEqual([p["kind"] for p in result["problems"]], ["no-where-block"])

    def test_a_where_block_after_the_next_section_does_not_count(self):
        tex = "\\begin{equation} a = b \\end{equation}\n\\section{Next}\n" + doc("c = d", [("c", "the first thing"), ("d", "the second thing")])
        result = ls.check_tex(tex)
        self.assertIn("no-where-block", [p["kind"] for p in result["problems"]])

    def test_placeholder_and_empty_definitions_fail(self):
        tex = doc("a = b", [("a", "\\textbf{[UNDEFINED --- explain]}"), ("b", "x")])
        kinds = [p["kind"] for p in ls.check_tex(tex)["problems"]]
        self.assertIn("placeholder", kinds)
        self.assertIn("undefined-symbol", kinds)             # an unusable definition does not count as defining

    def test_a_one_word_symbol_is_not_an_explanation_and_a_placeholder_with_words_is_not_either(self):
        short = ls.check_tex(doc("a = b", [("a", "first thing"), ("b", "x")]))
        self.assertEqual(sorted((p["kind"], p["detail"]) for p in short["problems"]),
                         [("empty-definition", "$b$"), ("undefined-symbol", "b")])
        marked = ls.check_tex(doc("a = b", [("a", "first thing"), ("b", "UNDEFINED, still to be explained")]))
        self.assertEqual(sorted((p["kind"], p["detail"]) for p in marked["problems"]),
                         [("placeholder", "$b$"), ("undefined-symbol", "b")])

    def test_other_display_forms_are_checked(self):
        for opener, closer in (("\\[", "\\]"), ("$$", "$$")):
            tex = f"{opener} a = b {closer}\n"
            self.assertEqual(ls.check_tex(tex)["equations"], 1, opener)
            self.assertFalse(ls.check_tex(tex)["ok"])
        self.assertEqual(ls.check_tex("\\begin{align*} a &= b \\\\ c &= d \\end{align*}")["equations"], 1)
        self.assertEqual(ls.check_tex("inline $a = b$ only")["equations"], 0)

    def test_label_subscripts_need_their_own_entry(self):
        tex = doc("T_{11} - T_{12}", [("T_{11}", "brightness temperature in the 11 micron channel")])
        self.assertEqual([p["detail"] for p in ls.check_tex(tex)["problems"]], ["T_{12}"])

    def test_generic_entry_covers_indices_but_then_the_index_must_be_explained(self):
        eq = r"\mathbf{r}_i - \mathbf{r}_j"
        generic = doc(eq, [(r"\mathbf{r}", "position vector of a particle")])
        self.assertEqual(sorted(p["detail"] for p in ls.check_tex(generic)["problems"]), ["i", "j"])
        full = doc(eq, [(r"\mathbf{r}", "position vector of a particle"), ("i, j", "particle labels")])
        # the entry head `i, j` is one item with two symbols only when written as two math pieces
        full = full.replace("$i, j$", "$i$, $j$")
        self.assertTrue(ls.check_tex(full)["ok"], ls.check_tex(full))

    def test_an_exact_index_entry_needs_no_separate_index_symbol(self):
        tex = doc(r"\rho_c", [(r"\rho_c", "density at the centre of the star")])
        self.assertTrue(ls.check_tex(tex)["ok"])

    def test_a_bare_symbol_is_not_covered_by_a_labelled_entry(self):
        tex = doc(r"\rho + \rho_c", [(r"\rho_c", "density at the centre of the star")])
        self.assertEqual([p["detail"] for p in ls.check_tex(tex)["problems"]], ["\\rho"])

    def test_one_where_block_may_follow_a_short_run_of_equations(self):
        eqs = "\n".join(f"\\begin{{equation}} a_{n} = b \\end{{equation}}" for n in range(1, 4))
        body = "where\n\\begin{description}\n\\item[$a_1$] first thing\n\\item[$a_2$] second thing\n\\item[$a_3$] third thing\n\\item[$b$] common thing\n\\end{description}\n"
        self.assertTrue(ls.check_tex(eqs + "\n" + body)["ok"])
        self.assertIn("group-too-long", [p["kind"] for p in ls.check_tex(eqs + "\n" + body, max_group=2)["problems"]])


class Figures(unittest.TestCase):
    FIG = (r"See Figure~\ref{fig:a}." "\n"
           r"\begin{figure}" "\n" r"\begin{tikzpicture}\node at (0,0) {$\theta$};\end{tikzpicture}" "\n"
           r"\caption{The angle of the ray measured from the normal.}\label{fig:a}" "\n"
           r"%S" "\n" r"\end{figure}" "\n")

    def test_labelled_symbols_need_a_description(self):
        bad = ls.check_tex(self.FIG.replace("%S", ""))
        self.assertEqual([p["kind"] for p in bad["problems"]], ["figure-undefined-symbol"])
        good = ls.check_tex(self.FIG.replace("%S", "\\begin{description}\\item[$\\theta$] angle between the ray and the normal\\end{description}"))
        self.assertTrue(good["ok"], good)

    def test_caption_label_and_reference_are_required(self):
        described = "\\begin{description}\\item[$\\theta$] angle between the ray and the normal\\end{description}"
        no_ref = self.FIG.replace("%S", described).replace(r"See Figure~\ref{fig:a}.", "")
        self.assertEqual([p["kind"] for p in ls.check_tex(no_ref)["problems"]], ["figure-unreferenced"])
        no_caption = self.FIG.replace("%S", described).replace(r"\caption{The angle of the ray measured from the normal.}", "")
        self.assertIn("figure-no-caption", [p["kind"] for p in ls.check_tex(no_caption)["problems"]])


class Command(unittest.TestCase):
    def run_cli(self, tex, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "paper.tex"
            if tex is not None:
                path.write_text(tex)
            done = subprocess.run([sys.executable, "-B", str(SCRIPTS / "check_equation_symbols.py"), str(path), *extra],
                                  capture_output=True, text=True)
        return done.returncode, done.stdout

    def test_exit_statuses(self):
        good = doc("E = m c^2", [("E", "rest energy of the body"), ("m", "mass of the body"), ("c", "speed of light in vacuum")])
        self.assertEqual(self.run_cli(good)[0], 0)
        code, out = self.run_cli(good.replace("\n  \\item[$c$] speed of light in vacuum", ""))
        self.assertEqual(code, 1)
        self.assertIn("undefined-symbol: c", out)
        self.assertEqual(self.run_cli("no equations here")[0], 2)
        self.assertEqual(self.run_cli(None)[0], 2)

    def test_json_output_and_self_test(self):
        code, out = self.run_cli(doc("a = b", [("a", "first thing")]), "--json")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)[0]["problems"][0]["detail"], "b")
        done = subprocess.run([sys.executable, "-B", str(SCRIPTS / "check_equation_symbols.py"), "--self-test"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
