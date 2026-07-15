"""Aqueous equilibria: pH, weak-acid/base dissociation, buffers (Henderson–
Hasselbalch), and full titration curves solved by exact charge/mass balance.

Ka / Kb values at 25 °C from the CRC Handbook and standard analytical tables.
Kw = 1.0e-14 at 25 °C.
"""
from __future__ import annotations

import math

KW = 1.0e-14

# name, formula, Ka (mono-/first), type. pKa listed for display.
ACIDS = {
    "hcl":       {"name": "Hydrochloric acid", "formula": "HCl", "Ka": 1.0e6, "strong": True},
    "hno3":      {"name": "Nitric acid", "formula": "HNO3", "Ka": 2.4e1, "strong": True},
    "h2so4":     {"name": "Sulfuric acid (1st)", "formula": "H2SO4", "Ka": 1.0e3, "strong": True},
    "hio3":      {"name": "Iodic acid", "formula": "HIO3", "Ka": 1.7e-1, "strong": False},
    "oxalic":    {"name": "Oxalic acid (1st)", "formula": "H2C2O4", "Ka": 5.9e-2, "strong": False},
    "h2so3":     {"name": "Sulfurous acid (1st)", "formula": "H2SO3", "Ka": 1.4e-2, "strong": False},
    "phosphoric":{"name": "Phosphoric acid (1st)", "formula": "H3PO4", "Ka": 7.5e-3, "strong": False},
    "citric":    {"name": "Citric acid (1st)", "formula": "C6H8O7", "Ka": 7.4e-4, "strong": False},
    "tartaric":  {"name": "Tartaric acid (1st)", "formula": "C4H6O6", "Ka": 9.2e-4, "strong": False},
    "malonic":   {"name": "Malonic acid (1st)", "formula": "C3H4O4", "Ka": 1.4e-3, "strong": False},
    "chloroacetic": {"name": "Chloroacetic acid", "formula": "ClCH2COOH", "Ka": 1.4e-3, "strong": False},
    "hf":        {"name": "Hydrofluoric acid", "formula": "HF", "Ka": 6.6e-4, "strong": False},
    "hno2":      {"name": "Nitrous acid", "formula": "HNO2", "Ka": 4.5e-4, "strong": False},
    "formic":    {"name": "Formic acid", "formula": "HCOOH", "Ka": 1.8e-4, "strong": False},
    "lactic":    {"name": "Lactic acid", "formula": "C3H6O3", "Ka": 1.4e-4, "strong": False},
    "ascorbic":  {"name": "Ascorbic acid (vitamin C, 1st)", "formula": "C6H8O6", "Ka": 8.0e-5, "strong": False},
    "benzoic":   {"name": "Benzoic acid", "formula": "C6H5COOH", "Ka": 6.3e-5, "strong": False},
    "succinic":  {"name": "Succinic acid (1st)", "formula": "C4H6O4", "Ka": 6.2e-5, "strong": False},
    "propanoic": {"name": "Propanoic acid", "formula": "C2H5COOH", "Ka": 1.3e-5, "strong": False},
    "acetic":    {"name": "Acetic acid", "formula": "CH3COOH", "Ka": 1.8e-5, "strong": False},
    "glycine_cation": {"name": "Glycine (protonated, −COOH form, pKa1)", "formula": "+H3NCH2COOH", "Ka": 4.5e-3, "strong": False},
    "carbonic":  {"name": "Carbonic acid (1st)", "formula": "H2CO3", "Ka": 4.3e-7, "strong": False},
    "h2s":       {"name": "Hydrosulfuric acid (1st)", "formula": "H2S", "Ka": 1.0e-7, "strong": False},
    "hocl":      {"name": "Hypochlorous acid", "formula": "HOCl", "Ka": 3.0e-8, "strong": False},
    "hobr":      {"name": "Hypobromous acid", "formula": "HOBr", "Ka": 2.8e-9, "strong": False},
    "hcn":       {"name": "Hydrocyanic acid", "formula": "HCN", "Ka": 6.2e-10, "strong": False},
    "boric":     {"name": "Boric acid", "formula": "H3BO3", "Ka": 5.8e-10, "strong": False},
    "phenol":    {"name": "Phenol", "formula": "C6H5OH", "Ka": 1.0e-10, "strong": False},
}
BASES = {
    "naoh":      {"name": "Sodium hydroxide", "formula": "NaOH", "Kb": 1.0e6, "strong": True},
    "koh":       {"name": "Potassium hydroxide", "formula": "KOH", "Kb": 1.0e6, "strong": True},
    "guanidine": {"name": "Guanidine", "formula": "HN=C(NH2)2", "Kb": 4.0e-1, "strong": False},
    "ethylenediamine": {"name": "Ethylenediamine (1st)", "formula": "C2H8N2", "Kb": 8.5e-5, "strong": False},
    "trimethylamine": {"name": "Trimethylamine", "formula": "(CH3)3N", "Kb": 6.3e-5, "strong": False},
    "methylamine": {"name": "Methylamine", "formula": "CH3NH2", "Kb": 4.4e-4, "strong": False},
    "carbonate": {"name": "Carbonate ion", "formula": "CO3^2-", "Kb": 2.1e-4, "strong": False},
    "glycine_base": {"name": "Glycine (as base, −NH2, pKa2 conj. acid)", "formula": "H2NCH2COO-", "Kb": 6.0e-5, "strong": False},
    "ammonia":   {"name": "Ammonia", "formula": "NH3", "Kb": 1.8e-5, "strong": False},
    "hydrazine": {"name": "Hydrazine", "formula": "N2H4", "Kb": 1.7e-6, "strong": False},
    "morpholine": {"name": "Morpholine", "formula": "C4H9NO", "Kb": 2.2e-6, "strong": False},
    "imidazole": {"name": "Imidazole", "formula": "C3H4N2", "Kb": 1.0e-7, "strong": False},
    "bicarbonate":{"name": "Bicarbonate ion", "formula": "HCO3-", "Kb": 2.3e-8, "strong": False},
    "hydroxylamine": {"name": "Hydroxylamine", "formula": "NH2OH", "Kb": 9.1e-9, "strong": False},
    "pyridine":  {"name": "Pyridine", "formula": "C5H5N", "Kb": 1.7e-9, "strong": False},
    "cyanide":   {"name": "Cyanide ion", "formula": "CN-", "Kb": 1.6e-5, "strong": False},
    "acetate":   {"name": "Acetate ion", "formula": "CH3COO-", "Kb": 5.6e-10, "strong": False},
    "benzoate":  {"name": "Benzoate ion", "formula": "C6H5COO-", "Kb": 1.6e-10, "strong": False},
    "formate":   {"name": "Formate ion", "formula": "HCOO-", "Kb": 5.6e-11, "strong": False},
    "fluoride":  {"name": "Fluoride ion", "formula": "F-", "Kb": 1.5e-11, "strong": False},
    "aniline":   {"name": "Aniline", "formula": "C6H5NH2", "Kb": 4.3e-10, "strong": False},
}

