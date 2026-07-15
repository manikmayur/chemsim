"""Organic synthesis route planner.

A curated directed graph of classic (mostly undergraduate) organic
transformations. Each edge is a real named reaction with reagents, conditions,
and a *representative* isolated yield drawn from teaching-lab and literature
ranges — real syntheses vary with scale and technique, so yields are labelled
"typical". Route finding maximizes overall yield (Dijkstra on -log(yield)).
"""
from __future__ import annotations

import heapq
import math

COMPOUNDS = {
    # aromatic series
    "benzene":        {"name": "Benzene",            "formula": "C6H6",      "family": "aromatic"},
    "nitrobenzene":   {"name": "Nitrobenzene",       "formula": "C6H5NO2",   "family": "aromatic"},
    "aniline":        {"name": "Aniline",            "formula": "C6H5NH2",   "family": "aromatic"},
    "acetanilide":    {"name": "Acetanilide",        "formula": "C8H9NO",    "family": "aromatic"},
    "p-nitroaniline": {"name": "4-Nitroaniline",     "formula": "C6H6N2O2",  "family": "aromatic"},
    "bromobenzene":   {"name": "Bromobenzene",       "formula": "C6H5Br",    "family": "aromatic"},
    "chlorobenzene":  {"name": "Chlorobenzene",      "formula": "C6H5Cl",    "family": "aromatic"},
    "phenol":         {"name": "Phenol",             "formula": "C6H5OH",    "family": "aromatic"},
    "toluene":        {"name": "Toluene",            "formula": "C7H8",      "family": "aromatic"},
    "benzaldehyde":   {"name": "Benzaldehyde",       "formula": "C7H6O",     "family": "aromatic"},
    "benzoic-acid":   {"name": "Benzoic acid",       "formula": "C7H6O2",    "family": "aromatic"},
    "benzyl-alcohol": {"name": "Benzyl alcohol",     "formula": "C7H8O",     "family": "aromatic"},
    "acetophenone":   {"name": "Acetophenone",       "formula": "C8H8O",     "family": "aromatic"},
    "ethylbenzene":   {"name": "Ethylbenzene",       "formula": "C8H10",     "family": "aromatic"},
    "styrene":        {"name": "Styrene",            "formula": "C8H8",      "family": "aromatic"},
    "benzenesulfonic-acid": {"name": "Benzenesulfonic acid", "formula": "C6H6O3S", "family": "aromatic"},
    "salicylic-acid": {"name": "Salicylic acid",     "formula": "C7H6O3",    "family": "aromatic"},
    "aspirin":        {"name": "Aspirin (acetylsalicylic acid)", "formula": "C9H8O4", "family": "aromatic"},
    "methyl-salicylate": {"name": "Methyl salicylate (oil of wintergreen)", "formula": "C8H8O3", "family": "aromatic"},
    "sulfanilamide":  {"name": "Sulfanilamide",      "formula": "C6H8N2O2S", "family": "aromatic"},
    "phenylmagnesium-bromide": {"name": "Phenylmagnesium bromide", "formula": "C6H5MgBr", "family": "organometallic"},
    "triphenylmethanol": {"name": "Triphenylmethanol", "formula": "C19H16O", "family": "aromatic"},
    "benzophenone":   {"name": "Benzophenone",       "formula": "C13H10O",   "family": "aromatic"},
    "azo-dye":        {"name": "Para Red (azo dye)", "formula": "C16H11N3O3","family": "aromatic"},

    # aliphatic C2 series
    "ethene":         {"name": "Ethene (ethylene)",  "formula": "C2H4",      "family": "aliphatic"},
    "ethyne":         {"name": "Ethyne (acetylene)", "formula": "C2H2",      "family": "aliphatic"},
    "ethanol":        {"name": "Ethanol",            "formula": "C2H5OH",    "family": "aliphatic"},
    "ethanal":        {"name": "Ethanal (acetaldehyde)", "formula": "CH3CHO","family": "aliphatic"},
    "acetic-acid":    {"name": "Acetic acid",        "formula": "CH3COOH",   "family": "aliphatic"},
    "ethyl-acetate":  {"name": "Ethyl acetate",      "formula": "CH3COOC2H5","family": "aliphatic"},
    "bromoethane":    {"name": "Bromoethane",        "formula": "C2H5Br",    "family": "aliphatic"},
    "ethylamine":     {"name": "Ethylamine",         "formula": "C2H5NH2",   "family": "aliphatic"},
    "acetamide":      {"name": "Acetamide",          "formula": "CH3CONH2",  "family": "aliphatic"},
    "acetyl-chloride":{"name": "Acetyl chloride",    "formula": "CH3COCl",   "family": "aliphatic"},

    # C3 series
    "propene":        {"name": "Propene",            "formula": "C3H6",      "family": "aliphatic"},
    "2-propanol":     {"name": "2-Propanol (isopropanol)", "formula": "C3H8O", "family": "aliphatic"},
    "acetone":        {"name": "Acetone",            "formula": "C3H6O",     "family": "aliphatic"},
}

