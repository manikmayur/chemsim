/* ChemSim — Module 16: Alloys & Eutectics.
   Binary phase diagrams drawn through measured invariant points, a live lever-rule
   readout (click anywhere on the diagram), the ideal-solution eutectic prediction
   for comparison, and an alloy library with rule-of-mixtures density checks. */

(function () {
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  let sys = null, state = { x: 40, T: 200 }, geom = null, leverTimer = null;
  const INK = "#2a241d", MUTED = "#7d7263", RUB = "#9a3412";

  async function init() {
    const lst = await api.get("/api/alloys");
    const eSel = $("alSys");
    lst.eutectics.forEach(e => eSel.add(new Option(`${e.name} — eutectic ${e.TE} °C`, e.id)));
    eSel.onchange = () => loadSystem(eSel.value);
    $("alX").oninput = () => { state.x = +$("alX").value; syncOut(); drawDiagram(); lever(); };
    $("alT").oninput = () => { state.T = +$("alT").value; syncOut(); drawDiagram(); lever(); };
    const cv = $("alDiagram");
    cv.addEventListener("click", e => {
      if (!geom) return;
      const r = cv.getBoundingClientRect();
      const x = geom.xInv(e.clientX - r.left), T = geom.yInv(e.clientY - r.top);
      if (x < 0 || x > geom.xMax || T < geom.Tmin || T > geom.Tmax) return;
      state.x = +x.toFixed(2); state.T = Math.round(T);
      $("alX").value = state.x; $("alT").value = state.T;
      syncOut(); drawDiagram(); lever();
    });
    window.addEventListener("resize", () => sys && drawDiagram());

    const list = $("alList");
    list.innerHTML = lst.alloys.map(a => `
      <button type="button" class="al-card" data-id="${a.id}">
        <span class="al-name">${esc(a.name)}</span>
        <span class="al-comp mono">${Object.entries(a.composition).map(([el, w]) => `${el}${w}`).join(" ")}</span>
        <span class="al-meta">${esc(a.melting)} · ρ ${a.density}</span>
      </button>`).join("");
    list.onclick = e => { const b = e.target.closest(".al-card"); if (b) showAlloy(b.dataset.id); };
    await loadSystem("pb-sn");
    showAlloy("solder-sn63pb37");
  }

  async function loadSystem(id, x, T) {
    sys = await api.get("/api/alloys/eutectic/" + id);
    $("alSys").value = id;
    const xMax = sys.xMax || 100;
    $("alX").max = xMax; $("alX").step = xMax <= 10 ? 0.01 : 0.1;
    $("alT").min = sys.Tmin; $("alT").max = sys.Tmax;
    state.x = x ?? (sys.type === "fe-c" ? 0.45 : +(sys.xE * 0.6).toFixed(2));
    state.T = T ?? (sys.type === "fe-c" ? 700 : Math.round(sys.TE - (sys.TE - sys.Tmin) * 0.3));
    $("alX").value = state.x; $("alT").value = state.T;
    $("alNote").innerHTML = `<p class="keyidea">${esc(sys.note || "")}</p>`;
    renderIdeal();
    syncOut(); drawDiagram(); lever();
  }

  function syncOut() {
    $("alXOut").textContent = `${state.x} wt% ${sys.B}`;
    $("alTOut").textContent = `${state.T} °C`;
  }

  function renderIdeal() {
    const box = $("alIdeal");
    if (sys.type === "fe-c") {
      const p = sys.points;
      box.innerHTML = `<table class="ledger compact">
        ${Object.entries(p).map(([k, v]) => `<tr><td>${k}</td><td class="num">${v.T} °C · ${v.x} wt% C</td><td class="dim">${esc(v.name)}</td></tr>`).join("")}
      </table>`;
      return;
    }
    const ip = sys.idealPrediction;
    box.innerHTML = `<table class="ledger compact">
      <tr><th></th><th>T<sub>E</sub></th><th>composition</th></tr>
      <tr><td>measured</td><td class="num">${sys.TE} °C</td><td class="num">${sys.xE} wt% ${esc(sys.B)}</td></tr>
      ${ip ? `<tr><td>ideal solution</td><td class="num">${ip.TE_C} °C</td><td class="num">${ip.xE_wtB} wt% (${ip.xE_molB} mol%)</td></tr>` : ""}
    </table>
    ${ip ? `<p class="hint">${esc(ip.method)}. Measured − ideal = ${ip.deviation_K > 0 ? "+" : ""}${ip.deviation_K} K${ip.deviation_K < -60 ? " — the real eutectic is far deeper than ideal: strong attractive A–B interactions stabilize the liquid."
        : ip.deviation_K > 60 ? " — the real eutectic sits above the ideal estimate: the model assumes immiscible solids and ideal liquid mixing, whereas here the solids dissolve each other and the liquid mixes non-ideally (positive excess), both of which raise T_E."
        : " — close to ideal-solution behaviour."}</p>`
      : `<p class="hint">No ideal-solution estimate: enthalpy of fusion not tabulated for one component, or the solid is a hydrate / salt.</p>`}`;
  }

  async function lever() {
    clearTimeout(leverTimer);
    leverTimer = setTimeout(async () => {
      try {
        const r = await api.post("/api/alloys/lever", { system: sys.id, x: state.x, T: state.T });
        const ph = r.phases || [];
        $("alReadouts").innerHTML = `
          <div class="readout"><span class="k">REGION</span><span class="v" style="font-size:13px">${esc(r.region)}</span></div>
          ${ph.map(p => `<div class="readout"><span class="k">${esc(p.name)}</span><span class="v">${(p.fraction * 100).toFixed(1)} %
            <span class="dim" style="font-size:11px">@ ${p.x} wt%</span></span></div>`).join("")}
          ${r.microconstituents ? `<h4 class="subhead">MICROCONSTITUENTS</h4>` + r.microconstituents.map(m =>
            `<div class="readout"><span class="k">${esc(m.name)}</span><span class="v">${(m.fraction * 100).toFixed(1)} %</span></div>`).join("") : ""}
          ${r.classification ? `<p class="hint">${esc(r.classification)}</p>` : ""}
          ${r.note ? `<p class="hint">${esc(r.note)}</p>` : ""}`;
        state.tie = r.tieLine || null;
        drawDiagram();
      } catch (e) { showError($("alReadouts"), e); }
    }, 60);
  }

  function drawDiagram() {
    const cv = $("alDiagram");
    const dpr = window.devicePixelRatio || 1;
    const W = cv.clientWidth || 700, H = parseInt(cv.getAttribute("height")) || 420;
    cv.width = W * dpr; cv.height = H * dpr; cv.style.height = H + "px";
    const ctx = cv.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const padL = 60, padR = 20, padT = 20, padB = 44;
    const pw = W - padL - padR, ph = H - padT - padB;
    const xMax = sys.xMax || 100, Tmin = sys.Tmin, Tmax = sys.Tmax;
    const X = x => padL + x / xMax * pw, Y = T => padT + (Tmax - T) / (Tmax - Tmin) * ph;
    geom = { xMax, Tmin, Tmax, xInv: px => (px - padL) / pw * xMax, yInv: py => Tmax - (py - padT) / ph * (Tmax - Tmin) };

    // grid + axes
    ctx.font = "11px 'IBM Plex Mono', monospace";
    ctx.strokeStyle = "#e7decd"; ctx.fillStyle = MUTED; ctx.lineWidth = 1;
    const tStep = niceStep((Tmax - Tmin) / 7), xStep = niceStep(xMax / 8);
    ctx.textAlign = "right"; ctx.textBaseline = "middle";
    for (let T = Math.ceil(Tmin / tStep) * tStep; T <= Tmax; T += tStep) {
      ctx.beginPath(); ctx.moveTo(padL, Y(T)); ctx.lineTo(padL + pw, Y(T)); ctx.stroke();
      ctx.fillText(T, padL - 6, Y(T));
    }
    ctx.textAlign = "center"; ctx.textBaseline = "top";
    for (let x = 0; x <= xMax + 1e-9; x += xStep) {
      ctx.beginPath(); ctx.moveTo(X(x), padT); ctx.lineTo(X(x), padT + ph); ctx.stroke();
      ctx.fillText(+x.toFixed(2), X(x), padT + ph + 6);
    }
    ctx.fillStyle = INK;
    ctx.fillText(`wt% ${sys.B}  →`, padL + pw / 2, padT + ph + 24);
    ctx.save(); ctx.translate(16, padT + ph / 2); ctx.rotate(-Math.PI / 2); ctx.fillText("temperature (°C)", 0, 0); ctx.restore();
    ctx.textAlign = "left"; ctx.fillStyle = MUTED;
    ctx.fillText(sys.A, padL + 4, padT + ph + 24);

    ctx.save();
    ctx.beginPath(); ctx.rect(padL, padT, pw, ph); ctx.clip();
    const line = (pts, color, width, dash) => {
      ctx.strokeStyle = color; ctx.lineWidth = width; ctx.setLineDash(dash || []);
      ctx.beginPath(); pts.forEach(([x, T], i) => i ? ctx.lineTo(X(x), Y(T)) : ctx.moveTo(X(x), Y(T))); ctx.stroke();
      ctx.setLineDash([]);
    };
    if (sys.type === "fe-c") {
      Object.entries(sys.lines).forEach(([name, pts]) => line(pts, name.startsWith("liquidus") ? RUB : INK, name.startsWith("liquidus") ? 2.4 : 1.6));
      ctx.font = "italic 13px 'Source Serif 4', serif"; ctx.fillStyle = INK; ctx.textAlign = "center";
      sys.labels.forEach(([x, T, t]) => ctx.fillText(t, X(x), Y(T)));
      Object.values(sys.points).forEach(p => dot(ctx, X(p.x), Y(p.T), RUB));
    } else {
      line(sys.liquidusA, RUB, 2.4); line(sys.liquidusB, RUB, 2.4);
      line(sys.solidusA, INK, 1.6); line(sys.solidusB, INK, 1.6);
      line(sys.solvusA, INK, 1.4, [5, 4]); line(sys.solvusB, INK, 1.4, [5, 4]);
      line([[sys.xAlpha, sys.TE], [sys.xBeta, sys.TE]], INK, 1.6);
      dot(ctx, X(sys.xE), Y(sys.TE), RUB);
      ctx.font = "italic 14px 'Source Serif 4', serif"; ctx.fillStyle = INK; ctx.textAlign = "center";
      const clampX = x => Math.max(xMax * 0.04, Math.min(xMax * 0.96, x));
      const top = Math.min(Tmax, Math.max(sys.TmA, sys.TmB));
      const lab = [
        [clampX(sys.xE), sys.TE + 0.7 * (top - sys.TE), "L (liquid)"],
        [clampX(sys.xAlpha + (sys.xE - sys.xAlpha) * 0.3), sys.TE + 0.18 * (sys.TmA - sys.TE), `${shortName(sys.alpha)} + L`],
        [clampX(sys.xE + (Math.min(sys.xBeta, xMax) - sys.xE) * 0.6), sys.TE + 0.12 * (Math.min(sys.TmB, Tmax) - sys.TE), `L + ${shortName(sys.beta)}`],
        [clampX((sys.xAlpha + Math.min(sys.xBeta, xMax)) / 2), sys.TE - 0.45 * (sys.TE - Tmin), `${shortName(sys.alpha)} + ${shortName(sys.beta)}`],
      ];
      if (sys.xAlpha > xMax * 0.06) lab.push([sys.xAlpha * 0.35, sys.TE - 0.2 * (sys.TE - Tmin), shortName(sys.alpha)]);
      lab.forEach(([x, T, t]) => ctx.fillText(t, X(x), Y(T)));
      ctx.font = "11px 'IBM Plex Mono', monospace"; ctx.fillStyle = RUB; ctx.textAlign = "left";
      ctx.fillText(`E: ${sys.TE} °C, ${sys.xE} wt%`, X(sys.xE) + 8, Y(sys.TE) - 10);
    }
    // tie line + state point
    if (state.tie) {
      ctx.strokeStyle = "rgba(47,109,181,.9)"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(X(state.tie[0]), Y(state.T)); ctx.lineTo(X(state.tie[1]), Y(state.T)); ctx.stroke();
      state.tie.forEach(x => dot(ctx, X(x), Y(state.T), "#2f6db5", 3.5));
    }
    ctx.restore();
    ctx.strokeStyle = "#b8ab95"; ctx.lineWidth = 1; ctx.strokeRect(padL, padT, pw, ph);
    ctx.fillStyle = "#2f6db5"; ctx.strokeStyle = "#fffcf5"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(X(state.x), Y(state.T), 6, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  }

  function shortName(s) { return String(s).split(" (")[0]; }
  function dot(ctx, x, y, c, r = 4.5) { ctx.fillStyle = c; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); }
  function niceStep(raw) {
    const p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / p;
    return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p;
  }

  async function showAlloy(id) {
    document.querySelectorAll(".al-card").forEach(c => c.classList.toggle("on", c.dataset.id === id));
    const a = await api.get("/api/alloys/alloy/" + id);
    const colors = ["#9a3412", "#2f6db5", "#157a57", "#a86b00", "#6c5fc7", "#b8406f"];
    const comp = Object.entries(a.composition);
    $("alDetail").innerHTML = `
      <h3 class="kg-title">${esc(a.name)}</h3>
      <div class="al-stack">${comp.map(([el, w], i) => `<span style="flex:${w};background:${colors[i % colors.length]}" title="${el} ${w} wt%"></span>`).join("")}</div>
      <table class="ledger measure">
        <tr><th>Composition</th><td>${comp.map(([el, w], i) => `<span class="sw-inline" style="background:${colors[i % colors.length]}"></span>${el} ${w} wt% <span class="dim">(${a.atomicPct[el]} at%)</span>`).join(" · ")}</td></tr>
        <tr><th>Density</th><td>${a.density} g/cm³ measured · ${a.density_ruleOfMixtures ?? "—"} g/cm³ rule of mixtures
          <span class="dim">(${a.excessVolume_pct == null ? "" : Math.abs(a.excessVolume_pct) < 0.5 ? "within 0.5 % of ideal mixing" : (a.excessVolume_pct > 0 ? "+" : "") + a.excessVolume_pct + " % — " + (a.excessVolume_pct < 0 ? "denser than ideal: atoms pack tighter when mixed" : "less dense than ideal mixing predicts")})</span></td></tr>
        <tr><th>Melting</th><td>${esc(a.melting)}</td></tr>
        <tr><th>Phases</th><td>${esc(a.phase)}</td></tr>
        <tr><th>Mean molar mass</th><td>${a.avgMolarMass} g/mol</td></tr>
        <tr><th>Fabrication</th><td>${esc(a.fabrication)}</td></tr>
        <tr><th>Uses</th><td>${esc(a.uses)}</td></tr>
      </table>
      <div class="al-actions">
        ${a.eutectic ? `<button type="button" class="run small" id="alGoEut">show on the ${esc(a.eutectic)} phase diagram ▶</button>` : ""}
        <button type="button" class="linkish" id="alKG">lineage in Knowledge Graph →</button>
      </div>`;
    $("alKG").onclick = () => ChemKG.open("mat:" + a.id);
    if (a.eutectic) $("alGoEut").onclick = () => {
      const B = a.eutectic === "fe-c" ? "C" : null;
      loadSystem(a.eutectic).then(() => {
        const x = B ? a.composition.C : a.composition[sys.B];
        if (x != null) { state.x = x; $("alX").value = x; syncOut(); drawDiagram(); lever(); }
      });
    };
  }

  window.ChemAlloys = { init };
})();
