"""Virtual wet-lab bench: mix two reagents, get a grounded prediction.

The engine layers rules in priority order:
  1. hazard interlocks (real dangerous combinations are flagged, not simulated)
  2. indicator chemistry
  3. metal + acid (activity series)
  4. metal + salt displacement (activity series)
  5. acid + carbonate (CO₂ evolution)
  6. acid + base neutralization (with enthalpy)
  7. specific redox reactions (KMnO₄, H₂O₂ chemistry)
  8. double-displacement precipitation (solubility rules + Ksp table)
  9. no visible reaction

Ksp values at 25 °C from the CRC Handbook. Enthalpies are standard values.
"""
from __future__ import annotations

# ---------------------------------------------------------------- reagents

REAGENTS = {
    "agno3":   {"name": "Silver nitrate", "formula": "AgNO3", "state": "0.1 M solution", "color": "#eef2f5",
                "cation": "Ag+", "anion": "NO3-", "tags": ["salt"], "hazard": "Stains skin; toxic to aquatic life."},
    "nacl":    {"name": "Sodium chloride", "formula": "NaCl", "state": "0.1 M solution", "color": "#eef2f5",
                "cation": "Na+", "anion": "Cl-", "tags": ["salt"]},
    "ki":      {"name": "Potassium iodide", "formula": "KI", "state": "0.1 M solution", "color": "#f2f0e8",
                "cation": "K+", "anion": "I-", "tags": ["salt", "reducer"]},
    "pbno32":  {"name": "Lead(II) nitrate", "formula": "Pb(NO3)2", "state": "0.1 M solution", "color": "#eef2f5",
                "cation": "Pb2+", "anion": "NO3-", "tags": ["salt"], "hazard": "Lead is toxic — gloves on."},
    "cuso4":   {"name": "Copper(II) sulfate", "formula": "CuSO4", "state": "0.5 M solution", "color": "#4aa3df",
                "cation": "Cu2+", "anion": "SO4^2-", "tags": ["salt"]},
    "fecl3":   {"name": "Iron(III) chloride", "formula": "FeCl3", "state": "0.1 M solution", "color": "#d9a441",
                "cation": "Fe3+", "anion": "Cl-", "tags": ["salt", "oxidizer"]},
    "feso4":   {"name": "Iron(II) sulfate", "formula": "FeSO4", "state": "0.1 M solution", "color": "#cfe3c8",
                "cation": "Fe2+", "anion": "SO4^2-", "tags": ["salt", "reducer"]},
    "bacl2":   {"name": "Barium chloride", "formula": "BaCl2", "state": "0.1 M solution", "color": "#eef2f5",
                "cation": "Ba2+", "anion": "Cl-", "tags": ["salt"], "hazard": "Soluble barium salts are toxic."},
    "na2so4":  {"name": "Sodium sulfate", "formula": "Na2SO4", "state": "0.1 M solution", "color": "#eef2f5",
                "cation": "Na+", "anion": "SO4^2-", "tags": ["salt"]},
    "na2co3":  {"name": "Sodium carbonate", "formula": "Na2CO3", "state": "0.5 M solution", "color": "#eef2f5",
                "cation": "Na+", "anion": "CO3^2-", "tags": ["salt", "carbonate", "base-weak"]},
    "nahco3":  {"name": "Sodium bicarbonate (baking soda)", "formula": "NaHCO3", "state": "saturated solution", "color": "#f0f2f2",
                "cation": "Na+", "anion": "HCO3-", "tags": ["salt", "carbonate", "base-weak"]},
    "k2cro4":  {"name": "Potassium chromate", "formula": "K2CrO4", "state": "0.1 M solution", "color": "#f4d03f",
                "cation": "K+", "anion": "CrO4^2-", "tags": ["salt"], "hazard": "Cr(VI) is carcinogenic — demo only."},
    "cacl2":   {"name": "Calcium chloride", "formula": "CaCl2", "state": "0.5 M solution", "color": "#eef2f5",
                "cation": "Ca2+", "anion": "Cl-", "tags": ["salt"]},
    "naoh":    {"name": "Sodium hydroxide", "formula": "NaOH", "state": "1 M solution", "color": "#eef2f5",
                "cation": "Na+", "anion": "OH-", "tags": ["base-strong"], "hazard": "Caustic — burns skin and eyes."},
    "nh3":     {"name": "Ammonia solution", "formula": "NH3", "state": "1 M solution", "color": "#eef2f5",
                "cation": "NH4+", "anion": "OH-", "tags": ["base-weak-nh3"], "hazard": "Pungent vapour — fume hood."},
    "hcl":     {"name": "Hydrochloric acid", "formula": "HCl", "state": "1 M solution", "color": "#eef2f5",
                "cation": "H+", "anion": "Cl-", "tags": ["acid-strong"], "hazard": "Corrosive."},
    "h2so4":   {"name": "Sulfuric acid (dilute)", "formula": "H2SO4", "state": "0.5 M solution", "color": "#eef2f5",
                "cation": "H+", "anion": "SO4^2-", "tags": ["acid-strong"], "hazard": "Corrosive."},
    "vinegar": {"name": "Acetic acid (vinegar)", "formula": "CH3COOH", "state": "5% solution", "color": "#f5f0e6",
                "cation": "H+", "anion": "CH3COO-", "tags": ["acid-weak"], "ka": 1.8e-5},
    "kmno4":   {"name": "Potassium permanganate", "formula": "KMnO4", "state": "0.02 M solution", "color": "#7d3c98",
                "cation": "K+", "anion": "MnO4-", "tags": ["salt", "oxidizer-mno4"], "hazard": "Strong oxidizer; stains."},
    "h2o2":    {"name": "Hydrogen peroxide", "formula": "H2O2", "state": "3% solution", "color": "#eef6f8",
                "tags": ["peroxide"], "hazard": "Bleaches; keep off skin."},
    "bleach":  {"name": "Bleach (sodium hypochlorite)", "formula": "NaOCl", "state": "household, ~5%", "color": "#f0f6e8",
                "cation": "Na+", "anion": "OCl-", "tags": ["hypochlorite", "oxidizer"], "hazard": "NEVER mix with acids or ammonia."},
    "zn":      {"name": "Zinc metal", "formula": "Zn", "state": "granules", "color": "#9aa5ad",
                "tags": ["metal"], "activity": 4},
    "mg":      {"name": "Magnesium ribbon", "formula": "Mg", "state": "solid", "color": "#c9d1d4",
                "tags": ["metal"], "activity": 2},
    "fe":      {"name": "Iron nail", "formula": "Fe", "state": "solid", "color": "#8d8d8d",
                "tags": ["metal"], "activity": 5},
    "cu":      {"name": "Copper strip", "formula": "Cu", "state": "solid", "color": "#b87333",
                "tags": ["metal"], "activity": 8},
    "phph":    {"name": "Phenolphthalein", "formula": "C20H14O4", "state": "indicator drops", "color": "#f7f3f5",
                "tags": ["indicator-phph"]},
    "universal": {"name": "Universal indicator", "formula": "mixture", "state": "indicator drops", "color": "#7dcf6e",
                "tags": ["indicator-universal"]},
}

