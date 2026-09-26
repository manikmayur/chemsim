/* ChemSim chart engine — canvas line & bar charts.
   Dataviz rules applied: single axis per chart, fixed categorical slot order,
   2px lines, recessive grid, legend + direct end-labels, crosshair tooltip. */

const VIZ = {
  series: ["#2f6db5", "#157a57", "#a86b00", "#2d7a2d", "#6c5fc7", "#c24b4b", "#b8406f", "#b5501f"],
  ink: "#2a241d", ink2: "#4f463b", muted: "#7d7263",
  grid: "#e7decd", baseline: "#b8ab95", surface: "#fffcf5",
  font: "11px 'IBM Plex Mono', monospace",
};

const tipEl = (() => {
  const d = document.createElement("div");
  d.className = "viz-tip";
  document.body.appendChild(d);
  return d;
})();

function fmt(v) {
  if (v === 0) return "0";
  const a = Math.abs(v);
  if (a >= 10000 || a < 0.001) return v.toExponential(2);
  if (a >= 100) return v.toFixed(1);
  if (a >= 1) return v.toFixed(2);
  return v.toPrecision(3);
}

function setupCanvas(canvas) {
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || canvas.parentElement.clientWidth || 600;
  const cssH = parseInt(canvas.getAttribute("height")) || 260;
  canvas.width = cssW * dpr;
  canvas.height = cssH * dpr;
  canvas.style.height = cssH + "px";
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, W: cssW, H: cssH };
}

/* ---------------- line chart ----------------
   opts: { x:[], series:[{name, values:[], color?}], xLabel, yLabel, logX, logY } */
function lineChart(canvas, opts) {
  const { ctx, W, H } = setupCanvas(canvas);
  const padL = 58, padR = 96, padT = 12, padB = 30;
  const pw = W - padL - padR, ph = H - padT - padB;
  ctx.clearRect(0, 0, W, H);

  let xs = opts.x.slice();
  const logX = !!opts.logX;
  if (logX) {
    // drop nonpositive x for log axis
    const keep = xs.map((v, i) => [v, i]).filter(([v]) => v > 0);
    xs = keep.map(([v]) => v);
    opts = { ...opts, series: opts.series.map(s => ({ ...s, values: keep.map(([, i]) => s.values[i]) })) };
  }
  if (!xs.length) return;
  const tx = v => (logX ? Math.log10(v) : v);
  const xmin = tx(xs[0]), xmax = tx(xs[xs.length - 1]);

  let ymin = Infinity, ymax = -Infinity;
  for (const s of opts.series) for (const v of s.values) {
    if (v < ymin) ymin = v;
    if (v > ymax) ymax = v;
  }
  if (!isFinite(ymin)) return;
  if (ymin === ymax) { ymin -= 1; ymax += 1; }
  const yr = ymax - ymin;
  ymin -= yr * 0.04; ymax += yr * 0.06;

  const X = v => padL + ((tx(v) - xmin) / (xmax - xmin || 1)) * pw;
  const Y = v => padT + (1 - (v - ymin) / (ymax - ymin)) * ph;

  // grid + ticks
  ctx.font = VIZ.font;
  ctx.fillStyle = VIZ.muted;
  ctx.strokeStyle = VIZ.grid;
  ctx.lineWidth = 1;
  const yticks = 5;
  for (let i = 0; i <= yticks; i++) {
    const v = ymin + ((ymax - ymin) * i) / yticks;
    const y = Y(v);
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(padL + pw, y); ctx.stroke();
    ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(fmt(v), padL - 8, y);
  }
  // x ticks
  ctx.textAlign = "center"; ctx.textBaseline = "top";
  if (logX) {
    const d0 = Math.ceil(xmin), d1 = Math.floor(xmax);
    for (let d = d0; d <= d1; d++) {
      const x = X(Math.pow(10, d));
      ctx.strokeStyle = VIZ.grid;
      ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + ph); ctx.stroke();
      ctx.fillText("1e" + d, x, padT + ph + 8);
    }
  } else {
    for (let i = 0; i <= 5; i++) {
      const v = xs[0] + ((xs[xs.length - 1] - xs[0]) * i) / 5;
      ctx.fillText(fmt(v), X(v), padT + ph + 8);
    }
  }
  // baseline
  ctx.strokeStyle = VIZ.baseline;
  ctx.beginPath(); ctx.moveTo(padL, padT + ph); ctx.lineTo(padL + pw, padT + ph); ctx.stroke();
  // axis labels
  if (opts.xLabel) { ctx.fillStyle = VIZ.muted; ctx.textAlign = "right"; ctx.fillText(opts.xLabel, padL + pw, padT + ph - 14); }

  // series
  const endLabels = [];
  opts.series.forEach((s, si) => {
    const color = s.color || VIZ.series[si % VIZ.series.length];
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.lineJoin = "round";
    ctx.beginPath();
    let started = false;
    for (let i = 0; i < xs.length; i++) {
      const px = X(xs[i]), py = Y(s.values[i]);
      if (!started) { ctx.moveTo(px, py); started = true; } else ctx.lineTo(px, py);
    }
    ctx.stroke();
    endLabels.push({ name: s.name, color, y: Y(s.values[xs.length - 1]) });
  });

  // direct end labels, collision-nudged (CVD relief for the floor-band palette)
  endLabels.sort((a, b) => a.y - b.y);
  for (let i = 1; i < endLabels.length; i++)
    endLabels[i].y = Math.max(endLabels[i].y, endLabels[i - 1].y + 13);
  const bottom = padT + ph + 4;
  if (endLabels.length && endLabels[endLabels.length - 1].y > bottom) {
    endLabels[endLabels.length - 1].y = bottom;
    for (let i = endLabels.length - 2; i >= 0; i--)
      endLabels[i].y = Math.min(endLabels[i].y, endLabels[i + 1].y - 13);
  }
  ctx.textAlign = "left"; ctx.textBaseline = "middle";
  for (const l of endLabels) {
    ctx.fillStyle = l.color;
    ctx.fillRect(padL + pw + 6, l.y - 4, 8, 8);
    ctx.fillStyle = VIZ.ink2;
    ctx.fillText(l.name, padL + pw + 18, l.y);
  }

  // crosshair + tooltip
  canvas.onmousemove = e => {
    const r = canvas.getBoundingClientRect();
    const mx = e.clientX - r.left;
    if (mx < padL || mx > padL + pw) { tipEl.style.display = "none"; redraw(); return; }
    // nearest index
    const targetTx = xmin + ((mx - padL) / pw) * (xmax - xmin);
    let best = 0, bd = Infinity;
    for (let i = 0; i < xs.length; i++) {
      const d = Math.abs(tx(xs[i]) - targetTx);
      if (d < bd) { bd = d; best = i; }
    }
    redraw();
    const cx = X(xs[best]);
    ctx.strokeStyle = "rgba(255,180,84,.45)"; ctx.lineWidth = 1;
    ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(cx, padT); ctx.lineTo(cx, padT + ph); ctx.stroke();
    ctx.setLineDash([]);
    let html = `<div class="t">${opts.xLabel || "x"} = ${fmt(xs[best])}</div>`;
    opts.series.forEach((s, si) => {
      const color = s.color || VIZ.series[si % VIZ.series.length];
      html += `<div class="row"><span class="dot" style="background:${color}"></span>${s.name}: <b>${fmt(s.values[best])}</b></div>`;
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(cx, Y(s.values[best]), 3.5, 0, Math.PI * 2); ctx.fill();
    });
    tipEl.innerHTML = html;
    tipEl.style.display = "block";
    tipEl.style.left = Math.min(e.clientX + 14, window.innerWidth - 300) + "px";
    tipEl.style.top = (e.clientY + 12) + "px";
  };
  canvas.onmouseleave = () => { tipEl.style.display = "none"; redraw(); };

  function redraw() { lineChartStatic(); }
  // keep a static snapshot to restore under the crosshair
  const snap = ctx.getImageData(0, 0, canvas.width, canvas.height);
  function lineChartStatic() {
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.putImageData(snap, 0, 0);
    ctx.restore();
  }
}

