/* ChemSim — boot: nav, theme flip, server status, lazy module init */

(function () {
  const nav = document.getElementById("nav");
  const inited = new Set();

  const initFor = {
    kinetics: () => ChemLabs.initKinetics().then(() => ChemLabs.initEquilibrium()),
    equilibrium: () => Promise.resolve(),           // shares init with kinetics (mech list)
    electrochem: () => ChemLabs.initElectrochem(),
    synthesis: () => ChemLabs.initSynthesis(),
    stoich: () => Promise.resolve(ChemLabs.initStoich()),
    wetlab: () => ChemBench.initWetlab(),
    solutions: () => ChemLabs2.initSolutions(),
    rxnlab: () => Promise.resolve(ChemLabs2.initRxnLab()),
    organic: () => ChemLabs2.initOrganic(),
    coord: () => ChemLabs2.initCoordination(),
    polymers: () => ChemLabs2.initPolymers(),
    nuclear: () => ChemLabs2.initNuclear(),
    crystals: () => ChemLabs2.initCrystals(),
    qualtests: () => ChemLabs2.initQualTests(),
    ptable: () => ChemLabs2.initPTable(),
    alloys: () => ChemAlloys.init(),
    kg: () => ChemKG.init(),
    playground: () => ChemPlay.initPlayground(),
  };

  async function activate(name) {
    document.querySelectorAll(".chan").forEach(c => c.classList.toggle("active", c.dataset.panel === name));
    document.querySelectorAll(".panel").forEach(p => p.classList.toggle("active", p.id === "panel-" + name));
    document.body.classList.toggle("play-mode", name === "playground");
    if (name !== "kg" && location.hash.startsWith("#kg=")) history.replaceState(null, "", location.pathname);
    const key = name === "equilibrium" ? "kinetics" : name;
    if (!inited.has(key)) {
      inited.add(key);
      try { await initFor[key](); } catch (e) { console.error("init failed:", key, e); inited.delete(key); }
    }
  }

  window.ChemNav = { activate };

  nav.addEventListener("click", e => {
    const b = e.target.closest(".chan");
    if (b) activate(b.dataset.panel);
  });

  // server status lamp
  fetch("/api/kinetics/mechanisms").then(r => {
    const lamp = document.getElementById("serverLamp"), st = document.getElementById("serverStatus");
    if (r.ok) { lamp.classList.add("on"); st.textContent = "cantera · knowledge graph online"; }
    else { lamp.classList.add("err"); st.textContent = "backend error"; }
  }).catch(() => {
    document.getElementById("serverLamp").classList.add("err");
    document.getElementById("serverStatus").textContent = "backend offline";
  });

  // deep link: #kg=<node id> opens that node's dossier
  const m = location.hash.match(/^#kg=(.+)$/);
  if (m) ChemKG.open(decodeURIComponent(m[1]));
  else activate("kinetics");
})();
