"""Spectral & analytical fingerprints for the knowledge graph.

Two kinds of data live here:

* **Computed** — the EI mass-spectrum molecular-ion isotope cluster of *any*
  formula, convolved from IUPAC natural isotopic abundances. Exact, not curated.
* **Curated** — characteristic IR bands, ¹H NMR shifts (CDCl₃ unless noted),
  UV-Vis maxima and phase-change temperatures for the molecules the app uses.
  Values are the textbook / SDBS / NIST WebBook figures; band positions are
  "characteristic" (±5–10 cm⁻¹, ±0.05 ppm) because they shift with phase and solvent.
"""
from __future__ import annotations

from . import stoich

# (exact mass u, abundance %) — IUPAC/CIAAW representative isotopic compositions
ISOTOPES = {
    "H":  [(1.007825, 99.9885), (2.014102, 0.0115)],
    "Li": [(6.015122, 7.59), (7.016004, 92.41)],
    "B":  [(10.012937, 19.9), (11.009305, 80.1)],
    "C":  [(12.000000, 98.93), (13.003355, 1.07)],
    "N":  [(14.003074, 99.636), (15.000109, 0.364)],
    "O":  [(15.994915, 99.757), (16.999132, 0.038), (17.999160, 0.205)],
    "F":  [(18.998403, 100.0)],
    "Na": [(22.989770, 100.0)],
    "Mg": [(23.985042, 78.99), (24.985837, 10.00), (25.982593, 11.01)],
    "Al": [(26.981538, 100.0)],
    "Si": [(27.976927, 92.223), (28.976495, 4.685), (29.973770, 3.092)],
    "P":  [(30.973762, 100.0)],
    "S":  [(31.972071, 94.99), (32.971458, 0.75), (33.967867, 4.25), (35.967081, 0.01)],
    "Cl": [(34.968853, 75.76), (36.965903, 24.24)],
    "K":  [(38.963707, 93.2581), (39.963999, 0.0117), (40.961826, 6.7302)],
    "Ca": [(39.962591, 96.941), (41.958618, 0.647), (42.958767, 0.135),
           (43.955481, 2.086), (47.952534, 0.187)],
    "Cr": [(49.946044, 4.345), (51.940507, 83.789), (52.940649, 9.501), (53.938880, 2.365)],
    "Mn": [(54.938045, 100.0)],
    "Fe": [(53.939615, 5.845), (55.934942, 91.754), (56.935399, 2.119), (57.933280, 0.282)],
    "Co": [(58.933195, 100.0)],
    "Ni": [(57.935343, 68.077), (59.930786, 26.223), (60.931056, 1.1399),
           (61.928345, 3.6346), (63.927966, 0.9255)],
    "Cu": [(62.929601, 69.15), (64.927794, 30.85)],
    "Zn": [(63.929147, 49.17), (65.926037, 27.73), (66.927131, 4.04),
           (67.924848, 18.45), (69.925325, 0.61)],
    "Br": [(78.918338, 50.69), (80.916291, 49.31)],
    "Ag": [(106.905097, 51.839), (108.904752, 48.161)],
    "I":  [(126.904468, 100.0)],
    "Au": [(196.966569, 100.0)],
    "Pb": [(203.973044, 1.4), (205.974465, 24.1), (206.975897, 22.1), (207.976652, 52.4)],
}


