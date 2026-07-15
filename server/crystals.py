"""Crystal chemistry simulator backend.

Cubic unit-cell geometry (SC/BCC/FCC + diamond), real metal lattice constants,
theoretical density from the lattice (ρ = Z·M / (a³·N_A)), radius-ratio rules
for ionic structures, and Bragg's law for X-ray diffraction.

Lattice parameters and ionic radii (Shannon) from standard crystallography
tables; densities computed here land within ~1% of measured values.
"""
from __future__ import annotations

import math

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
}

# real metals: lattice constant a (pm), molar mass, structure, measured density
METALS = {
    "Cu": {"name": "Copper",    "a_pm": 361.5, "M": 63.546,  "structure": "fcc", "rho_lit": 8.96},
    "Al": {"name": "Aluminium", "a_pm": 404.9, "M": 26.982,  "structure": "fcc", "rho_lit": 2.70},
    "Au": {"name": "Gold",      "a_pm": 407.8, "M": 196.97,  "structure": "fcc", "rho_lit": 19.30},
    "Ag": {"name": "Silver",    "a_pm": 408.6, "M": 107.87,  "structure": "fcc", "rho_lit": 10.49},
    "Pb": {"name": "Lead",      "a_pm": 495.1, "M": 207.2,   "structure": "fcc", "rho_lit": 11.34},
    "Fe": {"name": "Iron (α)",  "a_pm": 286.7, "M": 55.845,  "structure": "bcc", "rho_lit": 7.87},
    "W":  {"name": "Tungsten",  "a_pm": 316.5, "M": 183.84,  "structure": "bcc", "rho_lit": 19.25},
    "Cr": {"name": "Chromium",  "a_pm": 288.5, "M": 51.996,  "structure": "bcc", "rho_lit": 7.19},
    "Na": {"name": "Sodium",    "a_pm": 429.1, "M": 22.990,  "structure": "bcc", "rho_lit": 0.97},
    "Si": {"name": "Silicon",   "a_pm": 543.1, "M": 28.085,  "structure": "diamond", "rho_lit": 2.33},
    "C":  {"name": "Diamond",   "a_pm": 356.7, "M": 12.011,  "structure": "diamond", "rho_lit": 3.51},
    "Po": {"name": "Polonium",  "a_pm": 335.9, "M": 209.0,   "structure": "sc",  "rho_lit": 9.20},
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
    "Mg2+": 72, "Ca2+": 100, "Sr2+": 118, "Ba2+": 135, "Zn2+": 74,
    "Al3+": 54, "Fe2+": 78, "Fe3+": 65, "Cu2+": 73, "Ag+": 115,
    "F-": 133, "Cl-": 181, "Br-": 196, "I-": 220, "O2-": 140, "S2-": 184,
}


def structures():
    return [{"id": k, **v} for k, v in STRUCTURES.items()]


def metals():
    return [{"id": k, **v} for k, v in METALS.items()]


def ions():
    return IONS


def density(metal_id: str, a_pm: float | None = None) -> dict:
    """ρ = Z·M / (a³·N_A). Override a_pm to explore how lattice strain changes density."""
    if metal_id not in METALS:
        raise ValueError("Unknown metal")
    m = METALS[metal_id]
    s = STRUCTURES[m["structure"]]
    a = (a_pm or m["a_pm"]) * 1e-10  # pm → cm
    rho = s["Z"] * m["M"] / (a ** 3 * NA)
    r_pm = _atomic_radius(m["structure"], a_pm or m["a_pm"])
    return {
        "metal": m["name"], "structure": s["name"], "Z": s["Z"],
        "a_pm": a_pm or m["a_pm"],
        "atomicRadius_pm": round(r_pm, 1),
        "coordination": s["coordination"],
        "packingFraction": s["packingFraction"],
        "density_calc": round(rho, 3),
        "density_measured": m["rho_lit"],
        "agreement_pct": round(100 * rho / m["rho_lit"], 1),
        "formula": "ρ = Z·M / (a³·N_A)",
    }


def _atomic_radius(structure, a_pm):
    if structure == "sc":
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
             ("Li+", "I-"):  "LiI is the textbook edge case — the tiny cation rattles; polarization (Fajans) makes it partly covalent."}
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
    if metal_id:
        if metal_id not in METALS:
            raise ValueError("Unknown metal")
        if len(plane) != 3 or not plane.isdigit():
            raise ValueError("Plane must be three digits, e.g. 111")
        h, k, l = (int(c) for c in plane)
        if h == k == l == 0:
            raise ValueError("(000) is not a diffraction plane")
        d_pm = METALS[metal_id]["a_pm"] / math.sqrt(h * h + k * k + l * l)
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
        "note": "2θ is what the diffractometer actually scans — this is how every crystal structure ever solved was measured.",
    }