# metals the bench stocks, in activity-series order (most reactive first)
ACTIVITY_SERIES = ["K", "Ca", "Na", "Mg", "Al", "Zn", "Fe", "Pb", "H", "Cu", "Ag", "Au"]

# ------------------------------------------------- precipitate registry (CRC Ksp, 25 °C)

PRECIPITATES = {
    ("Ag+", "Cl-"):    {"formula": "AgCl",    "name": "silver chloride",   "color": "#f5f5f0", "colorName": "white, curdy",        "ksp": 1.77e-10},
    ("Ag+", "I-"):     {"formula": "AgI",     "name": "silver iodide",     "color": "#f4e04d", "colorName": "pale yellow",          "ksp": 8.52e-17},
    ("Ag+", "CO3^2-"): {"formula": "Ag2CO3",  "name": "silver carbonate",  "color": "#f0ead0", "colorName": "pale yellow",          "ksp": 8.46e-12},
    ("Ag+", "CrO4^2-"):{"formula": "Ag2CrO4", "name": "silver chromate",   "color": "#a93226", "colorName": "brick red",            "ksp": 1.12e-12},
    ("Ag+", "OH-"):    {"formula": "AgOH→Ag2O","name": "silver oxide",     "color": "#5d4e44", "colorName": "brown",                "ksp": 2.0e-8},
    ("Ag+", "SO4^2-"): {"formula": "Ag2SO4",  "name": "silver sulfate",    "color": "#f2f2ee", "colorName": "white (slight)",       "ksp": 1.2e-5},
    ("Pb2+", "I-"):    {"formula": "PbI2",    "name": "lead(II) iodide",   "color": "#f7dc2e", "colorName": "brilliant 'golden rain' yellow", "ksp": 9.8e-9},
    ("Pb2+", "Cl-"):   {"formula": "PbCl2",   "name": "lead(II) chloride", "color": "#f4f4f0", "colorName": "white (dissolves hot)","ksp": 1.7e-5},
    ("Pb2+", "SO4^2-"):{"formula": "PbSO4",   "name": "lead(II) sulfate",  "color": "#f4f4f0", "colorName": "white",                "ksp": 2.53e-8},
    ("Pb2+", "CrO4^2-"):{"formula": "PbCrO4", "name": "lead(II) chromate ('chrome yellow')", "color": "#f1c40f", "colorName": "vivid yellow", "ksp": 2.8e-13},
    ("Pb2+", "CO3^2-"):{"formula": "PbCO3",   "name": "lead(II) carbonate","color": "#f4f4f0", "colorName": "white",                "ksp": 7.4e-14},
    ("Pb2+", "OH-"):   {"formula": "Pb(OH)2", "name": "lead(II) hydroxide","color": "#f4f4f0", "colorName": "white",                "ksp": 1.43e-20},
    ("Ba2+", "SO4^2-"):{"formula": "BaSO4",   "name": "barium sulfate",    "color": "#f8f8f6", "colorName": "fine white",           "ksp": 1.08e-10},
    ("Ba2+", "CO3^2-"):{"formula": "BaCO3",   "name": "barium carbonate",  "color": "#f8f8f6", "colorName": "white",                "ksp": 2.58e-9},
    ("Ba2+", "CrO4^2-"):{"formula": "BaCrO4", "name": "barium chromate",   "color": "#f7dc6f", "colorName": "pale yellow",          "ksp": 1.17e-10},
    ("Ca2+", "CO3^2-"):{"formula": "CaCO3",   "name": "calcium carbonate (chalk)", "color": "#fbfbf8", "colorName": "milky white",  "ksp": 3.36e-9},
    ("Ca2+", "SO4^2-"):{"formula": "CaSO4",   "name": "calcium sulfate",   "color": "#fbfbf8", "colorName": "faint white (borderline)", "ksp": 4.93e-5},
    ("Cu2+", "OH-"):   {"formula": "Cu(OH)2", "name": "copper(II) hydroxide", "color": "#5dade2", "colorName": "pale blue, gelatinous", "ksp": 2.2e-20},
    ("Cu2+", "CO3^2-"):{"formula": "CuCO3·Cu(OH)2", "name": "basic copper carbonate", "color": "#48c9b0", "colorName": "blue-green", "ksp": 1.4e-10},
    ("Fe3+", "OH-"):   {"formula": "Fe(OH)3", "name": "iron(III) hydroxide", "color": "#a04000", "colorName": "rust-brown, gelatinous", "ksp": 2.79e-39},
    ("Fe2+", "OH-"):   {"formula": "Fe(OH)2", "name": "iron(II) hydroxide", "color": "#6e8b74", "colorName": "dirty green",          "ksp": 4.87e-17},
    ("Fe2+", "CO3^2-"):{"formula": "FeCO3",   "name": "iron(II) carbonate","color": "#d5dbd6", "colorName": "grey-white",           "ksp": 3.13e-11},
    ("Mg2+", "OH-"):   {"formula": "Mg(OH)2", "name": "magnesium hydroxide (milk of magnesia)", "color": "#f8f8f6", "colorName": "white", "ksp": 5.61e-12},
    ("Mg2+", "CO3^2-"):{"formula": "MgCO3",   "name": "magnesium carbonate","color": "#f8f8f6", "colorName": "white",               "ksp": 6.82e-6},
    ("Zn2+", "OH-"):   {"formula": "Zn(OH)2", "name": "zinc hydroxide",    "color": "#f4f6f6", "colorName": "white",                "ksp": 3.0e-17},
    ("Fe3+", "CO3^2-"):{"formula": "Fe(OH)3 + CO2", "name": "iron(III) hydroxide (carbonate hydrolyses)", "color": "#a04000", "colorName": "rust-brown with fizzing", "ksp": 2.79e-39},
}

