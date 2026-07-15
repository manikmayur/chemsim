"""The complete periodic table — all 118 elements with reference properties.

Fields per element:
  symbol, name, Z, mass (standard atomic weight; [] convention value for
  unstable elements), group (1–18; 0 = f-block member placed in its own row),
  period, category, block (s/p/d/f), electron configuration (noble-gas
  shorthand), Pauling electronegativity, first ionization energy (kJ/mol),
  electron affinity (kJ/mol; positive = exothermic), melting point (K),
  boiling point (K), density (g/cm³ for solids/liquids, g/L for gases),
  common oxidation states, year discovered, and a one-line note.

Values are standard tabulated data (CRC / IUPAC / NIST). Unknown or
not-meaningfully-measured entries are None. Phase at STP is derived from the
melting/boiling points at 298.15 K.

The frontend renders the standard 18-column layout; grid coordinates are
computed here so the table can never drift out of alignment.
"""
from __future__ import annotations

# Category → display palette (used by the frontend legend + tile coloring)
CATEGORIES = {
    "alkali metal":            "#e8663c",
    "alkaline earth metal":    "#e8a13c",
    "transition metal":        "#e2c14a",
    "post-transition metal":   "#7bbf7b",
    "metalloid":               "#4ab0a0",
    "reactive nonmetal":       "#4a90d9",
    "noble gas":               "#8a6fd6",
    "halogen":                 "#5ac0e0",
    "lanthanide":              "#d06fb0",
    "actinide":                "#c0507a",
    "unknown":                 "#8a8f9c",
}

