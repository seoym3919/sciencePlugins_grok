#!/usr/bin/env python3
r"""
geometry_figures.py - TikZ figures that explain the geometry behind an equation, drawn from exact geometric relations.

An equation such as Kepler's, Snell's or the horizon angle of a satellite is only understandable next to a picture of the
angles and lengths it names. This module draws those pictures for the equations of equation_deducer.py whose symbols are
geometric, and for the finite-difference stencils found in code. Each figure is returned as a ready LaTeX `figure`
environment with

  * the drawing (TikZ; every coordinate is computed here from the stated relation, not placed by hand);
  * a caption that says what is drawn and which numbers the drawing uses (drawn for illustration, not to scale for any
    particular system);
  * a label, which the manuscript must refer to with \ref;
  * a `description` block explaining every symbol written in the drawing (check_equation_symbols.py enforces this).

Relations used (all textbook, derived independently in tests/test_geometry_figures.py):
  Kepler      ellipse x = a cos E, y = b sin E about its centre, b = a sqrt(1 - e^2); focus at (a e, 0); the body at
              (a cos E, b sin E); true anomaly nu = atan2(y, x - a e) seen from the focus; r = a (1 - e cos E).
  Snell       n1 sin(theta_i) = n2 sin(theta_t); the reflected ray leaves at theta_i.
  Horizon     sin(theta_Earth) = R / (R + h) for a satellite at altitude h above a sphere of radius R.
  Lane-Emden  the n = 1 solution theta(xi) = sin(xi) / xi, whose first zero is xi_1 = pi.
"""

from __future__ import annotations

import math
from typing import Callable, Dict, List, Optional, Tuple

Entry = Tuple[List[str], str]

TIKZ_LIBRARIES = r"\usetikzlibrary{arrows.meta,calc}"


def n(x: float) -> str:
    """A compact, locale-independent number for TikZ."""
    text = f"{x:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def pt(x: float, y: float) -> str:
    return f"({n(x)},{n(y)})"


def arc(cx: float, cy: float, radius: float, start_deg: float, end_deg: float, style: str = "") -> str:
    """A circular arc about (cx, cy) from start to end angle, as a TikZ path with explicit start point."""
    sx, sy = cx + radius * math.cos(math.radians(start_deg)), cy + radius * math.sin(math.radians(start_deg))
    return f"\\draw[{style}] {pt(sx, sy)} arc[start angle={n(start_deg)}, end angle={n(end_deg)}, radius={n(radius)}];"


def _figure(label: str, drawing: List[str], caption: str, entries: List[Entry], scale: float = 1.0) -> str:
    items = []
    for heads, description in entries:
        head = ", ".join(f"${h}$" for h in heads)
        items.append(f"  \\item[{head}] {description}")
    lines = [r"\begin{figure}[htbp]", r"\centering", f"\\begin{{tikzpicture}}[scale={n(scale)}, >=Stealth, font=\\small]"]
    lines += ["  " + d for d in drawing]
    lines += [r"\end{tikzpicture}", f"\\caption{{{caption}}}", f"\\label{{fig:{label}}}",
              r"\par\smallskip\noindent\textit{Symbols in the figure:}", r"\begin{description}\small"]
    lines += items
    lines += [r"\end{description}", r"\end{figure}"]
    return "\n".join(lines)


# --------------------------------------------------------------------------------------------------------------
# Kepler ellipse
# --------------------------------------------------------------------------------------------------------------

def kepler_geometry(e: float = 0.6, ecc_anomaly_deg: float = 60.0, a: float = 3.0) -> Dict[str, float]:
    """The drawn quantities of the Kepler figure, computed from the relations in the module docstring."""
    b = a * math.sqrt(1.0 - e * e)
    big_e = math.radians(ecc_anomaly_deg)
    x, y = a * math.cos(big_e), b * math.sin(big_e)
    fx = a * e
    nu = math.atan2(y, x - fx)
    r = math.hypot(x - fx, y)
    return {"a": a, "b": b, "e": e, "E": big_e, "x": x, "y": y, "focus_x": fx, "nu": nu, "r": r,
            "r_formula": a * (1.0 - e * math.cos(big_e))}


