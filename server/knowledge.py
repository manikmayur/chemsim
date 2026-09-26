"""ChemSim knowledge graph.

Every species the app touches — elements, molecules, ions, complexes, nuclides,
polymers, alloys, eutectic systems, crystal structures — is a node. Edges carry
lineage (PROV-O style: a Process *used* inputs and *generated* products, with its
yield), composition, analytical & spectral characterization, crystal structures,
potentials, and the literature source of every fact.

The graph is assembled at start-up from the app's own curated modules, then the
user layer (``data/kg_user.json``) is merged on top: facts you add, bundles you
import from colleagues, compounds pulled from PubChem, and species you used in
an equation. Export is JSON-LD or Turtle against the CSO ontology.
"""
from __future__ import annotations

import datetime as _dt
import json
import re
import threading
import urllib.parse
import urllib.request
from pathlib import Path

from . import (coordination, crystals, electrochem, elements, materials, nuclear, ontology,
               polymers, qualtests, solutions, spectra, stoich, synthesis, wetlab)

USER_FILE = Path(__file__).resolve().parent.parent / "data" / "kg_user.json"
_LOCK = threading.RLock()

MODULES = {
    "kinetics": "01 Kinetics", "equilibrium": "02 Equilibrium", "electrochem": "03 Electrochem",
    "synthesis": "04 Synthesis", "stoich": "05 Stoichiometry", "wetlab": "06 Wet Lab",
    "solutions": "07 pH & Buffers", "rxnlab": "08 Rxn Lab", "organic": "09 Mechanisms",
    "coord": "10 Coordination", "polymers": "11 Polymers", "nuclear": "12 Nuclear",
    "crystals": "13 Crystals", "qualtests": "14 Qual Tests", "ptable": "15 Periodic Table",
    "alloys": "16 Alloys & Eutectics", "kg": "17 Knowledge Graph",
}

# well-known small molecules: slug -> (name, formula)
SMALL_MOLECULES = {
    "water": ("Water", "H2O"), "carbon-dioxide": ("Carbon dioxide", "CO2"), "methane": ("Methane", "CH4"),
    "ammonia": ("Ammonia", "NH3"), "carbon-monoxide": ("Carbon monoxide", "CO"), "nitric-oxide": ("Nitric oxide", "NO"),
    "nitrogen-dioxide": ("Nitrogen dioxide", "NO2"), "sulfur-dioxide": ("Sulfur dioxide", "SO2"),
    "sulfur-trioxide": ("Sulfur trioxide", "SO3"), "hydrogen-chloride": ("Hydrogen chloride", "HCl"),
    "oxygen": ("Oxygen (O₂)", "O2"), "nitrogen": ("Nitrogen (N₂)", "N2"), "hydrogen": ("Hydrogen (H₂)", "H2"),
    "chlorine": ("Chlorine (Cl₂)", "Cl2"), "hydrogen-peroxide": ("Hydrogen peroxide", "H2O2"),
    "methanol": ("Methanol", "CH3OH"), "ethane": ("Ethane", "C2H6"), "propane": ("Propane", "C3H8"),
    "glucose": ("Glucose", "C6H12O6"), "sulfuric-acid": ("Sulfuric acid", "H2SO4"), "nitric-acid": ("Nitric acid", "HNO3"),
    "sodium-chloride": ("Sodium chloride", "NaCl"), "sodium-hydroxide": ("Sodium hydroxide", "NaOH"),
    "calcium-carbonate": ("Calcium carbonate", "CaCO3"), "calcium-oxide": ("Calcium oxide (quicklime)", "CaO"),
    "aluminium-oxide": ("Aluminium oxide (alumina)", "Al2O3"), "iron-iii-oxide": ("Iron(III) oxide (haematite)", "Fe2O3"),
    "hydrogen-sulfide": ("Hydrogen sulfide", "H2S"), "titanium-tetrachloride": ("Titanium tetrachloride", "TiCl4"),
    "sodium-carbonate": ("Sodium carbonate (soda ash)", "Na2CO3"), "calcium-chloride": ("Calcium chloride", "CaCl2"),
    "nitrous-oxide": ("Nitrous oxide", "N2O"), "ozone": ("Ozone", "O3"),
}

# readable names for Cantera mechanism species that are not stable lab chemicals
GAS_SPECIES_NAMES = {
    "OH": "Hydroxyl radical", "HO2": "Hydroperoxyl radical", "CH3": "Methyl radical", "CH2": "Methylene (triplet)",
    "CH2(S)": "Methylene (singlet)", "CH": "Methylidyne radical", "HCO": "Formyl radical", "CH2O": "Formaldehyde",
    "CH2OH": "Hydroxymethyl radical", "CH3O": "Methoxy radical", "C2H": "Ethynyl radical", "C2H3": "Vinyl radical",
    "C2H5": "Ethyl radical", "HCCO": "Ketenyl radical", "CH2CO": "Ketene", "HCCOH": "Ethynol",
    "NH": "Imidogen radical", "NH2": "Amidogen radical", "NNH": "Diazenyl radical", "HNO": "Nitroxyl",
    "HCN": "Hydrogen cyanide", "H2CN": "Methyleneamidogen", "HCNN": "Diazomethyl radical", "HCNO": "Fulminic acid",
    "HOCN": "Cyanic acid", "HNCO": "Isocyanic acid", "NCO": "Cyanato radical", "CN": "Cyano radical",
    "C3H7": "Propyl radical", "CH2CHO": "Formylmethyl radical", "CH3CHO": "Acetaldehyde", "C2H6": "Ethane",
    "C3H8": "Propane", "C2H4": "Ethene", "C2H2": "Ethyne", "N2O": "Nitrous oxide", "H2O2": "Hydrogen peroxide",
}

_CHARGE = re.compile(r"(\^?\d*[+-])$")


def slugify(s: str) -> str:
    s = s.lower()
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "x"


def parse(formula: str | None) -> dict | None:
    if not formula or not isinstance(formula, str):
        return None
    f = formula.replace("·", ".")
    try:
        comp = stoich.parse_formula(f)
        return comp if comp else None
    except Exception:
        return None


def hill(comp: dict | None) -> str | None:
    if not comp:
        return None
    keys = list(comp)
    if "C" in comp:
        order = ["C"] + (["H"] if "H" in comp else []) + sorted(k for k in keys if k not in ("C", "H"))
    else:
        order = sorted(keys)
    return "".join(f"{el}{comp[el] if comp[el] != 1 else ''}" for el in order)


def _prettify(slug: str) -> str:
    return slug.replace("-", " ").capitalize()


