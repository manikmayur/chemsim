"""Crystal chemistry simulator backend.

Cubic unit-cell geometry (SC/BCC/FCC + diamond), real metal lattice constants,
theoretical density from the lattice (ρ = Z·M / (a³·N_A)), radius-ratio rules
for ionic structures, and Bragg's law for X-ray diffraction.

Lattice parameters and ionic radii (Shannon) from standard crystallography
tables; densities computed here land within ~1% of measured values.
"""
from __future__ import annotations

import math

import numpy as np

NA = 6.02214076e23

STRUCTURES = {
    "sc": {
        "name": "Simple cubic (SC)", "Z": 1, "coordination": 6,
        "packingFraction": 0.5236, "relation": "a = 2r",
        "example": "α-polonium (the only simple-cubic metal)",
        "layers": "AAA stacking — atoms only at cube corners",
    },
    "bcc": {
        "name": "Body-centered cubic (BCC)", "Z": 2, "coordination": 8,
        "packingFraction": 0.6802, "relation": "√3·a = 4r",
        "example": "Fe(α), W, Cr, Na, K",
        "layers": "corner atoms + one in the body center",
    },
    "fcc": {
        "name": "Face-centered cubic (FCC / ccp)", "Z": 4, "coordination": 12,
        "packingFraction": 0.7405, "relation": "√2·a = 4r",
        "example": "Cu, Al, Au, Ag, Ni, Pb",
        "layers": "ABCABC close-packing — the densest possible sphere packing (Kepler)",
    },
    "diamond": {
        "name": "Diamond cubic", "Z": 8, "coordination": 4,
        "packingFraction": 0.3401, "relation": "√3·a = 8r",
        "example": "C (diamond), Si, Ge",
        "layers": "FCC lattice with half the tetrahedral holes filled — open but rigid",
    },
    "hcp": {
        "name": "Hexagonal close-packed (HCP)", "Z": 2, "coordination": 12,
        "packingFraction": 0.7405, "relation": "a = 2r (ideal c/a = 1.633)",
        "example": "Mg, Zn, Ti, Co, Zr, Cd, Be",
        "layers": "ABAB close-packing — as dense as FCC when c/a is ideal",
    },
}

# real metals: lattice constant a (pm), molar mass, structure, measured density
METALS = {
    "Cu": {"name": "Copper",    "a_pm": 361.5, "M": 63.546,  "structure": "fcc", "rho_lit": 8.96},
    "Al": {"name": "Aluminium", "a_pm": 404.9, "M": 26.982,  "structure": "fcc", "rho_lit": 2.70},
    "Au": {"name": "Gold",      "a_pm": 407.8, "M": 196.97,  "structure": "fcc", "rho_lit": 19.30},
    "Ag": {"name": "Silver",    "a_pm": 408.6, "M": 107.87,  "structure": "fcc", "rho_lit": 10.49},
    "Pb": {"name": "Lead",      "a_pm": 495.1, "M": 207.2,   "structure": "fcc", "rho_lit": 11.34},
    "Ni": {"name": "Nickel",    "a_pm": 352.4, "M": 58.693,  "structure": "fcc", "rho_lit": 8.90},
    "Pt": {"name": "Platinum",  "a_pm": 392.4, "M": 195.08,  "structure": "fcc", "rho_lit": 21.45},
    "Pd": {"name": "Palladium", "a_pm": 389.0, "M": 106.42,  "structure": "fcc", "rho_lit": 12.02},
    "Ca": {"name": "Calcium",   "a_pm": 558.8, "M": 40.078,  "structure": "fcc", "rho_lit": 1.55},
    "Sr": {"name": "Strontium", "a_pm": 608.4, "M": 87.62,   "structure": "fcc", "rho_lit": 2.64},
    "Rh": {"name": "Rhodium",   "a_pm": 380.3, "M": 102.91,  "structure": "fcc", "rho_lit": 12.41},
    "Ir": {"name": "Iridium",   "a_pm": 383.9, "M": 192.22,  "structure": "fcc", "rho_lit": 22.56},
    "Fe": {"name": "Iron (α)",  "a_pm": 286.7, "M": 55.845,  "structure": "bcc", "rho_lit": 7.87},
    "W":  {"name": "Tungsten",  "a_pm": 316.5, "M": 183.84,  "structure": "bcc", "rho_lit": 19.25},
    "Cr": {"name": "Chromium",  "a_pm": 288.5, "M": 51.996,  "structure": "bcc", "rho_lit": 7.19},
    "Na": {"name": "Sodium",    "a_pm": 429.1, "M": 22.990,  "structure": "bcc", "rho_lit": 0.97},
    "Mo": {"name": "Molybdenum","a_pm": 314.7, "M": 95.95,   "structure": "bcc", "rho_lit": 10.28},
    "Nb": {"name": "Niobium",   "a_pm": 330.0, "M": 92.906,  "structure": "bcc", "rho_lit": 8.57},
    "Ta": {"name": "Tantalum",  "a_pm": 330.3, "M": 180.95,  "structure": "bcc", "rho_lit": 16.65},
    "V":  {"name": "Vanadium",  "a_pm": 302.4, "M": 50.942,  "structure": "bcc", "rho_lit": 6.11},
    "Ba": {"name": "Barium",    "a_pm": 502.5, "M": 137.33,  "structure": "bcc", "rho_lit": 3.51},
    "K":  {"name": "Potassium", "a_pm": 532.8, "M": 39.098,  "structure": "bcc", "rho_lit": 0.86},
    "Li": {"name": "Lithium",   "a_pm": 351.0, "M": 6.94,    "structure": "bcc", "rho_lit": 0.53},
    "Si": {"name": "Silicon",   "a_pm": 543.1, "M": 28.085,  "structure": "diamond", "rho_lit": 2.33},
    "C":  {"name": "Diamond",   "a_pm": 356.7, "M": 12.011,  "structure": "diamond", "rho_lit": 3.51},
    "Ge": {"name": "Germanium", "a_pm": 565.7, "M": 72.63,   "structure": "diamond", "rho_lit": 5.32},
    "Sn": {"name": "Tin (grey, α)", "a_pm": 649.0, "M": 118.71, "structure": "diamond", "rho_lit": 5.77},
    "Po": {"name": "Polonium",  "a_pm": 335.9, "M": 209.0,   "structure": "sc",  "rho_lit": 9.20},
    # hexagonal close-packed metals (a, c at room temperature)
    "Mg": {"name": "Magnesium", "a_pm": 320.9, "c_pm": 521.0, "M": 24.305, "structure": "hcp", "rho_lit": 1.738},
    "Zn": {"name": "Zinc",      "a_pm": 266.5, "c_pm": 494.7, "M": 65.38,  "structure": "hcp", "rho_lit": 7.14},
    "Ti": {"name": "Titanium (α)", "a_pm": 295.1, "c_pm": 468.6, "M": 47.867, "structure": "hcp", "rho_lit": 4.506},
    "Co": {"name": "Cobalt (ε)", "a_pm": 250.7, "c_pm": 406.9, "M": 58.933, "structure": "hcp", "rho_lit": 8.90},
    "Zr": {"name": "Zirconium (α)", "a_pm": 323.2, "c_pm": 514.7, "M": 91.224, "structure": "hcp", "rho_lit": 6.52},
    "Cd": {"name": "Cadmium",   "a_pm": 297.9, "c_pm": 561.9, "M": 112.41, "structure": "hcp", "rho_lit": 8.65},
    "Be": {"name": "Beryllium", "a_pm": 228.6, "c_pm": 358.4, "M": 9.0122, "structure": "hcp", "rho_lit": 1.85},
}