_METAL_CATION = {"zn": ("Zn2+", "Zn²⁺"), "mg": ("Mg2+", "Mg²⁺"), "fe": ("Fe2+", "Fe²⁺"), "cu": ("Cu2+", "Cu²⁺")}
_SALT_METAL = {"Cu2+": "Cu", "Ag+": "Ag", "Pb2+": "Pb", "Fe2+": "Fe", "Fe3+": "Fe", "Zn2+": "Zn", "Mg2+": "Mg",
               "Na+": "Na", "K+": "K", "Ca2+": "Ca", "Ba2+": "Ba", "NH4+": None, "H+": "H"}
_ION_PRETTY = {"Ag+": "Ag⁺", "Na+": "Na⁺", "K+": "K⁺", "H+": "H⁺", "NH4+": "NH₄⁺", "Pb2+": "Pb²⁺",
               "Cu2+": "Cu²⁺", "Fe3+": "Fe³⁺", "Fe2+": "Fe²⁺", "Ba2+": "Ba²⁺", "Ca2+": "Ca²⁺",
               "Mg2+": "Mg²⁺", "Zn2+": "Zn²⁺", "Cl-": "Cl⁻", "I-": "I⁻", "NO3-": "NO₃⁻",
               "SO4^2-": "SO₄²⁻", "CO3^2-": "CO₃²⁻", "HCO3-": "HCO₃⁻", "OH-": "OH⁻",
               "CrO4^2-": "CrO₄²⁻", "CH3COO-": "CH₃COO⁻", "MnO4-": "MnO₄⁻", "OCl-": "OCl⁻"}


