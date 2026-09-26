/* ChemSim — 3-D unit-cell viewer (canvas, no dependencies).
   Drag to rotate, wheel to zoom. Draws the lattice cell(s), nearest-neighbour
   bonds, shaded atoms (depth-sorted), axis labels, a measured NN bond and an
   optional (hkl) lattice plane. */

(function () {
  const COLORS = {
    Cu: "#c47a3a", Ag: "#b9bcc2", Au: "#d4a52c", Al: "#a9b4c2", Fe: "#8c6e5d", Ni: "#7fa08a", Pt: "#c9c4b8",
    Pd: "#9aa3a8", Pb: "#6f7486", Ca: "#8fbf6f", Sr: "#5fae7a", Rh: "#b77a8a", Ir: "#6e7fa8", W: "#7a8ea6",
    Cr: "#8a9bc2", Na: "#9a7fd1", K: "#8e5fc6", Li: "#c77fb8", Mo: "#6ea3a3", Nb: "#78a8b8", Ta: "#6a8fb0",
    V: "#9a9aa8", Ba: "#4fa37f", Si: "#c9a06a", C: "#4a4a4a", Ge: "#8f8f6a", Sn: "#8a8fa0", Po: "#a86a3a",
    Mg: "#6fbf5f", Zn: "#7d8fb0", Ti: "#9aa0a8", Co: "#d0708a", Zr: "#8fb0b0", Cd: "#e0b050", Be: "#a0c060",
    Cl: "#3fa34f", F: "#8fc04f", O: "#d24a3a", S: "#d9b42a", Cs: "#6f4fa8",
  };
  function colorOf(el) {
    if (COLORS[el]) return COLORS[el];
    let h = 0; for (const c of el) h = (h * 31 + c.charCodeAt(0)) % 360;
    return `hsl(${h},45%,55%)`;
  }
  function shade(hex, f) {
    const m = hex.match(/^#(..)(..)(..)$/);
    if (!m) return hex;
    const c = [1, 2, 3].map(i => parseInt(m[i], 16));
    const out = c.map(v => Math.round(f > 0 ? v + (255 - v) * f : v * (1 + f)));
    return `rgb(${out.join(",")})`;
  }

  function create(canvas, tipEl) {
    const st = { cell: null, yaw: -0.62, pitch: 0.38, zoom: 1, style: "ball", bonds: true, plane: null,
                 spin: false, hover: -1 };
    let raf = null;

    function rot(p) {
      const [x, y, z] = p;
      const cy = Math.cos(st.yaw), sy = Math.sin(st.yaw), cp = Math.cos(st.pitch), sp = Math.sin(st.pitch);
      const x1 = cy * x + sy * y, y1 = -sy * x + cy * y;
      // z up on screen: screen-y = -(z*cp - y1*sp), depth = y1*cp + z*sp
      return [x1, z * cp - y1 * sp, y1 * cp + z * sp];
    }

    function layout() {
      const c = st.cell;
      const L = c.lattice, n = c.reps;
      const corners = [];
      for (const i of [0, n]) for (const j of [0, n]) for (const k of [0, n])
        corners.push([0, 1, 2].map(d => i * L[0][d] + j * L[1][d] + k * L[2][d]));
      const ctr = [0, 1, 2].map(d => corners.reduce((s, p) => s + p[d], 0) / 8);
      const rad = Math.max(...corners.map(p => Math.hypot(p[0] - ctr[0], p[1] - ctr[1], p[2] - ctr[2])));
      return { ctr, rad };
    }

    function draw() {
      const c = st.cell;
      if (!c) return;
      const dpr = window.devicePixelRatio || 1;
      const W = canvas.clientWidth || 520, H = parseInt(canvas.getAttribute("height")) || 420;
      canvas.width = W * dpr; canvas.height = H * dpr; canvas.style.height = H + "px";
      const ctx = canvas.getContext("2d");
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      const { ctr, rad } = layout();
      const scale = Math.min(W, H) * 0.42 / rad * st.zoom;
      const persp = rad * 4.5;
      const proj = p => {
        const r = rot([p[0] - ctr[0], p[1] - ctr[1], p[2] - ctr[2]]);
        const f = persp / (persp + r[2]);
        return { x: W / 2 + r[0] * scale * f, y: H / 2 - r[1] * scale * f, z: r[2], f };
      };
      const L = c.lattice, n = c.reps;
      const at = (i, j, k) => [0, 1, 2].map(d => i * L[0][d] + j * L[1][d] + k * L[2][d]);

      // cell edges (every sub-cell for reps > 1, faint)
      ctx.lineWidth = 1;
      for (let i = 0; i <= n; i++) for (let j = 0; j <= n; j++) for (let k = 0; k <= n; k++) {
        for (const [di, dj, dk] of [[1, 0, 0], [0, 1, 0], [0, 0, 1]]) {
          if (i + di > n || j + dj > n || k + dk > n) continue;
          const a = proj(at(i, j, k)), b = proj(at(i + di, j + dj, k + dk));
          const outer = [i, j, k, i + di, j + dj, k + dk].every(v => v === 0 || v === n) ||
            ((di && (j === 0 || j === n) && (k === 0 || k === n)) || (dj && (i === 0 || i === n) && (k === 0 || k === n)) ||
             (dk && (i === 0 || i === n) && (j === 0 || j === n)));
          ctx.strokeStyle = outer ? "rgba(60,45,30,.55)" : "rgba(60,45,30,.14)";
          ctx.setLineDash(a.z > 0 && b.z > 0 && outer ? [4, 4] : []);
          ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
        }
      }
      ctx.setLineDash([]);

      // (hkl) plane within the first cell
      if (st.plane) {
        const poly = planePolygon(st.plane);
        if (poly.length >= 3) {
          const pts = poly.map(f => proj(at(f[0], f[1], f[2])));
          ctx.fillStyle = "rgba(154,52,18,.16)"; ctx.strokeStyle = "rgba(154,52,18,.7)"; ctx.lineWidth = 1.5;
          ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y));
          ctx.closePath(); ctx.fill(); ctx.stroke();
        }
      }

      // atoms & bonds, painter's algorithm
      const radiusScale = st.style === "space" ? 1.0 : 0.38;
      const P = c.atoms.map(a => proj(a.xyz));
      const items = [];
      if (st.bonds) c.bonds.forEach(([i, j, d], bi) => items.push({ kind: "b", z: (P[i].z + P[j].z) / 2, i, j, d, bi }));
      c.atoms.forEach((a, i) => items.push({ kind: "a", z: P[i].z, i }));
      items.sort((u, v) => v.z - u.z);
      const measured = c.bonds[0];
      st.screen = [];
      for (const it of items) {
        if (it.kind === "b") {
          const a = P[it.i], b = P[it.j];
          const hl = measured && it.bi === 0;
          ctx.strokeStyle = hl ? "rgba(154,52,18,.95)" : "rgba(70,58,44,.5)";
          ctx.lineWidth = (hl ? 3 : 2.2) * (a.f + b.f) / 2;
          ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
        } else {
          const a = c.atoms[it.i], p = P[it.i];
          const rp = (c.radii_pm[a.el] || 100) * radiusScale * scale * p.f;
          const base = colorOf(a.el);
          const g = ctx.createRadialGradient(p.x - rp * 0.35, p.y - rp * 0.35, rp * 0.1, p.x, p.y, rp);
          g.addColorStop(0, shade(base, 0.55)); g.addColorStop(0.55, base); g.addColorStop(1, shade(base, -0.35));
          ctx.fillStyle = g;
          ctx.beginPath(); ctx.arc(p.x, p.y, Math.max(rp, 1.5), 0, Math.PI * 2); ctx.fill();
          ctx.strokeStyle = it.i === st.hover ? "#9a3412" : "rgba(40,30,20,.35)";
          ctx.lineWidth = it.i === st.hover ? 2.5 : 0.8; ctx.stroke();
          st.screen.push({ i: it.i, x: p.x, y: p.y, r: Math.max(rp, 5) });
        }
      }

      // measured nearest-neighbour bond label
      if (st.bonds && measured) {
        const a = P[measured[0]], b = P[measured[1]];
        label(ctx, (a.x + b.x) / 2 + 8, (a.y + b.y) / 2 - 8, `d = ${measured[2]} pm`, "#9a3412");
      }
      // axis labels at the origin cell
      const o = proj(at(0, 0, 0));
      [["a", at(1, 0, 0)], ["b", at(0, 1, 0)], ["c", at(0, 0, 1)]].forEach(([nm, v]) => {
        const p = proj(v);
        const mx = o.x + (p.x - o.x) * 0.55, my = o.y + (p.y - o.y) * 0.55;
        label(ctx, mx, my, nm, "#2a241d", true);
      });
    }

    function label(ctx, x, y, text, color, italic) {
      ctx.font = `${italic ? "italic 600 14px Fraunces, serif" : "600 11.5px 'IBM Plex Mono', monospace"}`;
      const w = ctx.measureText(text).width;
      ctx.fillStyle = "rgba(255,252,245,.88)";
      ctx.fillRect(x - 3, y - 12, w + 6, 16);
      ctx.fillStyle = color; ctx.textAlign = "left"; ctx.textBaseline = "alphabetic";
      ctx.fillText(text, x, y);
    }

    // polygon where h·x + k·y + l·z = 1 cuts the unit parallelepiped (fractional coords)
    function planePolygon([h, k, l]) {
      const pts = [];
      const E = [];
      for (const a of [0, 1]) for (const b of [0, 1]) {
        E.push([[0, a, b], [1, a, b]], [[a, 0, b], [a, 1, b]], [[a, b, 0], [a, b, 1]]);
      }
      const f = p => h * p[0] + k * p[1] + l * p[2] - 1;
      for (const [p, q] of E) {
        const fp = f(p), fq = f(q);
        if (Math.abs(fp) < 1e-9) pts.push(p);
        if (fp * fq < 0) { const t = fp / (fp - fq); pts.push(p.map((v, i) => v + (q[i] - v) * t)); }
      }
      const uniq = [];
      pts.forEach(p => { if (!uniq.some(u => u.every((v, i) => Math.abs(v - p[i]) < 1e-6))) uniq.push(p); });
      if (uniq.length < 3) return [];
      const c = [0, 1, 2].map(i => uniq.reduce((s, p) => s + p[i], 0) / uniq.length);
      const nrm = [h, k, l];
      const ref = uniq[0].map((v, i) => v - c[i]);
      const cross = (u, v) => [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      const dot = (u, v) => u[0] * v[0] + u[1] * v[1] + u[2] * v[2];
      const ref2 = cross(nrm, ref);
      return uniq.sort((p, q) => {
        const dp = p.map((v, i) => v - c[i]), dq = q.map((v, i) => v - c[i]);
        return Math.atan2(dot(dp, ref2), dot(dp, ref)) - Math.atan2(dot(dq, ref2), dot(dq, ref));
      });
    }

    // interaction
    let drag = null;
    canvas.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY }; canvas.setPointerCapture(e.pointerId); st.spin = false; });
    canvas.addEventListener("pointerup", () => { drag = null; });
    canvas.addEventListener("pointermove", e => {
      if (drag) {
        st.yaw += (e.clientX - drag.x) * 0.01;
        st.pitch = Math.max(-1.45, Math.min(1.45, st.pitch + (e.clientY - drag.y) * 0.01));
        drag = { x: e.clientX, y: e.clientY };
        draw();
        return;
      }
      const r = canvas.getBoundingClientRect();
      const mx = e.clientX - r.left, my = e.clientY - r.top;
      let hit = -1;
      for (let s = (st.screen || []).length - 1; s >= 0; s--) {
        const a = st.screen[s];
        if (Math.hypot(mx - a.x, my - a.y) <= a.r) { hit = a.i; break; }
      }
      if (hit !== st.hover) { st.hover = hit; draw(); }
      if (tipEl) {
        if (hit < 0) { tipEl.style.display = "none"; return; }
        const a = st.cell.atoms[hit];
        const site = (st.cell.measurements.sites || []).find(s => s.species === a.el);
        tipEl.innerHTML = `<div class="row"><b>${a.el}</b>&nbsp;at (${a.frac.map(v => +v.toFixed(3)).join(", ")})</div>` +
          (site ? `<div class="t">CN ${site.cn} → ${site.neighbours.join(", ")} at ${site.d1_pm} pm</div>` : "");
        tipEl.style.display = "block";
        tipEl.style.left = Math.min(e.clientX + 14, window.innerWidth - 300) + "px";
        tipEl.style.top = (e.clientY + 12) + "px";
      }
    });
    canvas.addEventListener("pointerleave", () => { if (tipEl) tipEl.style.display = "none"; st.hover = -1; draw(); });
    canvas.addEventListener("wheel", e => {
      e.preventDefault();
      st.zoom = Math.max(0.4, Math.min(3, st.zoom * (e.deltaY < 0 ? 1.1 : 0.9)));
      draw();
    }, { passive: false });
    window.addEventListener("resize", () => draw());

    function loop() {
      if (st.spin) { st.yaw += 0.006; draw(); }
      raf = requestAnimationFrame(loop);
    }
    loop();

    return {
      set(cell) { st.cell = cell; draw(); },
      style(s) { st.style = s; draw(); },
      bonds(b) { st.bonds = b; draw(); },
      plane(hkl) { st.plane = hkl; draw(); },
      spin(on) { st.spin = on; },
      reset() { st.yaw = -0.62; st.pitch = 0.38; st.zoom = 1; draw(); },
      view(yaw, pitch) { st.yaw = yaw; st.pitch = pitch; draw(); },
      redraw: draw,
      colorOf,
    };
  }

  window.Crystal3D = { create, colorOf };
})();