# ionic / binary crystals: a (pm), Z formula units, measured density, Madelung
# constant (referred to the shortest cation–anion distance), Born exponent n
# (Pauling's average of ion-configuration values) and Born–Haber lattice energy.
COMPOUNDS = {
    "NaCl": {"name": "Sodium chloride (halite)", "type": "rocksalt", "a_pm": 564.0, "Zf": 4, "rho_lit": 2.165,
             "ions": ("Na+", "Cl-"), "z": (1, 1), "madelung": 1.74756, "n": 8.0, "U_exp": 787},
    "KCl":  {"name": "Potassium chloride (sylvite)", "type": "rocksalt", "a_pm": 629.2, "Zf": 4, "rho_lit": 1.984,
             "ions": ("K+", "Cl-"), "z": (1, 1), "madelung": 1.74756, "n": 9.0, "U_exp": 715},
    "LiF":  {"name": "Lithium fluoride", "type": "rocksalt", "a_pm": 402.7, "Zf": 4, "rho_lit": 2.635,
             "ions": ("Li+", "F-"), "z": (1, 1), "madelung": 1.74756, "n": 6.0, "U_exp": 1036},
    "MgO":  {"name": "Magnesium oxide (periclase)", "type": "rocksalt", "a_pm": 421.2, "Zf": 4, "rho_lit": 3.58,
             "ions": ("Mg2+", "O2-"), "z": (2, 2), "madelung": 1.74756, "n": 7.0, "U_exp": 3791},
    "CsCl": {"name": "Caesium chloride", "type": "cscl", "a_pm": 412.3, "Zf": 1, "rho_lit": 3.99,
             "ions": ("Cs+", "Cl-"), "z": (1, 1), "madelung": 1.76267, "n": 10.5, "U_exp": 659},
    "ZnS":  {"name": "Zinc sulfide (sphalerite)", "type": "zincblende", "a_pm": 541.0, "Zf": 4, "rho_lit": 4.09,
             "ions": ("Zn2+", "S2-"), "z": (2, 2), "madelung": 1.63806, "n": 9.0, "U_exp": None},
    "CaF2": {"name": "Calcium fluoride (fluorite)", "type": "fluorite", "a_pm": 546.3, "Zf": 4, "rho_lit": 3.18,
             "ions": ("Ca2+", "F-"), "z": (2, 1), "madelung": 2.51939, "n": 8.0, "U_exp": 2651},
    "SrTiO3": {"name": "Strontium titanate (perovskite)", "type": "perovskite", "a_pm": 390.5, "Zf": 1, "rho_lit": 5.12,
               "ions": ("Sr2+", "O2-"), "z": None, "madelung": None, "n": None, "U_exp": None},
}

