"""Electrochemistry engine.

Standard reduction potentials at 25 °C vs SHE, from the CRC Handbook of
Chemistry and Physics (values in volts). Galvanic cells, the Nernst equation,
and Faraday electrolysis calculations.
"""
from __future__ import annotations

import math

F = 96485.332  # C/mol e-  (CODATA)
R = 8.314462   # J/(mol K)

# id, half-reaction (reduction), E° (V), n electrons, electrode metal (for drawing),
# ion shown in solution, notes
HALF_REACTIONS = [
    {"id": "Li+/Li",   "reaction": "Li⁺ + e⁻ → Li(s)",                 "E0": -3.040, "n": 1, "metal": "Li", "ion": "Li⁺",   "color": "#c0c0c0"},
    {"id": "K+/K",     "reaction": "K⁺ + e⁻ → K(s)",                   "E0": -2.931, "n": 1, "metal": "K",  "ion": "K⁺",    "color": "#c8c8c8"},
    {"id": "Ca2+/Ca",  "reaction": "Ca²⁺ + 2e⁻ → Ca(s)",               "E0": -2.868, "n": 2, "metal": "Ca", "ion": "Ca²⁺",  "color": "#d8d8d8"},
    {"id": "Na+/Na",   "reaction": "Na⁺ + e⁻ → Na(s)",                 "E0": -2.714, "n": 1, "metal": "Na", "ion": "Na⁺",   "color": "#d0d0d0"},
    {"id": "Mg2+/Mg",  "reaction": "Mg²⁺ + 2e⁻ → Mg(s)",               "E0": -2.372, "n": 2, "metal": "Mg", "ion": "Mg²⁺",  "color": "#cfd8dc"},
    {"id": "Al3+/Al",  "reaction": "Al³⁺ + 3e⁻ → Al(s)",               "E0": -1.662, "n": 3, "metal": "Al", "ion": "Al³⁺",  "color": "#cfd4d9"},
    {"id": "Mn2+/Mn",  "reaction": "Mn²⁺ + 2e⁻ → Mn(s)",               "E0": -1.185, "n": 2, "metal": "Mn", "ion": "Mn²⁺",  "color": "#f8bbd0"},
    {"id": "Zn2+/Zn",  "reaction": "Zn²⁺ + 2e⁻ → Zn(s)",               "E0": -0.762, "n": 2, "metal": "Zn", "ion": "Zn²⁺",  "color": "#b0bec5"},
    {"id": "Cr3+/Cr",  "reaction": "Cr³⁺ + 3e⁻ → Cr(s)",               "E0": -0.744, "n": 3, "metal": "Cr", "ion": "Cr³⁺",  "color": "#b39ddb"},
    {"id": "Fe2+/Fe",  "reaction": "Fe²⁺ + 2e⁻ → Fe(s)",               "E0": -0.447, "n": 2, "metal": "Fe", "ion": "Fe²⁺",  "color": "#c5e1a5"},
    {"id": "Cd2+/Cd",  "reaction": "Cd²⁺ + 2e⁻ → Cd(s)",               "E0": -0.403, "n": 2, "metal": "Cd", "ion": "Cd²⁺",  "color": "#eeeeee"},
    {"id": "Co2+/Co",  "reaction": "Co²⁺ + 2e⁻ → Co(s)",               "E0": -0.280, "n": 2, "metal": "Co", "ion": "Co²⁺",  "color": "#f8bbd0"},
    {"id": "Ni2+/Ni",  "reaction": "Ni²⁺ + 2e⁻ → Ni(s)",               "E0": -0.257, "n": 2, "metal": "Ni", "ion": "Ni²⁺",  "color": "#c8e6c9"},
    {"id": "Sn2+/Sn",  "reaction": "Sn²⁺ + 2e⁻ → Sn(s)",               "E0": -0.138, "n": 2, "metal": "Sn", "ion": "Sn²⁺",  "color": "#eceff1"},
    {"id": "Pb2+/Pb",  "reaction": "Pb²⁺ + 2e⁻ → Pb(s)",               "E0": -0.126, "n": 2, "metal": "Pb", "ion": "Pb²⁺",  "color": "#e0e0e0"},
    {"id": "H+/H2",    "reaction": "2H⁺ + 2e⁻ → H₂(g)",                "E0":  0.000, "n": 2, "metal": "Pt", "ion": "H⁺",    "color": "#f5f5f5", "note": "Standard hydrogen electrode (reference)"},
    {"id": "Sn4+/Sn2+","reaction": "Sn⁴⁺ + 2e⁻ → Sn²⁺",                "E0":  0.151, "n": 2, "metal": "Pt", "ion": "Sn⁴⁺",  "color": "#eceff1"},
    {"id": "Cu2+/Cu+", "reaction": "Cu²⁺ + e⁻ → Cu⁺",                  "E0":  0.153, "n": 1, "metal": "Pt", "ion": "Cu²⁺",  "color": "#81d4fa"},
    {"id": "Cu2+/Cu",  "reaction": "Cu²⁺ + 2e⁻ → Cu(s)",               "E0":  0.342, "n": 2, "metal": "Cu", "ion": "Cu²⁺",  "color": "#4fc3f7"},
    {"id": "O2/OH-",   "reaction": "O₂ + 2H₂O + 4e⁻ → 4OH⁻",           "E0":  0.401, "n": 4, "metal": "Pt", "ion": "OH⁻",   "color": "#e1f5fe"},
    {"id": "I2/I-",    "reaction": "I₂ + 2e⁻ → 2I⁻",                   "E0":  0.536, "n": 2, "metal": "Pt", "ion": "I⁻",    "color": "#ce93d8"},
    {"id": "Fe3+/Fe2+","reaction": "Fe³⁺ + e⁻ → Fe²⁺",                 "E0":  0.771, "n": 1, "metal": "Pt", "ion": "Fe³⁺",  "color": "#ffcc80"},
    {"id": "Ag+/Ag",   "reaction": "Ag⁺ + e⁻ → Ag(s)",                 "E0":  0.800, "n": 1, "metal": "Ag", "ion": "Ag⁺",   "color": "#f5f5f5"},
    {"id": "Hg2+/Hg",  "reaction": "Hg²⁺ + 2e⁻ → Hg(l)",               "E0":  0.851, "n": 2, "metal": "Hg", "ion": "Hg²⁺",  "color": "#eeeeee"},
    {"id": "Br2/Br-",  "reaction": "Br₂(l) + 2e⁻ → 2Br⁻",              "E0":  1.066, "n": 2, "metal": "Pt", "ion": "Br⁻",   "color": "#ffab91"},
    {"id": "O2/H2O",   "reaction": "O₂ + 4H⁺ + 4e⁻ → 2H₂O",            "E0":  1.229, "n": 4, "metal": "Pt", "ion": "H⁺",    "color": "#e3f2fd"},
    {"id": "Cr2O72-",  "reaction": "Cr₂O₇²⁻ + 14H⁺ + 6e⁻ → 2Cr³⁺ + 7H₂O", "E0": 1.232, "n": 6, "metal": "Pt", "ion": "Cr₂O₇²⁻", "color": "#ffb74d"},
    {"id": "Cl2/Cl-",  "reaction": "Cl₂(g) + 2e⁻ → 2Cl⁻",              "E0":  1.358, "n": 2, "metal": "Pt", "ion": "Cl⁻",   "color": "#dcedc8"},
    {"id": "Au3+/Au",  "reaction": "Au³⁺ + 3e⁻ → Au(s)",               "E0":  1.498, "n": 3, "metal": "Au", "ion": "Au³⁺",  "color": "#ffe082"},
    {"id": "MnO4-/Mn2+","reaction": "MnO₄⁻ + 8H⁺ + 5e⁻ → Mn²⁺ + 4H₂O", "E0":  1.507, "n": 5, "metal": "Pt", "ion": "MnO₄⁻", "color": "#ba68c8"},
    {"id": "H2O2/H2O", "reaction": "H₂O₂ + 2H⁺ + 2e⁻ → 2H₂O",          "E0":  1.776, "n": 2, "metal": "Pt", "ion": "H₂O₂",  "color": "#e0f7fa"},
    {"id": "F2/F-",    "reaction": "F₂(g) + 2e⁻ → 2F⁻",                "E0":  2.866, "n": 2, "metal": "Pt", "ion": "F⁻",    "color": "#f1f8e9"},
]

