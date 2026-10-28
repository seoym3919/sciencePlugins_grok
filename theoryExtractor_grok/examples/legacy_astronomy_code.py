# legacy_astronomy_code.py
# An unannotated, legacy astrophysics kernel with cryptic identifiers and magic numbers.

import math

def calc_grav(p1, p2, m2):
    # dx, dy, dz
    d0 = p1[0] - p2[0]
    d1 = p1[1] - p2[1]
    d2 = p1[2] - p2[2]
    # distance with softening length 500000.0 m
    r2 = d0*d0 + d1*d1 + d2*d2 + 500000.0*500000.0
    r = math.sqrt(r2)
    # 6.6743e-11 is gravitational constant G
    fac = (6.6743e-11 * m2) / (r * r2)
    return [-fac * d0, -fac * d1, -fac * d2]

def solve_orb(m_anom, ecc):
    # Solves an implicit transcendental relation
    e_val = m_anom
    for _ in range(100):
        # 1.0, math.sin, math.cos
        f = e_val - ecc * math.sin(e_val) - m_anom
        f_prime = 1.0 - ecc * math.cos(e_val)
        diff = f / f_prime
        e_val -= diff
        if abs(diff) < 1.0e-12:
            break
    return e_val

def compute_eos(d):
    # 1.6666667 is 5/3 adiabatic index
    # K = 1.0e4
    return 1.0e4 * (d ** 1.6666667)