def kepler_figure(e: float = 0.6, ecc_anomaly_deg: float = 60.0) -> str:
    g = kepler_geometry(e, ecc_anomaly_deg)
    a, b, fx = g["a"], g["b"], g["focus_x"]
    nu_deg, E_deg = math.degrees(g["nu"]), ecc_anomaly_deg
    qx, qy = a * math.cos(g["E"]), a * math.sin(g["E"])
    drawing = [
        f"\\draw[thick] (0,0) ellipse [x radius={n(a)}, y radius={n(b)}];",
        f"\\draw[dashed, gray] (0,0) circle [radius={n(a)}];",
        f"\\draw[gray] {pt(-a - 0.4, 0)} -- {pt(a + 0.6, 0)};",
        f"\\fill (0,0) circle (1.2pt) node[below left] {{centre}};",
        f"\\fill {pt(fx, 0)} circle (1.6pt) node[below right] {{focus}};",
        f"\\fill {pt(a, 0)} circle (1.2pt) node[below right] {{periapsis}};",
        f"\\fill[blue] {pt(g['x'], g['y'])} circle (2pt) node[above right] {{body}};",
        f"\\fill[gray] {pt(qx, qy)} circle (1.2pt);",
        f"\\draw[gray, dotted] {pt(qx, qy)} -- {pt(qx, 0)};",
        f"\\draw[blue, thick] {pt(fx, 0)} -- {pt(g['x'], g['y'])} node[midway, left] {{$r$}};",
        f"\\draw[gray] (0,0) -- {pt(qx, qy)};",
        f"\\draw[<->] {pt(0, -b - 0.45)} -- {pt(a, -b - 0.45)} node[midway, below] {{$a$}};",
        f"\\draw[<->] {pt(0, -0.55)} -- {pt(fx, -0.55)} node[midway, below] {{$a e$}};",
        arc(fx, 0, 0.8, 0, nu_deg, "blue"),
        f"\\node[blue] at {pt(fx + 0.55 * math.cos(math.radians(nu_deg / 2)) + 0.3, 0.55 * math.sin(math.radians(nu_deg / 2)) + 0.15)} {{$\\nu$}};",
        arc(0, 0, 0.9, 0, E_deg, "gray"),
        f"\\node[gray] at {pt(1.15 * math.cos(math.radians(E_deg / 2)), 1.15 * math.sin(math.radians(E_deg / 2)))} {{$E$}};",
    ]
    caption = (f"Geometry of Kepler's equation. The orbit is an ellipse with semi-major axis $a$ and eccentricity $e$, drawn for "
               f"$e = {n(e)}$; the dashed circle of radius $a$ is the auxiliary circle. The body (blue) is at distance $r$ "
               f"from the focus; the true anomaly $\\nu$ is measured at the focus from periapsis, and the eccentric anomaly $E$ "
               f"at the centre from periapsis to the point of the auxiliary circle above the body. The angles are drawn "
               f"for $E = {n(E_deg)}^\\circ$ as an illustration; the figure is not to scale for any particular orbit.")
    entries = [
        (["a"], "semi-major axis, half the longest diameter of the ellipse (m)"),
        (["e"], "eccentricity; $ae$ is the distance from the centre of the ellipse to the focus (dimensionless)"),
        (["r"], "distance of the body from the focus (m)"),
        (["\\nu"], "true anomaly, the angle at the focus from periapsis to the body (rad)"),
        (["E"], "eccentric anomaly, the angle at the centre from periapsis to the body's projection onto the auxiliary circle (rad)"),
    ]
    return _figure("kepler_two_body", drawing, caption, entries, scale=1.3)


# --------------------------------------------------------------------------------------------------------------
# Gravitational N-body separation
# --------------------------------------------------------------------------------------------------------------

