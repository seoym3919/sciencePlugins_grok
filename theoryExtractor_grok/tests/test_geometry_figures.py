"""Tests for geometry_figures.py: the figures draw the stated geometric relations, and every figure explains its symbols.

Run (from the plugin root):  python3 -B -m unittest discover -s tests -v

Independent references (derived by hand, not copied from the code under test):
- Kepler: tan(nu/2) = sqrt((1+e)/(1-e)) tan(E/2) and r = a (1 - e cos E) (Murray & Dermott, Solar System Dynamics, ch. 2);
  tolerance 1e-12 (both sides are closed-form double-precision expressions).
- Snell: n1 sin(theta_i) = n2 sin(theta_t); critical angle for n1 > n2 (Born & Wolf, Principles of Optics, ch. 1).
- Horizon: sin(theta) = R / (R + h); for h = R the angle is exactly 30 degrees (right triangle with hypotenuse 2R, side R).
- Lane-Emden, n = 1: theta = sin(xi)/xi solves (1/xi^2) d/dxi (xi^2 dtheta/dxi) = -theta with first zero pi (Chandrasekhar 1939);
  checked with a central second difference of step 1e-4 (truncation ~1e-8 relative), tolerance 1e-5.
"""

import math
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import geometry_figures as gf  # noqa: E402
import latex_symbols as ls  # noqa: E402

PREAMBLE = ("\\documentclass[11pt]{article}\n\\usepackage[margin=1in]{geometry}\n\\usepackage{amsmath,amssymb,tikz}\n"
            "\\usetikzlibrary{arrows.meta,calc}\n\\begin{document}\n")


def page(figure, label):
    return PREAMBLE + f"See Figure~\\ref{{fig:{label}}}.\n" + figure + "\n\\end{document}\n"


