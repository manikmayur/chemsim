"""Organic chemistry reference engine.

Three services:
  1. mechanism catalog — the canonical reaction mechanisms with stepwise
     arrow-pushing descriptions (radical, ionic, pericyclic, aromatic …)
  2. isomerism analyzer — degrees of unsaturation, structural vs stereo, and a
     worked count for small alkanes (constitutional isomers).
  3. aromaticity checker — Hückel's 4n+2 rule with a verdict.

Everything is curated, teaching-accurate content — no structure-from-SMILES
guessing; the mechanisms are described exactly as a textbook presents them.
"""
from __future__ import annotations

# ---- mechanism catalog -------------------------------------------------

MECHANISMS = [
    {
        "id": "sn1",
        "name": "SN1 — Unimolecular Nucleophilic Substitution",
        "category": "substitution",
        "rate": "rate = k[substrate]  (first order; nucleophile absent from RDS)",
        "favoured": "3° > 2° substrates · polar protic solvent · weak nucleophile · good leaving group",
        "stereochem": "Racemization — the planar carbocation is attacked from both faces (with slight inversion excess).",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "Ionization: the C–LG bond breaks heterolytically; the leaving group departs with the bonding pair, forming a planar carbocation. This is the slow, rate-determining step.",
            "Nucleophilic attack: the nucleophile bonds to the carbocation from either face.",
            "Deprotonation (if the nucleophile was neutral, e.g. water) restores a neutral product.",
        ],
        "example": "(CH₃)₃C–Br + H₂O → (CH₃)₃C–OH + HBr",
        "keyIdea": "Carbocation stability controls everything — 3° beats 2° beats 1°; resonance-stabilized (allylic/benzylic) cations are especially fast.",
    },
    {
        "id": "sn2",
        "name": "SN2 — Bimolecular Nucleophilic Substitution",
        "category": "substitution",
        "rate": "rate = k[substrate][nucleophile]  (second order)",
        "favoured": "1° > 2° substrates (3° blocked) · polar aprotic solvent · strong nucleophile · good leaving group",
        "stereochem": "Inversion of configuration (Walden inversion) — backside attack flips the stereocenter like an umbrella.",
        "energyHint": {"steps": 1, "rds": 1},
        "steps": [
            "Backside attack: the nucleophile approaches 180° opposite the leaving group.",
            "Concerted transition state: bond to the nucleophile forms as the C–LG bond breaks, through a trigonal-bipyramidal transition state.",
            "Leaving group departs; the stereocenter has inverted.",
        ],
        "example": "OH⁻ + CH₃–Br → CH₃–OH + Br⁻",
        "keyIdea": "Steric access to the carbon is decisive; one concerted step means no intermediate.",
    },
    {
        "id": "e1",
        "name": "E1 — Unimolecular Elimination",
        "category": "elimination",
        "rate": "rate = k[substrate]  (first order)",
        "favoured": "3° substrates · polar protic solvent · weak base · heat. Competes with SN1.",
        "stereochem": "Zaitsev (more-substituted) alkene favoured; no strict geometric requirement.",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "Ionization to a carbocation (rate-determining), exactly as in SN1.",
            "A base removes a β-hydrogen; the electrons form the C=C π bond.",
        ],
        "example": "(CH₃)₃C–Br --(heat)--> (CH₃)₂C=CH₂ + HBr",
        "keyIdea": "Shares its first step with SN1, so the two always compete; heat and weak bases push toward elimination.",
    },
    {
        "id": "e2",
        "name": "E2 — Bimolecular Elimination",
        "category": "elimination",
        "rate": "rate = k[substrate][base]  (second order)",
        "favoured": "strong bulky base (e.g. tert-butoxide) · 3°≈2°>1° · one concerted step",
        "stereochem": "Anti-periplanar H and LG required — they must be 180° apart. Bulky bases give the Hofmann (less-substituted) alkene.",
        "energyHint": {"steps": 1, "rds": 1},
        "steps": [
            "The base abstracts the β-hydrogen while the C–LG bond breaks simultaneously.",
            "Concerted transition state with anti-periplanar geometry forms the C=C double bond in one step.",
        ],
        "example": "CH₃CH₂O⁻ + CH₃CH₂Br → CH₂=CH₂ + CH₃CH₂OH + Br⁻",
        "keyIdea": "The anti-periplanar requirement makes E2 stereospecific — conformation dictates which alkene forms.",
    },
    {
        "id": "radical-halogenation",
        "name": "Free-Radical Halogenation (chain mechanism)",
        "category": "radical",
        "rate": "chain reaction; overall rate limited by initiation and propagation",
        "favoured": "alkanes + Cl₂/Br₂ under UV light or heat. Br is more selective (3°>2°>1°); Cl is more reactive but less selective.",
        "stereochem": "Racemic at a new stereocenter — the planar radical is attacked from both faces.",
        "energyHint": {"steps": 3, "rds": 2},
        "steps": [
            "INITIATION: UV light or heat homolytically cleaves X₂ into two halogen radicals (X•). Each gets one electron — shown with single-barbed 'fishhook' arrows.",
            "PROPAGATION 1: X• abstracts a hydrogen from the alkane, giving H–X and a carbon radical (R•).",
            "PROPAGATION 2: R• attacks another X₂, forming R–X and regenerating X• — which continues the chain. Thousands of cycles per initiation event.",
            "TERMINATION: two radicals combine (X•+X•, R•+X•, or R•+R•), removing radicals from the pool and ending that chain.",
        ],
        "example": "CH₄ + Cl₂ --(hν)--> CH₃Cl + HCl  (then CH₂Cl₂, CHCl₃, CCl₄)",
        "keyIdea": "One initiation event triggers a self-sustaining chain; selectivity follows radical stability (3° radical most stable).",
    },
    {
        "id": "radical-polymerization",
        "name": "Free-Radical Chain-Growth Polymerization",
        "category": "radical",
        "rate": "chain; degree of polymerization set by propagation/termination ratio",
        "favoured": "vinyl monomers (ethylene, styrene, vinyl chloride, acrylics) + a peroxide/AIBN initiator",
        "stereochem": "Atactic (random) stereochemistry typically results.",
        "energyHint": {"steps": 3, "rds": 2},
        "steps": [
            "INITIATION: an initiator (e.g. benzoyl peroxide, AIBN) decomposes to radicals that add to a monomer's C=C, creating a new radical.",
            "PROPAGATION: the growing-chain radical adds monomer after monomer, each addition regenerating a terminal radical — the chain grows explosively fast.",
            "TERMINATION: two growing chains combine (coupling) or disproportionate, ending growth.",
        ],
        "example": "n CH₂=CH₂ --(initiator)--> –(CH₂–CH₂)ₙ–  (polyethylene)",
        "keyIdea": "High polymer forms almost instantly per chain; average length is a kinetic competition between propagation and termination.",
    },
    {
        "id": "markovnikov-addition",
        "name": "Electrophilic Addition (Markovnikov)",
        "category": "addition",
        "rate": "rate = k[alkene][HX]",
        "favoured": "alkenes + HX (or H₃O⁺). H adds to the carbon with more H's already.",
        "stereochem": "Via the more stable carbocation; mixture unless a stereocenter is constrained.",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "The π electrons attack the electrophile (H⁺ of HX), forming the MORE stable carbocation (Markovnikov's rule) — rate-determining.",
            "The halide (or water) nucleophile bonds to the carbocation.",
        ],
        "example": "CH₃CH=CH₂ + HBr → CH₃CHBrCH₃ (2-bromopropane, Markovnikov)",
        "keyIdea": "'The rich get richer' — the proton adds so as to form the most stable (most substituted) carbocation.",
    },
    {
        "id": "antimarkovnikov-hbr",
        "name": "Radical Addition of HBr (anti-Markovnikov)",
        "category": "radical",
        "rate": "chain (peroxide effect)",
        "favoured": "alkene + HBr with peroxides (ROOR) present. ONLY works for HBr.",
        "stereochem": "Via the more stable carbon radical.",
        "energyHint": {"steps": 3, "rds": 2},
        "steps": [
            "INITIATION: peroxide generates RO•, which abstracts H from HBr to give Br•.",
            "PROPAGATION 1: Br• adds to the alkene to form the MORE stable carbon radical (Br lands on the less-substituted carbon).",
            "PROPAGATION 2: the carbon radical abstracts H from HBr, giving the anti-Markovnikov product and a new Br•.",
        ],
        "example": "CH₃CH=CH₂ + HBr --(ROOR)--> CH₃CH₂CH₂Br (1-bromopropane, anti-Markovnikov)",
        "keyIdea": "Peroxides flip the regiochemistry by switching from a cationic to a radical mechanism — radical stability now decides where Br goes.",
    },
    {
        "id": "eas",
        "name": "Electrophilic Aromatic Substitution (EAS)",
        "category": "aromatic",
        "rate": "rate = k[arene][electrophile]",
        "favoured": "benzene rings + a strong electrophile (NO₂⁺, Br⁺, R⁺, RCO⁺, SO₃)",
        "stereochem": "n/a (planar ring); regiochemistry set by existing substituents (ortho/para vs meta directors).",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "Electrophile generation (e.g. HNO₃+H₂SO₄ → NO₂⁺).",
            "The aromatic π system attacks the electrophile, forming a resonance-stabilized but non-aromatic arenium ion (σ-complex) — rate-determining, as aromaticity is temporarily lost.",
            "A base removes the proton from the sp³ carbon, restoring aromaticity and releasing the substituted arene.",
        ],
        "example": "C₆H₆ + NO₂⁺ → C₆H₅NO₂ + H⁺  (nitration)",
        "keyIdea": "The ring is the nucleophile; aromaticity is lost in the intermediate and regained on deprotonation. Substituents steer the next group ortho/para (activators, halogens) or meta (deactivators).",
    },
    {
        "id": "aldol",
        "name": "Aldol Addition / Condensation",
        "category": "carbonyl",
        "rate": "base- or acid-catalyzed",
        "favoured": "aldehydes/ketones with α-hydrogens + base (or acid)",
        "stereochem": "New stereocenter(s); condensation gives the conjugated enone.",
        "energyHint": {"steps": 3, "rds": 2},
        "steps": [
            "Base removes an acidic α-hydrogen, forming a resonance-stabilized enolate.",
            "The enolate (nucleophile) attacks the carbonyl carbon of a second molecule — the aldol addition, giving a β-hydroxy carbonyl.",
            "On heating, E1cb dehydration removes water to give the conjugated α,β-unsaturated carbonyl (aldol condensation).",
        ],
        "example": "2 CH₃CHO --(OH⁻)--> CH₃CH(OH)CH₂CHO --(Δ)--> CH₃CH=CHCHO",
        "keyIdea": "Enolate as nucleophile is the workhorse of C–C bond formation between carbonyls.",
    },
    {
        "id": "diels-alder",
        "name": "Diels–Alder [4+2] Cycloaddition",
        "category": "pericyclic",
        "rate": "rate = k[diene][dienophile]; concerted, one step",
        "favoured": "s-cis diene + electron-poor dienophile; heat (thermal, suprafacial)",
        "stereochem": "Stereospecific and suprafacial — cis/trans relationships are preserved; 'endo' rule favours the endo adduct.",
        "energyHint": {"steps": 1, "rds": 1},
        "steps": [
            "The diene must adopt the s-cis conformation.",
            "Six electrons flow in a concerted cyclic transition state: three π bonds reorganize into two new σ bonds and one new π bond — forming a cyclohexene in a single step, no intermediate.",
        ],
        "example": "1,3-butadiene + ethylene → cyclohexene",
        "keyIdea": "A concerted, orbital-symmetry-allowed pericyclic reaction — no ions, no radicals, complete stereocontrol.",
    },
    {
        "id": "grignard-addition",
        "name": "Grignard Addition to Carbonyls",
        "category": "organometallic",
        "rate": "fast, effectively irreversible; rate = k[RMgX][carbonyl]",
        "favoured": "strictly anhydrous ether/THF; any aldehyde, ketone, or ester as the electrophile",
        "stereochem": "a new stereocenter forms as a racemic mixture unless a chiral catalyst/auxiliary is used",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "The Grignard carbon (strongly nucleophilic, δ⁻) attacks the electrophilic carbonyl carbon; the C=O π electrons move fully onto oxygen, forming a magnesium alkoxide.",
            "Aqueous acidic workup (H₃O⁺) protonates the alkoxide to reveal the neutral alcohol.",
        ],
        "example": "CH₃MgBr + CH₃CHO  --(then H₃O⁺)-->  CH₃CH(OH)CH₃",
        "keyIdea": "One step both forms a new C–C bond and installs an alcohol — arguably the single most useful carbanion-equivalent reaction in synthesis.",
    },
    {
        "id": "wittig",
        "name": "Wittig Reaction",
        "category": "carbonyl",
        "rate": "rate = k[ylide][carbonyl]; effectively irreversible",
        "favoured": "aldehydes/ketones + a phosphorus ylide (Ph₃P=CHR)",
        "stereochem": "unstabilized ylides favour the Z-alkene; stabilized ylides favour the E-alkene",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "The nucleophilic ylide carbon attacks the carbonyl carbon, forming a strained four-membered oxaphosphetane ring.",
            "The oxaphosphetane collapses in a concerted retro-[2+2], releasing the new alkene and triphenylphosphine oxide — formation of that very strong P=O bond is the reaction's driving force.",
        ],
        "example": "Ph₃P=CH₂ + CH₃CH₂CHO → CH₃CH₂CH=CH₂ + Ph₃P=O",
        "keyIdea": "Converts a C=O directly into a C=C at a chosen position — chemists can place a double bond exactly where they want instead of hoping an elimination lands there.",
    },
    {
        "id": "hydroboration-oxidation",
        "name": "Hydroboration–Oxidation",
        "category": "addition",
        "rate": "concerted single step for the addition; a separate step for the oxidation",
        "favoured": "BH₃·THF (or 9-BBN), then H₂O₂/NaOH workup",
        "stereochem": "syn addition of H and B to the same face; anti-Markovnikov regiochemistry",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "Concerted four-center transition state: boron and hydrogen add across the double bond simultaneously, with boron landing on the LESS substituted carbon — no carbocation ever forms, so no rearrangement is possible.",
            "Oxidative workup (H₂O₂/NaOH) swaps the C–B bond for C–OH with retention of configuration, via a concerted 1,2-alkyl migration from boron to oxygen.",
        ],
        "example": "CH₃CH=CH₂ + BH₃ → (CH₃CH₂CH₂)₃B  --(H₂O₂/NaOH)-->  CH₃CH₂CH₂OH",
        "keyIdea": "The perfect complement to Markovnikov addition — syn, anti-Markovnikov, rearrangement-free — reaching alcohols acid-catalyzed hydration simply can't.",
    },
    {
        "id": "ozonolysis",
        "name": "Ozonolysis",
        "category": "oxidative cleavage",
        "rate": "fast at low temperature (−78 °C typical), then a separate workup step",
        "favoured": "any alkene + O₃, then Zn/AcOH or Me₂S (reductive) or H₂O₂ (oxidative)",
        "stereochem": "n/a — the C=C bond is completely destroyed",
        "energyHint": {"steps": 3, "rds": 1},
        "steps": [
            "O₃ adds across the double bond in a [3+2] cycloaddition, forming an unstable molozonide.",
            "The molozonide fragments and recombines (retro-[3+2] then [3+2]) into the more stable ozonide.",
            "Workup cleaves the ozonide: Zn/AcOH or Me₂S (reductive) stops at two aldehydes/ketones; H₂O₂ (oxidative) carries any aldehyde on to a carboxylic acid.",
        ],
        "example": "(CH₃)₂C=CHCH₃ + O₃  --(then Zn/AcOH)-->  (CH₃)₂C=O + CH₃CHO",
        "keyIdea": "The classic way to find WHERE a double bond was — cleave it and read the two carbonyl fragments back to the original alkene.",
    },
    {
        "id": "hofmann-elimination",
        "name": "Hofmann Elimination",
        "category": "elimination",
        "rate": "E2-type; rate = k[quaternary ammonium][OH⁻]",
        "favoured": "bulky quaternary ammonium hydroxide (from exhaustive methylation + Ag₂O), then heat",
        "stereochem": "anti-periplanar E2 geometry; strongly favours the LESS substituted (Hofmann) alkene — the opposite of Zaitsev",
        "energyHint": {"steps": 1, "rds": 1},
        "steps": [
            "Hydroxide removes the most ACCESSIBLE β-hydrogen — the bulky, positively charged ammonium group makes the more-substituted β-carbon sterically hard to approach.",
            "Concerted E2: as the base removes that hydrogen, the electrons form the new C=C bond and neutral trimethylamine leaves.",
        ],
        "example": "(CH₃)₃N⁺CH₂CH₂CH₃ OH⁻  --(Δ)-->  CH₂=CHCH₃ + N(CH₃)₃ + H₂O",
        "keyIdea": "The bulky ammonium leaving group flips ordinary E2 selectivity to 'anti-Zaitsev' — sterics now override alkene stability.",
    },
    {
        "id": "cannizzaro",
        "name": "Cannizzaro Reaction",
        "category": "carbonyl",
        "rate": "rate = k[OH⁻]²[RCHO] — second order in hydroxide, and slow",
        "favoured": "non-enolizable aldehydes with no α-hydrogens (formaldehyde, benzaldehyde) + concentrated NaOH",
        "stereochem": "n/a",
        "energyHint": {"steps": 3, "rds": 2},
        "steps": [
            "Hydroxide adds directly to the carbonyl carbon — there's no α-hydrogen to remove, so no enolate pathway is possible — forming a tetrahedral alkoxide.",
            "That intermediate donates a hydride to a SECOND molecule of the same aldehyde; this hydride transfer is rate-determining.",
            "Proton transfer finishes both products: one molecule is oxidized to the carboxylate, the other reduced to the alcohol.",
        ],
        "example": "2 PhCHO + NaOH → PhCH₂OH + PhCOONa",
        "keyIdea": "A self-redox disproportionation — one molecule oxidizes while an identical one reduces — only possible because there's no acidic α-hydrogen to route it through an aldol instead.",
    },
    {
        "id": "claisen-condensation",
        "name": "Claisen Condensation",
        "category": "carbonyl",
        "rate": "base-catalyzed equilibrium, pulled to completion by a final, highly favourable deprotonation",
        "favoured": "esters with α-hydrogens + a full equivalent of alkoxide base (e.g. NaOEt for ethyl esters)",
        "stereochem": "n/a",
        "energyHint": {"steps": 3, "rds": 2},
        "steps": [
            "Alkoxide removes an acidic α-hydrogen from one ester molecule, forming a resonance-stabilized ester enolate.",
            "The enolate attacks the carbonyl carbon of a SECOND ester molecule (nucleophilic acyl substitution), ejecting alkoxide to form a β-ketoester.",
            "Base deprotonates the new β-ketoester — its α-hydrogen sits between two carbonyls, so this final deprotonation is very favourable and pulls the whole equilibrium toward product.",
        ],
        "example": "2 CH₃COOC₂H₅  --(NaOEt)-->  CH₃COCH₂COOC₂H₅ + C₂H₅OH",
        "keyIdea": "The ester analogue of the aldol — same enolate logic, but the alkoxide leaving group makes it a substitution rather than an addition.",
    },
    {
        "id": "michael-addition",
        "name": "Michael Addition (Conjugate Addition)",
        "category": "carbonyl",
        "rate": "base- (or acid-) catalyzed; rate = k[enolate][enone]",
        "favoured": "a stabilized enolate (soft nucleophile, e.g. a 1,3-dicarbonyl) + an α,β-unsaturated carbonyl (Michael acceptor)",
        "stereochem": "new stereocenter(s) form, typically as a mixture",
        "energyHint": {"steps": 3, "rds": 2},
        "steps": [
            "Base generates a resonance-stabilized enolate — the 'Michael donor' — from an acidic 1,3-dicarbonyl C–H.",
            "The soft, delocalized enolate adds to the β-carbon of the enone (1,4-addition) instead of the harder carbonyl carbon, pushing the enone's own electrons onto its oxygen.",
            "Protonation on workup gives the 1,5-dicarbonyl product.",
        ],
        "example": "CH₂(COOEt)₂ + CH₂=CHCOCH₃  --(NaOEt)-->  EtOOC–CH(COOEt)–CH₂CH₂COCH₃",
        "keyIdea": "Soft nucleophiles add 1,4 (conjugate) instead of 1,2 — the same enone can be steered to either carbonyl or conjugate addition purely by how soft the incoming nucleophile is.",
    },
    {
        "id": "nucleophilic-acyl-substitution",
        "name": "Nucleophilic Acyl Substitution (Addition–Elimination)",
        "category": "carbonyl",
        "rate": "rate = k[nucleophile][acyl compound]; reactivity order acid chloride > anhydride > ester > amide",
        "favoured": "any carboxylic acid derivative + a nucleophile",
        "stereochem": "n/a — sp² carbon throughout",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "The nucleophile attacks the sp² carbonyl carbon, breaking the C=O π bond and forming a genuine tetrahedral alkoxide intermediate — unlike SN2, this is a real intermediate, not just a transition state.",
            "The tetrahedral intermediate collapses, re-forming C=O and ejecting whichever group — the original substituent or the incoming nucleophile — is the weaker base.",
        ],
        "example": "CH₃COCl + CH₃OH → CH₃COOCH₃ + HCl",
        "keyIdea": "The one mechanism behind esterification, amide formation, and acyl-chloride/anhydride chemistry — only the leaving group's ability to depart changes, which is exactly why acid chlorides react fastest and amides slowest.",
    },
    {
        "id": "snar",
        "name": "Nucleophilic Aromatic Substitution (Addition–Elimination)",
        "category": "aromatic",
        "rate": "rate = k[arene][nucleophile]; requires strong EWGs ortho/para to the leaving group",
        "favoured": "an aryl halide activated by ortho/para NO₂ (or similar) + a strong nucleophile",
        "stereochem": "n/a",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "The nucleophile adds to the carbon bearing the leaving group, temporarily destroying aromaticity to form a resonance-stabilized anionic intermediate (the Meisenheimer complex) — the negative charge delocalizes onto the ortho/para EWGs, which is exactly why they're required.",
            "The leaving group departs, restoring aromaticity.",
        ],
        "example": "2,4-dinitrochlorobenzene + NaOH → 2,4-dinitrophenol + NaCl",
        "keyIdea": "The electronic mirror image of EAS — here the ring IS the electrophile, and the reaction only proceeds when electron-withdrawing groups can stabilize the anionic Meisenheimer intermediate.",
    },
    {
        "id": "benzyne",
        "name": "Benzyne Mechanism (Elimination–Addition)",
        "category": "aromatic",
        "rate": "requires a very strong base (e.g. NaNH₂) and forcing conditions — no EWG needed",
        "favoured": "an unactivated aryl halide + a very strong base (NaNH₂/NH₃)",
        "stereochem": "the nucleophile can end up on either the original carbon or its neighbour — a mixture of products is the mechanism's fingerprint",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "A strong base removes the proton ortho to the leaving group; as that carbanion forms it expels the halide, generating a highly strained aryne (benzyne) with a reactive in-plane triple bond.",
            "A nucleophile adds to either carbon of the strained triple bond, and reprotonation gives the substituted arene — often as a mix of both possible regiochemistries.",
        ],
        "example": "chlorobenzene + NaNH₂/NH₃ → aniline (plus some meta-substituted isomer from the aryne)",
        "keyIdea": "No electron-withdrawing groups needed at all — instead of stabilizing an anionic intermediate, the ring goes through a strained neutral aryne, and scrambled product regiochemistry is the tell-tale sign it happened.",
    },
    {
        "id": "epoxide-opening",
        "name": "Epoxide Ring-Opening",
        "category": "substitution",
        "rate": "acid-catalyzed: rate = k[epoxide][H⁺]; base-catalyzed: rate = k[epoxide][Nu⁻]",
        "favoured": "any epoxide; acid (H₃O⁺/ROH) or base (RO⁻/NaOH) conditions give opposite regiochemistry",
        "stereochem": "always anti (trans) addition — the nucleophile attacks from the face opposite the ring oxygen, exactly like a backside SN2 attack",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "Under ACID catalysis, the ring oxygen is protonated first, making the ring a far better leaving group; the nucleophile then attacks the MORE substituted carbon (which carries more positive character) from the backside.",
            "Under BASE catalysis, the nucleophile attacks the ring directly in a clean SN2 step at the LESS hindered carbon — no protonation, no carbocation character.",
        ],
        "example": "propylene oxide + H₃O⁺/H₂O → propane-1,2-diol (anti addition)",
        "keyIdea": "The same molecule gives opposite regiochemistry depending only on pH — acid opens at the more-substituted carbon, base opens at the less-hindered one — while both always deliver strictly anti stereochemistry.",
    },
    {
        "id": "pinacol-rearrangement",
        "name": "Pinacol Rearrangement",
        "category": "rearrangement",
        "rate": "acid-catalyzed; rate = k[diol][H⁺]",
        "favoured": "a vicinal diol (pinacol-type) + strong acid (H₂SO₄)",
        "stereochem": "the group anti-periplanar to the departing water migrates preferentially",
        "energyHint": {"steps": 3, "rds": 2},
        "steps": [
            "Acid protonates one hydroxyl, converting it into a good leaving group (water) — protonation favours whichever OH gives the more stable resulting cation.",
            "Water leaves, generating a carbocation on that carbon.",
            "A group (H, alkyl, or aryl) on the ADJACENT carbon migrates with its bonding electron pair straight into the empty orbital, while the remaining OH simultaneously loses its proton to form the new, resonance-stabilized carbonyl — migration and carbonyl formation are concerted.",
        ],
        "example": "(CH₃)₂C(OH)–C(OH)(CH₃)₂  --(H₂SO₄)-->  (CH₃)₃C–CO–CH₃ (pinacolone)",
        "keyIdea": "A 1,2-shift turns a carbocation directly into a stabilized ketone — the same migrating-group logic (roughly H > aryl > 3° alkyl > 2° alkyl) reappears in dozens of other named rearrangements.",
    },
    {
        "id": "esterification",
        "name": "Fischer Esterification (PADPED)",
        "category": "carbonyl",
        "rate": "acid-catalyzed equilibrium",
        "favoured": "carboxylic acid + alcohol + acid catalyst; drive by removing water",
        "stereochem": "n/a",
        "energyHint": {"steps": 2, "rds": 1},
        "steps": [
            "Protonation of the carbonyl oxygen activates it toward attack.",
            "Addition of the alcohol oxygen to the carbonyl carbon (tetrahedral intermediate).",
            "Deprotonation, then Protonation of an –OH to make it a leaving group.",
            "Elimination of water, then Deprotonation gives the neutral ester. (mnemonic: PADPED)",
        ],
        "example": "CH₃COOH + C₂H₅OH ⇌ CH₃COOC₂H₅ + H₂O",
        "keyIdea": "Every step is reversible — Le Chatelier (excess alcohol or water removal) decides the yield.",
    },
]