def list_reagents() -> list[dict]:
    return [{"id": k, **v} for k, v in REAGENTS.items()]


def _has(r, tag):
    return tag in r.get("tags", [])


def _result(rtype, equation, observation, explanation, visual, safety=None, kidLine=None):
    return {"reactionType": rtype, "equation": equation, "observation": observation,
            "explanation": explanation, "visual": visual, "safety": safety, "kidLine": kidLine}


def mix(id_a: str, id_b: str) -> dict:
    if id_a not in REAGENTS or id_b not in REAGENTS:
        raise ValueError("Unknown reagent id")
    if id_a == id_b:
        return _result("none", "—", "You poured the same thing into itself. Still the same thing.",
                       "Mixing identical solutions changes nothing but the volume.",
                       {"color": REAGENTS[id_a]["color"], "precipitate": None, "gas": None, "deltaT": 0})
    a, b = REAGENTS[id_a], REAGENTS[id_b]

    # 1 — hazard interlocks (never render these as fun)
    ha = _hazard_combo(id_a, id_b, a, b)
    if ha:
        return ha

    # 2 — indicators
    for ind, other in ((a, b), (b, a)):
        if _has(ind, "indicator-phph") or _has(ind, "indicator-universal"):
            return _indicator(ind, other)

    # 3 — metal + acid
    for m, other, mid in ((a, b, id_a), (b, a, id_b)):
        if _has(m, "metal") and (_has(other, "acid-strong") or _has(other, "acid-weak")):
            return _metal_acid(mid, m, other)

    # 4 — metal + salt displacement
    for m, other, mid in ((a, b, id_a), (b, a, id_b)):
        if _has(m, "metal") and _has(other, "salt"):
            r = _metal_salt(mid, m, other)
            if r:
                return r

    # 5 — acid + carbonate
    for acid, other in ((a, b), (b, a)):
        if (_has(acid, "acid-strong") or _has(acid, "acid-weak")) and _has(other, "carbonate"):
            return _acid_carbonate(acid, other)

    # 6 — acid + base
    for acid, base in ((a, b), (b, a)):
        acid_t = _has(acid, "acid-strong") or _has(acid, "acid-weak")
        base_t = _has(base, "base-strong") or _has(base, "base-weak-nh3")
        if acid_t and base_t:
            return _neutralization(acid, base)

    # 7 — specific redox
    r = _redox_specials(id_a, id_b, a, b)
    if r:
        return r

    # 8 — precipitation (double displacement)
    r = _precipitation(a, b)
    if r:
        return r

    # 9 — nothing
    mixed = _blend(a.get("color", "#eef2f5"), b.get("color", "#eef2f5"))
    return _result("none", "no reaction",
                   "The solutions mix; the color just blends. All possible products stay dissolved.",
                   "Every candidate product here is a soluble, stable species, so the ions simply "
                   "share the beaker (they're 'spectator ions').",
                   {"color": mixed, "precipitate": None, "gas": None, "deltaT": 0},
                   kidLine="They just made friends and floated around together. Not every mix goes boom!")


# ---------------------------------------------------------------- rule bodies

