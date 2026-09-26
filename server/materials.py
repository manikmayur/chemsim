"""Alloys, eutectic mixtures, industrial fabrication routes and literature sources.

* Alloys: nominal compositions (wt%) and measured densities / melting ranges from
  ASM handbooks and producer datasheets. Rule-of-mixtures density is *computed*
  (1/ρ = Σ wᵢ/ρᵢ) so the excess-volume deviation is visible, not hidden.
* Eutectics: binary phase diagrams drawn through measured invariant points
  (Callister; ASM Alloy Phase Diagrams). Boundaries between those points are
  straight-line interpolations — labelled as such. The lever rule and the
  ideal-solution (Schröder–van Laar) eutectic prediction are computed exactly.
* Processes: industrial routes with *typical* yields / efficiencies. Where the
  industry does not quote a single meaningful yield, `yield` is None rather
  than a made-up number.
"""
from __future__ import annotations

import math

from . import stoich

R = 8.314462618

SOURCES = {
    "crc":        {"label": "CRC Handbook of Chemistry and Physics, 104th ed.", "url": "https://hbcp.chemnetbase.com"},
    "iupac-aw":   {"label": "IUPAC/CIAAW Standard Atomic Weights 2021", "url": "https://www.ciaaw.org"},
    "nist-webbook": {"label": "NIST Chemistry WebBook (SRD 69)", "url": "https://webbook.nist.gov"},
    "sdbs":       {"label": "AIST Spectral Database for Organic Compounds (SDBS)", "url": "https://sdbs.db.aist.go.jp"},
    "kittel":     {"label": "C. Kittel, Introduction to Solid State Physics, 8th ed. (cohesive energies, lattice constants)", "url": None},
    "girifalco1959": {"label": "L.A. Girifalco & V.G. Weizer, Phys. Rev. 114, 687 (1959) — Morse potentials for cubic metals", "url": "https://doi.org/10.1103/PhysRev.114.687"},
    "shannon1976": {"label": "R.D. Shannon, Acta Cryst. A32, 751 (1976) — ionic radii", "url": "https://doi.org/10.1107/S0567739476001551"},
    "michaelson1977": {"label": "H.B. Michaelson, J. Appl. Phys. 48, 4729 (1977) — work functions", "url": "https://doi.org/10.1063/1.323539"},
    "callister":  {"label": "W.D. Callister & D.G. Rethwisch, Materials Science and Engineering (phase diagrams)", "url": None},
    "asm-pd":     {"label": "ASM Handbook Vol. 3 — Alloy Phase Diagrams", "url": None},
    "asm-prop":   {"label": "ASM Handbook Vol. 1/2 — Properties of ferrous & nonferrous alloys", "url": None},
    "ullmann":    {"label": "Ullmann's Encyclopedia of Industrial Chemistry", "url": None},
    "abbott2003": {"label": "A.P. Abbott et al., Chem. Commun. 2003, 70 — choline chloride/urea deep eutectic", "url": "https://doi.org/10.1039/B210714G"},
    "grimech":    {"label": "GRI-Mech 3.0, Smith et al.", "url": "http://combustion.berkeley.edu/gri-mech/"},
    "nndc":       {"label": "NNDC / IAEA nuclear data", "url": "https://www.nndc.bnl.gov"},
    "pubchem":    {"label": "PubChem (NCBI)", "url": "https://pubchem.ncbi.nlm.nih.gov"},
    "teaching-lab": {"label": "Representative teaching-lab / literature yields (ChemSim synthesis module)", "url": None},
    "computed":   {"label": "Computed by ChemSim from the linked inputs", "url": None},
}

