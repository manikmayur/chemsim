"""Stoichiometry engine: formula parsing, molar mass, equation balancing,
limiting reagent and yield calculations.

Atomic weights: IUPAC 2021 standard atomic weights (conventional values).
"""
from __future__ import annotations

import re
from fractions import Fraction
from math import gcd
from functools import reduce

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
    eq = equation.replace("→", "=").replace("->", "=").replace("=>", "=")
    if "=" not in eq:
        raise FormulaError("Equation must contain '=', '->' or '→'")
    left, right = eq.split("=", 1)

    def species(side: str) -> list[str]:
        out = []
        for tok in side.split("+"):
            tok = tok.strip()
            # drop state annotations (aq), (s), (l), (g)
            tok = re.sub(r"\((aq|s|l|g)\)", "", tok)
            # drop any leading numeric coefficient the user typed
            tok = re.sub(r"^\d+\s*", "", tok).strip()
            if tok:
                out.append(tok)
        return out

    return species(left), species(right)


def balance_equation(equation: str) -> dict:
    """Balance a chemical equation. Returns coefficients and formatted string.

    Method: build the element-by-species matrix and find the integer nullspace
    via exact Gaussian elimination over rationals.
    """
    reactants, products = _split_equation(equation)
    all_species = reactants + products
    if len(all_species) < 2:
        raise FormulaError("Need at least one reactant and one product")

    parsed = [parse_formula(s) for s in all_species]
    elements = sorted({el for p in parsed for el in p})

    # matrix: rows = elements, cols = species (products negated)
    n = len(all_species)
    rows = []
    for el in elements:
        row = []
        for j, p in enumerate(parsed):
            sign = 1 if j < len(reactants) else -1
            row.append(Fraction(sign * p.get(el, 0)))
        rows.append(row)

    # Gaussian elimination to reduced row echelon form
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
    if not free_cols:
        raise FormulaError("Equation cannot be balanced (no consistent coefficients)")
    if len(free_cols) > 1:
        raise FormulaError(
            "Equation is under-determined (it may be a sum of independent reactions); "
            "balance the reactions separately")

    free = free_cols[0]
    coeffs = [Fraction(0)] * n
    coeffs[free] = Fraction(1)
    for i, pc in enumerate(pivot_cols):
        coeffs[pc] = -rows[i][free]

    if any(x <= 0 for x in coeffs):
        raise FormulaError("Equation cannot be balanced with positive coefficients")

    lcm = reduce(lambda a, b: a * b // gcd(a, b), [x.denominator for x in coeffs])
    ints = [int(x * lcm) for x in coeffs]
    g = reduce(gcd, ints)
    ints = [x // g for x in ints]

    nr = len(reactants)
    fmt = " + ".join(f"{'' if c == 1 else str(c) + ' '}{s}" for c, s in zip(ints[:nr], reactants))
    fmt += " → "
    fmt += " + ".join(f"{'' if c == 1 else str(c) + ' '}{s}" for c, s in zip(ints[nr:], products))

    return {
        "reactants": [{"formula": s, "coefficient": c, "molarMass": round(molar_mass(s), 3)}
                      for s, c in zip(reactants, ints[:nr])],
        "products": [{"formula": s, "coefficient": c, "molarMass": round(molar_mass(s), 3)}
                     for s, c in zip(products, ints[nr:])],
        "balanced": fmt,
    }


def yield_analysis(equation: str, amounts_g: dict[str, float],
                   target: str | None = None,
                   actual_yield_g: float | None = None) -> dict:
    """Limiting-reagent analysis. amounts_g maps reactant formula -> grams supplied."""
    bal = balance_equation(equation)
    reactants = bal["reactants"]
    products = bal["products"]

    if not amounts_g:
        raise FormulaError("Provide the mass of at least one reactant")

    moles = {}
    for r in reactants:
        f = r["formula"]
        if f in amounts_g and amounts_g[f] is not None and amounts_g[f] > 0:
            moles[f] = amounts_g[f] / r["molarMass"]
    if not moles:
        raise FormulaError("No supplied masses match the reactant formulas")

    # extent of reaction each supplied reactant allows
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
        "excessReagents": leftovers,
        "suppliedMoles": {f: round(v, 6) for f, v in moles.items()},
    }
    if actual_yield_g is not None and actual_yield_g >= 0:
        out["actualYieldGrams"] = actual_yield_g
        out["percentYield"] = round(100.0 * actual_yield_g / theo_g, 2) if theo_g > 0 else None
    return out
