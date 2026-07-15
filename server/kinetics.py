"""Reaction kinetics and equilibrium, powered by Cantera.

Mechanisms are the validated files that ship with Cantera:
  - gri30.yaml : GRI-Mech 3.0 (natural-gas combustion, 53 species / 325 reactions)
  - h2o2.yaml  : hydrogen–oxygen sub-mechanism
These are peer-reviewed, widely used kinetic mechanisms — every rate constant
in the simulation traces back to published data.
"""
from __future__ import annotations

import math

import cantera as ct
import numpy as np

MECHANISMS = {
    "gri30": {
        "file": "gri30.yaml",
        "name": "GRI-Mech 3.0 (methane / natural gas combustion)",
        "description": "53 species, 325 reactions. The standard optimized mechanism for "
                       "natural-gas combustion (Smith et al., Berkeley/Stanford/SRI).",
        "defaultX": "CH4:1, O2:2, N2:7.52",
        "suggested": ["CH4", "O2", "CO2", "H2O", "CO", "OH", "H2", "NO", "CH3", "O"],
    },
    "h2o2": {
        "file": "h2o2.yaml",
        "name": "H2/O2 (hydrogen combustion)",
        "description": "Hydrogen–oxygen sub-mechanism of GRI-Mech 3.0.",
        "defaultX": "H2:2, O2:1, N2:3.76",
        "suggested": ["H2", "O2", "H2O", "OH", "H", "O", "HO2", "H2O2"],
    },
}


def list_mechanisms() -> list[dict]:
    out = []
    for mid, m in MECHANISMS.items():
        gas = _gas(mid)
        out.append({"id": mid, "name": m["name"], "description": m["description"],
                    "defaultX": m["defaultX"], "suggested": m["suggested"],
                    "nSpecies": gas.n_species, "nReactions": gas.n_reactions,
                    "species": gas.species_names})
    return out


_CACHE: dict[str, ct.Solution] = {}


def _gas(mech: str) -> ct.Solution:
    if mech not in MECHANISMS:
        raise ValueError(f"Unknown mechanism '{mech}'")
    if mech not in _CACHE:
        _CACHE[mech] = ct.Solution(MECHANISMS[mech]["file"])
    return _CACHE[mech]


def simulate(mech: str, temperature_k: float, pressure_atm: float,
             composition: str, reactor_type: str = "constant-pressure",
             t_end: float | None = None, species: list[str] | None = None) -> dict:
    """Integrate an ideal-gas reactor and return time histories.

    Uses adaptive stepping and a log-spaced sample grid so both the induction
    period and the fast ignition transient are resolved.
    """
    if not (250 <= temperature_k <= 3500):
        raise ValueError("Temperature must be between 250 and 3500 K")
    if not (0.01 <= pressure_atm <= 300):
        raise ValueError("Pressure must be between 0.01 and 300 atm")

    gas = _gas(mech)
    try:
        gas.TPX = temperature_k, pressure_atm * ct.one_atm, composition
    except Exception as e:
        raise ValueError(f"Bad composition '{composition}': {e}") from e

    if reactor_type == "constant-volume":
        reactor = ct.IdealGasReactor(gas)
    else:
        reactor = ct.IdealGasConstPressureReactor(gas)
    sim = ct.ReactorNet([reactor])

    if species:
        track = [s for s in species if s in gas.species_names]
    else:
        track = [s for s in MECHANISMS[mech]["suggested"] if s in gas.species_names]
    if not track:
        track = gas.species_names[: min(8, gas.n_species)]
    idx = [gas.species_index(s) for s in track]

    t_end = t_end or 1.0
    t_end = min(max(t_end, 1e-7), 100.0)

    # integrate with adaptive internal steps, sampling on a mixed grid
    n_samples = 300
    grid = np.unique(np.concatenate([
        [0.0],
        np.logspace(math.log10(max(t_end * 1e-5, 1e-9)), math.log10(t_end), n_samples // 2),
        np.linspace(t_end / n_samples, t_end, n_samples // 2),
    ]))

    times, temps, press, X = [], [], [], []
    ign_time, ign_T0 = None, reactor.T
    max_dTdt, t_at_max = 0.0, None
    last_T, last_t = reactor.T, 0.0

    for t in grid:
        if t > 0:
            try:
                sim.advance(t)
            except Exception:
                break
        times.append(sim.time)
        temps.append(reactor.T)
        press.append(reactor.thermo.P / ct.one_atm)
        X.append([float(reactor.thermo.X[i]) for i in idx])
        if sim.time > last_t:
            d = (reactor.T - last_T) / (sim.time - last_t)
            if d > max_dTdt:
                max_dTdt, t_at_max = d, sim.time
        last_T, last_t = reactor.T, sim.time

    # ignition delay: time of max dT/dt, if a real temperature excursion happened
    if max(temps) - ign_T0 > 200 and t_at_max:
        ign_time = t_at_max

    return {
        "mechanism": mech,
        "reactorType": reactor_type,
        "species": track,
        "time_s": [round(t, 10) for t in times],
        "temperature_K": [round(T, 2) for T in temps],
        "pressure_atm": [round(p, 4) for p in press],
        "moleFractions": [[round(x, 8) for x in row] for row in X],
        "ignitionDelay_s": ign_time,
        "finalT_K": round(temps[-1], 1),
        "peakT_K": round(max(temps), 1),
        "provenance": MECHANISMS[mech]["name"],
    }


def equilibrate(mech: str, temperature_k: float, pressure_atm: float,
                composition: str, mode: str = "TP") -> dict:
    """Chemical equilibrium via Gibbs minimization (Cantera).

    mode 'TP' holds T and P; mode 'HP' holds enthalpy and pressure —
    i.e. the adiabatic flame temperature problem.
    """
    if mode not in ("TP", "HP"):
        raise ValueError("mode must be 'TP' or 'HP'")
    gas = _gas(mech)
    try:
        gas.TPX = temperature_k, pressure_atm * ct.one_atm, composition
    except Exception as e:
        raise ValueError(f"Bad composition '{composition}': {e}") from e

    initial = {s: round(float(x), 6) for s, x in zip(gas.species_names, gas.X) if x > 1e-8}
    gas.equilibrate(mode)

    final = [{"species": s, "X": round(float(x), 8)}
             for s, x in zip(gas.species_names, gas.X) if x > 1e-6]
    final.sort(key=lambda d: -d["X"])

    return {
        "mechanism": mech,
        "mode": mode,
        "modeLabel": ("fixed temperature & pressure" if mode == "TP"
                      else "adiabatic (constant enthalpy & pressure) — flame temperature"),
        "initial": initial,
        "equilibrium": final[:15],
        "T_K": round(gas.T, 1),
        "P_atm": round(gas.P / ct.one_atm, 3),
        "enthalpy_kJ_per_kg": round(gas.enthalpy_mass / 1000, 1),
        "provenance": MECHANISMS[mech]["name"],
    }