def nbody_figure() -> str:
    ri, rj = (3.2, 2.2), (0.8, 3.0)
    mid = ((ri[0] + rj[0]) / 2, (ri[1] + rj[1]) / 2)
    # a_i points from particle i toward particle j: along -(r_i - r_j)
    dx, dy = rj[0] - ri[0], rj[1] - ri[1]
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    drawing = [
        "\\draw[->, gray] (0,0) -- (4.2,0);",
        "\\draw[->, gray] (0,0) -- (0,3.8);",
        "\\fill (0,0) circle (1.2pt) node[below left] {origin};",
        f"\\draw[->, thick] (0,0) -- {pt(*ri)} node[midway, below right] {{$\\mathbf{{r}}_i$}};",
        f"\\draw[->, thick] (0,0) -- {pt(*rj)} node[midway, above left] {{$\\mathbf{{r}}_j$}};",
        f"\\draw[dashed] {pt(*rj)} -- {pt(*ri)} node[midway, above, sloped] {{$\\mathbf{{r}}_i - \\mathbf{{r}}_j$}};",
        f"\\fill[blue] {pt(*ri)} circle (3pt) node[right=3pt] {{$i$}};",
        f"\\fill[red] {pt(*rj)} circle (3pt) node[above=3pt] {{$j$}};",
        f"\\draw[->, blue, very thick] {pt(*ri)} -- {pt(ri[0] + 1.0 * ux, ri[1] + 1.0 * uy)} node[below] {{$\\mathbf{{a}}_i$}};",
    ]
    caption = ("Geometry of the softened gravitational force. Particle $i$ (blue) is attracted by particle $j$ (red): its "
               "acceleration $\\mathbf{a}_i$ points along the line to $j$, that is along $-(\\mathbf{r}_i - \\mathbf{r}_j)$, "
               "and the separation vector $\\mathbf{r}_i - \\mathbf{r}_j$ (dashed) is the difference of the two position vectors "
               "measured from a common origin. Positions are illustrative.")
    entries = [
        (["\\mathbf{r}_i", "\\mathbf{r}_j"], "position vectors of particles $i$ and $j$ from the origin (m)"),
        (["\\mathbf{r}_i - \\mathbf{r}_j"], "separation vector from particle $j$ to particle $i$ (m)"),
        (["i", "j"], "labels of the attracted particle and of the particle that attracts it"),
        (["\\mathbf{a}_i"], "acceleration of particle $i$, directed toward particle $j$ (m\\,s$^{-2}$)"),
    ]
    return _figure("gravitational_nbody_plummer", drawing, caption, entries, scale=1.3)


# --------------------------------------------------------------------------------------------------------------
# Lane-Emden profile (n = 1) and star cross-section
# --------------------------------------------------------------------------------------------------------------

def lane_emden_figure() -> str:
    drawing = [
        "% left: cross-section of the star",
        "\\begin{scope}",
        "\\draw[thick, fill=yellow!20] (0,0) circle [radius=1.6];",
        "\\fill (0,0) circle (1.2pt) node[below left] {centre};",
        "\\draw[->] (0,0) -- (1.6,0) node[midway, below] {$\\xi_1$};",
        "\\draw[->, blue] (0,0) -- (0.6,1.0) node[midway, left] {$\\xi$};",
        "\\node at (0,-2.1) {surface};",
        "\\end{scope}",
        "% right: theta(xi) of the n = 1 polytrope, theta = sin(xi)/xi",
        "\\begin{scope}[xshift=4.6cm]",
        "\\draw[->] (0,0) -- (3.9,0) node[right] {$\\xi$};",
        "\\draw[->] (0,0) -- (0,2.2) node[above] {$\\theta$};",
        "\\draw[thick, blue, domain=0.02:3.14159, samples=60, smooth] plot (\\x, {1.8*sin(\\x r)/\\x});",
        "\\draw[dashed] (3.14159,0) -- (3.14159,-0.15) node[below] {$\\xi_1$};",
        "\\node[left] at (0,1.8) {1};",
        "\\end{scope}",
    ]
    caption = ("Geometry of the Lane--Emden equation. Left: a spherical polytrope, where the dimensionless radius $\\xi$ runs from "
               "the centre to the surface at $\\xi_1$. Right: the dimensionless density variable $\\theta(\\xi)$ for the polytropic "
               "index $n = 1$, whose exact solution is $\\theta = \\sin\\xi / \\xi$ with first zero $\\xi_1 = \\pi$; it falls from 1 at the "
               "centre to 0 at the surface. Other indices give other curves and other values of $\\xi_1$.")
    entries = [
        (["\\xi"], "dimensionless radius, the radius in units of the polytropic scale length (dimensionless)"),
        (["\\xi_1"], "value of $\\xi$ at the surface, the first zero of $\\theta$ (dimensionless)"),
        (["\\theta"], "dimensionless density variable, equal to 1 at the centre and 0 at the surface (dimensionless)"),
    ]
    return _figure("lane_emden_polytrope", drawing, caption, entries, scale=1.2)