# structure galleries: skeletal diagrams rendered for each mechanism's cast
GALLERIES = {
    "sn1": [("CC(C)(C)Br", "tert-butyl bromide"), ("[C+](C)(C)C", "carbocation intermediate"),
            ("CC(C)(C)O", "tert-butanol product")],
    "sn2": [("CCBr", "bromoethane"), ("[OH-]", "hydroxide (nucleophile)"), ("CCO", "ethanol — inverted center")],
    "e1": [("CC(C)(C)Br", "substrate"), ("[C+](C)(C)C", "carbocation"), ("CC(C)=C", "isobutylene")],
    "e2": [("CCBr", "bromoethane"), ("C=C", "ethene product")],
    "radical-halogenation": [("C", "methane"), ("ClCl", "Cl₂"), ("[CH3]", "methyl radical (chain carrier)"),
                             ("CCl", "chloromethane")],
    "radical-polymerization": [("C=C", "vinyl monomer"), ("CCCCCCCC", "polyethylene segment")],
    "markovnikov-addition": [("CC=C", "propene"), ("C[CH+]C", "2° carbocation (Markovnikov)"),
                             ("CC(Br)C", "2-bromopropane")],
    "antimarkovnikov-hbr": [("CC=C", "propene"), ("C[CH]CBr", "2° radical intermediate"),
                            ("CCCBr", "1-bromopropane (anti-Markovnikov)")],
    "eas": [("c1ccccc1", "benzene"), ("O=[N+]([O-])c1ccccc1", "nitrobenzene")],
    "aldol": [("CC=O", "ethanal"), ("CC(O)CC=O", "aldol (β-hydroxy aldehyde)"),
              ("C/C=C/C=O", "crotonaldehyde (after dehydration)")],
    "diels-alder": [("C=CC=C", "1,3-butadiene (s-cis)"), ("C=C", "dienophile"), ("C1=CCCCC1", "cyclohexene")],
    "esterification": [("CC(=O)O", "acetic acid"), ("CCO", "ethanol"), ("CCOC(C)=O", "ethyl acetate")],
    "grignard-addition": [("C[Mg]Br", "methylmagnesium bromide"), ("CC=O", "acetaldehyde"),
                          ("CC(C)O", "2-propanol (after workup)")],
    "wittig": [("O=Cc1ccccc1", "benzaldehyde"), ("C=Cc1ccccc1", "styrene")],
    "hydroboration-oxidation": [("CC=C", "propene"), ("CCCO", "1-propanol (anti-Markovnikov)")],
    "ozonolysis": [("CC(C)=CC", "2-methyl-2-butene"), ("CC(C)=O", "acetone"), ("CC=O", "acetaldehyde")],
    "cannizzaro": [("O=Cc1ccccc1", "benzaldehyde"), ("OCc1ccccc1", "benzyl alcohol"),
                  ("O=C([O-])c1ccccc1", "benzoate")],
    "claisen-condensation": [("CCOC(C)=O", "ethyl acetate"), ("CCOC(=O)CC(C)=O", "ethyl acetoacetate")],
    "nucleophilic-acyl-substitution": [("CC(=O)Cl", "acetyl chloride"), ("CO", "methanol"),
                                       ("COC(C)=O", "methyl acetate")],
    "snar": [("Clc1ccc(cc1[N+](=O)[O-])[N+](=O)[O-]", "2,4-dinitrochlorobenzene"),
            ("Oc1ccc(cc1[N+](=O)[O-])[N+](=O)[O-]", "2,4-dinitrophenol")],
    "benzyne": [("Clc1ccccc1", "chlorobenzene"), ("Nc1ccccc1", "aniline")],
    "epoxide-opening": [("CC1CO1", "propylene oxide"), ("CC(O)CO", "propane-1,2-diol")],
    "pinacol-rearrangement": [("CC(C)(O)C(C)(C)O", "pinacol"), ("CC(=O)C(C)(C)C", "pinacolone")],
}

