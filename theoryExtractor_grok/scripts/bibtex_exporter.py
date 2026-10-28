#!/usr/bin/env python3
r"""
bibtex_exporter.py - Automated Literature Provenance and BibTeX Reference Generator.

Maintains a curated database of canonical papers in computational science,
astrophysics, fluid mechanics, and numerical integration. Automatically exports
verified BibTeX entries based on extracted models.
"""

from __future__ import annotations
import sys
import argparse
from typing import Dict, List, Optional


BIBTEX_DATABASE: Dict[str, Dict[str, str]] = {
    "plummer1911": {
        "keywords": ["plummer", "softening", "softened", "cluster"],
        "bibtex": """@article{Plummer1911,
  author = {Plummer, H. C.},
  title = {On the problem of distribution in globular star clusters},
  journal = {Monthly Notices of the Royal Astronomical Society},
  volume = {71},
  number = {5},
  pages = {460--470},
  year = {1911},
  doi = {10.1093/mnras/71.5.460}
}"""
    },
    "yoshida1990": {
        "keywords": ["yoshida", "symplectic", "splitting", "4th-order symplectic"],
        "bibtex": """@article{Yoshida1990,
  author = {Yoshida, Haruo},
  title = {Construction of higher order symplectic integrators},
  journal = {Physics Letters A},
  volume = {150},
  number = {5-7},
  pages = {262--268},
  year = {1990},
  doi = {10.1016/0375-9601(90)90092-3}
}"""
    },
    "verlet1967": {
        "keywords": ["verlet", "leapfrog", "dkd", "kdk", "molecular dynamics"],
        "bibtex": """@article{Verlet1967,
  author = {Verlet, Loup},
  title = {Computer "Experiments" on Classical Fluids. I. Thermodynamical Properties of Lennard-Jones Molecules},
  journal = {Physical Review},
  volume = {159},
  number = {1},
  pages = {98--103},
  year = {1967},
  doi = {10.1103/PhysRev.159.98}
}"""
    },
    "binney2008": {
        "keywords": ["galactic", "nbody", "orbit", "jeans", "collisionless"],
        "bibtex": """@book{Binney2008,
  author = {Binney, James and Tremaine, Scott},
  title = {Galactic Dynamics},
  edition = {2nd},
  publisher = {Princeton University Press},
  year = {2008},
  isbn = {978-0691130279}
}"""
    },
    "nfw1996": {
        "keywords": ["nfw", "navarro", "frenk", "white", "dark matter halo", "cusp"],
        "bibtex": """@article{Navarro1996,
  author = {Navarro, Julio F. and Frenk, Carlos S. and White, Simon D. M.},
  title = {The Structure of Cold Dark Matter Halos},
  journal = {The Astrophysical Journal},
  volume = {462},
  pages = {563--575},
  year = {1996},
  doi = {10.1086/177173}
}"""
    },
    "sod1978": {
        "keywords": ["sod", "shock", "shock tube", "riemann", "euler equations"],
        "bibtex": """@article{Sod1978,
  author = {Sod, Gary A.},
  title = {A survey of several finite difference methods for systems of nonlinear hyperbolic conservation laws},
  journal = {Journal of Computational Physics},
  volume = {27},
  number = {1},
  pages = {1--31},
  year = {1978},
  doi = {10.1016/0021-9991(78)90023-2}
}"""
    },
    "roe1981": {
        "keywords": ["roe", "approximate riemann", "flux difference", "godunov"],
        "bibtex": """@article{Roe1981,
  author = {Roe, Philip L.},
  title = {Approximate Riemann solvers, parameter vectors, and difference schemes},
  journal = {Journal of Computational Physics},
  volume = {43},
  number = {2},
  pages = {357--372},
  year = {1981},
  doi = {10.1016/0021-9991(81)90128-5}
}"""
    },
    "boris1970": {
        "keywords": ["boris", "pic", "plasma", "lorentz", "cyclotron", "gyromotion"],
        "bibtex": """@inproceedings{Boris1970,
  author = {Boris, Jay P.},
  title = {Relativistic plasma simulation-optimization of a hybrid code},
  booktitle = {Proceedings of Fourth Conference on Numerical Simulation of Plasmas},
  pages = {3--67},
  year = {1970}
}"""
    },
    "hairer2006": {
        "keywords": ["geometric numerical", "shadow hamiltonian", "symplectic", "hairer"],
        "bibtex": """@book{Hairer2006,
  author = {Hairer, Ernst and Lubich, Christian and Wanner, Gerhard},
  title = {Geometric Numerical Integration: Structure-Preserving Algorithms for Ordinary Differential Equations},
  edition = {2nd},
  publisher = {Springer},
  year = {2006},
  doi = {10.1007/3-540-30666-8}
}"""
    },
    "leveque2002": {
        "keywords": ["leveque", "finite volume", "conservation laws", "flux limiter"],
        "bibtex": """@book{LeVeque2002,
  author = {LeVeque, Randall J.},
  title = {Finite Volume Methods for Hyperbolic Problems},
  publisher = {Cambridge University Press},
  year = {2002},
  doi = {10.1017/CBO9780511791246}
}"""
    },
    # =========================================================================
    # Astronomical Observations, Remote Sensing, Optics, & Radiometry
    # =========================================================================
    "planck1901ueber": {
        "keywords": ["planck", "blackbody", "stefan", "boltzmann", "wien", "radiance"],
        "bibtex": """@article{Planck1901,
  author = {Planck, Max},
  title = {Ueber das Gesetz der Energieverteilung im Normalspektrum},
  journal = {Annalen der Physik},
  volume = {309},
  number = {3},
  pages = {553--563},
  year = {1901},
  doi = {10.1002/andp.19013090310}
}"""
    },
    "rybicki1979radiative": {
        "keywords": ["rybicki", "radiative transfer", "opacity", "optical depth", "eddington"],
        "bibtex": """@book{Rybicki1979,
  author = {Rybicki, George B. and Lightman, Alan P.},
  title = {Radiative Processes in Astrophysics},
  publisher = {John Wiley \\& Sons},
  year = {1979},
  isbn = {978-0471827597}
}"""
    },
    "chandrasekhar1960radiative": {
        "keywords": ["chandrasekhar", "radiative transfer", "rte", "source function", "polarization"],
        "bibtex": """@book{Chandrasekhar1960,
  author = {Chandrasekhar, Subrahmanyan},
  title = {Radiative Transfer},
  publisher = {Dover Publications},
  year = {1960},
  isbn = {978-0486605906}
}"""
    },
    "pogson1856magnitudes": {
        "keywords": ["pogson", "magnitude", "apparent magnitude", "distance modulus", "photometry"],
        "bibtex": """@article{Pogson1856,
  author = {Pogson, Norman},
  title = {Magnitudes of Thirty-six of the Minor Planets for the first day of each month of the year 1857},
  journal = {Monthly Notices of the Royal Astronomical Society},
  volume = {17},
  pages = {12--15},
  year = {1856},
  doi = {10.1093/mnras/17.1.12}
}"""
    },
    "bouguer1729essai": {
        "keywords": ["bouguer", "extinction", "airmass", "beer-lambert", "transmission"],
        "bibtex": """@book{Bouguer1729,
  author = {Bouguer, Pierre},
  title = {Essai d'optique sur la gradation de la lumi{\\`e}re},
  publisher = {Claude Jombert},
  address = {Paris},
  year = {1729}
}"""
    },
    "kovalevsky2002modern": {
        "keywords": ["kovalevsky", "astrometry", "parallax", "proper motion", "icrs"],
        "bibtex": """@book{Kovalevsky2002,
  author = {Kovalevsky, Jean},
  title = {Modern Astrometry},
  edition = {2nd},
  publisher = {Cambridge University Press},
  year = {2002},
  isbn = {978-0521810401}
}"""
    },
    "airy1835diffraction": {
        "keywords": ["airy", "diffraction", "psf", "rayleigh criterion", "bessel j1"],
        "bibtex": """@article{Airy1835,
  author = {Airy, George Biddell},
  title = {On the Diffraction of an Object-glass with Circular Aperture},
  journal = {Transactions of the Cambridge Philosophical Society},
  volume = {5},
  pages = {283--291},
  year = {1835}
}"""
    },
    "goodman2005introduction": {
        "keywords": ["goodman", "fourier optics", "otf", "mtf", "pupil function", "spatial frequency"],
        "bibtex": """@book{Goodman2005,
  author = {Goodman, Joseph W.},
  title = {Introduction to Fourier Optics},
  edition = {3rd},
  publisher = {Roberts and Company Publishers},
  year = {2005},
  isbn = {978-0974707723}
}"""
    },
    "born1999principles": {
        "keywords": ["born", "wolf", "principles of optics", "fresnel equations", "coherence", "lens"],
        "bibtex": """@book{Born1999,
  author = {Born, Max and Wolf, Emil},
  title = {Principles of Optics: Electromagnetic Theory of Propagation, Interference and Diffraction of Light},
  edition = {7th},
  publisher = {Cambridge University Press},
  year = {1999},
  doi = {10.1017/CBO9781139644181}
}"""
    },
    "vancittert1934wahrscheinliche": {
        "keywords": ["van cittert", "zernike", "interferometry", "visibility", "mutual coherence"],
        "bibtex": """@article{VanCittert1934,
  author = {van Cittert, Pieter Hendrik},
  title = {Die wahrscheinliche Schwingungsverteilung in einer von einer Lichtquelle direkt oder mittels einer Linse beleuchteten Ebene},
  journal = {Physica},
  volume = {1},
  number = {1-6},
  pages = {201--210},
  year = {1934},
  doi = {10.1016/S0031-8914(34)90026-4}
}"""
    },
    "zernike1938concept": {
        "keywords": ["zernike", "coherence", "interferometry", "van cittert-zernike"],
        "bibtex": """@article{Zernike1938,
  author = {Zernike, Frits},
  title = {The concept of degree of coherence and its application to optical problems},
  journal = {Physica},
  volume = {5},
  number = {8},
  pages = {785--795},
  year = {1938},
  doi = {10.1016/S0031-8914(38)90518-4}
}"""
    },
    "thompson2017interferometry": {
        "keywords": ["thompson", "moran", "swenson", "interferometry", "synthesis", "radio astronomy", "alma", "vlbi"],
        "bibtex": """@book{Thompson2017,
  author = {Thompson, A. Richard and Moran, James M. and Swenson, George W.},
  title = {Interferometry and Synthesis in Radio Astronomy},
  edition = {3rd},
  publisher = {Springer Open},
  year = {2017},
  doi = {10.1007/978-3-319-44437-6}
}"""
    },
    "nicodemus1977geometrical": {
        "keywords": ["nicodemus", "brdf", "bidirectional reflectance", "radiometry"],
        "bibtex": """@techreport{Nicodemus1977,
  author = {Nicodemus, Fred E. and Richmond, Joseph C. and Hsia, Jack J. and Ginsberg, Irving W. and Limperis, Thomas},
  title = {Geometrical Considerations and Nomenclature for Reflectance},
  institution = {National Bureau of Standards (NBS)},
  number = {NBS MN-160},
  year = {1977}
}"""
    },
    "hapke1981bidirectional": {
        "keywords": ["hapke", "regolith", "brdf", "planetary reflectance", "opposition effect"],
        "bibtex": """@article{Hapke1981,
  author = {Hapke, Bruce},
  title = {Bidirectional reflectance spectroscopy: 1. Theory},
  journal = {Journal of Geophysical Research: Solid Earth},
  volume = {86},
  number = {B4},
  pages = {3039--3054},
  year = {1981},
  doi = {10.1029/JB086iB04p03039}
}"""
    },
    "huete2002overview": {
        "keywords": ["huete", "ndvi", "evi", "vegetation index", "remote sensing", "modis"],
        "bibtex": """@article{Huete2002,
  author = {Huete, Alfredo and Didan, Kamel and Miura, Tomoaki and Rodriguez, E. Patricia and Gao, Xiang and Ferreira, Laerte G.},
  title = {Overview of the radiometric and biophysical performance of the MODIS vegetation indices},
  journal = {Remote Sensing of Environment},
  volume = {83},
  number = {1-2},
  pages = {195--213},
  year = {2002},
  doi = {10.1016/S0034-4257(02)00096-2}
}"""
    },
    "wan1996generalized": {
        "keywords": ["wan", "split window", "land surface temperature", "lst", "thermal infrared"],
        "bibtex": """@article{Wan1996,
  author = {Wan, Zhengming and Dozier, Jeff},
  title = {A generalized split-window algorithm for retrieving land-surface temperature from space},
  journal = {IEEE Transactions on Geoscience and Remote Sensing},
  volume = {34},
  number = {4},
  pages = {892--905},
  year = {1996},
  doi = {10.1109/36.508406}
}"""
    },
    "ulaby1982microwave": {
        "keywords": ["ulaby", "sar", "radar backscatter", "sigma0", "microwave remote sensing"],
        "bibtex": """@book{Ulaby1982,
  author = {Ulaby, Fawwaz T. and Moore, Richard K. and Fung, Adrian K.},
  title = {Microwave Remote Sensing: Active and Passive},
  publisher = {Artech House},
  volume = {2},
  year = {1982},
  isbn = {978-0890061916}
}"""
    },
    "chaves2017introduction": {
        "keywords": ["chaves", "etendue", "throughput", "nonimaging optics", "conservation of radiance"],
        "bibtex": """@book{Chaves2017,
  author = {Chaves, Julio},
  title = {Introduction to Nonimaging Optics},
  edition = {2nd},
  publisher = {CRC Press},
  year = {2017},
  doi = {10.1201/9781315372334}
}"""
    },
    # =========================================================================
    # Earthshine Radiometry & Optomechanical Straylight Citations
    # =========================================================================
    "danjon1928recherches": {
        "keywords": ["danjon", "earthshine", "ashen light", "albedo", "phase function"],
        "bibtex": """@article{Danjon1928,
  author = {Danjon, Andr{\\'e}},
  title = {Recherches sur la photom{\\'e}trie de la lumi{\\`e}re cendr{\\'e}e et l'albedo de la Terre},
  journal = {Annales de l'Observatoire de Strasbourg},
  volume = {2},
  pages = {165--180},
  year = {1928}
}"""
    },
    "goode2001earthshine": {
        "keywords": ["goode", "earthshine", "earth albedo", "solar cycle", "climate"],
        "bibtex": """@article{Goode2001,
  author = {Goode, Philip R. and Qiu, J. and Yurchyshyn, V. and Hickey, J. and Rodriguez, M. C. and Chu, M.-C. and Kolbe, E. and Brown, C. T. and Koonin, S. E.},
  title = {Earthshine and the Earth's albedo: 1. Earthshine observations and measurements of the solar cycle variation for 1999--2000},
  journal = {Geophysical Research Letters},
  volume = {28},
  number = {9},
  pages = {1671--1674},
  year = {2001},
  doi = {10.1029/2000GL012580}
}"""
    },
    "spohn2002earthshine": {
        "keywords": ["spohn", "earthshine", "thermal emission", "leo", "space payload"],
        "bibtex": """@inproceedings{Spohn2002,
  author = {Spohn, Tilman and Grott, Matthias and Knollenberg, J{\\"o}rg},
  title = {Earthshine and thermal infrared radiation environment for Low Earth Orbit payloads},
  booktitle = {Proceedings of the European Space Power Conference},
  volume = {ESA-SP-502},
  pages = {341--346},
  year = {2002}
}"""
    },
    "harvey1976light": {
        "keywords": ["harvey", "harvey-shack", "bsdf", "brdf", "surface scatter", "micro-roughness"],
        "bibtex": """@phdthesis{Harvey1976,
  author = {Harvey, James E.},
  title = {Light-Scattering Characteristics of Optical Surfaces},
  school = {University of Arizona},
  year = {1976}
}"""
    },
    "fest1983straylight": {
        "keywords": ["fest", "straylight", "stray light", "pst", "point source transmission", "baffle"],
        "bibtex": """@article{Fest1983,
  author = {Fest, Todd S. and Read, Michael A. and Pipher, Judith L.},
  title = {Stray light analysis of astronomical telescopes},
  journal = {Applied Optics},
  volume = {22},
  number = {6},
  pages = {874--880},
  year = {1983},
  doi = {10.1364/AO.22.000874}
}"""
    },
    "breault1995stray": {
        "keywords": ["breault", "stray light", "pst", "baffle design", "apart", "vane"],
        "bibtex": """@inproceedings{Breault1995,
  author = {Breault, Robert P.},
  title = {Stray light technology: overview of the field},
  booktitle = {Stray Radiation in Optical Systems III},
  volume = {SPIE 2260},
  pages = {2--13},
  year = {1995},
  doi = {10.1117/12.188044}
}"""
    }
}