# Z: (sym, name, mass, group, period, category, block, config, EN, ie1, ea,
#     mp_K, bp_K, density, [ox states], year, note)
_E = {
    1:  ("H",  "Hydrogen",     1.008,   1, 1, "reactive nonmetal", "s", "1s¹", 2.20, 1312.0, 72.8, 13.99, 20.27, 0.00008988, [1, -1], 1766, "The most abundant element in the universe; fuel of the stars."),
    2:  ("He", "Helium",       4.0026, 18, 1, "noble gas", "s", "1s²", None, 2372.3, -48.0, 0.95, 4.22, 0.0001785, [0], 1868, "First found in the Sun's spectrum before it was found on Earth."),
    3:  ("Li", "Lithium",      6.94,    1, 2, "alkali metal", "s", "[He]2s¹", 0.98, 520.2, 59.6, 453.65, 1603, 0.534, [1], 1817, "The lightest metal; powers rechargeable batteries."),
    4:  ("Be", "Beryllium",    9.0122,  2, 2, "alkaline earth metal", "s", "[He]2s²", 1.57, 899.5, -48.0, 1560, 2742, 1.85, [2], 1798, "Transparent to X-rays; toxic dust."),
    5:  ("B",  "Boron",        10.81,  13, 2, "metalloid", "p", "[He]2s²2p¹", 2.04, 800.6, 26.7, 2349, 4200, 2.37, [3], 1808, "Borosilicate glass and green fireworks."),
    6:  ("C",  "Carbon",       12.011, 14, 2, "reactive nonmetal", "p", "[He]2s²2p²", 2.55, 1086.5, 121.8, 3823, 4098, 2.27, [4, 2, -4], -3750, "The backbone of all life and organic chemistry."),
    7:  ("N",  "Nitrogen",     14.007, 15, 2, "reactive nonmetal", "p", "[He]2s²2p³", 3.04, 1402.3, -6.8, 63.15, 77.36, 0.0012506, [-3, 3, 5], 1772, "78% of the air; its triple bond makes it inert."),
    8:  ("O",  "Oxygen",       15.999, 16, 2, "reactive nonmetal", "p", "[He]2s²2p⁴", 3.44, 1313.9, 141.0, 54.36, 90.20, 0.001429, [-2], 1774, "Breath of aerobic life; drives combustion."),
    9:  ("F",  "Fluorine",     18.998, 17, 2, "halogen", "p", "[He]2s²2p⁵", 3.98, 1681.0, 328.2, 53.48, 85.03, 0.001696, [-1], 1886, "The most electronegative and reactive element."),
    10: ("Ne", "Neon",         20.180, 18, 2, "noble gas", "p", "[He]2s²2p⁶", None, 2080.7, -116.0, 24.56, 27.07, 0.0009002, [0], 1898, "The orange-red glow of classic neon signs."),
    11: ("Na", "Sodium",       22.990,  1, 3, "alkali metal", "s", "[Ne]3s¹", 0.93, 495.8, 52.9, 370.94, 1156, 0.971, [1], 1807, "Half of table salt; the yellow of street lamps."),
    12: ("Mg", "Magnesium",    24.305,  2, 3, "alkaline earth metal", "s", "[Ne]3s²", 1.31, 737.7, -40.0, 923, 1363, 1.738, [2], 1755, "Burns brilliant white; core of chlorophyll."),
    13: ("Al", "Aluminium",    26.982, 13, 3, "post-transition metal", "p", "[Ne]3s²3p¹", 1.61, 577.5, 41.8, 933.47, 2792, 2.70, [3], 1825, "Most abundant metal in the crust; light and corrosion-proof."),
    14: ("Si", "Silicon",      28.085, 14, 3, "metalloid", "p", "[Ne]3s²3p²", 1.90, 786.5, 134.1, 1687, 3538, 2.329, [4, -4], 1824, "The semiconductor that built the digital age."),
    15: ("P",  "Phosphorus",   30.974, 15, 3, "reactive nonmetal", "p", "[Ne]3s²3p³", 2.19, 1011.8, 72.0, 317.30, 553.7, 1.823, [5, 3, -3], 1669, "Glows in the dark; essential in DNA and ATP."),
    16: ("S",  "Sulfur",       32.06,  16, 3, "reactive nonmetal", "p", "[Ne]3s²3p⁴", 2.58, 999.6, 200.4, 388.36, 717.87, 2.07, [-2, 4, 6], -2000, "Brimstone; the smell of struck matches and volcanoes."),
    17: ("Cl", "Chlorine",     35.45,  17, 3, "halogen", "p", "[Ne]3s²3p⁵", 3.16, 1251.2, 348.6, 171.6, 239.11, 0.003214, [-1, 1, 5, 7], 1774, "Yellow-green gas; disinfects water, once a war gas."),
    18: ("Ar", "Argon",        39.95,  18, 3, "noble gas", "p", "[Ne]3s²3p⁶", None, 1520.6, -96.0, 83.80, 87.30, 0.0017837, [0], 1894, "Nearly 1% of air; fills incandescent bulbs."),
    19: ("K",  "Potassium",    39.098,  1, 4, "alkali metal", "s", "[Ar]4s¹", 0.82, 418.8, 48.4, 336.7, 1032, 0.862, [1], 1807, "Vital for nerves; K-40 makes bananas faintly radioactive."),
    20: ("Ca", "Calcium",      40.078,  2, 4, "alkaline earth metal", "s", "[Ar]4s²", 1.00, 589.8, 2.4, 1115, 1757, 1.55, [2], 1808, "Bones, teeth, chalk, and limestone."),
    21: ("Sc", "Scandium",     44.956,  3, 4, "transition metal", "d", "[Ar]3d¹4s²", 1.36, 633.1, 18.1, 1814, 3109, 2.985, [3], 1879, "Strengthens aluminium alloys for aerospace."),
    22: ("Ti", "Titanium",     47.867,  4, 4, "transition metal", "d", "[Ar]3d²4s²", 1.54, 658.8, 7.6, 1941, 3560, 4.506, [4, 3], 1791, "Strong as steel, far lighter; jet engines and implants."),
    23: ("V",  "Vanadium",     50.942,  5, 4, "transition metal", "d", "[Ar]3d³4s²", 1.63, 650.9, 50.6, 2183, 3680, 6.11, [5, 4, 3, 2], 1801, "Four oxidation states, four colours in solution."),
    24: ("Cr", "Chromium",     51.996,  6, 4, "transition metal", "d", "[Ar]3d⁵4s¹", 1.66, 652.9, 65.2, 2180, 2944, 7.19, [3, 6, 2], 1797, "The shine of chrome and the green of emeralds."),
    25: ("Mn", "Manganese",    54.938,  7, 4, "transition metal", "d", "[Ar]3d⁵4s²", 1.55, 717.3, -50.0, 1519, 2334, 7.21, [2, 4, 7], 1774, "Toughens steel; the purple of permanganate."),
    26: ("Fe", "Iron",         55.845,  8, 4, "transition metal", "d", "[Ar]3d⁶4s²", 1.83, 762.5, 14.6, 1811, 3134, 7.874, [3, 2], -5000, "The core of the Earth and of haemoglobin."),
    27: ("Co", "Cobalt",       58.933,  9, 4, "transition metal", "d", "[Ar]3d⁷4s²", 1.88, 760.4, 63.9, 1768, 3200, 8.90, [2, 3], 1735, "Deep blue glass and pigments; in vitamin B12."),
    28: ("Ni", "Nickel",       58.693, 10, 4, "transition metal", "d", "[Ar]3d⁸4s²", 1.91, 737.1, 111.6, 1728, 3186, 8.908, [2, 3], 1751, "Coins, stainless steel, and rechargeable batteries."),
    29: ("Cu", "Copper",       63.546, 11, 4, "transition metal", "d", "[Ar]3d¹⁰4s¹", 1.90, 745.5, 119.2, 1357.77, 2835, 8.96, [2, 1], -9000, "First worked metal; wiring of the electrical world."),
    30: ("Zn", "Zinc",         65.38,  12, 4, "transition metal", "d", "[Ar]3d¹⁰4s²", 1.65, 906.4, -58.0, 692.68, 1180, 7.14, [2], 1746, "Galvanizes steel against rust; essential trace metal."),
    31: ("Ga", "Gallium",      69.723, 13, 4, "post-transition metal", "p", "[Ar]3d¹⁰4s²4p¹", 1.81, 578.8, 28.9, 302.9146, 2673, 5.91, [3], 1875, "Melts in your hand; heart of LEDs and fast chips."),
    32: ("Ge", "Germanium",    72.630, 14, 4, "metalloid", "p", "[Ar]3d¹⁰4s²4p²", 2.01, 762.2, 119.0, 1211.40, 3106, 5.323, [4, 2], 1886, "Predicted by Mendeleev before it was found."),
    33: ("As", "Arsenic",      74.922, 15, 4, "metalloid", "p", "[Ar]3d¹⁰4s²4p³", 2.18, 947.0, 78.2, 1090, 887, 5.727, [3, 5, -3], 1250, "Infamous poison; also a semiconductor dopant."),
    34: ("Se", "Selenium",     78.971, 16, 4, "reactive nonmetal", "p", "[Ar]3d¹⁰4s²4p⁴", 2.55, 941.0, 195.0, 494, 958, 4.81, [-2, 4, 6], 1817, "Photocells and photocopiers; essential in trace amounts."),
    35: ("Br", "Bromine",      79.904, 17, 4, "halogen", "p", "[Ar]3d¹⁰4s²4p⁵", 2.96, 1139.9, 324.5, 265.8, 332.0, 3.1028, [-1, 1, 5], 1826, "One of only two elements liquid at room temperature."),
    36: ("Kr", "Krypton",      83.798, 18, 4, "noble gas", "p", "[Ar]3d¹⁰4s²4p⁶", 3.00, 1350.8, -96.0, 115.79, 119.93, 0.003733, [0, 2], 1898, "Once defined the metre by its orange-red spectral line."),
    37: ("Rb", "Rubidium",     85.468,  1, 5, "alkali metal", "s", "[Kr]5s¹", 0.82, 403.0, 46.9, 312.46, 961, 1.532, [1], 1861, "Used in atomic clocks and Rb-Sr rock dating."),
    38: ("Sr", "Strontium",    87.62,   2, 5, "alkaline earth metal", "s", "[Kr]5s²", 0.95, 549.5, 5.03, 1050, 1650, 2.64, [2], 1790, "The scarlet red of fireworks and flares."),
    39: ("Y",  "Yttrium",      88.906,  3, 5, "transition metal", "d", "[Kr]4d¹5s²", 1.22, 600.0, 29.6, 1799, 3609, 4.472, [3], 1794, "In red-phosphor screens and high-temperature superconductors."),
    40: ("Zr", "Zirconium",    91.224,  4, 5, "transition metal", "d", "[Kr]4d²5s²", 1.33, 640.1, 41.1, 2128, 4682, 6.52, [4], 1789, "Corrosion-proof; cladding for nuclear fuel rods."),
    41: ("Nb", "Niobium",      92.906,  5, 5, "transition metal", "d", "[Kr]4d⁴5s¹", 1.60, 652.1, 86.1, 2750, 5017, 8.57, [5, 3], 1801, "Superconducting magnets in MRI and particle accelerators."),
    42: ("Mo", "Molybdenum",   95.95,   6, 5, "transition metal", "d", "[Kr]4d⁵5s¹", 2.16, 684.3, 71.9, 2896, 4912, 10.28, [6, 4], 1781, "High-strength steel alloys; essential to enzymes."),
    43: ("Tc", "Technetium",   98.0,    7, 5, "transition metal", "d", "[Kr]4d⁵5s²", 1.90, 702.0, 53.0, 2430, 4538, 11.0, [7, 4], 1937, "The first artificially made element; Tc-99m images the body."),
    44: ("Ru", "Ruthenium",   101.07,   8, 5, "transition metal", "d", "[Kr]4d⁷5s¹", 2.20, 710.2, 101.3, 2607, 4423, 12.45, [3, 4, 8], 1844, "Hardens platinum; catalysts and solar dyes."),
    45: ("Rh", "Rhodium",     102.91,   9, 5, "transition metal", "d", "[Kr]4d⁸5s¹", 2.28, 719.7, 109.7, 2237, 3968, 12.41, [3], 1803, "The most expensive precious metal; catalytic converters."),
    46: ("Pd", "Palladium",   106.42,  10, 5, "transition metal", "d", "[Kr]4d¹⁰", 2.20, 804.4, 53.7, 1828.05, 3236, 12.023, [2, 4], 1803, "Soaks up hydrogen; core of cross-coupling catalysis."),
    47: ("Ag", "Silver",      107.87,  11, 5, "transition metal", "d", "[Kr]4d¹⁰5s¹", 1.93, 731.0, 125.6, 1234.93, 2435, 10.49, [1], -3000, "Best electrical and thermal conductor of all metals."),
    48: ("Cd", "Cadmium",     112.41,  12, 5, "transition metal", "d", "[Kr]4d¹⁰5s²", 1.69, 867.8, -68.0, 594.22, 1040, 8.65, [2], 1817, "Toxic; once in yellow pigments and rechargeable cells."),
    49: ("In", "Indium",      114.82,  13, 5, "post-transition metal", "p", "[Kr]4d¹⁰5s²5p¹", 1.78, 558.3, 28.9, 429.75, 2345, 7.31, [3], 1863, "Indium tin oxide coats every touchscreen."),
    50: ("Sn", "Tin",         118.71,  14, 5, "post-transition metal", "p", "[Kr]4d¹⁰5s²5p²", 1.96, 708.6, 107.3, 505.08, 2875, 7.287, [4, 2], -3500, "Bronze, solder, and tin cans; 'cries' when bent."),
    51: ("Sb", "Antimony",    121.76,  15, 5, "metalloid", "p", "[Kr]4d¹⁰5s²5p³", 2.05, 834.0, 101.1, 903.78, 1860, 6.685, [3, 5, -3], 1540, "Ancient eye cosmetic; flame retardants and alloys."),
    52: ("Te", "Tellurium",   127.60,  16, 5, "metalloid", "p", "[Kr]4d¹⁰5s²5p⁴", 2.10, 869.3, 190.2, 722.66, 1261, 6.232, [-2, 4, 6], 1782, "Rewritable DVDs and thermoelectric coolers."),
    53: ("I",  "Iodine",      126.90,  17, 5, "halogen", "p", "[Kr]4d¹⁰5s²5p⁵", 2.66, 1008.4, 295.2, 386.85, 457.4, 4.933, [-1, 1, 5, 7], 1811, "Violet vapour; the antiseptic and thyroid nutrient."),
    54: ("Xe", "Xenon",       131.29,  18, 5, "noble gas", "p", "[Kr]4d¹⁰5s²5p⁶", 2.60, 1170.4, -77.0, 161.4, 165.03, 0.005887, [0, 2, 4, 6], 1898, "Ion-engine propellant; the first noble gas to form compounds."),
    55: ("Cs", "Caesium",     132.91,   1, 6, "alkali metal", "s", "[Xe]6s¹", 0.79, 375.7, 45.5, 301.7, 944, 1.873, [1], 1860, "Defines the second: 9,192,631,770 of its oscillations."),
    56: ("Ba", "Barium",      137.33,   2, 6, "alkaline earth metal", "s", "[Xe]6s²", 0.89, 502.9, 14.0, 1000, 2170, 3.51, [2], 1808, "The 'barium meal' for X-ray imaging of the gut; green fireworks."),
    57: ("La", "Lanthanum",   138.91,   0, 6, "lanthanide", "f", "[Xe]5d¹6s²", 1.10, 538.1, 48.0, 1193, 3737, 6.162, [3], 1839, "Namesake of the lanthanides; camera lens glass."),
    58: ("Ce", "Cerium",      140.12,   0, 6, "lanthanide", "f", "[Xe]4f¹5d¹6s²", 1.12, 534.4, 50.0, 1068, 3716, 6.770, [3, 4], 1803, "The most abundant rare earth; self-cleaning-oven catalyst."),
    59: ("Pr", "Praseodymium",140.91,   0, 6, "lanthanide", "f", "[Xe]4f³6s²", 1.13, 527.0, 50.0, 1208, 3793, 6.77, [3, 4], 1885, "Green glass and powerful magnet alloys."),
    60: ("Nd", "Neodymium",   144.24,   0, 6, "lanthanide", "f", "[Xe]4f⁴6s²", 1.14, 533.1, 50.0, 1297, 3347, 7.01, [3], 1885, "The strongest permanent magnets ever made."),
    61: ("Pm", "Promethium",  145.0,    0, 6, "lanthanide", "f", "[Xe]4f⁵6s²", 1.13, 540.0, 50.0, 1315, 3273, 7.26, [3], 1945, "The only radioactive lanthanide; once in glow-in-the-dark paint."),
    62: ("Sm", "Samarium",    150.36,   0, 6, "lanthanide", "f", "[Xe]4f⁶6s²", 1.17, 544.5, 50.0, 1345, 2067, 7.52, [3, 2], 1879, "Samarium-cobalt magnets keep working when hot."),
    63: ("Eu", "Europium",    151.96,   0, 6, "lanthanide", "f", "[Xe]4f⁷6s²", 1.20, 547.1, 50.0, 1099, 1802, 5.264, [3, 2], 1901, "The red and blue phosphors of old colour TVs; anti-counterfeit ink."),
    64: ("Gd", "Gadolinium",  157.25,   0, 6, "lanthanide", "f", "[Xe]4f⁷5d¹6s²", 1.20, 593.4, 50.0, 1585, 3546, 7.90, [3], 1880, "MRI contrast agent; strongly magnetic near room temperature."),
    65: ("Tb", "Terbium",     158.93,   0, 6, "lanthanide", "f", "[Xe]4f⁹6s²", 1.20, 565.8, 50.0, 1629, 3503, 8.23, [3, 4], 1843, "Green phosphors and alloys that change shape in magnetic fields."),
    66: ("Dy", "Dysprosium",  162.50,   0, 6, "lanthanide", "f", "[Xe]4f¹⁰6s²", 1.22, 573.0, 50.0, 1680, 2840, 8.540, [3], 1886, "Keeps EV and wind-turbine magnets working at high temperature."),
    67: ("Ho", "Holmium",     164.93,   0, 6, "lanthanide", "f", "[Xe]4f¹¹6s²", 1.23, 581.0, 50.0, 1734, 2993, 8.79, [3], 1878, "Has the highest magnetic strength of any element."),
    68: ("Er", "Erbium",      167.26,   0, 6, "lanthanide", "f", "[Xe]4f¹²6s²", 1.24, 589.3, 50.0, 1802, 3141, 9.066, [3], 1843, "Amplifies light in the fibre-optic cables of the internet."),
    69: ("Tm", "Thulium",     168.93,   0, 6, "lanthanide", "f", "[Xe]4f¹³6s²", 1.25, 596.7, 50.0, 1818, 2223, 9.32, [3], 1879, "The rarest stable lanthanide; portable X-ray sources."),
    70: ("Yb", "Ytterbium",   173.05,   0, 6, "lanthanide", "f", "[Xe]4f¹⁴6s²", 1.10, 603.4, 50.0, 1097, 1469, 6.90, [3, 2], 1878, "Powers some of the most accurate atomic clocks."),
    71: ("Lu", "Lutetium",    174.97,   3, 6, "lanthanide", "d", "[Xe]4f¹⁴5d¹6s²", 1.27, 523.5, 50.0, 1925, 3675, 9.841, [3], 1907, "The densest, hardest, and priciest of the rare earths."),
    72: ("Hf", "Hafnium",     178.49,   4, 6, "transition metal", "d", "[Xe]4f¹⁴5d²6s²", 1.30, 658.5, 0.0, 2506, 4876, 13.31, [4], 1923, "Absorbs neutrons in reactor control rods."),
    73: ("Ta", "Tantalum",    180.95,   5, 6, "transition metal", "d", "[Xe]4f¹⁴5d³6s²", 1.50, 761.0, 31.0, 3290, 5731, 16.69, [5], 1802, "Tiny, reliable capacitors in every phone; bio-inert implants."),
    74: ("W",  "Tungsten",    183.84,   6, 6, "transition metal", "d", "[Xe]4f¹⁴5d⁴6s²", 2.36, 770.0, 78.6, 3695, 5828, 19.25, [6, 4], 1783, "Highest melting point of any metal; old light-bulb filaments."),
    75: ("Re", "Rhenium",     186.21,   7, 6, "transition metal", "d", "[Xe]4f¹⁴5d⁵6s²", 1.90, 760.0, 14.5, 3459, 5869, 21.02, [7, 4], 1925, "The last stable element discovered; jet-engine superalloys."),
    76: ("Os", "Osmium",      190.23,   8, 6, "transition metal", "d", "[Xe]4f¹⁴5d⁶6s²", 2.20, 840.0, 106.1, 3306, 5285, 22.59, [4, 3], 1803, "The densest naturally occurring element."),
    77: ("Ir", "Iridium",     192.22,   9, 6, "transition metal", "d", "[Xe]4f¹⁴5d⁷6s²", 2.20, 880.0, 151.0, 2719, 4701, 22.56, [3, 4], 1803, "Most corrosion-resistant metal; its layer marks the dinosaur extinction."),
    78: ("Pt", "Platinum",    195.08,  10, 6, "transition metal", "d", "[Xe]4f¹⁴5d⁹6s¹", 2.28, 870.0, 205.3, 2041.4, 4098, 21.45, [2, 4], 1735, "Catalytic converters, jewellery, and cancer drugs."),
    79: ("Au", "Gold",        196.97,  11, 6, "transition metal", "d", "[Xe]4f¹⁴5d¹⁰6s¹", 2.54, 890.1, 222.7, 1337.33, 3129, 19.30, [3, 1], -6000, "Never tarnishes; the timeless standard of wealth."),
    80: ("Hg", "Mercury",     200.59,  12, 6, "transition metal", "d", "[Xe]4f¹⁴5d¹⁰6s²", 2.00, 1007.1, 0.0, 234.32, 629.88, 13.534, [2, 1], -1500, "The only metal liquid at room temperature; toxic 'quicksilver'."),
    81: ("Tl", "Thallium",    204.38,  13, 6, "post-transition metal", "p", "[Xe]4f¹⁴5d¹⁰6s²6p¹", 1.62, 589.4, 19.2, 577, 1746, 11.85, [1, 3], 1861, "A notorious tasteless poison; some infrared optics."),
    82: ("Pb", "Lead",        207.2,   14, 6, "post-transition metal", "p", "[Xe]4f¹⁴5d¹⁰6s²6p²", 1.87, 715.6, 34.4, 600.61, 2022, 11.34, [2, 4], -7000, "Ancient plumbing and paint; heavy, soft, and toxic."),
    83: ("Bi", "Bismuth",     208.98,  15, 6, "post-transition metal", "p", "[Xe]4f¹⁴5d¹⁰6s²6p³", 2.02, 703.0, 91.2, 544.7, 1837, 9.78, [3, 5], 1753, "Grows dazzling rainbow crystals; the pink of stomach medicine."),
    84: ("Po", "Polonium",    209.0,   16, 6, "post-transition metal", "p", "[Xe]4f¹⁴5d¹⁰6s²6p⁴", 2.00, 812.1, 183.3, 527, 1235, 9.20, [4, 2], 1898, "Discovered by Marie Curie; intensely radioactive."),
    85: ("At", "Astatine",    210.0,   17, 6, "halogen", "p", "[Xe]4f¹⁴5d¹⁰6s²6p⁵", 2.20, 899.0, 270.1, 575, 610, 6.35, [-1, 1], 1940, "The rarest naturally occurring element on Earth."),
    86: ("Rn", "Radon",       222.0,   18, 6, "noble gas", "p", "[Xe]4f¹⁴5d¹⁰6s²6p⁶", 2.20, 1037.0, -68.0, 202, 211.5, 0.00973, [0, 2], 1900, "Radioactive gas that seeps into basements from the ground."),
    87: ("Fr", "Francium",    223.0,    1, 7, "alkali metal", "s", "[Rn]7s¹", 0.70, 380.0, 47.0, 300, 950, 1.87, [1], 1939, "The second-rarest element; only atoms at a time have been made."),
    88: ("Ra", "Radium",      226.0,    2, 7, "alkaline earth metal", "s", "[Rn]7s²", 0.90, 509.3, 9.6, 973, 2010, 5.5, [2], 1898, "The Curies' glowing element; once painted on watch dials."),
    89: ("Ac", "Actinium",    227.0,    0, 7, "actinide", "f", "[Rn]6d¹7s²", 1.10, 499.0, 33.8, 1500, 3500, 10.07, [3], 1899, "Glows pale blue in the dark; namesake of the actinides."),
    90: ("Th", "Thorium",     232.04,   0, 7, "actinide", "f", "[Rn]6d²7s²", 1.30, 587.0, 112.7, 2023, 5061, 11.72, [4], 1829, "A potential nuclear fuel three times as abundant as uranium."),
    91: ("Pa", "Protactinium",231.04,   0, 7, "actinide", "f", "[Rn]5f²6d¹7s²", 1.50, 568.0, 53.0, 1841, 4300, 15.37, [5, 4], 1913, "One of the rarest and most expensive natural elements."),
    92: ("U",  "Uranium",     238.03,   0, 7, "actinide", "f", "[Rn]5f³6d¹7s²", 1.38, 597.6, 50.9, 1405.3, 4404, 19.05, [6, 4], 1789, "Fuel of reactors and the first atomic bombs."),
    93: ("Np", "Neptunium",   237.0,    0, 7, "actinide", "f", "[Rn]5f⁴6d¹7s²", 1.36, 604.5, 45.9, 917, 4273, 20.45, [5, 4], 1940, "The first transuranium element; just past uranium."),
    94: ("Pu", "Plutonium",   244.0,    0, 7, "actinide", "f", "[Rn]5f⁶7s²", 1.28, 584.7, -48.4, 912.5, 3505, 19.85, [4, 6], 1940, "Powers deep-space probes and nuclear weapons."),
    95: ("Am", "Americium",   243.0,    0, 7, "actinide", "f", "[Rn]5f⁷7s²", 1.13, 578.0, 9.9, 1449, 2880, 13.69, [3], 1944, "Inside household smoke detectors."),
    96: ("Cm", "Curium",      247.0,    0, 7, "actinide", "f", "[Rn]5f⁷6d¹7s²", 1.28, 581.0, 27.2, 1613, 3383, 13.51, [3], 1944, "Named for the Curies; glows from its own radioactivity."),
    97: ("Bk", "Berkelium",   247.0,    0, 7, "actinide", "f", "[Rn]5f⁹7s²", 1.30, 601.0, -165.2, 1259, 2900, 14.79, [3], 1949, "Named for Berkeley; used to synthesize heavier elements."),
    98: ("Cf", "Californium", 251.0,    0, 7, "actinide", "f", "[Rn]5f¹⁰7s²", 1.30, 608.0, -97.3, 1173, 1743, 15.1, [3], 1950, "An intense neutron source for detecting gold and oil."),
    99: ("Es", "Einsteinium", 252.0,    0, 7, "actinide", "f", "[Rn]5f¹¹7s²", 1.30, 619.0, -28.6, 1133, 1269, 8.84, [3], 1952, "Found in the debris of the first hydrogen-bomb test."),
    100:("Fm", "Fermium",     257.0,    0, 7, "actinide", "f", "[Rn]5f¹²7s²", 1.30, 627.0, 33.9, 1800, None, None, [3], 1952, "The heaviest element that can be made in weighable... almost — only atoms exist."),
    101:("Md", "Mendelevium", 258.0,    0, 7, "actinide", "f", "[Rn]5f¹³7s²", 1.30, 635.0, 93.9, 1100, None, None, [3, 2], 1955, "Named for Mendeleev, father of the periodic table."),
    102:("No", "Nobelium",    259.0,    0, 7, "actinide", "f", "[Rn]5f¹⁴7s²", 1.30, 641.0, -223.0, 1100, None, None, [2, 3], 1966, "Unusually stable in the +2 state for an actinide."),
    103:("Lr", "Lawrencium",  262.0,    3, 7, "actinide", "d", "[Rn]5f¹⁴7s²7p¹", 1.30, 478.6, -30.0, 1900, None, None, [3], 1961, "Closes the actinide series; named for cyclotron inventor Lawrence."),
    104:("Rf", "Rutherfordium",267.0,   4, 7, "transition metal", "d", "[Rn]5f¹⁴6d²7s²", None, 580.0, None, 2400, 5800, 17.0, [4], 1964, "The first transactinide; named for Ernest Rutherford."),
    105:("Db", "Dubnium",     268.0,    5, 7, "transition metal", "d", "[Rn]5f¹⁴6d³7s²", None, 665.0, None, None, None, 21.6, [5], 1967, "Named for Dubna, the Russian research town."),
    106:("Sg", "Seaborgium",  269.0,    6, 7, "transition metal", "d", "[Rn]5f¹⁴6d⁴7s²", None, 757.0, None, None, None, 23.0, [6], 1974, "Named for Glenn Seaborg while he was still alive."),
    107:("Bh", "Bohrium",     270.0,    7, 7, "transition metal", "d", "[Rn]5f¹⁴6d⁵7s²", None, 740.0, None, None, None, 26.0, [7], 1981, "Named for Niels Bohr; only a few atoms ever made."),
    108:("Hs", "Hassium",     269.0,    8, 7, "transition metal", "d", "[Rn]5f¹⁴6d⁶7s²", None, 730.0, None, None, None, 27.0, [8], 1984, "The densest element predicted; named for Hesse, Germany."),
    109:("Mt", "Meitnerium",  278.0,    9, 7, "unknown", "d", "[Rn]5f¹⁴6d⁷7s²", None, 800.0, None, None, None, 27.5, [None], 1982, "Named for Lise Meitner, co-discoverer of fission."),
    110:("Ds", "Darmstadtium",281.0,   10, 7, "unknown", "d", "[Rn]5f¹⁴6d⁸7s²", None, 960.0, None, None, None, 26.5, [None], 1994, "Named for Darmstadt, where it was created."),
    111:("Rg", "Roentgenium", 282.0,   11, 7, "unknown", "d", "[Rn]5f¹⁴6d⁹7s²", None, 1020.0, None, None, None, 22.0, [None], 1994, "Named for Wilhelm Röntgen, discoverer of X-rays."),
    112:("Cn", "Copernicium", 285.0,   12, 7, "unknown", "d", "[Rn]5f¹⁴6d¹⁰7s²", None, 1155.0, None, None, 340, 14.0, [2], 1996, "May be a gas or liquid at room temperature; named for Copernicus."),
    113:("Nh", "Nihonium",    286.0,   13, 7, "unknown", "p", "[Rn]5f¹⁴6d¹⁰7s²7p¹", None, 707.0, None, None, None, 16.0, [None], 2004, "The first element discovered in Japan ('Nihon')."),
    114:("Fl", "Flerovium",   289.0,   14, 7, "unknown", "p", "[Rn]5f¹⁴6d¹⁰7s²7p²", None, 832.0, None, None, None, 14.0, [None], 1999, "Named for the Flerov Laboratory; predicted 'island of stability'."),
    115:("Mc", "Moscovium",   290.0,   15, 7, "unknown", "p", "[Rn]5f¹⁴6d¹⁰7s²7p³", None, 538.0, None, None, None, 13.5, [None], 2003, "Named for the Moscow region."),
    116:("Lv", "Livermorium", 293.0,   16, 7, "unknown", "p", "[Rn]5f¹⁴6d¹⁰7s²7p⁴", None, 663.0, None, None, None, 12.9, [None], 2000, "Named for Lawrence Livermore National Laboratory."),
    117:("Ts", "Tennessine",  294.0,   17, 7, "unknown", "p", "[Rn]5f¹⁴6d¹⁰7s²7p⁵", None, 736.0, None, None, None, 7.2, [None], 2010, "Named for Tennessee; the second-heaviest element known."),
    118:("Og", "Oganesson",   294.0,   18, 7, "unknown", "p", "[Rn]5f¹⁴6d¹⁰7s²7p⁶", None, 860.0, None, None, None, 5.0, [0], 2002, "The heaviest element yet made; named for Yuri Oganessian."),
}