_BY_ID = {m["id"]: m for m in MECHANISMS}
for _mid, _gal in GALLERIES.items():
    _BY_ID[_mid]["gallery"] = [{"smiles": s, "caption": c} for s, c in _gal]


def list_mechanisms():
    return [{"id": m["id"], "name": m["name"], "category": m["category"],
             "example": m["example"]} for m in MECHANISMS]


def get_mechanism(mid: str):
    if mid not in _BY_ID:
        raise ValueError(f"Unknown mechanism '{mid}'")
    return _BY_ID[mid]


def categories():
    cats = {}
    for m in MECHANISMS:
        cats.setdefault(m["category"], []).append(m["id"])
    return cats


# ---- isomerism ---------------------------------------------------------

# constitutional (structural) isomer counts for straight-chain alkane formula CnH2n+2
ALKANE_ISOMERS = {1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 5, 7: 9, 8: 18, 9: 35, 10: 75,
                  11: 159, 12: 355, 13: 802, 14: 1858, 15: 4347}


def degrees_of_unsaturation(C: int, H: int, N: int = 0, X: int = 0) -> dict:
    """DoU = (2C + 2 + N − H − X)/2. Each degree = one ring or one π bond."""
    dou = (2 * C + 2 + N - H - X) / 2
    if dou < 0 or dou != int(dou):
        return {"valid": False,
                "message": "That formula gives a non-integer degree of unsaturation — check H count / valences."}
    dou = int(dou)
    interp = []
    if dou == 0:
        interp.append("Saturated — no rings and no multiple bonds (acyclic alkane/alcohol/ether type).")
    else:
        interp.append(f"{dou} degree(s) of unsaturation — any combination of {dou} ring(s) and/or π bond(s).")
        if dou >= 4:
            interp.append("4 degrees often signals a benzene ring (1 ring + 3 π bonds).")
    return {"valid": True, "degreesOfUnsaturation": dou,
            "formula_note": f"C{C}H{H}" + (f"N{N}" if N else "") + (f"X{X}" if X else ""),
            "interpretation": " ".join(interp)}


