"""Tests for the theoryExtractor analysis scripts and CLI.

Run (from the plugin root):  python3 -B -m unittest discover -s tests -v

Reference values and their sources:
- Dimensionless groups: standard dimensional analysis (Buckingham 1914). Reynolds number
  Re = rho v L / mu; pendulum Pi = g t^2 / L; Kepler Pi = G M t^2 / r^3.
- Finite-difference truncation errors: Taylor expansion. Central second difference
  (f(x+h) - 2f(x) + f(x-h)) / h^2 = f'' + h^2/12 f'''' + ...; central first difference
  (f(x+h) - f(x-h)) / 2h = f' + h^2/6 f''' + ...
- CODATA 2018 G = 6.67430e-11 m^3 kg^-1 s^-2; exact c = 299792458 m/s.
"""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import buckingham_pi  # noqa: E402
import constant_matcher  # noqa: E402
import symplectic_decompiler  # noqa: E402
from stencil_analyzer import decompile_code_stencil_expression  # noqa: E402


def groups(*variables):
    return [g["plain_formula"] for g in buckingham_pi.analyze_dimensions(list(variables))["pi_groups"]]


class BuckinghamPiTests(unittest.TestCase):
    def test_reynolds_number(self):
        self.assertEqual(groups("rho", "v", "L", "mu"), ["rho * v * L / (mu)"])

    def test_pendulum(self):
        self.assertEqual(groups("g", "L", "t"), ["g * t^2 / (L)"])

    def test_kepler_third_law(self):
        self.assertEqual(groups("G", "M", "r", "t"), ["G * M * t^2 / (r^3)"])

    def test_group_count_is_variables_minus_rank(self):
        res = buckingham_pi.analyze_dimensions(["rho", "v", "L", "mu"])
        self.assertEqual(res["dimensional_rank"], 3)
        self.assertEqual(res["num_pi_groups"], res["n_variables"] - res["dimensional_rank"])

    def test_exponent_vectors_are_dimensionless(self):
        names = ["rho", "v", "L", "mu", "g"]
        res = buckingham_pi.analyze_dimensions(names)
        dims = [buckingham_pi.lookup_dimension(n) for n in names]
        for grp in res["pi_groups"]:
            for axis in range(5):                       # M, L, T, Theta, I
                self.assertEqual(sum(e * d[axis] for e, d in zip(grp["exponents"], dims)), 0)

    def test_temperature_symbol_is_not_time(self):
        # 'T' is temperature in this table (time is 't'): {g, L, T} has no dimensionless group
        self.assertEqual(buckingham_pi.analyze_dimensions(["g", "L", "T"])["num_pi_groups"], 0)


class StencilTests(unittest.TestCase):
    def test_central_second_difference(self):
        res = decompile_code_stencil_expression("lap = (u[i+1] - 2.0*u[i] + u[i-1]) / (dx*dx)")
        self.assertEqual(res["target_derivative_order"], 2)
        self.assertEqual(res["truncation_order"], 2)
        self.assertAlmostEqual(res["leading_error_coefficient"], 1.0 / 12.0, places=12)

    def test_central_first_difference(self):
        res = decompile_code_stencil_expression("du = (u[i+1] - u[i-1]) / (2.0*dx)")
        self.assertEqual(res["target_derivative_order"], 1)
        self.assertEqual(res["truncation_order"], 2)
        self.assertAlmostEqual(res["leading_error_coefficient"], 1.0 / 6.0, places=12)


class ConstantTests(unittest.TestCase):
    def test_newtonian_constant(self):
        match = constant_matcher.find_constant_matches(6.6743e-11)[0]
        self.assertEqual(match["symbol"], "G")
        self.assertTrue(match["exact_match"])

    def test_speed_of_light_with_rounding(self):
        match = constant_matcher.find_constant_matches(2.998e8)[0]
        self.assertEqual(match["symbol"], "c")
        self.assertAlmostEqual(match["relative_error"], abs(2.998e8 - 299792458.0) / 299792458.0, delta=2e-6)

    def test_unrelated_number_has_no_match(self):
        self.assertEqual(constant_matcher.find_constant_matches(0.123456), [])


