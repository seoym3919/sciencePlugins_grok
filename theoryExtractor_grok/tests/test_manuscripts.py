"""The manuscript generators write only equations whose symbols are explained, and say so when they cannot.

Run (from the plugin root):  python3 -B -m unittest discover -s tests -v

What is checked: the single-file generator and the codebase scanner produce documents that pass check_equation_symbols and
compile; a glossary gap becomes a visible placeholder, a failing check and exit status 1 (exit 0 with --draft); the
Buckingham-Pi formulas read as named symbols. No numerical reference values are involved.
"""

import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import codebase_theory_scanner  # noqa: E402
import latex_symbols as ls  # noqa: E402
import manuscript_generator  # noqa: E402
import symbol_glossary as sg  # noqa: E402

ORBIT_C = """
#include <math.h>
void step_orbit(double* pos, double* vel, double mass, double softening, double dt) {
    double G = 6.67430e-11;
    double r2 = pos[0]*pos[0] + pos[1]*pos[1] + pos[2]*pos[2] + softening*softening;
    double r = sqrt(r2);
    double inv_r3 = 1.0 / (r * r * r);
    vel[0] -= dt * G * mass * pos[0] * inv_r3;
}
double kepler(double mean_anomaly, double eccentricity) { double E = mean_anomaly; return E - eccentricity * sin(E); }
"""
HEAT_PY = """
def step_heat(u, dx, dt, alpha=1.48e-5):
    lap = (u[2:] - 2*u[1:-1] + u[:-2]) / (dx**2)
    adv = (u[2:] - u[:-2]) / (2*dx)
    return u[1:-1] + dt * alpha * lap

def reynolds(rho, v, L, mu):
    return rho * v * L / mu
"""


class SingleFile(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.source = self.dir / "orbit_sim.c"
        self.source.write_text(ORBIT_C)

    def tearDown(self):
        self._tmp.cleanup()

    def tex(self):
        return manuscript_generator.generate_latex_manuscript_content(str(self.source))[0]

    def test_the_manuscript_passes_the_symbol_check(self):
        report = ls.check_tex(self.tex())
        self.assertTrue(report["ok"], report["problems"])
        self.assertGreaterEqual(report["equations"], 5)
        self.assertGreaterEqual(report["figures"], 1)

    def test_equations_come_with_where_blocks_and_geometry_is_drawn(self):
        tex = self.tex()
        self.assertIn("\\usepackage{tikz}", tex)
        self.assertIn("Keplerian Two-Body Orbital Problem \\& Kepler's Equation", tex)     # an ampersand must be escaped
        self.assertIn("\\ref{fig:kepler_two_body}", tex)
        self.assertIn("\\label{fig:kepler_two_body}", tex)
        self.assertNotIn(ls.PLACEHOLDER, tex)

    @unittest.skipUnless(shutil.which("pdflatex"), "pdflatex not installed")
    def test_the_manuscript_compiles(self):
        out = self.dir / "paper.tex"
        out.write_text(self.tex())
        self.assertTrue(manuscript_generator.compile_manuscript(out))
        self.assertGreater((self.dir / "paper.pdf").stat().st_size, 5000)

    def run_main(self, *extra):
        argv = ["manuscript_generator.py", str(self.source), "--out", str(self.dir / "o.tex"), *extra]
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            try:
                manuscript_generator.main()
                return 0, out.getvalue()
            except SystemExit as exc:
                return exc.code, out.getvalue()

    def test_exit_status_is_zero_when_every_symbol_is_explained(self):
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("Equation-symbol check: PASS", out)

    def test_a_glossary_gap_is_shown_and_fails_unless_draft(self):
        gapped = {k: v for k, v in sg.GLOSSARY.items() if k != "gravitational_nbody_plummer"}
        with mock.patch.object(sg, "GLOSSARY", gapped):
            code, out = self.run_main()
            self.assertEqual(code, 1)
            self.assertIn("Equation-symbol check: FAIL", out)
            self.assertIn("placeholder", out)
            self.assertIn(ls.PLACEHOLDER, (self.dir / "o.tex").read_text())
            code, out = self.run_main("--draft")
            self.assertEqual(code, 0)
            self.assertIn("FAIL", out)                                 # the draft is still reported as failing


class Codebase(unittest.TestCase):
    def test_the_codebase_manuscript_passes_the_symbol_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "orbit_sim.c").write_text(ORBIT_C)
            (root / "diffusion.py").write_text(HEAT_PY)
            scanner = codebase_theory_scanner.CodebaseTheoryScanner(root)
            scanner.scan()
            tex, _ = scanner.generate_latex_manuscript()
        report = ls.check_tex(tex)
        self.assertTrue(report["ok"], report["problems"])
        self.assertGreaterEqual(report["equations"], 8)
        self.assertIn("Symbols of the table:", tex)                    # stencil table and Pi table are explained too
        self.assertNotIn(ls.PLACEHOLDER, tex)


class Command(unittest.TestCase):
    def test_reverse_theory_cli_reports_the_check_and_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "orbit_sim.c").write_text(ORBIT_C)
            done = subprocess.run([sys.executable, "-B", str(SCRIPTS / "reverse_theory_cli.py"), tmp, "--manuscript"],
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn("Equation-symbol check: PASS", done.stdout)
            self.assertTrue((Path(tmp) / "CODEBASE_THEORY_MANUSCRIPT.tex").exists())


if __name__ == "__main__":
    unittest.main()
