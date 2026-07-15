/* ChemSim — kids' playground: experiment cards + canvas particle scenes */

async function initPlayground() {
  const $ = id => document.getElementById(id);
  const experiments = await api.get("/api/playground/experiments");
  const grid = $("playGrid");
  const badgeName = { kitchen: "🏠 kitchen-safe", goggles: "🥽 school demo", pro: "🎓 pros only" };

  grid.innerHTML = experiments.map(e => `
    <div class="play-card" data-id="${e.id}">
      <span class="pemoji">${e.emoji}</span>
      <h3>${e.title}</h3>
      <span class="ptag">${e.tagline}</span><br>
      <span class="badge ${e.safety}">${badgeName[e.safety]}</span>
    </div>`).join("");

  let currentAnim = null;

  grid.onclick = ev => {
    const card = ev.target.closest(".play-card");
    if (!card) return;
    const exp = experiments.find(e => e.id === card.dataset.id);
    grid.hidden = true;
    $("playDetail").hidden = false;
    $("playInfo").innerHTML = `
      <h3>${exp.emoji} ${exp.title}</h3>
      <div class="ptagline">${exp.tagline} · <span class="badge ${exp.safety}">${badgeName[exp.safety]}</span></div>
      <div class="block"><h4>The story</h4><p>${exp.story}</p></div>
      <div class="block"><h4>The real science</h4><p>${exp.science}</p></div>
      <div class="block eq"><h4>The honest equation</h4><p>${exp.equation}</p></div>
      <div class="block fun"><h4>Wow fact</h4><p>${exp.funFact}</p></div>`;
    runScene(exp);
    $("playRun").onclick = () => runScene(exp);
  };

  $("playBack").onclick = () => {
    $("playDetail").hidden = true;
    grid.hidden = false;
    if (currentAnim) cancelAnimationFrame(currentAnim);
  };

  /* -------- particle scenes -------- */
  function runScene(exp) {
    if (currentAnim) cancelAnimationFrame(currentAnim);
    const cv = $("playCanvas"), ctx = cv.getContext("2d");
    const W = cv.width, H = cv.height;
    const colors = exp.anim.colors;
    const kind = exp.anim.kind;
    const parts = [];
    const t0 = performance.now();
    const dur = (exp.anim.duration || 5) * 1000;
    const rnd = (a, b) => a + Math.random() * (b - a);
    const pick = arr => arr[(Math.random() * arr.length) | 0];

    function spawn(n, f) { for (let i = 0; i < n; i++) parts.push(f()); }

    const spawners = {
      eruption: () => spawn(6, () => ({ x: W / 2 + rnd(-14, 14), y: H * 0.62, vx: rnd(-2.4, 2.4), vy: rnd(-9, -4.5), r: rnd(4, 11), c: pick(colors), g: 0.16, fade: 0.008 })),
      geyser:   () => spawn(7, () => ({ x: W / 2 + rnd(-8, 8), y: H * 0.7, vx: rnd(-1.2, 1.2), vy: rnd(-12, -7), r: rnd(3, 8), c: pick(colors), g: 0.13, fade: 0.007 })),
      foam:     () => spawn(5, () => ({ x: W / 2 + rnd(-30, 30), y: H * 0.66 - (performance.now() - t0) / 28, vx: rnd(-0.7, 0.7), vy: rnd(-1.6, -0.5), r: rnd(6, 15), c: pick(colors), g: -0.004, fade: 0.004, ring: true })),
      sparkle:  () => spawn(3, () => ({ x: rnd(W * 0.25, W * 0.75), y: rnd(40, 90), vx: rnd(-0.25, 0.25), vy: rnd(0.7, 1.7), r: rnd(2, 4.5), c: pick(colors), g: 0.012, fade: 0.004, twinkle: true })),
      rainbow:  () => spawn(2, () => ({ x: rnd(30, W - 30), y: rnd(40, H - 60), vx: 0, vy: 0, r: rnd(9, 26), c: pick(colors), g: 0, fade: 0.012, bloom: 0.35 })),
      flames:   () => spawn(6, () => { const lane = (Math.random() * colors.length) | 0; return { x: 40 + lane * ((W - 80) / (colors.length - 1)) + rnd(-7, 7), y: H * 0.8, vx: rnd(-0.4, 0.4), vy: rnd(-3.4, -1.8), r: rnd(4, 9), c: colors[lane], g: -0.02, fade: 0.014, flame: true }; }),
      swirl:    () => spawn(3, () => { const ang = rnd(0, Math.PI * 2); return { x: W / 2, y: H / 2, ang, rad: rnd(6, 16), spin: rnd(0.03, 0.07) * (Math.random() < 0.5 ? 1 : -1), grow: rnd(0.9, 1.7), r: rnd(4, 9), c: pick(colors), fade: 0.006, orbit: true }; }),
      glow:     () => spawn(2, () => ({ x: rnd(40, W - 40), y: rnd(40, H - 40), vx: rnd(-0.35, 0.35), vy: rnd(-0.35, 0.35), r: rnd(5, 12), c: pick(colors), g: 0, fade: 0.006, bloom: 0.7 })),
      blob:     () => spawn(1, () => ({ x: W / 2 + rnd(-55, 55), y: H / 2 + rnd(-35, 35), vx: rnd(-0.5, 0.5), vy: rnd(-0.5, 0.5), r: rnd(16, 40), c: pick(colors), g: 0, fade: 0.005, squish: rnd(0.5, 1.6) })),
      reveal:   () => spawn(2, () => ({ x: rnd(W * 0.2, W * 0.8), y: rnd(H * 0.3, H * 0.62), vx: 0, vy: 0, r: rnd(3, 7), c: colors[1], g: 0, fade: -0.012, maxA: 0.9 })),
      crystal:  () => spawn(1, () => ({ x: W / 2 + rnd(-60, 60), y: H * 0.32 + rnd(0, H * 0.4), vx: 0, vy: 0, r: 0.5, c: pick(colors), g: 0, fade: 0, growTo: rnd(5, 13), gem: true })),
      bounce:   () => { if (parts.filter(p => p.raisin).length < 7) spawn(1, () => ({ x: rnd(60, W - 60), y: H * 0.75, vx: rnd(-0.3, 0.3), vy: -rnd(1.4, 2.4), r: rnd(7, 10), c: colors[0], g: 0.05, fade: 0, raisin: true, flip: rnd(1800, 3200), born: performance.now() })); spawn(2, () => ({ x: rnd(50, W - 50), y: H * 0.9, vx: 0, vy: rnd(-2.4, -1.2), r: rnd(1.5, 3), c: "#bcd9e8", g: 0, fade: 0.01 })); },
    };

    function frame(now) {
      const el = now - t0;
      // background wash
      ctx.fillStyle = kind === "glow" ? "#1c2230" : "#fffdf7";
      ctx.fillRect(0, 0, W, H);
      if (kind === "reveal") { // paper
        ctx.fillStyle = colors[0]; ctx.fillRect(30, 40, W - 60, H - 120);
      }
      if (kind === "eruption" || kind === "geyser") { // vessel
        ctx.fillStyle = "#e8d9c4";
        ctx.beginPath();
        ctx.moveTo(W / 2 - 90, H - 40); ctx.lineTo(W / 2 - 26, H * 0.6); ctx.lineTo(W / 2 + 26, H * 0.6); ctx.lineTo(W / 2 + 90, H - 40);
        ctx.closePath(); ctx.fill();
      }
      if (kind === "bounce" || kind === "foam") { // glass
        ctx.strokeStyle = "#9db2bd"; ctx.lineWidth = 5;
        ctx.strokeRect(W * 0.18, H * 0.28, W * 0.64, H * 0.62);
        ctx.fillStyle = kind === "bounce" ? "#f3e9c8aa" : "#dff0f5aa";
        ctx.fillRect(W * 0.18, H * 0.42, W * 0.64, H * 0.48);
      }
      if (kind === "crystal") { // jar + string
        ctx.strokeStyle = "#9db2bd"; ctx.lineWidth = 5;
        ctx.strokeRect(W * 0.22, H * 0.22, W * 0.56, H * 0.66);
        ctx.strokeStyle = "#b9a88a"; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(W / 2, H * 0.22); ctx.lineTo(W / 2, H * 0.7); ctx.stroke();
      }

      if (el < dur) spawners[kind]();

      for (let i = parts.length - 1; i >= 0; i--) {
        const p = parts[i];
        if (p.orbit) {
          p.ang += p.spin; p.rad += p.grow;
          p.x = W / 2 + Math.cos(p.ang) * p.rad;
          p.y = H / 2 + Math.sin(p.ang) * p.rad;
        } else {
          p.vy = (p.vy || 0) + (p.g || 0);
          p.x += p.vx || 0; p.y += p.vy || 0;
        }
        if (p.raisin) { // bounce between surface and bottom
          if (p.y < H * 0.45) p.vy = Math.abs(p.vy) * 0.6 + 0.4;
          if (p.y > H * 0.86) p.vy = -rnd(1.4, 2.6);
        }
        if (p.growTo && p.r < p.growTo) p.r += 0.04;
        p.a = p.a === undefined ? (p.fade < 0 ? 0 : 1) : p.a - (p.fade || 0);
        if (p.fade < 0) p.a = Math.min((p.maxA || 1), p.a - p.fade);
        if (p.a <= 0 || p.y > H + 30) { parts.splice(i, 1); continue; }

        ctx.globalAlpha = Math.max(0, Math.min(p.a, 1));
        ctx.fillStyle = p.c;
        if (p.bloom) {
          const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r * 2.2);
          g.addColorStop(0, p.c); g.addColorStop(1, "transparent");
          ctx.fillStyle = g;
          ctx.beginPath(); ctx.arc(p.x, p.y, p.r * 2.2, 0, Math.PI * 2); ctx.fill();
        } else if (p.gem) {
          ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(Math.PI / 4);
          ctx.fillRect(-p.r / 2, -p.r / 2, p.r, p.r); ctx.restore();
        } else if (p.ring) {
          ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
          ctx.globalAlpha *= 0.5; ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.5;
          ctx.beginPath(); ctx.arc(p.x, p.y, p.r * 0.72, 0, Math.PI * 2); ctx.stroke();
        } else if (p.twinkle) {
          ctx.save(); ctx.translate(p.x, p.y); ctx.rotate((performance.now() / 300) % (Math.PI * 2));
          ctx.fillRect(-p.r, -p.r / 3, p.r * 2, p.r / 1.5);
          ctx.fillRect(-p.r / 3, -p.r, p.r / 1.5, p.r * 2);
          ctx.restore();
        } else if (p.squish) {
          ctx.beginPath(); ctx.ellipse(p.x, p.y, p.r * p.squish, p.r / p.squish, 0, 0, Math.PI * 2); ctx.fill();
        } else {
          ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
        }
        ctx.globalAlpha = 1;
      }

      if (el < dur + 4000 || parts.length) currentAnim = requestAnimationFrame(frame);
    }
    currentAnim = requestAnimationFrame(frame);
  }
}

window.ChemPlay = { initPlayground };