COMPOUND_TYPES = {
    "rocksalt":   {"name": "Rock salt (B1, Fm3̄m)", "spaceGroup": "Fm3̄m (225)",
                   "desc": "two interpenetrating FCC lattices; each ion octahedral (CN 6)"},
    "cscl":       {"name": "Caesium chloride (B2, Pm3̄m)", "spaceGroup": "Pm3̄m (221)",
                   "desc": "simple-cubic anion lattice with the cation in the body centre (CN 8) — not BCC, the two sites differ"},
    "zincblende": {"name": "Zinc blende (B3, F4̄3m)", "spaceGroup": "F4̄3m (216)",
                   "desc": "FCC anions with cations in half the tetrahedral holes (CN 4) — the diamond structure with two species"},
    "fluorite":   {"name": "Fluorite (C1, Fm3̄m)", "spaceGroup": "Fm3̄m (225)",
                   "desc": "FCC cations; anions fill all tetrahedral holes (cation CN 8, anion CN 4)"},
    "perovskite": {"name": "Cubic perovskite (ABX₃, Pm3̄m)", "spaceGroup": "Pm3̄m (221)",
                   "desc": "B cation octahedrally coordinated by X; A cation in the 12-coordinate cuboctahedral site"},
}
METAL_SPACE_GROUPS = {"sc": "Pm3̄m (221)", "bcc": "Im3̄m (229)", "fcc": "Fm3̄m (225)",
                      "diamond": "Fd3̄m (227)", "hcp": "P6₃/mmc (194)"}

# experimental cohesive energies, eV/atom (Kittel, Table 3.1)
COHESIVE_eV = {
    "Cu": 3.49, "Al": 3.39, "Au": 3.81, "Ag": 2.95, "Pb": 2.03, "Ni": 4.44, "Pt": 5.84, "Pd": 3.89,
    "Ca": 1.84, "Sr": 1.72, "Rh": 5.75, "Ir": 6.94, "Fe": 4.28, "W": 8.90, "Cr": 4.10, "Na": 1.113,
    "Mo": 6.82, "Nb": 7.57, "Ta": 8.10, "V": 5.31, "Ba": 1.90, "K": 0.934, "Li": 1.63,
    "Si": 4.63, "C": 7.37, "Ge": 3.85, "Sn": 3.14, "Po": 1.50,
    "Mg": 1.51, "Zn": 1.35, "Ti": 4.85, "Co": 4.39, "Zr": 6.25, "Cd": 1.16, "Be": 3.32,
}

# Morse pair potentials V(r) = D[e^{-2α(r-r0)} - 2e^{-α(r-r0)}]; (α Å⁻¹, r0 Å, D eV)
MORSE = {
    "Pb": (1.1836, 3.733, 0.2348), "Ag": (1.3690, 3.115, 0.3323), "Ni": (1.4199, 2.780, 0.4205),
    "Cu": (1.3588, 2.866, 0.3429), "Al": (1.1646, 3.253, 0.2703), "Ca": (0.80535, 4.569, 0.1623),
    "Sr": (0.73776, 4.988, 0.1513), "Mo": (1.5079, 2.976, 0.8032), "W": (1.4116, 3.032, 0.9906),
    "Cr": (1.5721, 2.754, 0.4414), "Fe": (1.3885, 2.845, 0.4174), "Ba": (0.65698, 5.373, 0.1416),
    "K": (0.49767, 6.369, 0.05424), "Na": (0.58993, 5.336, 0.06334),
}

# polycrystalline work functions, eV (Michaelson 1977 / CRC)
WORK_FUNCTION_eV = {
    "Cu": 4.65, "Ag": 4.26, "Au": 5.1, "Al": 4.28, "Ni": 5.15, "Pt": 5.65, "Pd": 5.12, "W": 4.55,
    "Fe": 4.5, "Mo": 4.6, "Cr": 4.5, "Na": 2.75, "K": 2.30, "Li": 2.9, "Ca": 2.87, "Ba": 2.7,
    "Ta": 4.25, "Nb": 4.3, "Ti": 4.33, "Zn": 4.33, "Mg": 3.66, "Co": 5.0, "Pb": 4.25,
}

# ionic structure types with radius-ratio windows
IONIC_TYPES = [
    {"range": (0.155, 0.225), "cn": 3, "geometry": "trigonal planar", "example": "B₂O₃-type"},
    {"range": (0.225, 0.414), "cn": 4, "geometry": "tetrahedral", "example": "ZnS (zinc blende / wurtzite)"},
    {"range": (0.414, 0.732), "cn": 6, "geometry": "octahedral", "example": "NaCl (rock salt)"},
    {"range": (0.732, 1.0),   "cn": 8, "geometry": "cubic", "example": "CsCl"},
]

# Shannon ionic radii (pm, 6-coordinate unless noted)
IONS = {
    "Li+": 76, "Na+": 102, "K+": 138, "Rb+": 152, "Cs+": 167, "NH4+": 148,
    "Tl+": 150, "Mg2+": 72, "Ca2+": 100, "Sr2+": 118, "Ba2+": 135, "Be2+": 45,
    "Zn2+": 74, "Cd2+": 95, "Hg2+": 102, "Pb2+": 119, "Sn2+": 118,
    "Mn2+": 83, "Co2+": 74, "Ni2+": 69, "Al3+": 54, "Ga3+": 62, "In3+": 80,
    "Sc3+": 75, "Y3+": 90, "La3+": 103, "Ce3+": 101, "Bi3+": 103,
    "Cr3+": 62, "Co3+": 55, "Ti4+": 61, "Sn4+": 69,
    "Fe2+": 78, "Fe3+": 65, "Cu2+": 73, "Ag+": 115,
    "F-": 133, "Cl-": 181, "Br-": 196, "I-": 220, "O2-": 140, "S2-": 184,
    "OH-": 133, "CN-": 182,
}


def structures():
    return [{"id": k, **v} for k, v in STRUCTURES.items()]


def metals():
    return [{"id": k, **v} for k, v in METALS.items()]


def ions():
    return IONS