class Relations(unittest.TestCase):
    def test_kepler_geometry_satisfies_the_anomaly_relations(self):
        for e in (0.0, 0.3, 0.6, 0.9):
            for deg in (10.0, 60.0, 120.0, 170.0):
                with self.subTest(e=e, E=deg):
                    g = gf.kepler_geometry(e, deg)
                    half_nu = math.atan(math.sqrt((1 + e) / (1 - e)) * math.tan(g["E"] / 2))
                    self.assertAlmostEqual(g["nu"], 2 * half_nu, delta=1e-12)
                    self.assertAlmostEqual(g["r"], g["r_formula"], delta=1e-12)
                    self.assertAlmostEqual(g["focus_x"], g["a"] * e, delta=1e-15)

    def test_kepler_periapsis_and_apoapsis(self):
        g = gf.kepler_geometry(0.6, 0.0)
        self.assertAlmostEqual(g["nu"], 0.0, delta=1e-15)
        self.assertAlmostEqual(g["r"], g["a"] * (1 - 0.6), delta=1e-12)
        g = gf.kepler_geometry(0.6, 180.0)
        self.assertAlmostEqual(abs(g["nu"]), math.pi, delta=1e-12)
        self.assertAlmostEqual(g["r"], g["a"] * (1 + 0.6), delta=1e-12)

    def test_snell_and_total_internal_reflection(self):
        for n1, n2, ti in ((1.0, 1.5, 50.0), (1.0, 1.33, 30.0), (1.5, 1.0, 30.0)):
            tt = gf.snell_angle_deg(ti, n1, n2)
            self.assertAlmostEqual(n1 * math.sin(math.radians(ti)), n2 * math.sin(math.radians(tt)), delta=1e-12)
        self.assertIsNone(gf.snell_angle_deg(50.0, 1.5, 1.0))            # beyond the critical angle asin(1/1.5) = 41.8 deg

    def test_fresnel_caption_states_the_computed_transmission_angle(self):
        text = gf.fresnel_figure(50.0, 1.0, 1.5)
        stated = float(re.search(r"gives \$\\theta_t = ([0-9.]+)\^\\circ", text).group(1))
        self.assertAlmostEqual(stated, math.degrees(math.asin(math.sin(math.radians(50.0)) / 1.5)), delta=1e-4)

    def test_horizon_angle_for_altitude_equal_to_radius_is_thirty_degrees(self):
        self.assertAlmostEqual(math.degrees(gf.horizon_angle(1.0, 1.0)), 30.0, delta=1e-12)
        self.assertIn("= 30^\\circ", gf.earthshine_figure(1.0, 1.0))

    def test_the_lane_emden_curve_is_the_exact_n1_solution(self):
        theta = lambda x: math.sin(x) / x
        h = 1e-4
        slope = lambda x: (theta(x + h) - theta(x - h)) / (2 * h)
        flux = lambda x: x * x * slope(x)                              # xi^2 dtheta/dxi
        for xi in (0.5, 1.0, 2.0, 3.0):
            lhs = (flux(xi + h) - flux(xi - h)) / (2 * h) / xi ** 2    # (1/xi^2) d/dxi (xi^2 dtheta/dxi)
            self.assertAlmostEqual(lhs, -theta(xi), delta=1e-5)
        self.assertAlmostEqual(theta(math.pi), 0.0, delta=1e-15)
        self.assertIn("sin(\\x r)/\\x", gf.lane_emden_figure())
        self.assertIn("3.14159", gf.lane_emden_figure())

    def test_stencil_figure_draws_the_tabulated_weights_at_their_offsets(self):
        text = gf.stencil_figure("central", {-1: 1.0, 0: -2.0, 1: 1.0}, 2, "st")
        self.assertEqual(len(re.findall(r"\\fill\[blue\]", text)), 3)
        for offset, weight in ((-1, "1"), (0, "-2"), (1, "1")):
            self.assertIn(f"\\fill[blue] ({offset},0)", text)
            self.assertRegex(text, rf"at \({offset},0\) \{{\${re.escape(weight)}\$\}}")
        for k in (-2, -1, 0, 1, 2):                                    # grid ticks one point beyond the stencil on each side
            self.assertIn(f"({k},-0.08)", text)

    def test_numbers_are_formatted_without_exponents_or_trailing_zeros(self):
        self.assertEqual((gf.n(1.5), gf.n(2.0), gf.n(-0.0), gf.n(0.12345678)), ("1.5", "2", "0", "0.1235"))


class Figures(unittest.TestCase):
    def test_every_figure_has_caption_label_reference_and_symbol_descriptions(self):
        for eq_id in gf.FIGURES:
            with self.subTest(figure=eq_id):
                report = ls.check_tex(page(gf.figure_for(eq_id), eq_id))
                self.assertEqual(report["figures"], 1)
                self.assertEqual(report["problems"], [])

    def test_a_missing_symbol_description_is_caught(self):
        figure = gf.figure_for("kepler_two_body")
        broken = re.sub(r"  \\item\[\$\\nu\$\][^\n]*\n", "", figure)
        self.assertNotEqual(broken, figure)
        report = ls.check_tex(page(broken, "kepler_two_body"))
        self.assertEqual([p["detail"] for p in report["problems"]], ["\\nu"])

    def test_equations_without_a_geometric_picture_have_no_figure(self):
        self.assertIsNone(gf.figure_for("heat_diffusion"))

    @unittest.skipUnless(shutil.which("pdflatex"), "pdflatex not installed")
    def test_every_figure_compiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            for eq_id in list(gf.FIGURES) + ["stencil"]:
                figure = gf.stencil_figure("central", {-1: 1.0, 0: -2.0, 1: 1.0}, 2, "stencil") if eq_id == "stencil" else gf.figure_for(eq_id)
                label = "stencil" if eq_id == "stencil" else eq_id
                (Path(tmp) / f"{label}.tex").write_text(page(figure, label))
                done = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"{label}.tex"], cwd=tmp,
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, f"{label}: {done.stdout[-600:]}")


if __name__ == "__main__":
    unittest.main()