# ------------------------------------------------------------- industrial routes
# products/inputs are KG compound slugs (created on demand from formula + name)
PROCESSES = [
    {"id": "haber-bosch", "name": "Haber–Bosch ammonia synthesis", "equation": "N2 + 3 H2 -> 2 NH3",
     "inputs": [("nitrogen", "N2"), ("hydrogen", "H2")], "outputs": [("ammonia", "NH3")],
     "conditions": "promoted Fe catalyst (K₂O/Al₂O₃), 400–500 °C, 150–300 bar",
     "yield": 0.97, "yieldBasis": "overall with unreacted-gas recycle; single-pass conversion only ~15–25 %",
     "kind": "catalytic synthesis", "source": "ullmann"},
    {"id": "steam-reforming", "name": "Steam methane reforming", "equation": "CH4 + H2O -> CO + 3 H2",
     "inputs": [("methane", "CH4"), ("water", "H2O")], "outputs": [("hydrogen", "H2"), ("carbon-monoxide", "CO")],
     "conditions": "Ni/Al₂O₃ catalyst, 800–900 °C, 20–30 bar; followed by water–gas shift",
     "yield": None, "yieldBasis": "equilibrium-limited; conversion set by T, P and steam/carbon ratio",
     "kind": "catalytic reforming", "source": "ullmann"},
    {"id": "contact-process", "name": "Contact process (sulfuric acid)", "equation": "2 SO2 + O2 -> 2 SO3",
     "inputs": [("sulfur-dioxide", "SO2"), ("oxygen", "O2")], "outputs": [("sulfuric-acid", "H2SO4")],
     "conditions": "V₂O₅ catalyst, 400–450 °C, double contact / double absorption, SO₃ absorbed into oleum",
     "yield": 0.997, "yieldBasis": "SO₂ → SO₃ conversion with double absorption",
     "kind": "catalytic oxidation", "source": "ullmann"},
    {"id": "ostwald", "name": "Ostwald process (nitric acid)", "equation": "4 NH3 + 5 O2 -> 4 NO + 6 H2O",
     "inputs": [("ammonia", "NH3"), ("oxygen", "O2")], "outputs": [("nitric-acid", "HNO3"), ("nitric-oxide", "NO")],
     "conditions": "Pt–Rh gauze, ~850–900 °C; NO → NO₂ → absorbed in water",
     "yield": 0.96, "yieldBasis": "NH₃ → NO selectivity on the gauze",
     "kind": "catalytic oxidation", "source": "ullmann"},
    {"id": "chlor-alkali", "name": "Chlor-alkali electrolysis (membrane cell)", "equation": "2 NaCl + 2 H2O -> Cl2 + H2 + 2 NaOH",
     "inputs": [("sodium-chloride", "NaCl"), ("water", "H2O")],
     "outputs": [("chlorine", "Cl2"), ("sodium-hydroxide", "NaOH"), ("hydrogen", "H2")],
     "conditions": "saturated brine, Nafion membrane, ~90 °C, ~3 V cell voltage",
     "yield": 0.96, "yieldBasis": "Faradaic (current) efficiency",
     "kind": "electrolysis", "source": "ullmann"},
    {"id": "solvay", "name": "Solvay process (soda ash)", "equation": "2 NaCl + CaCO3 -> Na2CO3 + CaCl2",
     "inputs": [("sodium-chloride", "NaCl"), ("calcium-carbonate", "CaCO3")],
     "outputs": [("sodium-carbonate", "Na2CO3"), ("calcium-chloride", "CaCl2")],
     "conditions": "NH₃-saturated brine carbonated with CO₂ → NaHCO₃ precipitates → calcined at ~200 °C",
     "yield": 0.73, "yieldBasis": "NaCl utilization (unconverted NaCl leaves in the CaCl₂ liquor)",
     "kind": "precipitation / calcination", "source": "ullmann"},
    {"id": "hall-heroult", "name": "Hall–Héroult aluminium smelting", "equation": "2 Al2O3 + 3 C -> 4 Al + 3 CO2",
     "inputs": [("aluminium-oxide", "Al2O3"), ("carbon", "C")], "outputs": [("aluminium", "Al")],
     "conditions": "alumina dissolved in molten cryolite Na₃AlF₆, ~960 °C, carbon anodes",
     "yield": 0.94, "yieldBasis": "Faradaic (current) efficiency",
     "kind": "molten-salt electrolysis", "source": "ullmann"},
    {"id": "blast-furnace", "name": "Blast furnace ironmaking", "equation": "Fe2O3 + 3 CO -> 2 Fe + 3 CO2",
     "inputs": [("iron-iii-oxide", "Fe2O3"), ("carbon-monoxide", "CO")], "outputs": [("iron", "Fe")],
     "conditions": "coke + hot blast; ~1500 °C hearth; product is pig iron with ~4 % C (near the Fe–C eutectic)",
     "yield": None, "yieldBasis": "iron recovery is high but reported per plant; product is an Fe–C alloy, not pure Fe",
     "kind": "carbothermal reduction", "source": "ullmann"},
    {"id": "electrorefining-cu", "name": "Electrolytic copper refining", "equation": "Cu(anode) -> Cu(cathode)",
     "inputs": [("copper", "Cu")], "outputs": [("copper", "Cu")],
     "conditions": "CuSO₄/H₂SO₄ electrolyte, ~0.3 V, 60–65 °C; Ag, Au collect in anode slime",
     "yield": 0.95, "yieldBasis": "cathode current efficiency; product ≥99.99 % Cu",
     "kind": "electrolysis", "source": "ullmann"},
    {"id": "claus", "name": "Claus sulfur recovery", "equation": "2 H2S + SO2 -> 3 S + 2 H2O",
     "inputs": [("hydrogen-sulfide", "H2S"), ("sulfur-dioxide", "SO2")], "outputs": [("sulfur", "S")],
     "conditions": "thermal stage + 2–3 Al₂O₃/TiO₂ catalytic stages, 200–350 °C",
     "yield": 0.96, "yieldBasis": "sulfur recovery with three catalytic stages",
     "kind": "catalytic redox", "source": "ullmann"},
    {"id": "fermentation", "name": "Ethanol by yeast fermentation", "equation": "C6H12O6 -> 2 C2H5OH + 2 CO2",
     "inputs": [("glucose", "C6H12O6")], "outputs": [("ethanol", "C2H5OH"), ("carbon-dioxide", "CO2")],
     "conditions": "Saccharomyces cerevisiae, 30–35 °C, anaerobic",
     "yield": 0.90, "yieldBasis": "fraction of the theoretical (Gay-Lussac) ethanol yield",
     "kind": "biochemical", "source": "ullmann"},
    {"id": "ethene-hydration", "name": "Direct hydration of ethene", "equation": "C2H4 + H2O -> C2H5OH",
     "inputs": [("ethene", "C2H4"), ("water", "H2O")], "outputs": [("ethanol", "C2H5OH")],
     "conditions": "H₃PO₄ on silica, ~300 °C, 60–70 bar",
     "yield": 0.95, "yieldBasis": "overall with recycle; single-pass conversion ~5 %",
     "kind": "catalytic addition", "source": "ullmann"},
    {"id": "methanol-synthesis", "name": "Methanol synthesis", "equation": "CO + 2 H2 -> CH3OH",
     "inputs": [("carbon-monoxide", "CO"), ("hydrogen", "H2")], "outputs": [("methanol", "CH3OH")],
     "conditions": "Cu/ZnO/Al₂O₃, 250 °C, 50–100 bar",
     "yield": 0.99, "yieldBasis": "selectivity to methanol (conversion limited per pass, gas recycled)",
     "kind": "catalytic synthesis", "source": "ullmann"},
    {"id": "carbonylation", "name": "Methanol carbonylation (Monsanto / Cativa)", "equation": "CH3OH + CO -> CH3COOH",
     "inputs": [("methanol", "CH3OH"), ("carbon-monoxide", "CO")], "outputs": [("acetic-acid", "CH3COOH")],
     "conditions": "Rh (Monsanto) or Ir (Cativa) iodide catalyst, 150–200 °C, 30–60 bar",
     "yield": 0.99, "yieldBasis": "selectivity based on methanol",
     "kind": "homogeneous catalysis", "source": "ullmann"},
    {"id": "wacker", "name": "Wacker oxidation", "equation": "2 C2H4 + O2 -> 2 CH3CHO",
     "inputs": [("ethene", "C2H4"), ("oxygen", "O2")], "outputs": [("ethanal", "CH3CHO")],
     "conditions": "PdCl₂ / CuCl₂ in water, 120–130 °C",
     "yield": 0.95, "yieldBasis": "selectivity to acetaldehyde",
     "kind": "homogeneous catalysis", "source": "ullmann"},
    {"id": "calcination", "name": "Limestone calcination (lime burning)", "equation": "CaCO3 -> CaO + CO2",
     "inputs": [("calcium-carbonate", "CaCO3")], "outputs": [("calcium-oxide", "CaO"), ("carbon-dioxide", "CO2")],
     "conditions": "shaft or rotary kiln, 900–1100 °C (CO₂ pressure reaches 1 atm at ~898 °C)",
     "yield": None, "yieldBasis": "near-complete decomposition; reported as residual CO₂ in the lime",
     "kind": "thermal decomposition", "source": "ullmann"},
    {"id": "czochralski", "name": "Czochralski single-crystal growth", "equation": "Si(l) -> Si(single crystal)",
     "inputs": [("silicon", "Si")], "outputs": [("silicon", "Si")],
     "conditions": "seed pulled from a melt at 1414 °C in a silica crucible under Ar",
     "yield": None, "yieldBasis": "crystal growth; yield is quoted per ingot, not stoichiometrically",
     "kind": "crystal growth", "source": "ullmann"},
    {"id": "kroll", "name": "Kroll process (titanium sponge)", "equation": "TiCl4 + 2 Mg -> Ti + 2 MgCl2",
     "inputs": [("titanium-tetrachloride", "TiCl4"), ("magnesium", "Mg")], "outputs": [("titanium", "Ti")],
     "conditions": "Mg reduction under Ar, 800–850 °C; MgCl₂ recycled by electrolysis",
     "yield": None, "yieldBasis": "batch process; reported per retort",
     "kind": "metallothermic reduction", "source": "ullmann"},
    {"id": "mond", "name": "Mond process (nickel carbonyl refining)", "equation": "Ni + 4 CO -> Ni(CO)4",
     "inputs": [("nickel", "Ni"), ("carbon-monoxide", "CO")], "outputs": [("nickel", "Ni")],
     "conditions": "Ni(CO)₄ forms at ~50 °C, decomposes to 99.99 % Ni at ~230 °C",
     "yield": None, "yieldBasis": "refining loop; product purity is the figure of merit",
     "kind": "vapour-phase refining", "source": "ullmann"},
]