class Graph:
    def __init__(self):
        self.nodes: dict[str, dict] = {}
        self.edges: dict[tuple, dict] = {}
        self.out: dict[str, list] = {}
        self.inn: dict[str, list] = {}
        self.by_hill: dict[str, list[str]] = {}
        self.alias: dict[str, str] = {}

    # ---------------------------------------------------------------- nodes
    def node(self, nid, ntype, label, formula=None, source=None, module=None, **props):
        n = self.nodes.get(nid)
        if n is None:
            comp = parse(formula)
            n = {"id": nid, "type": ntype, "label": label, "formula": formula,
                 "hill": hill(comp), "synonyms": [], "props": {}, "sources": [], "modules": []}
            self.nodes[nid] = n
            self.out.setdefault(nid, [])
            self.inn.setdefault(nid, [])
            if n["hill"] and ntype in ("Molecule", "Complex", "Element", "Species"):
                self.by_hill.setdefault(n["hill"], []).append(nid)
            if comp and ntype in ("Molecule", "Species", "Complex"):
                for el, c in comp.items():
                    self.edge(nid, "hasElement", f"el:{el}", count=c)
        elif label and label != n["label"] and label not in n["synonyms"]:
            n["synonyms"].append(label)
        for k, v in props.items():
            if v is not None and k not in n["props"]:
                n["props"][k] = v
        if source:
            self.cite(nid, source)
        if module:
            self.use(nid, module)
        return n

    def cite(self, nid, source):
        n = self.nodes[nid]
        if source not in n["sources"]:
            n["sources"].append(source)

    def use(self, nid, module):
        n = self.nodes[nid]
        if module not in n["modules"]:
            n["modules"].append(module)

    def edge(self, s, p, o, **props):
        key = (s, p, o)
        if key in self.edges:
            self.edges[key].update({k: v for k, v in props.items() if v is not None})
            return
        self.edges[key] = {k: v for k, v in props.items() if v is not None}
        self.out.setdefault(s, []).append(key)
        self.inn.setdefault(o, []).append(key)

    def compound(self, slug, name, formula, source=None, module=None, ntype="Molecule", merge=True, **props):
        """Get-or-create a compound node, merging by alias or unique Hill formula."""
        comp = parse(formula)
        # bare element (Zn, Cu, S …) → the element node
        if comp and len(comp) == 1 and ntype == "Molecule":
            (el, cnt), = comp.items()
            if cnt == 1 and f"el:{el}" in self.nodes:
                nid = f"el:{el}"
                self.alias[slug] = nid
                if name and name != self.nodes[nid]["label"] and name not in self.nodes[nid]["synonyms"]:
                    self.nodes[nid]["synonyms"].append(name)
                if module:
                    self.use(nid, module)
                if source:
                    self.cite(nid, source)
                for k, v in props.items():
                    self.nodes[nid]["props"].setdefault(k, v)
                return self.nodes[nid]
        nid = self.alias.get(slug) or f"cmp:{slug}"
        if nid not in self.nodes and merge:
            h = hill(comp)
            cands = [c for c in self.by_hill.get(h, []) if c.startswith("cmp:")] if h else []
            if len(cands) == 1:
                nid = cands[0]
        self.alias[slug] = nid
        return self.node(nid, ntype, name, formula, source, module, **props)

    def resolve(self, key: str) -> str | None:
        """id, alias slug or formula → node id."""
        if key in self.nodes:
            return key
        if key in self.alias:
            return self.alias[key]
        for pre in ("cmp:", "el:", "ion:", "mat:", "xtal:", "proc:", "nuc:", "poly:"):
            if pre + key in self.nodes:
                return pre + key
        sl = slugify(key)
        if sl in self.alias:
            return self.alias[sl]
        low = key.strip().lower()
        for n in self.nodes.values():
            if n["type"] in ("Source", "Module"):
                continue
            if n["label"].lower() == low or low in (x.lower() for x in n["synonyms"]):
                return n["id"]
        h = hill(parse(key))
        if h and self.by_hill.get(h):
            return self.by_hill[h][0]
        return None


G = Graph()
_BUILT = False