# Classic + Good's biological buffer systems: pKa at 25 °C, useful range (pKa±1),
# and what each is actually used for. pH = pKa + log([base]/[acid]) (Henderson–
# Hasselbalch) — the same equation as the weak-acid buffer() below, tabulated
# here for named systems that aren't simple single-Ka acids in the ACIDS table.
BUFFER_SYSTEMS = [
    {"id": "formate",    "name": "Formate", "pKa": 3.75, "range": [2.8, 4.8],
     "components": "formic acid / sodium formate", "use": "low-pH buffer, LC-MS mobile phases"},
    {"id": "citrate",    "name": "Citrate", "pKa": 4.76, "range": [3.0, 6.2],
     "components": "citric acid / sodium citrate", "use": "broad-range buffer; food & beverage acidity control"},
    {"id": "acetate",    "name": "Acetate", "pKa": 4.76, "range": [3.8, 5.8],
     "components": "acetic acid / sodium acetate", "use": "the textbook buffer; also DNA precipitation"},
    {"id": "mes",        "name": "MES (Good's buffer)", "pKa": 6.15, "range": [5.5, 6.7],
     "components": "2-(N-morpholino)ethanesulfonic acid", "use": "cell culture, low-pH enzyme assays"},
    {"id": "bicarbonate","name": "Bicarbonate (physiological)", "pKa": 6.1, "range": [5.1, 7.1],
     "components": "dissolved CO2 / HCO3-", "use": "blood pH buffering (open system with lungs venting CO2)"},
    {"id": "pipes",      "name": "PIPES (Good's buffer)", "pKa": 6.76, "range": [6.1, 7.5],
     "components": "piperazine-N,N′-bis(ethanesulfonic acid)", "use": "cell culture, cytoskeleton/microtubule buffers"},
    {"id": "phosphate",  "name": "Phosphate", "pKa": 7.21, "range": [6.2, 8.2],
     "components": "NaH2PO4 / Na2HPO4", "use": "PBS and most physiological buffers (pKa2)"},
    {"id": "mops",       "name": "MOPS (Good's buffer)", "pKa": 7.20, "range": [6.5, 7.9],
     "components": "3-(N-morpholino)propanesulfonic acid", "use": "RNA gel electrophoresis running buffer"},
    {"id": "tricine",    "name": "Tricine (Good's buffer)", "pKa": 8.05, "range": [7.4, 8.8],
     "components": "N-[tris(hydroxymethyl)methyl]glycine", "use": "SDS-PAGE (Tricine gels) for small proteins"},
    {"id": "tris",       "name": "Tris", "pKa": 8.06, "range": [7.0, 9.0],
     "components": "tris(hydroxymethyl)aminomethane / Tris·HCl", "use": "the workhorse molecular-biology buffer (TAE, TBE, SDS-PAGE)"},
    {"id": "hepes",      "name": "HEPES (Good's buffer)", "pKa": 7.48, "range": [6.8, 8.2],
     "components": "4-(2-hydroxyethyl)-1-piperazineethanesulfonic acid", "use": "cell culture media — minimal metal-ion/enzyme interference"},
    {"id": "bicine",     "name": "Bicine (Good's buffer)", "pKa": 8.35, "range": [7.6, 9.0],
     "components": "N,N-bis(2-hydroxyethyl)glycine", "use": "SDS-PAGE, protein crystallization"},
    {"id": "borate",     "name": "Borate", "pKa": 9.24, "range": [8.0, 10.0],
     "components": "boric acid / sodium borate", "use": "TBE electrophoresis buffer, contact-lens solutions"},
    {"id": "ammonia_buf","name": "Ammonia/ammonium", "pKa": 9.25, "range": [8.2, 10.2],
     "components": "NH3 / NH4Cl", "use": "classic basic buffer; gravimetric metal-hydroxide separations"},
    {"id": "glycine_buf","name": "Glycine (basic)", "pKa": 9.78, "range": [8.6, 10.6],
     "components": "glycine / glycine·HCl", "use": "SDS-PAGE running buffer (Laemmli system)"},
    {"id": "ches",       "name": "CHES (Good's buffer)", "pKa": 9.3, "range": [8.6, 10.0],
     "components": "N-cyclohexyl-2-aminoethanesulfonic acid", "use": "high-pH enzyme assays, capillary electrophoresis"},
    {"id": "caps",       "name": "CAPS (Good's buffer)", "pKa": 10.4, "range": [9.7, 11.1],
     "components": "N-cyclohexyl-3-aminopropanesulfonic acid", "use": "protein blotting/transfer at high pH"},
]