# --------------------------------------------------------------------------------------------------------------
# Fresnel interface (Snell's law)
# --------------------------------------------------------------------------------------------------------------

def snell_angle_deg(theta_i_deg: float, n1: float, n2: float) -> Optional[float]:
    s = n1 * math.sin(math.radians(theta_i_deg)) / n2
    return None if abs(s) > 1.0 else math.degrees(math.asin(s))


def fresnel_figure(theta_i_deg: float = 50.0, n1: float = 1.0, n2: float = 1.5) -> str:
    theta_t = snell_angle_deg(theta_i_deg, n1, n2)
    assert theta_t is not None
    L = 2.3
    ti, tt = math.radians(theta_i_deg), math.radians(theta_t)
    drawing = [
        "\\fill[blue!6] (-3,0) rectangle (3,-2.6);",
        "\\draw[thick] (-3,0) -- (3,0);",
        "\\draw[dashed, gray] (0,-2.4) -- (0,2.4);",
        f"\\draw[->, thick, red] {pt(-L * math.sin(ti), L * math.cos(ti))} -- (0,0);",
        f"\\draw[->, thick, red!60!black] (0,0) -- {pt(L * math.sin(ti), L * math.cos(ti))};",
        f"\\draw[->, thick, blue] (0,0) -- {pt(L * math.sin(tt), -L * math.cos(tt))};",
        arc(0, 0, 0.9, 90, 90 + theta_i_deg, "red"),
        f"\\node[red] at {pt(-0.45, 1.25)} {{$\\theta_i$}};",
        arc(0, 0, 0.9, -90, -90 + theta_t, "blue"),
        f"\\node[blue] at {pt(0.45, -1.3)} {{$\\theta_t$}};",
        "\\node at (-2.4,1.8) {$n_1$};",
        "\\node at (-2.4,-1.8) {$n_2$};",
        "\\node[right] at (3,0) {interface};",
        "\\node[above] at (0,2.4) {normal};",
    ]
    caption = (f"Geometry of the Fresnel equations. A ray in medium $n_1$ meets the interface at the angle of incidence $\\theta_i$ "
               f"measured from the surface normal (dashed); part is reflected at the same angle (dark red) and part is transmitted "
               f"into medium $n_2$ at the angle $\\theta_t$ (blue), with $n_1 \\sin\\theta_i = n_2 \\sin\\theta_t$. Drawn for "
               f"$n_2 / n_1 = {n(n2 / n1)}$ and $\\theta_i = {n(theta_i_deg)}^\\circ$, which gives $\\theta_t = {n(theta_t)}^\\circ$.")
    entries = [
        (["n_1", "n_2"], "refractive indices of the incident medium (above the interface) and of the transmitting medium (below) (dimensionless)"),
        (["\\theta_i"], "angle of incidence, between the incident ray and the surface normal (rad)"),
        (["\\theta_t"], "angle of transmission, between the transmitted ray and the surface normal (rad)"),
    ]
    return _figure("fresnel_reflection_transmission", drawing, caption, entries, scale=1.2)


# --------------------------------------------------------------------------------------------------------------
# Radiative transfer slab
# --------------------------------------------------------------------------------------------------------------