# ====================================================================== build
def _build():
    g = Graph()
    for sid, s in materials.SOURCES.items():
        g.node(f"src:{sid}", "Source", s["label"], url=s["url"])
    for mid, label in MODULES.items():
        g.node(f"mod:{mid}", "Module", label)
    for mid, m in spectra.ANALYTICAL_METHODS.items():
        g.node(f"method:{mid}", "AnalyticalMethod", m["name"], measures=m["measures"], technique=m["technique"])

    # --- elements
    for e in elements.all_elements():
        g.node(f"el:{e['symbol']}", "Element", e["name"], e["symbol"], "crc", "ptable",
               Z=e["Z"], atomicMass=e["mass"], category=e["category"], block=e["block"],
               electronConfiguration=e["config"], electronegativity=e["electronegativity"],
               ionizationEnergy_kJmol=e["ionizationEnergy_kJmol"], electronAffinity_kJmol=e["electronAffinity_kJmol"],
               meltingPoint_K=e["meltingPoint_K"], boilingPoint_K=e["boilingPoint_K"],
               density=e["density"], oxidationStates=e["oxidationStates"], phase=e["phase"])
        g.nodes[f"el:{e['symbol']}"]["synonyms"].append(e["symbol"])
        g.cite(f"el:{e['symbol']}", "iupac-aw")
        g.by_hill.setdefault(e["symbol"], []).append(f"el:{e['symbol']}")

    for slug, (name, f) in SMALL_MOLECULES.items():
        g.compound(slug, name, f, "crc", merge=False)

    # --- synthesis (organic lineage with yields)
    for cid, c in synthesis.COMPOUNDS.items():
        g.compound(cid, c["name"], c["formula"], "teaching-lab", "synthesis",
                   smiles=c.get("smiles"), family=c.get("family"))
    for i, (src, dst, name, reagents, cond, y, cls) in enumerate(synthesis.REACTIONS):
        pid = f"proc:syn-{i}"
        g.node(pid, "Process", f"{name}: {synthesis.COMPOUNDS[src]['name']} → {synthesis.COMPOUNDS[dst]['name']}",
               source="teaching-lab", module="synthesis", reaction=name, reagents=reagents, conditions=cond,
               yield_=y, reactionClass=cls, kind="laboratory synthesis",
               yieldBasis="representative isolated yield (teaching lab / literature)")
        g.edge(pid, "used", g.alias[src])
        g.edge(pid, "generated", g.alias[dst], yield_=y)

    # --- industrial processes
    for p in materials.PROCESSES:
        pid = f"proc:{p['id']}"
        g.node(pid, "Process", p["name"], source=p["source"], equation=p["equation"], conditions=p["conditions"],
               yield_=p["yield"], yieldBasis=p["yieldBasis"], kind=p["kind"])
        for slug, f in p["inputs"]:
            n = g.compound(slug, SMALL_MOLECULES.get(slug, (_prettify(slug),))[0], f, "crc")
            g.edge(pid, "used", n["id"])
        for slug, f in p["outputs"]:
            n = g.compound(slug, SMALL_MOLECULES.get(slug, (_prettify(slug),))[0], f, "crc")
            g.edge(pid, "generated", n["id"], yield_=p["yield"])

    # --- wet lab reagents & precipitates
    for rid, r in wetlab.REAGENTS.items():
        if parse(r["formula"]):
            n = g.compound(rid, r["name"], r["formula"], "crc", "wetlab", hazard=r.get("hazard"), state=r.get("state"))
            for ion in (r.get("cation"), r.get("anion")):
                if ion:
                    _ion(g, ion.replace("^", ""), "wetlab")
    for (cat, an), pinfo in wetlab.PRECIPITATES.items():
        if not parse(pinfo["formula"]):
            continue
        n = g.compound(slugify(pinfo["name"]), pinfo["name"].capitalize(), pinfo["formula"], "crc", "wetlab",
                       Ksp=pinfo["ksp"], color=pinfo["colorName"])
        for ion in (cat, an):
            iid = _ion(g, ion.replace("^", ""), "wetlab")
            g.edge(iid, "precipitatesAs", n["id"], Ksp=pinfo["ksp"])
        g.edge(n["id"], "characterizedBy", "method:gravimetric",
               detail=f"precipitate collected, dried and weighed (Ksp = {pinfo['ksp']:.2e})")

    # --- acids / bases
    for aid, a in solutions.ACIDS.items():
        if parse(a["formula"]):
            n = g.compound(aid, a["name"], a["formula"], "crc", "solutions", Ka=a["Ka"], strongAcid=a["strong"])
            g.edge(n["id"], "characterizedBy", "method:titration",
                   detail="titrate with standardized NaOH; pKa = pH at half-equivalence")
    for bid, b in solutions.BASES.items():
        if parse(b["formula"]):
            n = g.compound(bid, b["name"], b["formula"], "crc", "solutions", Kb=b["Kb"], strongBase=b["strong"])
            g.edge(n["id"], "characterizedBy", "method:titration", detail="titrate with standardized HCl")

    # --- electrochemistry
    for h in electrochem.HALF_REACTIONS:
        ox = h["id"].split("/")[0]
        if not h.get("metal") or not _CHARGE.search(ox):
            continue
        iid = _ion(g, ox, "electrochem")
        g.nodes[iid]["props"].setdefault("E0_V", h["E0"])
        g.edge(iid, "reducesTo", f"el:{h['metal']}", E0_V=h["E0"], halfReaction=h["reaction"])
        g.use(f"el:{h['metal']}", "electrochem")

    # --- coordination
    for mid, m in coordination.METALS.items():
        _ion(g, f"{m['symbol']}{m['charge'] if m['charge'] > 1 else ''}+", "coord", dElectrons=m["d"])
    for (mid, lid), cx in coordination.COMPLEXES.items():
        m = coordination.METALS[mid]
        lig = coordination.LIGANDS[lid]
        cxid = f"cmp:complex-{mid}-{lid}"
        g.node(cxid, "Complex", cx["formula"], None, "crc", "coord", geometry=cx["geometry"],
               logKf=cx["logKf"], color=cx["colorName"], note=cx.get("note"))
        g.edge(cxid, "hasMetalCentre", f"ion:{m['symbol']}{m['charge'] if m['charge'] > 1 else ''}+")
        lnode = g.node(f"ligand:{lid}", "Molecule" if lig["charge"] == 0 else "Ion",
                       f"{lig['name']} ({lig['formula']})", None, None, "coord",
                       denticity=lig["denticity"], field=lig["field"])
        g.edge(cxid, "hasLigand", lnode["id"], count=cx["n_ligands"])
        g.edge(cxid, "characterizedBy", "method:uv", detail=f"d–d band gives the {cx['colorName']} colour")

    # --- polymers
    mono = {"pe": "ethene", "ps": "styrene", "pp": "propene"}
    for p in polymers.POLYMERS:
        pid = f"poly:{p['id']}"
        g.node(pid, "Polymer", p["name"], None, None, "polymers", monomer=p["monomer"], repeatUnit=p["repeat"],
               repeatUnitMass=p["M0"], polymerizationType=p["type"], uses=p.get("uses"))
        proc = f"proc:polymerize-{p['id']}"
        g.node(proc, "Process", f"Polymerization → {p['name']}", module="polymers", equation=p["reaction"],
               kind=p["type"], yield_=None, yieldBasis="chain growth: characterized by DPn and dispersity, not a molar yield")
        g.edge(proc, "generated", pid)
        if p["id"] in mono and mono[p["id"]] in g.alias:
            g.edge(proc, "used", g.alias[mono[p["id"]]])
            g.edge(pid, "polymerizedFrom", g.alias[mono[p["id"]]])

    # --- nuclides
    for nid, t in nuclear.NUCLIDES.items():
        el, A, Z, hl, unit, mode, daughter, note = t
        nn = f"nuc:{el}-{A}"
        g.node(nn, "Nuclide", f"{el}-{A}", None, "nndc", "nuclear", A=A, Z=Z, halfLife=f"{hl} {unit}",
               decayMode=mode, note=note)
        g.edge(nn, "isotopeOf", f"el:{el}")
        if daughter:
            del_, dA, dZ = daughter
            dn = f"nuc:{del_}-{dA}"
            g.node(dn, "Nuclide", f"{del_}-{dA}", None, "nndc", "nuclear", A=dA, Z=dZ)
            g.edge(dn, "isotopeOf", f"el:{del_}")
            g.edge(nn, "decaysTo", dn, mode=mode, halfLife=f"{hl} {unit}")

    # --- crystals & potentials
    for sym, m in crystals.METALS.items():
        xid = f"xtal:{sym}"
        g.node(xid, "CrystalStructure", f"{m['name']} — {crystals.STRUCTURES[m['structure']]['name']}", None,
               "kittel", "crystals", structure=m["structure"], a_pm=m["a_pm"], c_pm=m.get("c_pm"),
               spaceGroup=crystals.METAL_SPACE_GROUPS[m["structure"]], density=m["rho_lit"])
        g.edge(f"el:{sym}", "hasCrystalStructure", xid)
        g.use(f"el:{sym}", "crystals")
        g.edge(f"el:{sym}", "characterizedBy", "method:xrd", detail=f"{m['structure'].upper()} pattern (computed on the node)")
        if sym in crystals.MORSE:
            a, r0, D = crystals.MORSE[sym]
            pid = f"pot:{sym}:morse"
            g.node(pid, "Potential", f"Morse pair potential ({sym})", None, "girifalco1959",
                   kind="interatomic pair potential", alpha_invA=a, r0_A=r0, D_eV=D)
            g.edge(xid, "hasPotential", pid)
        if sym in crystals.COHESIVE_eV:
            pid = f"pot:{sym}:cohesive"
            g.node(pid, "Potential", f"Cohesive energy ({sym})", None, "kittel", kind="cohesive energy",
                   value_eV=crystals.COHESIVE_eV[sym])
            g.edge(xid, "hasPotential", pid)
        if sym in crystals.WORK_FUNCTION_eV:
            pid = f"pot:{sym}:workfunction"
            g.node(pid, "Potential", f"Work function ({sym})", None, "michaelson1977", kind="work function",
                   value_eV=crystals.WORK_FUNCTION_eV[sym])
            g.edge(xid, "hasPotential", pid)
    for cid, c in crystals.COMPOUNDS.items():
        n = g.compound(slugify(c["name"].split("(")[0]), c["name"], cid, "crc", "crystals")
        xid = f"xtal:{cid}"
        g.node(xid, "CrystalStructure", f"{cid} — {crystals.COMPOUND_TYPES[c['type']]['name']}", None, "crc", "crystals",
               structure=c["type"], a_pm=c["a_pm"], spaceGroup=crystals.COMPOUND_TYPES[c["type"]]["spaceGroup"],
               density=c["rho_lit"])
        g.edge(n["id"], "hasCrystalStructure", xid)
        g.edge(n["id"], "characterizedBy", "method:xrd", detail="powder pattern (computed on the node)")
        if c.get("madelung"):
            pid = f"pot:{cid}:lattice"
            g.node(pid, "Potential", f"Lattice energy ({cid})", None, "crc", kind="lattice energy (Born–Landé)",
                   madelung=c["madelung"], bornExponent=c["n"], U_bornHaber_kJmol=c["U_exp"])
            g.edge(xid, "hasPotential", pid)
    for h in electrochem.HALF_REACTIONS:
        if h.get("metal") and f"xtal:{h['metal']}" in g.nodes and _CHARGE.search(h["id"].split("/")[0]):
            pid = f"pot:{h['metal']}:E0:{h['id']}"
            g.node(pid, "Potential", f"E° {h['id']}", None, "crc", kind="standard electrode potential",
                   E0_V=h["E0"], halfReaction=h["reaction"])
            g.edge(f"xtal:{h['metal']}", "hasPotential", pid)

    # --- alloys & eutectics
    for e in materials.EUTECTICS + [materials.FE_C]:
        eid = f"mat:eut-{e['id']}"
        g.node(eid, "EutecticSystem", e["name"], None, e["source"], "alloys",
               eutecticT_C=e.get("TE", 1147), eutecticComposition_wtB=e.get("xE", 4.30), note=e.get("note"))
        for side, key in (("A", "formulaA"), ("B", "formulaB")):
            f = e.get(key, e[side])
            n = g.compound(slugify(e[side]), e[side] if key not in e else e[side].capitalize(), f, None, "alloys")
            g.edge(eid, "hasComponent", n["id"], role=side)
        g.edge(eid, "characterizedBy", "method:dsc", detail="eutectic arrest on heating/cooling curves")
        g.edge(eid, "characterizedBy", "method:metallography", detail="lamellar eutectic microstructure")
    for a in materials.ALLOYS:
        aid = f"mat:{a['id']}"
        g.node(aid, "Alloy", a["name"], None, "asm-prop", "alloys", density=a["density"], melting=a["melting"],
               phase=a["phase"], uses=a["uses"])
        tot = sum(a["composition"].values())
        for el, w in a["composition"].items():
            g.edge(aid, "hasComponent", f"el:{el}", massFraction=round(w / tot, 4))
            g.use(f"el:{el}", "alloys")
        proc = f"proc:fab-{a['id']}"
        g.node(proc, "Process", f"Fabrication of {a['name']}", module="alloys", conditions=a["fabrication"],
               kind="metallurgical processing", yield_=None, yieldBasis="melting/forming route; yield quoted per heat")
        for el in a["composition"]:
            g.edge(proc, "used", f"el:{el}")
        g.edge(proc, "generated", aid)
        g.edge(aid, "characterizedBy", "method:density", detail="Archimedes density vs rule-of-mixtures")
        g.edge(aid, "characterizedBy", "method:metallography", detail=a["phase"])
        if a.get("eutectic"):
            g.edge(aid, "relatedEutectic", f"mat:eut-{a['eutectic']}")

    # --- qualitative tests
    flame_ion = {"li": "Li+", "na": "Na+", "k": "K+", "ca": "Ca2+", "sr": "Sr2+", "ba": "Ba2+", "cu": "Cu2+", "cs": "Cs+"}
    for t in qualtests.FLAME_TESTS:
        if t["id"] in flame_ion:
            iid = _ion(g, flame_ion[t["id"]], "qualtests")
            g.edge(iid, "characterizedBy", "method:flame", detail=f"{t['colorName']} — {t['wavelength']}")
            el = flame_ion[t["id"]].rstrip("+0123456789")
            g.edge(f"el:{el}", "characterizedBy", "method:flame", detail=f"{t['colorName']} — {t['wavelength']}")
            g.edge(f"el:{el}", "characterizedBy", "method:aas", detail=f"emission / absorption line {t['wavelength']}")
    gas_map = {"h2": "hydrogen", "o2": "oxygen", "co2": "carbon-dioxide", "cl2": "chlorine", "nh3": "ammonia",
               "so2": "sulfur-dioxide", "h2s": "hydrogen-sulfide", "no2": "nitrogen-dioxide"}
    for t in qualtests.GAS_TESTS:
        if t["id"] in gas_map and gas_map[t["id"]] in g.alias:
            nid = g.alias[gas_map[t["id"]]]
            g.edge(nid, "characterizedBy", "method:wet", detail=f"{t['test']} → {t['observation']}")
            g.use(nid, "qualtests")
    ion_map = {"cl": "Cl-", "br": "Br-", "i": "I-", "so4": "SO42-", "co3": "CO32-", "no3": "NO3-", "nh4": "NH4+",
               "fe2": "Fe2+", "fe3": "Fe3+", "cu2": "Cu2+", "zn2": "Zn2+", "al3": "Al3+"}
    for t in qualtests.ION_TESTS:
        if t["id"] in ion_map:
            iid = _ion(g, ion_map[t["id"]], "qualtests")
            g.edge(iid, "characterizedBy", "method:wet", detail=f"{t['reagent']} → {t['observation']}")
    for slug, tests in spectra.SPOT_TESTS.items():
        if slug in g.alias:
            for tid, result in tests:
                t = next(x for x in qualtests.ORGANIC_TESTS if x["id"] == tid)
                g.edge(g.alias[slug], "characterizedBy", "method:wet", detail=f"{t['name']}: {result}")

    # --- curated spectra & phase-change data
    for slug, data in spectra.CURATED.items():
        nid = g.alias.get(slug)
        if not nid:
            continue
        for tech in ("ir", "raman", "nmr1h", "nmr13c", "uv"):
            if tech in data:
                sid = f"spec:{slug}:{tech}"
                g.node(sid, "SpectralSignature", f"{spectra.ANALYTICAL_METHODS[tech]['name']} — {g.nodes[nid]['label']}",
                       None, "sdbs" if tech.startswith("nmr") or tech == "uv" else "nist-webbook",
                       technique=tech, peaks=_peaks(tech, data[tech]))
                g.edge(nid, "hasSpectrum", sid)
                g.edge(sid, "measuredBy", f"method:{tech}")
                g.edge(nid, "characterizedBy", f"method:{tech}", detail="curated reference spectrum on this node")
        if "mp_C" in data:
            g.nodes[nid]["props"]["meltingPoint_C"] = data["mp_C"]
            g.edge(nid, "characterizedBy", "method:mp", detail=f"m.p. {data['mp_C']} °C")
        if "bp_C" in data:
            g.nodes[nid]["props"]["boilingPoint_C"] = data["bp_C"]
            g.edge(nid, "characterizedBy", "method:bp", detail=f"b.p. {data['bp_C']} °C")
        g.cite(nid, "crc")

    # --- mass spectrometry: computable for every molecule with a formula
    for n in list(g.nodes.values()):
        if n["type"] in ("Molecule", "Species", "Complex") and n["hill"]:
            comp = parse(n["formula"])
            if comp and all(el in spectra.ISOTOPES for el in comp):
                g.edge(n["id"], "characterizedBy", "method:ms",
                       detail="molecular-ion isotope cluster computed from the formula")

    # --- kinetics mechanism species (Cantera)
    try:
        from . import kinetics
        for mech in kinetics.MECHANISMS:
            gas = kinetics._gas(mech)
            for sp in gas.species():
                comp = {k: int(v) for k, v in sp.composition.items() if v and k not in ("Ar", "He")}
                if not comp:
                    if sp.name.upper() in ("AR", "HE"):
                        g.use(f"el:{sp.name.capitalize()}", "kinetics")
                    continue
                h = hill(comp)
                cands = [c for c in g.by_hill.get(h, []) if not c.startswith("el:") or len(comp) == 1]
                if cands and (len(cands) == 1 or sp.name in ("CH4", "H2O", "CO2")):
                    nid = cands[0]
                else:
                    nid = f"cmp:{mech}-{slugify(sp.name)}"
                    nm = GAS_SPECIES_NAMES.get(sp.name)
                    g.node(nid, "Species", f"{nm} ({sp.name})" if nm else f"{sp.name} (gas-phase species)", h, "grimech")
                g.use(nid, "kinetics")
                g.use(nid, "equilibrium")
                g.nodes[nid]["props"].setdefault("mechanismName", sp.name)
                g.nodes[nid].setdefault("mechanisms", [])
                if mech not in g.nodes[nid]["mechanisms"]:
                    g.nodes[nid]["mechanisms"].append(mech)
    except Exception as exc:  # cantera optional for the graph
        print("KG: kinetics species skipped:", exc)

    # --- module membership edges
    for n in g.nodes.values():
        for m in n["modules"]:
            g.edge(n["id"], "appearsIn", f"mod:{m}")
        for s in n["sources"]:
            if f"src:{s}" in g.nodes:
                g.edge(n["id"], "citesSource", f"src:{s}")
    _apply_user_layer(g)
    return g