class IntegratorTests(unittest.TestCase):
    def test_leapfrog_is_symplectic(self):
        code = "def step(x, v, dt):\n    v = v + 0.5*dt*a(x)\n    x = x + dt*v\n    v = v + 0.5*dt*a(x)\n    return x, v\n"
        res = symplectic_decompiler.analyze_code_for_integrator(code)["matched"]
        self.assertTrue(res["is_symplectic"])
        self.assertEqual(res["order"], 2)

    def test_rk4_is_not_symplectic(self):
        code = ("def rk4(y, t, h):\n    k1 = f(t, y)\n    k2 = f(t + h/2, y + h/2*k1)\n"
                "    k3 = f(t + h/2, y + h/2*k2)\n    k4 = f(t + h, y + h*k3)\n    return y + h/6*(k1 + 2*k2 + 2*k3 + k4)\n")
        res = symplectic_decompiler.analyze_code_for_integrator(code)["matched"]
        self.assertFalse(res["is_symplectic"])
        self.assertEqual(res["order"], 4)


class CliTests(unittest.TestCase):
    CLI = str(SCRIPTS / "reverse_theory_cli.py")

    def run_cli(self, *args, cwd=None):
        return subprocess.run([sys.executable, "-B", self.CLI, *args], capture_output=True, text=True, cwd=cwd)

    def test_self_test_passes(self):
        res = self.run_cli("--self-test")
        self.assertEqual(res.returncode, 0, res.stderr[-500:])

    def test_self_test_passes_without_a_latex_toolchain(self):
        import os
        env = {"PATH": os.path.dirname(sys.executable)}            # no pdflatex on PATH
        res = subprocess.run([sys.executable, "-B", self.CLI, "--self-test"], capture_output=True, text=True, env=env)
        self.assertEqual(res.returncode, 0, res.stderr[-500:])

    def test_report_for_shipped_example(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "report.md"
            res = self.run_cli(str(ROOT / "examples" / "legacy_astronomy_code.py"), "--out", str(out))
            self.assertEqual(res.returncode, 0, res.stderr)
            text = out.read_text()
            self.assertIn("\\", text)                   # contains LaTeX
            self.assertGreater(len(text.splitlines()), 20)

    def test_documented_flags_exist(self):
        """Every --flag shown next to a script in rules/skills/agents/README exists in that script's --help."""
        docs = [ROOT / "rules" / "directives.md", ROOT / "README.md"]
        docs += list((ROOT / "skills").glob("*/SKILL.md")) + list((ROOT / "agents").glob("*.md"))
        help_cache = {}
        for doc in docs:
            for line in doc.read_text().splitlines():
                for script in set(re.findall(r"scripts/(\w+)\.py", line)):
                    src = (SCRIPTS / f"{script}.py").read_text()
                    if "argparse" not in src:
                        continue
                    if script not in help_cache:
                        res = subprocess.run([sys.executable, "-B", str(SCRIPTS / f"{script}.py"), "--help"],
                                             capture_output=True, text=True, timeout=60)
                        help_cache[script] = set(re.findall(r"--[a-z][a-z0-9-]*", res.stdout))
                    for flag in re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*", line.split(f"{script}.py", 1)[-1]):
                        self.assertIn(flag, help_cache[script], f"{doc.name}: {script}.py {flag}")


class PortabilityTests(unittest.TestCase):
    """The scripts must keep working on Python 3.10 (the oldest CI version)."""

    def test_no_backslash_inside_fstring_expressions(self):
        # A backslash inside the {...} of an f-string is a SyntaxError before Python 3.12.
        import ast
        for path in sorted(SCRIPTS.glob("*.py")):
            src = path.read_text()
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.FormattedValue):
                    segment = ast.get_source_segment(src, node.value) or ""
                    self.assertNotIn("\\", segment, f"{path.name}:{node.lineno}: {segment!r}")


if __name__ == "__main__":
    unittest.main()