def isotope_pattern(formula: str, cutoff: float = 0.1) -> dict:
    """Molecular-ion isotope cluster (relative intensity, base peak = 100).

    Convolves each atom's isotope distribution, binning to nominal mass. The
    M+2 peaks of Cl (3:1) and Br (1:1) are the classic tell-tales.
    """
    comp = stoich.parse_formula(formula)
    missing = [el for el in comp if el not in ISOTOPES]
    if missing:
        raise ValueError(f"No isotope table for {', '.join(missing)}")
    dist = {0: (1.0, 0.0)}  # nominal-mass offset -> (probability, prob-weighted exact mass)
    mono = 0.0
    for el, n in comp.items():
        iso = ISOTOPES[el]
        mono += n * iso[0][0]
        base_nom = round(iso[0][0])
        for _ in range(n):
            nxt: dict[int, list[float]] = {}
            for off, (p, m) in dist.items():
                for mass, ab in iso:
                    q = p * ab / 100.0
                    if q < 1e-9:
                        continue
                    k = off + round(mass) - base_nom
                    slot = nxt.setdefault(k, [0.0, 0.0])
                    slot[0] += q
                    slot[1] += q * (m + mass)
            dist = {k: (v[0], v[1]) for k, v in nxt.items()}
    nominal0 = sum(n * round(ISOTOPES[el][0][0]) for el, n in comp.items())
    top = max(p for p, _ in dist.values())
    peaks = []
    for off in sorted(dist):
        p, wm = dist[off]
        rel = 100 * p / top
        if rel >= cutoff:
            peaks.append({"mz": nominal0 + off, "exactMass": round(wm / p, 4),
                          "relIntensity": round(rel, 2), "label": "M" if off == 0 else f"M+{off}"})
    return {"formula": formula, "monoisotopicMass": round(mono, 5),
            "nominalMass": nominal0, "peaks": peaks,
            "method": "convolution of IUPAC natural isotopic abundances (EI, z = 1)"}