def rte_figure(theta_deg: float = 40.0) -> str:
    th = math.radians(theta_deg)
    depth = 2.6
    x_end = depth * math.tan(th)
    drawing = [
        "\\fill[gray!12] (-1.4,0) rectangle (4.4,-2.6);",
        "\\draw[thick] (-1.4,0) -- (4.4,0) node[right] {$\\tau_\\nu = 0$};",
        "\\draw[thick] (-1.4,-2.6) -- (4.4,-2.6) node[right] {$\\tau_\\nu$};",
        f"\\draw[dashed, gray] {pt(0, -depth - 0.4)} -- {pt(0, 0.7)};",
        f"\\draw[very thick, orange!80!black] {pt(-0.6 * math.sin(th), -depth - 0.6 * math.cos(th))} -- {pt(0, -depth)};",
        f"\\draw[very thick, orange!80!black] {pt(0, -depth)} -- {pt(x_end, 0)};",
        f"\\draw[->, very thick, orange!80!black] {pt(x_end, 0)} -- {pt(x_end + 0.7 * math.sin(th), 0.7 * math.cos(th))};",
        f"\\node[right] at {pt(x_end / 2 + 0.1, -depth / 2)} {{$s$}};",
        arc(0, -depth, 0.8, 90 - theta_deg, 90, "black"),
        f"\\node at {pt(0.2, -depth + 1.05)} {{$\\theta$}};",
        f"\\node[above right] at {pt(x_end + 0.7 * math.sin(th), 0.7 * math.cos(th))} {{$I_\\nu$}};",
    ]
    caption = (f"Geometry of the radiative transfer equation in a plane-parallel slab. The ray (orange) travels toward the top surface "
               f"at the angle $\\theta$ from the upward slab normal (dashed); its path length is $s$. The optical depth $\\tau_\\nu$ is "
               f"measured along the normal from the top surface ($\\tau_\\nu = 0$) and so decreases along the ray: "
               f"$\\mathrm{{d}}\\tau_\\nu = -\\mu\\,\\alpha_\\nu\\,\\mathrm{{d}}s$ with $\\mu = \\cos\\theta$. Together with "
               f"$\\mathrm{{d}}I_\\nu/\\mathrm{{d}}s = -\\alpha_\\nu I_\\nu + j_\\nu$ this gives the second form of the equation, "
               f"$\\mu\\,\\mathrm{{d}}I_\\nu/\\mathrm{{d}}\\tau_\\nu = I_\\nu - S_\\nu$. Drawn for $\\theta = {n(theta_deg)}^\\circ$.")
    entries = [
        (["\\theta"], "angle between the ray and the upward slab normal (rad)"),
        (["s"], "path length along the ray (m)"),
        (["\\tau_\\nu"], "optical depth measured along the slab normal at frequency $\\nu$; zero at the top surface (dimensionless)"),
        (["I_\\nu"], "specific intensity carried by the ray (W\\,m$^{-2}$\\,Hz$^{-1}$\\,sr$^{-1}$)"),
        (["\\alpha_\\nu"], "extinction coefficient of the slab material (m$^{-1}$)"),
        (["j_\\nu"], "emission coefficient of the slab material (W\\,m$^{-3}$\\,Hz$^{-1}$\\,sr$^{-1}$)"),
        (["S_\\nu"], "source function, the emission coefficient divided by the extinction coefficient (W\\,m$^{-2}$\\,Hz$^{-1}$\\,sr$^{-1}$)"),
        (["\\mu"], "cosine of the angle between the ray and the upward slab normal (dimensionless)"),
        (["\\mathrm{d}"], "differential of the quantity that follows it"),
        (["\\nu"], "frequency of the radiation (Hz)"),
    ]
    return _figure("radiative_transfer_rte", drawing, caption, entries, scale=1.2)


# --------------------------------------------------------------------------------------------------------------
# Earth horizon seen from a satellite
# --------------------------------------------------------------------------------------------------------------

def horizon_angle(radius: float, altitude: float) -> float:
    return math.asin(radius / (radius + altitude))