def density(metal_id: str, a_pm: float | None = None) -> dict:
    """ρ = Z·M / (V·N_A). Override a_pm to explore how lattice strain changes density
    (for HCP, c scales with a so c/a is preserved)."""
    if metal_id in COMPOUNDS:
        return _compound_density(metal_id, a_pm)
    if metal_id not in METALS:
        raise ValueError("Unknown metal")
    m = METALS[metal_id]
    s = STRUCTURES[m["structure"]]
    a_used = a_pm or m["a_pm"]
    rho = s["Z"] * m["M"] / (_cell_volume_pm3(m, a_used) * 1e-30 * NA)
    r_pm = _atomic_radius(m["structure"], a_used)
    return {
        "metal": m["name"], "structure": s["name"], "Z": s["Z"],
        "a_pm": a_used,
        "atomicRadius_pm": round(r_pm, 1),
        "coordination": s["coordination"],
        "packingFraction": s["packingFraction"],
        "density_calc": round(rho, 3),
        "density_measured": m["rho_lit"],
        "agreement_pct": round(100 * rho / m["rho_lit"], 1),
        "formula": "ρ = Z·M / (a³·N_A)" if m["structure"] != "hcp" else "ρ = Z·M / ((√3/2)·a²·c·N_A)",
    }


def _cell_volume_pm3(m, a_pm):
    if m.get("structure") == "hcp":
        c = m["c_pm"] * a_pm / m["a_pm"]
        return math.sqrt(3) / 2 * a_pm ** 2 * c
    return a_pm ** 3


def _compound_density(cid, a_pm=None):
    c = COMPOUNDS[cid]
    from .stoich import molar_mass
    a_used = a_pm or c["a_pm"]
    M = molar_mass(cid)
    rho = c["Zf"] * M / (a_used ** 3 * 1e-30 * NA)
    t = COMPOUND_TYPES[c["type"]]
    return {"metal": c["name"], "structure": t["name"], "Z": c["Zf"], "a_pm": a_used,
            "atomicRadius_pm": None, "coordination": None, "packingFraction": None,
            "density_calc": round(rho, 3), "density_measured": c["rho_lit"],
            "agreement_pct": round(100 * rho / c["rho_lit"], 1),
            "formula": "ρ = Z·M / (a³·N_A), Z = formula units per cell"}


def _atomic_radius(structure, a_pm):
    if structure in ("sc", "hcp"):
        return a_pm / 2
    if structure == "bcc":
        return math.sqrt(3) * a_pm / 4
    if structure == "fcc":
        return math.sqrt(2) * a_pm / 4
    return math.sqrt(3) * a_pm / 8  # diamond


def radius_ratio(cation: str, anion: str) -> dict:
    """Predict the ionic structure from r+/r− (Pauling's rules, teaching form)."""
    if cation not in IONS or anion not in IONS:
        raise ValueError("Unknown ion")
    rc, ra = IONS[cation], IONS[anion]
    ratio = rc / ra
    pred = None
    for t in IONIC_TYPES:
        if t["range"][0] <= ratio < t["range"][1]:
            pred = t
            break
    if ratio >= 1.0:
        pred = {"cn": 8, "geometry": "cubic (or anti-structure)", "example": "CsCl-type"}
    if pred is None:
        pred = {"cn": 2, "geometry": "linear", "example": "rare"}
    known = {("Na+", "Cl-"): "NaCl adopts rock salt (CN 6) — exactly as the ratio predicts.",
             ("Cs+", "Cl-"): "CsCl adopts the 8-coordinate cubic structure — the big cation fits the cubic hole.",
             ("Zn2+", "S2-"): "ZnS adopts tetrahedral zinc blende — the classic CN-4 case.",
             ("Ca2+", "F-"):  "CaF₂ is fluorite: Ca²⁺ in CN 8, F⁻ in CN 4 (the 2:1 stoichiometry splits the coordination).",
             ("Li+", "I-"):  "LiI is the textbook edge case — the tiny cation rattles; polarization (Fajans) makes it partly covalent.",
             ("Al3+", "O2-"): "The rule's most famous failure: this ratio predicts CN 4, but corundum (Al₂O₃) actually has Al³⁺ in CN 6 — high charge density pulls in more oxygens than simple sphere-packing allows.",
             ("Mg2+", "O2-"): "MgO adopts rock salt (CN 6) — periclase, exactly as predicted.",
             ("Ti4+", "O2-"): "Rutile (TiO₂) has Ti⁴⁺ in CN 6 — matches the ratio, though the O²⁻ sublattice is only 3-coordinate, giving the mineral's signature distorted-octahedra chains.",
             ("Ag+", "Cl-"):  "AgCl adopts rock salt (CN 6) on ratio grounds, but the bonding is far more covalent than NaCl — silver's polarizability breaks the purely ionic picture."}
    return {
        "cation": cation, "anion": anion,
        "r_cation_pm": rc, "r_anion_pm": ra,
        "ratio": round(ratio, 3),
        "predictedCN": pred["cn"], "geometry": pred["geometry"],
        "structureType": pred["example"],
        "realityCheck": known.get((cation, anion),
                                  "Radius-ratio rules are ~2/3 reliable — polarization and covalency bend them."),
        "windows": [{"cn": t["cn"], "geometry": t["geometry"], "lo": t["range"][0], "hi": t["range"][1],
                     "example": t["example"]} for t in IONIC_TYPES],
    }