def _peaks(tech, rows):
    if tech == "ir":
        return [{"x": x, "assign": a, "I": i} for x, a, i in rows]
    if tech == "raman":
        return [{"x": x, "assign": a, "I": 1.0} for x, a in rows]
    if tech == "nmr1h":
        return [{"x": d, "mult": m, "nH": n, "assign": a} for d, m, n, a in rows]
    if tech == "nmr13c":
        return [{"x": d} for d in rows]
    if tech == "uv":
        return [{"x": x, "assign": a} for x, a in rows]
    return rows


def _ion(g: Graph, ion: str, module=None, **props) -> str:
    ion = ion.replace("^", "")
    core = _CHARGE.sub("", ion)
    iid = f"ion:{ion}"
    if iid not in g.nodes:
        g.node(iid, "Ion", ion, None, "crc", module, **props)
        comp = parse(core)
        if comp:
            g.nodes[iid]["hill"] = hill(comp)
            for el, c in comp.items():
                g.edge(iid, "hasElement", f"el:{el}", count=c)
    else:
        if module:
            g.use(iid, module)
        for k, v in props.items():
            g.nodes[iid]["props"].setdefault(k, v)
    return iid


# ================================================================ user layer
def _load_user() -> dict:
    try:
        return json.loads(USER_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"nodes": [], "edges": [], "usage": {}, "imports": []}


