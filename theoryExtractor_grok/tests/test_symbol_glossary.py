"""Every equation the plugin can deduce comes with an explanation of every one of its symbols.

Run (from the plugin root):  python3 -B -m unittest discover -s tests -v

What is checked: for each of the equations in equation_deducer.CONTINUOUS_EQUATION_DATABASE, the equation, its conserved
quantities and its orbit form are written with a where-block that explains every symbol (check_equation_symbols rule), a
missing glossary entry shows up as an explicit placeholder that fails the check, and the symbols of the stencil and
Buckingham-Pi tables are explained too. The glossary texts themselves are hand-written definitions (units are SI, the unit of
each symbol is part of its entry); no numerical reference value is involved.
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import latex_symbols as ls  # noqa: E402
import manuscript_common as mc  # noqa: E402
import symbol_glossary as sg  # noqa: E402
from equation_deducer import CONTINUOUS_EQUATION_DATABASE as DB  # noqa: E402
from stencil_analyzer import decompile_code_stencil_expression  # noqa: E402
import buckingham_pi  # noqa: E402


def document(lines):
    return "\n".join(lines)


class Catalog(unittest.TestCase):
    def test_every_equation_has_a_complete_glossary(self):
        self.assertGreaterEqual(len(DB), 34)
        for eq in DB:
            with self.subTest(equation=eq["id"]):
                _, missing = mc.where_block(sg.equation_math(eq), sg.glossary_for(eq["id"]))
                self.assertEqual(missing, [], f"{eq['id']}: symbols without an explanation")

    def test_every_equation_passes_the_symbol_check_as_written_by_the_generators(self):
        for eq in DB:
            with self.subTest(equation=eq["id"]):
                lines, missing = mc.equation_lines(eq)
                report = ls.check_tex(document(lines))
                self.assertEqual(missing, [])
                self.assertTrue(report["ok"], report["problems"])
                self.assertGreaterEqual(report["equations"], 1)

    def test_the_glossary_has_no_entry_for_an_unknown_equation_and_no_empty_text(self):
        ids = {eq["id"] for eq in DB}
        self.assertEqual(set(sg.GLOSSARY) - ids, set())
        for eq_id, entries in sg.GLOSSARY.items():
            for heads, description in entries:
                with self.subTest(equation=eq_id, symbol=heads):
                    self.assertTrue(heads)
                    self.assertGreaterEqual(ls.description_words(description), 1)
                    self.assertNotIn(ls.PLACEHOLDER, description)

    def test_a_missing_entry_becomes_a_placeholder_that_fails_the_check(self):
        eq = next(e for e in DB if e["id"] == "kepler_two_body")
        trimmed = [entry for entry in sg.GLOSSARY["kepler_two_body"] if entry[0] != ["\\nu"]]
        with mock.patch.dict(sg.GLOSSARY, {"kepler_two_body": trimmed}):
            lines, missing = mc.equation_lines(eq)
        self.assertEqual(missing, ["\\nu"])
        report = ls.check_tex(document(lines))
        self.assertFalse(report["ok"])
        self.assertIn("placeholder", [p["kind"] for p in report["problems"]])

    def test_an_equation_without_any_glossary_has_every_symbol_marked(self):
        eq = dict(next(e for e in DB if e["id"] == "heat_diffusion"), id="not-in-the-glossary")
        _, missing = mc.equation_lines(eq)
        self.assertIn("T", missing)
        self.assertIn("\\alpha", missing)


class Invariants(unittest.TestCase):
    def test_invariant_strings_are_split_into_name_and_math(self):
        self.assertEqual(sg.split_invariant(r"Total Energy: E = m c^2")["math"], ["E = m c^2"])
        self.assertEqual(sg.split_invariant(r"Total Energy: E = m c^2")["name"], "Total Energy")
        inline = sg.split_invariant(r"Linear Momentum $\rho \mathbf{u}$")
        self.assertTrue(inline["inline"])
        self.assertEqual(inline["math"], [r"\rho \mathbf{u}"])

    def test_math_inside_the_name_is_read_as_math(self):
        parts = sg.split_invariant(r"Rayleigh-Jeans Asymptotic Limit (h\nu \ll k_B T): B_\nu \approx \frac{2 \nu^2 k_B T}{c^2}")
        self.assertEqual(parts["name_math"], [r"h\nu \ll k_B T"])
        self.assertEqual(parts["math"], [r"B_\nu \approx \frac{2 \nu^2 k_B T}{c^2}"])
        self.assertEqual(sg.split_invariant("Kinetic Energy (Inviscid): x = 1")["name_math"], [])

    def test_a_colon_inside_braces_does_not_split(self):
        self.assertEqual(sg.split_invariant(r"Name: \text{a: b}")["math"], [r"\text{a: b}"])

    def test_the_orbit_equation_of_kepler_is_part_of_its_math(self):
        eq = next(e for e in DB if e["id"] == "kepler_two_body")
        self.assertIn(eq["orbit_eq"], sg.equation_math(eq))


class Tables(unittest.TestCase):
    EXPRESSIONS = ["(u[i+1]-u[i-1])/(2*dx)", "(u[i+1]-2*u[i]+u[i-1])/(dx*dx)", "(u[i]-u[i-1])/dx", "(u[i+1]-u[i])/dx",
                   "(-u[i+2]+8*u[i+1]-8*u[i-1]+u[i-2])/(12*dx)", "(-u[i+2]+16*u[i+1]-30*u[i]+16*u[i-1]-u[i-2])/(12*dx*dx)"]

    def test_every_canonical_stencil_is_explained(self):
        rows = [decompile_code_stencil_expression(e) for e in self.EXPRESSIONS]
        self.assertTrue(all(rows))
        lines, missing = mc.stencil_extras(rows)
        self.assertEqual(missing, [])
        self.assertIn("Symbols of the table:", lines)
        self.assertTrue(any("\\begin{figure}" in line for line in lines))

    def test_pi_group_variables_are_explained_with_their_units(self):
        for names in (["rho", "v", "L", "mu"], ["G", "M", "r", "t"], ["g", "L", "t"]):
            with self.subTest(variables=names):
                data = buckingham_pi.analyze_dimensions(names)
                lines, missing = mc.pi_extras(data)
                self.assertEqual(missing, [])
        lines, _ = mc.pi_extras(buckingham_pi.analyze_dimensions(["rho", "v", "L", "mu"]))
        text = "\n".join(lines)
        self.assertIn("dynamic viscosity (Pa\\,s)", text)                # mu: STANDARD_DIMENSIONS gives Pa s
        self.assertIn("\\texttt{rho}", text)

    def test_identifiers_in_group_formulas_read_as_one_symbol(self):
        self.assertEqual(mc.formula_math(r"\frac{rho u^3}{mu g}"), r"\frac{\mathit{rho} u^3}{\mathit{mu} g}")
        self.assertEqual(ls.extract_atoms(mc.formula_math(r"\frac{rho u^3}{mu g}"))[0].base, "\\mathit{rho}")

    def test_units_are_set_in_latex(self):
        self.assertEqual(mc.units_tex("m s^-1"), r"m\,s$^{-1}$")
        self.assertEqual(mc.tex_text("A & B_c 5%"), r"A \& B\_c 5\%")


if __name__ == "__main__":
    unittest.main()
