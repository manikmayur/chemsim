/* ChemSim — expansion modules: solutions, rxnlab, organic, coordination,
   polymers, nuclear, crystals, qual tests. Uses api/readouts/$ from labs.js. */

/* ============================ 07 SOLUTIONS ============================ */
async function initSolutions() {
  const sp = await api.get("/api/solutions/species");
  const sel = $("solSpecies"), bufSel = $("bufAcid"), titSel = $("titAnalyte");
  const gA = document.createElement("optgroup"); gA.label = "ACIDS";
  const gB = document.createElement("optgroup"); gB.label = "BASES";
  for (const a of sp.acids) gA.appendChild(new Option(`${a.name} (${a.formula})${a.pKa != null ? " pKa " + a.pKa : ""}`, "acid:" + a.id));
  for (const b of sp.bases) gB.appendChild(new Option(`${b.name} (${b.formula})${b.pKb != null ? " pKb " + b.pKb : ""}`, "base:" + b.id));
  sel.append(gA, gB);
  sel.value = "acid:acetic";
  for (const a of sp.acids.filter(a => !a.strong)) bufSel.add(new Option(`${a.name} · pKa ${a.pKa}`, a.id));
  bufSel.value = "acetic";
  for (const a of sp.acids) titSel.add(new Option(`${a.name} (acid)`, "acid:" + a.id));
  for (const b of sp.bases) titSel.add(new Option(`${b.name} (base)`, "base:" + b.id));
  titSel.value = "acid:acetic";

  const PH_COLORS = ["#e01e1e", "#e8541e", "#ef8a1e", "#f4b41e", "#e8d21e", "#a8c81e",
                     "#4faf50", "#2f9e77", "#1e8a9e", "#1e5fae", "#3a3aae", "#6a2a9e", "#8a1e8a", "#a01e6a", "#b01e4a"];

  async function updatePh() {
    const conc = Math.pow(10, +$("solConc").value);
    $("solConcOut").textContent = conc >= 0.01 ? conc.toFixed(3) + " M" : conc.toExponential(1) + " M";
    const [kind, id] = sel.value.split(":");
    try {
      const r = await api.post("/api/solutions/ph", { species: id, isAcid: kind === "acid", concentration_M: conc });
      readouts($("solPhReadouts"), [
        ["pH", r.pH, r.pH < 7 ? "neg" : "pos"],
        ["pOH", r.pOH],
        ["% DISSOCIATED", r.percentDissociated + " %"],
        ["[H⁺]", ChemCharts.fmt(r.H_conc) + " M"],
      ]);
      drawPhScale(r.pH, `${r.formula} ${conc >= 0.01 ? conc.toFixed(3) : conc.toExponential(1)} M`);
    } catch (e) { showError($("solPhReadouts"), e); }
  }

  function drawPhScale(ph, label) {
    const pct = Math.max(0, Math.min(ph, 14)) / 14 * 100;
    $("solPhScale").innerHTML = `
      <div style="position:relative;padding:26px 0 30px">
        <div style="display:flex;height:26px;border-radius:6px;overflow:hidden">
          ${PH_COLORS.map(c => `<div style="flex:1;background:${c}"></div>`).join("")}
        </div>
        <div style="position:absolute;top:0;left:${pct}%;transform:translateX(-50%);text-align:center">
          <span class="mono" style="color:var(--amber);font-size:13px;font-weight:600">▼ ${ph}</span>
        </div>
        <div style="position:absolute;bottom:6px;left:0;right:0;display:flex;justify-content:space-between" class="mono dim">
          <span>0</span><span>7 — neutral</span><span>14</span>
        </div>
        <div style="position:absolute;bottom:-14px;left:${pct}%;transform:translateX(-50%)" class="mono dim">${label}</div>
      </div>`;
  }

  async function updateBuffer() {
    $("bufHAOut").textContent = (+$("bufHA").value).toFixed(2) + " M";
    $("bufAOut").textContent = (+$("bufA").value).toFixed(2) + " M";
    try {
      const r = await api.post("/api/solutions/buffer", {
        acid: bufSel.value, conc_HA: +$("bufHA").value, conc_A: +$("bufA").value });
      readouts($("bufReadouts"), [
        ["BUFFER pH", r.pH, r.inRange ? "pos" : "neg"],
        ["pKa", r.pKa],
        ["CAPACITY β", r.bufferCapacity + " mol/(L·pH)"],
        ["RANGE", r.effectiveRange[0] + " – " + r.effectiveRange[1]],
      ]);
    } catch (e) { showError($("bufReadouts"), e); }
  }

  async function runTitration() {
    const [kind, id] = titSel.value.split(":");
    try {
      const r = await api.post("/api/solutions/titration", {
        analyte: id, analyteIsAcid: kind === "acid",
        analyteConc_M: +$("titConc").value, analyteVol_mL: +$("titVol").value,
        titrantConc_M: +$("titTitrant").value });
      ChemCharts.lineChart($("titChart"), {
        x: r.curve.map(p => p.vol_mL),
        series: [{ name: "pH", values: r.curve.map(p => p.pH), color: "#3987e5" }],
        xLabel: "titrant added (mL)",
      });
      $("titNote").textContent =
        `equivalence at ${r.equivalenceVol_mL} mL (pH ${r.equivalencePH})` +
        (r.halfEquivalencePH != null ? ` · half-equivalence pH ${r.halfEquivalencePH}` +
          (r.pKa_at_half != null ? ` ≈ pKa ${r.pKa_at_half}` : "") : "") +
        ` · titrant: ${r.titrant} — ${r.note}`;
    } catch (e) { $("titNote").textContent = "error: " + e.message; }
  }

  sel.onchange = updatePh; $("solConc").oninput = updatePh;
  [bufSel, $("bufHA"), $("bufA")].forEach(el => el.oninput = updateBuffer);
  $("titRun").onclick = runTitration;
  updatePh(); updateBuffer(); runTitration();

  const systems = await api.get("/api/solutions/buffer-systems");
  const bsSel = $("bsSel");
  systems.forEach(s => bsSel.add(new Option(`${s.name} · pKa ${s.pKa}`, s.id)));
  bsSel.value = "tris";

  async function runBufferSystem() {
    const ratio = Math.pow(10, +$("bsRatio").value);
    $("bsRatioOut").textContent = ratio >= 0.1 ? ratio.toFixed(2) : ratio.toExponential(1);
    try {
      const r = await api.post("/api/solutions/buffer-system", { system: bsSel.value, ratio });
      readouts($("bsReadouts"), [
        ["pH", r.pH, r.inRange ? "pos" : "neg"],
        ["USEFUL RANGE", r.usefulRange[0] + " – " + r.usefulRange[1]],
        ["COMPONENTS", `<span style="font-size:11px">${r.components}</span>`],
        ["USED FOR", `<span style="font-size:11px">${r.use}</span>`],
      ]);
    } catch (e) { showError($("bsReadouts"), e); }
  }
  bsSel.onchange = runBufferSystem;
  $("bsRatio").oninput = runBufferSystem;
  runBufferSystem();
}