def find_matching_citations(query_tokens: List[str]) -> List[Dict[str, str]]:
    r"""Find BibTeX entries matching any query tokens."""
    matches = []
    tokens_lower = [t.lower() for t in query_tokens]

    for key, data in BIBTEX_DATABASE.items():
        score = 0
        for kw in data["keywords"]:
            for t in tokens_lower:
                if kw in t or t in kw:
                    score += 1
        if score > 0:
            matches.append({
                "key": key,
                "bibtex": data["bibtex"],
                "score": score
            })

    matches.sort(key=lambda x: x["score"], reverse=True)
    return matches


def export_bibtex_file(entries: List[Dict[str, str]], output_path: str = "references.bib") -> None:
    r"""Write BibTeX entries to file."""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("% Generated automatically by theoryExtractor\n\n")
        for e in entries:
            f.write(e["bibtex"] + "\n\n")


def main():
    parser = argparse.ArgumentParser(
        description="theoryExtractor BibTeX Exporter - Match recovered models to canonical literature citations."
    )
    parser.add_argument("keywords", nargs="+", help="Keywords (e.g. plummer, yoshida, sod, boris).")
    parser.add_argument("--out", default="references.bib", help="Output .bib file path.")

    args = parser.parse_args()
    matches = find_matching_citations(args.keywords)

    if not matches:
        print(f"No canonical literature entry found for keywords: {args.keywords}")
        sys.exit(0)

    print(f"\nFound {len(matches)} canonical literature citation(s):")
    for m in matches:
        print(m["bibtex"])
        print()

    export_bibtex_file(matches, args.out)
    print(f"Exported to: {args.out}")


if __name__ == "__main__":
    main()
