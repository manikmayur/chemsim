"""Kids' Chemistry Playground: famous fun demos, each grounded in the real
reaction, with a kid-level story, the honest equation, and a safety rating.

safety: "kitchen" = do at home with a grown-up, "goggles" = school lab demo,
"pro" = trained-demonstrator only, watch the video instead.
"""

EXPERIMENTS = [
    {
        "id": "volcano",
        "title": "Baking Soda Volcano",
        "emoji": "🌋",
        "tagline": "The classic kitchen eruption",
        "story": "Vinegar (an acid) meets baking soda (a base). They trade tiny pieces and make "
                 "a gas called carbon dioxide — SO many bubbles so fast that the foam has nowhere "
                 "to go but UP and out of the volcano!",
        "science": "Acid–base reaction producing CO₂ gas. The bubbles are carbon dioxide escaping "
                   "the liquid; dish soap traps them into foam. Slightly endothermic — the mix gets colder.",
        "equation": "CH₃COOH + NaHCO₃ → CH₃COONa + H₂O + CO₂↑",
        "funFact": "The same gas that makes your volcano erupt makes soda pop fizzy and bread rise!",
        "safety": "kitchen",
        "anim": {"kind": "eruption", "colors": ["#ff6b35", "#f7c59f", "#ffffff"], "gas": True, "duration": 4},
    },
    {
        "id": "elephant",
        "title": "Elephant Toothpaste",
        "emoji": "🐘",
        "tagline": "A giant snake of warm foam",
        "story": "Hydrogen peroxide really wants to become plain water, but it's shy and slow. "
                 "Add a helper (yeast or potassium iodide — a catalyst!) and it happens in a flash, "
                 "spitting out oxygen gas that whips the soap into a huge cozy foam snake.",
        "science": "Catalytic decomposition: 2H₂O₂ → 2H₂O + O₂. The catalyst (KI or the catalase enzyme "
                   "in yeast) speeds the reaction thousands of times without being consumed. Exothermic — "
                   "the foam is warm and steamy.",
        "equation": "2H₂O₂ --(KI or catalase)--> 2H₂O + O₂↑",
        "funFact": "Your own liver makes catalase — the same catalyst — to protect you from peroxide "
                   "your cells produce!",
        "safety": "goggles",
        "anim": {"kind": "foam", "colors": ["#fdf3d8", "#f8e2a0", "#fce9b8"], "gas": True, "duration": 5},
    },
    {
        "id": "cabbage",
        "title": "Red Cabbage Rainbow",
        "emoji": "🌈",
        "tagline": "One juice, every color",
        "story": "Red cabbage juice is a mood ring for liquids! It contains a pigment that changes "
                 "color depending on how sour (acid) or soapy (base) something is. Lemon juice turns "
                 "it pink, baking soda turns it blue-green, washing soda turns it yellow!",
        "science": "Anthocyanin pigments are natural pH indicators: their molecular structure (and so the "
                   "light they absorb) shifts with proton concentration. Red/pink below pH 3, purple ~7, "
                   "blue-green ~9–11, yellow above 12.",
        "equation": "Anthocyanin-H (pink, acid) ⇌ Anthocyanin⁻ (blue/green, base)",
        "funFact": "Hydrangea flowers do this in slow motion — the same bloom is blue in acidic soil "
                   "and pink in basic soil!",
        "safety": "kitchen",
        "anim": {"kind": "rainbow", "colors": ["#e84393", "#8e44ad", "#2e86c1", "#1abc9c", "#f1c40f"], "gas": False, "duration": 6},
    },
    {
        "id": "mentos",
        "title": "Mentos + Soda Geyser",
        "emoji": "⛲",
        "tagline": "A 5-meter fountain from candy",
        "story": "Surprise: this one is NOT a chemical reaction! Soda is full of squeezed-in CO₂ gas. "
                 "A Mentos candy looks smooth but is secretly covered in millions of tiny pits — "
                 "perfect launch pads where bubbles can form all at once. WHOOSH!",
        "science": "Physical process: heterogeneous bubble nucleation. The candy's rough surface provides "
                   "enormous nucleation-site density, releasing the dissolved CO₂ (held at ~4 atm) almost "
                   "instantly. Diet soda works best — no sticky sugar, lower surface tension.",
        "equation": "CO₂(dissolved) → CO₂(gas)   (nucleation, not reaction)",
        "funFact": "Scientists measured Mentos geysers reaching over 5 meters. Do it OUTSIDE.",
        "safety": "kitchen",
        "anim": {"kind": "geyser", "colors": ["#6f4e37", "#a67b5b", "#e8d5c4"], "gas": True, "duration": 4},
    },
    {
        "id": "goldenrain",
        "title": "Golden Rain",
        "emoji": "✨",
        "tagline": "Glittering gold crystals from two clear liquids",
        "story": "Two see-through liquids meet... and suddenly the beaker snows GOLD! Tiny flat "
                 "crystals of lead iodide sparkle down like glitter in sunlight.",
        "science": "Precipitation: Pb²⁺ + 2I⁻ → PbI₂↓ (Ksp = 9.8×10⁻⁹). Heating dissolves the precipitate; "
                   "slow cooling regrows it as large hexagonal plates that glint as they tumble — 'golden rain'.",
        "equation": "Pb(NO₃)₂ + 2KI → PbI₂↓ + 2KNO₃",
        "funFact": "The 'gold' is really lead iodide — beautiful but toxic, which is why this one stays "
                   "in the (virtual) lab.",
        "safety": "pro",
        "anim": {"kind": "sparkle", "colors": ["#f7dc2e", "#f4d03f", "#fff8dc"], "gas": False, "duration": 6},
    },
    {
        "id": "flames",
        "title": "Rainbow Flame Colors",
        "emoji": "🔥",
        "tagline": "Why fireworks have colors",
        "story": "Every metal has a secret color it shows only in a flame! Copper burns green-blue, "
                 "strontium screams red, sodium glows orange. Fireworks are just metal salts and this trick.",
        "science": "Flame heat promotes valence electrons to higher energy levels; falling back, each element "
                   "emits photons at its own fixed wavelengths (Na 589 nm orange, Cu ~515 nm green, "
                   "Sr 606–688 nm red, K 766 nm lilac). This is atomic emission — the same physics as neon signs.",
        "equation": "Na* → Na + photon (589 nm)",
        "funFact": "Astronomers use these exact color fingerprints to know what faraway stars are made of "
                   "without ever visiting them!",
        "safety": "pro",
        "anim": {"kind": "flames", "colors": ["#e74c3c", "#e67e22", "#f1c40f", "#2ecc71", "#3498db", "#9b59b6"], "gas": False, "duration": 6},
    },
    {
        "id": "milkfireworks",
        "title": "Magic Milk Fireworks",
        "emoji": "🥛",
        "tagline": "Colors that dance and swirl",
        "story": "Drop food coloring on milk — it just sits there. Now touch the middle with a soapy "
                 "cotton bud and FWOOSH — the colors race away and swirl like fireworks!",
        "science": "Surface tension physics + a bit of chemistry: soap molecules have water-loving heads and "
                   "fat-loving tails. They rush to grab milk-fat droplets, collapsing the surface tension "
                   "where they land; the surface pulls away toward higher-tension regions (the Marangoni "
                   "effect), dragging the dye along.",
        "equation": "soap → micelles around fat droplets (no new substance formed)",
        "funFact": "This is exactly how soap cleans greasy dishes — you're watching dish-washing in slow motion!",
        "safety": "kitchen",
        "anim": {"kind": "swirl", "colors": ["#e84393", "#3498db", "#f1c40f", "#2ecc71"], "gas": False, "duration": 6},
    },
    {
        "id": "glow",
        "title": "Glow Stick Chemistry",
        "emoji": "🌟",
        "tagline": "Light with zero heat",
        "story": "Crack! You just broke a tiny glass tube inside the stick, letting two liquids meet. "
                 "Their reaction pumps energy into a dye, and the dye sheds that energy as pure light — "
                 "no battery, no heat, just chemistry glowing.",
        "science": "Chemiluminescence: hydrogen peroxide oxidizes diphenyl oxalate to an unstable dioxetanedione, "
                   "which transfers energy to a fluorescent dye; the excited dye emits a photon. Warm water "
                   "speeds the kinetics (brighter, shorter); the freezer slows it (dimmer, lasts days).",
        "equation": "peroxide + diphenyl oxalate → CO₂ + energized dye → light",
        "funFact": "Fireflies do the same trick with an enzyme called luciferase — chemistry is how they text each other!",
        "safety": "kitchen",
        "anim": {"kind": "glow", "colors": ["#7fff00", "#00e5ff", "#ff80ab"], "gas": False, "duration": 6},
    },
    {
        "id": "oobleck",
        "title": "Oobleck — Liquid or Solid?",
        "emoji": "🫠",
        "tagline": "Punch it: solid. Sink in: liquid.",
        "story": "Mix cornstarch and water. Squeeze it — it's a hard ball! Open your hand — it melts "
                 "through your fingers. It can't decide what it is, and that's the fun.",
        "science": "A shear-thickening non-Newtonian fluid: under sudden stress the suspended starch grains "
                   "jam against each other and the mixture behaves as a solid; under slow stress they have "
                   "time to slide past one another and it flows.",
        "equation": "no reaction — a physical suspension (≈2 parts cornstarch : 1 part water)",
        "funFact": "People have literally run across swimming pools filled with oobleck — but stand still and you sink!",
        "safety": "kitchen",
        "anim": {"kind": "blob", "colors": ["#a8e6cf", "#dcedc1", "#ffffff"], "gas": False, "duration": 5},
    },
    {
        "id": "invisibleink",
        "title": "Invisible Ink",
        "emoji": "🕵️",
        "tagline": "Secret messages in lemon juice",
        "story": "Write with lemon juice, let it dry — invisible! Warm the paper (grown-up + iron or "
                 "lamp) and your secret message appears in brown, like magic toast.",
        "science": "Lemon juice weakens paper fibers where it dries. Gentle heat oxidizes and caramelizes "
                   "those organic compounds (the same browning chemistry as toast — Maillard-type and "
                   "caramelization reactions) before the plain paper browns.",
        "equation": "sugars + citric acid + heat → brown oxidation products",
        "funFact": "Real spies used invisible inks for centuries — the CIA only declassified its favorite "
                   "recipes in 2011!",
        "safety": "kitchen",
        "anim": {"kind": "reveal", "colors": ["#fdf6e3", "#8b5a2b"], "gas": False, "duration": 5},
    },
    {
        "id": "crystalgarden",
        "title": "Overnight Crystal Garden",
        "emoji": "💎",
        "tagline": "Grow your own gems",
        "story": "Stir sugar or salt into hot water until no more will dissolve. Hang a string in the "
                 "jar and wait... by tomorrow, chunky crystals are climbing the string like frost!",
        "science": "Supersaturation and nucleation: hot water dissolves more solute than cold. As the "
                   "solution cools it becomes supersaturated; excess solute deposits onto the string "
                   "(a nucleation site) in the compound's natural crystal lattice — cubes for salt, "
                   "monoclinic prisms for sugar.",
        "equation": "solute(aq, supersaturated) → solute(s, crystal)",
        "funFact": "Rock candy is just this experiment, eaten. The biggest natural crystals ever found "
                   "(Cave of Crystals, Mexico) are 12-meter gypsum beams grown the same way over 500,000 years!",
        "safety": "kitchen",
        "anim": {"kind": "crystal", "colors": ["#b2ebf2", "#e0f7fa", "#ffffff"], "gas": False, "duration": 6},
    },
    {
        "id": "dancingraisins",
        "title": "Dancing Raisins",
        "emoji": "🕺",
        "tagline": "Raisins that can't stop bouncing",
        "story": "Drop raisins in fizzy water. They sink... then bubbles stick to their wrinkly skin "
                 "like tiny life jackets and up they go! At the top the bubbles pop, and down again. "
                 "Disco forever (well, until the fizz runs out).",
        "science": "Buoyancy: CO₂ bubbles nucleate on the raisin's rough surface, lowering its average "
                   "density below the water's; at the surface the bubbles burst, density rises, the raisin "
                   "sinks. A live demo of Archimedes' principle.",
        "equation": "CO₂(dissolved) → CO₂(bubbles on raisin)   (physical)",
        "funFact": "Submarines rise and dive the exact same way — by changing their average density with air tanks!",
        "safety": "kitchen",
        "anim": {"kind": "bounce", "colors": ["#6d4c41", "#efebe9"], "gas": True, "duration": 6},
    },
]


def list_experiments():
    return EXPERIMENTS


def get_experiment(exp_id: str):
    for e in EXPERIMENTS:
        if e["id"] == exp_id:
            return e
    raise ValueError(f"Unknown experiment '{exp_id}'")
