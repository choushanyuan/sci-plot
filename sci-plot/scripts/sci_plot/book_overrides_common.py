# -*- coding: utf-8 -*-
"""Shared helpers for per-figure textbook Python overrides (exact R-exported datasets & palettes)."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, Circle, Wedge
import matplotlib.patches as mpatches

matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans", "Arial"]
matplotlib.rcParams["axes.unicode_minus"] = False

_SKILL_DATA_DIR = Path(__file__).resolve().parents[2] / "assets" / "book_data"


def _load_book_df(name):
    return pd.read_csv(_SKILL_DATA_DIR / f"{name}.csv")


def _load_pal_defs():
    import json
    with open(_SKILL_DATA_DIR / "palette_defs.json", encoding="utf-8") as f:
        return json.load(f)


def _r_hue(n):
    all_pal = {
        2: ["#F8766D", "#00BFC4"],
        3: ["#F8766D", "#00BA38", "#619CFF"],
        4: ["#F8766D", "#7CAE00", "#00BFC4", "#C77CFF"],
        5: ["#F8766D", "#A3A500", "#00BF7D", "#00B0F6", "#E76BF3"],
        6: ["#F8766D", "#B79F00", "#00BA38", "#00BFC4", "#619CFF", "#F564E3"],
        7: ["#F8766D", "#C49A00", "#7CAE00", "#00BE67", "#00BFC4", "#00A9FF", "#C77CFF"],
        8: ["#F8766D", "#CD9600", "#7CAE00", "#00BE67", "#00BFC4", "#00A9FF", "#C77CFF", "#F564E3"],
        9: ["#F8766D", "#C99800", "#95B800", "#53B200", "#00C094", "#00BCC8", "#00B6EC", "#9590FF", "#F564E3"],
        5.5: [],
    }
    return all_pal.get(n, all_pal[8][:n])


def _gg_grey_style(ax):
    ax.set_facecolor("#EBEBEB")
    ax.grid(True, color="white", linewidth=0.9)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(colors="#333333", labelsize=9, length=0)


def _classic_theme(ax, grid=False):
    ax.set_facecolor("white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("black")
    ax.spines["bottom"].set_color("black")
    if grid:
        ax.grid(True, color="#EBEBEB", lw=0.8)
        ax.set_axisbelow(True)
    ax.tick_params(colors="black", labelsize=9)


def _test_theme(ax, grid=False):
    ax.set_facecolor("white")
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color("black")
    if grid:
        ax.grid(True, color="#EBEBEB", lw=0.8)
        ax.set_axisbelow(True)
    ax.tick_params(colors="black", labelsize=9)


def _load_iris_local():
    return _load_book_df("iris")


def _load_mpg_local():
    return _load_book_df("mpg")


def _gapminder_year(year=2002):
    g = _load_book_df("gapminder")
    return g[g["year"] == year].copy()