# ------------------------------------------------------------------ alloys
ALLOYS = [
    {"id": "brass-c260", "name": "Cartridge brass (C26000)", "composition": {"Cu": 70, "Zn": 30},
     "density": 8.53, "melting": "915–955 °C", "phase": "α-brass (FCC solid solution)",
     "uses": "ammunition cases, radiator cores, hardware", "fabrication": "co-melting in an induction furnace → casting → cold rolling / deep drawing"},
    {"id": "sterling-silver", "name": "Sterling silver", "composition": {"Ag": 92.5, "Cu": 7.5},
     "density": 10.36, "melting": "802–893 °C", "phase": "Ag-rich α + Ag–Cu eutectic",
     "uses": "jewellery, cutlery", "fabrication": "melted and cast; Cu hardens the soft Ag (hypoeutectic Ag–Cu)",
     "eutectic": "cu-ag"},
    {"id": "ss-304", "name": "Stainless steel 304 (18/8)", "composition": {"Fe": 71, "Cr": 19, "Ni": 9, "Mn": 1},
     "density": 8.00, "melting": "1400–1450 °C", "phase": "austenite (FCC γ-Fe)",
     "uses": "kitchen equipment, chemical plant", "fabrication": "electric-arc furnace → argon-oxygen decarburization (AOD) → continuous casting"},
    {"id": "ss-316", "name": "Stainless steel 316", "composition": {"Fe": 66.5, "Cr": 17, "Ni": 12, "Mo": 2.5, "Mn": 2},
     "density": 8.00, "melting": "1375–1400 °C", "phase": "austenite (FCC γ-Fe)",
     "uses": "marine and surgical hardware — Mo resists chloride pitting", "fabrication": "EAF → AOD → casting / hot rolling"},
    {"id": "steel-1045", "name": "Medium-carbon steel AISI 1045", "composition": {"Fe": 98.8, "C": 0.45, "Mn": 0.75},
     "density": 7.85, "melting": "~1480–1520 °C", "phase": "ferrite + pearlite (hypoeutectoid, 0.45 < 0.76 wt% C)",
     "uses": "shafts, gears, axles", "fabrication": "BOF/EAF steelmaking → hot rolling; quench & temper for strength",
     "eutectic": "fe-c"},
    {"id": "grey-cast-iron", "name": "Grey cast iron", "composition": {"Fe": 93.8, "C": 3.4, "Si": 2.2, "Mn": 0.6},
     "density": 7.15, "melting": "~1150–1200 °C", "phase": "graphite flakes in a pearlitic matrix (near-eutectic Fe–C)",
     "uses": "engine blocks, machine bases, cookware", "fabrication": "cupola melting → sand casting; Si promotes graphite",
     "eutectic": "fe-c"},
    {"id": "al-2024", "name": "Duralumin 2024", "composition": {"Al": 93.5, "Cu": 4.4, "Mg": 1.5, "Mn": 0.6},
     "density": 2.78, "melting": "502–638 °C", "phase": "α-Al + Al₂CuMg (S) precipitates",
     "uses": "aircraft fuselage skins", "fabrication": "DC casting → rolling → solution treat + age harden (T3/T4)"},
    {"id": "al-6061", "name": "Aluminium 6061", "composition": {"Al": 97.9, "Mg": 1.0, "Si": 0.6, "Cu": 0.28, "Cr": 0.2},
     "density": 2.70, "melting": "582–652 °C", "phase": "α-Al + Mg₂Si precipitates",
     "uses": "bicycle frames, structural extrusions", "fabrication": "DC casting → extrusion → T6 heat treatment"},
    {"id": "solder-sn63pb37", "name": "Eutectic solder Sn63Pb37", "composition": {"Sn": 63, "Pb": 37},
     "density": 8.40, "melting": "183 °C (sharp — eutectic)", "phase": "lamellar Sn(β) + Pb(α) eutectic",
     "uses": "electronics (legacy / exempt)", "fabrication": "melting & casting into bar or wire; the near-eutectic composition solidifies at one temperature",
     "eutectic": "pb-sn"},
    {"id": "sac305", "name": "Lead-free solder SAC305", "composition": {"Sn": 96.5, "Ag": 3.0, "Cu": 0.5},
     "density": 7.37, "melting": "217–220 °C", "phase": "β-Sn + Ag₃Sn + Cu₆Sn₅ (near ternary eutectic)",
     "uses": "RoHS electronics", "fabrication": "alloyed melt → powder atomization for solder paste"},
    {"id": "invar-36", "name": "Invar 36", "composition": {"Fe": 64, "Ni": 36},
     "density": 8.05, "melting": "~1427 °C", "phase": "FCC Fe–Ni (magneto-volume anomaly)",
     "uses": "precision instruments, LNG tanks — CTE ≈ 1.2 ppm/K near room temperature", "fabrication": "vacuum induction melting → forging"},
    {"id": "nichrome", "name": "Nichrome 80/20", "composition": {"Ni": 80, "Cr": 20},
     "density": 8.40, "melting": "~1400 °C", "phase": "FCC Ni–Cr solid solution; Cr₂O₃ protective scale",
     "uses": "heating elements (ρₑ ≈ 1.1 µΩ·m)", "fabrication": "vacuum melting → wire drawing"},
    {"id": "constantan", "name": "Constantan", "composition": {"Cu": 55, "Ni": 45},
     "density": 8.90, "melting": "1221–1300 °C", "phase": "FCC Cu–Ni (complete solid solubility)",
     "uses": "thermocouples (type T/J/E), strain gauges — near-zero temperature coefficient of resistance",
     "fabrication": "melting → wire drawing"},
    {"id": "monel-400", "name": "Monel 400", "composition": {"Ni": 66.5, "Cu": 31.5, "Fe": 1.2, "Mn": 0.8},
     "density": 8.80, "melting": "1300–1350 °C", "phase": "FCC Ni–Cu solid solution",
     "uses": "seawater valves, pumps", "fabrication": "smelted from Ni–Cu ore without separating the metals"},
    {"id": "ti-6al-4v", "name": "Ti-6Al-4V (Grade 5)", "composition": {"Ti": 90, "Al": 6, "V": 4},
     "density": 4.43, "melting": "1604–1660 °C", "phase": "α (HCP) + β (BCC) — Al stabilizes α, V stabilizes β",
     "uses": "aerospace structures, orthopaedic implants", "fabrication": "Kroll sponge + master alloy → vacuum arc remelting (VAR)"},
    {"id": "nitinol", "name": "Nitinol (NiTi)", "composition": {"Ni": 55, "Ti": 45},
     "density": 6.45, "melting": "~1310 °C", "phase": "B2 austenite ⇌ B19′ martensite (shape memory)",
     "uses": "stents, orthodontic wire", "fabrication": "vacuum induction / arc melting → hot working → shape-setting anneal"},
    {"id": "woods-metal", "name": "Wood's metal", "composition": {"Bi": 50, "Pb": 26.7, "Sn": 13.3, "Cd": 10},
     "density": 9.7, "melting": "70 °C (eutectic)", "phase": "quaternary eutectic",
     "uses": "fusible plugs, sprinkler links", "fabrication": "melting the metals together (toxic Pb, Cd)"},
    {"id": "fields-metal", "name": "Field's metal", "composition": {"Bi": 32.5, "In": 51, "Sn": 16.5},
     "density": 7.88, "melting": "62 °C (eutectic)", "phase": "ternary eutectic", "uses": "non-toxic fusible alloy, casting",
     "fabrication": "melting the metals together"},
    {"id": "roses-metal", "name": "Rose's metal", "composition": {"Bi": 50, "Pb": 25, "Sn": 25},
     "density": 9.3, "melting": "~98 °C", "phase": "near-ternary eutectic", "uses": "fusible links",
     "fabrication": "melting the metals together"},
    {"id": "galinstan", "name": "Galinstan", "composition": {"Ga": 68.5, "In": 21.5, "Sn": 10},
     "density": 6.44, "melting": "−19 °C", "phase": "liquid at room temperature (ternary eutectic)",
     "uses": "non-toxic thermometer fluid, liquid-metal thermal interface", "fabrication": "mixing the metals under inert gas"},
]

