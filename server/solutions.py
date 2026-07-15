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
    "acetic":    {"name": "Acetic acid", "formula": "CH3COOH", "Ka": 1.8e-5, "strong": False},
    "formic":    {"name": "Formic acid", "formula": "HCOOH", "Ka": 1.8e-4, "strong": False},
    "benzoic":   {"name": "Benzoic acid", "formula": "C6H5COOH", "Ka": 6.3e-5, "strong": False},
    "citric":    {"name": "Citric acid (1st)", "formula": "C6H8O7", "Ka": 7.4e-4, "strong": False},
    "carbonic":  {"name": "Carbonic acid (1st)", "formula": "H2CO3", "Ka": 4.3e-7, "strong": False},
    "phosphoric":{"name": "Phosphoric acid (1st)", "formula": "H3PO4", "Ka": 7.5e-3, "strong": False},
    "hf":        {"name": "Hydrofluoric acid", "formula": "HF", "Ka": 6.6e-4, "strong": False},
    "hcn":       {"name": "Hydrocyanic acid", "formula": "HCN", "Ka": 6.2e-10, "strong": False},
    "lactic":    {"name": "Lactic acid", "formula": "C3H6O3", "Ka": 1.4e-4, "strong": False},
}
BASES = {
    "naoh":      {"name": "Sodium hydroxide", "formula": "NaOH", "Kb": 1.0e6, "strong": True},
    "koh":       {"name": "Potassium hydroxide", "formula": "KOH", "Kb": 1.0e6, "strong": True},
    "ammonia":   {"name": "Ammonia", "formula": "NH3", "Kb": 1.8e-5, "strong": False},
    "methylamine":{"name": "Methylamine", "formula": "CH3NH2", "Kb": 4.4e-4, "strong": False},
    "pyridine":  {"name": "Pyridine", "formula": "C5H5N", "Kb": 1.7e-9, "strong": False},
    "aniline":   {"name": "Aniline", "formula": "C6H5NH2", "Kb": 4.3e-10, "strong": False},
    "bicarbonate":{"name": "Bicarbonate ion", "formula": "HCO3-", "Kb": 2.3e-8, "strong": False},
}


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