def _hazard_combo(id_a, id_b, a, b):
    pair = {id_a, id_b}
    if "bleach" in pair and ({"hcl", "h2so4", "vinegar"} & pair):
        return _result("HAZARD — not simulated",
                       "NaOCl + 2HCl → Cl₂(g)↑ + NaCl + H₂O",
                       "⚠️ Interlock engaged. Mixing bleach with acid releases chlorine gas.",
                       "Hypochlorite plus acid liberates Cl₂, a choking, toxic gas that damages lungs "
                       "at very low concentrations. This is one of the most common real household "
                       "poisoning accidents. The virtual bench refuses to run it — and so should you.",
                       {"color": "#c8d6ac", "precipitate": None, "gas": None, "deltaT": 0, "hazard": True},
                       safety="NEVER mix bleach with any acid, ever — including vinegar and toilet-bowl cleaners.")
    if "bleach" in pair and "nh3" in pair:
        return _result("HAZARD — not simulated",
                       "NaOCl + NH₃ → NH₂Cl (chloramine) + NaOH",
                       "⚠️ Interlock engaged. Bleach plus ammonia forms toxic chloramine vapours.",
                       "Chloramines attack the eyes and respiratory tract. Bleach + glass cleaner "
                       "(which often contains ammonia) is the classic accidental version of this mix.",
                       {"color": "#dfe8d9", "precipitate": None, "gas": None, "deltaT": 0, "hazard": True},
                       safety="Never combine cleaning products. Ventilate and leave if you smell sharp chlorine odours.")
    if "kmno4" in pair and "h2so4" in pair:
        return _result("HAZARD — not simulated",
                       "2KMnO₄ + H₂SO₄(conc.) → Mn₂O₇ + K₂SO₄ + H₂O",
                       "⚠️ Interlock engaged. Permanganate + concentrated sulfuric acid can form Mn₂O₇, an explosive oil.",
                       "Manganese heptoxide detonates on contact with organics. Dilute-acid permanganate "
                       "titrations are fine; the concentrated mix is not.",
                       {"color": "#7d3c98", "precipitate": None, "gas": None, "deltaT": 0, "hazard": True},
                       safety="Acidify permanganate only with dilute acid, never concentrated H₂SO₄.")
    return None


def _indicator(ind, other):
    uni = _has(ind, "indicator-universal")
    if _has(other, "acid-strong"):
        ph, color = 0.5, "#e74c3c"
    elif _has(other, "acid-weak"):
        ph, color = 2.9, "#eb984e"
    elif _has(other, "base-strong"):
        ph, color = 13.5, "#8e44ad"
    elif _has(other, "base-weak-nh3"):
        ph, color = 11.1, "#2e86c1"
    elif _has(other, "carbonate"):
        ph, color = 10.5 if other["formula"] == "Na2CO3" else 8.3, "#48c9b0"
    else:
        ph, color = 7.0, "#7dcf6e"
    if not uni:  # phenolphthalein: colorless below ~8.2, pink/magenta 8.2–10+
        color = "#e91e63" if ph >= 8.2 else _blend(other.get("color", "#eef2f5"), "#f7f3f5")
        obs = ("Vivid pink! Phenolphthalein turns magenta above pH ≈ 8.2."
               if ph >= 8.2 else "Stays colorless — phenolphthalein only shows itself in base (pH > 8.2).")
    else:
        obs = f"Universal indicator settles at pH ≈ {ph:g}."
    return _result("indicator", f"indicator + {other['formula']}", obs,
                   "Indicators are weak acids whose protonated and deprotonated forms have different "
                   "colors; the ratio of the two forms — set by the pH — sets the hue you see.",
                   {"color": color, "precipitate": None, "gas": None, "deltaT": 0, "pH": ph},
                   kidLine="Indicator = a color spy that tattles on how sour or soapy a liquid is!")


def _metal_acid(mid, m, acid):
    sym = m["formula"]
    if sym == "Cu":
        return _result("none", "Cu + HCl → no reaction",
                       "Nothing. The copper strip just sits there looking handsome.",
                       "Copper sits below hydrogen in the activity series (E°(Cu²⁺/Cu) = +0.34 V > 0), "
                       "so it cannot reduce H⁺ to H₂. Only oxidizing acids like nitric attack copper.",
                       {"color": acid.get("color", "#eef2f5"), "precipitate": None, "gas": None, "deltaT": 0},
                       kidLine="Copper is too chill to fight the acid. It just chills.")
    vigor = {"Mg": ("furious fizzing — the ribbon skates around on a cushion of bubbles", 9.0),
             "Zn": ("steady streams of bubbles from the metal surface", 4.0),
             "Fe": ("slow, lazy bubbling that builds as the oxide layer dissolves", 1.5)}[sym]
    salt = {"Mg": "MgCl₂", "Zn": "ZnCl₂", "Fe": "FeCl₂"}[sym] if acid["formula"] in ("HCl", "CH3COOH") else \
           {"Mg": "MgSO₄", "Zn": "ZnSO₄", "Fe": "FeSO₄"}[sym]
    eq = f"{sym} + 2H⁺ → {sym}²⁺ + H₂(g)↑"
    return _result("single displacement (metal + acid)", eq,
                   f"{vigor[0].capitalize()}. The gas pops with a squeaky bark at a lit splint — hydrogen.",
                   f"{sym} sits above hydrogen in the activity series, so it donates electrons to H⁺, "
                   f"which pairs up and leaves as H₂ gas. The metal dissolves as {salt}. "
                   "The squeaky-pop test is the classic bench identification for hydrogen.",
                   {"color": acid.get("color", "#eef2f5"), "precipitate": None,
                    "gas": {"name": "H₂", "rate": vigor[1]}, "deltaT": +vigor[1]},
                   safety="Hydrogen is flammable — no flames near the beaker mouth.",
                   kidLine="The metal gives the acid its electrons and the acid burps hydrogen bubbles!")


