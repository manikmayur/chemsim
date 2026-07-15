/* ChemSim — wet lab bench: reagent shelf, beaker animation, observation card */

async function initWetlab() {
  const $ = id => document.getElementById(id);
  const reagents = await api.get("/api/wetlab/reagents");
  const shelf = $("shelf");
  const selected = [];

  shelf.innerHTML = reagents.map(r => `
    <div class="bottle" data-id="${r.id}" title="${r.name} — ${r.state}${r.hazard ? " · ⚠ " + r.hazard : ""}">
      <div class="swatch" style="background:${r.color}"></div>
      <span class="bname">${r.name}</span>
      <span class="bformula">${r.formula}</span>
    </div>`).join("");

  shelf.onclick = e => {
    const b = e.target.closest(".bottle");
    if (!b) return;
    const id = b.dataset.id;
    const i = selected.indexOf(id);
    if (i >= 0) selected.splice(i, 1);
    else {
      if (selected.length === 2) {
        const old = selected.shift();
        shelf.querySelector(`[data-id="${old}"]`).classList.remove("sel");
      }
      selected.push(id);
    }
    b.classList.toggle("sel");
    $("mixBtn").disabled = selected.length !== 2;
  };

  let bubbleTimer = null, settleTimer = null;

  $("mixBtn").onclick = async () => {
    clearInterval(bubbleTimer); clearTimeout(settleTimer);
    $("bubbles").innerHTML = ""; $("precip").innerHTML = "";
    $("hazardFlash").setAttribute("opacity", "0");
    try {
      const res = await api.post("/api/wetlab/mix", { reagentA: selected[0], reagentB: selected[1] });
      renderResult(res);
    } catch (err) {
      $("obsCard").innerHTML = `<p class="placeholder">${err.message}</p>`;
    }
  };

  function renderResult(res) {
    const v = res.visual || {};
    const liquid = $("liquid");
    liquid.setAttribute("fill", v.color || "#22303c");

    // temperature
    const dT = v.deltaT || 0;
    $("thermoRead").textContent = `Δ ${dT > 0 ? "+" : ""}${dT.toFixed(1)} °C`;
    $("thermoRead").style.color = dT > 2 ? "#e66767" : dT < -0.5 ? "#3987e5" : "var(--amber)";

    // hazard
    if (v.hazard) {
      const fl = $("hazardFlash");
      fl.setAttribute("opacity", "1");
      liquid.setAttribute("fill", "#3a1418");
    }

    // bubbles
    if (v.gas) {
      const g = $("bubbles");
      const rate = v.gas.rate || 3;
      bubbleTimer = setInterval(() => {
        for (let i = 0; i < Math.ceil(rate / 2); i++) {
          const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
          const x = 90 + Math.random() * 120;
          const r = 2 + Math.random() * 3.5;
          c.setAttribute("cx", x); c.setAttribute("cy", 300); c.setAttribute("r", r);
          c.setAttribute("fill", "rgba(255,255,255,0.55)");
          g.appendChild(c);
          const rise = c.animate(
            [{ transform: "translateY(0)", opacity: 0.8 }, { transform: `translateY(-${120 + Math.random() * 50}px)`, opacity: 0 }],
            { duration: 1400 + Math.random() * 800, easing: "ease-out" });
          rise.onfinish = () => c.remove();
        }
      }, 220);
      // stop after 9 s
      settleTimer = setTimeout(() => clearInterval(bubbleTimer), 9000);
    }

    // precipitate snow
    if (v.precipitate) {
      const g = $("precip");
      let n = 0;
      const snow = setInterval(() => {
        if (++n > 42) { clearInterval(snow); return; }
        const p = document.createElementNS("http://www.w3.org/2000/svg", "rect");
        const x = 84 + Math.random() * 128, size = 2.5 + Math.random() * 3;
        p.setAttribute("x", x); p.setAttribute("y", 175 + Math.random() * 20);
        p.setAttribute("width", size); p.setAttribute("height", size);
        p.setAttribute("rx", 1);
        p.setAttribute("fill", v.precipitate.color);
        g.appendChild(p);
        const fallTo = 296 - Math.random() * 10 - Math.min(n / 6, 6);
        p.animate([{ transform: "translateY(0)" }, { transform: `translateY(${fallTo - (175 + 10)}px)` }],
          { duration: 2400 + Math.random() * 1600, easing: "cubic-bezier(.4,.1,.7,1)", fill: "forwards" });
      }, 90);
    }

    // observation card
    const badge = res.reactionType.startsWith("HAZARD")
      ? `<span class="rtype hazard">${res.reactionType}</span>`
      : `<span class="rtype">${res.reactionType}</span>`;
    $("obsCard").innerHTML = `
      ${badge}
      <p class="obs">${res.observation}</p>
      <div class="oeq">${res.equation}</div>
      <p class="why">${res.explanation}</p>
      ${res.visual && res.visual.precipitate && res.visual.precipitate.ksp
        ? `<p class="why mono" style="font-size:12px">Ksp(${res.visual.precipitate.name}) = ${res.visual.precipitate.ksp} at 25 °C</p>` : ""}
      ${res.safety ? `<p class="safety">⚠ ${res.safety}</p>` : ""}
      ${res.kidLine ? `<p class="kid">🧒 ${res.kidLine}</p>` : ""}`;
  }
}

window.ChemBench = { initWetlab };