def earthshine_figure(radius: float = 1.0, altitude: float = 1.0) -> str:
    big = radius + altitude
    scale = 2.2 / big
    R, D = radius * scale, big * scale
    theta = horizon_angle(radius, altitude)
    px, py = (R * R) / D, R * math.sqrt(1.0 - (R / D) ** 2)       # the tangent point's coordinates: R cos(beta), R sin(beta), cos(beta) = R / D
    drawing = [
        f"\\draw[thick, fill=blue!10] (0,0) circle [radius={n(R)}];",
        f"\\fill (0,0) circle (1.2pt) node[below] {{centre}};",
        f"\\fill[red] {pt(D, 0)} circle (2.5pt) node[above right] {{target}};",
        f"\\draw[dashed] (0,0) -- {pt(D, 0)};",
        f"\\draw[thick, orange!80!black] {pt(D, 0)} -- {pt(px, py)};",
        f"\\draw[thick, orange!80!black] {pt(D, 0)} -- {pt(px, -py)};",
        f"\\draw (0,0) -- {pt(px, py)};",
        f"\\draw[<->] {pt(0, -R - 0.35)} -- {pt(R, -R - 0.35)} node[midway, below] {{$R_\\oplus$}};",
        f"\\draw[<->] {pt(R, -0.45)} -- {pt(D, -0.45)} node[midway, below] {{$h$}};",
        arc(D, 0, 1.0, 180 - math.degrees(theta), 180, "orange!80!black"),
        f"\\draw[orange!80!black, thin] {pt(D - 1.0 * math.cos(theta / 2), 1.0 * math.sin(theta / 2))} -- {pt(D - 1.6, 1.25)};",
        f"\\node[orange!80!black, above] at {pt(D - 1.6, 1.25)} {{$\\theta_{{\\text{{Earth}}}}$}};",
    ]
    caption = (f"Geometry of the Earth's disc seen from a target at altitude $h$. The two tangent lines (orange) from the target to "
               f"the horizon enclose the half-angle $\\theta_{{\\text{{Earth}}}}$ about the nadir direction (dashed), and "
               f"$\\sin\\theta_{{\\text{{Earth}}}} = R_\\oplus / (R_\\oplus + h)$. Drawn for $h = R_\\oplus$, which gives "
               f"$\\theta_{{\\text{{Earth}}}} = {n(math.degrees(theta))}^\\circ$; the proportions are illustrative.")
    entries = [
        (["R_\\oplus"], "radius of the Earth (m)"),
        (["h"], "altitude of the target above the Earth's surface (m)"),
        (["\\theta_{\\text{Earth}}"], "angular semi-diameter of the Earth's disc seen from the target, between the nadir direction and the horizon (rad)"),
    ]
    return _figure("earthshine_radiance_flux", drawing, caption, entries, scale=1.5)


# --------------------------------------------------------------------------------------------------------------
# BRDF angles
# --------------------------------------------------------------------------------------------------------------

def _dir3(theta_deg: float, phi_deg: float, length: float = 1.0) -> Tuple[float, float, float]:
    t, p = math.radians(theta_deg), math.radians(phi_deg)
    return (length * math.sin(t) * math.cos(p), length * math.sin(t) * math.sin(p), length * math.cos(t))


