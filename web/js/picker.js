/* ChemSim — species picker.
   Attaches a knowledge-graph search box to any equation / mixture input so
   species can be found by name, formula or synonym and inserted, instead of typed.

   ChemPicker.attach(input, { mode: "equation" | "mixture" | "single",
                              mechanism: () => "gri30",      // restrict to a Cantera mechanism
                              onPick: (hit) => {} })          // custom handler (mode "single") */

(function () {
  const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const sub = f => esc(f || "").replace(/(\d+)/g, "<sub>$1</sub>");

  function insertEquation(input, formula, side) {
    const v = input.value.trim();
    const m = v.match(/\s*(->|→|=>|=)\s*/);
    let lhs = v, rhs = "", arrow = " -> ";
    if (m) { lhs = v.slice(0, m.index).trim(); rhs = v.slice(m.index + m[0].length).trim(); }
    if (side === "product") rhs = rhs ? `${rhs} + ${formula}` : formula;
    else lhs = lhs ? `${lhs} + ${formula}` : formula;
    input.value = rhs || m ? `${lhs}${arrow}${rhs}` : lhs;
  }

  function insertMixture(input, name) {
    const parts = input.value.split(",").map(s => s.trim()).filter(Boolean);
    if (parts.some(p => p.split(":")[0].trim() === name)) return;
    parts.push(`${name}:1`);
    input.value = parts.join(", ");
  }

  function attach(input, opts = {}) {
    const mode = opts.mode || "equation";
    const wrap = document.createElement("div");
    wrap.className = "picker";
    wrap.innerHTML = `
      <div class="picker-row">
        <span class="picker-ico" aria-hidden="true">⌕</span>
        <input type="text" class="picker-q" placeholder="${esc(opts.placeholder || "search species by name, formula or synonym…")}" spellcheck="false" autocomplete="off">
      </div>
      <div class="picker-list" hidden></div>`;
    input.insertAdjacentElement("afterend", wrap);
    const q = wrap.querySelector(".picker-q"), list = wrap.querySelector(".picker-list");
    let hits = [], active = -1, timer = null, seq = 0;

    async function run() {
      const text = q.value.trim();
      if (!text) { list.hidden = true; return; }
      const my = ++seq;
      const params = new URLSearchParams({ q: text, limit: 10, formulaOnly: "true",
                                           types: opts.types || "Molecule,Element,Species,Complex" });
      const mech = opts.mechanism && opts.mechanism();
      if (mech) params.set("mechanism", mech);
      try {
        const res = await api.get("/api/kg/search?" + params);
        if (my !== seq) return;
        hits = res.filter(h => h.eqFormula);
        active = hits.length ? 0 : -1;
        render();
      } catch (e) { list.innerHTML = `<div class="picker-empty">${esc(e.message)}</div>`; list.hidden = false; }
    }

    function render() {
      if (!hits.length) {
        list.innerHTML = `<div class="picker-empty">No match in the knowledge graph${opts.mechanism && opts.mechanism() ? " for this mechanism" : ""}.
          <a href="#" class="picker-kg">Look it up in the Knowledge Graph →</a></div>`;
        list.querySelector(".picker-kg").onclick = ev => { ev.preventDefault(); window.ChemKG && ChemKG.open(null, q.value.trim()); };
        list.hidden = false;
        return;
      }
      list.innerHTML = hits.map((h, i) => `
        <div class="picker-item${i === active ? " on" : ""}" data-i="${i}">
          <div class="pi-main">
            <span class="pi-f mono">${sub(h.eqFormula)}</span>
            <span class="pi-name">${esc(h.label)}</span>
            <span class="pi-type">${esc(h.type)}</span>
          </div>
          <div class="pi-act">
            ${mode === "equation" ? `<button type="button" data-side="reactant">+ reactant</button><button type="button" data-side="product">+ product</button>`
              : `<button type="button" data-side="add">${mode === "single" ? "use" : "+ add"}</button>`}
            <button type="button" class="pi-info" title="open in Knowledge Graph" data-kg="${esc(h.id)}">ⓘ</button>
          </div>
        </div>`).join("");
      list.hidden = false;
    }

    function pick(i, side) {
      const h = hits[i];
      if (!h) return;
      if (mode === "equation") insertEquation(input, h.eqFormula, side || "reactant");
      else if (mode === "mixture") insertMixture(input, h.mechanismName || h.eqFormula);
      if (opts.onPick) opts.onPick(h, side);
      input.dispatchEvent(new Event("input", { bubbles: true }));
      input.dispatchEvent(new Event("change", { bubbles: true }));
      q.value = ""; list.hidden = true;
      q.focus();
    }

    q.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 140); });
    q.addEventListener("keydown", e => {
      if (list.hidden) return;
      if (e.key === "ArrowDown") { active = Math.min(active + 1, hits.length - 1); render(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { active = Math.max(active - 1, 0); render(); e.preventDefault(); }
      else if (e.key === "Enter") { e.preventDefault(); if (active >= 0) pick(active, e.shiftKey ? "product" : "reactant"); }
      else if (e.key === "Escape") { list.hidden = true; }
    });
    list.addEventListener("mousedown", e => e.preventDefault());
    list.addEventListener("click", e => {
      const info = e.target.closest("[data-kg]");
      if (info) { window.ChemKG && ChemKG.open(info.dataset.kg); return; }
      const item = e.target.closest(".picker-item");
      if (!item) return;
      const btn = e.target.closest("button[data-side]");
      pick(+item.dataset.i, btn ? btn.dataset.side : undefined);
    });
    q.addEventListener("blur", () => setTimeout(() => { list.hidden = true; }, 150));
    q.addEventListener("focus", () => { if (q.value.trim()) run(); });
    if (mode === "equation") {
      const hint = document.createElement("small");
      hint.className = "hint";
      hint.innerHTML = "Enter adds a reactant · Shift+Enter a product · ⓘ opens the species' lineage";
      wrap.appendChild(hint);
    }
    return { wrap, input: q };
  }

  window.ChemPicker = { attach, sub, esc };
})();
