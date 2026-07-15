"""Coordination chemistry: complex builder with real geometries, colors,
crystal-field theory, IUPAC naming, and formation constants (Kf) so complex
formation has an actual computable yield.

Kf values (25 °C) and colors from standard inorganic references (CRC /
Miessler & Tarr). Spectrochemical series is the canonical teaching order.
"""
from __future__ import annotations

import math

SPECTROCHEMICAL = ["I⁻", "Br⁻", "S₂O₃²⁻", "SCN⁻", "Cl⁻", "N₃⁻", "F⁻", "OAc⁻", "OH⁻",
                   "CO₃²⁻", "ox²⁻", "H₂O", "NCS⁻", "py", "NH₃", "en", "gly⁻",
                   "bipy", "phen", "NO₂⁻", "CN⁻", "CO"]

METALS = {
    "fe2": {"symbol": "Fe", "charge": 2, "name": "iron(II)",   "d": 6, "color": "#8fbf9f"},
    "fe3": {"symbol": "Fe", "charge": 3, "name": "iron(III)",  "d": 5, "color": "#d9a441"},
    "cu2": {"symbol": "Cu", "charge": 2, "name": "copper(II)", "d": 9, "color": "#4aa3df"},
    "co3": {"symbol": "Co", "charge": 3, "name": "cobalt(III)","d": 6, "color": "#e8a33d"},
    "co2": {"symbol": "Co", "charge": 2, "name": "cobalt(II)", "d": 7, "color": "#e88fb0"},
    "ni2": {"symbol": "Ni", "charge": 2, "name": "nickel(II)", "d": 8, "color": "#7fbf7f"},
    "cr3": {"symbol": "Cr", "charge": 3, "name": "chromium(III)", "d": 3, "color": "#8f9fdf"},
    "zn2": {"symbol": "Zn", "charge": 2, "name": "zinc(II)",   "d": 10, "color": "#e8e8e8"},
    "ag1": {"symbol": "Ag", "charge": 1, "name": "silver(I)",  "d": 10, "color": "#dcdcdc"},
    "pt2": {"symbol": "Pt", "charge": 2, "name": "platinum(II)", "d": 8, "color": "#f0e6c8"},
    "mn2": {"symbol": "Mn", "charge": 2, "name": "manganese(II)", "d": 5, "color": "#f4c2d0"},
    "ca2": {"symbol": "Ca", "charge": 2, "name": "calcium(II)", "d": 0, "color": "#f0f0f0"},
    "mg2": {"symbol": "Mg", "charge": 2, "name": "magnesium(II)", "d": 0, "color": "#f0f0f0"},
    "ti3": {"symbol": "Ti", "charge": 3, "name": "titanium(III)", "d": 1, "color": "#9f6fdf"},
    "ti4": {"symbol": "Ti", "charge": 4, "name": "titanium(IV)", "d": 0, "color": "#f0f0f0"},
    "v2":  {"symbol": "V",  "charge": 2, "name": "vanadium(II)", "d": 3, "color": "#7a5adf"},
    "v3":  {"symbol": "V",  "charge": 3, "name": "vanadium(III)", "d": 2, "color": "#5a8f5a"},
    "pd2": {"symbol": "Pd", "charge": 2, "name": "palladium(II)", "d": 8, "color": "#c85a3a"},
    "ru2": {"symbol": "Ru", "charge": 2, "name": "ruthenium(II)", "d": 6, "color": "#e2723a"},
    "ru3": {"symbol": "Ru", "charge": 3, "name": "ruthenium(III)", "d": 5, "color": "#c9a227"},
    "rh3": {"symbol": "Rh", "charge": 3, "name": "rhodium(III)", "d": 6, "color": "#e8503a"},
    "ir3": {"symbol": "Ir", "charge": 3, "name": "iridium(III)", "d": 6, "color": "#8a2a20"},
    "cd2": {"symbol": "Cd", "charge": 2, "name": "cadmium(II)", "d": 10, "color": "#eeeeee"},
    "hg2": {"symbol": "Hg", "charge": 2, "name": "mercury(II)", "d": 10, "color": "#eeeeee"},
    "au1": {"symbol": "Au", "charge": 1, "name": "gold(I)", "d": 10, "color": "#f5e6a8"},
    "au3": {"symbol": "Au", "charge": 3, "name": "gold(III)", "d": 8, "color": "#f5c542"},
}