/* ============================ 08 RXN LAB ============================ */
function initRxnLab() {
  const PRESETS = [
    { name: "N₂O₄ ⇌ 2NO₂  (Kc=0.0046 at 25 °C)", k: 0.0046,
      coeffs: { "N2O4": -1, "NO2": 2 }, init: { "N2O4": 0.1, "NO2": 0 } },
    { name: "H₂ + I₂ ⇌ 2HI  (Kc=50 at 448 °C)", k: 50,
      coeffs: { "H2": -1, "I2": -1, "HI": 2 }, init: { "H2": 1, "I2": 1, "HI": 0 } },
    { name: "PCl₅ ⇌ PCl₃ + Cl₂  (Kc=0.042 at 250 °C)", k: 0.042,
      coeffs: { "PCl5": -1, "PCl3": 1, "Cl2": 1 }, init: { "PCl5": 0.5, "PCl3": 0, "Cl2": 0 } },
    { name: "N₂ + 3H₂ ⇌ 2NH₃  (Kc=0.5, illustrative)", k: 0.5,
      coeffs: { "N2": -1, "H2": -3, "NH3": 2 }, init: { "N2": 1, "H2": 3, "NH3": 0 } },
    { name: "CH₃COOH + EtOH ⇌ ester + H₂O  (Kc=4)", k: 4,
      coeffs: { "AcOH": -1, "EtOH": -1, "Ester": 1, "H2O": 1 }, init: { "AcOH": 1, "EtOH": 1, "Ester": 0, "H2O": 0 } },
  ];
  const psel = $("icePreset");
  PRESETS.forEach((p, i) => psel.add(new Option(p.name, i)));

  function loadPreset() {
    const p = PRESETS[+psel.value];
    $("iceK").value = p.k;
    $("iceInits").innerHTML = Object.keys(p.coeffs).map(s => `
      <div class="amount-row">
        <span class="f">[${s}]₀ <span class="dim">(${p.coeffs[s] < 0 ? "reactant" : "product"})</span></span>
        <input type="number" class="mono ice-init" data-sp="${s}" value="${p.init[s]}" min="0" step="0.05">
      </div>`).join("");
  }

  async function runIce() {
    const p = PRESETS[+psel.value];
    const init = {};
    document.querySelectorAll(".ice-init").forEach(i => init[i.dataset.sp] = +i.value || 0);
    try {
      const r = await api.post("/api/rxnlab/ice", { Kc: +$("iceK").value, coefficients: p.coeffs, initial: init });
      readouts($("iceReadouts"), [
        ["SHIFT", r.shift.split(" ")[0], r.shift.startsWith("forward") ? "pos" : "neg"],
        ["EXTENT ξ", r.extent + " M"],
        ["Q INITIAL", r.Q_initial == null ? "0 / undefined" : ChemCharts.fmt(r.Q_initial)],
        ["Kc", ChemCharts.fmt(r.Kc)],
      ]);
      const items = [];
      for (const s of Object.keys(p.coeffs)) {
        items.push({ label: s + " ₀", value: r.initial[s], color: "#38404f" });
        items.push({ label: s + " eq", value: r.equilibrium[s], color: p.coeffs[s] < 0 ? "#e66767" : "#199e70" });
      }
      ChemCharts.barChart($("iceChart"), { items, xLabel: "mol/L" });
    } catch (e) { showError($("iceReadouts"), e); }
  }

  async function runRate() {
    try {
      const r = await api.post("/api/rxnlab/integrated", {
        order: +$("rlOrder").value, k: +$("rlK").value, A0: +$("rlA0").value, t_end: +$("rlT").value });
      ChemCharts.lineChart($("rlChart"), {
        x: r.time, series: [{ name: "[A]", values: r.concentration, color: "#3987e5" }], xLabel: "t",
      });
      $("rlNote").textContent = `${r.integratedLaw}  ·  t½ = ${r.halfLife}` +
        (r.halfLifeConstant ? " (constant — the signature of 1st order)" :
         " (depends on [A]₀ — how you tell this order apart)");
    } catch (e) { $("rlNote").textContent = "error: " + e.message; }
  }

  async function runArr() {
    $("arrEaOut").textContent = $("arrEa").value + " kJ/mol";
    $("arrAOut").textContent = $("arrA").value;
    try {
      const r = await api.post("/api/rxnlab/arrhenius", {
        Ea_kJ: +$("arrEa").value, A: Math.pow(10, +$("arrA").value), T_lo: 250, T_hi: 1500 });
      ChemCharts.lineChart($("arrChart"), {
        x: r.temperature, series: [{ name: "k", values: r.k.map(v => Math.log10(Math.max(v, 1e-30))), color: "#c98500" }],
        xLabel: "T (K)",
      });
      $("arrNote").textContent = `y-axis: log₁₀k · ${r.slope_note} · rule of thumb: near room temperature, +10 °C ≈ ×2–3 rate`;
    } catch (e) { $("arrNote").textContent = "error: " + e.message; }
  }

  async function runProfile() {
    $("epDHOut").textContent = ($("epDH").value > 0 ? "+" : "") + $("epDH").value + " kJ";
    $("epEaOut").textContent = $("epEa").value + " kJ";
    $("epEaCatOut").textContent = $("epEaCat").value + " kJ";
    const dH = +$("epDH").value, ea = +$("epEa").value, eaCat = +$("epEaCat").value;
    try {
      const [r1, r2] = await Promise.all([
        api.post("/api/rxnlab/energy-profile", { reactantEnergy: 0, productEnergy: dH, Ea_forward: Math.max(ea, Math.max(0, dH) + 5) }),
        api.post("/api/rxnlab/energy-profile", { reactantEnergy: 0, productEnergy: dH, Ea_forward: Math.max(eaCat, Math.max(0, dH) + 5) }),
      ]);
      ChemCharts.lineChart($("epChart"), {
        x: r1.curve.map(p => p.x),
        series: [
          { name: "uncatalyzed", values: r1.curve.map(p => p.E), color: "#e66767" },
          { name: "catalyzed", values: r2.curve.map(p => p.E), color: "#199e70" },
        ],
        xLabel: "reaction coordinate",
      });
      $("epNote").textContent =
        `${r1.exothermic ? "exothermic" : "endothermic"} · ΔH = ${r1.deltaH} kJ · Ea(fwd) ${r1.Ea_forward} kJ / Ea(rev) ${r1.Ea_reverse} kJ — ` +
        `a catalyst lowers BOTH barriers equally; it never moves ΔH or the equilibrium.`;
    } catch (e) { $("epNote").textContent = "error: " + e.message; }
  }

  psel.onchange = () => { loadPreset(); runIce(); };
  $("iceRun").onclick = runIce;
  ["rlOrder", "rlK", "rlA0", "rlT"].forEach(id => $(id).oninput = runRate);
  ["arrEa", "arrA"].forEach(id => $(id).oninput = runArr);
  ["epDH", "epEa", "epEaCat"].forEach(id => $(id).oninput = runProfile);
  loadPreset(); runIce(); runRate(); runArr(); runProfile();
}