_FIELDS = ("symbol", "name", "mass", "group", "period", "category", "block",
           "config", "electronegativity", "ionizationEnergy_kJmol",
           "electronAffinity_kJmol", "meltingPoint_K", "boilingPoint_K",
           "density", "oxidationStates", "yearDiscovered", "note")


def _phase(mp, bp):
    """Phase at 298.15 K (STP), derived from melting/boiling points."""
    T = 298.15
    if mp is None:
        return "unknown"
    if bp is not None and T >= bp:
        return "gas"
    if T >= mp:
        return "liquid"
    return "solid"


def _grid(Z, group, period, block):
    """Return (row, col) in the standard 18-wide layout.

    Main table: row = period, col = group. f-block members (group 0) drop into
    two extra rows below (row 9 = lanthanides, row 10 = actinides), columns
    3–17, ordered by Z. A one-row gap (row 8) separates them.
    """
    if block == "f" and group == 0:
        if 57 <= Z <= 70:            # La–Yb lanthanides in the pulled-out row
            return 9, (Z - 57) + 3
        if 89 <= Z <= 102:           # Ac–No actinides
            return 10, (Z - 89) + 3
    return period, group


def _year(y):
    if y is None:
        return None
    return f"{-y} BCE (antiquity)" if y < 0 else str(y)


def _to_dict(Z):
    raw = _E[Z]
    d = dict(zip(_FIELDS, raw))
    d["Z"] = Z
    d["phase"] = _phase(d["meltingPoint_K"], d["boilingPoint_K"])
    d["categoryColor"] = CATEGORIES.get(d["category"], "#8a8f9c")
    row, col = _grid(Z, d["group"], d["period"], d["block"])
    d["gridRow"], d["gridCol"] = row, col
    d["displayGroup"] = None if d["group"] == 0 else d["group"]
    d["yearDiscovered"] = _year(d["yearDiscovered"])
    if d["oxidationStates"] == [None]:
        d["oxidationStates"] = []
    return d


def all_elements():
    return [_to_dict(z) for z in range(1, 119)]


def get_element(z: int) -> dict:
    if z not in _E:
        raise ValueError(f"No element with atomic number {z}")
    return _to_dict(z)


def categories():
    return CATEGORIES