def _pka(ka):
    return round(-math.log10(ka), 2)


def list_acids():
    return [{"id": k, **v, "pKa": (None if v["strong"] else _pka(v["Ka"]))} for k, v in ACIDS.items()]


def list_bases():
    return [{"id": k, **v, "pKb": (None if v["strong"] else _pka(v["Kb"]))} for k, v in BASES.items()]


def ph_of_acid(ka: float, conc: float, strong: bool) -> float:
    if conc <= 0:
        return 7.0
    if strong:
        h = conc
    else:
        # Ka = x^2/(C-x)  ->  x^2 + Ka x - Ka C = 0
        h = (-ka + math.sqrt(ka * ka + 4 * ka * conc)) / 2
    h += KW / max(h, 1e-12)  # water contribution for very dilute
    return -math.log10(h)


def ph_of_base(kb: float, conc: float, strong: bool) -> float:
    if conc <= 0:
        return 7.0
    oh = conc if strong else (-kb + math.sqrt(kb * kb + 4 * kb * conc)) / 2
    oh += KW / max(oh, 1e-12)
    return 14.0 + math.log10(oh)


def analyze(species_id: str, conc: float, is_acid: bool) -> dict:
    table = ACIDS if is_acid else BASES
    if species_id not in table:
        raise ValueError("Unknown species")
    s = table[species_id]
    if is_acid:
        ph = ph_of_acid(s["Ka"], conc, s["strong"])
        k, klabel = s["Ka"], "Ka"
    else:
        ph = ph_of_base(s["Kb"], conc, s["strong"])
        k, klabel = s["Kb"], "Kb"
    h = 10 ** (-ph)
    oh = KW / h
    # fraction dissociated (weak only)
    if not s["strong"]:
        if is_acid:
            diss = ((-s["Ka"] + math.sqrt(s["Ka"] ** 2 + 4 * s["Ka"] * conc)) / 2) / conc
        else:
            diss = ((-s["Kb"] + math.sqrt(s["Kb"] ** 2 + 4 * s["Kb"] * conc)) / 2) / conc
    else:
        diss = 1.0
    return {
        "name": s["name"], "formula": s["formula"], "strong": s["strong"],
        klabel: s["Ka"] if is_acid else s["Kb"],
        "pK": (None if s["strong"] else _pka(k)),
        "concentration_M": conc, "pH": round(ph, 3), "pOH": round(14 - ph, 3),
        "H_conc": h, "OH_conc": oh,
        "percentDissociated": round(diss * 100, 2),
        "classification": ("acidic" if ph < 6.9 else "basic" if ph > 7.1 else "neutral"),
    }