def _save_user(data: dict):
    USER_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = USER_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(USER_FILE)


def _apply_user_layer(g: Graph):
    data = _load_user()
    for n in data.get("nodes", []):
        nid = n["id"]
        if nid in g.nodes:
            node = g.nodes[nid]
            for k, v in (n.get("props") or {}).items():
                node["props"].setdefault(k, v)
            for s in n.get("synonyms", []):
                if s not in node["synonyms"]:
                    node["synonyms"].append(s)
        else:
            g.node(nid, n.get("type", "Molecule"), n.get("label", nid), n.get("formula"), **(n.get("props") or {}))
            g.nodes[nid]["synonyms"] = list(n.get("synonyms", []))
        node = g.nodes[nid]
        node["userLayer"] = True
        for s in n.get("sources", []):
            if f"src:{s}" not in g.nodes:
                g.node(f"src:{s}", "Source", s)
            g.cite(nid, s)
            g.edge(nid, "citesSource", f"src:{s}")
    for e in data.get("edges", []):
        if e["s"] in g.nodes and e["o"] in g.nodes:
            g.edge(e["s"], e["p"], e["o"], **(e.get("props") or {}), userLayer=True)
    for nid, mods in data.get("usage", {}).items():
        if nid in g.nodes:
            for m in mods:
                g.use(nid, m)
                g.edge(nid, "appearsIn", f"mod:{m}")


def graph() -> Graph:
    global G, _BUILT
    with _LOCK:
        if not _BUILT:
            G = _build()
            _BUILT = True
        return G


def rebuild():
    global _BUILT
    with _LOCK:
        _BUILT = False
    return graph()


def _user_mutate(fn):
    with _LOCK:
        data = _load_user()
        result = fn(data)
        _save_user(data)
        rebuild()
        return result


# ==================================================================== queries
def search(q: str, types: list[str] | None = None, limit: int = 20, mechanism: str | None = None,
           formula_only: bool = False) -> list[dict]:
    g = graph()
    ql = q.strip().lower()
    if not ql:
        return []
    qh = hill(parse(q.strip()))
    hits = []
    for n in g.nodes.values():
        if types and n["type"] not in types:
            continue
        if n["type"] in ("Source", "Module", "SpectralSignature", "Potential") and not types:
            continue
        if formula_only and not n["hill"]:
            continue
        if mechanism and mechanism not in n.get("mechanisms", []):
            continue
        label = n["label"].lower()
        names = [label] + [s.lower() for s in n["synonyms"]]
        f = (n["formula"] or "").lower()
        score = 0
        if qh and n["hill"] == qh:
            score = 100
        elif any(x == ql for x in names) or f == ql:
            score = 90
        elif any(x.startswith(ql) for x in names) or f.startswith(ql):
            score = 60
        elif any(ql in x for x in names) or (len(ql) > 1 and ql in f) or ql in n["id"].lower():
            score = 30
        if score:
            score += min(len(n["modules"]), 5) + (3 if n["type"] in ("Molecule", "Element") else 0)
            hits.append((score, n))
    hits.sort(key=lambda t: (-t[0], len(t[1]["label"])))
    return [_brief(n) for _, n in hits[:limit]]


def _eq_formula(n):
    """A formula string the stoichiometry parser (and Cantera) accept."""
    if n.get("props", {}).get("mechanismName"):
        return n["props"]["mechanismName"]
    f = n.get("formula")
    if f and parse(f):
        return f.replace("·", ".")
    if n["type"] == "Element":
        return n["id"].split(":")[1]
    return n.get("hill")


def _brief(n):
    return {"id": n["id"], "type": n["type"], "label": n["label"], "formula": n.get("formula"),
            "hill": n.get("hill"), "eqFormula": _eq_formula(n), "modules": n["modules"],
            "mechanismName": n["props"].get("mechanismName"), "synonyms": n["synonyms"][:4]}


def node_detail(nid: str) -> dict:
    g = graph()
    rid = g.resolve(nid)
    if not rid:
        raise ValueError(f"Unknown node '{nid}'")
    n = g.nodes[rid]
    out = {"node": n, "brief": _brief(n), "relations": {}}
    rel = out["relations"]

    comp = parse(n["formula"]) if n["type"] in ("Molecule", "Species", "Complex", "Element") else None
    if comp:
        M = sum(stoich.ATOMIC_WEIGHTS.get(el, 0) * c for el, c in comp.items())
        rel["composition"] = [{"element": el, "id": f"el:{el}", "count": c,
                               "massFraction": round(stoich.ATOMIC_WEIGHTS.get(el, 0) * c / M, 4) if M else None}
                              for el, c in comp.items()]
        out["molarMass"] = round(M, 3)
    comps = [(g.nodes[o], e) for (s, p, o), e in _outs(g, rid, "hasComponent")]
    if comps:
        rel["components"] = [{"id": c["id"], "label": c["label"], **e} for c, e in comps]

    rel["fabrication"] = [_process_view(g, s) for (s, p, o), e in _ins(g, rid, "generated")]
    rel["uses"] = [_process_view(g, s) for (s, p, o), e in _ins(g, rid, "used")]
    rel["lineage"] = lineage(rid, depth=4)

    rel["analytical"] = []
    for (s, p, o), e in _outs(g, rid, "characterizedBy"):
        m = g.nodes[o]
        rel["analytical"].append({"method": o, "name": m["label"], "technique": m["props"].get("technique"),
                                  "measures": m["props"].get("measures"), "detail": e.get("detail"),
                                  "userLayer": e.get("userLayer", False)})

    specs = []
    for (s, p, o), e in _outs(g, rid, "hasSpectrum"):
        sn = g.nodes[o]
        specs.append({"id": o, "technique": sn["props"].get("technique"), "label": sn["label"],
                      "peaks": sn["props"].get("peaks"), "sources": sn["sources"],
                      "userLayer": sn.get("userLayer", False)})
    if comp and all(el in spectra.ISOTOPES for el in comp) and sum(comp.values()) <= 300:
        try:
            ms = spectra.isotope_pattern(n["formula"])
            specs.append({"id": f"spec:{rid}:ms", "technique": "ms", "label": "EI-MS molecular-ion cluster (computed)",
                          "peaks": [{"x": p["mz"], "I": p["relIntensity"] / 100, "assign": p["label"],
                                     "exact": p["exactMass"]} for p in ms["peaks"]],
                          "monoisotopicMass": ms["monoisotopicMass"], "sources": ["iupac-aw", "computed"],
                          "method": ms["method"]})
        except ValueError:
            pass
    rel["spectra"] = specs

    xt = [o for (s, p, o), e in _outs(g, rid, "hasCrystalStructure")]
    rel["crystals"] = []
    for x in xt:
        cid = x.split(":", 1)[1]
        entry = {"id": x, "cellId": cid, "label": g.nodes[x]["label"], "props": g.nodes[x]["props"]}
        try:
            xr = crystals.xrd_pattern(cid)
            entry["xrd"] = xr["peaks"][:12]
        except Exception:
            pass
        entry["potentials"] = [{"id": o, "label": g.nodes[o]["label"], **g.nodes[o]["props"]}
                               for (s2, p2, o), e2 in _outs(g, x, "hasPotential")]
        rel["crystals"].append(entry)

    skip = {"hasElement", "hasComponent", "characterizedBy", "hasSpectrum", "hasCrystalStructure",
            "appearsIn", "citesSource", "generated", "used"}
    other = []
    for (s, p, o), e in g.out.get(rid, []) and [(k, g.edges[k]) for k in g.out[rid]]:
        if p not in skip:
            other.append({"dir": "out", "p": p, "id": o, "label": g.nodes[o]["label"], "type": g.nodes[o]["type"], **e})
    for (s, p, o), e in [(k, g.edges[k]) for k in g.inn.get(rid, [])]:
        if p not in skip and p not in ("measuredBy",):
            other.append({"dir": "in", "p": p, "id": s, "label": g.nodes[s]["label"], "type": g.nodes[s]["type"], **e})
    rel["other"] = other[:80]
    rel["sources"] = [{"id": f"src:{s}", **({"label": g.nodes[f'src:{s}']["label"], "url": g.nodes[f'src:{s}']["props"].get("url")}
                                           if f"src:{s}" in g.nodes else {"label": s})} for s in n["sources"]]
    rel["modules"] = [{"id": m, "label": MODULES.get(m, m)} for m in n["modules"]]
    return out