def _metal_salt(mid, m, salt):
    m_sym = m["formula"]
    cat = salt.get("cation")
    target = _SALT_METAL.get(cat)
    if not target or target == m_sym:
        return None
    try:
        if ACTIVITY_SERIES.index(m_sym) < ACTIVITY_SERIES.index(target):
            specials = {
                ("Zn", "Cu"): ("The blue color drains away as fuzzy red-brown copper grows on the zinc.",
                               "Zn + Cu²⁺ → Zn²⁺ + Cu(s)", "#d5e8f0", "#b87333"),
                ("Mg", "Cu"): ("Blue fades fast; a dark copper coat forms on the bright ribbon, beaker warms.",
                               "Mg + Cu²⁺ → Mg²⁺ + Cu(s)", "#e3eef4", "#b87333"),
                ("Fe", "Cu"): ("The nail turns rose-gold as copper plates out; the blue slowly gives way to pale green Fe²⁺.",
                               "Fe + Cu²⁺ → Fe²⁺ + Cu(s)", "#cfe3c8", "#b87333"),
                ("Cu", "Ag"): ("Glittering silver needles sprout on the copper as the solution turns Cu²⁺-blue — the classic 'silver tree'.",
                               "Cu + 2Ag⁺ → Cu²⁺ + 2Ag(s)", "#9ecfe8", "#d9d9d9"),
                ("Zn", "Pb"): ("Grey lead crystals slowly feather out on the zinc surface.",
                               "Zn + Pb²⁺ → Zn²⁺ + Pb(s)", "#eef2f5", "#8a8d91"),
                ("Zn", "Ag"): ("Silver fur coats the zinc almost immediately.",
                               "Zn + 2Ag⁺ → Zn²⁺ + 2Ag(s)", "#eef2f5", "#d9d9d9"),
                ("Mg", "Ag"): ("A rush of silver crystals coats the ribbon.",
                               "Mg + 2Ag⁺ → Mg²⁺ + 2Ag(s)", "#eef2f5", "#d9d9d9"),
                ("Fe", "Ag"): ("Silver slowly plates onto the nail.",
                               "Fe + 2Ag⁺ → Fe²⁺ + 2Ag(s)", "#eef2f5", "#d9d9d9"),
            }
            key = (m_sym, target)
            if key in specials:
                obs, eq, color, dep = specials[key]
            else:
                obs = f"{target} metal slowly deposits on the {m_sym} surface."
                eq = f"{m_sym} + {_ION_PRETTY.get(cat, cat)} → {m_sym} ions + {target}(s)"
                color, dep = "#eef2f5", "#999999"
            return _result("single displacement (metal + salt)", eq, obs,
                           f"{m_sym} is more reactive (higher in the activity series) than {target}, so it "
                           f"pushes {target} out of solution by handing over its electrons — a redox reaction "
                           "you can watch happen as metal crystals grow.",
                           {"color": color, "precipitate": {"color": dep, "name": f"{target} metal deposit"},
                            "gas": None, "deltaT": 1.0},
                           kidLine=f"{m_sym} says 'my turn to swim!' and kicks {target} out of the water — "
                                   f"so {target} turns back into shiny metal!")
        else:
            return _result("none", f"{m_sym} + {salt['formula']} → no reaction",
                           f"Nothing happens — {m_sym} can't displace {target}.",
                           f"{m_sym} is below {target} in the activity series, so it can't push it out of solution.",
                           {"color": salt.get("color", "#eef2f5"), "precipitate": None, "gas": None, "deltaT": 0},
                           kidLine=f"{m_sym} is not strong enough to steal {target}'s spot. No show today!")
    except ValueError:
        return None