def isomer_count_alkane(n_carbons: int) -> dict:
    if n_carbons not in ALKANE_ISOMERS:
        raise ValueError("Constitutional-isomer count tabulated for C1–C15 alkanes only")
    return {
        "formula": f"C{n_carbons}H{2*n_carbons+2}",
        "constitutionalIsomers": ALKANE_ISOMERS[n_carbons],
        "note": "Number of distinct constitutional (structural) skeletons — a classic combinatorial explosion.",
    }


ISOMER_TYPES = {
    "constitutional": {
        "name": "Constitutional (structural) isomers",
        "definition": "Same molecular formula, different connectivity (which atom is bonded to which).",
        "subtypes": ["chain (skeletal)", "positional", "functional group", "tautomers (dynamic)"],
        "example": "butane vs 2-methylpropane (both C₄H₁₀); ethanol vs dimethyl ether (both C₂H₆O)",
    },
    "stereo-geometric": {
        "name": "Geometric (cis–trans / E–Z) isomers",
        "definition": "Same connectivity; different arrangement across a rigid feature (C=C double bond or ring).",
        "subtypes": ["cis/trans", "E/Z (Cahn–Ingold–Prelog)"],
        "example": "cis-2-butene vs trans-2-butene",
    },
    "stereo-optical": {
        "name": "Optical isomers (enantiomers & diastereomers)",
        "definition": "Same connectivity; differ in 3-D spatial arrangement at stereocenters.",
        "subtypes": ["enantiomers (non-superimposable mirror images)", "diastereomers", "meso compounds"],
        "example": "(R)- vs (S)-lactic acid; a molecule with n stereocenters has up to 2ⁿ stereoisomers",
    },
}