def list_buffer_systems():
    return BUFFER_SYSTEMS


def buffer_system_ph(system_id: str, ratio_base_acid: float) -> dict:
    """pH of a named buffer system at a given [base]/[acid] ratio (Henderson–Hasselbalch)."""
    sys_ = next((b for b in BUFFER_SYSTEMS if b["id"] == system_id), None)
    if sys_ is None:
        raise ValueError("Unknown buffer system")
    if ratio_base_acid <= 0:
        raise ValueError("Ratio must be positive")
    ph = sys_["pKa"] + math.log10(ratio_base_acid)
    in_range = sys_["range"][0] <= ph <= sys_["range"][1]
    return {
        "system": sys_["name"], "components": sys_["components"], "use": sys_["use"],
        "pKa": sys_["pKa"], "ratio": ratio_base_acid, "pH": round(ph, 3),
        "usefulRange": sys_["range"], "inRange": in_range,
        "note": ("Within the useful buffering window (pKa ± 1)." if in_range else
                 "Outside pKa ± 1 — this system won't resist pH change well here."),
    }


def buffer(acid_id: str, conc_acid: float, conc_base: float) -> dict:
    """Henderson–Hasselbalch buffer from a weak acid and its conjugate base salt.

    pH = pKa + log([A-]/[HA]). Also reports buffer capacity β ≈ 2.303·C·(x)(1-x)
    where x is the fraction in base form.
    """
    if acid_id not in ACIDS or ACIDS[acid_id]["strong"]:
        raise ValueError("Choose a weak acid for a buffer")
    if conc_acid <= 0 or conc_base <= 0:
        raise ValueError("Both the acid and its conjugate base must be present")
    s = ACIDS[acid_id]
    pka = -math.log10(s["Ka"])
    ph = pka + math.log10(conc_base / conc_acid)
    ctot = conc_acid + conc_base
    x = conc_base / ctot
    beta = 2.303 * ctot * x * (1 - x)
    ratio = conc_base / conc_acid
    return {
        "acid": s["name"], "formula": s["formula"], "pKa": round(pka, 2),
        "conc_HA": conc_acid, "conc_A": conc_base, "ratio_A_HA": round(ratio, 3),
        "pH": round(ph, 3),
        "bufferCapacity": round(beta, 4),
        "effectiveRange": [round(pka - 1, 2), round(pka + 1, 2)],
        "inRange": abs(ph - pka) <= 1.0,
        "note": ("Well-buffered: within ±1 pH of pKa, where capacity is highest."
                 if abs(ph - pka) <= 1.0 else
                 "Outside the useful buffer window (pKa ± 1) — capacity is low here."),
    }


