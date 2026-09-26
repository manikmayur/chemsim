"""The ChemSim ontology (CSO).

A small, explicit OWL vocabulary for the lab's knowledge graph. Lineage is
modelled with W3C PROV-O (a fabrication route is a prov:Activity that
prov:used its inputs and prov:generated its products), so any PROV-aware tool
can walk "how was this made?" chains. Classes are aligned to ChEBI / OBI /
CHEMINF terms with rdfs:seeAlso where a clear counterpart exists.
"""
from __future__ import annotations

NS = "urn:chemsim:ontology:"
KG = "urn:chemsim:kg:"

PREFIXES = {
    "cso": NS,
    "kg": KG,
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "owl": "http://www.w3.org/2002/07/owl#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "prov": "http://www.w3.org/ns/prov#",
    "dcterms": "http://purl.org/dc/terms/",
    "obo": "http://purl.obolibrary.org/obo/",
}

# class -> (parent, label, comment, alignment)
CLASSES = {
    "Entity":            (None, "Chemical or material entity", "Anything with a composition.", "obo:CHEBI_24431"),
    "Element":           ("Entity", "Chemical element", "One of the 118 elements.", "obo:CHEBI_33250"),
    "Molecule":          ("Entity", "Molecule / compound", "A defined chemical substance with a formula.", "obo:CHEBI_23367"),
    "Ion":               ("Entity", "Ion", "A charged species.", "obo:CHEBI_24870"),
    "Complex":           ("Molecule", "Coordination complex", "Metal centre bound to ligands.", "obo:CHEBI_33892"),
    "Nuclide":           ("Entity", "Nuclide", "An atom species with defined Z and A.", "obo:CHEBI_33250"),
    "Material":          ("Entity", "Material", "A bulk substance defined by composition and structure.", None),
    "Alloy":             ("Material", "Alloy", "Metallic material of two or more elements.", None),
    "EutecticSystem":    ("Material", "Eutectic system", "Binary system with an invariant eutectic point.", None),
    "Polymer":           ("Material", "Polymer", "Macromolecule built from repeat units.", "obo:CHEBI_60027"),
    "CrystalStructure":  (None, "Crystal structure", "Lattice + basis, with measured and computed geometry.", None),
    "Potential":         (None, "Potential", "An energy function or potential associated with an entity "
                          "(interatomic pair potential, lattice energy, electrode potential, work function).", None),
    "Process":           (None, "Fabrication / synthesis process", "A route that consumes inputs and generates products.",
                          "prov:Activity"),
    "AnalyticalMethod":  (None, "Analytical method", "A technique that identifies or quantifies an entity.", "obo:OBI_0000070"),
    "SpectralSignature": (None, "Spectral signature", "Characteristic peaks of an entity measured by one technique.",
                          "obo:CHMO_0000228"),
    "Source":            (None, "Source", "A literature or database reference.", "prov:Entity"),
    "Module":            (None, "App module", "The ChemSim instrument that uses the entity.", None),
}

# property -> (domain, range, label, comment, alignment)
PROPERTIES = {
    "hasElement":        ("Entity", "Element", "has element", "Composition; qualified by count or massFraction.", None),
    "hasComponent":      ("Material", "Entity", "has component", "Alloy / mixture component; qualified by massFraction.", None),
    "used":              ("Process", "Entity", "used (input)", "Reactant or feedstock of a process.", "prov:used"),
    "generated":         ("Process", "Entity", "generated (product)", "Product of a process.", "prov:generated"),
    "characterizedBy":   ("Entity", "AnalyticalMethod", "characterized by", "Method that identifies or assays it.", None),
    "hasSpectrum":       ("Entity", "SpectralSignature", "has spectrum", "Spectral fingerprint.", None),
    "measuredBy":        ("SpectralSignature", "AnalyticalMethod", "measured by", "Technique of the spectrum.", None),
    "hasCrystalStructure": ("Entity", "CrystalStructure", "has crystal structure", "", None),
    "hasPotential":      ("CrystalStructure", "Potential", "has potential", "", None),
    "reducesTo":         ("Ion", "Entity", "reduces to", "Half-reaction; qualified by E0_V.", None),
    "isotopeOf":         ("Nuclide", "Element", "isotope of", "", None),
    "decaysTo":          ("Nuclide", "Nuclide", "decays to", "Qualified by mode and half-life.", None),
    "hasLigand":         ("Complex", "Entity", "has ligand", "", None),
    "hasMetalCentre":    ("Complex", "Ion", "has metal centre", "", None),
    "relatedEutectic":   ("Alloy", "EutecticSystem", "related eutectic", "Phase diagram governing the alloy.", None),
    "precipitatesAs":    ("Ion", "Molecule", "precipitates as", "Gravimetric / qualitative precipitate; qualified by Ksp.", None),
    "polymerizedFrom":   ("Polymer", "Entity", "polymerized from", "", None),
    "citesSource":       (None, "Source", "cites source", "Provenance of the facts on this node.",
                          "prov:hadPrimarySource"),
    "appearsIn":         ("Entity", "Module", "appears in", "ChemSim module that uses the entity.", None),
}