def bragg(d_pm: float | None = None, wavelength_pm: float = 154.06, order: int = 1,
          metal_id: str | None = None, plane: str = "100") -> dict:
    """Bragg's law nλ = 2d·sinθ. Default λ = Cu Kα (154.06 pm).

    If a metal + (hkl) plane is given, d is computed from its real lattice:
    d = a / √(h²+k²+l²).
    """
    hkl = None
    allowed = None
    if metal_id:
        if metal_id not in METALS and metal_id not in COMPOUNDS:
            raise ValueError("Unknown crystal")
        if len(plane) != 3 or not plane.isdigit():
            raise ValueError("Plane must be three digits, e.g. 111")
        h, k, l = (int(c) for c in plane)
        if h == k == l == 0:
            raise ValueError("(000) is not a diffraction plane")
        cell = _cell(metal_id)
        d_pm = _d_spacing(cell["lattice"], (h, k, l))
        allowed = abs(_structure_factor(cell, (h, k, l), 0.0)) > 1e-6
        hkl = plane
    if not d_pm or d_pm <= 0:
        raise ValueError("Provide a d-spacing or a metal + plane")
    s = order * wavelength_pm / (2 * d_pm)
    if s > 1:
        return {"d_pm": round(d_pm, 2), "wavelength_pm": wavelength_pm, "order": order,
                "plane": hkl, "diffracts": False,
                "note": f"nλ/2d = {round(s, 3)} > 1 — no angle satisfies Bragg's law; "
                        "this plane is invisible at this wavelength/order."}
    theta = math.degrees(math.asin(s))
    return {
        "d_pm": round(d_pm, 2), "wavelength_pm": wavelength_pm, "order": order,
        "plane": hkl, "diffracts": True,
        "theta_deg": round(theta, 3), "twoTheta_deg": round(2 * theta, 3),
        "law": "nλ = 2d·sinθ",
        "allowed": allowed,
        "note": ("Systematically absent: the structure factor for this (hkl) is zero, so although Bragg's "
                 "law is satisfied no peak appears." if allowed is False else
                 "2θ is what the diffractometer actually scans — this is how every crystal structure ever solved was measured."),
    }


# ======================================================================
# 3-D cells, computed diffraction and potentials
# ======================================================================

_FCC_T = [(0, 0, 0), (0.5, 0.5, 0), (0.5, 0, 0.5), (0, 0.5, 0.5)]
_Z_OF: dict[str, int] = {}  # element symbol -> atomic number (filled lazily)


def _atomic_number(sym):
    if not _Z_OF:
        from . import elements
        for e in elements.all_elements():
            _Z_OF[e["symbol"]] = e["Z"]
    return _Z_OF[sym]


def _ion_element(ion):
    return ion.rstrip("+-0123456789")


def _cell(cid: str) -> dict:
    """Lattice vectors (pm, rows) and basis [(species, (fx, fy, fz))]."""
    if cid in METALS:
        m = METALS[cid]
        a = m["a_pm"]
        st = m["structure"]
        if st == "hcp":
            c = m["c_pm"]
            lat = np.array([[a, 0, 0], [-a / 2, a * math.sqrt(3) / 2, 0], [0, 0, c]])
            basis = [(cid, (0, 0, 0)), (cid, (1 / 3, 2 / 3, 0.5))]
        else:
            lat = np.eye(3) * a
            pts = {"sc": [(0, 0, 0)], "bcc": [(0, 0, 0), (0.5, 0.5, 0.5)], "fcc": _FCC_T,
                   "diamond": _FCC_T + [(x + .25, y + .25, z + .25) for x, y, z in _FCC_T]}[st]
            basis = [(cid, p) for p in pts]
        return {"id": cid, "kind": "metal", "structure": st, "lattice": lat, "basis": basis,
                "M": m["M"], "Z": STRUCTURES[st]["Z"], "rho_lit": m["rho_lit"], "name": m["name"]}
    if cid in COMPOUNDS:
        c = COMPOUNDS[cid]
        a = c["a_pm"]
        lat = np.eye(3) * a
        t = c["type"]
        if t == "perovskite":
            basis = [("Sr", (0, 0, 0)), ("Ti", (.5, .5, .5)),
                     ("O", (.5, .5, 0)), ("O", (.5, 0, .5)), ("O", (0, .5, .5))]
        else:
            ca, an = (_ion_element(i) for i in c["ions"])
            if t == "rocksalt":
                basis = [(ca, p) for p in _FCC_T] + [(an, ((x + .5) % 1, y, z)) for x, y, z in _FCC_T]
            elif t == "cscl":
                basis = [(ca, (.5, .5, .5)), (an, (0, 0, 0))]
            elif t == "zincblende":
                basis = [(ca, p) for p in _FCC_T] + [(an, (x + .25, y + .25, z + .25)) for x, y, z in _FCC_T]
            elif t == "fluorite":
                basis = [(ca, p) for p in _FCC_T] + \
                        [(an, ((x + dx) % 1, (y + dy) % 1, (z + dz) % 1)) for x, y, z in _FCC_T
                         for dx, dy, dz in [(.25, .25, .25), (.75, .75, .75)]]
            else:
                raise ValueError("unknown compound type")
        from .stoich import molar_mass
        return {"id": cid, "kind": "compound", "structure": t, "lattice": lat, "basis": basis,
                "M": molar_mass(cid), "Z": c["Zf"], "rho_lit": c["rho_lit"], "name": c["name"]}
    raise ValueError("Unknown crystal")


def _d_spacing(lat, hkl):
    recip = np.linalg.inv(lat).T  # rows b_i with a_i·b_j = δ_ij
    g = np.array(hkl, dtype=float) @ recip
    return 1.0 / float(np.linalg.norm(g))