/* ---------------- horizontal bar chart ----------------
   opts: { items: [{label, value, color?}], xLabel, maxItems } */
function barChart(canvas, opts) {
  const { ctx, W, H } = setupCanvas(canvas);
  const items = opts.items.slice(0, opts.maxItems || 14);
  const padL = 90, padR = 76, padT = 8, padB = 26;
  const pw = W - padL - padR, ph = H - padT - padB;
  ctx.clearRect(0, 0, W, H);
  if (!items.length) return;

  const vmax = Math.max(...items.map(i => i.value)) * 1.05;
  const bh = Math.min(26, (ph / items.length) - 4);
  const gap = ph / items.length;

  ctx.font = VIZ.font;
  // vertical grid
  ctx.strokeStyle = VIZ.grid; ctx.lineWidth = 1;
  ctx.fillStyle = VIZ.muted; ctx.textAlign = "center"; ctx.textBaseline = "top";
  for (let i = 0; i <= 4; i++) {
    const v = (vmax * i) / 4, x = padL + (v / vmax) * pw;
    ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + ph); ctx.stroke();
    ctx.fillText(fmt(v), x, padT + ph + 8);
  }

  const bars = [];
  items.forEach((it, i) => {
    const y = padT + i * gap + (gap - bh) / 2;
    const w = Math.max((it.value / vmax) * pw, 1.5);
    const color = it.color || VIZ.series[0];
    ctx.fillStyle = color;
    // thin bar, rounded data-end only
    ctx.beginPath();
    ctx.roundRect(padL, y, w, bh, [0, 4, 4, 0]);
    ctx.fill();
    ctx.fillStyle = VIZ.ink2; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText(it.label, padL - 8, y + bh / 2);
    ctx.fillStyle = VIZ.ink; ctx.textAlign = "left";
    ctx.fillText(fmt(it.value), padL + w + 7, y + bh / 2);
    bars.push({ y, h: bh, it });
  });
  // baseline
  ctx.strokeStyle = VIZ.baseline;
  ctx.beginPath(); ctx.moveTo(padL, padT); ctx.lineTo(padL, padT + ph); ctx.stroke();

  canvas.onmousemove = e => {
    const r = canvas.getBoundingClientRect();
    const my = e.clientY - r.top;
    const hit = bars.find(b => my >= b.y - 3 && my <= b.y + b.h + 3);
    if (!hit) { tipEl.style.display = "none"; return; }
    tipEl.innerHTML = `<div class="row"><span class="dot" style="background:${hit.it.color || VIZ.series[0]}"></span>${hit.it.label}: <b>${fmt(hit.it.value)}</b>${hit.it.extra || ""}</div>`;
    tipEl.style.display = "block";
    tipEl.style.left = Math.min(e.clientX + 14, window.innerWidth - 300) + "px";
    tipEl.style.top = (e.clientY + 12) + "px";
  };
  canvas.onmouseleave = () => { tipEl.style.display = "none"; };
}

