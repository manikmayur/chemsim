# ChemSim — The Reaction Bench ⚗️

A fact-grounded chemistry laboratory web app: 17 instrument modules + a kids'
playground, spanning kinetics, equilibrium, electrochemistry, organic synthesis
and mechanisms, stoichiometry, aqueous/pH chemistry, coordination, polymer,
nuclear, and crystal chemistry — every number traceable to a real source.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn server.main:app --port 8017
# open http://127.0.0.1:8017
```

## Modules

| # | Module | What it simulates | Grounding |
|---|--------|-------------------|-----------|
| 01 | **Kinetics** | Full ignition simulations — species & temperature vs time, ignition delay | [Cantera](https://cantera.org) integrating **GRI-Mech 3.0** (53 species / 325 reactions) and the H₂–O₂ mechanism |
| 02 | **Equilibrium** | Gibbs minimization; adiabatic flame temperature (CH₄–air ⇒ 2225 K, lit. ≈2226 K) | Cantera `equilibrate` |
| 03 | **Electrochem** | Galvanic cell builder (animated), Nernst equation, potential ladder, Faraday electrolysis | CRC Handbook standard potentials; F = 96 485 C/mol |
| 04 | **Synthesis** | Multi-step organic route planner maximizing overall yield (Dijkstra on −ln y); RDKit skeletal structures | ~45 curated named reactions with representative teaching-lab yields |
| 05 | **Stoichiometry** | Exact integer equation balancing (rational nullspace), limiting reagent, theoretical & % yield | IUPAC 2021 atomic weights |
| 06 | **Wet Lab** | Mix any two of 27 reagents: precipitates (animated snow), gases, displacement, redox, complexation — hazardous combos trip a safety interlock instead of simulating | CRC Ksp values, activity series, standard enthalpies |
| 07 | **pH & Buffers** | pH meter (exact quadratic), Henderson–Hasselbalch buffer designer with capacity, titration curves solved from the full charge balance | CRC Ka/Kb tables |
| 08 | **Rxn Lab** | ICE-table equilibrium solver, integrated rate laws (0/1/2 order) with half-lives, Arrhenius explorer, catalyzed-vs-uncatalyzed energy diagrams | Standard physical-chemistry formalism |
| 09 | **Mechanisms** | SN1/SN2, E1/E2, free-radical halogenation & polymerization, Markovnikov & peroxide-effect addition, EAS, aldol, Diels–Alder, Fischer esterification — stepwise with RDKit structure galleries; Hückel 4n+2 checker; isomer toolkit (DoU, alkane isomer counts) | Textbook-canonical mechanisms; RDKit depiction |
| 10 | **Coordination** | Complex builder: geometry, IUPAC name, d-orbital splitting (high/low spin, CFSE, magnetism), spectrochemical series, and % metal complexed from real log Kf | Kf and colors from standard inorganic references |
| 11 | **Polymers** | 12 real polymers with formation reactions; DPn, Mw/Mn dispersity, Carothers curve | Standard polymer science |
| 12 | **Nuclear** | 16 real nuclides: decay curves, balanced α/β⁻/β⁺/γ equations, radiocarbon dating; element trends (χ, IE, EA, chemical potential μ, hardness η) | NNDC/IAEA half-lives; CRC/NIST atomic data |
| 13 | **Crystals** | Rotatable 3-D unit cells (SC/BCC/FCC/diamond/HCP metals; rock salt, CsCl, zinc blende, fluorite, perovskite) with a full measurement sheet (cell parameters, volume, Z, X-ray density vs measured, coordination per site, packing, holes, planar densities); computed powder XRD; associated potentials — Morse pair potential summed over the lattice (Cu: a = 360.6 vs 361.5 pm), Born–Landé lattice energy (NaCl 753 vs 787 kJ/mol), E°, work function | Real lattice constants; Shannon radii; Girifalco & Weizer 1959; Kittel; CRC |
| 14 | **Qual Tests** | Flame tests (animated, real emission wavelengths), gas tests, ion tests, organic spot tests (Tollens, Fehling, iodoform…) | Classical qualitative analysis |
| 15 | **Periodic Table** | All 118 elements in the standard layout; hover for the essentials, click for the full dossier (electron config, IE, EA, melting/boiling point, density, oxidation states, discovery). Recolor the table by category, phase, electronegativity, ionization energy, or block | CRC / IUPAC / NIST reference data |
| 16 | **Alloys & Eutectics** | Phase diagrams (Pb–Sn, Cu–Ag, Al–Si, Sn–Bi, Au–Si, NaCl–H₂O, choline chloride–urea DES, Fe–Fe₃C) with a click-anywhere lever rule and microconstituents; ideal-solution eutectic prediction vs measured; 20 alloys with rule-of-mixtures density checks | Callister; ASM phase-diagram & property handbooks |
| 17 | **Knowledge Graph** | ~900 nodes / 3 800 edges: every species in the app with fabrication lineage (PROV-O, yields multiplied along the chain), analytical methods, spectra (curated IR/NMR/UV/Raman + computed MS isotope clusters + XRD), crystal structures & potentials, sources. Add facts, learn compounds from PubChem, export/import JSON-LD & Turtle | CSO ontology (OWL), SDBS/NIST WebBook, PubChem |
| ★ | **Playground** | 12 kid-friendly experiments (volcano, elephant toothpaste, golden rain…) with animated canvas scenes, honest equations, and safety ratings | Real chemistry, kid-level storytelling |

## Architecture

```
server/          FastAPI backend (Python)
  kinetics.py    Cantera reactor + equilibrium
  electrochem.py potentials, Nernst, Faraday
  stoich.py      formula parser, balancer (exact rational algebra), yields
  synthesis.py   reaction graph + route search
  wetlab.py      rule engine: hazards > indicators > metals > acid-base > redox > Ksp
  solutions.py   pH / buffers / titration (charge-balance bisection)
  rxnlab.py      ICE, rate laws, Arrhenius, energy profiles
  organic.py     mechanism catalog, Hückel, isomerism
  coordination.py complexes, CFT, Kf yields
  polymers.py    polymer library + Carothers/PDI math
  nuclear.py     nuclides, decay, dating, atomic trends
  crystals.py    unit cells, density, radius ratio, Bragg
  qualtests.py   flame/gas/ion/organic tests
  elements.py    all 118 elements + periodic-table layout
  structures.py  RDKit SMILES → themed SVG
  materials.py   alloys, eutectic phase diagrams + lever rule, industrial routes, sources
  spectra.py     curated IR/NMR/UV fingerprints, isotope-pattern MS, analytical methods
  ontology.py    the ChemSim ontology (CSO) — OWL/Turtle, PROV-O lineage
  knowledge.py   knowledge graph: build, search, lineage, facts, PubChem, JSON-LD/Turtle
web/             vanilla JS SPA, custom canvas chart + 3-D engine, zero build step
data/kg_user.json  your layer of the knowledge graph (facts, imports, PubChem, usage) — git-ignored; share via export
```

## Honesty notes

- Yields in the synthesis planner are *representative* teaching/literature values.
- The wet lab refuses to simulate genuinely dangerous mixtures (bleach+acid,
  bleach+ammonia, Mn₂O₇) and explains why instead.
- Playground experiments carry safety ratings; the "pros only" ones say so.
- Simulation ≠ supervision: real chemistry needs a real adult.