def titration(analyte_id: str, analyte_is_acid: bool, analyte_conc: float,
              analyte_vol_mL: float, titrant_conc: float, points: int = 120) -> dict:
    """Titration curve solved exactly at each added-volume point.

    Analyte is titrated with a strong titrant (strong base if analyte is acid,
    strong acid if analyte is base). The proton condition is solved for [H+] at
    each point by bisection on the exact charge-balance equation, so weak-acid
    buffering, the equivalence-point offset, and the strong-base tail all emerge
    from one equation rather than piecewise formulas.
    """
    table = ACIDS if analyte_is_acid else BASES
    if analyte_id not in table:
        raise ValueError("Unknown analyte")
    s = table[analyte_id]
    Ca0, Va = analyte_conc, analyte_vol_mL / 1000.0
    n_analyte = Ca0 * Va
    v_eq = n_analyte / titrant_conc  # L of titrant to reach equivalence
    v_max = v_eq * 2.2 if v_eq > 0 else 0.05

    Ka = s["Ka"] if analyte_is_acid else KW / s["Kb"]  # Ka of the acidic form
    strong = s["strong"]

    vols = sorted({v_max * i / points for i in range(points + 1)} |
                  {v_eq, v_eq / 2})  # exact equivalence & half-equivalence points
    curve = []
    ph_eq = half_eq_ph = None
    for Vt in vols:
        Vtot = Va + Vt
        # analytical concentrations in the mixed solution
        Ca = n_analyte / Vtot           # total analyte (all forms)
        Ct = titrant_conc * Vt / Vtot   # total strong titrant added

        if analyte_is_acid:
            # charge balance: [Na+](from base titrant)+[H+] = [OH-]+[A-]
            # [A-] = Ca * Ka/(Ka+[H+]) ; solve f([H+])=0
            def f(h):
                a_minus = Ca * (Ka / (Ka + h)) if not strong else Ca
                return Ct + h - KW / h - a_minus
            ph = _solve_ph(f)
        else:
            # base analyte titrated with strong acid; work with conjugate acid Ka
            def f(h):
                # fraction protonated of the base = h/(h+Ka_conj)... use Kb form
                Kb = s["Kb"]
                Kac = KW / Kb
                bh_plus = Ca * (h / (h + Kac)) if not strong else 0.0
                oh_from_strong_base = Ca if strong else 0.0
                # charge balance: [BH+]+[H+]+[cation none] = [OH-]+[Cl- from acid]
                return bh_plus + h + oh_from_strong_base - KW / h - Ct
            ph = _solve_ph(f)
        curve.append({"vol_mL": round(Vt * 1000, 3), "pH": round(ph, 3)})
        if Vt == v_eq:
            ph_eq = ph
        elif Vt == v_eq / 2:
            half_eq_ph = ph

    return {
        "analyte": s["name"], "formula": s["formula"], "strong": strong,
        "isAcid": analyte_is_acid,
        "equivalenceVol_mL": round(v_eq * 1000, 3),
        "equivalencePH": round(ph_eq, 2),
        "halfEquivalencePH": round(half_eq_ph, 2) if half_eq_ph else None,
        "pKa_at_half": (None if strong else round(-math.log10(s["Ka"]), 2)) if analyte_is_acid else None,
        "curve": curve,
        "titrant": "strong base (e.g. NaOH)" if analyte_is_acid else "strong acid (e.g. HCl)",
        "note": ("At the half-equivalence point pH = pKa — the buffer is at maximum capacity."
                 if analyte_is_acid and not strong else
                 "Strong–strong titration: the equivalence point sits at pH 7."),
    }


def _solve_ph(f, lo=1e-14, hi=1.0):
    """Bisection for [H+] where f changes sign; returns pH."""
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        # expand search toward the sign change
        hi = 10.0
        fhi = f(hi)
    for _ in range(80):
        mid = math.sqrt(lo * hi)  # geometric bisection (pH is log)
        fm = f(mid)
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    h = math.sqrt(lo * hi)
    return -math.log10(max(h, 1e-14))
