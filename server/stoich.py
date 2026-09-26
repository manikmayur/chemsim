"""Stoichiometry engine: formula parsing, molar mass, equation balancing,
limiting reagent and yield calculations.

Atomic weights: IUPAC 2021 standard atomic weights (conventional values).
"""
from __future__ import annotations

import re
from fractions import Fraction
from math import gcd
from functools import reduce
from itertools import combinations

ATOMIC_WEIGHTS = {
    "H": 1.008, "He": 4.0026, "Li": 6.94, "Be": 9.0122, "B": 10.81,
    "C": 12.011, "N": 14.007, "O": 15.999, "F": 18.998, "Ne": 20.180,
    "Na": 22.990, "Mg": 24.305, "Al": 26.982, "Si": 28.085, "P": 30.974,
    "S": 32.06, "Cl": 35.45, "Ar": 39.95, "K": 39.098, "Ca": 40.078,
    "Sc": 44.956, "Ti": 47.867, "V": 50.942, "Cr": 51.996, "Mn": 54.938,
    "Fe": 55.845, "Co": 58.933, "Ni": 58.693, "Cu": 63.546, "Zn": 65.38,
    "Ga": 69.723, "Ge": 72.630, "As": 74.922, "Se": 78.971, "Br": 79.904,
    "Kr": 83.798, "Rb": 85.468, "Sr": 87.62, "Y": 88.906, "Zr": 91.224,
    "Nb": 92.906, "Mo": 95.95, "Tc": 98.0, "Ru": 101.07, "Rh": 102.91,
    "Pd": 106.42, "Ag": 107.87, "Cd": 112.41, "In": 114.82, "Sn": 118.71,
    "Sb": 121.76, "Te": 127.60, "I": 126.90, "Xe": 131.29, "Cs": 132.91,
    "Ba": 137.33, "La": 138.91, "Ce": 140.12, "Pr": 140.91, "Nd": 144.24,
    "Pm": 145.0, "Sm": 150.36, "Eu": 151.96, "Gd": 157.25, "Tb": 158.93,
    "Dy": 162.50, "Ho": 164.93, "Er": 167.26, "Tm": 168.93, "Yb": 173.05,
    "Lu": 174.97, "Hf": 178.49, "Ta": 180.95, "W": 183.84, "Re": 186.21,
    "Os": 190.23, "Ir": 192.22, "Pt": 195.08, "Au": 196.97, "Hg": 200.59,
    "Tl": 204.38, "Pb": 207.2, "Bi": 208.98, "Po": 209.0, "At": 210.0,
    "Rn": 222.0, "Fr": 223.0, "Ra": 226.0, "Ac": 227.0, "Th": 232.04,
    "Pa": 231.04, "U": 238.03, "Np": 237.0, "Pu": 244.0,
}

_TOKEN = re.compile(r"([A-Z][a-z]?)(\d*)|(\()|(\))(\d*)|(·|\.)(\d*)")


class FormulaError(ValueError):
    pass