def brdf_figure(theta_i: float = 50.0, phi_i: float = 250.0, theta_r: float = 45.0, phi_r: float = 70.0) -> str:
    def p3(v):
        return f"({n(v[0])},{n(v[1])},{n(v[2])})"

    def polyline(points, style):
        return f"\\draw[{style}] " + " -- ".join(p3(v) for v in points) + ";"

    def azimuth_arc(phi_deg, radius):
        return [(radius * math.cos(math.radians(phi_deg * k / 14)), radius * math.sin(math.radians(phi_deg * k / 14)), 0.0) for k in range(15)]

    def zenith_arc(theta_deg, phi_deg, radius):
        return [_dir3(theta_deg * k / 14, phi_deg, radius) for k in range(15)]

    orange, blue = "orange!80!black", "blue!70!black"
    inc, ref = _dir3(theta_i, phi_i, 2.4), _dir3(theta_r, phi_r, 2.4)
    flat_i, flat_r = (inc[0], inc[1], 0.0), (ref[0], ref[1], 0.0)
    mi, mr = _dir3(theta_i / 2, phi_i, 1.25), _dir3(theta_r / 2, phi_r, 1.25)
    drawing = [
        "\\begin{scope}[x={(-0.75cm,-0.5cm)}, y={(1cm,0cm)}, z={(0cm,1cm)}]",
        "\\fill[gray!15] (-2.8,-2.8,0) -- (2.8,-2.8,0) -- (2.8,2.8,0) -- (-2.8,2.8,0) -- cycle;",
        "\\draw[->, gray] (0,0,0) -- (3.1,0,0) node[below left] {$x$};",
        "\\draw[->, gray] (0,0,0) -- (0,3.1,0) node[right] {$y$};",
        "\\draw[->, thick] (0,0,0) -- (0,0,3.0) node[above] {normal};",
        f"\\draw[->, very thick, {orange}] {p3(inc)} -- (0,0,0);",
        f"\\draw[->, very thick, {blue}] (0,0,0) -- {p3(ref)};",
        f"\\draw[dotted, {orange}] (0,0,0) -- {p3(flat_i)} -- {p3(inc)};",
        f"\\draw[dotted, {blue}] (0,0,0) -- {p3(flat_r)} -- {p3(ref)};",
        polyline(zenith_arc(theta_i, phi_i, 1.5), orange),
        polyline(zenith_arc(theta_r, phi_r, 1.9), blue),
        polyline(azimuth_arc(phi_i, 1.1), orange),
        polyline(azimuth_arc(phi_r, 1.5), blue),
        f"\\node[{orange}] at {p3((mi[0], mi[1], mi[2] + 0.5))} {{$\\theta_i$}};",
        f"\\node[{blue}] at {p3((mr[0], mr[1], mr[2] + 0.6))} {{$\\theta_r$}};",
        f"\\node[{orange}] at {p3(_dir3(90, phi_i * 0.6, 1.5))} {{$\\phi_i$}};",
        f"\\node[{blue}] at {p3(_dir3(90, phi_r * 0.5, 2.0))} {{$\\phi_r$}};",
        "\\end{scope}",
    ]
    caption = ("Geometry of the bidirectional reflectance distribution function. The incident direction (orange) has zenith angle "
               "$\\theta_i$ from the surface normal and azimuth $\\phi_i$ from the $x$ axis in the surface plane; the reflected "
               "direction (blue) has zenith angle $\\theta_r$ and azimuth $\\phi_r$. Dotted lines are the projections of each "
               "direction onto the surface and the vertical lines above them. The angles are drawn for illustration only.")
    entries = [
        (["\\theta_i", "\\theta_r"], "zenith angles of the incident and of the reflected direction, measured from the surface normal (rad)"),
        (["\\phi_i", "\\phi_r"], "azimuth angles of the incident and of the reflected direction, measured in the surface plane from the $x$ axis (rad)"),
        (["x", "y"], "axes in the surface plane (dimensionless directions)"),
    ]
    return _figure("brdf_hapke_ross_li", drawing, caption, entries, scale=1.4)


# --------------------------------------------------------------------------------------------------------------
# Paraxial ray through an optical system
# --------------------------------------------------------------------------------------------------------------

def paraxial_figure(y1: float = 0.9, theta1_deg: float = 14.0, y2: float = 0.5, theta2_deg: float = -16.0) -> str:
    x1, x2, gap = 0.0, 5.4, 1.4
    t1, t2 = math.tan(math.radians(theta1_deg)), math.tan(math.radians(theta2_deg))
    lead, trail = 1.8, 1.8
    orange = "orange!80!black"
    drawing = [
        f"\\draw[->, gray] {pt(x1 - lead - 0.3, 0)} -- {pt(x2 + trail + 0.5, 0)} node[right] {{axis}};",
        f"\\draw[dashed] {pt(x1, -1.7)} -- {pt(x1, 1.9)} node[above] {{plane 1}};",
        f"\\draw[dashed] {pt(x2, -1.7)} -- {pt(x2, 1.9)} node[above] {{plane 2}};",
        f"\\draw[thick, fill=blue!8] {pt(x1 + gap, -1.3)} rectangle {pt(x2 - gap, 1.3)} node[midway] {{system}};",
        f"\\draw[very thick, {orange}] {pt(x1 - lead, y1 - lead * t1)} -- {pt(x1 + gap, y1 + gap * t1)};",
        f"\\draw[->, very thick, {orange}] {pt(x2 - gap, y2 - gap * t2)} -- {pt(x2 + trail, y2 + trail * t2)};",
        f"\\draw[<->] {pt(x1 - 0.3, 0)} -- {pt(x1 - 0.3, y1)} node[midway, left] {{$y_1$}};",
        f"\\draw[<->] {pt(x2 - 0.3, 0)} -- {pt(x2 - 0.3, y2 - 0.3 * t2)} node[midway, left] {{$y_2$}};",
        f"\\draw[gray] {pt(x1, y1)} -- {pt(x1 + gap, y1)};",
        arc(x1, y1, 0.7, 0, theta1_deg, "black"),
        f"\\node at {pt(x1 + 1.0, y1 + 0.3)} {{$\\theta_1$}};",
        f"\\draw[gray] {pt(x2, y2)} -- {pt(x2 + gap, y2)};",
        arc(x2, y2, 0.7, 0, theta2_deg, "black"),
        f"\\node at {pt(x2 + 1.0, y2 - 0.32)} {{$\\theta_2$}};",
    ]
    caption = ("Geometry of the ray transfer (ABCD) matrix. A paraxial ray enters the optical system at plane 1 at height $y_1$ above "
               "the optical axis with slope $\\theta_1$, and leaves at plane 2 at height $y_2$ with slope $\\theta_2$; slopes are "
               "measured from the direction of the axis (positive upward) and heights are positive above it. The matrix maps the "
               "height and slope at plane 1 to those at plane 2. "
               f"Drawn for $\\theta_1 = {n(theta1_deg)}^\\circ$ and $\\theta_2 = {n(theta2_deg)}^\\circ$ as an illustration.")
    entries = [
        (["y_1", "y_2"], "height of the ray above the optical axis at plane 1 and plane 2 (m)"),
        (["\\theta_1", "\\theta_2"], "slope of the ray relative to the optical axis at plane 1 and plane 2 (rad)"),
    ]
    return _figure("paraxial_abcd_ray_transfer", drawing, caption, entries, scale=1.2)