def _structure_factor(cell, hkl, s_invA):
    """Kinematic F(hkl) with f ≈ Z·exp(−5 s²) — crude but gives sensible relative intensities."""
    h, k, l = hkl
    F = 0j
    for sp, (x, y, z) in cell["basis"]:
        f = _atomic_number(sp) * math.exp(-5.0 * s_invA ** 2)
        ph = 2 * math.pi * (h * x + k * y + l * z)
        F += f * complex(math.cos(ph), math.sin(ph))
    return F if abs(F) > 1e-6 * _atomic_number(cell["basis"][0][0]) else 0j


def _hkl_label(t):
    return "".join(str(i) if i >= 0 else f"{-i}̄" for i in t)


def xrd_pattern(cid: str, wavelength_pm: float = 154.06, two_theta_max: float = 120.0) -> dict:
    """Powder pattern: every allowed reflection, grouped by 2θ, intensity ∝ |F|²·m·LP."""
    cell = _cell(cid)
    lat = cell["lattice"]
    peaks: dict[float, dict] = {}
    N = 7
    for h in range(-N, N + 1):
        for k in range(-N, N + 1):
            for l in range(-N, N + 1):
                if h == k == l == 0:
                    continue
                d = _d_spacing(lat, (h, k, l))
                sth = wavelength_pm / (2 * d)
                if sth >= 1:
                    continue
                th = math.asin(sth)
                tt = math.degrees(2 * th)
                if tt > two_theta_max:
                    continue
                F = _structure_factor(cell, (h, k, l), sth / (wavelength_pm / 100))
                I = abs(F) ** 2
                if I < 1e-6:
                    continue
                lp = (1 + math.cos(2 * th) ** 2) / (math.sin(th) ** 2 * math.cos(th))
                key = round(tt, 2)
                pk = peaks.setdefault(key, {"twoTheta": key, "d_pm": round(d, 2), "I": 0.0, "hkl": None, "mult": 0})
                pk["I"] += I * lp
                pk["mult"] += 1
                if cell["structure"] == "hcp":
                    cand = (h, k, l)
                    better = pk["hkl"] is None or (min(cand) >= 0 and min(pk["hkl"]) < 0) or \
                        (min(cand) >= 0 and min(pk["hkl"]) >= 0 and cand > pk["hkl"])
                else:
                    cand = tuple(sorted((abs(h), abs(k), abs(l)), reverse=True))
                    better = pk["hkl"] is None
                if better:
                    pk["hkl"] = cand
    if not peaks:
        return {"id": cid, "peaks": []}
    top = max(p["I"] for p in peaks.values())
    out = []
    for p in sorted(peaks.values(), key=lambda p: p["twoTheta"]):
        rel = 100 * p["I"] / top
        if rel < 0.5:
            continue
        out.append({"twoTheta": p["twoTheta"], "d_pm": p["d_pm"], "relIntensity": round(rel, 1),
                    "hkl": _hkl_label(p["hkl"]), "multiplicity": p["mult"]})
    return {"id": cid, "wavelength_pm": wavelength_pm, "peaks": out,
            "method": "kinematic structure factor over the basis, f ≈ Z·e^(−5s²), Lorentz–polarization corrected; "
                      "2θ positions are exact for the lattice, intensities indicative (no texture, no thermal factors)"}


def _neighbors(cell):
    """Per basis site: nearest-neighbour distance, first-shell CN and species, second shell."""
    lat = cell["lattice"]
    fr = np.array([f for _, f in cell["basis"]], dtype=float)
    sp = [s for s, _ in cell["basis"]]
    g = np.array(list(np.ndindex(5, 5, 5))) - 2
    img = (g[:, None, :] + fr[None, :, :]).reshape(-1, 3) @ lat
    img_sp = sp * len(g)
    sites = []
    for i, p in enumerate(fr @ lat):
        d = np.linalg.norm(img - p, axis=1)
        order = np.argsort(d)
        ds = [(float(d[j]), img_sp[j]) for j in order if d[j] > 1e-6]
        d1 = ds[0][0]
        first = [s for dd, s in ds if dd <= d1 * 1.03]
        rest = [dd for dd, s in ds if dd > d1 * 1.03]
        sites.append({"species": sp[i], "d1": d1, "cn": len(first),
                      "neighbours": sorted(set(first)), "d2": rest[0] if rest else None})
    return sites