_BY_ID = {h["id"]: h for h in HALF_REACTIONS}

# For electrolysis / electroplating: what one mole of electrons deposits.
PLATING_METALS = {
    "Cu": {"name": "Copper",   "ion": "Cu²⁺", "n": 2, "M": 63.546, "density": 8.96,  "color": "#b87333"},
    "Ag": {"name": "Silver",   "ion": "Ag⁺",  "n": 1, "M": 107.87, "density": 10.49, "color": "#d9d9d9"},
    "Au": {"name": "Gold",     "ion": "Au³⁺", "n": 3, "M": 196.97, "density": 19.32, "color": "#f5c542"},
    "Ni": {"name": "Nickel",   "ion": "Ni²⁺", "n": 2, "M": 58.693, "density": 8.90,  "color": "#a8b0a0"},
    "Zn": {"name": "Zinc",     "ion": "Zn²⁺", "n": 2, "M": 65.38,  "density": 7.14,  "color": "#9aa5ad"},
    "Cr": {"name": "Chromium", "ion": "Cr³⁺", "n": 3, "M": 51.996, "density": 7.19,  "color": "#aeb3c2"},
    "Pb": {"name": "Lead",     "ion": "Pb²⁺", "n": 2, "M": 207.2,  "density": 11.34, "color": "#8a8d91"},
    "H2": {"name": "Hydrogen gas", "ion": "H⁺", "n": 2, "M": 2.016, "density": None, "color": "#e8f4f8",
           "gas": True, "note": "2H⁺ + 2e⁻ → H₂; volume from ideal gas law at 25 °C, 1 atm"},
}