LIGANDS = {
    "h2o": {"formula": "H₂O",  "name": "aqua",    "charge": 0,  "denticity": 1, "field": "weak-mid"},
    "nh3": {"formula": "NH₃",  "name": "ammine",  "charge": 0,  "denticity": 1, "field": "mid-strong"},
    "cl":  {"formula": "Cl⁻",  "name": "chlorido","charge": -1, "denticity": 1, "field": "weak"},
    "cn":  {"formula": "CN⁻",  "name": "cyanido", "charge": -1, "denticity": 1, "field": "strong"},
    "oh":  {"formula": "OH⁻",  "name": "hydroxido","charge": -1,"denticity": 1, "field": "weak"},
    "scn": {"formula": "SCN⁻", "name": "thiocyanato", "charge": -1, "denticity": 1, "field": "weak"},
    "en":  {"formula": "en",   "name": "ethylenediamine", "charge": 0, "denticity": 2, "field": "mid-strong"},
    "edta":{"formula": "EDTA⁴⁻","name": "edta",   "charge": -4, "denticity": 6, "field": "mid"},
    "bipy":{"formula": "bipy", "name": "bipyridine", "charge": 0, "denticity": 2, "field": "strong"},
    "phen":{"formula": "phen", "name": "phenanthroline", "charge": 0, "denticity": 2, "field": "strong"},
    "ox":  {"formula": "ox²⁻", "name": "oxalato", "charge": -2, "denticity": 2, "field": "mid"},
    "gly": {"formula": "gly⁻", "name": "glycinato", "charge": -1, "denticity": 2, "field": "mid-strong"},
    "s2o3":{"formula": "S₂O₃²⁻","name": "thiosulfato", "charge": -2, "denticity": 1, "field": "mid"},
    "carbonyl": {"formula": "CO", "name": "carbonyl", "charge": 0, "denticity": 1, "field": "strong"},
    "f":   {"formula": "F⁻",  "name": "fluorido", "charge": -1, "denticity": 1, "field": "weak"},
    "br":  {"formula": "Br⁻", "name": "bromido",  "charge": -1, "denticity": 1, "field": "weak"},
    "i":   {"formula": "I⁻",  "name": "iodido",   "charge": -1, "denticity": 1, "field": "weak"},
    "n3":  {"formula": "N₃⁻", "name": "azido",    "charge": -1, "denticity": 1, "field": "weak-mid"},
    "carb":{"formula": "CO₃²⁻","name": "carbonato","charge": -2, "denticity": 2, "field": "weak"},
    "oac": {"formula": "OAc⁻","name": "acetato",  "charge": -1, "denticity": 1, "field": "weak"},
    "py":  {"formula": "py",  "name": "pyridine",  "charge": 0, "denticity": 1, "field": "mid-strong"},
    "no2": {"formula": "NO₂⁻","name": "nitrito",  "charge": -1, "denticity": 1, "field": "strong"},
}

