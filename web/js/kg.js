/* ChemSim — Knowledge Graph panel.
   Search any species, read its dossier (composition, fabrication lineage with
   yields, analytical methods, spectra, crystal structures & potentials, sources),
   explore its neighbourhood, add facts, import from PubChem or a colleague's
   bundle, and export the graph as JSON-LD / Turtle. */

(function () {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const sub = f => esc(f || "").replace(/(\d+)/g, "<sub>$1</sub>");
  const pct = y => y == null ? "—" : (y * 100).toFixed(y >= 0.995 ? 1 : 0) + " %";
  const TYPE_COLOR = {
    Element: "#2f6db5", Molecule: "#157a57", Species: "#157a57", Ion: "#6c5fc7", Complex: "#b8406f",
    Nuclide: "#a86b00", Alloy: "#b5501f", EutecticSystem: "#b5501f", Polymer: "#2d7a2d", Material: "#b5501f",
    CrystalStructure: "#9a3412", Potential: "#7d7263", Process: "#c24b4b", AnalyticalMethod: "#4f463b",
    SpectralSignature: "#6c5fc7", Source: "#7d7263", Module: "#7d7263",
  };
  const TECH = { ir: "IR", raman: "Raman", nmr1h: "¹H NMR", nmr13c: "¹³C NMR", uv: "UV-Vis", ms: "MS", xrd: "XRD" };
  let inited = false, current = null, pending = null, searchTimer = null;
  const $ = id => document.getElementById(id);

  async function init() {
    if (inited) return;
    inited = true;
    refreshStats();
    const q = $("kgQ");
    q.addEventListener("input", () => { clearTimeout(searchTimer); searchTimer = setTimeout(runSearch, 150); });
    q.addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); runSearch(true); } });
    $("kgResults").addEventListener("click", e => {
      const it = e.target.closest("[data-id]"); if (it) show(it.dataset.id);
    });
    $("kgPcBtn").onclick = pubchem;
    $("kgPcQ").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); pubchem(); } });
    $("kgImport").onchange = importFile;
    $("kgFactKind").onchange = factFields;
    $("kgFactForm").onsubmit = submitFact;
    factFields();
    document.querySelectorAll("[data-kg-quick]").forEach(b => b.onclick = () => show(b.dataset.kgQuick));
    if (!current && !pending) show("cmp:aspirin");
  }

  async function refreshStats() {
    try {
      const s = await api.get("/api/kg/stats");
      const t = s.byType;
      $("kgStats").innerHTML = `
        <div class="readout"><span class="k">NODES</span><span class="v">${s.nodes}</span></div>
        <div class="readout"><span class="k">EDGES</span><span class="v">${s.edges}</span></div>
        <p class="hint">${Object.entries(t).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${v}`).join(" · ")}</p>
        <p class="hint">Your layer: ${s.userNodes} nodes, ${s.userEdges} edges${s.imports.length ? ` · ${s.imports.length} import(s)` : ""}</p>`;
    } catch (e) { $("kgStats").textContent = e.message; }
  }

  async function runSearch(openFirst) {
    const q = $("kgQ").value.trim();
    const box = $("kgResults");
    if (!q) { box.innerHTML = ""; return; }
    const types = $("kgType").value;
    const hits = await api.get(`/api/kg/search?limit=25&q=${encodeURIComponent(q)}${types ? "&types=" + types : ""}`);
    box.innerHTML = hits.length ? hits.map(h => `
      <div class="kg-hit" data-id="${esc(h.id)}">
        <span class="kg-dot" style="background:${TYPE_COLOR[h.type] || "#7d7263"}"></span>
        <span class="kg-hit-label">${esc(h.label)}</span>
        ${h.eqFormula ? `<span class="mono dim">${sub(h.eqFormula)}</span>` : ""}
        <span class="kg-hit-type">${esc(h.type)}</span>
      </div>`).join("") : `<p class="placeholder">Nothing found. Try PubChem below to learn it.</p>`;
    if (openFirst && hits[0]) show(hits[0].id);
  }

  async function show(id) {
    const card = $("kgNode");
    card.innerHTML = `<p class="placeholder">loading…</p>`;
    try {
      const d = await api.get("/api/kg/node?id=" + encodeURIComponent(id));
      current = d.node.id;
      render(d);
      drawGraph(current);
      $("kgFactSubject").value = current;
      try { history.replaceState(null, "", "#kg=" + encodeURIComponent(current)); } catch (e) { /* ignore */ }
    } catch (e) { card.innerHTML = `<p class="placeholder">${esc(e.message)}</p>`; }
  }

  function chip(id, label, type) {
    return `<a href="#" class="kg-chip" data-open="${esc(id)}" style="--c:${TYPE_COLOR[type] || "#7d7263"}">${esc(label)}</a>`;
  }

  function render(d) {
    const n = d.node, r = d.relations;
    const props = Object.entries(n.props).filter(([k, v]) => v != null && v !== "" && !["peaks"].includes(k));
    const fmtVal = v => Array.isArray(v) ? v.join(", ") : typeof v === "object" ? JSON.stringify(v) :
      (typeof v === "string" && v.startsWith("http")) ? `<a href="${esc(v)}" target="_blank" rel="noopener">${esc(v)}</a>` : esc(v);
    const nice = k => { const t = k === "yield_" ? "yield" : k.replace(/_/g, " ").replace(/([a-z])([A-Z])/g, "$1 $2").toLowerCase(); return t.charAt(0).toUpperCase() + t.slice(1); };
    let h = `
      <header class="kg-head">
        <div>
          <span class="kg-type" style="--c:${TYPE_COLOR[n.type] || "#7d7263"}">${esc(n.type)}</span>
          ${n.userLayer ? `<span class="kg-type user">your layer</span>` : ""}
          <h3 class="kg-title">${esc(n.label)}</h3>
          ${n.formula || n.hill ? `<div class="kg-formula mono">${sub(n.hill || n.formula)}${d.molarMass ? ` · M = ${d.molarMass} g/mol` : ""}</div>` : ""}
          ${n.synonyms.length ? `<div class="kg-syn">also: ${n.synonyms.slice(0, 8).map(esc).join(" · ")}</div>` : ""}
        </div>
        <div class="kg-mods">${r.modules.map(m => `<span class="kg-mod">${esc(m.label)}</span>`).join("")}
          ${n.props.smiles ? `<img class="kg-struct" src="/api/structure?smiles=${encodeURIComponent(n.props.smiles)}&w=200&h=150" alt="" loading="lazy">` : ""}
        </div>
      </header>
      <p class="kg-id mono">${esc(n.id)}</p>`;

    if (props.length) h += section("Properties", `<table class="ledger measure">${props.map(([k, v]) =>
      `<tr><th>${esc(nice(k))}</th><td>${fmtVal(k === "yield_" ? pct(v) : v)}</td></tr>`).join("")}</table>`);

    if (r.composition) h += section("Composition", `<div class="kg-bars">${r.composition.map(c => `
        <div class="kg-bar"><a href="#" data-open="${c.id}" class="mono">${c.element}${c.count > 1 ? `<sub>${c.count}</sub>` : ""}</a>
        <span class="track"><span class="fill" style="width:${(c.massFraction || 0) * 100}%"></span></span>
        <span class="mono dim">${((c.massFraction || 0) * 100).toFixed(1)} wt%</span></div>`).join("")}</div>`);
    if (r.components) h += section("Components", `<div class="kg-bars">${r.components.map(c => `
        <div class="kg-bar"><a href="#" data-open="${c.id}">${esc(c.label)}</a>
        <span class="track"><span class="fill" style="width:${(c.massFraction || 0) * 100}%"></span></span>
        <span class="mono dim">${c.massFraction != null ? (c.massFraction * 100).toFixed(1) + " wt%" : c.role ? "component " + c.role : ""}</span></div>`).join("")}</div>`);

    // lineage
    const hasLineage = r.lineage.routes && r.lineage.routes.length;
    h += section(`Fabrication lineage <span class="dim">how it is made, with yields</span>`,
      hasLineage ? `<div class="lineage">${tree(r.lineage, true)}</div>
        <p class="hint">Cumulative yield multiplies each step's typical yield along the chain; “—” means the step has no single meaningful yield (reported per plant or per batch).</p>`
        : `<p class="placeholder">No fabrication route recorded yet — add one below with its source.</p>`);
    if (r.fabrication.length) h += section("Routes that produce it", r.fabrication.map(procCard).join(""));
    if (r.uses.length) h += section(`Used to make <span class="dim">downstream</span>`, r.uses.slice(0, 12).map(procCard).join(""));

    // analytical
    if (r.analytical.length) h += section("Analytical characterization", `<table class="ledger measure">${r.analytical.map(a => `
        <tr><th>${esc(a.name)}</th><td>${esc(a.detail || a.measures || "")}${a.userLayer ? ` <span class="kg-type user">user</span>` : ""}</td></tr>`).join("")}</table>`);

    // spectra
    if (r.spectra.length) {
      h += section("Spectral signatures", `
        <div class="seg kg-spec-tabs">${r.spectra.map((s, i) => `<button type="button" data-spec="${i}" class="${i ? "" : "on"}">${TECH[s.technique] || esc(s.technique)}${s.userLayer ? "*" : ""}</button>`).join("")}</div>
        <canvas id="kgSpecChart" height="220"></canvas>
        <div id="kgSpecTable"></div>`);
    }

    // crystals
    if (r.crystals.length) h += section("Crystal structure & potentials", r.crystals.map(c => `
        <div class="kg-xtal">
          <div><b>${esc(c.label)}</b> <span class="dim">${esc(c.props.spaceGroup || "")} · a = ${c.props.a_pm} pm${c.props.c_pm ? ` · c = ${c.props.c_pm} pm` : ""}</span>
          <button type="button" class="linkish" data-xtal="${esc(c.cellId)}">open 3-D cell →</button></div>
          ${c.xrd ? `<p class="mono small">XRD (Cu Kα): ${c.xrd.slice(0, 6).map(p => `(${p.hkl}) ${p.twoTheta}°`).join(" · ")}</p>` : ""}
          ${c.potentials.length ? `<ul class="kg-pots">${c.potentials.map(p => `<li>${esc(p.label)} — ${potText(p)}</li>`).join("")}</ul>` : ""}
        </div>`).join(""));

    if (r.other.length) h += section("Other relations", `<div class="kg-rel">${r.other.map(o => `
        <div><span class="mono dim">${o.dir === "out" ? "" : "← "}${esc(o.p)}${o.dir === "out" ? " →" : ""}</span> ${chip(o.id, o.label, o.type)}
        ${o.E0_V != null ? `<span class="mono dim">E° = ${o.E0_V} V</span>` : ""}${o.Ksp != null ? `<span class="mono dim">Ksp = ${(+o.Ksp).toExponential(2)}</span>` : ""}
        ${o.halfLife ? `<span class="mono dim">t½ = ${esc(o.halfLife)}</span>` : ""}${o.count ? `<span class="mono dim">× ${o.count}</span>` : ""}</div>`).join("")}</div>`);

    h += section("Sources", r.sources.length ? `<ol class="kg-src">${r.sources.map(s =>
        `<li>${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.label)}</a>` : esc(s.label)}</li>`).join("")}</ol>`
      : `<p class="placeholder">No source recorded.</p>`);

    const card = $("kgNode");
    card.innerHTML = h;
    card.querySelectorAll("[data-open]").forEach(a => a.onclick = e => { e.preventDefault(); show(a.dataset.open); });
    card.querySelectorAll("[data-xtal]").forEach(b => b.onclick = () => openCrystal(b.dataset.xtal));
    if (r.spectra.length) {
      const tabs = card.querySelector(".kg-spec-tabs");
      tabs.onclick = e => {
        const b = e.target.closest("button"); if (!b) return;
        tabs.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
        drawSpectrum(r.spectra[+b.dataset.spec]);
      };
      drawSpectrum(r.spectra[0]);
    }
  }

  function potText(p) {
    if (p.kind === "interatomic pair potential") return `Morse D = ${p.D_eV} eV, α = ${p.alpha_invA} Å⁻¹, r₀ = ${p.r0_A} Å`;
    if (p.kind === "cohesive energy") return `${p.value_eV} eV/atom`;
    if (p.kind === "work function") return `Φ = ${p.value_eV} eV`;
    if (p.kind === "standard electrode potential") return `${esc(p.halfReaction)} · E° = ${p.E0_V} V`;
    if (p.kind && p.kind.startsWith("lattice energy")) return `Madelung ${p.madelung}, n = ${p.bornExponent}, U(Born–Haber) = ${p.U_bornHaber_kJmol ?? "—"} kJ/mol`;
    return esc(p.kind || "");
  }

  function section(title, body) { return `<section class="kg-sec"><h4>${title}</h4>${body}</section>`; }

  function procCard(p) {
    const y = p.props.yield_;
    return `<div class="kg-proc">
      <div class="kg-proc-head"><a href="#" data-open="${esc(p.id)}">${esc(p.label)}</a>
        <span class="kg-yield ${y == null ? "na" : ""}">${y == null ? "yield n/a" : "yield " + pct(y)}</span>
        ${p.userLayer ? `<span class="kg-type user">user</span>` : ""}</div>
      <div class="kg-proc-eq">${p.inputs.map(i => chip(i.id, i.label, "Molecule")).join(" + ") || "—"}
        <span class="arrow">→</span> ${p.outputs.map(o => chip(o.id, o.label, "Molecule")).join(" + ")}</div>
      ${p.props.equation ? `<div class="mono small">${esc(p.props.equation)}</div>` : ""}
      ${p.props.reagents ? `<div class="small"><b>Reagents:</b> ${esc(p.props.reagents)}</div>` : ""}
      ${p.props.conditions ? `<div class="small"><b>Conditions:</b> ${esc(p.props.conditions)}</div>` : ""}
      ${p.props.yieldBasis ? `<div class="small dim">Yield basis: ${esc(p.props.yieldBasis)}</div>` : ""}
    </div>`;
  }

  function tree(node, root) {
    const kids = (node.routes || []).map(rt => `
      <li class="lin-route">
        <span class="lin-proc">${esc(rt.label)}</span>
        <span class="kg-yield ${rt.yield == null ? "na" : ""}">${rt.yield == null ? "—" : pct(rt.yield)}</span>
        ${rt.cumulativeYield != null && rt.cumulativeYield !== rt.yield ? `<span class="lin-cum">cumulative ${pct(rt.cumulativeYield)}</span>` : ""}
        ${rt.inputs.length ? `<ul>${rt.inputs.map(i => `<li>${tree(i)}</li>`).join("")}</ul>` : ""}
      </li>`).join("");
    return `${root ? "" : `<a href="#" data-open="${esc(node.id)}" class="lin-node">${esc(node.label)}</a>`}
      ${kids ? `<ul class="${root ? "lin-root" : ""}">${kids}</ul>` : ""}`;
  }

  function drawSpectrum(s) {
    const peaks = s.peaks || [];
    const t = s.technique;
    const opts = { color: "#9a3412", labelCount: 7 };
    let rows = "";
    if (t === "ir" || t === "raman") {
      Object.assign(opts, { reverseX: true, xLabel: "wavenumber (cm⁻¹)", xMin: 400, xMax: 4000, xUnit: "cm⁻¹" });
      opts.peaks = peaks.map(p => ({ x: p.x, I: p.I ?? 1, label: p.x, tip: p.assign }));
      rows = peaks.map(p => `<tr><td class="num">${p.x} cm⁻¹</td><td>${esc(p.assign || "")}</td></tr>`).join("");
    } else if (t === "nmr1h" || t === "nmr13c") {
      const maxH = Math.max(...peaks.map(p => p.nH || 1));
      Object.assign(opts, { reverseX: true, xLabel: "δ (ppm)", xMin: t === "nmr1h" ? 0 : 0, xMax: t === "nmr1h" ? 12.5 : 220, xUnit: "ppm" });
      opts.peaks = peaks.map(p => ({ x: p.x, I: (p.nH || 1) / maxH, label: p.x, tip: [p.mult, p.nH ? p.nH + "H" : "", p.assign].filter(Boolean).join(" · ") }));
      rows = peaks.map(p => `<tr><td class="num">${p.x} ppm</td><td>${esc(p.mult || "")}${p.nH ? ", " + p.nH + "H" : ""}</td><td>${esc(p.assign || "")}</td></tr>`).join("");
    } else if (t === "uv") {
      Object.assign(opts, { xLabel: "λ (nm)", xMin: 180, xMax: 800, xUnit: "nm" });
      opts.peaks = peaks.map(p => ({ x: p.x, I: 1, label: p.x + " nm", tip: p.assign }));
      rows = peaks.map(p => `<tr><td class="num">${p.x} nm</td><td>${esc(p.assign || "")}</td></tr>`).join("");
    } else if (t === "ms") {
      const xs = peaks.map(p => p.x);
      Object.assign(opts, { xLabel: "m/z", xMin: Math.min(...xs) - 2, xMax: Math.max(...xs) + 2, xUnit: "" });
      opts.peaks = peaks.map(p => ({ x: p.x, I: p.I, label: p.assign, tip: `${(p.I * 100).toFixed(1)} % · exact ${p.exact}` }));
      rows = `<tr><td colspan="3" class="dim">monoisotopic mass ${s.monoisotopicMass} u · ${esc(s.method || "")}</td></tr>` +
        peaks.map(p => `<tr><td class="num">m/z ${p.x}</td><td>${p.assign}</td><td class="num">${(p.I * 100).toFixed(2)} %</td></tr>`).join("");
    } else {
      opts.peaks = peaks.map(p => ({ x: p.x, I: p.I ?? 1, label: p.x, tip: p.assign }));
    }
    ChemCharts.stickChart($("kgSpecChart"), opts);
    $("kgSpecTable").innerHTML = `<table class="ledger compact">${rows}</table>
      <p class="hint">${esc(s.label)}${s.sources && s.sources.length ? " · source: " + s.sources.map(esc).join(", ") : ""}</p>`;
  }

  /* ---------------- neighbourhood graph (force layout) ---------------- */
  async function drawGraph(id) {
    const cv = $("kgGraph");
    let g;
    try { g = await api.get(`/api/kg/graph?id=${encodeURIComponent(id)}&depth=1`); } catch (e) { return; }
    const dpr = window.devicePixelRatio || 1;
    const W = cv.clientWidth || 600, H = parseInt(cv.getAttribute("height")) || 380;
    cv.width = W * dpr; cv.height = H * dpr; cv.style.height = H + "px";
    const ctx = cv.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const N = g.nodes.map((n, i) => ({ ...n, x: W / 2 + Math.cos(i * 2.4) * (60 + i * 3), y: H / 2 + Math.sin(i * 2.4) * (60 + i * 3), vx: 0, vy: 0 }));
    const idx = Object.fromEntries(N.map((n, i) => [n.id, i]));
    const E = g.edges.map(e => [idx[e.s], idx[e.o], e.p]).filter(e => e[0] != null && e[1] != null);
    const c = idx[g.center];
    N[c].x = W / 2; N[c].y = H / 2;
    for (let it = 0; it < 260; it++) {
      for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++) {
        const dx = N[j].x - N[i].x, dy = N[j].y - N[i].y, d2 = dx * dx + dy * dy + 0.01, f = 2200 / d2;
        const d = Math.sqrt(d2);
        N[i].vx -= f * dx / d; N[i].vy -= f * dy / d; N[j].vx += f * dx / d; N[j].vy += f * dy / d;
      }
      for (const [a, b] of E) {
        const dx = N[b].x - N[a].x, dy = N[b].y - N[a].y, d = Math.hypot(dx, dy) || 1, f = (d - 110) * 0.02;
        N[a].vx += f * dx / d; N[a].vy += f * dy / d; N[b].vx -= f * dx / d; N[b].vy -= f * dy / d;
      }
      N.forEach((n, i) => {
        if (i === c) { n.x = W / 2; n.y = H / 2; n.vx = n.vy = 0; return; }
        n.vx *= 0.55; n.vy *= 0.55;
        n.x = Math.max(40, Math.min(W - 40, n.x + n.vx)); n.y = Math.max(20, Math.min(H - 20, n.y + n.vy));
      });
    }
    ctx.clearRect(0, 0, W, H);
    ctx.font = "10px 'IBM Plex Mono', monospace";
    for (const [a, b, p] of E) {
      ctx.strokeStyle = "rgba(70,52,30,.22)"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(N[a].x, N[a].y); ctx.lineTo(N[b].x, N[b].y); ctx.stroke();
      if (E.length < 40) {
        ctx.fillStyle = "rgba(125,114,99,.9)"; ctx.textAlign = "center";
        ctx.fillText(p, (N[a].x + N[b].x) / 2, (N[a].y + N[b].y) / 2 - 2);
      }
    }
    N.forEach((n, i) => {
      const r = i === c ? 11 : 6.5;
      ctx.fillStyle = TYPE_COLOR[n.type] || "#7d7263";
      ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#fffcf5"; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = "#2a241d"; ctx.textAlign = "center";
      ctx.font = i === c ? "600 12px 'Source Serif 4', serif" : "11px 'Source Serif 4', serif";
      const lbl = n.label.length > 28 ? n.label.slice(0, 26) + "…" : n.label;
      ctx.fillText(lbl, n.x, n.y - r - 4);
    });
    cv.onclick = e => {
      const rc = cv.getBoundingClientRect();
      const mx = e.clientX - rc.left, my = e.clientY - rc.top;
      const hit = N.find(n => Math.hypot(n.x - mx, n.y - my) < 10);
      if (hit && hit.id !== g.center) show(hit.id);
    };
    cv.style.cursor = "pointer";
    $("kgLegend").innerHTML = [...new Set(N.map(n => n.type))].map(t =>
      `<span class="lg"><span class="sw round" style="background:${TYPE_COLOR[t] || "#7d7263"}"></span>${t}</span>`).join("");
  }

  /* ---------------- learning & sharing ---------------- */
  async function pubchem() {
    const q = $("kgPcQ").value.trim(), out = $("kgPcOut");
    if (!q) return;
    out.innerHTML = `<span class="dim">asking PubChem…</span>`;
    try {
      const r = await api.post("/api/kg/pubchem", { query: q });
      out.innerHTML = `✓ ${esc(r.title)} (CID ${r.cid}, ${sub(r.formula)}) ${r.merged ? "enriched an existing node" : "added as a new node"}.`;
      refreshStats();
      show(r.id);
    } catch (e) { out.innerHTML = `<span style="color:var(--danger)">${esc(e.message)}</span>`; }
  }

  async function importFile(e) {
    const f = e.target.files[0], out = $("kgImportOut");
    if (!f) return;
    try {
      const doc = JSON.parse(await f.text());
      const r = await fetch(`/api/kg/import?name=${encodeURIComponent(f.name)}`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(doc) });
      const j = await r.json();
      if (!r.ok) throw new Error(j.detail || r.statusText);
      out.innerHTML = `✓ ${j.nodesAdded} nodes and ${j.edgesAdded} edges added, ${j.nodesEnriched} existing nodes enriched (source ${esc(j.source)}).`;
      refreshStats();
    } catch (err) { out.innerHTML = `<span style="color:var(--danger)">${esc(err.message)}</span>`; }
    e.target.value = "";
  }

  const FACT_FIELDS = {
    fabrication: [["name", "Route name", "e.g. Microwave-assisted esterification"], ["inputs", "Inputs (comma-separated names/formulas)", "salicylic acid, acetic anhydride"],
                  ["yield", "Yield (%)", "85"], ["conditions", "Conditions", "H3PO4 cat., 85 °C, 15 min"], ["yieldBasis", "Yield basis", "isolated, recrystallized"]],
    spectral: [["technique", "Technique", "ir | nmr1h | nmr13c | uv | raman"], ["peaks", "Peaks (value then assignment; separate with ;)", "1750 ester C=O; 1690 acid C=O"],
               ["conditions", "Conditions", "KBr pellet"]],
    analytical: [["method", "Method", "titration | gravimetric | flame | xrd | mp | wet | dsc …"], ["detail", "Result / detail", "m.p. 134–136 °C (lit. 135)"]],
    property: [["key", "Property name", "refractiveIndex"], ["value", "Value (with units)", "1.361 (20 °C)"]],
    entity: [["label", "Name", "Benzocaine"], ["formula", "Formula", "C9H11NO2"], ["smiles", "SMILES (optional)", "CCOC(=O)c1ccc(N)cc1"], ["type", "Type", "Molecule"]],
  };

  function factFields() {
    const k = $("kgFactKind").value;
    $("kgFactSubjectRow").hidden = k === "entity";
    $("kgFactFields").innerHTML = FACT_FIELDS[k].map(([f, l, ph]) =>
      `<label>${esc(l)}<input type="text" data-f="${f}" placeholder="${esc(ph)}" spellcheck="false"></label>`).join("");
  }

  async function submitFact(e) {
    e.preventDefault();
    const k = $("kgFactKind").value, out = $("kgFactOut");
    const body = { kind: k, source: $("kgFactSource").value.trim(), subject: $("kgFactSubject").value.trim() };
    $("kgFactFields").querySelectorAll("[data-f]").forEach(i => {
      const v = i.value.trim(); if (!v) return;
      if (i.dataset.f === "inputs") body.inputs = v.split(",").map(s => s.trim()).filter(Boolean);
      else if (i.dataset.f === "yield") body.yield = parseFloat(v);
      else body[i.dataset.f] = v;
    });
    try {
      const r = await api.post("/api/kg/fact", body);
      out.innerHTML = `✓ saved to your layer (${esc(r.id)})`;
      refreshStats();
      show(k === "entity" ? r.id : body.subject || r.id);
    } catch (err) { out.innerHTML = `<span style="color:var(--danger)">${esc(err.message)}</span>`; }
  }

  async function openCrystal(cellId) {
    await ChemNav.activate("crystals");
    const sel = document.getElementById("cryMetal");
    if (sel && [...sel.options].some(o => o.value === cellId)) { sel.value = cellId; sel.onchange && sel.onchange(); }
  }

  async function open(id, query) {
    pending = id || query || null;
    await ChemNav.activate("kg");
    pending = null;
    if (id) show(id);
    else if (query) { $("kgQ").value = query; runSearch(true); }
  }

  window.ChemKG = { init, open, show };
})();