def _outs(g, nid, p):
    return [(k, g.edges[k]) for k in g.out.get(nid, []) if k[1] == p]


def _ins(g, nid, p):
    return [(k, g.edges[k]) for k in g.inn.get(nid, []) if k[1] == p]


def _process_view(g, pid):
    p = g.nodes[pid]
    return {"id": pid, "label": p["label"], "props": p["props"], "sources": p["sources"],
            "userLayer": p.get("userLayer", False),
            "inputs": [{"id": o, "label": g.nodes[o]["label"], "formula": g.nodes[o].get("formula")}
                       for (s, pp, o), e in _outs(g, pid, "used")],
            "outputs": [{"id": o, "label": g.nodes[o]["label"], "formula": g.nodes[o].get("formula")}
                        for (s, pp, o), e in _outs(g, pid, "generated")]}


def lineage(nid: str, depth: int = 4) -> dict:
    """Upstream 'how was this made' tree; overall yield multiplied along each chain."""
    g = graph()

    def walk(x, d, seen, cum):
        node = {"id": x, "label": g.nodes[x]["label"], "type": g.nodes[x]["type"], "routes": []}
        if d == 0:
            return node
        for (s, p, o), e in _ins(g, x, "generated"):
            proc = g.nodes[s]
            y = proc["props"].get("yield_")
            ins = [o2 for (s2, p2, o2), e2 in _outs(g, s, "used") if o2 not in seen and o2 != x]
            c2 = cum * y if (y is not None and cum is not None) else None
            node["routes"].append({"process": s, "label": proc["props"].get("reaction") or proc["label"],
                                   "yield": y, "cumulativeYield": round(c2, 4) if c2 is not None else None,
                                   "inputs": [walk(i, d - 1, seen | {x}, c2) for i in ins]})
        return node

    return walk(nid, depth, frozenset(), 1.0)


def neighbourhood(nid: str, depth: int = 1, limit: int = 70) -> dict:
    g = graph()
    rid = g.resolve(nid)
    if not rid:
        raise ValueError("Unknown node")
    keep = {rid}
    frontier = [rid]
    hidden = {"appearsIn", "citesSource"}
    for _ in range(depth):
        nxt = []
        for x in frontier:
            for k in g.out.get(x, []) + g.inn.get(x, []):
                if k[1] in hidden:
                    continue
                for y in (k[0], k[2]):
                    if y not in keep and len(keep) < limit:
                        keep.add(y)
                        nxt.append(y)
        frontier = nxt
    edges = [{"s": s, "p": p, "o": o} for (s, p, o) in g.edges if s in keep and o in keep and p not in hidden]
    return {"center": rid,
            "nodes": [{"id": x, "label": g.nodes[x]["label"], "type": g.nodes[x]["type"]} for x in keep],
            "edges": edges}


def stats() -> dict:
    g = graph()
    by_type: dict[str, int] = {}
    for n in g.nodes.values():
        by_type[n["type"]] = by_type.get(n["type"], 0) + 1
    by_pred: dict[str, int] = {}
    for (s, p, o) in g.edges:
        by_pred[p] = by_pred.get(p, 0) + 1
    user = _load_user()
    return {"nodes": len(g.nodes), "edges": len(g.edges), "byType": by_type, "byPredicate": by_pred,
            "userNodes": len(user.get("nodes", [])), "userEdges": len(user.get("edges", [])),
            "imports": user.get("imports", [])}


# ==================================================================== writes
def note_usage(formulas: list[str], module: str) -> list[str]:
    """Register species used in an equation so they become part of the graph."""
    g = graph()
    changes = []

    def fn(data):
        usage = data.setdefault("usage", {})
        for f in formulas:
            comp = parse(f)
            if not comp:
                continue
            nid = g.resolve(f)
            if not nid:
                h = hill(comp)
                nid = f"cmp:f-{h}"
                if not any(n["id"] == nid for n in data.setdefault("nodes", [])):
                    data["nodes"].append({"id": nid, "type": "Molecule", "label": f, "formula": f,
                                          "props": {"addedFrom": module}, "sources": []})
            mods = usage.setdefault(nid, [])
            if module not in mods:
                mods.append(module)
                changes.append(nid)
        return changes

    if not formulas:
        return []
    # cheap check: skip the write when nothing is new
    fresh = [f for f in formulas if parse(f) and (not g.resolve(f) or module not in g.nodes[g.resolve(f)]["modules"])]
    if not fresh:
        return []
    return _user_mutate(fn)