# ------------------------------------------------------------- eutectic systems
# boundaries: polylines of (wt% B, T °C). A is the left component.
EUTECTICS = [
    {"id": "pb-sn", "name": "Lead–tin (solder)", "A": "Pb", "B": "Sn", "TmA": 327.5, "TmB": 231.9,
     "TE": 183.0, "xE": 61.9, "xAlpha": 18.3, "xBeta": 97.8, "alpha": "α (Pb-rich FCC)", "beta": "β (Sn-rich BCT)",
     "solvusA": [(18.3, 183.0), (11.0, 150.0), (2.0, 0.0)], "solvusB": [(97.8, 183.0), (99.8, 0.0)],
     "Tmin": 0, "Tmax": 350, "source": "callister",
     "note": "The textbook eutectic: Sn63Pb37 solder melts sharply at 183 °C."},
    {"id": "cu-ag", "name": "Copper–silver", "A": "Cu", "B": "Ag", "TmA": 1085.0, "TmB": 961.8,
     "TE": 779.0, "xE": 71.9, "xAlpha": 8.0, "xBeta": 91.2, "alpha": "α (Cu-rich FCC)", "beta": "β (Ag-rich FCC)",
     "solvusA": [(8.0, 779.0), (0.5, 200.0)], "solvusB": [(91.2, 779.0), (99.5, 200.0)],
     "Tmin": 200, "Tmax": 1200, "source": "callister",
     "note": "Both FCC, yet a miscibility gap — the 13 % size mismatch of Cu and Ag atoms. Sterling silver sits on the Ag side."},
    {"id": "al-si", "name": "Aluminium–silicon (casting alloys)", "A": "Al", "B": "Si", "TmA": 660.3, "TmB": 1414.0,
     "TE": 577.0, "xE": 12.6, "xAlpha": 1.65, "xBeta": 99.99, "alpha": "α (Al FCC)", "beta": "Si (diamond cubic)",
     "solvusA": [(1.65, 577.0), (0.05, 200.0)], "solvusB": [(99.99, 577.0), (99.99, 200.0)],
     "Tmin": 200, "Tmax": 1500, "source": "asm-pd",
     "note": "A356/A413 casting alloys sit near 7–12 % Si: the eutectic gives fluidity; Na or Sr 'modifies' the coarse Si plates."},
    {"id": "bi-sn", "name": "Tin–bismuth (low-temperature solder)", "A": "Sn", "B": "Bi", "TmA": 231.9, "TmB": 271.4,
     "TE": 139.0, "xE": 58.0, "xAlpha": 21.0, "xBeta": 99.9, "alpha": "β-Sn (Bi dissolved)", "beta": "Bi (rhombohedral)",
     "solvusA": [(21.0, 139.0), (4.0, 20.0)], "solvusB": [(99.9, 139.0), (99.9, 20.0)],
     "Tmin": 20, "Tmax": 300, "source": "asm-pd",
     "note": "Sn42Bi58 — the low-temperature lead-free solder for heat-sensitive assemblies."},
    {"id": "au-si", "name": "Gold–silicon (die attach)", "A": "Au", "B": "Si", "TmA": 1064.2, "TmB": 1414.0,
     "TE": 363.0, "xE": 3.16, "xAlpha": 0.0, "xBeta": 100.0, "alpha": "Au (FCC)", "beta": "Si (diamond cubic)",
     "solvusA": [(0.0, 363.0), (0.0, 20.0)], "solvusB": [(100.0, 363.0), (100.0, 20.0)],
     "Tmin": 20, "Tmax": 1500, "source": "asm-pd",
     "note": "A 'deep' eutectic: 363 °C is ~700 °C below Au's melting point — far deeper than ideal mixing predicts. Used to bond chips and to grow Si nanowires (VLS)."},
    {"id": "nacl-h2o", "name": "Salt–water (brine / road de-icing)", "A": "H2O", "B": "NaCl", "TmA": 0.0, "TmB": 801.0,
     "TE": -21.1, "xE": 23.3, "xAlpha": 0.0, "xBeta": 61.9, "alpha": "ice", "beta": "NaCl·2H₂O (hydrohalite)",
     "liquidusB": [(23.3, -21.1), (26.3, 0.1), (28.2, 100.0)],
     "solidusB": [(61.9, -21.1), (61.9, 0.1), (100.0, 0.11), (100.0, 110.0)],
     "solvusA": [(0.0, -21.1), (0.0, -40.0)], "solvusB": [(61.9, -21.1), (61.9, -40.0)],
     "Tmin": -40, "Tmax": 110, "xMax": 35, "source": "crc",
     "note": "Why road salt stops working below ≈ −21 °C. The salt-side liquidus is NaCl's solubility curve; above 0.1 °C the solid is anhydrous NaCl."},
    {"id": "chcl-urea", "name": "Choline chloride–urea (deep eutectic solvent)", "A": "urea", "B": "choline chloride",
     "TmA": 133.0, "TmB": 302.0, "TE": 12.0, "xE": 53.75, "xAlpha": 0.0, "xBeta": 100.0,
     "alpha": "urea (s)", "beta": "choline chloride (s)",
     "solvusA": [(0.0, 12.0), (0.0, -20.0)], "solvusB": [(100.0, 12.0), (100.0, -20.0)],
     "Tmin": -20, "Tmax": 320, "source": "abbott2003",
     "formulaA": "CH4N2O", "formulaB": "C5H14ClNO",
     "note": "1 : 2 ChCl : urea (molar) melts at 12 °C although its components melt at 133 °C and ~302 °C (decomp.). Hydrogen bonding makes this far deeper than ideal. The ChCl 'melting point' is really decomposition."},
]