# Known real complexes: (metal, ligand) -> details. logKf = overall β for the
# complex shown. Colors are the observed solution colors.
COMPLEXES = {
    ("cu2", "nh3"): {"formula": "[Cu(NH₃)₄]²⁺", "n_ligands": 4, "geometry": "square planar (Jahn–Teller distorted octahedral)",
                     "color": "#1a4fd6", "colorName": "deep royal blue", "logKf": 13.3,
                     "note": "The classic deep-blue test for copper(II)."},
    ("cu2", "h2o"): {"formula": "[Cu(H₂O)₆]²⁺", "n_ligands": 6, "geometry": "octahedral (distorted)",
                     "color": "#67b7e8", "colorName": "pale blue", "logKf": 0.0,
                     "note": "The resting state of Cu²⁺ in water — the reference for Kf."},
    ("cu2", "cl"):  {"formula": "[CuCl₄]²⁻", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#c8d44a", "colorName": "yellow-green", "logKf": 5.6,
                     "note": "Add conc. HCl to blue Cu²⁺ and watch it turn green-yellow — a classic equilibrium demo."},
    ("fe3", "scn"): {"formula": "[Fe(SCN)]²⁺", "n_ligands": 1, "geometry": "octahedral (aqua elsewhere)",
                     "color": "#a01414", "colorName": "blood red", "logKf": 3.0,
                     "note": "The blood-red thiocyanate test for Fe³⁺."},
    ("fe3", "cn"):  {"formula": "[Fe(CN)₆]³⁻", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#d9c23d", "colorName": "yellow", "logKf": 43.6,
                     "note": "Ferricyanide — strong-field, low-spin d⁵."},
    ("fe2", "cn"):  {"formula": "[Fe(CN)₆]⁴⁻", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#e8e07a", "colorName": "pale yellow", "logKf": 36.9,
                     "note": "Ferrocyanide; with Fe³⁺ it forms Prussian blue."},
    ("co3", "nh3"): {"formula": "[Co(NH₃)₆]³⁺", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#e8a33d", "colorName": "yellow-orange", "logKf": 35.2,
                     "note": "Werner's foundational complex — the birth of coordination theory."},
    ("co2", "cl"):  {"formula": "[CoCl₄]²⁻", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#2d5fd0", "colorName": "blue", "logKf": -1.0,
                     "note": "Pink ⇌ blue cobalt equilibrium — the humidity-indicator chemistry."},
    ("ni2", "nh3"): {"formula": "[Ni(NH₃)₆]²⁺", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#7a8fd0", "colorName": "blue-violet", "logKf": 8.7,
                     "note": "Green Ni²⁺(aq) turns blue-violet with ammonia."},
    ("ni2", "en"):  {"formula": "[Ni(en)₃]²⁺", "n_ligands": 3, "geometry": "octahedral (chelate)",
                     "color": "#8a5fc8", "colorName": "violet", "logKf": 18.3,
                     "note": "Compare with [Ni(NH₃)₆]²⁺ (logKf 8.7): same donor atoms, ~10¹⁰ more stable — the chelate effect in one number."},
    ("ag1", "nh3"): {"formula": "[Ag(NH₃)₂]⁺", "n_ligands": 2, "geometry": "linear",
                     "color": "#eeeeee", "colorName": "colorless", "logKf": 7.1,
                     "note": "Tollens' reagent core; dissolves AgCl but not AgI."},
    ("ag1", "cn"):  {"formula": "[Ag(CN)₂]⁻", "n_ligands": 2, "geometry": "linear",
                     "color": "#f2f2f2", "colorName": "colorless", "logKf": 21.1,
                     "note": "Basis of cyanide gold/silver extraction metallurgy."},
    ("cr3", "h2o"): {"formula": "[Cr(H₂O)₆]³⁺", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#8f9fdf", "colorName": "violet", "logKf": 0.0,
                     "note": "Violet in solution; d³ makes Cr(III) kinetically inert."},
    ("zn2", "oh"):  {"formula": "[Zn(OH)₄]²⁻", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f4f6f6", "colorName": "colorless", "logKf": 15.5,
                     "note": "Amphoteric zinc: the hydroxide precipitate redissolves in excess base."},
    ("fe3", "edta"):{"formula": "[Fe(EDTA)]⁻", "n_ligands": 1, "geometry": "octahedral (hexadentate wrap)",
                     "color": "#d9b23d", "colorName": "yellow", "logKf": 25.1,
                     "note": "One EDTA wraps the whole ion — the ultimate chelate, used in titrations and rust removers."},
    ("pt2", "nh3"): {"formula": "cis-[Pt(NH₃)₂Cl₂]", "n_ligands": 2, "geometry": "square planar",
                     "color": "#f0e6c8", "colorName": "pale yellow", "logKf": None,
                     "note": "Cisplatin — the square-planar anticancer drug; only the cis isomer is active (isomerism matters!)."},
    ("ca2", "edta"): {"formula": "[Ca(EDTA)]²⁻", "n_ligands": 1, "geometry": "octahedral (hexadentate wrap)",
                      "color": "#f0f0f0", "colorName": "colorless", "logKf": 10.7,
                      "note": "The basis of water-hardness titrations with Eriochrome Black T."},
    ("mg2", "edta"): {"formula": "[Mg(EDTA)]²⁻", "n_ligands": 1, "geometry": "octahedral (hexadentate wrap)",
                      "color": "#f0f0f0", "colorName": "colorless", "logKf": 8.7,
                      "note": "Weaker than Ca-EDTA (logKf 10.7) — that gap lets EDTA titrations be tuned to see past magnesium."},
    ("mn2", "h2o"): {"formula": "[Mn(H₂O)₆]²⁺", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#fbe4ec", "colorName": "very pale pink", "logKf": 0.0,
                     "note": "High-spin d⁵ has no spin-allowed d–d transitions — famously the faintest color of any transition-metal aqua ion."},
    ("ti3", "h2o"): {"formula": "[Ti(H₂O)₆]³⁺", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#9f6fdf", "colorName": "violet-purple", "logKf": 0.0,
                     "note": "The single d-electron gives one clean absorption band — the textbook example for drawing a CFT energy diagram from a spectrum."},
    ("ti4", "cl"):  {"formula": "TiCl₄", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f0f0f0", "colorName": "colorless fuming liquid", "logKf": None,
                     "note": "d⁰ — no color possible. Famous for 'smoking' in moist air as it hydrolyzes to HCl gas and TiO2, a classic lecture demo."},
    ("v2", "h2o"):  {"formula": "[V(H₂O)₆]²⁺", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#7a5adf", "colorName": "violet", "logKf": 0.0,
                     "note": "d³, a strong reducing agent — one of vanadium's four aqueous oxidation-state colors (V²⁺ violet, V³⁺ green, VO²⁺ blue, VO₂⁺ yellow)."},
    ("v3", "h2o"):  {"formula": "[V(H₂O)₆]³⁺", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#5a8f5a", "colorName": "green", "logKf": 0.0,
                     "note": "d²; oxidizes further to blue VO²⁺ and yellow VO₂⁺ — vanadium's rainbow of oxidation states in one beaker."},
    ("pd2", "cl"):  {"formula": "[PdCl₄]²⁻", "n_ligands": 4, "geometry": "square planar",
                     "color": "#c85a3a", "colorName": "red-brown", "logKf": None,
                     "note": "Isoelectronic chemistry to Pt(II) but far faster ligand exchange — the entry point to Pd-catalyzed cross-coupling (Suzuki, Heck)."},
    ("pd2", "nh3"): {"formula": "[Pd(NH₃)₄]²⁺", "n_ligands": 4, "geometry": "square planar",
                     "color": "#f0f0f0", "colorName": "colorless", "logKf": None,
                     "note": "d⁸ square planar like cisplatin's platinum core — Pd(II) ammine/halide chemistry mirrors Pt(II) almost bond-for-bond."},
    ("ru2", "bipy"):{"formula": "[Ru(bipy)₃]²⁺", "n_ligands": 3, "geometry": "octahedral (tris-chelate)",
                     "color": "#e2723a", "colorName": "intense orange-red", "logKf": None,
                     "note": "The textbook MLCT (metal-to-ligand charge transfer) luminophore — the light-harvesting complex behind dye-sensitized solar cells."},
    ("ru3", "cl"):  {"formula": "[RuCl₆]³⁻", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#7a2418", "colorName": "dark red-brown", "logKf": None,
                     "note": "A common entry point (via RuCl₃·xH₂O) into ruthenium catalyst chemistry, including Grubbs-type systems."},
    ("rh3", "cl"):  {"formula": "[RhCl₆]³⁻", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#e8503a", "colorName": "red", "logKf": None,
                     "note": "Rh(III) precursor chemistry; reduced further it becomes the Rh(I) of Wilkinson's hydrogenation catalyst."},
    ("ir3", "cl"):  {"formula": "[IrCl₆]³⁻", "n_ligands": 6, "geometry": "octahedral",
                     "color": "#5a1a12", "colorName": "dark red-black", "logKf": None,
                     "note": "Third-row congener of RhCl₆³⁻ — iridium's greater kinetic inertness makes its complexes slower to react but easier to isolate."},
    ("cd2", "nh3"): {"formula": "[Cd(NH₃)₄]²⁺", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f0f0f0", "colorName": "colorless", "logKf": 7.1,
                     "note": "Cadmium electroplating baths run on this chemistry — cadmium's toxicity is why the process is now tightly regulated."},
    ("cd2", "cn"):  {"formula": "[Cd(CN)₄]²⁻", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f0f0f0", "colorName": "colorless", "logKf": 18.8,
                     "note": "Cyanide binds even 'soft' toxic cadmium tightly (logKf 18.8 vs 7.1 for ammonia) — a clean illustration of soft-soft (HSAB) affinity."},
    ("hg2", "cl"):  {"formula": "[HgCl₄]²⁻", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f0f0f0", "colorName": "colorless", "logKf": 15.3,
                     "note": "Mercury(II) chloride bonding is so covalent that HgCl₂ solutions barely ionize at all — historically called 'corrosive sublimate'."},
    ("hg2", "cn"):  {"formula": "[Hg(CN)₄]²⁻", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f0f0f0", "colorName": "colorless", "logKf": 41.5,
                     "note": "One of the most stable simple cyanide complexes known — part of why mercury-cyanide waste is so hard to detoxify."},
    ("hg2", "i"):   {"formula": "[HgI₄]²⁻", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f7dc6f", "colorName": "pale yellow", "logKf": 29.8,
                     "note": "The core of Nessler's reagent — this complex ion (in K₂[HgI₄]/KOH) is the classic wet test for ammonia."},
    ("au1", "cn"):  {"formula": "[Au(CN)₂]⁻", "n_ligands": 2, "geometry": "linear",
                     "color": "#f0f0f0", "colorName": "colorless", "logKf": 38.3,
                     "note": "The gold-cyanidation-process complex — essentially all mined gold on Earth is extracted from ore through this ion."},
    ("au3", "cl"):  {"formula": "[AuCl₄]⁻", "n_ligands": 4, "geometry": "square planar",
                     "color": "#f5c542", "colorName": "yellow", "logKf": None,
                     "note": "Chloroauric acid (HAuCl₄) — the standard commercial precursor for gold nanoparticle synthesis."},
    ("co3", "en"):  {"formula": "[Co(en)₃]³⁺", "n_ligands": 3, "geometry": "octahedral (tris-chelate)",
                     "color": "#e8a33d", "colorName": "yellow-orange", "logKf": 48.7,
                     "note": "Compare with [Co(NH₃)₆]³⁺ (logKf 35.2): same six N donors, ~10¹³ more stable — the chelate effect at its most dramatic."},
    ("cu2", "en"):  {"formula": "[Cu(en)₂]²⁺", "n_ligands": 2, "geometry": "square planar (distorted octahedral)",
                     "color": "#1f2fae", "colorName": "deep blue-violet", "logKf": 20.0,
                     "note": "Same four N donors as [Cu(NH₃)₄]²⁺ (logKf 13.3) but chelated — over six orders of magnitude more stable."},
    ("ni2", "cn"):  {"formula": "[Ni(CN)₄]²⁻", "n_ligands": 4, "geometry": "square planar",
                     "color": "#f4d03f", "colorName": "yellow", "logKf": 31.3,
                     "note": "CN⁻ flips Ni²⁺ from octahedral high-spin paramagnetic (aqua/ammine) to square-planar diamagnetic — a clean CFT teaching contrast with [Ni(NH₃)₆]²⁺ and [Ni(en)₃]²⁺."},
    ("fe2", "bipy"):{"formula": "[Fe(bipy)₃]²⁺", "n_ligands": 3, "geometry": "octahedral (tris-chelate)",
                     "color": "#c0273d", "colorName": "intense red", "logKf": 17.3,
                     "note": "A low-spin d⁶ tris-chelate; closely related to ferroin, the classic redox indicator."},
    ("fe2", "phen"):{"formula": "[Fe(phen)₃]²⁺", "n_ligands": 3, "geometry": "octahedral (tris-chelate)",
                     "color": "#c0273d", "colorName": "intense red ('ferroin')", "logKf": 21.3,
                     "note": "Ferroin — the classic redox indicator for cerium(IV)/permanganate titrations; it flips red⇌pale blue on oxidation to Fe(III)."},
    ("fe3", "ox"):  {"formula": "[Fe(ox)₃]³⁻", "n_ligands": 3, "geometry": "octahedral (tris-chelate)",
                     "color": "#4a7a3a", "colorName": "green", "logKf": 20.2,
                     "note": "Potassium ferrioxalate — the classic chemical actinometer (its photoreduction rate measures light intensity) and an ancestor of cyanotype photography chemistry."},
    ("cr3", "ox"):  {"formula": "[Cr(ox)₃]³⁻", "n_ligands": 3, "geometry": "octahedral (tris-chelate)",
                     "color": "#2f5a3a", "colorName": "dark green", "logKf": 12.9,
                     "note": "Kinetically inert like other d³/low-spin-d⁶ complexes (Cr³⁺, Co³⁺) — it can be resolved into optically active enantiomers that don't racemize on the benchtop."},
    ("zn2", "nh3"): {"formula": "[Zn(NH₃)₄]²⁺", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f0f0f0", "colorName": "colorless", "logKf": 9.6,
                     "note": "Contrast with [Zn(OH)₄]²⁻ already in this library — amphoteric zinc dissolves its hydroxide precipitate in either excess base OR excess ammonia, by two completely different complexation pathways."},
    ("zn2", "cn"):  {"formula": "[Zn(CN)₄]²⁻", "n_ligands": 4, "geometry": "tetrahedral",
                     "color": "#f0f0f0", "colorName": "colorless", "logKf": 16.7,
                     "note": "The chemistry behind zinc cyanide electroplating baths."},
}