def list_half_reactions() -> list[dict]:
    return sorted(HALF_REACTIONS, key=lambda h: h["E0"])


def galvanic_cell(cathode_id: str, anode_id: str,
                  conc_cathode: float = 1.0, conc_anode: float = 1.0,
                  temperature_c: float = 25.0) -> dict:
    """Build a galvanic cell from two half reactions (both given as reductions).

    The Nernst correction uses the simplified single-ion activity model
    Q = [anode ion]^1 / [cathode ion]^1 per mole of cell reaction — a good
    approximation for the metal|metal-ion cells this lab draws.
    """
    if cathode_id not in _BY_ID or anode_id not in _BY_ID:
        raise ValueError("Unknown half reaction id")
    if cathode_id == anode_id:
        raise ValueError("Choose two different half reactions")

    cat, an = _BY_ID[cathode_id], _BY_ID[anode_id]
    spontaneous = cat["E0"] > an["E0"]
    # If the user picked them backwards, report honestly but also flip for them.
    e0_cell = cat["E0"] - an["E0"]
    n = _lcm(cat["n"], an["n"])
    T = temperature_c + 273.15

    # Nernst: E = E° - (RT/nF) ln Q, with Q ≈ [anode ion]/[cathode ion]
    q = max(conc_anode, 1e-12) / max(conc_cathode, 1e-12)
    e_cell = e0_cell - (R * T / (n * F)) * math.log(q)
    dG0 = -n * F * e0_cell          # J/mol
    dG = -n * F * e_cell
    # ln K = nFE°/RT
    lnK = n * F * e0_cell / (R * T)
    log10K = lnK / math.log(10)

    return {
        "cathode": cat, "anode": an,
        "spontaneous": spontaneous,
        "E0_cell": round(e0_cell, 4),
        "E_cell": round(e_cell, 4),
        "n_electrons": n,
        "deltaG0_kJ": round(dG0 / 1000, 2),
        "deltaG_kJ": round(dG / 1000, 2),
        "log10_K": round(log10K, 2),
        "cellDiagram": f"{an['metal']}(s) | {an['ion']} ({conc_anode:g} M) ‖ "
                       f"{cat['ion']} ({conc_cathode:g} M) | {cat['metal']}(s)",
        "temperature_C": temperature_c,
        "note": (None if spontaneous else
                 "E°cell is negative as written: this pairing runs spontaneously in the "
                 "reverse direction — swap cathode and anode, or drive it as electrolysis."),
    }


def electrolysis(metal: str, current_a: float, time_s: float,
                 efficiency_pct: float = 100.0) -> dict:
    """Faraday's law: m = (I·t/F) · (M/n) · efficiency."""
    if metal not in PLATING_METALS:
        raise ValueError(f"Unknown deposit '{metal}'")
    if current_a <= 0 or time_s <= 0:
        raise ValueError("Current and time must be positive")
    m = PLATING_METALS[metal]
    charge = current_a * time_s
    mol_e = charge / F
    eff = max(0.0, min(efficiency_pct, 100.0)) / 100.0
    mol_dep = mol_e / m["n"] * eff
    grams = mol_dep * m["M"]
    out = {
        "metal": m["name"],
        "charge_C": round(charge, 2),
        "moles_electrons": round(mol_e, 6),
        "moles_deposited": round(mol_dep, 6),
        "mass_g": round(grams, 4),
        "faradayConstant": F,
        "halfReaction": f"{m['ion']} + {m['n']}e⁻ → {metal}",
    }
    if m.get("gas"):
        # ideal gas volume at 25 °C, 1 atm
        out["volume_L_at_25C"] = round(mol_dep * R * 298.15 / 101325 * 1000, 4)
    elif m["density"]:
        out["volume_cm3"] = round(grams / m["density"], 5)
    return out


def _lcm(a: int, b: int) -> int:
    from math import gcd
    return a * b // gcd(a, b)
