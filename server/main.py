"""ChemSim Lab — FastAPI backend.

Run:  .venv/bin/uvicorn server.main:app --reload --port 8000
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import (coordination, crystals, electrochem, elements, kinetics, knowledge, materials,
               nuclear, ontology, organic, playground, polymers, qualtests, rxnlab, solutions,
               stoich, structures, synthesis, wetlab)

app = FastAPI(title="ChemSim Lab", version="1.0.0",
              description="Fact-grounded chemistry lab: Cantera kinetics, CRC electrochemistry, "
                          "organic synthesis routing, stoichiometry, wet-lab simulation, and a kids' playground.")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def _bad(e: Exception) -> HTTPException:
    return HTTPException(status_code=400, detail=str(e))


def _note(formulas, module):
    """Species used in an equation join the knowledge graph (best effort)."""
    try:
        knowledge.note_usage([f for f in formulas if f], module)
    except Exception as exc:  # never break a calculation over bookkeeping
        print("KG usage note failed:", exc)


# ------------------------------------------------------------------ kinetics

class KineticsReq(BaseModel):
    mechanism: str = "gri30"
    temperature_K: float = Field(1200, ge=250, le=3500)
    pressure_atm: float = Field(1.0, gt=0, le=300)
    composition: str = "CH4:1, O2:2, N2:7.52"
    reactorType: str = "constant-pressure"
    t_end: float | None = None
    species: list[str] | None = None


@app.get("/api/kinetics/mechanisms")
def api_mechanisms():
    return kinetics.list_mechanisms()


@app.post("/api/kinetics/simulate")
def api_simulate(req: KineticsReq):
    try:
        out = kinetics.simulate(req.mechanism, req.temperature_K, req.pressure_atm,
                                req.composition, req.reactorType, req.t_end, req.species)
    except ValueError as e:
        raise _bad(e)
    _note([p.split(":")[0].strip() for p in req.composition.split(",")], "kinetics")
    return out


class EquilibriumReq(BaseModel):
    mechanism: str = "gri30"
    temperature_K: float = Field(298.15, ge=200, le=3500)
    pressure_atm: float = Field(1.0, gt=0, le=300)
    composition: str = "CH4:1, O2:2, N2:7.52"
    mode: str = "HP"


@app.post("/api/equilibrium")
def api_equilibrium(req: EquilibriumReq):
    try:
        return kinetics.equilibrate(req.mechanism, req.temperature_K, req.pressure_atm,
                                    req.composition, req.mode)
    except ValueError as e:
        raise _bad(e)


# -------------------------------------------------------------- electrochem

class CellReq(BaseModel):
    cathode: str
    anode: str
    concCathode: float = Field(1.0, gt=0)
    concAnode: float = Field(1.0, gt=0)
    temperature_C: float = Field(25.0, ge=-20, le=150)


class ElectrolysisReq(BaseModel):
    metal: str = "Cu"
    current_A: float = Field(1.0, gt=0, le=10000)
    time_s: float = Field(3600, gt=0, le=1e8)
    efficiency_pct: float = Field(100.0, gt=0, le=100)


@app.get("/api/electrochem/half-reactions")
def api_half_reactions():
    return electrochem.list_half_reactions()


@app.get("/api/electrochem/plating-metals")
def api_plating_metals():
    return electrochem.PLATING_METALS


@app.post("/api/electrochem/cell")
def api_cell(req: CellReq):
    try:
        return electrochem.galvanic_cell(req.cathode, req.anode, req.concCathode,
                                         req.concAnode, req.temperature_C)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/electrochem/electrolysis")
def api_electrolysis(req: ElectrolysisReq):
    try:
        return electrochem.electrolysis(req.metal, req.current_A, req.time_s, req.efficiency_pct)
    except ValueError as e:
        raise _bad(e)


# -------------------------------------------------------------------- stoich

class BalanceReq(BaseModel):
    equation: str


class YieldReq(BaseModel):
    equation: str
    amounts_g: dict[str, float]
    target: str | None = None
    actualYield_g: float | None = None
    coefficients: list[int] | None = None   # one chosen balance of an under-determined equation


@app.post("/api/stoich/balance")
def api_balance(req: BalanceReq):
    try:
        out = stoich.balance_equation(req.equation)
    except (stoich.FormulaError, ValueError) as e:
        raise _bad(e)
    _note([r["formula"] for r in out["reactants"] + out["products"] if not r["charge"] and not r["electron"]],
          "stoich")
    return out


@app.post("/api/stoich/yield")
def api_yield(req: YieldReq):
    try:
        return stoich.yield_analysis(req.equation, req.amounts_g, req.target, req.actualYield_g,
                                     req.coefficients)
    except (stoich.FormulaError, ValueError) as e:
        raise _bad(e)


@app.get("/api/stoich/molar-mass/{formula}")
def api_molar_mass(formula: str):
    try:
        return {"formula": formula, "molarMass": round(stoich.molar_mass(formula), 4),
                "composition": stoich.parse_formula(formula)}
    except stoich.FormulaError as e:
        raise _bad(e)


# ----------------------------------------------------------------- synthesis

class RouteReq(BaseModel):
    start: str
    target: str
    maxSteps: int = Field(8, ge=1, le=12)


@app.get("/api/synthesis/compounds")
def api_compounds():
    return synthesis.list_compounds()


@app.get("/api/synthesis/reactions/{compound_id}")
def api_reactions_from(compound_id: str):
    try:
        return synthesis.reactions_from(compound_id)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/synthesis/route")
def api_route(req: RouteReq):
    try:
        return synthesis.plan_route(req.start, req.target, req.maxSteps)
    except ValueError as e:
        raise _bad(e)


# -------------------------------------------------------------------- wetlab

class MixReq(BaseModel):
    reagentA: str
    reagentB: str


@app.get("/api/wetlab/reagents")
def api_reagents():
    return wetlab.list_reagents()


@app.post("/api/wetlab/mix")
def api_mix(req: MixReq):
    try:
        return wetlab.mix(req.reagentA, req.reagentB)
    except ValueError as e:
        raise _bad(e)


# ---------------------------------------------------------------- playground

@app.get("/api/playground/experiments")
def api_experiments():
    return playground.list_experiments()


# ----------------------------------------------------------------- solutions

class PhReq(BaseModel):
    species: str
    isAcid: bool = True
    concentration_M: float = Field(0.1, gt=0, le=15)


class BufferReq(BaseModel):
    acid: str
    conc_HA: float = Field(0.1, gt=0, le=10)
    conc_A: float = Field(0.1, gt=0, le=10)


class TitrationReq(BaseModel):
    analyte: str
    analyteIsAcid: bool = True
    analyteConc_M: float = Field(0.1, gt=0, le=5)
    analyteVol_mL: float = Field(25.0, gt=0, le=1000)
    titrantConc_M: float = Field(0.1, gt=0, le=5)


@app.get("/api/solutions/species")
def api_species():
    return {"acids": solutions.list_acids(), "bases": solutions.list_bases()}


@app.get("/api/solutions/buffer-systems")
def api_buffer_systems():
    return solutions.list_buffer_systems()


class BufferSystemReq(BaseModel):
    system: str
    ratio: float = Field(1.0, gt=0)


@app.post("/api/solutions/buffer-system")
def api_buffer_system(req: BufferSystemReq):
    try:
        return solutions.buffer_system_ph(req.system, req.ratio)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/solutions/ph")
def api_ph(req: PhReq):
    try:
        return solutions.analyze(req.species, req.concentration_M, req.isAcid)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/solutions/buffer")
def api_buffer(req: BufferReq):
    try:
        return solutions.buffer(req.acid, req.conc_HA, req.conc_A)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/solutions/titration")
def api_titration(req: TitrationReq):
    try:
        return solutions.titration(req.analyte, req.analyteIsAcid, req.analyteConc_M,
                                   req.analyteVol_mL, req.titrantConc_M)
    except ValueError as e:
        raise _bad(e)


# -------------------------------------------------------------------- rxnlab

class IceReq(BaseModel):
    Kc: float = Field(..., gt=0)
    coefficients: dict[str, float]
    initial: dict[str, float]


class IntKinReq(BaseModel):
    order: int = Field(1, ge=0, le=2)
    k: float = Field(..., gt=0)
    A0: float = Field(1.0, gt=0)
    t_end: float = Field(..., gt=0)


class ArrheniusReq(BaseModel):
    Ea_kJ: float = Field(..., gt=0, le=500)
    A: float = Field(1e13, gt=0)
    T_lo: float = Field(250, ge=100)
    T_hi: float = Field(1500, le=3500)


class EnergyProfileReq(BaseModel):
    reactantEnergy: float = 0.0
    productEnergy: float = -50.0
    Ea_forward: float = Field(80.0, gt=0)


@app.post("/api/rxnlab/ice")
def api_ice(req: IceReq):
    try:
        return rxnlab.ice_solve(req.Kc, req.coefficients, req.initial)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/rxnlab/integrated")
def api_integrated(req: IntKinReq):
    try:
        return rxnlab.integrated_kinetics(req.order, req.k, req.A0, req.t_end)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/rxnlab/arrhenius")
def api_arrhenius(req: ArrheniusReq):
    try:
        return rxnlab.arrhenius(req.Ea_kJ, req.A, req.T_lo, req.T_hi)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/rxnlab/energy-profile")
def api_energy_profile(req: EnergyProfileReq):
    try:
        return rxnlab.energy_profile(req.reactantEnergy, req.productEnergy, req.Ea_forward)
    except ValueError as e:
        raise _bad(e)


# ------------------------------------------------------------------- organic

class HuckelReq(BaseModel):
    piElectrons: int = Field(6, ge=0, le=30)
    cyclic: bool = True
    planar: bool = True
    fullyConjugated: bool = True


class DouReq(BaseModel):
    C: int = Field(..., ge=1, le=60)
    H: int = Field(..., ge=0, le=130)
    N: int = Field(0, ge=0, le=20)
    X: int = Field(0, ge=0, le=20)


@app.get("/api/organic/mechanisms")
def api_org_mechs():
    return organic.list_mechanisms()


@app.get("/api/organic/mechanisms/{mid}")
def api_org_mech(mid: str):
    try:
        return organic.get_mechanism(mid)
    except ValueError as e:
        raise _bad(e)


@app.get("/api/organic/isomer-types")
def api_isomer_types():
    return organic.isomer_types()


@app.get("/api/organic/alkane-isomers/{n}")
def api_alkane_isomers(n: int):
    try:
        return organic.isomer_count_alkane(n)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/organic/unsaturation")
def api_dou(req: DouReq):
    return organic.degrees_of_unsaturation(req.C, req.H, req.N, req.X)


@app.post("/api/organic/huckel")
def api_huckel(req: HuckelReq):
    return organic.huckel(req.piElectrons, req.cyclic, req.planar, req.fullyConjugated)


# -------------------------------------------------------------- coordination

class ComplexReq(BaseModel):
    metal: str
    ligand: str
    metalConc_M: float = Field(0.01, gt=0, le=5)
    ligandConc_M: float = Field(0.1, gt=0, le=15)


@app.get("/api/coordination/options")
def api_coord_options():
    return coordination.options()


@app.post("/api/coordination/build")
def api_coord_build(req: ComplexReq):
    try:
        return coordination.build(req.metal, req.ligand, req.metalConc_M, req.ligandConc_M)
    except ValueError as e:
        raise _bad(e)


# ------------------------------------------------------------------ polymers

class PolymerReq(BaseModel):
    polymer: str
    Mn: float | None = Field(None, gt=0)
    Mw: float | None = Field(None, gt=0)
    conversion_pct: float | None = Field(None, ge=0, le=100)


@app.get("/api/polymers")
def api_polymers():
    return polymers.list_polymers()


@app.post("/api/polymers/analyze")
def api_polymer_analyze(req: PolymerReq):
    try:
        return polymers.analyze(req.polymer, req.Mn, req.Mw, req.conversion_pct)
    except ValueError as e:
        raise _bad(e)


# ------------------------------------------------------------------- nuclear

class DecayReq(BaseModel):
    nuclide: str
    N0: float = Field(1000.0, gt=0)
    elapsed: float | None = Field(None, ge=0)
    elapsedUnit: str = "y"


class CarbonDateReq(BaseModel):
    percentRemaining: float = Field(..., gt=0, le=100)


@app.get("/api/nuclear/elements")
def api_nuclear_elements():
    return nuclear.element_properties()


@app.get("/api/nuclear/nuclides")
def api_nuclides():
    return {"nuclides": nuclear.list_nuclides(), "modes": nuclear.decay_modes()}


@app.post("/api/nuclear/decay")
def api_decay(req: DecayReq):
    try:
        return nuclear.decay(req.nuclide, req.N0, req.elapsed, req.elapsedUnit)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/nuclear/carbon-date")
def api_carbon_date(req: CarbonDateReq):
    try:
        return nuclear.carbon_date(req.percentRemaining)
    except ValueError as e:
        raise _bad(e)


# ------------------------------------------------------------------ crystals

class DensityReq(BaseModel):
    metal: str
    a_pm: float | None = Field(None, gt=50, le=2000)


class RadiusRatioReq(BaseModel):
    cation: str
    anion: str


class BraggReq(BaseModel):
    d_pm: float | None = Field(None, gt=0)
    wavelength_pm: float = Field(154.06, gt=1, le=1000)
    order: int = Field(1, ge=1, le=5)
    metal: str | None = None
    plane: str = "111"


@app.get("/api/crystals/library")
def api_crystal_library():
    return crystals.library()


@app.get("/api/crystals/cell3d/{cid}")
def api_cell3d(cid: str, reps: int = 1):
    try:
        return crystals.cell3d(cid, reps)
    except ValueError as e:
        raise _bad(e)


@app.get("/api/crystals/xrd/{cid}")
def api_xrd(cid: str, wavelength_pm: float = 154.06):
    try:
        return crystals.xrd_pattern(cid, min(max(wavelength_pm, 40.0), 250.0))
    except ValueError as e:
        raise _bad(e)


@app.get("/api/crystals/potentials/{cid}")
def api_potentials(cid: str):
    try:
        return crystals.potentials(cid)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/crystals/density")
def api_crystal_density(req: DensityReq):
    try:
        return crystals.density(req.metal, req.a_pm)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/crystals/radius-ratio")
def api_radius_ratio(req: RadiusRatioReq):
    try:
        return crystals.radius_ratio(req.cation, req.anion)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/crystals/bragg")
def api_bragg(req: BraggReq):
    try:
        return crystals.bragg(req.d_pm, req.wavelength_pm, req.order, req.metal, req.plane)
    except ValueError as e:
        raise _bad(e)


# ----------------------------------------------------------------- qualtests

@app.get("/api/qualtests")
def api_qualtests():
    return qualtests.all_tests()


# ---------------------------------------------------------- structure render

@app.get("/api/structure")
def api_structure(smiles: str, theme: str = "dark", w: int = 260, h: int = 200):
    try:
        svg = structures.render_svg(smiles, theme, min(max(w, 80), 800), min(max(h, 80), 800))
    except ValueError as e:
        raise _bad(e)
    return Response(content=svg, media_type="image/svg+xml",
                    headers={"Cache-Control": "public, max-age=86400"})


# ------------------------------------------------------------------ elements

@app.get("/api/elements")
def api_elements():
    return {"elements": elements.all_elements(), "categories": elements.categories()}


@app.get("/api/elements/{z}")
def api_element(z: int):
    try:
        return elements.get_element(z)
    except ValueError as e:
        raise _bad(e)


# -------------------------------------------------------------- alloys

class LeverReq(BaseModel):
    system: str
    x: float = Field(..., ge=0, le=100)
    T: float = Field(..., ge=-100, le=3000)


@app.get("/api/alloys")
def api_alloys():
    return materials.listing()


@app.get("/api/alloys/alloy/{aid}")
def api_alloy(aid: str):
    try:
        return materials.alloy_detail(aid)
    except ValueError as e:
        raise _bad(e)


@app.get("/api/alloys/eutectic/{sid}")
def api_eutectic(sid: str):
    try:
        return materials.eutectic_system(sid)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/alloys/lever")
def api_lever(req: LeverReq):
    try:
        return materials.lever(req.system, req.x, req.T)
    except ValueError as e:
        raise _bad(e)


# ----------------------------------------------------------- knowledge graph

class FactReq(BaseModel):
    kind: str
    source: str
    subject: str | None = None
    label: str | None = None
    formula: str | None = None
    smiles: str | None = None
    type: str | None = None
    name: str | None = None
    inputs: list[str] | None = None
    yield_: float | None = Field(None, alias="yield")
    yieldBasis: str | None = None
    conditions: str | None = None
    processKind: str | None = None
    technique: str | None = None
    peaks: str | None = None
    method: str | None = None
    detail: str | None = None
    key: str | None = None
    value: str | float | None = None


class PubchemReq(BaseModel):
    query: str


@app.get("/api/kg/search")
def api_kg_search(q: str, types: str | None = None, limit: int = 20, mechanism: str | None = None,
                  formulaOnly: bool = False):
    return knowledge.search(q, types.split(",") if types else None, min(max(limit, 1), 60),
                            mechanism, formulaOnly)


@app.get("/api/kg/node")
def api_kg_node(id: str):
    try:
        return knowledge.node_detail(id)
    except ValueError as e:
        raise _bad(e)


@app.get("/api/kg/graph")
def api_kg_graph(id: str, depth: int = 1):
    try:
        return knowledge.neighbourhood(id, min(max(depth, 1), 2))
    except ValueError as e:
        raise _bad(e)


@app.get("/api/kg/stats")
def api_kg_stats():
    return knowledge.stats()


@app.get("/api/kg/ontology")
def api_kg_ontology():
    return ontology.describe()


@app.get("/api/kg/ontology.ttl")
def api_kg_ontology_ttl():
    return PlainTextResponse(ontology.turtle(), media_type="text/turtle",
                             headers={"Content-Disposition": 'attachment; filename="chemsim-ontology.ttl"'})


@app.get("/api/kg/export.jsonld")
def api_kg_export_jsonld(scope: str = "all"):
    return JSONResponse(knowledge.export_jsonld(scope), media_type="application/ld+json",
                        headers={"Content-Disposition": f'attachment; filename="chemsim-kg-{scope}.jsonld"'})


@app.get("/api/kg/export.ttl")
def api_kg_export_ttl(scope: str = "all"):
    return PlainTextResponse(knowledge.export_turtle(scope), media_type="text/turtle",
                             headers={"Content-Disposition": f'attachment; filename="chemsim-kg-{scope}.ttl"'})


@app.post("/api/kg/import")
async def api_kg_import(request: Request, name: str | None = None):
    try:
        doc = await request.json()
        return knowledge.import_bundle(doc, name)
    except ValueError as e:
        raise _bad(e)


@app.post("/api/kg/fact")
def api_kg_fact(req: FactReq):
    try:
        return knowledge.add_fact(req.model_dump(by_alias=True))
    except ValueError as e:
        raise _bad(e)


@app.post("/api/kg/pubchem")
def api_kg_pubchem(req: PubchemReq):
    try:
        return knowledge.pubchem_import(req.query)
    except ValueError as e:
        raise _bad(e)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"PubChem lookup failed: {e}")


# ------------------------------------------------------------------- static

app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
