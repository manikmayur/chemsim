"""Polymer chemistry: a curated library of real polymers with their formation
reactions, plus the standard quantitative tools — degree of polymerization,
number/weight-average molar masses, dispersity (PDI), and the Carothers
equation for step-growth conversion → chain length & yield.
"""
from __future__ import annotations

POLYMERS = [
    {"id": "pe", "name": "Polyethylene (PE)", "monomer": "ethylene CH₂=CH₂", "M0": 28.05,
     "type": "addition (free-radical or Ziegler–Natta)", "repeat": "–(CH₂–CH₂)ₙ–",
     "reaction": "n CH₂=CH₂ → –(CH₂–CH₂)ₙ–",
     "uses": "bags, bottles, pipes — the world's highest-volume plastic",
     "fact": "LDPE (branched, radical, ~1000 atm) vs HDPE (linear, Ziegler–Natta catalyst, mild conditions) — same monomer, different mechanism, different material."},
    {"id": "pp", "name": "Polypropylene (PP)", "monomer": "propylene CH₂=CHCH₃", "M0": 42.08,
     "type": "addition (Ziegler–Natta / metallocene)", "repeat": "–(CH₂–CH(CH₃))ₙ–",
     "reaction": "n CH₂=CHCH₃ → –(CH₂–CH(CH₃))ₙ–",
     "uses": "food containers, car parts, ropes, hinges",
     "fact": "Tacticity (isotactic vs atactic) — pure stereochemistry — decides whether it's a tough solid or a soft gum."},
    {"id": "pvc", "name": "Poly(vinyl chloride) (PVC)", "monomer": "vinyl chloride CH₂=CHCl", "M0": 62.50,
     "type": "addition (free-radical)", "repeat": "–(CH₂–CHCl)ₙ–",
     "reaction": "n CH₂=CHCl → –(CH₂–CHCl)ₙ–",
     "uses": "pipes, window frames, cable insulation",
     "fact": "Rigid by itself; plasticizers (small ester molecules between chains) make it flexible enough for garden hoses."},
    {"id": "ps", "name": "Polystyrene (PS)", "monomer": "styrene C₆H₅CH=CH₂", "M0": 104.15,
     "type": "addition (free-radical)", "repeat": "–(CH₂–CH(C₆H₅))ₙ–",
     "reaction": "n C₆H₅CH=CH₂ → –(CH₂–CH(C₆H₅))ₙ–",
     "uses": "foam cups, packaging, lab disposables",
     "fact": "Styrofoam is ~98% air — the polymer is just the walls of the bubbles."},
    {"id": "ptfe", "name": "PTFE (Teflon)", "monomer": "tetrafluoroethylene CF₂=CF₂", "M0": 100.02,
     "type": "addition (free-radical)", "repeat": "–(CF₂–CF₂)ₙ–",
     "reaction": "n CF₂=CF₂ → –(CF₂–CF₂)ₙ–",
     "uses": "non-stick coatings, plumber's tape, low-friction bearings",
     "fact": "Discovered by accident in 1938 when a cylinder of TFE gas 'emptied itself' — the gas had polymerized on the walls."},
    {"id": "pmma", "name": "PMMA (acrylic / Plexiglas)", "monomer": "methyl methacrylate", "M0": 100.12,
     "type": "addition (free-radical)", "repeat": "–(CH₂–C(CH₃)(COOCH₃))ₙ–",
     "reaction": "n CH₂=C(CH₃)COOCH₃ → PMMA",
     "uses": "aircraft windows, aquariums, dental resins",
     "fact": "More transparent than glass and half the weight — giant aquarium walls are PMMA."},
    {"id": "pet", "name": "PET (polyester)", "monomer": "terephthalic acid + ethylene glycol", "M0": 192.17,
     "type": "condensation (step-growth, –H₂O each link)", "repeat": "–(OC–C₆H₄–CO–O–CH₂CH₂–O)ₙ–",
     "reaction": "n HOOC–C₆H₄–COOH + n HO–CH₂CH₂–OH → PET + 2n H₂O",
     "uses": "drink bottles, polyester fabric, food trays",
     "fact": "The same polymer is a bottle or a fleece jacket depending only on processing — recycled bottles literally become clothing."},
    {"id": "nylon66", "name": "Nylon-6,6 (polyamide)", "monomer": "adipic acid + hexamethylenediamine", "M0": 226.32,
     "type": "condensation (step-growth, –H₂O each link)", "repeat": "–(OC–(CH₂)₄–CO–NH–(CH₂)₆–NH)ₙ–",
     "reaction": "n HOOC(CH₂)₄COOH + n H₂N(CH₂)₆NH₂ → nylon-6,6 + 2n H₂O",
     "uses": "fibers, gears, toothbrush bristles, parachutes",
     "fact": "The amide links are the same bond that joins amino acids in proteins — nylon is a synthetic cousin of silk."},
    {"id": "kevlar", "name": "Kevlar (aramid)", "monomer": "terephthaloyl chloride + p-phenylenediamine", "M0": 238.24,
     "type": "condensation (step-growth)", "repeat": "–(OC–C₆H₄–CO–NH–C₆H₄–NH)ₙ–",
     "reaction": "n ClOC–C₆H₄–COCl + n H₂N–C₆H₄–NH₂ → Kevlar + 2n HCl",
     "uses": "body armor, bicycle tires, drumheads",
     "fact": "Rigid aromatic chains + hydrogen-bonded sheets = five times stronger than steel by weight."},
    {"id": "bakelite", "name": "Bakelite (phenol-formaldehyde)", "monomer": "phenol + formaldehyde", "M0": 106.12,
     "type": "condensation (thermoset network)", "repeat": "3-D crosslinked network",
     "reaction": "phenol + CH₂O → crosslinked resin + H₂O",
     "uses": "electrical sockets, pan handles, vintage radios",
     "fact": "The first fully synthetic plastic (1907). Being a crosslinked network, it chars rather than melts — that's what makes a thermoset."},
    {"id": "rubber", "name": "Polyisoprene (natural rubber)", "monomer": "isoprene (2-methyl-1,3-butadiene)", "M0": 68.12,
     "type": "addition (1,4-addition; biological or Ziegler–Natta)", "repeat": "–(CH₂–C(CH₃)=CH–CH₂)ₙ– (cis)",
     "reaction": "n CH₂=C(CH₃)–CH=CH₂ → cis-1,4-polyisoprene",
     "uses": "tires, gloves, elastic bands",
     "fact": "All-cis double bonds make it stretchy; vulcanization (sulfur crosslinks, Goodyear 1839) stops it melting on hot roads. The all-trans isomer (gutta-percha) is hard — geometry is everything."},
    {"id": "pla", "name": "PLA (polylactic acid)", "monomer": "lactic acid (from corn starch)", "M0": 72.06,
     "type": "condensation (ring-opening of lactide in practice)", "repeat": "–(O–CH(CH₃)–CO)ₙ–",
     "reaction": "n lactic acid → PLA + n H₂O",
     "uses": "3-D printing filament, compostable cups & cutlery",
     "fact": "Industrially compostable and made from plants — the workhorse of biodegradable plastics and hobby 3-D printing."},
]