# from, to, name, reagents, conditions, typical fractional yield, class
REACTIONS = [
    # --- benzene ring functionalization (electrophilic aromatic substitution) ---
    ("benzene", "nitrobenzene", "Nitration",
     "conc. HNO₃ / conc. H₂SO₄", "50–55 °C, keep below 60 °C", 0.85, "EAS"),
    ("benzene", "bromobenzene", "Bromination",
     "Br₂, FeBr₃ catalyst", "room temp, anhydrous", 0.75, "EAS"),
    ("benzene", "chlorobenzene", "Chlorination",
     "Cl₂, AlCl₃ catalyst", "room temp, anhydrous", 0.78, "EAS"),
    ("benzene", "toluene", "Friedel–Crafts alkylation",
     "CH₃Cl, AlCl₃ catalyst", "anhydrous; polyalkylation limits yield", 0.55, "EAS"),
    ("benzene", "acetophenone", "Friedel–Crafts acylation",
     "CH₃COCl, AlCl₃ (≥1 equiv)", "reflux in CS₂ or DCM", 0.80, "EAS"),
    ("benzene", "ethylbenzene", "Friedel–Crafts alkylation",
     "CH₃CH₂Cl, AlCl₃", "industrial: ethene + H₃PO₄/zeolite", 0.60, "EAS"),
    ("benzene", "benzenesulfonic-acid", "Sulfonation",
     "fuming H₂SO₄ (oleum, SO₃)", "40–60 °C; reversible", 0.80, "EAS"),

    # --- nitro / amine chemistry ---
    ("nitrobenzene", "aniline", "Reduction of nitro group",
     "Sn / conc. HCl, then NaOH  (or H₂, Pd/C)", "reflux", 0.85, "reduction"),
    ("aniline", "acetanilide", "N-Acetylation",
     "acetic anhydride", "aqueous, room temp — a classic teaching prep", 0.83, "acylation"),
    ("acetanilide", "p-nitroaniline", "Nitration then hydrolysis",
     "1) HNO₃/H₂SO₄ at 0–5 °C  2) H₂O⁺/heat to remove acetyl",
     "amide protecting group directs para and prevents over-oxidation", 0.65, "EAS+hydrolysis"),
    ("aniline", "azo-dye", "Diazotization + azo coupling",
     "1) NaNO₂/HCl at 0–5 °C  2) β-naphthol/NaOH", "keep diazonium below 5 °C", 0.70, "diazonium"),
    ("aniline", "phenol", "Diazotization + hydrolysis",
     "1) NaNO₂/HCl at 0–5 °C  2) warm H₂O", "diazonium decomposes to phenol", 0.60, "diazonium"),
    ("acetanilide", "sulfanilamide", "Chlorosulfonation → amidation → hydrolysis",
     "1) ClSO₃H  2) NH₃  3) dilute HCl, heat",
     "the classic 3-step sulfa-drug synthesis, counted here as one block", 0.45, "multistep-block"),

    # --- halide chemistry / Grignard ---
    ("bromobenzene", "phenylmagnesium-bromide", "Grignard formation",
     "Mg turnings, dry Et₂O, I₂ crystal to initiate", "strictly anhydrous", 0.90, "organometallic"),
    ("phenylmagnesium-bromide", "triphenylmethanol", "Grignard addition to ester/ketone",
     "benzophenone (or diethyl carbonate), then H₃O⁺", "dry Et₂O, then acidic workup", 0.75, "organometallic"),
    ("phenylmagnesium-bromide", "benzoic-acid", "Grignard carboxylation",
     "1) crushed dry ice (CO₂)  2) H₃O⁺", "classic teaching prep", 0.70, "organometallic"),
    ("chlorobenzene", "phenol", "Dow process (nucleophilic substitution)",
     "NaOH (aq), 350 °C, 300 atm, then H⁺", "industrial conditions — benzyne intermediate", 0.65, "SNAr"),

    # --- toluene side-chain chemistry ---
    ("toluene", "benzoic-acid", "Side-chain oxidation",
     "KMnO₄ (aq), reflux, then H⁺", "purple → brown MnO₂; any alkyl chain → COOH", 0.80, "oxidation"),
    ("toluene", "benzaldehyde", "Partial side-chain oxidation",
     "CrO₂Cl₂ (Étard) or MnO₂/H₂SO₄", "stop at aldehyde — easily over-oxidizes", 0.50, "oxidation"),
    ("benzaldehyde", "benzoic-acid", "Aldehyde oxidation",
     "KMnO₄ or even air (autoxidation)", "mild", 0.90, "oxidation"),
    ("benzaldehyde", "benzyl-alcohol", "Reduction",
     "NaBH₄ in MeOH (or Cannizzaro: conc. NaOH)", "room temp", 0.85, "reduction"),
    ("benzyl-alcohol", "benzaldehyde", "Controlled oxidation",
     "PCC in DCM (or Swern)", "anhydrous, stops at aldehyde", 0.82, "oxidation"),
    ("ethylbenzene", "styrene", "Catalytic dehydrogenation",
     "Fe₂O₃ catalyst, 600 °C, steam", "industrial route to polystyrene monomer", 0.60, "elimination"),
    ("acetophenone", "ethylbenzene", "Clemmensen reduction",
     "Zn(Hg), conc. HCl, reflux", "C=O → CH₂", 0.70, "reduction"),
    ("benzophenone", "triphenylmethanol", "Grignard addition",
     "PhMgBr in dry Et₂O, then H₃O⁺", "same bond formed from either partner", 0.75, "organometallic"),

    # --- aspirin block ---
    ("phenol", "salicylic-acid", "Kolbe–Schmitt carboxylation",
     "1) NaOH  2) CO₂, 125 °C, 5 atm  3) H⁺", "industrial salicylate route", 0.60, "carboxylation"),
    ("salicylic-acid", "aspirin", "O-Acetylation",
     "acetic anhydride, drop of H₃PO₄ or H₂SO₄", "60 °C, 15 min — the classic lab prep", 0.80, "acylation"),
    ("salicylic-acid", "methyl-salicylate", "Fischer esterification",
     "MeOH, conc. H₂SO₄ cat.", "reflux; smells of wintergreen", 0.75, "esterification"),

    # --- C2 aliphatic web ---
    ("ethene", "ethanol", "Hydration",
     "H₂O, H₃PO₄ catalyst, 300 °C, 60–70 atm", "industrial direct hydration", 0.95, "addition"),
    ("ethanol", "ethene", "Dehydration",
     "conc. H₂SO₄, 170 °C (or Al₂O₃, 350 °C)", "elimination (E1)", 0.80, "elimination"),
    ("ethanol", "ethanal", "Controlled oxidation",
     "Cr₂O₇²⁻/H⁺, distill product out as it forms  (or Cu, 500 °C)", "orange → green", 0.60, "oxidation"),
    ("ethanol", "acetic-acid", "Full oxidation",
     "excess Cr₂O₇²⁻/H⁺, reflux", "or biologically: Acetobacter", 0.85, "oxidation"),
    ("ethanal", "acetic-acid", "Aldehyde oxidation",
     "Cr₂O₇²⁻/H⁺ or Tollens'/Fehling's conditions", "mild", 0.90, "oxidation"),
    ("ethanal", "ethanol", "Reduction",
     "NaBH₄ (or H₂/Ni)", "room temp", 0.85, "reduction"),
    ("ethanol", "bromoethane", "Substitution",
     "NaBr, conc. H₂SO₄ (generates HBr in situ)", "reflux, distill", 0.75, "substitution"),
    ("bromoethane", "ethanol", "Hydrolysis",
     "NaOH (aq)", "reflux — SN2", 0.80, "substitution"),
    ("bromoethane", "ethylamine", "Amination",
     "excess NH₃ in ethanol, sealed tube", "excess NH₃ limits polyalkylation", 0.55, "substitution"),
    ("bromoethane", "ethene", "Elimination",
     "KOH in ethanol, reflux", "E2 — note solvent flips the outcome vs hydrolysis", 0.70, "elimination"),
    ("acetic-acid", "ethyl-acetate", "Fischer esterification",
     "EtOH, conc. H₂SO₄ cat., reflux", "equilibrium — remove water to push right", 0.70, "esterification"),
    ("acetic-acid", "acetyl-chloride", "Acid chloride formation",
     "SOCl₂ (or PCl₅)", "fume hood — HCl and SO₂ evolved", 0.85, "activation"),
    ("acetyl-chloride", "ethyl-acetate", "Alcoholysis",
     "EtOH, base (pyridine)", "fast, irreversible — better than Fischer", 0.90, "acylation"),
    ("acetyl-chloride", "acetamide", "Ammonolysis",
     "NH₃ (2 equiv)", "vigorous at 0 °C", 0.85, "acylation"),
    ("ethyne", "ethanal", "Kucherov hydration",
     "H₂O, HgSO₄/H₂SO₄ (historic) or modern Au catalysis", "Markovnikov addition → enol → aldehyde", 0.70, "addition"),
    ("ethyne", "ethene", "Partial hydrogenation",
     "H₂, Lindlar catalyst (Pd/CaCO₃, quinoline)", "stops at alkene", 0.90, "reduction"),

    # --- C3 ---
    ("propene", "2-propanol", "Markovnikov hydration",
     "H₂O, H₂SO₄ (or H₂O/acid catalyst)", "OH lands on the more substituted carbon", 0.85, "addition"),
    ("2-propanol", "acetone", "Oxidation of secondary alcohol",
     "Cr₂O₇²⁻/H⁺ (or Cu, heat)", "secondary alcohol → ketone, stops there", 0.85, "oxidation"),
    ("acetone", "2-propanol", "Reduction",
     "NaBH₄", "room temp", 0.85, "reduction"),
]

