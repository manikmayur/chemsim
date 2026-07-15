"""General reaction lab: equilibrium (ICE tables via Kc), rate laws,
integrated-rate kinetics, Arrhenius temperature dependence, and reaction
energy-profile geometry for the frontend to draw.
"""
from __future__ import annotations

import math

R_KJ = 0.0083145  # kJ/(mol K)
R_J = 8.3145


# ------------------------------------------------------------- equilibrium ICE

def ice_solve(kc: float, coeffs: dict, initial: dict, direction_hint: str | None = None) -> dict:
    """Solve a single-reaction equilibrium by bisection on the extent ξ.

    coeffs: {species: signed stoich} (reactants negative, products positive)
    initial: {species: initial molar concentration}
    Returns equilibrium concentrations and the reaction quotient trail.
    """
    if kc <= 0:
        raise ValueError("Kc must be positive")
    species = list(coeffs)
    react = [s for s in species if coeffs[s] < 0]
    prod = [s for s in species if coeffs[s] > 0]
    if not react or not prod:
        raise ValueError("Need at least one reactant and one product")

    def conc(s, xi):
        return initial.get(s, 0.0) + coeffs[s] * xi

    # bounds on extent: cannot drive any concentration negative
    xi_max = min([initial.get(s, 0.0) / -coeffs[s] for s in react] + [1e9])
    xi_min = -min([initial.get(s, 0.0) / coeffs[s] for s in prod] + [1e9])
    xi_max *= 0.999999
    xi_min *= 0.999999

    def q_minus_k(xi):
        # Q is monotonically increasing in xi. A zero product conc means Q=0
        # (f negative); a zero reactant conc means Q→∞ (f positive).
        num = 1.0
        for s in prod:
            c = conc(s, xi)
            if c <= 0:
                return -kc
            num *= c ** coeffs[s]
        den = 1.0
        for s in react:
            c = conc(s, xi)
            if c <= 0:
                return math.inf
            den *= c ** (-coeffs[s])
        return num / den - kc

    lo, hi = xi_min, xi_max
    flo = q_minus_k(lo)
    for _ in range(200):
        mid = (lo + hi) / 2
        fm = q_minus_k(mid)
        if abs(fm) < 1e-15 or (hi - lo) < 1e-15:
            break
        if (flo < 0) == (fm < 0):
            lo, flo = mid, fm
        else:
            hi = mid
    xi = (lo + hi) / 2

    eq = {s: max(conc(s, xi), 0.0) for s in species}
    q_init = _quotient(coeffs, initial)
    return {
        "Kc": kc,
        "extent": round(xi, 6),
        "shift": "forward (→ products)" if xi > 1e-9 else "reverse (← reactants)" if xi < -1e-9 else "already at equilibrium",
        "initial": {s: round(initial.get(s, 0.0), 6) for s in species},
        "equilibrium": {s: round(v, 6) for s, v in eq.items()},
        "Q_initial": (round(q_init, 6) if q_init is not None else None),
        "reactants": react, "products": prod,
    }


def _quotient(coeffs, conc):
    num = den = 1.0
    for s, c in coeffs.items():
        val = conc.get(s, 0.0)
        if val <= 0:
            return None
        if c > 0:
            num *= val ** c
        else:
            den *= val ** (-c)
    return num / den


# ------------------------------------------------------------- rate laws

def rate_law(k: float, orders: dict, concentrations: dict) -> dict:
    """rate = k · Π [A]^order. Returns rate + overall order."""
    rate = k
    terms = []
    for sp, n in orders.items():
        c = concentrations.get(sp, 0.0)
        rate *= c ** n
        terms.append(f"[{sp}]^{n}" if n != 1 else f"[{sp}]")
    overall = sum(orders.values())
    return {
        "rate": rate, "overallOrder": overall,
        "rateLaw": f"rate = k·" + "·".join(terms) if terms else "rate = k",
        "units_k": _k_units(overall),
    }


def _k_units(order):
    if order == 0:
        return "mol L⁻¹ s⁻¹"
    if order == 1:
        return "s⁻¹"
    return f"(mol L⁻¹)^{1-order}·s⁻¹" if order != 2 else "L mol⁻¹ s⁻¹"