# ---------------------------------------------------------------- curated
# IR: (wavenumber cm⁻¹, assignment, intensity 0–1 for the stick plot)
# NMR: (δ ppm, multiplicity, integration H, assignment)
# key = KG compound slug
CURATED = {
    "benzene": {
        "ir": [(3036, "aromatic C–H stretch", .4), (1479, "ring C=C stretch", .6), (674, "C–H out-of-plane bend", 1.0)],
        "nmr1h": [(7.36, "s", 6, "Ar–H")],
        "nmr13c": [128.4],
        "uv": [(254, "π→π* (B band, fine structure, ε≈200)"), (204, "π→π* (E₂ band)")],
        "bp_C": 80.1, "mp_C": 5.5,
    },
    "toluene": {
        "ir": [(3027, "aromatic C–H", .4), (2920, "CH₃ C–H", .5), (1605, "ring C=C", .4), (1495, "ring C=C", .6),
               (728, "C–H oop (monosubst.)", 1.0), (694, "ring bend (monosubst.)", .9)],
        "nmr1h": [(7.1, "m", 5, "Ar–H (7.1–7.3)"), (2.36, "s", 3, "Ar–CH₃")],
        "nmr13c": [137.9, 129.1, 128.3, 125.4, 21.5],
        "bp_C": 110.6, "mp_C": -95.0,
    },
    "nitrobenzene": {
        "ir": [(1523, "NO₂ asymmetric stretch", 1.0), (1347, "NO₂ symmetric stretch", .9), (3080, "aromatic C–H", .2)],
        "nmr1h": [(8.23, "d", 2, "H-2,6 (ortho to NO₂)"), (7.71, "t", 1, "H-4"), (7.56, "t", 2, "H-3,5")],
        "bp_C": 210.9, "mp_C": 5.7,
    },
    "aniline": {
        "ir": [(3433, "N–H asymmetric stretch", .6), (3355, "N–H symmetric stretch", .6), (1619, "N–H scissor", .8),
               (1277, "C–N stretch", .7), (752, "C–H oop", .9)],
        "nmr1h": [(7.18, "t", 2, "H-3,5"), (6.78, "t", 1, "H-4"), (6.70, "d", 2, "H-2,6"), (3.6, "br s", 2, "NH₂")],
        "bp_C": 184.1, "mp_C": -6.3,
    },
    "phenol": {
        "ir": [(3350, "O–H stretch (H-bonded, broad)", .8), (1595, "ring C=C", .7), (1230, "C–O stretch", 1.0), (752, "C–H oop", .8)],
        "nmr1h": [(7.25, "t", 2, "H-3,5"), (6.94, "t", 1, "H-4"), (6.84, "d", 2, "H-2,6"), (5.3, "br s", 1, "O–H")],
        "bp_C": 181.7, "mp_C": 40.5,
    },
    "benzaldehyde": {
        "ir": [(2820, "aldehyde C–H (Fermi doublet)", .4), (2738, "aldehyde C–H (Fermi doublet)", .4),
               (1703, "C=O stretch (conjugated)", 1.0), (1597, "ring C=C", .5)],
        "nmr1h": [(10.0, "s", 1, "CHO"), (7.88, "d", 2, "H-2,6"), (7.63, "t", 1, "H-4"), (7.53, "t", 2, "H-3,5")],
        "bp_C": 178.1, "mp_C": -26.0,
    },
    "benzoic-acid": {
        "ir": [(3000, "O–H stretch (dimer, 2500–3300 broad)", .6), (1685, "C=O stretch (H-bonded dimer)", 1.0),
               (1292, "C–O stretch", .7), (935, "O–H oop (dimer)", .4)],
        "nmr1h": [(12.0, "br s", 1, "COOH"), (8.12, "d", 2, "H-2,6"), (7.62, "t", 1, "H-4"), (7.48, "t", 2, "H-3,5")],
        "mp_C": 122.4, "bp_C": 249.2,
    },
    "acetophenone": {
        "ir": [(1686, "C=O stretch (aryl ketone)", 1.0), (1598, "ring C=C", .5), (1266, "C–C(=O)–C stretch", .8)],
        "nmr1h": [(7.96, "d", 2, "H-2,6"), (7.56, "t", 1, "H-4"), (7.46, "t", 2, "H-3,5"), (2.61, "s", 3, "COCH₃")],
        "bp_C": 202.0, "mp_C": 20.0,
    },
    "benzyl-alcohol": {
        "ir": [(3330, "O–H stretch (broad)", .8), (1020, "C–O stretch (1° alcohol)", 1.0), (735, "C–H oop", .8)],
        "nmr1h": [(7.3, "m", 5, "Ar–H"), (4.67, "s", 2, "CH₂O"), (2.0, "br s", 1, "O–H")],
        "bp_C": 205.3, "mp_C": -15.2,
    },
    "styrene": {
        "ir": [(1630, "vinyl C=C stretch", .5), (990, "vinyl =C–H oop", .8), (908, "vinyl =CH₂ oop", 1.0)],
        "nmr1h": [(7.3, "m", 5, "Ar–H"), (6.72, "dd", 1, "=CH–Ar"), (5.75, "d", 1, "=CH₂ (trans)"), (5.24, "d", 1, "=CH₂ (cis)")],
        "bp_C": 145.0, "mp_C": -30.6,
    },
    "ethylbenzene": {
        "nmr1h": [(7.2, "m", 5, "Ar–H"), (2.65, "q", 2, "CH₂"), (1.24, "t", 3, "CH₃")],
        "bp_C": 136.2,
    },
    "bromobenzene": {"nmr1h": [(7.50, "d", 2, "H-2,6"), (7.3, "m", 3, "H-3,4,5")], "bp_C": 156.0, "mp_C": -30.8},
    "chlorobenzene": {"nmr1h": [(7.3, "m", 5, "Ar–H")], "bp_C": 131.7, "mp_C": -45.6},
    "acetanilide": {
        "ir": [(3294, "N–H stretch", .6), (1664, "amide I (C=O)", 1.0), (1550, "amide II (N–H bend)", .8)],
        "nmr1h": [(7.49, "d", 2, "H-2,6"), (7.3, "br s", 1, "N–H"), (7.31, "t", 2, "H-3,5"), (7.10, "t", 1, "H-4"), (2.17, "s", 3, "COCH₃")],
        "mp_C": 114.3,
    },
    "p-nitroaniline": {"uv": [(380, "intramolecular charge transfer (yellow)")], "mp_C": 148.0},
    "salicylic-acid": {
        "ir": [(3233, "phenolic O–H", .6), (1655, "C=O (intramolecular H-bond)", 1.0), (1483, "ring", .6)],
        "mp_C": 158.6,
    },
    "aspirin": {
        "ir": [(3000, "acid O–H (2500–3300 broad)", .5), (1753, "ester C=O", 1.0), (1689, "acid C=O", .95), (1188, "ester C–O", .8)],
        "nmr1h": [(11.0, "br s", 1, "COOH"), (8.12, "dd", 1, "H-6"), (7.62, "td", 1, "H-4"), (7.35, "t", 1, "H-5"),
                  (7.13, "d", 1, "H-3"), (2.36, "s", 3, "OCOCH₃")],
        "mp_C": 135.0,
    },
    "methyl-salicylate": {
        "ir": [(3190, "O–H (chelated)", .4), (1680, "ester C=O (H-bonded)", 1.0), (1215, "C–O", .8)],
        "nmr1h": [(10.76, "s", 1, "O–H (H-bonded)"), (7.84, "dd", 1, "H-6"), (7.45, "t", 1, "H-4"), (6.98, "d", 1, "H-3"),
                  (6.87, "t", 1, "H-5"), (3.94, "s", 3, "OCH₃")],
        "bp_C": 222.0, "mp_C": -8.6,
    },
    "sulfanilamide": {"mp_C": 165.0},
    "triphenylmethanol": {
        "ir": [(3470, "O–H stretch (hindered, sharp)", .6), (1490, "ring", .5), (1010, "C–O", .6), (700, "C–H oop", 1.0)],
        "nmr1h": [(7.3, "m", 15, "Ar–H"), (2.78, "s", 1, "O–H")],
        "mp_C": 162.0,
    },
    "benzophenone": {
        "ir": [(1658, "C=O (diaryl ketone)", 1.0), (1277, "C–CO–C", .7), (700, "C–H oop", .8)],
        "nmr1h": [(7.81, "d", 4, "H-2,6"), (7.59, "t", 2, "H-4"), (7.48, "t", 4, "H-3,5")],
        "mp_C": 48.5, "bp_C": 305.4,
    },
    "ethanol": {
        "ir": [(3350, "O–H stretch (broad, H-bonded)", .9), (2975, "C–H stretch", .7), (1050, "C–O stretch", 1.0)],
        "nmr1h": [(3.69, "q", 2, "CH₂O"), (2.6, "br s", 1, "O–H (variable)"), (1.22, "t", 3, "CH₃")],
        "nmr13c": [58.3, 18.4],
        "bp_C": 78.37, "mp_C": -114.1,
    },
    "ethanal": {
        "ir": [(2720, "aldehyde C–H", .4), (1727, "C=O stretch", 1.0)],
        "nmr1h": [(9.79, "q", 1, "CHO"), (2.20, "d", 3, "CH₃")],
        "bp_C": 20.2, "mp_C": -123.4,
    },
    "acetic-acid": {
        "ir": [(3000, "O–H (2500–3300 broad dimer)", .6), (1710, "C=O stretch", 1.0), (1294, "C–O stretch", .7)],
        "nmr1h": [(11.4, "br s", 1, "COOH"), (2.10, "s", 3, "CH₃")],
        "nmr13c": [178.0, 20.8],
        "bp_C": 118.1, "mp_C": 16.6,
    },
    "ethyl-acetate": {
        "ir": [(1740, "ester C=O", 1.0), (1240, "C–O–C asymmetric", .9), (1047, "C–O", .6)],
        "nmr1h": [(4.12, "q", 2, "OCH₂"), (2.05, "s", 3, "COCH₃"), (1.26, "t", 3, "CH₃")],
        "bp_C": 77.1, "mp_C": -83.6,
    },
    "bromoethane": {"nmr1h": [(3.43, "q", 2, "CH₂Br"), (1.67, "t", 3, "CH₃")], "bp_C": 38.4},
    "ethylamine": {"nmr1h": [(2.74, "q", 2, "CH₂N"), (1.11, "t", 3, "CH₃")], "bp_C": 16.6},
    "acetamide": {"ir": [(3350, "N–H asym", .6), (3170, "N–H sym", .6), (1670, "amide I C=O", 1.0)], "mp_C": 81.0},
    "acetyl-chloride": {"ir": [(1806, "acid chloride C=O (high — Cl induction)", 1.0)],
                        "nmr1h": [(2.66, "s", 3, "CH₃")], "bp_C": 52.0},
    "acetone": {
        "ir": [(1715, "C=O stretch (saturated ketone)", 1.0), (1365, "CH₃ bend", .6), (1220, "C–CO–C stretch", .7)],
        "nmr1h": [(2.17, "s", 6, "CH₃")],
        "nmr13c": [206.7, 30.8],
        "uv": [(279, "n→π* (weak, ε≈15)")],
        "bp_C": 56.05, "mp_C": -94.7,
    },
    "2-propanol": {"ir": [(3340, "O–H (broad)", .9), (1130, "C–O (2° alcohol)", 1.0)],
                   "nmr1h": [(4.03, "septet", 1, "CH–O"), (1.21, "d", 6, "CH₃")], "bp_C": 82.5},
    "ethene": {"ir": [(949, "=CH₂ wag (ν₇)", 1.0), (3106, "=C–H stretch", .3), (1444, "CH₂ scissor", .3)],
               "nmr1h": [(5.40, "s", 4, "=CH₂")], "bp_C": -103.7},
    "ethyne": {"ir": [(3289, "≡C–H stretch (ν₃)", .8), (730, "C≡C–H bend (ν₅)", 1.0)],
               "nmr1h": [(1.91, "s", 2, "≡C–H")]},
    "propene": {"nmr1h": [(5.83, "m", 1, "=CH–"), (5.0, "m", 2, "=CH₂"), (1.71, "d", 3, "CH₃")], "bp_C": -47.6},
    # small inorganic / gas molecules — vibrational fundamentals (gas phase, NIST)
    "water": {"ir": [(3756, "ν₃ antisymmetric O–H stretch", .7), (3657, "ν₁ symmetric O–H stretch", .3),
                     (1595, "ν₂ H–O–H bend", 1.0)], "bp_C": 100.0, "mp_C": 0.0},
    "carbon-dioxide": {"ir": [(2349, "ν₃ antisymmetric stretch", 1.0), (667, "ν₂ bend (degenerate)", .7)],
                       "raman": [(1388, "Fermi dyad (ν₁ / 2ν₂)"), (1285, "Fermi dyad (ν₁ / 2ν₂)")]},
    "methane": {"ir": [(3019, "ν₃ C–H stretch", 1.0), (1306, "ν₄ bend", .8)], "raman": [(2917, "ν₁ symmetric stretch")],
                "bp_C": -161.5},
    "ammonia": {"ir": [(3337, "ν₁ N–H stretch", .3), (1627, "ν₄ bend", .4), (950, "ν₂ umbrella (inversion-doubled 932/968)", 1.0)],
                "bp_C": -33.3},
    "carbon-monoxide": {"ir": [(2143, "C≡O stretch", 1.0)]},
    "nitric-oxide": {"ir": [(1876, "N=O stretch", 1.0)]},
    "nitrogen-dioxide": {"ir": [(1618, "ν₃ antisymmetric stretch", 1.0), (1318, "ν₁ symmetric stretch", .4), (750, "ν₂ bend", .3)]},
    "sulfur-dioxide": {"ir": [(1362, "ν₃ antisymmetric stretch", 1.0), (1151, "ν₁ symmetric stretch", .6), (518, "ν₂ bend", .5)],
                       "bp_C": -10.0},
    "hydrogen-chloride": {"ir": [(2886, "H–Cl stretch (band centre)", 1.0)], "bp_C": -85.05},
    "oxygen": {"raman": [(1556, "O=O stretch (IR-inactive)")], "bp_C": -182.96},
    "nitrogen": {"raman": [(2331, "N≡N stretch (IR-inactive)")], "bp_C": -195.8},
    "hydrogen": {"raman": [(4161, "H–H Q₁ vibrational band (IR-inactive)")], "bp_C": -252.9},
}