def cell3d(cid: str, reps: int = 1) -> dict:
    """Everything the 3-D viewer needs, plus the full measurement sheet."""
    cell = _cell(cid)
    reps = max(1, min(int(reps), 3))
    lat = cell["lattice"]
    atoms = []
    seen = set()
    for sp, f in cell["basis"]:
        f = np.array(f, dtype=float) % 1.0
        for i, j, k in np.ndindex(reps + 1, reps + 1, reps + 1):
            gpos = f + (i, j, k)
            if np.any(gpos > reps + 1e-6):
                continue
            key = tuple(np.round(gpos, 4))
            if key in seen:
                continue
            seen.add(key)
            xyz = gpos @ lat
            atoms.append({"el": sp, "frac": [round(float(v), 4) for v in gpos],
                          "xyz": [round(float(v), 2) for v in xyz]})
    sites = _neighbors(cell)
    dmin = min(s["d1"] for s in sites)
    bonds = []
    pos = np.array([a["xyz"] for a in atoms])
    for i in range(len(atoms)):
        d = np.linalg.norm(pos[i + 1:] - pos[i], axis=1)
        for j in np.nonzero(d <= dmin * 1.03)[0]:
            bonds.append([i, int(i + 1 + j), round(float(d[j]), 1)])
    a_len = [float(np.linalg.norm(v)) for v in lat]

    def ang(u, v):
        return math.degrees(math.acos(float(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v))))

    V = abs(float(np.linalg.det(lat)))
    rho = cell["Z"] * cell["M"] / (V * 1e-30 * NA)
    meas = {
        "a_pm": round(a_len[0], 1), "b_pm": round(a_len[1], 1), "c_pm": round(a_len[2], 1),
        "alpha_deg": round(ang(lat[1], lat[2]), 2), "beta_deg": round(ang(lat[0], lat[2]), 2),
        "gamma_deg": round(ang(lat[0], lat[1]), 2),
        "volume_A3": round(V / 1e6, 3), "Z": cell["Z"], "molarMass": round(cell["M"], 3),
        "density_calc": round(rho, 3), "density_measured": cell["rho_lit"],
        "density_agreement_pct": round(100 * rho / cell["rho_lit"], 1),
        "nearestNeighbour_pm": round(dmin, 1),
        "sites": [{"species": s["species"], "cn": s["cn"], "d1_pm": round(s["d1"], 1),
                   "neighbours": s["neighbours"], "d2_pm": round(s["d2"], 1) if s["d2"] else None}
                  for s in _unique_sites(sites)],
    }
    if cell["kind"] == "metal":
        st = cell["structure"]
        m = METALS[cid]
        r = dmin / 2
        pf = cell["Z"] * 4 / 3 * math.pi * r ** 3 / V
        meas.update({"atomicRadius_pm": round(r, 1), "packingFraction": round(pf, 4),
                     "spaceGroup": METAL_SPACE_GROUPS[st],
                     "bravais": {"sc": "cubic P", "bcc": "cubic I", "fcc": "cubic F",
                                 "diamond": "cubic F", "hcp": "hexagonal P"}[st]})
        if st == "hcp":
            meas["c_over_a"] = round(m["c_pm"] / m["a_pm"], 3)
            meas["c_over_a_ideal"] = 1.633
        if st in ("fcc", "hcp"):
            meas["octahedralHole_pm"] = round(0.414 * r, 1)
            meas["tetrahedralHole_pm"] = round(0.225 * r, 1)
        elif st == "bcc":
            meas["octahedralHole_pm"] = round(0.155 * r, 1)
            meas["tetrahedralHole_pm"] = round(0.291 * r, 1)
        if st in ("sc", "bcc", "fcc"):
            meas["planarDensity_per_nm2"] = {p: round(v, 2) for p, v in _planar_densities(cell).items()}
        info = STRUCTURES[st]
    else:
        c = COMPOUNDS[cid]
        t = COMPOUND_TYPES[c["type"]]
        ions = list(c["ions"]) if c["type"] != "perovskite" else ["Sr2+", "Ti4+", "O2-"]
        rad = {i: IONS.get(i) for i in ions}
        cnt: dict[str, int] = {}
        for sp, _ in cell["basis"]:
            cnt[sp] = cnt.get(sp, 0) + 1
        vol_ions = sum(cnt.get(_ion_element(ion), 0) * 4 / 3 * math.pi * rad[ion] ** 3
                       for ion in ions if rad[ion])
        meas.update({"spaceGroup": t["spaceGroup"], "bravais": "cubic",
                     "ionicRadii_pm": rad,
                     "packingFraction": round(vol_ions / V, 4) if all(rad.values()) else None,
                     "radiusRatio": round(rad[ions[0]] / rad[ions[-1]], 3) if all(rad.values()) else None})
        info = {"name": t["name"], "layers": t["desc"], "example": c["name"]}
    return {"id": cid, "name": cell["name"], "kind": cell["kind"], "structure": cell["structure"],
            "structureName": info.get("name"), "description": info.get("layers"),
            "lattice": [[round(float(v), 2) for v in row] for row in lat], "reps": reps,
            "atoms": atoms, "bonds": bonds, "measurements": meas,
            "elements": sorted({a["el"] for a in atoms}),
            "radii_pm": _display_radii(cell, dmin)}


def _unique_sites(sites):
    out, seen = [], set()
    for s in sites:
        key = (s["species"], round(s["d1"], 1), s["cn"])
        if key not in seen:
            seen.add(key)
            out.append(s)
    return out


def _display_radii(cell, dmin):
    if cell["kind"] == "metal":
        return {cell["id"]: round(dmin / 2, 1)}
    c = COMPOUNDS[cell["id"]]
    ions = c["ions"] if c["type"] != "perovskite" else ("Sr2+", "Ti4+", "O2-")
    return {_ion_element(i): IONS.get(i) for i in ions}


def _planar_densities(cell):
    """Atoms per nm² on (100), (110), (111): (atoms/volume) × populated-plane spacing."""
    lat = cell["lattice"]
    V = abs(float(np.linalg.det(lat)))
    n = len(cell["basis"])
    out = {}
    for hkl in [(1, 0, 0), (1, 1, 0), (1, 1, 1)]:
        m = 1
        while abs(_structure_factor(cell, tuple(m * i for i in hkl), 0.0)) < 1e-6 and m < 8:
            m += 1
        d = _d_spacing(lat, tuple(m * i for i in hkl))
        out["(" + "".join(map(str, hkl)) + ")"] = n / V * d * 1e6  # pm⁻² → nm⁻²
    return out