# enthalpies of fusion (kJ/mol) for the ideal-solution eutectic estimate
DH_FUS = {"Pb": 4.77, "Sn": 7.03, "Cu": 13.26, "Ag": 11.28, "Al": 10.71, "Si": 50.21,
          "Bi": 11.30, "Au": 12.55, "H2O": 6.01, "NaCl": 28.16}

# Fe–Fe₃C (metastable) — drawn from invariant points; not a simple eutectic
FE_C = {
    "id": "fe-c", "name": "Iron–carbon (Fe–Fe₃C, steels & cast irons)", "A": "Fe", "B": "C",
    "Tmin": 400, "Tmax": 1600, "xMax": 6.7, "source": "callister",
    "lines": {
        "liquidus": [(0.0, 1538), (0.53, 1493), (4.30, 1147), (6.70, 1227)],
        "solidus γ": [(0.17, 1493), (2.14, 1147)],
        "δ solidus": [(0.0, 1538), (0.09, 1493)],
        "peritectic": [(0.09, 1493), (0.53, 1493)],
        "A3 (γ/α+γ)": [(0.0, 912), (0.76, 727)],
        "Acm (γ/γ+Fe₃C)": [(0.76, 727), (2.14, 1147)],
        "eutectic 1147 °C": [(2.14, 1147), (6.70, 1147)],
        "eutectoid A1 727 °C": [(0.022, 727), (6.70, 727)],
        "α solvus": [(0.022, 727), (0.0, 400)],
        "α/α+γ": [(0.0, 912), (0.022, 727)],
    },
    "labels": [(0.35, 1300, "γ austenite"), (3.0, 1350, "L"), (3.3, 1250, "γ + L"),
               (0.25, 790, "α+γ"), (3.5, 950, "γ + Fe₃C"), (3.5, 550, "α + Fe₃C (pearlite)")],
    "points": {"eutectic": {"T": 1147, "x": 4.30, "name": "ledeburite (γ + Fe₃C)"},
               "eutectoid": {"T": 727, "x": 0.76, "name": "pearlite (α + Fe₃C lamellae)"},
               "peritectic": {"T": 1493, "x": 0.17, "name": "δ + L → γ"}},
    "note": "Steels < 2.14 wt% C, cast irons > 2.14. Blast-furnace pig iron (~4 % C) is near the 4.30 % eutectic — why it casts so well.",
}


