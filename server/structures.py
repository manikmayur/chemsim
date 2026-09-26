"""Skeletal ("sawtooth") structure rendering via RDKit.

Takes SMILES, generates real 2D coordinates, and returns themed SVG. This is
the same depiction engine used across cheminformatics — the geometry is
computed, not hand-drawn.
"""
from __future__ import annotations

from functools import lru_cache

from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D

INK_DARK = "#2a241d"    # printed-page ink for the (light, book-style) main theme
INK_LIGHT = "#33261f"   # dark ink for the kids/light theme


@lru_cache(maxsize=512)
def render_svg(smiles: str, theme: str = "dark", width: int = 260, height: int = 200) -> str:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Could not parse SMILES '{smiles}'")
    drawer = rdMolDraw2D.MolDraw2DSVG(width, height)
    opts = drawer.drawOptions()
    opts.useBWAtomPalette()
    opts.clearBackground = False
    opts.bondLineWidth = 2
    opts.padding = 0.08
    rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol)
    drawer.FinishDrawing()
    svg = drawer.GetDrawingText()
    ink = INK_DARK if theme == "dark" else INK_LIGHT
    svg = svg.replace("#000000", ink).replace("black", ink)
    return svg