def isomer_types():
    return ISOMER_TYPES


# ---- aromaticity (Hückel) ---------------------------------------------

def huckel(pi_electrons: int, cyclic: bool = True, planar: bool = True,
           fully_conjugated: bool = True) -> dict:
    """Apply Hückel's rule: aromatic iff cyclic, planar, fully conjugated,
    and π-electron count = 4n+2 (n = 0,1,2,…)."""
    is_4n2 = pi_electrons >= 2 and (pi_electrons - 2) % 4 == 0
    is_4n = pi_electrons > 0 and pi_electrons % 4 == 0
    conditions = cyclic and planar and fully_conjugated
    if conditions and is_4n2:
        verdict, n = "aromatic", (pi_electrons - 2) // 4
        why = f"{pi_electrons} π electrons satisfies 4n+2 with n={n}, and the ring is cyclic, planar, and fully conjugated."
    elif conditions and is_4n:
        verdict, n = "antiaromatic", pi_electrons // 4
        why = f"{pi_electrons} π electrons fits 4n (n={n}) in a cyclic, planar, conjugated ring — destabilized (antiaromatic)."
    else:
        verdict = "nonaromatic"
        missing = [c for c, ok in [("cyclic", cyclic), ("planar", planar),
                                   ("fully conjugated", fully_conjugated)] if not ok]
        why = ("Fails a structural requirement (" + ", ".join(missing) + ")."
               if missing else f"{pi_electrons} π electrons matches neither 4n+2 nor 4n cleanly.")
    return {"piElectrons": pi_electrons, "verdict": verdict,
            "satisfies_4n+2": is_4n2, "structuralConditionsMet": conditions,
            "explanation": why,
            "examples_aromatic": "benzene (6), naphthalene (10), pyridine (6), cyclopentadienyl anion (6)",
            "examples_anti": "cyclobutadiene (4), cyclopentadienyl cation (4)"}