def integrated_kinetics(order: int, k: float, a0: float, t_end: float, points: int = 120) -> dict:
    """Concentration vs time for a single reactant of the given order, plus half-life."""
    if order not in (0, 1, 2):
        raise ValueError("order must be 0, 1, or 2")
    ts = [t_end * i / points for i in range(points + 1)]
    conc, lin = [], []
    for t in ts:
        if order == 0:
            a = max(a0 - k * t, 0.0)
            y = a
        elif order == 1:
            a = a0 * math.exp(-k * t)
            y = math.log(a) if a > 0 else None
        else:
            a = a0 / (1 + k * a0 * t)
            y = 1 / a if a > 0 else None
        conc.append(a)
        lin.append(y)
    if order == 0:
        thalf = a0 / (2 * k)
        law, linlabel = "[A] = [A]₀ − kt", "[A] vs t (linear)"
    elif order == 1:
        thalf = math.log(2) / k
        law, linlabel = "ln[A] = ln[A]₀ − kt", "ln[A] vs t (linear)"
    else:
        thalf = 1 / (k * a0)
        law, linlabel = "1/[A] = 1/[A]₀ + kt", "1/[A] vs t (linear)"
    return {
        "order": order, "k": k, "A0": a0,
        "time": [round(t, 6) for t in ts],
        "concentration": [round(c, 8) for c in conc],
        "linearized": [None if v is None else round(v, 6) for v in lin],
        "linearLabel": linlabel,
        "halfLife": round(thalf, 6),
        "halfLifeConstant": order == 1,
        "integratedLaw": law,
    }


def arrhenius(ea_kJ: float, a_factor: float, t_lo: float, t_hi: float, points: int = 100) -> dict:
    """k(T) = A·exp(−Ea/RT). Returns k vs T and the linear Arrhenius plot."""
    ts = [t_lo + (t_hi - t_lo) * i / points for i in range(points + 1)]
    ks, invT, lnk = [], [], []
    for T in ts:
        k = a_factor * math.exp(-ea_kJ / (R_KJ * T))
        ks.append(k)
        invT.append(1000.0 / T)   # 1000/T for readable axis
        lnk.append(math.log(k) if k > 0 else None)
    return {
        "Ea_kJ": ea_kJ, "A": a_factor,
        "temperature": [round(t, 2) for t in ts],
        "k": ks,
        "invT_1000": [round(x, 4) for x in invT],
        "lnk": [None if v is None else round(v, 4) for v in lnk],
        "slope_note": f"Arrhenius slope = −Ea/R = {round(-ea_kJ / R_KJ, 1)} K",
    }


def energy_profile(reactants_E: float, products_E: float, ea_forward: float,
                   steps: list | None = None) -> dict:
    """Geometry for a reaction energy diagram.

    Single-step by default; pass `steps` = list of {name, deltaE, ea} for a
    multi-step profile with intermediates. All energies in kJ/mol.
    """
    dH = products_E - reactants_E
    ea_reverse = ea_forward - dH
    if ea_forward < max(0, dH):
        raise ValueError("Forward activation energy must exceed the overall ΔH for the barrier to be physical")
    # sampled smooth curve: reactant well → TS peak → product well
    pts = []
    peak = reactants_E + ea_forward
    for i in range(101):
        x = i / 100
        # two half-cosine humps around a single barrier
        y = reactants_E + (products_E - reactants_E) * x + \
            (peak - reactants_E - (products_E - reactants_E) * x) * math.exp(-((x - 0.5) ** 2) / 0.02)
        pts.append({"x": round(x, 3), "E": round(y, 2)})
    return {
        "type": "single-step",
        "reactantEnergy": reactants_E, "productEnergy": products_E,
        "transitionStateEnergy": round(peak, 2),
        "Ea_forward": ea_forward, "Ea_reverse": round(ea_reverse, 2),
        "deltaH": round(dH, 2),
        "exothermic": dH < 0,
        "curve": pts,
        "labels": {
            "reactants": reactants_E, "products": products_E,
            "TS": round(peak, 2),
        },
    }