/* ============================ 09 ORGANIC ============================ */
async function initOrganic() {
  const list = await api.get("/api/organic/mechanisms");
  const sel = $("orgMech");
  const groups = {};
  for (const m of list) (groups[m.category] = groups[m.category] || []).push(m);
  for (const [cat, ms] of Object.entries(groups)) {
    const g = document.createElement("optgroup");
    g.label = cat.toUpperCase();
    ms.forEach(m => g.appendChild(new Option(m.name, m.id)));
    sel.appendChild(g);
  }

  async function showMech() {
    const m = await api.get("/api/organic/mechanisms/" + sel.value);
    readouts($("orgMeta"), [
      ["CLASS", m.category],
      ["KINETICS", `<span style="font-size:11px">${m.rate.split("(")[0]}</span>`],
    ]);
    const gallery = (m.gallery || []).map(g => `
      <figure class="mol-fig">
        <img src="/api/structure?smiles=${encodeURIComponent(g.smiles)}&w=210&h=160" alt="${g.caption}" loading="lazy">
        <figcaption>${g.caption}</figcaption>
      </figure>`).join(`<span class="mol-arrow">→</span>`);
    $("orgMechCard").innerHTML = `
      <h3>${m.name}</h3>
      ${gallery ? `<div class="mol-gallery">${gallery}</div>` : ""}
      <div class="mech-steps">
        ${m.steps.map((s, i) => `<div class="mech-step"><span class="stepno">${i + 1}</span><p>${s}</p></div>`).join("")}
      </div>
      <div class="mech-grid">
        <div><h4 class="subhead">RATE LAW</h4><p class="mono" style="font-size:12.5px">${m.rate}</p></div>
        <div><h4 class="subhead">FAVOURED BY</h4><p>${m.favoured}</p></div>
        <div><h4 class="subhead">STEREOCHEMISTRY</h4><p>${m.stereochem}</p></div>
        <div><h4 class="subhead">EXAMPLE</h4><p class="mono" style="font-size:12.5px">${m.example}</p></div>
      </div>
      <p class="keyidea">💡 ${m.keyIdea}</p>`;
  }

  async function runHuckel() {
    $("huckNOut").textContent = $("huckN").value;
    const r = await api.post("/api/organic/huckel", {
      piElectrons: +$("huckN").value, cyclic: $("huckCyc").checked,
      planar: $("huckPla").checked, fullyConjugated: $("huckCon").checked });
    const col = r.verdict === "aromatic" ? "var(--good)" : r.verdict === "antiaromatic" ? "var(--danger)" : "var(--muted)";
    $("huckOut").innerHTML = `<b style="color:${col};font-size:15px">${r.verdict.toUpperCase()}</b><br>
      <span style="font-size:12px">${r.explanation}</span>`;
  }

  async function runDou() {
    const C = +$("douC").value, H = +$("douH").value;
    if (!C) return;
    const r = await api.post("/api/organic/unsaturation", { C, H, N: 0, X: 0 });
    $("douOut").innerHTML = r.valid
      ? `<b style="color:var(--amber)">DoU = ${r.degreesOfUnsaturation}</b> <span style="font-size:12px">— ${r.interpretation}</span>`
      : `<span style="color:var(--danger);font-size:12px">${r.message}</span>`;
  }

  async function runAlk() {
    const n = +$("alkN").value;
    $("alkNOut").textContent = "C" + n;
    const r = await api.get("/api/organic/alkane-isomers/" + n);
    $("alkOut").innerHTML = `<b style="color:var(--amber)">${r.formula}: ${r.constitutionalIsomers.toLocaleString()} isomer(s)</b>
      <span style="font-size:12px"> — same atoms, different skeletons.</span>`;
  }

  sel.onchange = showMech;
  ["huckN", "huckCyc", "huckPla", "huckCon"].forEach(id => $(id).oninput = runHuckel);
  ["douC", "douH"].forEach(id => $(id).oninput = runDou);
  $("alkN").oninput = runAlk;
  showMech(); runHuckel(); runDou(); runAlk();
}