# datatype properties commonly present on nodes
DATA_PROPERTIES = {
    "formula": "Hill-order molecular formula", "smiles": "SMILES string", "molarMass": "g/mol",
    "yield": "fractional yield / efficiency (0–1)", "yieldBasis": "what the yield figure refers to",
    "conditions": "reaction or process conditions", "density": "g/cm³", "meltingPoint_C": "°C",
    "boilingPoint_C": "°C", "Ka": "acid dissociation constant", "Kb": "base dissociation constant",
    "Ksp": "solubility product", "logKf": "formation constant (log10)", "E0_V": "standard reduction potential (V vs SHE)",
    "halfLife": "half-life", "peaks": "JSON list of peaks", "massFraction": "wt fraction (0–1)", "count": "atoms per formula unit",
    "pubchemCID": "PubChem compound ID", "inchikey": "InChIKey",
}


def turtle() -> str:
    """The ontology itself, as Turtle."""
    out = [f"@prefix {p}: <{iri}> ." for p, iri in PREFIXES.items()]
    out += ["", "<urn:chemsim:ontology> a owl:Ontology ;",
            '    rdfs:label "ChemSim Ontology (CSO)" ;',
            '    rdfs:comment "Entities, fabrication lineage (PROV-O), analytical & spectral '
            'characterization, crystal structures and potentials used by the ChemSim lab." ;',
            '    owl:versionInfo "1.0" .', ""]
    for c, (parent, label, comment, align) in CLASSES.items():
        lines = [f"cso:{c} a owl:Class", f'    rdfs:label "{label}"', f'    rdfs:comment "{comment}"']
        if parent:
            lines.append(f"    rdfs:subClassOf cso:{parent}")
        if align:
            lines.append(f"    rdfs:seeAlso {align}")
        out.append(" ;\n".join(lines) + " .")
    out.append("")
    for p, (dom, rng, label, comment, align) in PROPERTIES.items():
        lines = [f"cso:{p} a owl:ObjectProperty", f'    rdfs:label "{label}"']
        if comment:
            lines.append(f'    rdfs:comment "{comment}"')
        if dom:
            lines.append(f"    rdfs:domain cso:{dom}")
        if rng:
            lines.append(f"    rdfs:range cso:{rng}")
        if align:
            lines.append(f"    rdfs:subPropertyOf {align}")
        out.append(" ;\n".join(lines) + " .")
    out.append("")
    for p, comment in DATA_PROPERTIES.items():
        out.append(f'cso:{p} a owl:DatatypeProperty ; rdfs:comment "{comment}" .')
    out.append("")
    out.append("cso:target a owl:ObjectProperty ; rdfs:comment "
               '"Object of a qualified (reified) relation carrying extra data such as count or yield." .')
    return "\n".join(out) + "\n"


def describe() -> dict:
    return {
        "namespace": NS, "kgBase": KG, "prefixes": PREFIXES,
        "classes": [{"id": c, "parent": v[0], "label": v[1], "comment": v[2], "seeAlso": v[3]} for c, v in CLASSES.items()],
        "properties": [{"id": p, "domain": v[0], "range": v[1], "label": v[2], "comment": v[3], "subPropertyOf": v[4]}
                       for p, v in PROPERTIES.items()],
        "dataProperties": DATA_PROPERTIES,
    }
