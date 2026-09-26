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
  ChemPicker.attach($("kinX"), { mode: "mixture", mechanism: () => sel.value,
                                 placeholder: "add a species: methane, oxygen, hydroxyl…" });
  ChemPicker.attach($("eqX"), { mode: "mixture", mechanism: () => eqSel.value,
                                placeholder: "add a species: methane, oxygen, hydroxyl…" });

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
        x: res.time_s, series: [{ name: "T (K)", values: res.temperature_K, color: "#9a3412" }],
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
          <path d="M0 0 L8 4 L0 8 Z" fill="#9a3412"/>
        </marker>
      </defs>
      <!-- wire + voltmeter -->
      <path d="M120 150 L120 60 L245 60" fill="none" stroke="#8a8f9c" stroke-width="3"/>
      <path d="M315 60 L440 60 L440 150" fill="none" stroke="#8a8f9c" stroke-width="3"/>
      <circle cx="280" cy="60" r="36" fill="#fffcf5" stroke="#9a3412" stroke-width="2"/>
      <text x="280" y="56" text-anchor="middle" font-family="IBM Plex Mono" font-size="14" font-weight="600" fill="#9a3412">${res.E_cell.toFixed(2)}V</text>
      <text x="280" y="74" text-anchor="middle" font-family="IBM Plex Mono" font-size="9" fill="#7d7263">${spont ? "GALVANIC" : "NEEDS DRIVING"}</text>
      ${spont ? `<path d="M132 70 L240 70" fill="none" stroke="#9a3412" stroke-width="1.6" stroke-dasharray="6 5" marker-end="url(#earrow)">
        <animate attributeName="stroke-dashoffset" from="22" to="0" dur="0.9s" repeatCount="indefinite"/></path>
      <path d="M320 70 L428 70" fill="none" stroke="#9a3412" stroke-width="1.6" stroke-dasharray="6 5" marker-end="url(#earrow)">
        <animate attributeName="stroke-dashoffset" from="22" to="0" dur="0.9s" repeatCount="indefinite"/></path>
      <text x="186" y="88" text-anchor="middle" font-size="10" font-family="IBM Plex Mono" fill="#9a3412">e⁻</text>
      <text x="374" y="88" text-anchor="middle" font-size="10" font-family="IBM Plex Mono" fill="#9a3412">e⁻</text>` : ""}
      <!-- beakers -->
      <g>
        <rect x="55" y="160" width="130" height="110" rx="8" fill="${a.color}" opacity="0.35"/>
        <rect x="55" y="160" width="130" height="110" rx="8" fill="none" stroke="rgba(60,45,30,.4)" stroke-width="2.5"/>
        <rect x="112" y="120" width="16" height="120" fill="${mcol[a.metal] || "#999"}" rx="2"/>
        <text x="120" y="292" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" fill="#c24b4b">ANODE — ${a.metal} (oxidation)</text>
        <text x="120" y="255" text-anchor="middle" font-family="IBM Plex Sans" font-size="11" fill="#2a241d">${a.ion}</text>
      </g>
      <g>
        <rect x="375" y="160" width="130" height="110" rx="8" fill="${c.color}" opacity="0.35"/>
        <rect x="375" y="160" width="130" height="110" rx="8" fill="none" stroke="rgba(60,45,30,.4)" stroke-width="2.5"/>
        <rect x="432" y="120" width="16" height="120" fill="${mcol[c.metal] || "#999"}" rx="2"/>
        <text x="440" y="292" text-anchor="middle" font-family="IBM Plex Mono" font-size="12" fill="#2f6db5">CATHODE — ${c.metal} (reduction)</text>
        <text x="440" y="255" text-anchor="middle" font-family="IBM Plex Sans" font-size="11" fill="#2a241d">${c.ion}</text>
      </g>
      <!-- salt bridge -->
      <path d="M170 190 L170 165 Q170 150 185 150 L375 150 Q390 150 390 165 L390 190"
            fill="none" stroke="#6b7280" stroke-width="16" stroke-linecap="round" opacity="0.85"/>
      <text x="280" y="142" text-anchor="middle" font-family="IBM Plex Mono" font-size="10" fill="#7d7263">SALT BRIDGE (KNO₃)</text>
      <text x="280" y="166" text-anchor="middle" font-size="10" font-family="IBM Plex Mono" fill="#cfd4d9">← anions · cations →</text>
    </svg>`;
  }

  function drawLadder(hs, catId, anId) {
    const min = -3.1, max = 3.0;
    $("potentialLadder").innerHTML = hs.map(h => {
      const frac0 = (0 - min) / (max - min), frac = (h.E0 - min) / (max - min);
      const left = Math.min(frac0, frac) * 100, width = Math.max(Math.abs(frac - frac0) * 100, 0.6);
      const cls = h.id === catId ? "sel-c" : h.id === anId ? "sel-a" : "";
      const col = h.id === catId ? "#2f6db5" : h.id === anId ? "#c24b4b" : "#b8ab95";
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
  ChemPicker.attach($("stEq"), { mode: "equation", placeholder: "search to add: iron, oxygen, potassium permanganate…" });
  let bal = null;          // last /balance response
  let chosen = null;       // coefficients in use for yields (unique balance, or the chosen mixture)
  let weights = [];        // mixture weights per independent reaction

  const gcd = (a, b) => b ? gcd(b, a % b) : Math.abs(a);
  const species = () => bal.reactants.concat(bal.products);
  const nr = () => bal.reactants.length;
  const fmtEq = c => {
    const side = (list, cs) => list.map((s, i) => [s.formula, cs[i]]).filter(([, k]) => k)
      .map(([f, k]) => `${k === 1 ? "" : k + " "}${f}`).join(" + ");
    return `${side(bal.reactants, c.slice(0, nr()))} → ${side(bal.products, c.slice(nr()))}`;
  };

  function redoxHTML(r) {
    if (!r) return "";
    if (!r.isRedox && r.undetermined && r.undetermined.length)
      return `<p class="redox-line">Redox status undetermined — ${r.note}.</p>`;
    if (!r.isRedox) return `<p class="redox-line">Not a redox reaction: no element changes oxidation state.</p>`;
    const ok = r.electronsBalanced;
    const free = (r.freeElectronsIn || r.freeElectronsOut)
      ? ` · free e⁻ ${r.freeElectronsIn ? "consumed " + r.freeElectronsIn : ""}${r.freeElectronsOut ? " released " + r.freeElectronsOut : ""}` : "";
    return `<div class="redox">
      ${r.changes.map(c => `<div class="redox-row"><b>${c.element}</b>
        <span class="mono">${c.from.join(", ") || "—"} → ${c.to.join(", ") || "—"}</span>
        <span class="${c.role.startsWith("oxid") ? "ox" : "red"}">${c.role}</span>
        <span class="mono dim">${c.electrons} e⁻</span></div>`).join("")}
      <div class="redox-check ${ok ? "ok" : ok === false ? "bad" : ""}">
        electrons lost ${r.electronsLost} ${ok ? "=" : "vs"} gained ${r.electronsGained}${free}
        ${ok ? "· redox balanced ✓" : ok === false ? "· NOT balanced" : ""}</div>
      ${r.note ? `<p class="hint">${r.note}</p>` : ""}
    </div>`;
  }

  function ledgerHTML(c) {
    const rows = species().map((s, i) => `<tr class="${c[i] === 0 ? "absent" : ""}">
      <td class="mono">${s.formula}</td><td class="num">${c[i]}</td><td class="num">${s.charge ? (s.charge > 0 ? "+" : "") + s.charge : "0"}</td>
      <td class="num">${s.electron ? "—" : s.molarMass}</td><td class="dim">${i < nr() ? "reactant" : "product"}${c[i] === 0 ? " (not formed / not used)" : ""}</td></tr>`).join("");
    return `<table class="ledger"><thead><tr><th>species</th><th>coeff</th><th>charge</th><th>molar mass</th><th>role</th></tr></thead>
      <tbody>${rows}</tbody></table>`;
  }

  function distributionHTML(c) {
    const prods = bal.products.map((p, i) => ({ f: p.formula, n: c[nr() + i], m: c[nr() + i] * p.molarMass, e: p.electron }))
      .filter(p => !p.e);
    const N = prods.reduce((a, p) => a + p.n, 0) || 1, M = prods.reduce((a, p) => a + p.m, 0) || 1;
    const colors = ["#9a3412", "#2f6db5", "#157a57", "#a86b00", "#6c5fc7", "#b8406f"];
    const bar = key => `<div class="dist-bar">${prods.map((p, i) => p[key] ? `<span style="flex:${p[key]};background:${colors[i % colors.length]}"
         title="${p.f}: ${(100 * p[key] / (key === "n" ? N : M)).toFixed(1)} %"></span>` : "").join("")}</div>`;
    return `<div class="dist">
      <div class="dist-legend">${prods.map((p, i) => `<span><span class="sw-inline" style="background:${colors[i % colors.length]}"></span>${p.f}
        <b>${(100 * p.n / N).toFixed(1)} mol%</b> · ${(100 * p.m / M).toFixed(1)} wt%</span>`).join("")}</div>
      <div class="dist-row"><span class="dim">by moles</span>${bar("n")}</div>
      <div class="dist-row"><span class="dim">by mass</span>${bar("m")}</div>
    </div>`;
  }

  function amountsPanel() {
    const rs = bal.reactants.filter((r, i) => !r.electron && chosen[i] > 0);
    const ps = bal.products.filter((p, i) => !p.electron && chosen[nr() + i] > 0);
    $("stAmounts").innerHTML =
      `<h4 class="subhead" style="margin-top:6px">MASS SUPPLIED (g) — fill any</h4>` +
      rs.map(r => `
        <div class="amount-row">
          <span class="f">${r.formula} <span class="dim">(${r.molarMass} g/mol)</span></span>
          <input type="number" min="0" step="any" placeholder="g" data-formula="${r.formula}" class="mono st-amt">
        </div>`).join("") + `
      <div class="amount-row"><span class="f">target product</span>
        <select id="stTarget" class="mono">${ps.map(p => `<option>${p.formula}</option>`).join("")}</select></div>
      <div class="amount-row">
        <span class="f">actual yield of target <span class="dim">(optional)</span></span>
        <input type="number" min="0" step="any" placeholder="g" id="stActual" class="mono">
      </div>
      <button type="button" class="run" style="margin-top:10px" id="stYieldBtn">COMPUTE YIELD ▶</button>`;
    $("stYieldBtn").onclick = computeYield;
  }

  async function balance() {
    const out = $("stReadouts"), res = $("stResult");
    try {
      bal = await api.post("/api/stoich/balance", { equation: $("stEq").value });
      if (!bal.underdetermined) {
        chosen = bal.coefficients;
        readouts(out, [["STATUS", "balanced ✓", "pos"],
                       ["CONSERVED", "atoms" + (species().some(s => s.charge || s.electron) ? " + charge" : ""), "pos"],
                       ["REDOX", bal.redox.isRedox ? (bal.redox.electronsBalanced ? "e⁻ balanced ✓" : "check") : "none", bal.redox.isRedox && bal.redox.electronsBalanced === false ? "neg" : "pos"]]);
        res.innerHTML = `<div class="balanced-eq">${bal.balanced}</div>${ledgerHTML(chosen)}
          <h4 class="subhead" style="margin:16px 0 8px">REDOX AUDIT · OXIDATION STATES</h4>${redoxHTML(bal.redox)}
          ${bal.notes && bal.notes.length ? `<p class="hint">Note: ${bal.notes.join("; ")}.</p>` : ""}`;
        amountsPanel();
        return;
      }
      renderFamily();
    } catch (err) { $("stAmounts").innerHTML = ""; showError(out, err); }
  }

  function renderFamily() {
    const k = bal.independent.length;
    weights = bal.examples.length ? bal.examples[0].weights.slice() : Array(k).fill(1);
    readouts($("stReadouts"), [["STATUS", `${k} independent reactions`, "neg"],
                               ["BALANCES", "infinitely many — pick a mixture"]]);
    $("stResult").innerHTML = `
      <p class="keyidea">${bal.explanation}</p>
      ${bal.notes && bal.notes.length ? `<p class="hint">Note: ${bal.notes.join("; ")}.</p>` : ""}
      <h4 class="subhead" style="margin:16px 0 8px">ELEMENTARY REACTIONS (every balance is a mix of these)</h4>
      <div class="indep">${bal.independent.map((r, i) => `
        <div class="indep-card">
          <div class="indep-head"><span class="mono">R${i + 1}</span> <span class="mono eq">${r.balanced}</span>
            <button type="button" class="linkish" data-only="${i}">use only R${i + 1}</button></div>
          ${redoxHTML(r.redox)}
        </div>`).join("")}</div>
      <h4 class="subhead" style="margin:18px 0 8px">MIX THEM — RELATIVE EXTENT OF EACH REACTION</h4>
      <div class="mix-sliders">${bal.independent.map((r, i) => `
        <label class="mix-s"><span class="mono">R${i + 1}</span>
          <input type="range" min="0" max="10" step="1" value="${weights[i]}" data-w="${i}">
          <span class="mono" id="stW${i}">${weights[i]}</span></label>`).join("")}</div>
      <div id="stMix"></div>
      <h4 class="subhead" style="margin:18px 0 8px">ALL SMALL-INTEGER BALANCES <span class="dim">(click one to use it)</span></h4>
      <div class="mix-table-wrap"><table class="ledger mix-table">
        <thead><tr><th>mix</th><th>balanced equation</th>${bal.products.filter(p => !p.electron).map(p => `<th>${p.formula}<br><span class="dim">mol% · wt%</span></th>`).join("")}</tr></thead>
        <tbody>${bal.examples.map((e, j) => `<tr data-ex="${j}" class="${e.allSpeciesPresent ? "" : "partial"}">
          <td class="mono">${e.weights.map((w, i) => w ? `${w}·R${i + 1}` : "").filter(Boolean).join(" + ")}</td>
          <td class="mono">${e.balanced}</td>
          ${e.productMolPct.map((m, i) => `<td class="num">${m.molPct} · ${e.productMassPct[i].massPct}</td>`).join("")}
        </tr>`).join("")}</tbody></table></div>`;
    const res = $("stResult");
    res.querySelectorAll("[data-w]").forEach(inp => inp.oninput = () => {
      weights[+inp.dataset.w] = +inp.value; $("stW" + inp.dataset.w).textContent = inp.value; updateMix();
    });
    res.querySelectorAll("[data-only]").forEach(b => b.onclick = () => {
      weights = weights.map((_, i) => i === +b.dataset.only ? 1 : 0); syncSliders(); updateMix();
    });
    res.querySelectorAll("tr[data-ex]").forEach(tr => tr.onclick = () => {
      weights = bal.examples[+tr.dataset.ex].weights.slice(); syncSliders(); updateMix();
      $("stMix").scrollIntoView({ block: "nearest", behavior: "smooth" });
    });
    updateMix();
  }

  function syncSliders() {
    weights.forEach((w, i) => {
      const inp = document.querySelector(`#stResult [data-w="${i}"]`);
      if (inp) { inp.value = w; $("stW" + i).textContent = w; }
    });
  }

  function updateMix() {
    const modes = bal.independent.map(r => r.coefficients);
    let c = modes[0].map((_, j) => modes.reduce((a, m, i) => a + weights[i] * m[j], 0));
    if (c.every(x => x === 0)) {
      $("stMix").innerHTML = `<p class="placeholder">Set at least one reaction above zero.</p>`;
      $("stAmounts").innerHTML = ""; chosen = null; return;
    }
    const g = c.filter(Boolean).reduce(gcd);
    c = c.map(x => x / g);
    chosen = c;
    const active = weights.map((w, i) => w ? `${w}·R${i + 1}` : "").filter(Boolean).join(" + ");
    $("stMix").innerHTML = `<div class="balanced-eq">${fmtEq(c)}</div>
      <p class="hint">= ${active}. A non-negative combination of balanced reactions conserves every atom, the charge and the electrons automatically.</p>
      ${distributionHTML(c)}${ledgerHTML(c)}`;
    amountsPanel();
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
        equation: $("stEq").value, amounts_g: amounts, target: $("stTarget").value,
        actualYield_g: $("stActual").value ? +$("stActual").value : null,
        coefficients: bal.underdetermined ? chosen : null,
      });
      const rows = [
        ["LIMITING REAGENT", y.limitingReagent, "neg"],
        ["THEORETICAL YIELD", y.theoreticalYieldGrams + " g " + y.target],
        ["", y.theoreticalYieldMol + " mol"],
      ];
      if (y.percentYield != null) rows.push(["PERCENT YIELD", y.percentYield + " %", y.percentYield > 100 ? "neg" : "pos"]);
      readouts(out, rows);
      const excess = Object.fromEntries((y.excessReagents || []).map(x => [x.formula, x]));
      const box = bal.underdetermined ? $("stYieldBox") || (() => {
        const d = document.createElement("div"); d.id = "stYieldBox"; $("stMix").after(d); return d; })() : $("stResult");
      box.innerHTML = `${bal.underdetermined ? "" : `<div class="balanced-eq">${y.balanced}</div>`}
        <h4 class="subhead" style="margin:14px 0 6px">YIELD FOR ${bal.underdetermined ? "THIS MIXTURE" : "THIS REACTION"}</h4>
        <table class="ledger"><thead><tr><th>reactant</th><th>supplied (mol)</th><th>left over (g)</th></tr></thead><tbody>
        ${Object.entries(y.suppliedMoles).map(([f, mol]) => `
          <tr class="${f === y.limitingReagent ? "limiting" : ""}">
            <td class="mono">${f}</td><td class="num">${mol}</td>
            <td class="num">${f === y.limitingReagent ? "0 (all consumed)" : (excess[f] ? excess[f].excessGrams : "—")}</td>
          </tr>`).join("")}
        </tbody></table>
        <table class="ledger" style="margin-top:10px"><thead><tr><th>product</th><th>theoretical (mol)</th><th>theoretical (g)</th></tr></thead><tbody>
        ${y.allProducts.map(p => `<tr><td class="mono">${p.formula}</td><td class="num">${p.mol}</td><td class="num">${p.grams}</td></tr>`).join("")}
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
