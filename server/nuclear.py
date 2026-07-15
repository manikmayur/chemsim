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
    "Sc": ("Scandium", 21, 1.36, 633.1, 18.1),
    "Ti": ("Titanium", 22, 1.54, 658.8, 7.6),
    "V":  ("Vanadium", 23, 1.63, 650.9, 50.6),
    "Ga": ("Gallium", 31, 1.81, 578.8, 28.9),
    "Ge": ("Germanium", 32, 2.01, 762.2, 119.0),
    "As": ("Arsenic", 33, 2.18, 947.0, 78.2),
    "Se": ("Selenium", 34, 2.55, 941.0, 195.0),
    "Kr": ("Krypton", 36, None, 1350.8, -96.0),
    "Rb": ("Rubidium", 37, 0.82, 403.0, 46.9),
    "Sr": ("Strontium", 38, 0.95, 549.5, 5.03),
    "Y":  ("Yttrium", 39, 1.22, 600.0, 29.6),
    "Zr": ("Zirconium", 40, 1.33, 640.1, 41.1),
    "Nb": ("Niobium", 41, 1.6, 652.1, 86.1),
    "Mo": ("Molybdenum", 42, 2.16, 684.3, 71.9),
    "Tc": ("Technetium", 43, 1.9, 702.0, 53.0),
    "Ru": ("Ruthenium", 44, 2.2, 710.2, 101.3),
    "Rh": ("Rhodium", 45, 2.28, 719.7, 109.7),
    "Pd": ("Palladium", 46, 2.2, 804.4, 53.7),
    "Cd": ("Cadmium", 48, 1.69, 867.8, -68.0),
    "In": ("Indium", 49, 1.78, 558.3, 28.9),
    "Sn": ("Tin", 50, 1.96, 708.6, 107.3),
    "Sb": ("Antimony", 51, 2.05, 834.0, 101.1),
    "Te": ("Tellurium", 52, 2.1, 869.3, 190.2),
    "Xe": ("Xenon", 54, None, 1170.4, -77.0),
    "La": ("Lanthanum", 57, 1.1, 538.1, 48.0),
    "Ce": ("Cerium", 58, 1.12, 534.4, 50.0),
    "Hf": ("Hafnium", 72, 1.3, 658.5, 0.0),
    "Ta": ("Tantalum", 73, 1.5, 761.0, 31.0),
    "W":  ("Tungsten", 74, 2.36, 770.0, 78.6),
    "Re": ("Rhenium", 75, 1.9, 760.0, 14.5),
    "Os": ("Osmium", 76, 2.2, 840.0, 106.1),
    "Ir": ("Iridium", 77, 2.2, 880.0, 151.0),
    "Pt": ("Platinum", 78, 2.28, 870.0, 205.3),
    "Hg": ("Mercury", 80, 2.0, 1007.1, 0.0),
    "Tl": ("Thallium", 81, 1.62, 589.4, 19.2),
    "Bi": ("Bismuth", 83, 2.02, 703.0, 91.2),
    "Po": ("Polonium", 84, 2.0, 812.1, 183.3),
    "At": ("Astatine", 85, 2.2, 899.0, 270.1),
    "Rn": ("Radon", 86, None, 1037.0, -68.0),
    "Fr": ("Francium", 87, 0.7, 380.0, 47.0),
    "Ra": ("Radium", 88, 0.9, 509.3, 9.6),
    "Ac": ("Actinium", 89, 1.1, 499.0, None),
    "Th": ("Thorium", 90, 1.3, 587.0, None),
    "Pa": ("Protactinium", 91, 1.5, 568.0, None),
    "Np": ("Neptunium", 93, 1.36, 604.5, None),
    "Pu": ("Plutonium", 94, 1.28, 584.7, None),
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
    "th232": ("Th", 232, 90, 1.405e10, "y", "alpha", ("Ra", 228, 88),
              "The most abundant thorium isotope, heading its own natural decay series — the basis of proposed thorium-fueled reactors."),
    "np237": ("Np", 237, 93, 2.144e6, "y", "alpha", ("Pa", 233, 91),
              "The longest-lived neptunium isotope — a legacy actinide byproduct of reactor fuel and a proliferation-relevant material."),
    "rb87":  ("Rb", 87, 37, 4.97e10, "y", "beta-", ("Sr", 87, 38),
              "A pure low-energy beta emitter — its slow, gamma-free decay into Sr-87 underpins rubidium-strontium radiometric dating of ancient rocks."),
    "sm147": ("Sm", 147, 62, 1.07e11, "y", "alpha", ("Nd", 143, 60),
              "Used alongside Rb-Sr and U-Pb systems in samarium-neodymium dating of some of the oldest rocks on Earth."),
    "n16":   ("N", 16, 7, 7.13, "s", "beta- (with high-energy γ)", ("O", 16, 8),
              "Formed by neutron activation of oxygen in reactor cooling water — its intense 6.13 MeV gamma is why primary-coolant piping is so radioactive while a reactor runs, yet it vanishes within about a minute of shutdown."),
    "na22":  ("Na", 22, 11, 2.602, "y", "beta+ (with γ)", ("Ne", 22, 10),
              "A convenient positron source for calibrating PET detectors and positron-annihilation experiments."),
    "p32":   ("P", 32, 15, 14.268, "d", "beta-", ("S", 32, 16),
              "A pure high-energy beta emitter — the classic radiolabel for DNA and RNA (³²P-nucleotides) in molecular biology."),
    "s35":   ("S", 35, 16, 87.51, "d", "beta-", ("Cl", 35, 17),
              "Used to radiolabel proteins via methionine/cysteine in classic pulse-chase biology experiments."),
    "ca45":  ("Ca", 45, 20, 162.6, "d", "beta-", ("Sc", 45, 21),
              "Tracks calcium metabolism and bone uptake in physiology research."),
    "cr51":  ("Cr", 51, 24, 27.7, "d", "EC (with γ)", ("V", 51, 23),
              "Used to radiolabel red blood cells for clinical blood-volume and cell-survival studies."),
    "fe55":  ("Fe", 55, 26, 2.744, "y", "EC (characteristic X-rays, no gamma)", ("Mn", 55, 25),
              "Decays with no primary beta or gamma at all — just soft X-rays — making it a clean calibration source for X-ray detectors."),
    "co57":  ("Co", 57, 27, 271.8, "d", "EC (with γ, Mössbauer source)", ("Fe", 57, 26),
              "Its 14.4 keV gamma line is the workhorse source of Mössbauer spectroscopy, used to probe iron's chemical environment."),
    "ni63":  ("Ni", 63, 28, 100.1, "y", "beta-", ("Cu", 63, 29),
              "A pure low-energy beta emitter used inside electron-capture detectors for gas chromatography."),
    "sr89":  ("Sr", 89, 38, 50.53, "d", "beta-", ("Y", 89, 39),
              "A palliative radiotherapy agent for painful bone metastases — it concentrates in bone like Sr-90 but clears away faster."),
    "y90":   ("Y", 90, 39, 64.05, "h", "beta-", ("Zr", 90, 40),
              "A pure high-energy beta emitter with no penetrating gamma — used in liver-tumor radioembolization (SIR-Spheres)."),
    "mo99":  ("Mo", 99, 42, 65.94, "h", "beta- (then γ)", ("Tc", 99, 43),
              "The parent of Tc-99m — hospitals 'milk' Mo-99/Tc-99m generators daily, since Mo-99's 66-hour half-life keeps replenishing the far shorter-lived Tc-99m."),
    "i123":  ("I", 123, 53, 13.22, "h", "EC (with γ)", ("Te", 123, 52),
              "Preferred over I-131 for routine thyroid imaging — much lower radiation dose to the patient."),
    "xe133": ("Xe", 133, 54, 5.243, "d", "beta- (with γ)", ("Cs", 133, 55),
              "An inhaled tracer for lung-ventilation studies, and a noble-gas fission product monitored by nuclear-test-ban detection networks."),
    "cs134": ("Cs", 134, 55, 2.065, "y", "beta- (with γ)", ("Ba", 134, 56),
              "A reactor activation/fission product; its shorter half-life than Cs-137 makes its presence a fingerprint of recent reactor releases."),
    "ba133": ("Ba", 133, 56, 10.51, "y", "EC (multiple γ lines)", ("Cs", 133, 55),
              "A long-lived multi-gamma-line source used to calibrate gamma-spectroscopy detectors."),
    "eu152": ("Eu", 152, 63, 13.52, "y", "EC 72% / beta- 28% (multi-γ)", ("Sm", 152, 62),
              "A rare branching decay — 72% electron capture to Sm-152, 28% beta⁻ to Gd-152 — with enough gamma lines to calibrate an entire detector energy scale at once."),
    "ga67":  ("Ga", 67, 31, 3.261, "d", "EC (multi-γ)", ("Zn", 67, 30),
              "Used for oncology and infection imaging before modern PET tracers became standard."),
    "in111": ("In", 111, 49, 2.805, "d", "EC (with γ)", ("Cd", 111, 48),
              "Used to radiolabel white blood cells for infection-imaging studies."),
    "tl201": ("Tl", 201, 81, 3.042, "d", "EC (X-ray + weak γ)", ("Hg", 201, 80),
              "A cardiac-perfusion imaging agent — it chemically mimics potassium, so heart muscle takes it up just like K⁺."),
    "lu177": ("Lu", 177, 71, 6.647, "d", "beta- (with γ)", ("Hf", 177, 72),
              "A modern targeted radiotherapy isotope (e.g. Lutathera, PSMA-directed therapy) — beta for treatment, its weak gamma lets doctors image the very same dose."),
    "ir192": ("Ir", 192, 77, 73.83, "d", "beta- (with γ)", ("Pt", 192, 78),
              "The workhorse sealed source for high-dose-rate brachytherapy — a tiny radioactive wire delivering cancer treatment from the inside."),
    "ra223": ("Ra", 223, 88, 11.43, "d", "alpha (chain, multi-γ)", ("Rn", 219, 86),
              "Marketed as Xofigo — an alpha-emitting bone-cancer therapy; alpha's short range concentrates damage in bone metastases while sparing marrow just a few cell-widths away."),
    "cm244": ("Cm", 244, 96, 18.1, "y", "alpha", ("Pu", 240, 94),
              "A compact alpha heat source used in radioisotope thermoelectric generators (RTGs), including on some space missions."),
    "kr85":  ("Kr", 85, 36, 10.76, "y", "beta- (with weak γ)", ("Rb", 85, 37),
              "A chemically inert noble-gas fission product vented from spent-fuel reprocessing — monitored globally as a tracer of nuclear activity."),
}

DECAY_MODES = {
    "EC": {
        "particle": "electron capture — an orbital (usually K-shell) electron is absorbed: p⁺ + e⁻ → n + ν",
        "change": "A unchanged, Z −1 (same net nuclear transformation as β⁺, without emitting a positron)",
        "penetration": "no primary particle escapes; the daughter's inner-shell vacancy emits characteristic X-rays (and often γ)",
        "danger": "external hazard is usually just the X-rays/γ, not a particle flux",
        "deflection": "no charged particle is emitted, so nothing to deflect",
        "example": "⁵⁷Co + e⁻ → ⁵⁷Fe + ν  (the Mössbauer source reaction)",
    },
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
    if primary == "EC":
        equation = f"{_sup(a)}{el} + e⁻ → {_sup(da)}{del_} + ν"
    else:
        part = {"alpha": "⁴₂He", "beta-": "e⁻ + ν̄", "beta+": "e⁺ + ν", "gamma": "γ"}[primary]
        equation = f"{_sup(a)}{el} → {_sup(da)}{del_} + {part}"
    if "γ" in mode and primary not in ("gamma",):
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