# what a chemist would actually use to identify / assay each compound class
ANALYTICAL_METHODS = {
    "ir":        {"name": "Infrared spectroscopy (FTIR)", "measures": "vibrational band positions → functional groups",
                  "technique": "spectroscopy"},
    "raman":     {"name": "Raman spectroscopy", "measures": "polarizability-active vibrations (homonuclear bonds, symmetric modes)",
                  "technique": "spectroscopy"},
    "nmr1h":     {"name": "¹H NMR spectroscopy", "measures": "chemical shift, multiplicity, integration → H environments",
                  "technique": "spectroscopy"},
    "nmr13c":    {"name": "¹³C NMR spectroscopy", "measures": "one line per unique carbon environment",
                  "technique": "spectroscopy"},
    "uv":        {"name": "UV-Vis spectrophotometry", "measures": "electronic transitions; Beer–Lambert assay",
                  "technique": "spectroscopy"},
    "ms":        {"name": "Mass spectrometry (EI)", "measures": "molecular ion m/z and isotope cluster → formula",
                  "technique": "spectrometry"},
    "xrd":       {"name": "Powder X-ray diffraction", "measures": "d-spacings / 2θ → lattice & phase ID",
                  "technique": "diffraction"},
    "mp":        {"name": "Melting-point determination", "measures": "purity (sharp, un-depressed m.p.) and identity",
                  "technique": "thermal"},
    "bp":        {"name": "Boiling point / GC retention", "measures": "volatility, purity",
                  "technique": "thermal / chromatography"},
    "titration": {"name": "Acid–base titration", "measures": "concentration; pKa from the half-equivalence point",
                  "technique": "volumetric"},
    "gravimetric": {"name": "Gravimetric analysis", "measures": "mass of an insoluble derivative (AgCl, BaSO₄…)",
                    "technique": "gravimetric"},
    "flame":     {"name": "Flame test / atomic emission", "measures": "element-specific emission lines",
                  "technique": "atomic spectroscopy"},
    "aas":       {"name": "Atomic absorption / ICP-OES", "measures": "trace metal concentration at an element line",
                  "technique": "atomic spectroscopy"},
    "wet":       {"name": "Qualitative spot test", "measures": "a functional group or ion by a visible reaction",
                  "technique": "classical wet chemistry"},
    "density":   {"name": "Pycnometry / Archimedes density", "measures": "bulk density vs lattice (X-ray) density",
                  "technique": "physical"},
    "dsc":       {"name": "DSC / thermal analysis", "measures": "melting, eutectic & phase-transition temperatures",
                  "technique": "thermal"},
    "metallography": {"name": "Optical metallography / SEM-EDS", "measures": "microstructure (phases, eutectic lamellae) and composition",
                      "technique": "microscopy"},
}