def _acid_carbonate(acid, carb):
    bicarb = carb["formula"] == "NaHCO3"
    if acid["formula"] == "CH3COOH" and bicarb:
        eq = "CH3COOH + NaHCO3 → CH3COONa + H2O + CO2(g)↑"
        obs = ("Instant enthusiastic fizz — the baking-soda-and-vinegar volcano. "
               "Foam of CO₂ bubbles rises, then settles.")
    else:
        eq = (f"{acid['formula']} + {carb['formula']} → salt + H2O + CO2(g)↑")
        obs = "Vigorous fizzing; the gas turns limewater milky — that's CO₂."
    return _result("acid + carbonate", eq, obs,
                   "Carbonate and bicarbonate ions grab protons to form carbonic acid (H₂CO₃), which is "
                   "unstable and immediately splits into water and carbon dioxide gas. The fizz is the "
                   "escape of that CO₂. Slightly endothermic for baking soda + vinegar — the beaker "
                   "actually gets a touch colder.",
                   {"color": _blend(acid.get("color", "#eef2f5"), carb.get("color", "#eef2f5")),
                    "precipitate": None, "gas": {"name": "CO₂", "rate": 6.0}, "deltaT": -1.5},
                   kidLine="Acid + baking soda = a bubble party! The fizz is carbon dioxide escaping.")


def _neutralization(acid, base):
    strong_a = _has(acid, "acid-strong")
    strong_b = _has(base, "base-strong")
    if strong_a and strong_b:
        ph, dH = 7.0, -57.1
        note = ("Strong acid + strong base: the net ionic equation is just "
                "H⁺ + OH⁻ → H₂O, releasing 57.1 kJ per mole of water formed.")
    elif not strong_a and strong_b:
        ph, dH = 8.9, -56.1
        note = ("Weak acid + strong base: at the equivalence point the acetate ion left behind is a weak "
                "base, so the solution ends slightly basic (pH ≈ 8.9 for 0.1 M acetate).")
    elif strong_a and not strong_b:
        ph, dH = 5.3, -52.2
        note = ("Strong acid + weak base: the ammonium ion formed is weakly acidic, "
                "so the endpoint sits slightly acid (pH ≈ 5.3).")
    else:
        ph, dH = 7.0, -50.0
        note = "Weak acid + weak base — endpoint pH depends on the Ka/Kb balance."
    return _result("neutralization", f"{acid['formula']} + {base['formula']} → salt + H₂O",
                   f"No drama to the eye, but the beaker warms noticeably. Final pH ≈ {ph:g}.",
                   note + " All neutralizations are exothermic — the temperature rise is the visible clue.",
                   {"color": "#eef2f5", "precipitate": None, "gas": None,
                    "deltaT": round(-dH / 8, 1), "pH": ph},
                   safety="Add acid to water, never water to acid, when diluting.",
                   kidLine="Sour + soapy = plain salty water, plus a little cozy warmth!")


