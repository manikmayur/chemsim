"""Nuclear chemistry and atomic-property trends.

Atomic data: Pauling electronegativity, first ionization energy, and electron
affinity from CRC/NIST tables. From IE and EA we also compute the Mulliken
electronic chemical potential μ = −(IE+EA)/2 and chemical hardness
η = (IE−EA)/2 — conceptual-DFT quantities that quantify 'electron pull'.

Nuclear data: real nuclides with measured half-lives (NNDC/IAEA values) and
their actual decay modes. Decay math: N(t) = N₀·e^(−λt), λ = ln2/t½.
"""
from __future__ import annotations

import math

# symbol: (name, Z, Pauling EN, IE1 kJ/mol, EA kJ/mol)  EA>0 = releases energy
ELEMENTS = {
    "H":  ("Hydrogen", 1, 2.20, 1312.0, 72.8),
    "He": ("Helium", 2, None, 2372.3, -48.0),
    "Li": ("Lithium", 3, 0.98, 520.2, 59.6),
    "Be": ("Beryllium", 4, 1.57, 899.5, -48.0),
    "B":  ("Boron", 5, 2.04, 800.6, 26.7),
    "C":  ("Carbon", 6, 2.55, 1086.5, 121.8),
    "N":  ("Nitrogen", 7, 3.04, 1402.3, -6.8),
    "O":  ("Oxygen", 8, 3.44, 1313.9, 141.0),
    "F":  ("Fluorine", 9, 3.98, 1681.0, 328.2),
    "Ne": ("Neon", 10, None, 2080.7, -116.0),
    "Na": ("Sodium", 11, 0.93, 495.8, 52.9),
    "Mg": ("Magnesium", 12, 1.31, 737.7, -40.0),
    "Al": ("Aluminium", 13, 1.61, 577.5, 41.8),
    "Si": ("Silicon", 14, 1.90, 786.5, 134.1),
    "P":  ("Phosphorus", 15, 2.19, 1011.8, 72.0),
    "S":  ("Sulfur", 16, 2.58, 999.6, 200.4),
    "Cl": ("Chlorine", 17, 3.16, 1251.2, 348.6),
    "Ar": ("Argon", 18, None, 1520.6, -96.0),
    "K":  ("Potassium", 19, 0.82, 418.8, 48.4),
    "Ca": ("Calcium", 20, 1.00, 589.8, 2.4),
    "Cr": ("Chromium", 24, 1.66, 652.9, 65.2),
    "Mn": ("Manganese", 25, 1.55, 717.3, -50.0),
    "Fe": ("Iron", 26, 1.83, 762.5, 14.6),
    "Co": ("Cobalt", 27, 1.88, 760.4, 63.9),
    "Ni": ("Nickel", 28, 1.91, 737.1, 111.6),
    "Cu": ("Copper", 29, 1.90, 745.5, 119.2),
    "Zn": ("Zinc", 30, 1.65, 906.4, -58.0),
    "Br": ("Bromine", 35, 2.96, 1139.9, 324.5),
    "Ag": ("Silver", 47, 1.93, 731.0, 125.6),
    "I":  ("Iodine", 53, 2.66, 1008.4, 295.2),
    "Cs": ("Caesium", 55, 0.79, 375.7, 45.5),
    "Ba": ("Barium", 56, 0.89, 502.9, 14.0),
    "Au": ("Gold", 79, 2.54, 890.1, 222.7),
    "Pb": ("Lead", 82, 1.87, 715.6, 34.4),
    "U":  ("Uranium", 92, 1.38, 597.6, 50.9),
}

SEC_PER = {"s": 1.0, "min": 60.0, "h": 3600.0, "d": 86400.0, "y": 31_557_600.0}