# skeletal-structure SMILES for the renderer
SMILES = {
    "benzene": "c1ccccc1", "nitrobenzene": "O=[N+]([O-])c1ccccc1",
    "aniline": "Nc1ccccc1", "acetanilide": "CC(=O)Nc1ccccc1",
    "p-nitroaniline": "Nc1ccc(cc1)[N+](=O)[O-]", "bromobenzene": "Brc1ccccc1",
    "chlorobenzene": "Clc1ccccc1", "phenol": "Oc1ccccc1", "toluene": "Cc1ccccc1",
    "benzaldehyde": "O=Cc1ccccc1", "benzoic-acid": "OC(=O)c1ccccc1",
    "benzyl-alcohol": "OCc1ccccc1", "acetophenone": "CC(=O)c1ccccc1",
    "ethylbenzene": "CCc1ccccc1", "styrene": "C=Cc1ccccc1",
    "benzenesulfonic-acid": "OS(=O)(=O)c1ccccc1",
    "salicylic-acid": "OC(=O)c1ccccc1O", "aspirin": "CC(=O)Oc1ccccc1C(=O)O",
    "methyl-salicylate": "COC(=O)c1ccccc1O",
    "sulfanilamide": "NS(=O)(=O)c1ccc(N)cc1",
    "phenylmagnesium-bromide": "Br[Mg]c1ccccc1",
    "triphenylmethanol": "OC(c1ccccc1)(c1ccccc1)c1ccccc1",
    "benzophenone": "O=C(c1ccccc1)c1ccccc1",
    "azo-dye": "Oc1ccc2ccccc2c1/N=N/c1ccc(cc1)[N+](=O)[O-]",
    "ethene": "C=C", "ethyne": "C#C", "ethanol": "CCO", "ethanal": "CC=O",
    "acetic-acid": "CC(=O)O", "ethyl-acetate": "CCOC(C)=O", "bromoethane": "CCBr",
    "ethylamine": "CCN", "acetamide": "CC(N)=O", "acetyl-chloride": "CC(=O)Cl",
    "propene": "CC=C", "2-propanol": "CC(C)O", "acetone": "CC(C)=O",
}
for _cid, _smi in SMILES.items():
    COMPOUNDS[_cid]["smiles"] = _smi