_BY_ID = {p["id"]: p for p in POLYMERS}


def list_polymers():
    return POLYMERS


def analyze(polymer_id: str, mn: float | None = None, mw: float | None = None,
            conversion_pct: float | None = None) -> dict:
    """Quantitative polymer analysis.

    - degree of polymerization DPn = Mn / M0
    - dispersity Đ (PDI) = Mw / Mn
    - Carothers equation (step-growth): Xn = 1 / (1 − p)
    """
    if polymer_id not in _BY_ID:
        raise ValueError("Unknown polymer")
    p = _BY_ID[polymer_id]
    out = {"polymer": p}

    if mn and mn > 0:
        dpn = mn / p["M0"]
        out["Mn"] = mn
        out["degreeOfPolymerization"] = round(dpn, 1)
        out["chainNote"] = (f"On average each chain contains ≈ {round(dpn):,} repeat units "
                            f"(repeat-unit mass {p['M0']} g/mol).")
        if mw and mw >= mn:
            pdi = mw / mn
            out["Mw"] = mw
            out["dispersity_PDI"] = round(pdi, 3)
            out["pdiNote"] = ("Đ = 1 would be perfectly uniform chains (only living polymerizations get close); "
                              "free-radical typically gives Đ ≈ 1.5–2, step-growth → 2 at high conversion.")

    is_step = "condensation" in p["type"]
    if conversion_pct is not None:
        pfrac = max(0.0, min(conversion_pct, 99.9999)) / 100
        xn = 1 / (1 - pfrac)
        out["carothers"] = {
            "conversion_pct": conversion_pct,
            "Xn": round(xn, 1),
            "applies": is_step,
            "note": (f"Carothers: at {conversion_pct}% conversion the number-average chain is only "
                     f"{round(xn, 1)} units long — step-growth needs >99% conversion for useful polymer. "
                     + ("" if is_step else "⚠ This polymer is chain-growth (addition): chains reach full "
                        "length immediately and conversion sets the amount, not the length.")),
        }
    return out