/* ============================ 10 COORDINATION ============================ */
async function initCoordination() {
  const opts = await api.get("/api/coordination/options");
  const mSel = $("coMetal"), lSel = $("coLigand");
  for (const m of opts.metals) mSel.add(new Option(`${m.name} (${m.symbol}${"⁺".repeat(0)}${m.charge}+, d${m.d})`, m.id));
  const pairSet = new Set(opts.pairs.map(p => p.metal + "|" + p.ligand));

  function refreshLigands() {
    const cur = lSel.value;
    lSel.innerHTML = "";
    for (const l of opts.ligands) {
      if (pairSet.has(mSel.value + "|" + l.id))
        lSel.add(new Option(`${l.formula} — ${l.name} (${l.field} field)`, l.id));
    }
    if ([...lSel.options].some(o => o.value === cur)) lSel.value = cur;
  }

  async function build() {
    $("coMOut").textContent = Math.pow(10, +$("coM").value).toPrecision(2) + " M";
    $("coLOut").textContent = Math.pow(10, +$("coL").value).toPrecision(2) + " M";
    try {
      const r = await api.post("/api/coordination/build", {
        metal: mSel.value, ligand: lSel.value,
        metalConc_M: Math.pow(10, +$("coM").value), ligandConc_M: Math.pow(10, +$("coL").value) });
      readouts($("coReadouts"), [
        ["log Kf", r.logKf == null ? "—" : r.logKf],
        ["% METAL COMPLEXED", r.formationYieldPct == null ? "n/a" : r.formationYieldPct + " %",
         r.formationYieldPct > 50 ? "pos" : "neg"],
        ["GEOMETRY", `<span style="font-size:11px">${r.geometry.split("(")[0]}</span>`],
      ]);
      const c = r.cfse;
      const eArrow = n => n === 0 ? "" : n === 1 ? "↑" : "↑↓";
      const egBoxes = [0, 1].map(i => `<span class="dbox">${eArrow(Math.min(Math.max(c.eg - i, 0), 2) >= 1 ? (c.eg > i + 2 ? 2 : (c.eg - i > 2 ? 2 : (c.eg - i))) : 0)}</span>`);
      // simpler electron filling for display
      const fill = (n, boxes) => { const a = Array(boxes).fill(0);
        for (let e = 0; e < n; e++) a[e % boxes] += (e < boxes ? 1 : 1); return a.map(x => x === 0 ? "" : x === 1 ? "↑" : "↑↓"); };
      const t2g = fill(c.t2g, 3), eg = fill(c.eg, 2);
      $("coCard").innerHTML = `
        <div class="co-hero">
          <div class="co-swatch" style="background:${r.color};box-shadow:0 0 42px ${r.color}66"></div>
          <div>
            <h3 style="font-size:24px;margin:0">${r.formula}</h3>
            <p class="mono" style="color:var(--amber);margin:4px 0">${r.iupacName}</p>
            <p class="dim" style="margin:2px 0">${r.colorName} solution · ${r.geometry} · CN ${r.coordinationNumber} ·
              overall charge ${r.overallCharge > 0 ? "+" + r.overallCharge : r.overallCharge}</p>
          </div>
        </div>
        <div class="mech-grid" style="margin-top:14px">
          <div><h4 class="subhead">d-ORBITAL SPLITTING (octahedral model)</h4>
            <div class="dsplit">
              <div class="dlevel"><span class="dlbl">e<sub>g</sub></span>${eg.map(x => `<span class="dbox">${x}</span>`).join("")}</div>
              <div class="dgap mono dim">Δo ${r.fieldStrength} field</div>
              <div class="dlevel"><span class="dlbl">t<sub>2g</sub></span>${t2g.map(x => `<span class="dbox">${x}</span>`).join("")}</div>
            </div>
            <p class="dim" style="font-size:12px">d${r.dElectrons} · ${c.spinState} · CFSE = ${c.CFSE_delta_o} Δo ·
              ${c.unpairedElectrons} unpaired → ${c.magnetic}</p>
          </div>
          <div><h4 class="subhead">SPECTROCHEMICAL SERIES</h4>
            <p class="mono" style="font-size:11.5px;line-height:2">${r.spectrochemicalSeries.map(s =>
              s === r.ligand.formula || (r.ligand.formula === "en" && s === "en")
                ? `<b style="color:var(--amber);border:1px solid var(--amber-dim);border-radius:3px;padding:1px 4px">${s}</b>` : s).join(" < ")}</p>
            <p class="dim" style="font-size:12px">weak field ← → strong field</p>
          </div>
        </div>
        ${r.formationYieldPct != null ? `
        <div class="yield-meter"><h4 class="subhead" style="margin:12px 0 6px">FORMATION AT YOUR CONCENTRATIONS → ${r.formationYieldPct}% of the metal ends up complexed</h4>
          <div class="track"><div class="fill" style="width:${Math.min(r.formationYieldPct, 100)}%"></div></div></div>` : ""}
        <p class="keyidea">💡 ${r.note}</p>`;
    } catch (e) { $("coCard").innerHTML = `<p class="placeholder">${e.message}</p>`; }
  }

  function loadComplex(metalId, ligandId) {
    mSel.value = metalId;
    refreshLigands();
    lSel.value = ligandId;
    build();
    document.getElementById("coCard").scrollIntoView({ behavior: "smooth", block: "nearest" });
    highlightLib(metalId, ligandId);
  }

  function highlightLib(metalId, ligandId) {
    document.querySelectorAll("#coLib .cx-chip").forEach(chip =>
      chip.classList.toggle("active", chip.dataset.m === metalId && chip.dataset.l === ligandId));
  }

  function renderLibrary() {
    $("coLibCount").textContent = opts.pairs.length;
    // group chips by metal, in the metal-dropdown order
    const order = opts.metals.map(m => m.id);
    const sorted = [...opts.pairs].sort((a, b) =>
      order.indexOf(a.metal) - order.indexOf(b.metal));
    $("coLib").innerHTML = sorted.map(p => `
      <button class="cx-chip" data-m="${p.metal}" data-l="${p.ligand}"
        title="${p.metalName} + ${p.ligand} — ${p.colorName}${p.logKf != null ? ", log Kf " + p.logKf : ""}">
        <span class="cx-sw" style="background:${p.color}"></span>
        <span class="cx-f">${p.formula}</span>
      </button>`).join("");
    $("coLib").querySelectorAll(".cx-chip").forEach(chip =>
      chip.onclick = () => loadComplex(chip.dataset.m, chip.dataset.l));
  }

  mSel.onchange = () => { refreshLigands(); build(); highlightLib(mSel.value, lSel.value); };
  lSel.onchange = () => { build(); highlightLib(mSel.value, lSel.value); };
  $("coM").oninput = build; $("coL").oninput = build;
  $("coBuild").onclick = build;
  renderLibrary();
  refreshLigands(); build();
  highlightLib(mSel.value, lSel.value);
}