# id: (element, A, Z, half-life value, unit, mode, daughter, use/story)
NUCLIDES = {
    "h3":    ("H", 3, 1, 12.32, "y", "beta-", ("He", 3, 2),
              "Tritium — glow-in-the-dark exit signs and fusion fuel."),
    "c14":   ("C", 14, 6, 5730.0, "y", "beta-", ("N", 14, 7),
              "Radiocarbon dating — every living thing carries it; the clock starts at death."),
    "f18":   ("F", 18, 9, 109.77, "min", "beta+", ("O", 18, 8),
              "PET-scan tracer — its positrons annihilate into the gamma pairs the scanner sees."),
    "k40":   ("K", 40, 19, 1.248e9, "y", "beta-", ("Ca", 40, 20),
              "In your bananas and in you — the main natural radioactivity of the human body."),
    "co60":  ("Co", 60, 27, 5.271, "y", "beta- (then two γ)", ("Ni", 60, 28),
              "Industrial radiography and cancer radiotherapy — its 1.17 & 1.33 MeV gammas do the work."),
    "sr90":  ("Sr", 90, 38, 28.79, "y", "beta-", ("Y", 90, 39),
              "Fission product; bone-seeking (chemically mimics calcium) — a key fallout concern."),
    "tc99m": ("Tc", 99, 43, 6.007, "h", "gamma (isomeric transition)", ("Tc", 99, 43),
              "The workhorse of nuclear medicine — ~30 million scans a year; a pure gamma emitter."),
    "i131":  ("I", 131, 53, 8.025, "d", "beta- (with γ)", ("Xe", 131, 54),
              "Thyroid treatment and imaging — the thyroid concentrates iodine, so the dose self-targets."),
    "cs137": ("Cs", 137, 55, 30.08, "y", "beta- (then γ via Ba-137m)", ("Ba", 137, 56),
              "The signature fallout nuclide of Chernobyl and Fukushima."),
    "rn222": ("Rn", 222, 86, 3.822, "d", "alpha", ("Po", 218, 84),
              "The radioactive gas that seeps into basements — largest natural radiation dose to the public."),
    "ra226": ("Ra", 226, 88, 1600.0, "y", "alpha (with γ)", ("Rn", 222, 86),
              "The Curies' element; once painted on watch dials — the Radium Girls' story changed labor law."),
    "u235":  ("U", 235, 92, 7.04e8, "y", "alpha", ("Th", 231, 90),
              "The fissile isotope — 0.72% of natural uranium; enrichment means raising this fraction."),
    "u238":  ("U", 238, 92, 4.468e9, "y", "alpha", ("Th", 234, 90),
              "99.3% of natural uranium; its decay chain ends at stable Pb-206 and dates the Earth itself."),
    "pu239": ("Pu", 239, 94, 24_110.0, "y", "alpha", ("U", 235, 92),
              "Bred from U-238 in reactors; fissile."),
    "po210": ("Po", 210, 84, 138.38, "d", "alpha", ("Pb", 206, 82),
              "An intense alpha source — harmless outside the body, extremely dangerous inside."),
    "am241": ("Am", 241, 95, 432.6, "y", "alpha (with γ)", ("Np", 237, 93),
              "Inside almost every smoke detector — its alphas ionize the air in the sensing chamber."),
}

DECAY_MODES = {
    "alpha": {
        "particle": "α — a helium-4 nucleus (2p + 2n)", "change": "A −4, Z −2",
        "penetration": "stopped by a sheet of paper or the dead layer of your skin",
        "danger": "low outside the body, severe if inhaled/ingested",
        "deflection": "deflected slightly by electric/magnetic fields (heavy, +2 charge)",
        "example": "²³⁸U → ²³⁴Th + ⁴He",
    },
    "beta-": {
        "particle": "β⁻ — an electron ejected when a neutron converts to a proton (n → p + e⁻ + ν̄)",
        "change": "A unchanged, Z +1",
        "penetration": "stopped by a few mm of aluminium",
        "danger": "skin and shallow-tissue dose; shield with plastic/aluminium",
        "deflection": "deflected strongly, opposite direction to α (light, −1 charge)",
        "example": "¹⁴C → ¹⁴N + e⁻ + ν̄",
    },
    "beta+": {
        "particle": "β⁺ — a positron (antimatter electron) from p → n + e⁺ + ν",
        "change": "A unchanged, Z −1",
        "penetration": "annihilates with an electron → two back-to-back 511 keV gammas",
        "danger": "the annihilation gammas are the practical hazard (and the PET signal)",
        "deflection": "deflected like β⁻ but the opposite way",
        "example": "¹⁸F → ¹⁸O + e⁺ + ν",
    },
    "gamma": {
        "particle": "γ — a high-energy photon from an excited nucleus relaxing",
        "change": "A and Z unchanged (same element, lower energy state)",
        "penetration": "needs thick lead or concrete; never fully 'stopped', only attenuated",
        "danger": "whole-body external hazard; inverse-square distance is your friend",
        "deflection": "not deflected by fields (no charge, no mass)",
        "example": "⁹⁹ᵐTc → ⁹⁹Tc + γ (140 keV)",
    },
}