def add_fact(req: dict) -> dict:
    """User contribution: a new entity, or a fabrication / spectral / analytical / property fact."""
    kind = req.get("kind")
    source = (req.get("source") or "").strip()
    if not source:
        raise ValueError("Every fact needs a source (citation, DOI, URL or 'my lab notebook, 2026-09-26').")
    src_id = "user-" + slugify(source)[:60]
    g = graph()
    now = _dt.datetime.now().isoformat(timespec="seconds")

    def ensure_subject(data, key, create_named=False):
        nid = g.resolve(key) if key else None
        if nid:
            return nid
        comp = parse(key)
        if not comp:
            if create_named and key and key.strip():
                nid = f"cmp:u-{slugify(key)}"
                if not any(n["id"] == nid for n in data.setdefault("nodes", [])):
                    data["nodes"].append({"id": nid, "type": "Molecule", "label": key.strip(), "props": {},
                                          "sources": [src_id], "synonyms": []})
                return nid
            raise ValueError(f"Unknown subject '{key}' — search for it or give a valid formula")
        nid = f"cmp:f-{hill(comp)}"
        if not any(n["id"] == nid for n in data.setdefault("nodes", [])):
            data["nodes"].append({"id": nid, "type": "Molecule", "label": key, "formula": key, "props": {}, "sources": []})
        return nid

    def src_node(data):
        if not any(n["id"] == f"src:{src_id}" for n in data.setdefault("nodes", [])):
            data["nodes"].append({"id": f"src:{src_id}", "type": "Source", "label": source,
                                  "props": {"url": source if source.startswith("http") else None, "addedAt": now}})

    def fn(data):
        data.setdefault("nodes", [])
        data.setdefault("edges", [])
        src_node(data)
        if kind == "entity":
            label = req.get("label") or req.get("formula")
            if not label:
                raise ValueError("Give the entity a name or formula")
            nid = f"cmp:u-{slugify(label)}"
            data["nodes"].append({"id": nid, "type": req.get("type") or "Molecule", "label": label,
                                  "formula": req.get("formula"), "props": {"smiles": req.get("smiles"), "addedAt": now},
                                  "sources": [src_id], "synonyms": []})
            return nid
        subj = ensure_subject(data, req.get("subject"))
        if kind == "fabrication":
            pid = f"proc:u-{slugify(req.get('name') or 'route')}-{len(data['nodes'])}"
            y = req.get("yield")
            if y is not None:
                y = float(y)
                if y > 1:
                    y = y / 100.0
                if not 0 <= y <= 1:
                    raise ValueError("Yield must be 0–100 %")
            data["nodes"].append({"id": pid, "type": "Process", "label": req.get("name") or "User route",
                                  "props": {"conditions": req.get("conditions"), "yield_": y,
                                            "yieldBasis": req.get("yieldBasis") or "reported isolated yield",
                                            "kind": req.get("processKind") or "user-reported", "addedAt": now},
                                  "sources": [src_id]})
            for inp in req.get("inputs") or []:
                iid = ensure_subject(data, inp, create_named=True)
                data["edges"].append({"s": pid, "p": "used", "o": iid})
            data["edges"].append({"s": pid, "p": "generated", "o": subj, "props": {"yield_": y}})
            return pid
        if kind == "spectral":
            tech = req.get("technique")
            if tech not in spectra.ANALYTICAL_METHODS:
                raise ValueError("Unknown technique")
            peaks = _parse_peaks(tech, req.get("peaks") or "")
            sid = f"spec:u-{slugify(subj)}-{tech}-{len(data['nodes'])}"
            data["nodes"].append({"id": sid, "type": "SpectralSignature",
                                  "label": f"{spectra.ANALYTICAL_METHODS[tech]['name']} (user)",
                                  "props": {"technique": tech, "peaks": peaks, "conditions": req.get("conditions"),
                                            "addedAt": now}, "sources": [src_id]})
            data["edges"].append({"s": subj, "p": "hasSpectrum", "o": sid})
            data["edges"].append({"s": sid, "p": "measuredBy", "o": f"method:{tech}"})
            return sid
        if kind == "analytical":
            m = req.get("method")
            if m not in spectra.ANALYTICAL_METHODS:
                raise ValueError("Unknown method")
            data["edges"].append({"s": subj, "p": "characterizedBy", "o": f"method:{m}",
                                  "props": {"detail": req.get("detail"), "source": src_id}})
            return subj
        if kind == "property":
            key = re.sub(r"[^A-Za-z0-9_]", "", req.get("key") or "")
            if not key:
                raise ValueError("Property name required")
            ent = next((n for n in data["nodes"] if n["id"] == subj), None)
            if not ent:
                ent = {"id": subj, "props": {}, "sources": []}
                data["nodes"].append(ent)
            ent.setdefault("props", {})[key] = req.get("value")
            ent.setdefault("sources", []).append(src_id)
            return subj
        raise ValueError("kind must be entity, fabrication, spectral, analytical or property")

    nid = _user_mutate(fn)
    return {"ok": True, "id": nid}


def _parse_peaks(tech, text):
    """'1715 C=O; 2950 C-H'  →  [{x: 1715, assign: 'C=O'}, …]"""
    peaks = []
    for part in re.split(r"[;\n]", str(text)):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"([-+]?\d+(?:\.\d+)?)\s*(.*)", part)
        if not m:
            raise ValueError(f"Can't read peak '{part}' — start each entry with a number")
        peaks.append({"x": float(m.group(1)), "assign": m.group(2).strip(), "I": 0.8})
    if not peaks:
        raise ValueError("Give at least one peak, e.g. '1715 C=O stretch; 2950 C–H'")
    return peaks


# ------------------------------------------------------------------ PubChem
def pubchem_import(query: str) -> dict:
    """Learn a compound from PubChem: identity, SMILES, InChIKey, synonyms, m.p./b.p. text."""
    q = query.strip()
    if not q:
        raise ValueError("Give a compound name, CID or formula")
    base = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
    ns = "cid" if q.isdigit() else "name"
    props = "Title,MolecularFormula,MolecularWeight,IUPACName,InChIKey,SMILES,ConnectivitySMILES"
    url = f"{base}/compound/{ns}/{urllib.parse.quote(q)}/property/{props}/JSON"
    try:
        d = _get_json(url)
    except Exception:
        url = f"{base}/compound/{ns}/{urllib.parse.quote(q)}/property/Title,MolecularFormula,MolecularWeight,IUPACName,InChIKey,CanonicalSMILES/JSON"
        d = _get_json(url)
    p = d["PropertyTable"]["Properties"][0]
    cid = p["CID"]
    smiles = p.get("SMILES") or p.get("CanonicalSMILES") or p.get("ConnectivitySMILES")
    try:
        syn = _get_json(f"{base}/compound/cid/{cid}/synonyms/JSON")["InformationList"]["Information"][0]["Synonym"][:10]
    except Exception:
        syn = []
    exp = {}
    for heading, key in (("Melting Point", "meltingPoint_text"), ("Boiling Point", "boilingPoint_text"),
                         ("Density", "density_text")):
        try:
            v = _get_json(f"https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON"
                          f"?heading={urllib.parse.quote(heading)}")
            exp[key] = _first_string(v)
        except Exception:
            pass
    formula = p.get("MolecularFormula")
    title = p.get("Title") or q
    g = graph()
    existing = g.resolve(formula) if formula else None
    same = existing and (g.nodes[existing]["label"].lower() == title.lower() or
                         title.lower() in [s.lower() for s in g.nodes[existing]["synonyms"]] or
                         len(g.by_hill.get(hill(parse(formula)), [])) == 1)
    nid = existing if same else f"cmp:pc-{cid}"
    pc_props = {"pubchemCID": cid, "inchikey": p.get("InChIKey"), "iupacName": p.get("IUPACName"),
                "smiles": smiles, "molecularWeight": p.get("MolecularWeight"),
                "pubchemUrl": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}", **{k: v for k, v in exp.items() if v}}

    def fn(data):
        data.setdefault("nodes", [])
        ent = next((n for n in data["nodes"] if n["id"] == nid), None)
        if not ent:
            ent = {"id": nid, "type": "Molecule", "label": title, "formula": formula, "props": {}, "sources": [],
                   "synonyms": []}
            data["nodes"].append(ent)
        ent["props"].update({k: v for k, v in pc_props.items() if v is not None})
        ent["synonyms"] = sorted(set(ent.get("synonyms", []) + [s for s in syn if s != title]))[:12]
        if "pubchem" not in ent["sources"]:
            ent["sources"].append("pubchem")
        return nid

    _user_mutate(fn)
    return {"id": nid, "cid": cid, "title": title, "formula": formula, "merged": bool(same),
            "props": pc_props, "synonyms": syn}