/* ============================ 11 POLYMERS ============================ */
async function initPolymers() {
  const list = await api.get("/api/polymers");
  const sel = $("polySel");
  list.forEach(p => sel.add(new Option(p.name, p.id)));

  async function run() {
    $("polyConvOut").textContent = (+$("polyConv").value).toFixed(1) + " %";
    try {
      const r = await api.post("/api/polymers/analyze", {
        polymer: sel.value, Mn: +$("polyMn").value || null, Mw: +$("polyMw").value || null,
        conversion_pct: +$("polyConv").value });
      const p = r.polymer;
      const rows = [];
      if (r.degreeOfPolymerization) rows.push(["DPn = Mn/M₀", r.degreeOfPolymerization]);
      if (r.dispersity_PDI) rows.push(["Đ (PDI) = Mw/Mn", r.dispersity_PDI, r.dispersity_PDI < 1.5 ? "pos" : ""]);
      if (r.carothers) rows.push(["CAROTHERS Xn", r.carothers.Xn, r.carothers.applies ? "pos" : "neg"]);
      readouts($("polyReadouts"), rows);
      $("polyCard").innerHTML = `
        <h3>${p.name}</h3>
        <div class="mech-grid">
          <div><h4 class="subhead">MONOMER</h4><p>${p.monomer}</p></div>
          <div><h4 class="subhead">MECHANISM</h4><p>${p.type}</p></div>
          <div><h4 class="subhead">FORMATION</h4><p class="mono" style="font-size:12.5px">${p.reaction}</p></div>
          <div><h4 class="subhead">REPEAT UNIT</h4><p class="mono" style="font-size:12.5px">${p.repeat} · M₀ = ${p.M0} g/mol</p></div>
          <div><h4 class="subhead">USED FOR</h4><p>${p.uses}</p></div>
        </div>
        ${r.chainNote ? `<p class="dim" style="font-size:13px">${r.chainNote} ${r.pdiNote ? "· " + r.pdiNote : ""}</p>` : ""}
        <p class="keyidea">💡 ${p.fact}</p>`;
      // Carothers curve client-side
      const ps = [], xns = [];
      for (let i = 0; i <= 120; i++) { const pv = 0.5 + 0.4995 * i / 120; ps.push(pv * 100); xns.push(1 / (1 - pv)); }
      ChemCharts.lineChart($("polyChart"), {
        x: ps, series: [{ name: "Xn", values: xns.map(v => Math.log10(v)), color: "#9085e9" }],
        xLabel: "conversion p (%)",
      });
      $("polyNote").textContent = `y-axis: log₁₀Xn · at p=${$("polyConv").value}% → Xn=${r.carothers ? r.carothers.Xn : "—"} · ` +
        (r.carothers && !r.carothers.applies ? "note: this polymer is chain-growth, Carothers applies to step-growth" :
         "this is why step-growth polymers demand brutally pure, complete reactions");
    } catch (e) { showError($("polyReadouts"), e); }
  }
  sel.onchange = run;
  ["polyMn", "polyMw", "polyConv"].forEach(id => $(id).oninput = run);
  $("polyRun").onclick = run;
  run();
}

/* ============================ 12 NUCLEAR ============================ */
async function initNuclear() {
  const data = await api.get("/api/nuclear/nuclides");
  const sel = $("nucSel");
  for (const n of data.nuclides)
    sel.add(new Option(`${n.symbol}-${n.A} · t½ ${n.halfLife} ${n.unit} · ${n.mode}`, n.id));
  sel.value = "c14";

  const els = await api.get("/api/nuclear/elements");
  const eSel = $("elSel");
  els.forEach(e => eSel.add(new Option(`${e.symbol} — ${e.name}`, e.symbol)));
  eSel.value = "F";

  async function runDecay() {
    try {
      const body = { nuclide: sel.value, N0: +$("nucN0").value || 1000 };
      if ($("nucT").value !== "") { body.elapsed = +$("nucT").value; body.elapsedUnit = $("nucUnit").value; }
      const r = await api.post("/api/nuclear/decay", body);
      const rows = [
        ["EQUATION", `<span style="font-size:12px">${r.equation}</span>`],
        ["HALF-LIFE", `${r.halfLife} ${r.unit}`],
        ["λ", ChemCharts.fmt(r.decayConstant_perS) + " /s"],
      ];
      if (r.elapsed) rows.push(
        ["HALF-LIVES PASSED", r.elapsed.halfLivesPassed],
        ["REMAINING", `${ChemCharts.fmt(r.elapsed.remaining)} (${ChemCharts.fmt(100 * r.elapsed.fractionRemaining)}%)`]);
      readouts($("nucReadouts"), rows);
      ChemCharts.lineChart($("nucChart"), {
        x: r.curve.map(p => p.t),
        series: [{ name: "N(t)", values: r.curve.map(p => p.N), color: "#199e70" }],
        xLabel: `t (${r.curveUnit})`,
      });
      const md = r.modeDetail;
      $("nucMode").innerHTML = `
        <h3>${r.nuclide} — ${r.mode}</h3>
        ${md ? `<div class="mech-grid">
          <div><h4 class="subhead">PARTICLE</h4><p>${md.particle}</p></div>
          <div><h4 class="subhead">NUCLEUS CHANGE</h4><p class="mono">${md.change}</p></div>
          <div><h4 class="subhead">STOPPED BY</h4><p>${md.penetration}</p></div>
          <div><h4 class="subhead">HAZARD PROFILE</h4><p>${md.danger}</p></div>
        </div>` : ""}
        <p class="keyidea">💡 ${r.story}</p>`;
    } catch (e) { showError($("nucReadouts"), e); }
  }

  async function runDate() {
    $("cdPctOut").textContent = $("cdPct").value + " %";
    const r = await api.post("/api/nuclear/carbon-date", { percentRemaining: +$("cdPct").value });
    $("cdOut").innerHTML = `<b style="color:var(--amber);font-size:15px">≈ ${(+r.age_years).toLocaleString()} years old</b><br>
      <span style="font-size:12px">${r.halfLivesPassed} half-lives · era: ${r.era}</span>`;
  }

  function runElement() {
    const e = els.find(x => x.symbol === eSel.value);
    readouts($("elReadouts"), [
      ["ELECTRONEGATIVITY χ", e.electronegativity ?? "— (noble gas)"],
      ["IONIZATION ENERGY", e.ionizationEnergy_kJmol + " kJ/mol"],
      ["ELECTRON AFFINITY", e.electronAffinity_kJmol + " kJ/mol"],
      ["CHEM. POTENTIAL μ", e.chemicalPotential_eV != null ? e.chemicalPotential_eV + " eV" : "—"],
      ["HARDNESS η", e.hardness_eV != null ? e.hardness_eV + " eV" : "—"],
    ]);
    const withEn = els.filter(x => x.electronegativity != null);
    ChemCharts.barChart($("elChart"), {
      items: withEn.map(x => ({ label: x.symbol, value: x.electronegativity,
        color: x.symbol === eSel.value ? "#c98500" : "#3987e5" })),
      maxItems: 40, xLabel: "Pauling χ",
    });
  }

  [sel, $("nucN0"), $("nucT"), $("nucUnit")].forEach(el => el.oninput = runDecay);
  $("cdPct").oninput = runDate;
  eSel.oninput = runElement;
  runDecay(); runDate(); runElement();
}