def options():
    return {
        "metals": [{"id": k, **v} for k, v in METALS.items()],
        "ligands": [{"id": k, **v} for k, v in LIGANDS.items()],
        "spectrochemicalSeries": SPECTROCHEMICAL,
        "pairs": [{"metal": m, "ligand": l,
                   "formula": c["formula"], "color": c["color"],
                   "colorName": c["colorName"], "logKf": c["logKf"],
                   "metalName": METALS[m]["name"]}
                  for (m, l), c in COMPLEXES.items()],
    }


def build(metal_id: str, ligand_id: str, metal_conc: float = 0.01,
          ligand_conc: float = 0.1) -> dict:
    if metal_id not in METALS:
        raise ValueError("Unknown metal")
    if ligand_id not in LIGANDS:
        raise ValueError("Unknown ligand")
    key = (metal_id, ligand_id)
    if key not in COMPLEXES:
        known = [l for (m, l) in COMPLEXES if m == metal_id]
        raise ValueError(
            f"No curated complex for that pair. For {METALS[metal_id]['name']}, try: "
            + ", ".join(LIGANDS[l]["formula"] for l in known))
    m, l, c = METALS[metal_id], LIGANDS[ligand_id], COMPLEXES[key]

    overall_charge = m["charge"] + c["n_ligands"] * l["charge"]
    cn = c["n_ligands"] * l["denticity"]

    # crystal field: octahedral splitting sketch (teaching-level)
    d = m["d"]
    strong = l["field"] == "strong"
    cfse = _cfse_oct(d, strong)

    # formation yield: M + nL ⇌ MLn with overall Kf
    yield_pct = None
    if c["logKf"] is not None:
        yield_pct = _formation_yield(10 ** c["logKf"], c["n_ligands"], metal_conc, ligand_conc)

    return {
        "metal": m, "ligand": l,
        "formula": c["formula"],
        "geometry": c["geometry"],
        "coordinationNumber": cn,
        "overallCharge": overall_charge,
        "color": c["color"], "colorName": c["colorName"],
        "iupacName": _iupac(m, l, c, overall_charge),
        "dElectrons": d,
        "fieldStrength": l["field"],
        "cfse": cfse,
        "logKf": c["logKf"],
        "formationYieldPct": yield_pct,
        "note": c["note"],
        "spectrochemicalSeries": SPECTROCHEMICAL,
    }