def parse_formula(formula: str) -> dict[str, int]:
    """Parse a chemical formula like 'Ca(OH)2', 'CuSO4·5H2O' into element counts."""
    formula = formula.strip().replace(" ", "")
    # strip trailing charge annotations like ^2+, ^-, 2-, + at the end
    formula = re.sub(r"\^?\d*[+-]$", "", formula)
    if not formula:
        raise FormulaError("Empty formula")

    def merge(dst, src, mult=1):
        for el, n in src.items():
            dst[el] = dst.get(el, 0) + n * mult

    def parse_block(s: str, i: int, depth: int) -> tuple[dict, int]:
        counts: dict[str, int] = {}
        while i < len(s):
            c = s[i]
            if c == "(":
                inner, j = parse_block(s, i + 1, depth + 1)
                m = re.match(r"\d+", s[j:])
                mult = int(m.group()) if m else 1
                j += len(m.group()) if m else 0
                merge(counts, inner, mult)
                i = j
            elif c == ")":
                if depth == 0:
                    raise FormulaError(f"Unbalanced ')' in '{formula}'")
                return counts, i + 1
            elif c in "·.*":
                # hydrate dot: rest is a whole formula unit with optional leading multiplier
                m = re.match(r"\d+", s[i + 1:])
                mult = int(m.group()) if m else 1
                rest, j = parse_block(s, i + 1 + (len(m.group()) if m else 0), depth)
                merge(counts, rest, mult)
                i = j
            else:
                m = re.match(r"([A-Z][a-z]?)(\d*)", s[i:])
                if not m:
                    raise FormulaError(f"Cannot parse '{formula}' at position {i} ('{s[i]}')")
                el, num = m.group(1), m.group(2)
                if el not in ATOMIC_WEIGHTS:
                    raise FormulaError(f"Unknown element '{el}' in '{formula}'")
                counts[el] = counts.get(el, 0) + (int(num) if num else 1)
                i += len(m.group())
        if depth > 0:
            raise FormulaError(f"Unbalanced '(' in '{formula}'")
        return counts, i

    counts, _ = parse_block(formula, 0, 0)
    return counts


def molar_mass(formula: str) -> float:
    counts = parse_formula(formula)
    return sum(ATOMIC_WEIGHTS[el] * n for el, n in counts.items())


def _split_equation(equation: str) -> tuple[list[str], list[str]]:
    eq = equation.replace("→", "=").replace("->", "=").replace("=>", "=").replace("⇌", "=")
    if "=" not in eq:
        raise FormulaError("Equation must contain '=', '->' or '→'")
    left, right = eq.split("=", 1)

    def species(side: str) -> list[str]:
        out = []
        # split on '+' only where it separates species: surrounded by spaces, or not a charge sign
        for tok in re.split(r"\s\+\s|\+(?=\s*[A-Z(\[\de])(?<![\^\d]\+)", side):
            tok = tok.strip()
            tok = re.sub(r"\((aq|s|l|g)\)", "", tok)  # drop state annotations
            tok = re.sub(r"^\d+\s+", "", tok).strip()  # drop a typed coefficient ("2 H2O")
            tok = re.sub(r"^\d+(?=[A-Z(\[])", "", tok)  # …or "2H2O"
            if tok:
                out.append(tok)
        return out

    return species(left), species(right)


# ------------------------------------------------------------------ species
_CHARGE_FORMS = [
    re.compile(r"^(?P<core>.+?)\^(?P<n>\d*)(?P<s>[+-])$"),          # MnO4^-  Fe^3+  SO4^2-
    re.compile(r"^(?P<core>.+?)[\[{](?P<n>\d*)(?P<s>[+-])[\]}]$"),   # SO4[2-]  Fe{3+}
    re.compile(r"^(?P<core>.+?)(?P<s>[+-])(?P<n>\d+)$"),             # Fe+3  SO4-2
]
_BARE = re.compile(r"^(?P<core>.*?)(?P<d>\d?)(?P<s>[+-])$")        # Fe3+  SO42-  MnO4-  H+
ELECTRON = {"e", "e-", "e⁻", "E-"}
Q = "(charge)"   # pseudo-element row that enforces charge conservation


def parse_species(s: str) -> tuple[dict[str, int], int]:
    """'Fe3+' → ({Fe:1}, +3); 'MnO4^-' → ({Mn:1, O:4}, −1); 'e-' → ({}, −1).

    A bare trailing 'digits+sign' is read as the charge (SO42- = sulfate), the usual
    convention; use SO4^2- or SO4[2-] to be unambiguous.
    """
    s = s.strip().replace(" ", "").replace("⁺", "+").replace("⁻", "-")
    if s in ELECTRON:
        return {}, -1
    for rx in _CHARGE_FORMS:
        m = rx.match(s)
        if m:
            n = int(m.group("n")) if m.group("n") else 1
            return parse_formula(m.group("core")), n if m.group("s") == "+" else -n
    m = _BARE.match(s)
    if m:
        core, d, sign = m.group("core"), m.group("d"), m.group("s")
        # a trailing digit is the charge only when that is unambiguous: after another digit or ')'
        # (SO42-, Cr2O72-, Hg22+) or on a monatomic ion (Fe2+, O2-); otherwise it is a subscript
        # (MnO4- is permanganate, charge 1-)
        if d and (core[-1:].isdigit() or core[-1:] == ")" or re.fullmatch(r"[A-Z][a-z]?", core)):
            n = int(d)
        else:
            core, n = core + d, 1
        return parse_formula(core), n if sign == "+" else -n
    return parse_formula(s), 0