# organic spot tests (qualtests ids) that a curated compound responds to
SPOT_TESTS = {
    "benzaldehyde": [("tollens", "positive — silver mirror"), ("dnp", "orange 2,4-DNP hydrazone")],
    "ethanal": [("tollens", "positive — silver mirror"), ("fehling", "brick-red Cu₂O"),
                ("iodoform", "positive (CH₃CHO is the only aldehyde that is)"), ("dnp", "yellow-orange hydrazone")],
    "acetone": [("iodoform", "positive — yellow CHI₃"), ("dnp", "yellow-orange hydrazone"), ("tollens", "negative (ketone)")],
    "acetophenone": [("iodoform", "positive (methyl ketone)"), ("dnp", "orange-red hydrazone")],
    "benzophenone": [("dnp", "orange hydrazone"), ("iodoform", "negative (no CH₃CO)")],
    "ethanol": [("iodoform", "positive — oxidized in situ to CH₃CHO")],
    "2-propanol": [("iodoform", "positive — oxidized in situ to acetone")],
    "ethene": [("bromine", "decolorizes bromine water"), ("baeyer", "purple → brown MnO₂")],
    "propene": [("bromine", "decolorizes bromine water"), ("baeyer", "purple → brown MnO₂")],
    "styrene": [("bromine", "decolorizes bromine water"), ("baeyer", "purple → brown MnO₂")],
    "ethyne": [("bromine", "decolorizes bromine water")],
    "ethyl-acetate": [("litmus-ester", "fruity (pear-drop) odour")],
    "methyl-salicylate": [("litmus-ester", "wintergreen odour")],
}

# ions -> qualtests id (flame / ion tests)
ION_TESTS = {
    "Li+": ("flame", "li"), "Na+": ("flame", "na"), "K+": ("flame", "k"), "Ca2+": ("flame", "ca"),
    "Sr2+": ("flame", "sr"), "Ba2+": ("flame", "ba"), "Cu2+": ("flame", "cu"),
    "Cl-": ("ion", "cl"), "Br-": ("ion", "br"), "I-": ("ion", "i"),
}


def curated(slug: str) -> dict | None:
    return CURATED.get(slug)