_BIS_MARKED = {"ethylenediamine", "edta", "bipyridine", "phenanthroline", "oxalato", "glycinato"}


def _iupac(m, l, c, charge):
    greek = {1: "", 2: "di", 3: "tri", 4: "tetra", 5: "penta", 6: "hexa"}
    bis = {1: "", 2: "bis", 3: "tris", 4: "tetrakis"}
    n = c["n_ligands"]
    lname = l["name"]
    if lname in _BIS_MARKED:
        prefix = (bis[n] if n > 1 else "") + f"({lname})"
    else:
        prefix = greek[n] + lname
    anionic = charge < 0
    metal_name = m["name"].split("(")[0]
    latin = {"iron": "ferrate", "copper": "cuprate", "silver": "argentate",
             "gold": "aurate", "lead": "plumbate", "tin": "stannate",
             "chromium": "chromate", "palladium": "palladate", "ruthenium": "ruthenate",
             "rhodium": "rhodate", "iridium": "iridate", "mercury": "mercurate",
             "cadmium": "cadmate", "titanium": "titanate", "vanadium": "vanadate",
             "platinum": "platinate", "nickel": "nickelate"}
    mpart = (latin.get(metal_name, metal_name + "ate") if anionic else metal_name)
    roman = {1: "I", 2: "II", 3: "III", 4: "IV"}[m["charge"]]
    return f"{prefix}{mpart}({roman})" + (" ion" if charge != 0 else "")