def species_mass(s: str) -> float:
    comp, _ = parse_species(s)
    return sum(ATOMIC_WEIGHTS[el] * n for el, n in comp.items())


def _rows_for(species: list[str]) -> list[dict]:
    rows = []
    for s in species:
        comp, q = parse_species(s)
        if not comp and s.strip() not in ELECTRON:
            raise FormulaError(f"Empty species '{s}'")
        d = dict(comp)
        if q:
            d[Q] = q
        rows.append(d)
    return rows


# ----------------------------------------------------------- oxidation states
_G1 = {"Li", "Na", "K", "Rb", "Cs", "Fr"}
_G2 = {"Be", "Mg", "Ca", "Sr", "Ba", "Ra"}
_FIXED_OTHER = {"Al": 3, "Zn": 2, "Ag": 1, "Cd": 2, "Sc": 3, "Ga": 3}


# common polyatomic ions: (composition, charge, fixed internal oxidation states or None to compute)
POLYATOMIC = [
    ({"Cr": 2, "O": 7}, -2, None), ({"S": 2, "O": 3}, -2, None), ({"C": 2, "O": 4}, -2, None),
    ({"C": 2, "H": 3, "O": 2}, -1, {"C": Fraction(0), "H": Fraction(1), "O": Fraction(-2)}),
    ({"H": 2, "P": 1, "O": 4}, -1, None), ({"H": 1, "P": 1, "O": 4}, -2, None), ({"P": 1, "O": 4}, -3, None),
    ({"H": 1, "C": 1, "O": 3}, -1, None), ({"H": 1, "S": 1, "O": 4}, -1, None),
    ({"S": 1, "O": 4}, -2, None), ({"S": 1, "O": 3}, -2, None), ({"C": 1, "O": 3}, -2, None),
    ({"Cr": 1, "O": 4}, -2, None), ({"Mn": 1, "O": 4}, -1, None),
    ({"Cl": 1, "O": 4}, -1, None), ({"Cl": 1, "O": 3}, -1, None), ({"Cl": 1, "O": 1}, -1, None),
    ({"Br": 1, "O": 3}, -1, None), ({"I": 1, "O": 3}, -1, None),
    ({"N": 1, "O": 3}, -1, None), ({"N": 1, "O": 2}, -1, None), ({"N": 1, "H": 4}, 1, None),
    ({"S": 1, "C": 1, "N": 1}, -1, {"S": Fraction(-2), "C": Fraction(4), "N": Fraction(-3)}),
    ({"C": 1, "N": 1}, -1, {"C": Fraction(2), "N": Fraction(-3)}),
    ({"O": 1, "H": 1}, -1, None),
]


def oxidation_sites(comp: dict[str, int], charge: int = 0, _depth: int = 0) -> dict[str, list] | None:
    """Oxidation states per atomic site: {element: [(atom count, state), …]}.

    Textbook rules first. If two or more elements stay unknown, split off common
    polyatomic ions (NO₃⁻, SO₄²⁻, NH₄⁺, CN⁻ …) and solve cation and ion separately,
    so NH₄NO₃ keeps its two nitrogens apart (−3 and +5) instead of averaging them."""
    direct = _ox_rules(comp, charge)
    if _depth > 2:
        return {el: [(comp[el], v)] for el, v in direct.items()} if direct is not None else None
    if direct is not None:
        # keep the simple answer unless splitting into known ions shows one element in two
        # different states (NH4NO3: N −3 and +5, not an average +1)
        if "C" in comp and "H" in comp:   # organic: report the average carbon state
            return {el: [(comp[el], v)] for el, v in direct.items()}
        split = _split_sites(comp, charge, _depth, monatomic_first=False)
        if split and any(len(v) > 1 for v in split.values()):
            return split
        return {el: [(comp[el], v)] for el, v in direct.items()}
    return _split_sites(comp, charge, _depth, monatomic_first=True)