FIGURES: Dict[str, Callable[[], str]] = {
    "kepler_two_body": kepler_figure,
    "gravitational_nbody_plummer": nbody_figure,
    "lane_emden_polytrope": lane_emden_figure,
    "fresnel_reflection_transmission": fresnel_figure,
    "radiative_transfer_rte": rte_figure,
    "earthshine_radiance_flux": earthshine_figure,
    "brdf_hapke_ross_li": brdf_figure,
    "paraxial_abcd_ray_transfer": paraxial_figure,
}


def figure_for(eq_id: str) -> Optional[str]:
    """A figure for the equation's geometry, or None when the equation has no geometric picture here."""
    maker = FIGURES.get(eq_id)
    return maker() if maker else None


# --------------------------------------------------------------------------------------------------------------
# Finite-difference stencil on a grid
# --------------------------------------------------------------------------------------------------------------

def stencil_figure(name: str, weights: Dict[int, float], order: int, label: str) -> str:
    """The stencil's points on a uniform grid with their weights, from the canonical scheme's weight table."""
    offsets = sorted(weights)
    lo, hi = min(offsets) - 1, max(offsets) + 1
    drawing = [f"\\draw[gray] {pt(lo - 0.3, 0)} -- {pt(hi + 0.3, 0)};"]
    for k in range(lo, hi + 1):
        text = "i" if k == 0 else (f"i{k:+d}")
        drawing.append(f"\\draw[gray] {pt(k, -0.08)} -- {pt(k, 0.08)} node[below=4pt] {{$x_{{{text}}}$}};")
    for k in offsets:
        w = weights[k]
        drawing.append(f"\\fill[blue] {pt(k, 0)} circle (2.5pt);")
        drawing.append(f"\\node[above=5pt, blue] at {pt(k, 0)} {{${n(w)}$}};")
    caption = (f"Stencil of the scheme ``{name}'' on a uniform grid with spacing $h$. The filled points are the grid points the "
               f"scheme reads when it approximates the derivative at $x_i$; the number above each point is the weight with which "
               f"its value is multiplied before the sum is divided by the power of $h$ that matches the derivative order. "
               f"The weights come from the scheme's table and the scheme has truncation order $O(h^{{{order}}})$.")
    entries = [
        (["x"], "grid coordinate; $x_{i+k}$ is the grid point $k$ spacings from $x_i$"),
        (["i"], "index of the grid point at which the derivative is approximated (dimensionless integer)"),
        (["h"], "uniform grid spacing"),
        (["O"], "order symbol: the leading error shrinks like the power of $h$ written inside"),
    ]
    return _figure(label, drawing, caption, entries, scale=1.5)