def potentials(cid: str) -> dict:
    """Interatomic (Morse lattice sum), lattice (Born–Landé), electrochemical (E°) and
    surface (work function) potentials associated with a crystal."""
    out: dict = {"id": cid}
    if cid in METALS:
        if cid in MORSE:
            out["morse"] = _morse_report(cid)
        if cid in COHESIVE_eV:
            out["cohesive_eV"] = COHESIVE_eV[cid]
            out["cohesive_kJmol"] = round(COHESIVE_eV[cid] * 96.485, 1)
        if cid in WORK_FUNCTION_eV:
            out["workFunction_eV"] = WORK_FUNCTION_eV[cid]
        from . import electrochem
        out["electrode"] = [{"couple": h["id"], "reaction": h["reaction"], "E0_V": h["E0"]}
                            for h in electrochem.HALF_REACTIONS if h.get("metal") == cid]
    elif cid in COMPOUNDS and COMPOUNDS[cid].get("madelung"):
        out["bornLande"] = _born_lande(cid)
    return out


def _morse_V(r, alpha, r0, D):
    return D * (np.exp(-2 * alpha * (r - r0)) - 2 * np.exp(-alpha * (r - r0)))


def _lattice_distances(cid, a_A, cutoff_A=14.0):
    """All neighbour distances (Å) from one atom, for lattice constant a (Å)."""
    cell = _cell(cid)
    lat = cell["lattice"] / cell["lattice"][0][0] * a_A
    fr = np.array([f for _, f in cell["basis"]], dtype=float)
    n = int(math.ceil(cutoff_A / a_A)) + 1
    g = np.array(list(np.ndindex(2 * n + 1, 2 * n + 1, 2 * n + 1))) - n
    pts = (g[:, None, :] + fr[None, :, :]).reshape(-1, 3) @ lat
    d = np.linalg.norm(pts - fr[0] @ lat, axis=1)
    return d[(d > 1e-6) & (d < cutoff_A)]


def _lattice_energy(cid, a, alpha, r0, D):
    return 0.5 * float(np.sum(_morse_V(_lattice_distances(cid, a), alpha, r0, D)))


def _morse_report(cid):
    alpha, r0, D = MORSE[cid]
    a_exp = METALS[cid]["a_pm"] / 100
    scan = np.linspace(0.85 * a_exp, 1.25 * a_exp, 61)
    E = np.array([_lattice_energy(cid, a, alpha, r0, D) for a in scan])
    i = int(np.argmin(E))
    a_min, E_min = float(scan[i]), float(E[i])
    if 0 < i < len(scan) - 1:  # golden-section refine between neighbours
        lo, hi = float(scan[i - 1]), float(scan[i + 1])
        gr = (math.sqrt(5) - 1) / 2
        for _ in range(40):
            c1, c2 = hi - gr * (hi - lo), lo + gr * (hi - lo)
            if _lattice_energy(cid, c1, alpha, r0, D) < _lattice_energy(cid, c2, alpha, r0, D):
                hi = c2
            else:
                lo = c1
        a_min = (lo + hi) / 2
        E_min = _lattice_energy(cid, a_min, alpha, r0, D)
    rr = np.linspace(0.75 * r0, 2.2 * r0, 120)
    d_nn = min(s["d1"] for s in _neighbors(_cell(cid))) / 100
    return {
        "alpha_invA": alpha, "r0_A": r0, "D_eV": D, "source": "girifalco1959",
        "pair": {"r_A": [round(float(x), 4) for x in rr], "V_eV": [round(float(v), 5) for v in _morse_V(rr, alpha, r0, D)]},
        "lattice": {"a_A": [round(float(x), 4) for x in scan], "E_eV": [round(float(v), 5) for v in E]},
        "a_predicted_pm": round(a_min * 100, 1), "a_measured_pm": METALS[cid]["a_pm"],
        "Ecoh_predicted_eV": round(-E_min, 3), "Ecoh_measured_eV": COHESIVE_eV.get(cid),
        "nearestNeighbour_A": round(d_nn, 3),
        "method": "E(a) = ½ Σⱼ V(rⱼ) over all neighbours within 14 Å; minimum by golden-section search",
    }


def _born_lande(cid):
    c = COMPOUNDS[cid]
    cell = _cell(cid)
    r0 = min(s["d1"] for s in _neighbors(cell))  # shortest cation–anion distance, pm
    zc, za = c["z"]
    k = 138935.5  # N_A·e²/(4π ε₀) in kJ·pm/mol
    U = k * c["madelung"] * zc * za / r0 * (1 - 1 / c["n"])
    return {"r0_pm": round(r0, 1), "madelung": c["madelung"], "n_born": c["n"], "z": [zc, za],
            "U_bornLande_kJmol": round(U), "U_bornHaber_kJmol": c["U_exp"],
            "agreement_pct": round(100 * U / c["U_exp"], 1) if c["U_exp"] else None,
            "equation": "U = N_A·M·|z₊z₋|·e² / (4πε₀·r₀) · (1 − 1/n)", "source": "crc"}


def library():
    return {
        "structures": structures(),
        "metals": metals(),
        "ions": ions(),
        "compounds": [{"id": k, "name": v["name"], "a_pm": v["a_pm"], "structure": v["type"],
                       "typeName": COMPOUND_TYPES[v["type"]]["name"], "rho_lit": v["rho_lit"]}
                      for k, v in COMPOUNDS.items()],
    }