/* ---------------- stick spectrum ----------------
   opts: { peaks:[{x, I (0–1), label?, tip?}], xLabel, reverseX, xMin, xMax, color, labelCount } */
function stickChart(canvas, opts) {
  const { ctx, W, H } = setupCanvas(canvas);
  const padL = 18, padR = 18, padT = 22, padB = 34;
  const pw = W - padL - padR, ph = H - padT - padB;
  ctx.clearRect(0, 0, W, H);
  const peaks = opts.peaks || [];
  if (!peaks.length) return;
  const xs = peaks.map(p => p.x);
  let lo = opts.xMin ?? Math.min(...xs), hi = opts.xMax ?? Math.max(...xs);
  if (hi === lo) { lo -= 1; hi += 1; }
  const span = hi - lo; lo -= span * 0.04; hi += span * 0.04;
  const X = v => opts.reverseX ? padL + (hi - v) / (hi - lo) * pw : padL + (v - lo) / (hi - lo) * pw;
  const Y = I => padT + ph - Math.max(0, Math.min(1, I)) * ph;
  const color = opts.color || VIZ.series[0];

  ctx.font = VIZ.font;
  ctx.strokeStyle = VIZ.grid; ctx.lineWidth = 1;
  ctx.fillStyle = VIZ.muted; ctx.textAlign = "center"; ctx.textBaseline = "top";
  const step = niceStep((hi - lo) / 6);
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    const x = X(v);
    ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + ph); ctx.stroke();
    ctx.fillText(+v.toFixed(6), x, padT + ph + 7);
  }
  ctx.strokeStyle = VIZ.baseline;
  ctx.beginPath(); ctx.moveTo(padL, padT + ph); ctx.lineTo(padL + pw, padT + ph); ctx.stroke();
  if (opts.xLabel) { ctx.fillStyle = VIZ.muted; ctx.textAlign = "right"; ctx.fillText(opts.xLabel, padL + pw, padT + ph + 20); }

  ctx.strokeStyle = color; ctx.lineWidth = 2;
  peaks.forEach(p => {
    const x = X(p.x);
    ctx.beginPath(); ctx.moveTo(x, padT + ph); ctx.lineTo(x, Y(p.I ?? 1)); ctx.stroke();
  });
  // label the strongest few peaks
  const n = opts.labelCount ?? 6;
  ctx.fillStyle = VIZ.ink; ctx.textAlign = "center"; ctx.textBaseline = "bottom";
  [...peaks].sort((a, b) => (b.I ?? 1) - (a.I ?? 1)).slice(0, n).forEach(p => {
    if (p.label != null) ctx.fillText(p.label, X(p.x), Y(p.I ?? 1) - 3);
  });

  canvas.onmousemove = e => {
    const r = canvas.getBoundingClientRect();
    const mx = e.clientX - r.left;
    let best = null, bd = 9;
    peaks.forEach(p => { const d = Math.abs(X(p.x) - mx); if (d < bd) { bd = d; best = p; } });
    if (!best) { tipEl.style.display = "none"; return; }
    tipEl.innerHTML = `<div class="row"><span class="dot" style="background:${color}"></span><b>${best.x}</b>${opts.xUnit ? " " + opts.xUnit : ""}</div>${best.tip ? `<div class="t">${best.tip}</div>` : ""}`;
    tipEl.style.display = "block";
    tipEl.style.left = Math.min(e.clientX + 14, window.innerWidth - 300) + "px";
    tipEl.style.top = (e.clientY + 12) + "px";
  };
  canvas.onmouseleave = () => { tipEl.style.display = "none"; };
}

function niceStep(raw) {
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  const m = raw / p;
  return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p;
}

window.ChemCharts = { lineChart, barChart, stickChart, VIZ, fmt };