_GRAPH: dict[str, list[dict]] = {}
for i, (src, dst, name, reagents, cond, y, cls) in enumerate(REACTIONS):
    assert src in COMPOUNDS and dst in COMPOUNDS, (src, dst)
    _GRAPH.setdefault(src, []).append({
        "id": i, "from": src, "to": dst, "name": name, "reagents": reagents,
        "conditions": cond, "yield": y, "class": cls,
    })


def list_compounds() -> list[dict]:
    return [{"id": k, **v, "reactionsOut": len(_GRAPH.get(k, []))}
            for k, v in COMPOUNDS.items()]


def reactions_from(compound_id: str) -> list[dict]:
    if compound_id not in COMPOUNDS:
        raise ValueError(f"Unknown compound '{compound_id}'")
    return [{**e, "product": COMPOUNDS[e["to"]]} for e in _GRAPH.get(compound_id, [])]


def plan_route(start: str, target: str, max_steps: int = 8) -> dict:
    """Best route by overall yield: Dijkstra with edge weight -ln(yield)."""
    if start not in COMPOUNDS:
        raise ValueError(f"Unknown start compound '{start}'")
    if target not in COMPOUNDS:
        raise ValueError(f"Unknown target compound '{target}'")
    if start == target:
        raise ValueError("Start and target are the same compound")

    # state: (cost, node, steps); track best cost per (node, steps<=max)
    best: dict[str, tuple[float, int]] = {start: (0.0, 0)}
    prev: dict[str, dict] = {}
    pq = [(0.0, 0, start)]
    while pq:
        cost, steps, node = heapq.heappop(pq)
        if node == target:
            break
        if best.get(node, (math.inf, 0))[0] < cost or steps >= max_steps:
            continue
        for e in _GRAPH.get(node, []):
            nc = cost - math.log(e["yield"])
            if nc < best.get(e["to"], (math.inf, 0))[0]:
                best[e["to"]] = (nc, steps + 1)
                prev[e["to"]] = e
                heapq.heappush(pq, (nc, steps + 1, e["to"]))

    if target not in prev:
        return {"found": False,
                "message": f"No route from {COMPOUNDS[start]['name']} to "
                           f"{COMPOUNDS[target]['name']} in this reaction library "
                           f"(within {max_steps} steps)."}

    steps = []
    node = target
    while node != start:
        e = prev[node]
        steps.append(e)
        node = e["from"]
    steps.reverse()

    overall = math.prod(s["yield"] for s in steps)
    return {
        "found": True,
        "start": {"id": start, **COMPOUNDS[start]},
        "target": {"id": target, **COMPOUNDS[target]},
        "steps": [{**s,
                   "fromCompound": COMPOUNDS[s["from"]],
                   "toCompound": COMPOUNDS[s["to"]],
                   "yieldPct": round(100 * s["yield"], 1)} for s in steps],
        "overallYieldPct": round(100 * overall, 1),
        "gramsPer100g": round(100 * overall, 1),
        "note": "Yields are representative teaching/literature values; "
                "real results vary with scale and technique.",
    }