def _cfse_oct(d, strong_field):
    """Octahedral CFSE in units of Δo, with high/low spin for d4–d7."""
    if d <= 3 or d >= 8:
        t2g = min(d, 6)
        eg = max(d - 6, 0)
        spin = "only one arrangement"
    elif strong_field:
        t2g, eg, spin = min(d, 6), max(d - 6, 0), "low spin (strong field pairs first)"
    else:
        t2g, eg = min(d, 3) + max(0, d - 5), min(max(d - 3, 0), 2)
        spin = "high spin (weak field spreads out first)"
    cfse = round(-0.4 * t2g + 0.6 * eg, 2)
    unpaired = _unpaired(t2g, eg)
    return {"t2g": t2g, "eg": eg, "CFSE_delta_o": cfse, "spinState": spin,
            "unpairedElectrons": unpaired,
            "magnetic": "paramagnetic" if unpaired else "diamagnetic"}


def _unpaired(t2g, eg):
    up = 0
    up += t2g if t2g <= 3 else 6 - t2g
    up += eg if eg <= 2 else 4 - eg
    return max(up, 0)


def _formation_yield(kf, n, m0, l0):
    """Fraction of metal converted to MLn at equilibrium, by bisection on x."""
    def f(x):
        m = m0 - x
        lig = l0 - n * x
        if m <= 0 or lig <= 0:
            return math.inf
        return x / (m * lig ** n) - kf
    lo, hi = 0.0, min(m0, l0 / n) * 0.9999999
    if f(hi) < 0:
        return round(100 * hi / m0, 2)
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return round(100 * ((lo + hi) / 2) / m0, 2)