def _get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ChemSim-KG/1.0"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.loads(r.read().decode("utf-8"))


def _first_string(view):
    def walk(x):
        if isinstance(x, dict):
            if "StringWithMarkup" in x:
                return x["StringWithMarkup"][0].get("String")
            if "Number" in x:
                return f"{x['Number'][0]} {x.get('Unit', '')}".strip()
            for v in x.values():
                r = walk(v)
                if r:
                    return r
        if isinstance(x, list):
            for v in x:
                r = walk(v)
                if r:
                    return r
        return None
    return walk(view.get("Record", {}).get("Section", []))


# ================================================================== export
def _iri(nid):
    return ontology.KG + urllib.parse.quote(nid, safe=":-_.")


def export_jsonld(scope: str = "all") -> dict:
    g = graph()
    def user_edge(k):
        return g.edges[k].get("userLayer", False)

    nodes = [n for n in g.nodes.values()
             if scope == "all" or n.get("userLayer") or any(user_edge(k) for k in g.out.get(n["id"], []))]
    graph_out = []
    for n in nodes:
        obj = {"@id": _iri(n["id"]), "@type": f"cso:{n['type'] if n['type'] != 'Species' else 'Molecule'}",
               "rdfs:label": n["label"]}
        if n.get("formula"):
            obj["cso:formula"] = n["hill"] or n["formula"]
        if n["synonyms"]:
            obj["cso:synonym"] = n["synonyms"]
        for k, v in n["props"].items():
            if v is None:
                continue
            key = "cso:yield" if k == "yield_" else f"cso:{k}"
            obj[key] = json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
        for k in g.out.get(n["id"], []):
            s, p, o = k
            if scope != "all" and not n.get("userLayer") and not user_edge(k):
                continue
            e = g.edges[k]
            props = {kk: vv for kk, vv in e.items() if kk != "userLayer"}
            if props:
                q = {"cso:target": {"@id": _iri(o)}}
                q.update({("cso:yield" if kk == "yield_" else f"cso:{kk}"): vv for kk, vv in props.items()})
                obj.setdefault(f"cso:{p}Qualified", []).append(q)
            obj.setdefault(f"cso:{p}", []).append({"@id": _iri(o)})
        graph_out.append(obj)
    ctx = {p: iri for p, iri in ontology.PREFIXES.items()}
    return {"@context": ctx, "@id": "urn:chemsim:kg-export",
            "dcterms:created": _dt.datetime.now().isoformat(timespec="seconds"),
            "dcterms:description": "ChemSim knowledge graph export (CSO ontology). Import into ChemSim, or load in any RDF/JSON-LD tool.",
            "@graph": graph_out}


def _lit(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v) if isinstance(v, float) else str(v)
    s = str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{s}"'


def export_turtle(scope: str = "all") -> str:
    doc = export_jsonld(scope)
    lines = [f"@prefix {p}: <{iri}> ." for p, iri in ontology.PREFIXES.items()]
    lines.append("")
    for obj in doc["@graph"]:
        preds = [f"a {obj['@type']}"]
        for k, v in obj.items():
            if k in ("@id", "@type"):
                continue
            vals = v if isinstance(v, list) else [v]
            rendered = []
            for x in vals:
                if isinstance(x, dict) and "@id" in x:
                    rendered.append(f"<{x['@id']}>")
                elif isinstance(x, dict):
                    inner = " ; ".join(f"{kk} " + (f"<{vv['@id']}>" if isinstance(vv, dict) else _lit(vv))
                                       for kk, vv in x.items())
                    rendered.append(f"[ {inner} ]")
                else:
                    rendered.append(_lit(x))
            preds.append(f"{k} " + " , ".join(rendered))
        lines.append(f"<{obj['@id']}> " + " ;\n    ".join(preds) + " .")
    return "\n".join(lines) + "\n"


def import_bundle(doc: dict, name: str | None = None) -> dict:
    """Merge a JSON-LD bundle exported by another ChemSim (or hand-written in the same shape)."""
    if not isinstance(doc, dict) or "@graph" not in doc:
        raise ValueError("Expected a JSON-LD document with an @graph array (use ChemSim's export format)")
    label = name or doc.get("dcterms:description", "imported bundle")[:60]
    src_id = "import-" + slugify(label)[:40] + "-" + _dt.datetime.now().strftime("%Y%m%d%H%M%S")
    base = ontology.KG
    g = graph()

    def local(iri):
        return urllib.parse.unquote(iri[len(base):]) if isinstance(iri, str) and iri.startswith(base) else None

    added_n, added_e, merged = 0, 0, 0

    def fn(data):
        nonlocal added_n, added_e, merged
        data.setdefault("nodes", [])
        data.setdefault("edges", [])
        data.setdefault("imports", [])
        data["nodes"].append({"id": f"src:{src_id}", "type": "Source", "label": f"Imported: {label}",
                              "props": {"importedAt": _dt.datetime.now().isoformat(timespec="seconds")}})
        existing_user = {n["id"]: n for n in data["nodes"]}
        for obj in doc["@graph"]:
            nid = local(obj.get("@id"))
            if not nid or nid.startswith(("mod:",)):
                continue
            typ = str(obj.get("@type", "cso:Molecule")).split(":")[-1]
            props, rels = {}, []
            for k, v in obj.items():
                if not k.startswith("cso:") or k in ("cso:formula", "cso:synonym"):
                    continue
                key = k[4:]
                if key.endswith("Qualified"):
                    for q in (v if isinstance(v, list) else [v]):
                        tgt = local((q.get("cso:target") or {}).get("@id"))
                        if tgt:
                            rels.append((key[:-9], tgt, {kk[4:] if kk != "cso:yield" else "yield_": vv
                                                         for kk, vv in q.items() if kk != "cso:target"}))
                    continue
                vals = v if isinstance(v, list) else [v]
                if vals and isinstance(vals[0], dict) and "@id" in vals[0]:
                    for x in vals:
                        tgt = local(x["@id"])
                        if tgt and not any(r[0] == key and r[1] == tgt for r in rels):
                            rels.append((key, tgt, {}))
                else:
                    props["yield_" if key == "yield" else key] = v
            if nid in g.nodes and not g.nodes[nid].get("userLayer"):
                merged += 1
                ent = existing_user.get(nid) or {"id": nid, "props": {}, "sources": []}
                for k, v in props.items():
                    if k not in g.nodes[nid]["props"]:
                        ent["props"][k] = v
                if ent["props"] and nid not in existing_user:
                    ent["sources"] = [src_id]
                    data["nodes"].append(ent)
                    existing_user[nid] = ent
            elif nid not in existing_user:
                syn = obj.get("cso:synonym", [])
                ent = {"id": nid, "type": typ, "label": obj.get("rdfs:label", nid),
                       "formula": obj.get("cso:formula"), "props": props, "sources": [src_id],
                       "synonyms": syn if isinstance(syn, list) else [syn]}
                data["nodes"].append(ent)
                existing_user[nid] = ent
                added_n += 1
            for p, o, eprops in rels:
                if p in ("appearsIn", "citesSource") or p not in ontology.PROPERTIES:
                    continue
                if (nid, p, o) in g.edges:
                    continue
                data["edges"].append({"s": nid, "p": p, "o": o, "props": {**eprops, "source": src_id}})
                added_e += 1
        data["imports"].append({"source": src_id, "label": label, "nodes": added_n, "edges": added_e,
                                "merged": merged, "at": _dt.datetime.now().isoformat(timespec="seconds")})
        return None

    _user_mutate(fn)
    return {"ok": True, "source": src_id, "nodesAdded": added_n, "edgesAdded": added_e, "nodesEnriched": merged}