def element_properties():
    out = []
    for sym, (name, z, en, ie, ea) in ELEMENTS.items():
        mu = eta = None
        if ie is not None and ea is not None:
            # convert kJ/mol → eV for the conceptual-DFT quantities
            ie_ev, ea_ev = ie / 96.485, ea / 96.485
            mu = round(-(ie_ev + ea_ev) / 2, 2)
            eta = round((ie_ev - ea_ev) / 2, 2)
        out.append({"symbol": sym, "name": name, "Z": z,
                    "electronegativity": en, "ionizationEnergy_kJmol": ie,
                    "electronAffinity_kJmol": ea,
                    "chemicalPotential_eV": mu, "hardness_eV": eta})
    return sorted(out, key=lambda e: e["Z"])


def list_nuclides():
    out = []
    for nid, (el, a, z, t, unit, mode, daughter, story) in NUCLIDES.items():
        out.append({"id": nid, "symbol": el, "A": a, "Z": z,
                    "halfLife": t, "unit": unit, "halfLife_s": t * SEC_PER[unit],
                    "mode": mode, "story": story})
    return sorted(out, key=lambda n: n["halfLife_s"])


def decay_modes():
    return DECAY_MODES


def decay(nuclide_id: str, n0: float = 1000.0, elapsed: float | None = None,
          elapsed_unit: str = "y", points: int = 100) -> dict:
    """Decay curve, activity, and the balanced nuclear equation."""
    if nuclide_id not in NUCLIDES:
        raise ValueError("Unknown nuclide")
    el, a, z, t, unit, mode, (del_, da, dz), story = NUCLIDES[nuclide_id]
    t_half_s = t * SEC_PER[unit]
    lam = math.log(2) / t_half_s

    primary = mode.split(" ")[0]
    part = {"alpha": "⁴₂He", "beta-": "e⁻ + ν̄", "beta+": "e⁺ + ν", "gamma": "γ"}[primary]
    equation = f"{_sup(a)}{el} → {_sup(da)}{del_} + {part}"
    if "γ" in mode and primary != "gamma":
        equation += " (+ γ)"

    # curve over 5 half-lives in the nuclide's natural unit
    t_max = 5 * t
    curve = [{"t": round(t_max * i / points, 4),
              "N": round(n0 * 0.5 ** ((t_max * i / points) / t), 4)}
             for i in range(points + 1)]

    out = {
        "nuclide": f"{el}-{a}", "mode": mode, "story": story,
        "halfLife": t, "unit": unit,
        "decayConstant_perS": lam,
        "equation": equation,
        "daughter": f"{del_}-{da}",
        "curve": curve, "curveUnit": unit,
        "modeDetail": DECAY_MODES.get(primary),
        "N0": n0,
    }
    if elapsed is not None and elapsed >= 0:
        el_s = elapsed * SEC_PER.get(elapsed_unit, SEC_PER["y"])
        frac = 0.5 ** (el_s / t_half_s)
        out["elapsed"] = {"value": elapsed, "unit": elapsed_unit,
                          "halfLivesPassed": round(el_s / t_half_s, 3),
                          "fractionRemaining": frac,
                          "remaining": round(n0 * frac, 6),
                          "decayed": round(n0 * (1 - frac), 6)}
    return out


def carbon_date(percent_remaining: float) -> dict:
    """Radiocarbon age from the fraction of original C-14 activity remaining."""
    if not (0.1 <= percent_remaining <= 100):
        raise ValueError("Percent remaining must be between 0.1 and 100")
    t_half = 5730.0
    age = -t_half * math.log(percent_remaining / 100) / math.log(2)
    era = ("recent" if age < 500 else
           "historic" if age < 3000 else
           "ancient civilizations" if age < 12000 else
           "last Ice Age" if age < 30000 else
           "approaching the ~50,000-year practical limit of radiocarbon dating")
    return {"percentRemaining": percent_remaining, "age_years": round(age, 0),
            "halfLivesPassed": round(age / t_half, 2), "era": era,
            "note": "Assumes constant atmospheric ¹⁴C production; real labs calibrate against tree rings."}


def _sup(n: int) -> str:
    sups = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
    return str(n).translate(sups)