def _redox_specials(id_a, id_b, a, b):
    pair = {id_a, id_b}
    if pair == {"kmno4", "h2o2"}:
        return _result("redox (permanganate + peroxide)",
                       "2MnO₄⁻ + 5H₂O₂ + 6H⁺ → 2Mn²⁺ + 5O₂(g)↑ + 8H₂O",
                       "The intense purple vanishes to nearly colorless while the mixture fizzes with oxygen.",
                       "Permanganate (Mn⁷⁺, deep purple) is reduced to Mn²⁺ (almost colorless) while peroxide "
                       "is oxidized to O₂. Decolorizing KMnO₄ is a classic test for reducing agents.",
                       {"color": "#f8e8ec", "precipitate": None, "gas": {"name": "O₂", "rate": 4.0}, "deltaT": 3.0},
                       kidLine="The purple potion loses its color and burps oxygen bubbles — magic that's real!")
    if pair == {"kmno4", "feso4"}:
        return _result("redox (permanganate + iron(II))",
                       "MnO₄⁻ + 5Fe²⁺ + 8H⁺ → Mn²⁺ + 5Fe³⁺ + 4H₂O",
                       "Purple drains to a faint amber as Fe²⁺ becomes Fe³⁺ — the exact reaction used in redox titrations.",
                       "Each permanganate ion oxidizes five iron(II) ions. Because the endpoint is 'first "
                       "permanent pink', permanganate is its own indicator in titration.",
                       {"color": "#e8c9a0", "precipitate": None, "gas": None, "deltaT": 1.0},
                       kidLine="The purple juice turns the green iron water orange — a color-swap battle!")
    if pair == {"kmno4", "ki"}:
        return _result("redox (permanganate + iodide)",
                       "2MnO₄⁻ + 10I⁻ + 16H⁺ → 2Mn²⁺ + 5I₂ + 8H₂O",
                       "Purple gives way to the unmistakable brown of iodine.",
                       "Iodide is oxidized to elemental iodine (brown in solution); permanganate is reduced to Mn²⁺.",
                       {"color": "#8a5a2b", "precipitate": None, "gas": None, "deltaT": 1.0},
                       kidLine="Purple + clear = brown! The invisible iodine gets unmasked.")
    if pair == {"h2o2", "ki"}:
        return _result("catalytic decomposition",
                       "2H₂O₂ --(I⁻ catalyst)--> 2H₂O + O₂(g)↑",
                       "Steady oxygen froth — with soap this is 'elephant toothpaste'. The iodide is not used up.",
                       "Iodide catalyzes peroxide decomposition via an I⁻/IO⁻ shuttle: it accelerates the "
                       "reaction ~2000-fold but comes out unchanged, the defining mark of a catalyst.",
                       {"color": "#f6efc8", "precipitate": None, "gas": {"name": "O₂", "rate": 7.0}, "deltaT": 4.0},
                       safety="The real demo gets hot and splatters — goggles on.",
                       kidLine="A tiny helper (the catalyst) makes the peroxide explode into foam, but never gets tired!")
    if pair == {"fecl3", "ki"}:
        return _result("redox (iron(III) + iodide)",
                       "2Fe³⁺ + 2I⁻ → 2Fe²⁺ + I₂",
                       "The yellow solution deepens to iodine brown.",
                       "Fe³⁺ (E° = +0.77 V) is a strong enough oxidant to strip electrons from iodide "
                       "(E°(I₂/I⁻) = +0.54 V) — you can predict this straight from the potentials table.",
                       {"color": "#8a5a2b", "precipitate": None, "gas": None, "deltaT": 0.5},
                       kidLine="Yellow water turns brown — iron steals electrons from iodide!")
    if pair == {"cuso4", "nh3"}:
        return _result("complexation",
                       "Cu²⁺ + 4NH₃ → [Cu(NH₃)₄]²⁺  (after Cu(OH)₂ first forms, then dissolves)",
                       "First a pale-blue cloud, then — with more ammonia — it dissolves into a spectacular royal blue.",
                       "Ammonia first precipitates Cu(OH)₂, then excess ammonia coordinates the copper as the "
                       "deep-blue tetraamminecopper(II) complex. A two-act show in one beaker.",
                       {"color": "#1a5fb4", "precipitate": None, "gas": None, "deltaT": 0.5},
                       kidLine="The blue gets SO much bluer — copper puts on its royal cape!")
    return None


def _precipitation(a, b):
    combos = []
    for c_owner, an_owner in ((a, b), (b, a)):
        cat, an = c_owner.get("cation"), an_owner.get("anion")
        if cat and an and (cat, an) in PRECIPITATES:
            combos.append(((cat, an), PRECIPITATES[(cat, an)]))
    if not combos:
        return None
    # lowest-Ksp product dominates the observation
    (cat, an), p = min(combos, key=lambda x: x[1]["ksp"])
    eq = f"{_ION_PRETTY.get(cat, cat)}(aq) + {_ION_PRETTY.get(an, an)}(aq) → {p['formula']}(s)↓"
    fizz = "fizzing" in p["colorName"]
    return _result("precipitation (double displacement)", eq,
                   f"A {p['colorName']} precipitate of {p['name']} appears the instant the solutions meet.",
                   f"The ion product [{_ION_PRETTY.get(cat, cat)}][{_ION_PRETTY.get(an, an)}] exceeds the "
                   f"solubility product (Ksp = {p['ksp']:.3g} at 25 °C), so the solid crashes out until the "
                   "solution is back at saturation. The other ion pairs stay dissolved as spectators.",
                   {"color": _blend(a.get("color", "#eef2f5"), b.get("color", "#eef2f5")),
                    "precipitate": {"color": p["color"], "name": p["name"], "ksp": p["ksp"]},
                    "gas": {"name": "CO₂", "rate": 2.0} if fizz else None, "deltaT": 0},
                   kidLine=f"Two clear waters make a {p['colorName'].split(',')[0]} snowstorm in the beaker!")


def _blend(c1: str, c2: str) -> str:
    def rgb(c):
        return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    r1, g1, b1 = rgb(c1); r2, g2, b2 = rgb(c2)
    return f"#{(r1+r2)//2:02x}{(g1+g2)//2:02x}{(b1+b2)//2:02x}"