# ------------------------------------------------------------------ helpers
def _elem_density():
    from . import elements
    return {e["symbol"]: e.get("density") for e in elements.all_elements()}


def alloy_detail(alloy_id: str) -> dict:
    a = next((x for x in ALLOYS if x["id"] == alloy_id), None)
    if not a:
        raise ValueError("Unknown alloy")
    rho = _elem_density()
    comp = a["composition"]
    tot = sum(comp.values())
    moles = {el: w / stoich.ATOMIC_WEIGHTS[el] for el, w in comp.items()}
    mt = sum(moles.values())
    at_pct = {el: round(100 * n / mt, 2) for el, n in moles.items()}
    inv = sum((w / tot) / rho[el] for el, w in comp.items() if rho.get(el))
    rom = 1 / inv if inv else None
    return {**a, "atomicPct": at_pct,
            "density_ruleOfMixtures": round(rom, 3) if rom else None,
            "excessVolume_pct": round(100 * (rom / a["density"] - 1), 2) if rom else None,
            "avgMolarMass": round(tot / mt, 3),
            "method": "1/ρ = Σ wᵢ/ρᵢ (ideal mixing of pure-element volumes)"}


def _interp_T_at_x(poly, x):
    """Temperature on a boundary polyline at composition x (polyline sorted by x)."""
    pts = sorted(poly, key=lambda p: p[0])
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return t0 if x1 == x0 else t0 + (t1 - t0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def _interp_x_at_T(poly, T):
    """Composition on a boundary polyline at temperature T (polyline ordered by T)."""
    pts = sorted(poly, key=lambda p: p[1])
    if T <= pts[0][1]:
        return pts[0][0]
    for (x0, t0), (x1, t1) in zip(pts, pts[1:]):
        if t0 <= T <= t1:
            return x0 if t1 == t0 else x0 + (x1 - x0) * (T - t0) / (t1 - t0)
    return pts[-1][0]


def _eut(sys_id):
    s = next((e for e in EUTECTICS if e["id"] == sys_id), None)
    if not s:
        raise ValueError("Unknown eutectic system")
    s = dict(s)
    s.setdefault("liquidusA", [(0.0, s["TmA"]), (s["xE"], s["TE"])])
    s.setdefault("liquidusB", [(s["xE"], s["TE"]), (100.0, s["TmB"])])
    s.setdefault("solidusA", [(0.0, s["TmA"]), (s["xAlpha"], s["TE"])])
    s.setdefault("solidusB", [(s["xBeta"], s["TE"]), (100.0, s["TmB"])])
    s.setdefault("xMax", 100)
    return s


def eutectic_system(sys_id: str) -> dict:
    if sys_id == "fe-c":
        return {**FE_C, "type": "fe-c"}
    s = _eut(sys_id)
    s["type"] = "binary-eutectic"
    s["idealPrediction"] = ideal_eutectic(s)
    return s


def ideal_eutectic(s) -> dict | None:
    """Schröder–van Laar ideal-solution liquidus intersection (no solid solubility)."""
    A, B = s["A"], s["B"]
    if A not in DH_FUS or B not in DH_FUS:
        return None
    TA, TB = s["TmA"] + 273.15, s["TmB"] + 273.15
    hA, hB = DH_FUS[A] * 1000, DH_FUS[B] * 1000

    def xA(T): return math.exp(-hA / R * (1 / T - 1 / TA))
    def xB(T): return math.exp(-hB / R * (1 / T - 1 / TB))
    lo, hi = 1.0, min(TA, TB)
    for _ in range(200):  # xA + xB = 1 at the eutectic
        mid = (lo + hi) / 2
        if xA(mid) + xB(mid) > 1:
            hi = mid
        else:
            lo = mid
    T = (lo + hi) / 2
    xb = xB(T)
    MA = stoich.molar_mass(A) if A != "H2O" else 18.015
    MB = stoich.molar_mass(B)
    wB = 100 * xb * MB / (xb * MB + (1 - xb) * MA)
    return {"TE_C": round(T - 273.15, 1), "xE_wtB": round(wB, 1), "xE_molB": round(100 * xb, 1),
            "deviation_K": round(s["TE"] - (T - 273.15), 1),
            "method": "ideal liquid, immiscible solids: ln xᵢ = −ΔH_fus,ᵢ/R·(1/T − 1/T_m,ᵢ)"}


def lever(sys_id: str, x: float, T: float) -> dict:
    """Phases present, their compositions and mass fractions at (x wt% B, T °C)."""
    if sys_id == "fe-c":
        return _lever_fec(x, T)
    s = _eut(sys_id)
    if not 0 <= x <= s["xMax"]:
        raise ValueError(f"Composition must be 0–{s['xMax']} wt% {s['B']}")
    left = x <= s["xE"]
    liq_T = _interp_T_at_x(s["liquidusA"] if left else s["liquidusB"], x)
    res = {"x": x, "T": T, "system": s["name"]}
    if T >= liq_T:
        return {**res, "region": "L", "phases": [{"name": "liquid", "x": x, "fraction": 1.0}]}
    if T >= s["TE"]:
        if left:
            xs = _interp_x_at_T(s["solidusA"], T)
            if x <= xs:
                return {**res, "region": s["alpha"], "phases": [{"name": s["alpha"], "x": x, "fraction": 1.0}]}
            xl = _interp_x_at_T(s["liquidusA"], T)
            fS = (xl - x) / (xl - xs)
            return {**res, "region": f"{s['alpha']} + L",
                    "phases": [{"name": s["alpha"], "x": round(xs, 2), "fraction": round(fS, 4)},
                               {"name": "liquid", "x": round(xl, 2), "fraction": round(1 - fS, 4)}],
                    "tieLine": [xs, xl]}
        xs = _interp_x_at_T(s["solidusB"], T)
        if x >= xs:
            return {**res, "region": s["beta"], "phases": [{"name": s["beta"], "x": x, "fraction": 1.0}]}
        xl = _interp_x_at_T(s["liquidusB"], T)
        fS = (x - xl) / (xs - xl)
        return {**res, "region": f"L + {s['beta']}",
                "phases": [{"name": "liquid", "x": round(xl, 2), "fraction": round(1 - fS, 4)},
                           {"name": s["beta"], "x": round(xs, 2), "fraction": round(fS, 4)}],
                "tieLine": [xl, xs]}
    xa = _interp_x_at_T(s["solvusA"], T)
    xb = _interp_x_at_T(s["solvusB"], T)
    if x <= xa:
        return {**res, "region": s["alpha"], "phases": [{"name": s["alpha"], "x": x, "fraction": 1.0}]}
    if x >= xb:
        return {**res, "region": s["beta"], "phases": [{"name": s["beta"], "x": x, "fraction": 1.0}]}
    fB = (x - xa) / (xb - xa)
    out = {**res, "region": f"{s['alpha']} + {s['beta']}",
           "phases": [{"name": s["alpha"], "x": round(xa, 2), "fraction": round(1 - fB, 4)},
                      {"name": s["beta"], "x": round(xb, 2), "fraction": round(fB, 4)}],
           "tieLine": [xa, xb]}
    # microconstituents just below T_E (Callister eq. 9.10–9.13)
    xA_E, xB_E = s["xAlpha"], s["xBeta"]
    if xA_E < x < xB_E:
        if x <= s["xE"]:
            we = (x - xA_E) / (s["xE"] - xA_E)
            out["microconstituents"] = [{"name": f"primary {s['alpha']}", "fraction": round(1 - we, 4)},
                                        {"name": "eutectic", "fraction": round(we, 4)}]
        else:
            we = (xB_E - x) / (xB_E - s["xE"])
            out["microconstituents"] = [{"name": "eutectic", "fraction": round(we, 4)},
                                        {"name": f"primary {s['beta']}", "fraction": round(1 - we, 4)}]
    return out


def _lever_fec(x, T):
    if not 0 <= x <= 6.7:
        raise ValueError("Composition must be 0–6.70 wt% C")
    res = {"x": x, "T": T, "system": FE_C["name"]}
    if T >= 727 or T < 400:
        region = "above the eutectoid — use the diagram" if T >= 727 else "below diagram range"
        return {**res, "region": region, "phases": [],
                "note": "Lever-rule readout is provided just below the 727 °C eutectoid, where steel microstructure is set."}
    xa, xc = 0.022, 6.70
    fC = (x - xa) / (xc - xa) if x > xa else 0.0
    out = {**res, "region": "α ferrite + Fe₃C cementite",
           "phases": [{"name": "α ferrite", "x": xa, "fraction": round(1 - fC, 4)},
                      {"name": "Fe₃C cementite", "x": xc, "fraction": round(fC, 4)}],
           "tieLine": [xa, xc]}
    if xa < x <= 0.76:
        wp = (x - xa) / (0.76 - xa)
        out["microconstituents"] = [{"name": "proeutectoid ferrite", "fraction": round(1 - wp, 4)},
                                    {"name": "pearlite", "fraction": round(wp, 4)}]
        out["classification"] = "hypoeutectoid steel"
    elif 0.76 < x <= 2.14:
        wp = (6.70 - x) / (6.70 - 0.76)
        out["microconstituents"] = [{"name": "pearlite", "fraction": round(wp, 4)},
                                    {"name": "proeutectoid cementite", "fraction": round(1 - wp, 4)}]
        out["classification"] = "hypereutectoid steel"
    elif x > 2.14:
        out["classification"] = "cast iron (white/grey depending on Si and cooling rate)"
    else:
        out["classification"] = "ferritic iron"
    return out


def listing():
    return {
        "alloys": [{k: a[k] for k in ("id", "name", "composition", "density", "melting", "phase")} for a in ALLOYS],
        "eutectics": [{"id": e["id"], "name": e["name"], "A": e["A"], "B": e["B"], "TE": e["TE"], "xE": e["xE"]}
                      for e in EUTECTICS] + [{"id": "fe-c", "name": FE_C["name"], "A": "Fe", "B": "C",
                                              "TE": 1147, "xE": 4.30}],
    }
