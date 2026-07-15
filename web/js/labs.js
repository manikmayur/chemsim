/* ChemSim — lab modules: kinetics, equilibrium, electrochem, synthesis, stoich */

window.api = {
  async get(path) {
    const r = await fetch(path);
    if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
    return r.json();
  },
  async post(path, body) {
    const r = await fetch(path, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error((await r.json()).detail || r.statusText);
    return r.json();
  },
};

function readouts(el, pairs) {
  el.innerHTML = pairs.map(([k, v, cls]) =>
    `<div class="readout"><span class="k">${k}</span><span class="v ${cls || ""}">${v}</span></div>`).join("");
}
function showError(el, e) {
  el.innerHTML = `<div class="readout"><span class="k">ERROR</span><span class="v neg" style="font-size:12px">${e.message}</span></div>`;
}
const $ = id => document.getElementById(id);

/* ============================ KINETICS ============================ */
async function initKinetics() {
  const mechs = await api.get("/api/kinetics/mechanisms");
  const sel = $("kinMech"), eqSel = $("eqMech");
  for (const m of mechs) {
    sel.add(new Option(`${m.name} — ${m.nSpecies} sp / ${m.nReactions} rx`, m.id));
    eqSel.add(new Option(m.name, m.id));
  }
  const defaults = Object.fromEntries(mechs.map(m => [m.id, m.defaultX]));
  sel.onchange = () => { $("kinX").value = defaults[sel.value]; };
  eqSel.onchange = () => { $("eqX").value = defaults[eqSel.value]; };

  const bindRange = (rid, oid, f) => { $(rid).oninput = () => { $(oid).textContent = f($(rid).value); }; };
  bindRange("kinT", "kinTOut", v => `${v} K`);
  bindRange("kinP", "kinPOut", v => `${(+v).toFixed(1)} atm`);

  $("kinForm").onsubmit = async e => {
    e.preventDefault();
    const out = $("kinReadouts");
    readouts(out, [["STATUS", "integrating…"]]);
    try {
      const res = await api.post("/api/kinetics/simulate", {
        mechanism: sel.value,
        temperature_K: +$("kinT").value,
        pressure_atm: +$("kinP").value,
        composition: $("kinX").value,
        reactorType: $("kinReactor").value,
        t_end: +$("kinTend").value,
      });
      const ign = res.ignitionDelay_s;
      readouts(out, [
        ["IGNITION DELAY", ign ? ChemCharts.fmt(ign) + " s" : "no ignition"],
        ["PEAK T", res.peakT_K + " K"],
        ["FINAL T", res.finalT_K + " K"],
        ["MECHANISM", res.provenance.split("(")[0].trim()],
      ]);
      // top 6 species by peak value for readability
      const ranked = res.species.map((s, i) => ({
        name: s, values: res.moleFractions.map(row => row[i]),
        peak: Math.max(...res.moleFractions.map(row => row[i])),
      })).sort((a, b) => b.peak - a.peak).slice(0, 6);
      ChemCharts.lineChart($("kinChart"), {
        x: res.time_s, series: ranked, xLabel: "t (s)", logX: true,
      });
      ChemCharts.lineChart($("kinTempChart"), {
        x: res.time_s, series: [{ name: "T (K)", values: res.temperature_K, color: "#ffb454" }],
        xLabel: "t (s)", logX: true,
      });
    } catch (err) { showError(out, err); }
  };
  // auto-run once so the panel opens alive
  $("kinForm").dispatchEvent(new Event("submit"));
}

/* ============================ EQUILIBRIUM ============================ */
function initEquilibrium() {
  const bindRange = (rid, oid, f) => { $(rid).oninput = () => { $(oid).textContent = f($(rid).value); }; };
  bindRange("eqT", "eqTOut", v => `${v} K`);
  bindRange("eqP", "eqPOut", v => `${(+v).toFixed(1)} atm`);

  $("eqForm").onsubmit = async e => {
    e.preventDefault();
    const out = $("eqReadouts");
    readouts(out, [["STATUS", "minimizing G…"]]);
    try {
      const res = await api.post("/api/equilibrium", {
        mechanism: $("eqMech").value,
        temperature_K: +$("eqT").value,
        pressure_atm: +$("eqP").value,
        composition: $("eqX").value,
        mode: $("eqMode").value,
      });
      readouts(out, [
        [res.mode === "HP" ? "ADIABATIC FLAME T" : "EQUILIBRIUM T", res.T_K + " K"],
        ["PRESSURE", res.P_atm + " atm"],
        ["PROBLEM", res.modeLabel.split("—")[0].trim()],
      ]);
      ChemCharts.barChart($("eqChart"), {
        items: res.equilibrium.map(d => ({ label: d.species, value: d.X })),
        xLabel: "mole fraction",
      });
    } catch (err) { showError(out, err); }
  };
  $("eqForm").dispatchEvent(new Event("submit"));
}

/* ============================ ELECTROCHEM ============================ */
async function initElectrochem() {
  const halves = await api.get("/api/electrochem/half-reactions");
  const cat = $("cellCathode"), an = $("cellAnode");
  for (const h of halves) {
    const label = `${h.reaction}   (${h.E0 >= 0 ? "+" : ""}${h.E0.toFixed(3)} V)`;
    cat.add(new Option(label, h.id));
    an.add(new Option(label, h.id));
  }
  cat.value = "Cu2+/Cu"; an.value = "Zn2+/Zn";

  const metals = await api.get("/api/electrochem/plating-metals");
  for (const [k, m] of Object.entries(metals)) $("elMetal").add(new Option(m.name, k));

  const concOf = id => Math.pow(10, +$(id).value);
  const fmtM = v => (v >= 0.01 ? v.toFixed(2) : v.toExponential(1)) + " M";

  async function updateCell() {
    $("ccOut").textContent = fmtM(concOf("cellCc"));
    $("caOut").textContent = fmtM(concOf("cellCa"));
    $("cellTOut").textContent = $("cellT").value + " °C";
    try {
      const res = await api.post("/api/electrochem/cell", {
        cathode: cat.value, anode: an.value,
        concCathode: concOf("cellCc"), concAnode: concOf("cellCa"),
        temperature_C: +$("cellT").value,
      });
      readouts($("cellReadouts"), [
        ["E°cell", res.E0_cell.toFixed(3) + " V", res.E0_cell >= 0 ? "pos" : "neg"],
        ["E cell (Nernst)", res.E_cell.toFixed(3) + " V", res.E_cell >= 0 ? "pos" : "neg"],
        ["ΔG°", res.deltaG0_kJ + " kJ/mol", res.deltaG0_kJ <= 0 ? "pos" : "neg"],
        ["log₁₀ K", res.log10_K],
        ["ELECTRONS (n)", res.n_electrons],
      ]);
      $("cellNotation").textContent = res.cellDiagram + (res.note ? "  ·  " + res.note : "");
      drawCell(res);
      drawLadder(halves, cat.value, an.value);
    } catch (err) { showError($("cellReadouts"), err); }
  }
  [cat, an, $("cellCc"), $("cellCa"), $("cellT")].forEach(el => { el.oninput = updateCell; });

  function drawCell(res) {
    const a = res.anode, c = res.cathode;
    const spont = res.E_cell > 0;
    const mcol = { Zn: "#9aa5ad", Cu: "#b87333", Ag: "#d9d9d9", Au: "#f5c542", Pt: "#c8ccd4", Fe: "#8d8d8d",
                   Mg: "#c9d1d4", Al: "#cfd4d9", Ni: "#a8b0a0", Pb: "#8a8d91", Sn: "#c4c8cc", Cd: "#bfc5c9",
                   Co: "#b8a9c9", Cr: "#aeb3c2", Mn: "#d1a3c4", Hg: "#cfcfcf", Li: "#c0c0c0", K: "#c8c8c8",
                   Na: "#d0d0d0", Ca: "#d8d8d8" };
    $("cellDiagram").innerHTML = `
    <svg viewBox="0 0 560 300">
      <defs>
        <marker id="earrow" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="7" markerHeight="7" orient="auto">
          <path d="M0 0 L8 4 L0 8 Z" fill="#ffb454"/>
        </marker>
      </defs>
      <!-- wire + voltmeter -->
      <path d="M120 150 L120 60 L245 60" fill="none" stroke="#8a8f9c" stroke-width="3"/>
      <path d="M315 60 L440 60 L440 150" fill="none" stroke="#8a8f9c" stroke-width="3"/>
      <circle cx="280" cy="60" r="36" fill="#0a0c10" stroke="#ffb454" stroke-width="2"/>
      <text x="280" y="56" text-anchor="middle" font-family="IBM Plex Mono" font-size="14" font-weight="600" fill="#ffb454">${res.E_cell.toFixed(2)}V</text>
      <text x="280" y="74" text-anchor="middle" font-family="IBM Plex Mono" font-size="9" fill="#898781">${spont ? "GALVANIC" : "NEEDS DRIVING"}</text>
      ${spont ? `<path d="M132 70 L240 70" fill="none" stroke="#ffb454" stroke-width="1.6" stroke-dasharray="6 5" marker-end="url(#earrow)">
        <animate attributeName="stroke-dashoffset" from="22" to="0" dur="0.9s" repeatCount="indefinite"/></path>
      <path d="M320 70 L428 70" fill="none" stroke="#ffb454" stroke-width="1.6" stroke-dasharray="6 5" marker-end="url(#earrow)">
        <animate attributeName="stroke-dashoffset" from="22" to="0" dur="0.9s" repeatCount="indefinite"/></path>
      <text x="186" y="88" text-anchor="middle" font-size="10" font-family="IBM Plex Mono" fill="#ffb454">e⁻</text>
      <text x="374" y="88" text-anchor="middle" font-size="10" font-family="IBM Plex Mono" fill="#ffb454">e⁻</text>` : ""}
      <!-- beakers -->
      <g>
        <rect x="55" y="160" width="130" height="110" rx="8" fill="${a.color}" opacity="0.35"/>
        <rect x="55" y="160" width="130" height="110" rx="8" fill="none" stroke="rgba(235,240,255,.4)" stroke-width="2.5"/>
        <rect x="112" y="120" width="16" height="120" fill="${mcol[a.metal] || "#999"}" rx="2"/>
        <text x="120" y="292" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" fill="#e66767">ANODE — ${a.metal} (oxidation)</text>
        <text x="120" y="255" text-anchor="middle" font-family="IBM Plex Sans" font-size="11" fill="#f2ede2">${a.ion}</text>
      </g>
      <g>
        <rect x="375" y="160" width="130" height="110" rx="8" fill="${c.color}" opacity="0.35"/>
        <rect x="375" y="160" width="130" height="110" rx="8" fill="none" stroke="rgba(235,240,255,.4)" stroke-width="2.5"/>
        <rect x="432" y="120" width="16" height="120" fill="${mcol[c.metal] || "#999"}" rx="2"/>
        <text x="440" y="292" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" fill="#3987e5">CATHODE — ${c.metal} (reduction)</text>
        <text x="440" y="255" text-anchor="middle" font-family="IBM Plex Sans" font-size="11" fill="#f2ede2">${c.ion}</text>
      </g>
      <!-- salt bridge -->
      <path d="M170 190 L170 165 Q170 150 185 150 L375 150 Q390 150 390 165 L390 190"
            fill="none" stroke="#6b7280" stroke-width="16" stroke-linecap="round" opacity="0.85"/>
      <text x="280" y="142" text-anchor="middle" font-family="IBM Plex Mono" font-size="10" fill="#898781">SALT BRIDGE (KNO₃)</text>
      <text x="280" y="166" text-anchor="middle" font-size="10" font-family="IBM Plex Mono" fill="#cfd4d9">← anions · cations →</text>
    </svg>`;
  }

  function drawLadder(hs, catId, anId) {
    const min = -3.1, max = 3.0;
    $("potentialLadder").innerHTML = hs.map(h => {
      const frac0 = (0 - min) / (max - min), frac = (h.E0 - min) / (max - min);
      const left = Math.min(frac0, frac) * 100, width = Math.max(Math.abs(frac - frac0) * 100, 0.6);
      const cls = h.id === catId ? "sel-c" : h.id === anId ? "sel-a" : "";
      const col = h.id === catId ? "#3987e5" : h.id === anId ? "#e66767" : "#38404f";
      return `<div class="ladder-row ${cls}">
        <span class="e0">${h.E0.toFixed(3)}</span>
        <span class="ladder-bar-wrap"><span class="ladder-bar" style="left:${left}%;width:${width}%;background:${col}"></span></span>
        <span class="rx" title="${h.reaction}">${h.reaction}</span>
      </div>`;
    }).join("");
  }

  async function updateElectrolysis() {
    try {
      const res = await api.post("/api/electrochem/electrolysis", {
        metal: $("elMetal").value, current_A: +$("elI").value, time_s: +$("elT").value * 60,
      });
      const rows = [
        ["DEPOSITED", res.mass_g + " g"],
        ["CHARGE", ChemCharts.fmt(res.charge_C) + " C"],
        ["MOL e⁻", res.moles_electrons],
        ["HALF-REACTION", `<span style="font-size:11px">${res.halfReaction}</span>`],
      ];
      if (res.volume_L_at_25C != null) rows.splice(1, 0, ["GAS VOLUME", res.volume_L_at_25C + " L"]);
      readouts($("elReadouts"), rows);
    } catch (err) { showError($("elReadouts"), err); }
  }
  [$("elMetal"), $("elI"), $("elT")].forEach(el => { el.oninput = updateElectrolysis; });

  updateCell();
  updateElectrolysis();
}

/* ============================ SYNTHESIS ============================ */
async function initSynthesis() {
  const compounds = await api.get("/api/synthesis/compounds");
  compounds.sort((a, b) => a.name.localeCompare(b.name));
  const start = $("synStart"), target = $("synTarget"), explore = $("synExplore");
  for (const c of compounds) {
    start.add(new Option(`${c.name} (${c.formula})`, c.id));
    target.add(new Option(`${c.name} (${c.formula})`, c.id));
    explore.add(new Option(`${c.name}`, c.id));
  }
  start.value = "benzene"; target.value = "aspirin"; explore.value = "ethanol";

  $("synForm").onsubmit = async e => {
    e.preventDefault();
    const out = $("synReadouts"), view = $("synRoute");
    try {
      const res = await api.post("/api/synthesis/route", { start: start.value, target: target.value });
      if (!res.found) {
        readouts(out, [["ROUTE", "none found"]]);
        view.innerHTML = `<p class="placeholder">${res.message}</p>`;
        return;
      }
      readouts(out, [
        ["STEPS", res.steps.length],
        ["OVERALL YIELD", res.overallYieldPct + " %"],
        ["FROM 100 g BASIS", "≈ " + res.gramsPer100g + " g-equiv"],
      ]);
      view.innerHTML = `<div class="route-rows">` + res.steps.map((s, i) => `
        <div class="route-step">
          <div class="compound-card">
            ${s.fromCompound.smiles ? `<img class="cstruct" src="/api/structure?smiles=${encodeURIComponent(s.fromCompound.smiles)}&w=150&h=110" alt="" loading="lazy">` : ""}
            <div class="cname">${s.fromCompound.name}</div>
            <div class="cformula">${s.fromCompound.formula}</div>
          </div>
          <div class="route-arrow">
            <span class="rname">${i + 1}. ${s.name}</span>
            <span class="reag">${s.reagents}</span>
            <div class="shaft"></div>
            <span class="ryield">yield ≈ ${s.yieldPct}%</span>
            <span class="rcond">${s.conditions}</span>
          </div>
          <div class="compound-card">
            ${s.toCompound.smiles ? `<img class="cstruct" src="/api/structure?smiles=${encodeURIComponent(s.toCompound.smiles)}&w=150&h=110" alt="" loading="lazy">` : ""}
            <div class="cname">${s.toCompound.name}</div>
            <div class="cformula">${s.toCompound.formula}</div>
          </div>
        </div>`).join("") + `</div>
        <div class="route-overall">
          <span class="big">${res.overallYieldPct}%</span>
          <span class="note"><b>overall yield</b> — the per-step yields multiply
          (${res.steps.map(s => s.yieldPct + "%").join(" × ")}). ${res.note}</span>
        </div>`;
    } catch (err) { showError(out, err); }
  };

  explore.onchange = async () => {
    const rx = await api.get("/api/synthesis/reactions/" + explore.value);
    $("synExploreOut").innerHTML = rx.length
      ? rx.map(r => `<div class="explore-rx"><b>${r.name}</b> → <span class="to">${r.product.name}</span><br>
          <span class="dim">${r.reagents} · ~${Math.round(r.yield * 100)}%</span></div>`).join("")
      : `<div class="explore-rx dim">This library has no onward reactions from here — it's a terminal product.</div>`;
  };
  explore.onchange();
  $("synForm").dispatchEvent(new Event("submit"));
}

/* ============================ STOICHIOMETRY ============================ */
function initStoich() {
  let lastBalance = null;

  async function balance() {
    const out = $("stReadouts"), res = $("stResult");
    try {
      const bal = await api.post("/api/stoich/balance", { equation: $("stEq").value });
      lastBalance = bal;
      readouts(out, [["STATUS", "balanced ✓", "pos"]]);
      // amount inputs for each reactant
      $("stAmounts").innerHTML =
        `<h4 class="subhead" style="margin-top:6px">MASS SUPPLIED (g) — fill any</h4>` +
        bal.reactants.map(r => `
          <div class="amount-row">
            <span class="f">${r.formula} <span class="dim">(${r.molarMass} g/mol)</span></span>
            <input type="number" min="0" step="any" placeholder="g" data-formula="${r.formula}" class="mono st-amt">
          </div>`).join("") + `
        <div class="amount-row">
          <span class="f">actual yield of ${bal.products[0].formula} <span class="dim">(optional)</span></span>
          <input type="number" min="0" step="any" placeholder="g" id="stActual" class="mono">
        </div>
        <button type="button" class="run" style="margin-top:10px" id="stYieldBtn">COMPUTE YIELD ▶</button>`;
      $("stYieldBtn").onclick = computeYield;
      res.innerHTML = `<div class="balanced-eq">${bal.balanced}</div>
        <table class="ledger"><thead><tr><th>species</th><th>coeff</th><th>molar mass</th><th>role</th></tr></thead><tbody>
        ${bal.reactants.map(r => `<tr><td class="mono">${r.formula}</td><td class="num">${r.coefficient}</td><td class="num">${r.molarMass}</td><td class="dim">reactant</td></tr>`).join("")}
        ${bal.products.map(p => `<tr><td class="mono">${p.formula}</td><td class="num">${p.coefficient}</td><td class="num">${p.molarMass}</td><td class="dim">product</td></tr>`).join("")}
        </tbody></table>`;
    } catch (err) { showError(out, err); $("stAmounts").innerHTML = ""; }
  }

  async function computeYield() {
    const out = $("stReadouts");
    const amounts = {};
    document.querySelectorAll(".st-amt").forEach(inp => {
      if (inp.value && +inp.value > 0) amounts[inp.dataset.formula] = +inp.value;
    });
    if (!Object.keys(amounts).length) { showError(out, new Error("enter at least one reactant mass")); return; }
    try {
      const y = await api.post("/api/stoich/yield", {
        equation: $("stEq").value, amounts_g: amounts,
        actualYield_g: $("stActual").value ? +$("stActual").value : null,
      });
      const rows = [
        ["LIMITING REAGENT", y.limitingReagent, "neg"],
        ["THEORETICAL YIELD", y.theoreticalYieldGrams + " g " + y.target],
        ["", y.theoreticalYieldMol + " mol"],
      ];
      if (y.percentYield != null) rows.push(["PERCENT YIELD", y.percentYield + " %", y.percentYield > 100 ? "neg" : "pos"]);
      readouts(out, rows);
      // rebuild ledger with limiting highlight + excess info
      const excess = Object.fromEntries((y.excessReagents || []).map(x => [x.formula, x]));
      const res = $("stResult");
      res.innerHTML = `<div class="balanced-eq">${y.balanced}</div>
        <table class="ledger"><thead><tr><th>reactant</th><th>supplied (mol)</th><th>left over (g)</th></tr></thead><tbody>
        ${Object.entries(y.suppliedMoles).map(([f, mol]) => `
          <tr class="${f === y.limitingReagent ? "limiting" : ""}">
            <td class="mono">${f}</td><td class="num">${mol}</td>
            <td class="num">${f === y.limitingReagent ? "0 (all consumed)" : (excess[f] ? excess[f].excessGrams : "—")}</td>
          </tr>`).join("")}
        </tbody></table>
        <div class="yield-meter">
          <h4 class="subhead" style="margin:14px 0 6px">THEORETICAL → ${y.theoreticalYieldGrams} g ${y.target}
            ${y.percentYield != null ? " · ACTUAL CAPTURED " + y.percentYield + "%" : ""}</h4>
          <div class="track"><div class="fill" style="width:${Math.min(y.percentYield ?? 100, 100)}%"></div></div>
          ${y.percentYield > 100 ? `<p class="dim" style="font-size:12px">Over 100%? In a real lab that means wet or impure product — dry it and weigh again.</p>` : ""}
        </div>`;
    } catch (err) { showError(out, err); }
  }

  $("stForm").onsubmit = e => { e.preventDefault(); balance(); };
  balance();
}

window.ChemLabs = { initKinetics, initEquilibrium, initElectrochem, initSynthesis, initStoich };