/* ============================ 13 CRYSTALS ============================ */
async function initCrystals() {
  const lib = await api.get("/api/crystals/library");
  const mSel = $("cryMetal");
  lib.metals.forEach(m => mSel.add(new Option(`${m.name} — ${lib.structures.find(s => s.id === m.structure).name.split("(")[0]}`, m.id)));
  const rrC = $("rrCat"), rrA = $("rrAn");
  for (const ion of Object.keys(lib.ions)) {
    if (ion.includes("-")) rrA.add(new Option(ion, ion));
    else rrC.add(new Option(ion, ion));
  }
  rrC.value = "Na+"; rrA.value = "Cl-";

  function metalDef() { return lib.metals.find(m => m.id === mSel.value); }

  async function runDensity(resetA) {
    const m = metalDef();
    if (resetA) $("cryA").value = m.a_pm;
    const a = +$("cryA").value;
    $("cryAOut").textContent = a.toFixed(1) + " pm";
    try {
      const r = await api.post("/api/crystals/density", { metal: mSel.value, a_pm: a });
      readouts($("cryReadouts"), [
        ["ρ CALCULATED", r.density_calc + " g/cm³"],
        ["ρ MEASURED", r.density_measured + " g/cm³"],
        ["AGREEMENT", r.agreement_pct + " %", Math.abs(r.agreement_pct - 100) < 3 ? "pos" : "neg"],
        ["ATOM RADIUS", r.atomicRadius_pm + " pm"],
      ]);
      drawCell(m.structure, r);
      runBragg();
    } catch (e) { showError($("cryReadouts"), e); }
  }

  function drawCell(structure, r) {
    const s = lib.structures.find(x => x.id === structure);
    $("cryStructName").textContent = "— " + s.name;
    // 2.5-D cube: front face (0,0)-(160,160), back face offset (60,-45)
    const F = [[70, 250], [230, 250], [230, 90], [70, 90]];
    const B = F.map(([x, y]) => [x + 62, y - 46]);
    const edge = (a, b, dash) => `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="rgba(235,240,255,.5)" stroke-width="1.6" ${dash ? 'stroke-dasharray="4 4" opacity="0.55"' : ""}/>`;
    const atom = (x, y, rr, col) => `<circle cx="${x}" cy="${y}" r="${rr}" fill="${col}" stroke="rgba(0,0,0,.35)"/>`;
    let svg = "";
    // edges
    for (let i = 0; i < 4; i++) {
      svg += edge(F[i], F[(i + 1) % 4]);
      svg += edge(B[i], B[(i + 1) % 4], i === 0 || i === 3);
      svg += edge(F[i], B[i], i === 0);
    }
    const corners = [...F, ...B];
    const gold = "#ffb454", blue = "#3987e5", grey = "#9aa5ad";
    corners.forEach(([x, y]) => svg += atom(x, y, 13, grey));
    if (structure === "bcc") {
      const c = [(F[0][0] + B[2][0]) / 2, (F[0][1] + B[2][1]) / 2];
      svg += atom(c[0], c[1], 15, gold);
    }
    if (structure === "fcc" || structure === "diamond") {
      const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      [mid(F[0], F[2]), mid(B[0], B[2]), mid(F[0], B[1]), mid(F[3], B[2]),
       mid(F[0], B[3]), mid(F[1], B[2])].forEach(([x, y]) => svg += atom(x, y, 12, blue));
    }
    $("cryCell").innerHTML = `<svg viewBox="0 0 340 300" style="max-width:400px;display:block;margin:0 auto">${svg}</svg>`;
    $("cryFacts").innerHTML = `
      <div class="mech-grid">
        <div><h4 class="subhead">ATOMS / CELL</h4><p class="mono">Z = ${s.Z}</p></div>
        <div><h4 class="subhead">COORDINATION</h4><p class="mono">${s.coordination} nearest neighbours</p></div>
        <div><h4 class="subhead">PACKING</h4><p class="mono">${(s.packingFraction * 100).toFixed(1)}% of space filled · ${s.relation}</p></div>
        <div><h4 class="subhead">STACKING</h4><p>${s.layers}</p></div>
      </div>
      <p class="keyidea">💡 Real examples: ${s.example}. Density formula ${r.formula} — computed ${r.density_calc} vs measured ${r.density_measured} g/cm³.</p>`;
  }

  async function runBragg() {
    const lam = +$("cryLam").value;
    $("cryLamOut").textContent = lam + " pm" + (Math.abs(lam - 154) < 2 ? " (Cu Kα)" : Math.abs(lam - 71) < 2 ? " (Mo Kα)" : "");
    try {
      const r = await api.post("/api/crystals/bragg", {
        metal: mSel.value, plane: $("cryPlane").value.trim(), wavelength_pm: lam });
      readouts($("braggOut"), r.diffracts ? [
        ["d SPACING", r.d_pm + " pm"],
        ["θ", r.theta_deg + "°"],
        ["2θ (measured)", r.twoTheta_deg + "°", "pos"],
      ] : [["NO REFLECTION", "λ too long for this plane", "neg"]]);
    } catch (e) { showError($("braggOut"), e); }
  }

  async function runRR() {
    try {
      const r = await api.post("/api/crystals/radius-ratio", { cation: rrC.value, anion: rrA.value });
      $("rrOut").innerHTML = `<b style="color:var(--amber)">r₊/r₋ = ${r.ratio} → CN ${r.predictedCN}, ${r.geometry}</b><br>
        <span style="font-size:12px">predicted type: ${r.structureType}. ${r.realityCheck}</span>`;
    } catch (e) { $("rrOut").innerHTML = `<span style="color:var(--danger)">${e.message}</span>`; }
  }

  mSel.onchange = () => runDensity(true);
  $("cryA").oninput = () => runDensity(false);
  $("cryPlane").oninput = runBragg; $("cryLam").oninput = runBragg;
  rrC.onchange = runRR; rrA.onchange = runRR;
  runDensity(true); runRR();
}