def _split_sites(comp, charge, _depth, monatomic_first):
    # pass 1: salt of a single-element cation, e.g. Fe2(SO4)3 = 2 Fe³⁺ + 3 SO4²⁻
    # pass 2: any split whose parts can both be solved, e.g. NH4NO3 = NH4⁺ + NO3⁻
    for want_monatomic in ((True, False) if monatomic_first else (False,)):
        for ion, q, fixed in POLYATOMIC:
            if any(el not in comp for el in ion):
                continue
            kmax = min(comp[el] // n for el, n in ion.items())
            for k in range(kmax, 0, -1):
                rem = {el: comp[el] - k * ion.get(el, 0) for el in comp}
                rem = {el: v for el, v in rem.items() if v}
                if not rem or (want_monatomic and len(rem) != 1):
                    continue
                ion_ox = fixed or _ox_rules(ion, q)
                if ion_ox is None:
                    continue
                rem_sites = oxidation_sites(rem, charge - k * q, _depth + 1)
                if rem_sites is None:
                    continue
                sites = {el: list(v) for el, v in rem_sites.items()}
                for el, n in ion.items():
                    sites.setdefault(el, []).append((k * n, ion_ox[el]))
                return {el: _merge_sites(v) for el, v in sites.items()}
    return None


def _merge_sites(sites):
    acc: dict[Fraction, int] = {}
    for n, v in sites:
        acc[v] = acc.get(v, 0) + n
    return sorted(((n, v) for v, n in acc.items()), key=lambda t: t[1])


def oxidation_states(comp: dict[str, int], charge: int = 0) -> dict[str, Fraction] | None:
    """Average oxidation state per element (see oxidation_sites for per-site detail)."""
    sites = oxidation_sites(comp, charge)
    if sites is None:
        return None
    return {el: sum((Fraction(n) * v for n, v in s), Fraction(0)) / sum(n for n, _ in s)
            for el, s in sites.items()}


def _ox_rules(comp: dict[str, int], charge: int = 0) -> dict[str, Fraction] | None:
    """Textbook rules in priority order; the single remaining unknown is solved from the charge."""
    if not comp:
        return {}
    if len(comp) == 1:
        (el, n), = comp.items()
        return {el: Fraction(charge, n)}
    metals_only = all(el in _G1 | _G2 or el == "H" for el in comp)
    rules: list[tuple[str, int]] = []
    if "F" in comp:
        rules.append(("F", -1))
    for el in comp:
        if el in _G1:
            rules.append((el, 1))
        elif el in _G2:
            rules.append((el, 2))
        elif el in _FIXED_OTHER:
            rules.append((el, _FIXED_OTHER[el]))
    if "H" in comp:
        rules.append(("H", -1 if metals_only else 1))
    if "O" in comp and "F" not in comp:
        rules.append(("O", -2))
    for hal in ("Cl", "Br", "I"):
        if hal in comp and "O" not in comp and "F" not in comp:
            rules.append((hal, -1))
    for k in range(len(rules), -1, -1):
        fixed = {el: v for el, v in rules[:k] if el in comp}
        unknown = [el for el in comp if el not in fixed]
        total = sum(v * comp[el] for el, v in fixed.items())
        if len(unknown) == 1:
            u = unknown[0]
            return {**{el: Fraction(v) for el, v in fixed.items()}, u: Fraction(charge - total, comp[u])}
        if not unknown and total == charge:
            return {el: Fraction(v) for el, v in fixed.items()}
    return None


def _fmt_ox(x: Fraction) -> str:
    if x.denominator == 1:
        return f"{'+' if x > 0 else ''}{x.numerator}"
    return f"{'+' if x > 0 else ''}{x.numerator}/{x.denominator}"


def redox_audit(species: list[str], coeffs: list[int], nr: int) -> dict:
    """Electron bookkeeping for a balanced equation.

    Per element, atoms are tracked by oxidation-state site. When one side holds the element
    in a single state, every site on the other side is referenced to it — this counts the
    electrons in comproportionation (NH₄NO₃ → N₂O) and disproportionation (H₂O₂ → H₂O + O₂)
    that a net per-element sum would hide."""
    per_el: dict[str, dict] = {}
    undetermined, blind = [], set()
    for j, (s, c) in enumerate(zip(species, coeffs)):
        if c == 0 or s.strip() in ELECTRON:
            continue
        comp, q = parse_species(s)
        sites = oxidation_sites(comp, q)
        if sites is None:
            undetermined.append(s)
            blind.update(comp)
            continue
        side = "R" if j < nr else "P"
        for el, lst in sites.items():
            d = per_el.setdefault(el, {"R": {}, "P": {}})
            for n, v in lst:
                d[side][v] = d[side].get(v, 0) + c * n
    e_in = sum(c for s, c in zip(species[:nr], coeffs[:nr]) if s.strip() in ELECTRON)
    e_out = sum(c for s, c in zip(species[nr:], coeffs[nr:]) if s.strip() in ELECTRON)
    changes = []
    lost = gained = Fraction(0)
    for el, d in per_el.items():
        if el in blind or set(d["R"]) == set(d["P"]):
            continue
        R, P = d["R"], d["P"]
        if len(P) == 1:               # everything ends in one state: reference reactant sites to it
            t = next(iter(P))
            el_lost = sum(n * max(t - v, 0) for v, n in R.items())
            el_gain = sum(n * max(v - t, 0) for v, n in R.items())
        elif len(R) == 1:             # everything starts in one state: reference product sites to it
            s0 = next(iter(R))
            el_lost = sum(n * max(v - s0, 0) for v, n in P.items())
            el_gain = sum(n * max(s0 - v, 0) for v, n in P.items())
        else:                         # many-to-many: only the net change is well defined
            net = sum(n * v for v, n in P.items()) - sum(n * v for v, n in R.items())
            el_lost, el_gain = max(net, 0), max(-net, 0)
        el_lost, el_gain = Fraction(el_lost), Fraction(el_gain)
        lost += el_lost
        gained += el_gain
        role = ("oxidized and reduced (" + ("comproportionation" if len(P) == 1 else "disproportionation") + ")"
                if el_lost and el_gain else "oxidized (loses e⁻)" if el_lost else "reduced (gains e⁻)")
        changes.append({"element": el, "from": [_fmt_ox(v) for v in sorted(R)], "to": [_fmt_ox(v) for v in sorted(P)],
                        "electrons": _fmt_ox(max(el_lost, el_gain)).lstrip("+"), "role": role,
                        "lost": _fmt_ox(el_lost).lstrip("+"), "gained": _fmt_ox(el_gain).lstrip("+")})
    return {
        "isRedox": bool(changes) or bool(e_in or e_out),
        "changes": changes,
        "electronsLost": _fmt_ox(lost).lstrip("+"),
        "electronsGained": _fmt_ox(gained).lstrip("+"),
        "freeElectronsIn": e_in, "freeElectronsOut": e_out,
        # electrons released by oxidation + free e⁻ consumed = electrons taken up by reduction + free e⁻ released
        "electronsBalanced": (lost + e_in == gained + e_out) if not undetermined else None,
        "undetermined": undetermined,
        "note": ("oxidation states could not be assigned for " + ", ".join(undetermined) +
                 " (more than one element left unknown); electron count skipped") if undetermined else None,
    }


# ------------------------------------------------------------------- solver
def _solve(parsed: list[dict], nr: int):
    """Integer nullspace of the (element + charge) × species matrix, products negated.

    Returns (free_cols, ints): ints is the smallest all-positive integer solution
    when the nullspace is one-dimensional, else None.
    """
    elements = sorted({el for p in parsed for el in p})
    n = len(parsed)
    rows = [[Fraction((1 if j < nr else -1) * p.get(el, 0)) for j, p in enumerate(parsed)]
            for el in elements]

    m = len(rows)
    pivot_cols = []
    r = 0
    for c in range(n):
        pivot = next((i for i in range(r, m) if rows[i][c] != 0), None)
        if pivot is None:
            continue
        rows[r], rows[pivot] = rows[pivot], rows[r]
        pv = rows[r][c]
        rows[r] = [x / pv for x in rows[r]]
        for i in range(m):
            if i != r and rows[i][c] != 0:
                f = rows[i][c]
                rows[i] = [a - f * b for a, b in zip(rows[i], rows[r])]
        pivot_cols.append(c)
        r += 1
        if r == m:
            break

    free_cols = [c for c in range(n) if c not in pivot_cols]
    if len(free_cols) != 1:
        return free_cols, None
    free = free_cols[0]
    coeffs = [Fraction(0)] * n
    coeffs[free] = Fraction(1)
    for i, pc in enumerate(pivot_cols):
        coeffs[pc] = -rows[i][free]
    if any(x <= 0 for x in coeffs):
        return free_cols, None
    lcm = reduce(lambda a, b: a * b // gcd(a, b), [x.denominator for x in coeffs])
    ints = [int(x * lcm) for x in coeffs]
    g = reduce(gcd, ints)
    return free_cols, [x // g for x in ints]


def _format(reactants, products, ints):
    nr = len(reactants)

    def side(names, cs):
        return " + ".join(f"{'' if c == 1 else str(c) + ' '}{s}" for c, s in zip(cs, names) if c)
    return side(reactants, ints[:nr]) + " → " + side(products, ints[nr:])


DIATOMIC = {"H", "N", "O", "F", "Cl", "Br", "I"}


def _elementary_modes(parsed, nr, max_species=12):
    """All minimal-support positive solutions (≥1 reactant, ≥1 product).

    Every valid balance of the full equation — every product mixture that conserves
    atoms and charge — is a non-negative combination of these."""
    idx = list(range(len(parsed)))
    if len(idx) > max_species:
        return []
    found: list[tuple[frozenset, list[int]]] = []
    for size in range(2, len(idx) + 1):
        for sub in combinations(idx, size):
            rs = [i for i in sub if i < nr]
            ps = [i for i in sub if i >= nr]
            if not rs or not ps or any(prev <= set(sub) for prev, _ in found):
                continue
            _, ints = _solve([parsed[i] for i in sub], len(rs))
            if ints is not None:
                full = [0] * len(parsed)
                for i, c in zip(sub, ints):
                    full[i] = c
                found.append((frozenset(sub), full))
    return [c for _, c in found]


def _reduce_ints(v):
    g = reduce(gcd, [x for x in v if x] or [1])
    return [x // g for x in v]


def _product_distribution(species, nr, coeffs):
    prods = [(s, c) for s, c in zip(species[nr:], coeffs[nr:]) if s.strip() not in ELECTRON]
    tot_mol = sum(c for _, c in prods) or 1
    masses = [(s, c * species_mass(s)) for s, c in prods]
    tot_m = sum(m for _, m in masses) or 1
    return ([{"formula": s, "molPct": round(100 * c / tot_mol, 2)} for s, c in prods],
            [{"formula": s, "massPct": round(100 * m / tot_m, 2)} for s, m in masses])


def _species_rows(reactants, products, coeffs):
    def row(s, c):
        comp, q = parse_species(s)
        return {"formula": s, "coefficient": c, "molarMass": round(species_mass(s), 3), "charge": q,
                "electron": s.strip() in ELECTRON}
    nr = len(reactants)
    return ([row(s, c) for s, c in zip(reactants, coeffs[:nr])],
            [row(s, c) for s, c in zip(products, coeffs[nr:])])


def balance_equation(equation: str) -> dict:
    """Balance by conservation only: every element, and total charge (electrons).

    Unique answer → coefficients + redox audit. Several independent reactions hidden
    in the equation → `underdetermined: True` with every elementary reaction and the
    family of mixtures they span (each mixture is a different product distribution).
    """
    reactants, products = _split_equation(equation)
    species = reactants + products
    if not reactants or not products:
        raise FormulaError("Need at least one reactant and one product")
    parsed = _rows_for(species)
    nr = len(reactants)
    free_cols, ints = _solve(parsed, nr)
    notes = [f"{s} is normally written {s}2" for s in species if s in DIATOMIC]
    if not free_cols:
        raise FormulaError("Cannot be balanced: no coefficients conserve every element and the charge. "
                           "Check formulas and charges" + ("; " + "; ".join(notes) if notes else "") + ".")
    if len(free_cols) == 1:
        if ints is None:
            raise FormulaError("Cannot be balanced with positive coefficients — a species is probably on the wrong side"
                               + ("; " + "; ".join(notes) if notes else "") + ".")
        r_rows, p_rows = _species_rows(reactants, products, ints)
        return {"underdetermined": False, "reactants": r_rows, "products": p_rows,
                "balanced": _format(reactants, products, ints),
                "coefficients": ints, "redox": redox_audit(species, ints, nr),
                "chargeBalanced": True, "notes": notes}
    return _family(reactants, products, parsed, len(free_cols), notes)


def combine(modes: list[list[int]], weights: list[int]) -> list[int]:
    v = [sum(w * m[j] for w, m in zip(weights, modes)) for j in range(len(modes[0]))]
    return _reduce_ints(v)


def _family(reactants, products, parsed, dim, notes):
    species = reactants + products
    nr = len(reactants)
    modes = _elementary_modes(parsed, nr)
    if not modes:
        raise FormulaError("No combination of positive coefficients conserves every element and the charge "
                           "(the equation is under-determined but no sub-reaction balances on its own)"
                           + ("; " + "; ".join(notes) if notes else "") + ".")
    independent = []
    for m in modes:
        molp, massp = _product_distribution(species, nr, m)
        independent.append({"coefficients": m, "balanced": _format(reactants, products, m),
                            "redox": redox_audit(species, m, nr), "productMolPct": molp, "productMassPct": massp})
    # enumerate small-integer mixtures (weights 0–4), distinct up to scaling
    seen, examples = set(), []
    k = len(modes)
    wmax = 4 if k <= 3 else 2
    for ws in _weight_grid(k, wmax):
        if sum(1 for w in ws if w) < 2:
            continue
        c = combine(modes, ws)
        key = tuple(c)
        if key in seen:
            continue
        seen.add(key)
        molp, massp = _product_distribution(species, nr, c)
        examples.append({"weights": ws, "coefficients": c, "balanced": _format(reactants, products, c),
                         "allSpeciesPresent": all(c), "productMolPct": molp, "productMassPct": massp})
        if len(examples) >= 60:
            break
    examples.sort(key=lambda e: (not e["allSpeciesPresent"], sum(e["coefficients"])))
    r_rows, p_rows = _species_rows(reactants, products, [0] * len(species))
    return {"underdetermined": True, "dimension": dim, "reactants": r_rows, "products": p_rows,
            "species": species, "independent": independent, "examples": examples, "notes": notes,
            "balanced": None,
            "explanation": (f"Atom and charge conservation leave {dim} independent reactions, so the product mixture is "
                            "not fixed by balancing: any non-negative combination of the elementary reactions below is "
                            "a valid balance. Which one happens is set by kinetics/selectivity, not by stoichiometry.")}


def _weight_grid(k, wmax):
    if k == 1:
        for w in range(wmax + 1):
            yield [w]
        return
    for w in range(wmax + 1):
        for rest in _weight_grid(k - 1, wmax):
            yield [w] + rest


def check_coefficients(species: list[str], nr: int, coeffs: list[int]) -> None:
    parsed = _rows_for(species)
    els = sorted({el for p in parsed for el in p})
    for el in els:
        tot = sum((1 if j < nr else -1) * c * p.get(el, 0) for j, (p, c) in enumerate(zip(parsed, coeffs)))
        if tot != 0:
            what = "charge" if el == Q else el
            raise FormulaError(f"Coefficients do not conserve {what} (off by {tot})")


def yield_analysis(equation: str, amounts_g: dict[str, float],
                   target: str | None = None,
                   actual_yield_g: float | None = None,
                   coefficients: list[int] | None = None) -> dict:
    """Limiting-reagent analysis. amounts_g maps reactant formula -> grams supplied.

    `coefficients` fixes one specific balance — needed when the equation is a mixture of
    independent reactions and the user has chosen a product distribution."""
    if coefficients:
        reactants_l, products_l = _split_equation(equation)
        species = reactants_l + products_l
        if len(coefficients) != len(species) or any(c < 0 for c in coefficients):
            raise FormulaError("Coefficients must be one non-negative integer per species")
        check_coefficients(species, len(reactants_l), coefficients)
        r_rows, p_rows = _species_rows(reactants_l, products_l, coefficients)
        bal = {"reactants": r_rows, "products": p_rows, "balanced": _format(reactants_l, products_l, coefficients)}
    else:
        bal = balance_equation(equation)
        if bal["underdetermined"]:
            raise FormulaError("Choose one balance (product mixture) first — this equation has many")
    reactants = [r for r in bal["reactants"] if r["coefficient"] > 0 and not r["electron"]]
    products = [p for p in bal["products"] if p["coefficient"] > 0 and not p["electron"]]

    if not amounts_g:
        raise FormulaError("Provide the mass of at least one reactant")

    moles = {}
    for r in reactants:
        f = r["formula"]
        if f in amounts_g and amounts_g[f] is not None and amounts_g[f] > 0:
            moles[f] = amounts_g[f] / r["molarMass"]
    if not moles:
        raise FormulaError("No supplied masses match the reactant formulas")

    extents = {f: moles[f] / next(r["coefficient"] for r in reactants if r["formula"] == f)
               for f in moles}
    limiting = min(extents, key=extents.get)
    extent = extents[limiting]

    if target is None:
        target = products[0]["formula"]
    tp = next((p for p in products if p["formula"] == target), None)
    if tp is None:
        raise FormulaError(f"Target '{target}' is not a product of this reaction")

    theo_mol = extent * tp["coefficient"]
    theo_g = theo_mol * tp["molarMass"]

    leftovers = []
    for r in reactants:
        f = r["formula"]
        if f in moles and f != limiting:
            used = extent * r["coefficient"]
            left = moles[f] - used
            leftovers.append({"formula": f, "excessMol": round(left, 5),
                              "excessGrams": round(left * r["molarMass"], 4)})

    out = {
        "balanced": bal["balanced"],
        "limitingReagent": limiting,
        "extentMol": round(extent, 6),
        "target": target,
        "theoreticalYieldMol": round(theo_mol, 6),
        "theoreticalYieldGrams": round(theo_g, 4),
        "allProducts": [{"formula": p["formula"], "mol": round(extent * p["coefficient"], 6),
                         "grams": round(extent * p["coefficient"] * p["molarMass"], 4)} for p in products],
        "excessReagents": leftovers,
        "suppliedMoles": {f: round(v, 6) for f, v in moles.items()},
    }
    if actual_yield_g is not None and actual_yield_g >= 0:
        out["actualYieldGrams"] = actual_yield_g
        out["percentYield"] = round(100.0 * actual_yield_g / theo_g, 2) if theo_g > 0 else None
    return out