/* ============================ 14 QUAL TESTS ============================ */
async function initQualTests() {
  const tests = await api.get("/api/qualtests");
  const cat = $("qtCat"), sel = $("qtSel");
  let flameAnim = null;

  function fillSel() {
    sel.innerHTML = "";
    const label = { flame: t => t.ion, gas: t => t.gas, ion: t => t.ion, organic: t => t.name };
    tests[cat.value].forEach((t, i) => sel.add(new Option(label[cat.value](t), i)));
  }

  function run() {
    const t = tests[cat.value][+sel.value];
    if (cat.value === "flame") {
      drawFlame(t.color);
      $("qtOut").innerHTML = card(t.ion, [
        ["FLAME COLOR", `${t.colorName}`],
        ["EMISSION", t.wavelength],
        ["SEEN IN", t.seen_in],
      ], t.why, null);
    } else {
      drawBench(cat.value, t);
      if (cat.value === "gas") {
        $("qtOut").innerHTML = card(t.gas, [["TEST", t.test], ["OBSERVATION", t.observation]], t.why, t.equation);
      } else if (cat.value === "ion") {
        $("qtOut").innerHTML = card(t.ion, [["REAGENT", t.reagent], ["OBSERVATION", t.observation]], t.why, t.equation);
      } else {
        $("qtOut").innerHTML = card(t.name, [["DETECTS", t.detects], ["PROCEDURE", t.procedure], ["OBSERVATION", t.observation]], t.why, t.equation);
      }
    }
  }

  function card(title, rows, why, eq) {
    return `<h3>${title}</h3>
      <div class="mech-grid">${rows.map(([k, v]) => `<div><h4 class="subhead">${k}</h4><p>${v}</p></div>`).join("")}</div>
      ${eq ? `<div class="oeq" style="margin:10px 0">${eq}</div>` : ""}
      <p class="keyidea">💡 ${why}</p>`;
  }

  function drawFlame(color) {
    if (flameAnim) cancelAnimationFrame(flameAnim);
    const cv = $("qtFlame"), ctx = cv.getContext("2d");
    const W = cv.width, H = cv.height;
    const parts = [];
    function frame() {
      ctx.fillStyle = "#0c0e13"; ctx.fillRect(0, 0, W, H);
      // burner
      ctx.fillStyle = "#3a4150";
      ctx.fillRect(W / 2 - 14, H - 62, 28, 52);
      ctx.fillRect(W / 2 - 34, H - 12, 68, 8);
      // loop wire
      ctx.strokeStyle = "#8a8f9c"; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.moveTo(W / 2 + 130, 40); ctx.lineTo(W / 2 + 8, H - 130); ctx.stroke();
      for (let i = 0; i < 5; i++)
        parts.push({ x: W / 2 + (Math.random() - 0.5) * 22, y: H - 66, vy: -(1.6 + Math.random() * 2.2),
                     r: 5 + Math.random() * 9, a: 0.95 });
      for (let i = parts.length - 1; i >= 0; i--) {
        const p = parts[i];
        p.y += p.vy; p.x += (Math.random() - 0.5) * 1.6; p.a -= 0.017; p.r *= 0.985;
        if (p.a <= 0) { parts.splice(i, 1); continue; }
        const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 2);
        g.addColorStop(0, color); g.addColorStop(1, "transparent");
        ctx.globalAlpha = p.a; ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r * 2, 0, Math.PI * 2); ctx.fill();
        ctx.globalAlpha = 1;
      }
      flameAnim = requestAnimationFrame(frame);
    }
    frame();
  }

  function drawBench(kind, t) {
    if (flameAnim) cancelAnimationFrame(flameAnim);
    const cv = $("qtFlame"), ctx = cv.getContext("2d");
    const W = cv.width, H = cv.height;
    ctx.fillStyle = "#0c0e13"; ctx.fillRect(0, 0, W, H);
    // test tube
    ctx.strokeStyle = "rgba(235,240,255,.5)"; ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(W / 2 - 26, 40); ctx.lineTo(W / 2 - 26, H - 70);
    ctx.arc(W / 2, H - 70, 26, Math.PI, 0, true);
    ctx.lineTo(W / 2 + 26, 40);
    ctx.stroke();
    // liquid colored by observation keywords
    const obs = (t.observation || "").toLowerCase();
    const color = obs.includes("milky") || obs.includes("white") ? "#e8eaea"
      : obs.includes("brick-red") || obs.includes("blood") || obs.includes("red") ? "#b03030"
      : obs.includes("blue-black") || obs.includes("blackens") || obs.includes("black") ? "#15181f"
      : obs.includes("silver mirror") ? "#c8ccd4"
      : obs.includes("green") ? "#3f9e50" : obs.includes("yellow") || obs.includes("cream") ? "#e8d25a"
      : obs.includes("brown") ? "#8a5a2b" : obs.includes("blue") ? "#3060c0" : "#4a5568";
    ctx.fillStyle = color; ctx.globalAlpha = 0.85;
    ctx.beginPath();
    ctx.moveTo(W / 2 - 23, H - 150); ctx.lineTo(W / 2 - 23, H - 70);
    ctx.arc(W / 2, H - 70, 23, Math.PI, 0, true);
    ctx.lineTo(W / 2 + 23, H - 150); ctx.closePath(); ctx.fill();
    ctx.globalAlpha = 1;
    // caption
    ctx.font = "13px 'IBM Plex Mono'"; ctx.fillStyle = "#b8b2a4"; ctx.textAlign = "center";
    ctx.fillText(t.observation.slice(0, 60), W / 2, 24);
    if ((t.observation || "").match(/fizz|pop|gas|smoke|bubbl/i)) {
      ctx.fillStyle = "rgba(255,255,255,.6)";
      for (let i = 0; i < 14; i++) {
        ctx.beginPath();
        ctx.arc(W / 2 + (Math.random() - 0.5) * 34, H - 90 - Math.random() * 60, 1.5 + Math.random() * 2.5, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  cat.onchange = () => { fillSel(); run(); };
  sel.onchange = run;
  $("qtRun").onclick = run;
  fillSel(); run();
}

/* ============================ 15 PERIODIC TABLE ============================ */
async function initPTable() {
  const data = await api.get("/api/elements");
  const els = data.elements;
  const cats = data.categories;
  const grid = $("ptable");

  // hover tooltip element
  let tip = document.querySelector(".pt-tip");
  if (!tip) { tip = document.createElement("div"); tip.className = "pt-tip"; document.body.appendChild(tip); }

  const phaseColor = { solid: "#7bbf7b", liquid: "#4ab0d9", gas: "#e8a13c", unknown: "#8a8f9c" };
  const blockColor = { s: "#e8663c", p: "#4a90d9", d: "#e2c14a", f: "#d06fb0" };

  function seqColor(v, lo, hi) {
    if (v == null) return "#3a4150";
    const t = Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
    // amber sequential ramp on the dark surface
    const c1 = [42, 52, 66], c2 = [255, 180, 84];
    const mix = c1.map((a, i) => Math.round(a + (c2[i] - a) * t));
    return `rgb(${mix[0]},${mix[1]},${mix[2]})`;
  }

  function colorFor(e, mode) {
    if (mode === "category") return e.categoryColor;
    if (mode === "phase") return phaseColor[e.phase];
    if (mode === "block") return blockColor[e.block];
    if (mode === "electronegativity") return seqColor(e.electronegativity, 0.7, 4.0);
    if (mode === "ionizationEnergy_kJmol") return seqColor(e.ionizationEnergy_kJmol, 370, 2400);
    return e.categoryColor;
  }

  function textColor(bg) {
    // choose dark/light text by luminance of the tile color
    const m = bg.match(/\d+/g);
    if (!m) return "#0a0c10";
    const [r, g, b] = m.map(Number);
    return (0.299 * r + 0.587 * g + 0.114 * b) > 140 ? "#0a0c10" : "#f2ede2";
  }

  let selected = null;

  function render(mode) {
    grid.innerHTML = "";
    // group + period axis markers could go here; keep it clean for now
    for (const e of els) {
      const cell = document.createElement("div");
      cell.className = "pt-cell";
      cell.style.gridRow = e.gridRow;
      cell.style.gridColumn = e.gridCol;
      const bg = colorFor(e, mode);
      cell.style.background = bg;
      const fg = textColor(bg.startsWith("#") ? hexToRgb(bg) : bg);
      cell.style.color = fg;
      cell.innerHTML = `<span class="pt-z">${e.Z}</span>
        <span class="pt-sym">${e.symbol}</span>
        <span class="pt-mass">${typeof e.mass === "number" ? e.mass.toFixed(e.mass < 100 ? 2 : 1) : e.mass}</span>`;
      cell.onmouseenter = ev => showTip(e, ev);
      cell.onmousemove = ev => positionTip(ev);
      cell.onmouseleave = () => { tip.style.display = "none"; };
      cell.onclick = () => selectEl(e, cell);
      if (selected === e.Z) cell.classList.add("selected");
      grid.appendChild(cell);
    }
    renderLegend(mode);
  }

  function hexToRgb(hex) {
    const h = hex.replace("#", "");
    return `rgb(${parseInt(h.slice(0,2),16)},${parseInt(h.slice(2,4),16)},${parseInt(h.slice(4,6),16)})`;
  }

  function renderLegend(mode) {
    const box = $("ptLegend");
    if (mode === "category") {
      box.innerHTML = Object.entries(cats).map(([k, c]) =>
        `<span class="lg"><span class="sw" style="background:${c}"></span>${k}</span>`).join("");
    } else if (mode === "phase") {
      box.innerHTML = Object.entries(phaseColor).map(([k, c]) =>
        `<span class="lg"><span class="sw" style="background:${c}"></span>${k}</span>`).join("");
    } else if (mode === "block") {
      box.innerHTML = Object.entries(blockColor).map(([k, c]) =>
        `<span class="lg"><span class="sw" style="background:${c}"></span>${k}-block</span>`).join("");
    } else {
      const label = mode === "electronegativity" ? "electronegativity 0.7 → 4.0" : "ionization energy 370 → 2400 kJ/mol";
      box.innerHTML = `<span class="lg"><span class="sw" style="background:#2a3442"></span>low</span>
        <span class="lg"><span class="sw" style="background:#ffb454"></span>high</span>
        <span class="lg dim">${label}</span>`;
    }
  }

  function showTip(e, ev) {
    tip.innerHTML = `
      <div class="tip-sym">${e.symbol}</div>
      <div class="tip-name">${e.name} · Z ${e.Z}</div>
      <div class="tip-row"><span>mass</span><span>${e.mass}</span></div>
      <div class="tip-row"><span>category</span><span>${e.category}</span></div>
      <div class="tip-row"><span>config</span><span>${e.config}</span></div>
      <div class="tip-row"><span>electronegativity</span><span>${e.electronegativity ?? "—"}</span></div>
      <div class="tip-row"><span>phase (RT)</span><span>${e.phase}</span></div>`;
    tip.style.display = "block";
    positionTip(ev);
  }
  function positionTip(ev) {
    tip.style.left = Math.min(ev.clientX + 16, window.innerWidth - 280) + "px";
    tip.style.top = Math.min(ev.clientY + 14, window.innerHeight - 200) + "px";
  }

  function selectEl(e, cell) {
    selected = e.Z;
    grid.querySelectorAll(".pt-cell").forEach(c => c.classList.remove("selected"));
    cell.classList.add("selected");
    const P = (k, v, unit) => v == null || v === "" ? "" :
      `<div class="pt-prop"><div class="pk">${k}</div><div class="pv">${v}${unit || ""}</div></div>`;
    const detail = $("ptDetail");
    detail.hidden = false;
    detail.innerHTML = `
      <button class="pt-close" id="ptClose">×</button>
      <div class="pt-detail-head">
        <div class="pt-detail-tile" style="background:${e.categoryColor};color:${textColor(hexToRgb(e.categoryColor))}">
          <span class="dz">${e.Z}</span>
          <span class="dsym">${e.symbol}</span>
          <span class="dname">${e.name}</span>
          <span class="dmass">${e.mass}</span>
        </div>
        <div class="pt-detail-body">
          <h3>${e.name}</h3>
          <div class="dcat">${e.category} · ${e.block}-block · period ${e.period}${e.displayGroup ? " · group " + e.displayGroup : ""}</div>
          <div class="pt-props">
            ${P("Electron config", e.config)}
            ${P("Electronegativity (Pauling)", e.electronegativity ?? "—")}
            ${P("1st ionization energy", e.ionizationEnergy_kJmol, " kJ/mol")}
            ${P("Electron affinity", e.electronAffinity_kJmol, " kJ/mol")}
            ${P("Phase at room temp", e.phase)}
            ${P("Melting point", e.meltingPoint_K, " K")}
            ${P("Boiling point", e.boilingPoint_K, " K")}
            ${P("Density", e.density, e.phase === "gas" ? " g/L" : " g/cm³")}
            ${P("Oxidation states", e.oxidationStates.length ? e.oxidationStates.map(o => o > 0 ? "+" + o : o).join(", ") : "—")}
            ${P("Discovered", e.yearDiscovered)}
          </div>
        </div>
      </div>
      <div class="pt-detail-note">💡 ${e.note}</div>`;
    $("ptClose").onclick = () => { detail.hidden = true; selected = null; grid.querySelectorAll(".pt-cell").forEach(c => c.classList.remove("selected")); };
    detail.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  $("ptColorBy").onchange = () => render($("ptColorBy").value);
  render("category");
}

window.ChemLabs2 = { initSolutions, initRxnLab, initOrganic, initCoordination,
                     initPolymers, initNuclear, initCrystals, initQualTests, initPTable };
