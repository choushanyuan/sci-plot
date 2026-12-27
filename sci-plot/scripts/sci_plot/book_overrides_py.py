# -*- coding: utf-8 -*-
"""
Per-figure bespoke Python implementations for the textbook's numbered figures, aligned 1:1 with
the verified native R/ggplot2 scripts (scripts/r_scripts/fig_X_Y.R) and the original book figures.

Each function returns a matplotlib Figure (or draws on plt.gcf()). User-supplied DataFrames are accepted
whenever compatible; otherwise the faithful book demo dataset is used.
"""
from __future__ import annotations
from pathlib import Path

from typing import Any, Callable, Dict, Optional
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, Circle
import matplotlib.patches as mpatches

matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans", "Arial"]
matplotlib.rcParams["axes.unicode_minus"] = False

# R default 2-class hue palette used in original book chapter 4
R_HUE_2 = ["#F8766D", "#00BFC4"]


def gdp8_df() -> pd.DataFrame:
    """Exact gapminder 2002 values for the 8 countries used in the book (matches book page 4.1-4.5)."""
    return pd.DataFrame({
        "country": ["Canada", "Denmark", "France", "Germany", "Italy", "Spain", "Sweden", "United States"],
        "continent": ["Americas", "Europe", "Europe", "Europe", "Europe", "Europe", "Europe", "Americas"],
        "year": [2002] * 8,
        "lifeExp": [79.77, 77.18, 79.59, 78.67, 80.24, 79.78, 80.04, 77.31],
        "pop": [31902268, 5374693, 59925035, 82350671, 57926999, 40152517, 8954175, 287675526],
        "gdpPercap": [33328.85, 32166.85, 28926.05, 30035.80, 27968.10, 24835.70, 29341.63, 39097.06],
    })


def _gg_grey_style(ax):
    ax.set_facecolor("#EBEBEB")
    ax.grid(True, color="white", linewidth=0.9)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(colors="#333333", labelsize=9, length=0)


# ---------------------------------------------------------------------------
# Chapter 3
# ---------------------------------------------------------------------------
def py_3_1(data=None, **kw):
    fig, ax = plt.subplots(figsize=(4.4, 5.6))
    ax.axis("off")
    rows = [
        ("ggplot2", "数据可视化"), ("dplyr", "数据清洗"), ("tidyr", "数据格式转换"),
        ("readr", "数据快速加载"), ("purrr", "循环加速"), ("tibble", "数据框强化"),
        ("stringr", "字符串处理"), ("forcats", "因子处理"), ("lubridate", "日期格式处理"),
    ]
    x0, widths = 0.04, [0.38, 0.54]
    top, rh = 0.96, 0.098
    # header
    for j, lab in enumerate(["R包", "功能"]):
        ax.add_patch(Rectangle((x0 + sum(widths[:j]), top - rh), widths[j], rh, facecolor="#244A7C", edgecolor="white", lw=1.5))
        ax.text(x0 + sum(widths[:j]) + widths[j] / 2, top - rh / 2, lab, ha="center", va="center", color="white", fontsize=13, fontweight="bold")
    for i, (p, f) in enumerate(rows):
        y = top - (i + 2) * rh
        bg = "#EEF3FA" if i % 2 == 0 else "white"
        for j, val in enumerate((p, f)):
            ax.add_patch(Rectangle((x0 + sum(widths[:j]), y), widths[j], rh, facecolor=bg, edgecolor="#5B6B7F", lw=1.2))
            ax.text(x0 + sum(widths[:j]) + widths[j] / 2, y + rh / 2, val, ha="center", va="center", color="black", fontsize=11.5, fontweight="bold")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    return fig


def py_3_2(data=None, **kw):
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.axis("off")
    ax.text(0.22, 0.88, "wide", fontsize=13, fontweight="bold", color="#444", ha="center")
    ax.text(0.48, 0.50, "→", fontsize=30, fontweight="bold", color="#666", ha="center", va="center")
    ax.text(0.79, 0.88, "long", fontsize=13, fontweight="bold", color="#444", ha="center")

    def cell(x, y, w, h, txt, fc, tc="white", fs=13):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor="white", lw=1.6))
        ax.text(x + w/2, y + h/2, txt, ha="center", va="center", color=tc, fontsize=fs, fontweight="bold")

    wx0, wtop, cw, ch = 0.11, 0.76, 0.075, 0.22
    for j, (h, c) in enumerate(zip(["id", "x", "y", "z"], ["#B0B0B0", "#2B8C5A", "#C43D2B", "#E87A2E"])):
        cell(wx0 + j*cw, wtop - ch, cw, ch, h, c, "#222" if j == 0 else "white")
    r1 = [("1", "#B5332A"), ("a", "#5EA77B"), ("c", "#8B3A5B"), ("e", "#E27D3E")]
    r2 = [("2", "#1F3A68"), ("b", "#2D6A8E"), ("d", "#4A3D68"), ("f", "#E27D3E")]
    for j, (t, c) in enumerate(r1):
        cell(wx0 + j*cw, wtop - 2*ch, cw, ch, t, c)
    for j, (t, c) in enumerate(r2):
        cell(wx0 + j*cw, wtop - 3*ch, cw, ch, t, c)

    lx0, ltop, lcw, lch = 0.63, 0.76, 0.085, 0.105
    for j, h in enumerate(["id", "key", "val"]):
        cell(lx0 + j*lcw, ltop - lch, lcw, lch, h, "#D8D8D8", "#222", 11)
    lrows = [
        ("1", "x", "a", "#B5332A", "#C43D2B", "#5EA77B"),
        ("2", "x", "b", "#1F3A68", "#2B8C5A", "#2D6A8E"),
        ("1", "y", "c", "#B5332A", "#C43D2B", "#8B3A5B"),
        ("2", "y", "d", "#1F3A68", "#2B8C5A", "#4A3D68"),
        ("1", "z", "e", "#B5332A", "#C43D2B", "#E27D3E"),
        ("2", "z", "f", "#1F3A68", "#2B8C5A", "#1F5B7A"),
    ]
    for i, r in enumerate(lrows):
        for j in range(3):
            cell(lx0 + j*lcw, ltop - lch*(i+2), lcw, lch, r[j], r[j+3], "white", 10)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    return fig


# ---------------------------------------------------------------------------
# Chapter 4: 4.1 - 4.5
# ---------------------------------------------------------------------------
def py_4_1(data=None, **kw):
    fig, ax = plt.subplots(figsize=(4.2, 3.4))
    ax.set_facecolor("#EBEBEB")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    fig.subplots_adjust(left=0.08, right=0.92, top=0.90, bottom=0.10)
    return fig


def py_4_2(data=None, **kw):
    df = data if isinstance(data, pd.DataFrame) and len(data) else gdp8_df().query("country == 'France'")
    fig, ax = plt.subplots(figsize=(5.6, 4.4))
    _gg_grey_style(ax)
    ax.scatter(df["lifeExp"], df["gdpPercap"], s=180, facecolor="white", edgecolor="black", linewidth=1.2, zorder=3)
    ax.set_xlabel("lifeExp", fontsize=11); ax.set_ylabel("gdpPercap", fontsize=11)
    ax.set_xlim(79.54, 79.64); ax.set_ylim(28926.0, 28926.08)
    return fig


def _draw_gdp_points(ax, df, map_mode="color", show_labels=False):
    _gg_grey_style(ax)
    conts = ["Americas", "Europe"]
    markers = {"Americas": "o", "Europe": "^"}
    for i, c in enumerate(conts):
        sub = df[df["continent"] == c]
        if map_mode == "color":
            ax.scatter(sub["lifeExp"], sub["gdpPercap"], s=280, facecolor=R_HUE_2[i], edgecolor="black", lw=1.0, label=c, zorder=3)
        elif map_mode == "shape":
            ax.scatter(sub["lifeExp"], sub["gdpPercap"], s=280, facecolor="black", marker=markers[c], edgecolor="black", label=c, zorder=3)
        else:
            ax.scatter(sub["lifeExp"], sub["gdpPercap"], s=280, facecolor=R_HUE_2[i], edgecolor="black", lw=1.0, zorder=3)
    if show_labels:
        for _, r in df.iterrows():
            ax.text(r["lifeExp"], r["gdpPercap"] - 900, r["country"], ha="center", va="top", fontsize=8.5, color="#222")
    ax.set_xlabel("lifeExp", fontsize=11); ax.set_ylabel("gdpPercap", fontsize=11)
    ax.legend(title="continent", frameon=False, fontsize=9, title_fontsize=10, loc="center left", bbox_to_anchor=(1.01, 0.5))


def py_4_3(data=None, **kw):
    df = data if isinstance(data, pd.DataFrame) else gdp8_df()
    fig, ax = plt.subplots(figsize=(6.2, 5.6))
    _draw_gdp_points(ax, df, map_mode="plain", show_labels=True)
    # Custom legend with filled colored pch21 markers (no black edge dominance)
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=R_HUE_2[i], markersize=13, label=c)
               for i, c in enumerate(["Americas", "Europe"])]
    ax.legend(handles=handles, title="continent", frameon=False, fontsize=10, title_fontsize=11, loc="center left", bbox_to_anchor=(1.02, 0.5))
    return fig


def py_4_4(data=None, **kw):
    df = data if isinstance(data, pd.DataFrame) else gdp8_df()
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.8))
    for ax, mode in zip(axes, ["color", "shape"]):
        _gg_grey_style(ax)
        for i, c in enumerate(["Americas", "Europe"]):
            sub = df[df["continent"] == c]
            if mode == "color":
                ax.scatter(sub["lifeExp"], sub["gdpPercap"], s=260, facecolor=R_HUE_2[i], edgecolor="none", label=c)
            else:
                ax.scatter(sub["lifeExp"], sub["gdpPercap"], s=260, facecolor="black", marker="o" if c == "Americas" else "^", edgecolor="none", label=c)
        ax.set_xlabel("lifeExp", fontsize=11); ax.set_ylabel("gdpPercap", fontsize=11)
        ax.set_xlim(76.4, 81.2); ax.set_ylim(23200, 40500)
        ax.legend(title="continent", frameon=False, fontsize=9, title_fontsize=10, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(wspace=0.95)
    return fig


def py_4_5(data=None, **kw):
    df = data if isinstance(data, pd.DataFrame) else gdp8_df()
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.8))
    for ax, mode in zip(axes, ["global", "local"]):
        _gg_grey_style(ax)
        for i, c in enumerate(["Americas", "Europe"]):
            sub = df[df["continent"] == c]
            ax.scatter(sub["lifeExp"], sub["gdpPercap"], s=280, facecolor=R_HUE_2[i], edgecolor="black", lw=0.6, label=c, zorder=4)
            for _, r in sub.iterrows():
                # geom_spoke(angle=90, radius=0.5): horizontal short segment to the right in R data aspect
                line_c = R_HUE_2[i] if mode == "global" else "black"
                ax.plot([r["lifeExp"], r["lifeExp"] + 0.22], [r["gdpPercap"], r["gdpPercap"]], color=line_c, lw=1.2, zorder=5)
        ax.set_xlabel("lifeExp", fontsize=11); ax.set_ylabel("gdpPercap", fontsize=11)
        handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=R_HUE_2[i], markersize=13, label=c)
                   for i, c in enumerate(["Americas", "Europe"])]
        ax.legend(handles=handles, title="continent", frameon=False, fontsize=10, title_fontsize=11, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(wspace=0.95)
    return fig




def tempfile_dir():
    import tempfile
    return tempfile.gettempdir()



def py_4_8(data=None, **kw):
    iris = _load_iris_local()
    fig, ax = plt.subplots(figsize=(7.2, 5.8))
    _gg_grey_style(ax)
    cols = {"setosa": "#E64B35", "versicolor": "#333333", "virginica": "#5B7FA6"}
    for sp, c in cols.items():
        s = iris[iris["Species"] == sp]
        ax.scatter(s["Sepal.Length"], s["Sepal.Width"], s=26, color=c, edgecolor="none", label=sp)
    # outside annotations (not clipped)
    ax.annotate("some text", xy=(4.55, 4.66), fontsize=12, fontweight="bold", color="black", annotation_clip=False)
    ax.plot([5, 7], [4.62, 4.62], ls="--", color="black", lw=1.8, clip_on=False)
    ax.annotate("", xy=(7.05, 4.92), xytext=(5.0, 4.92), arrowprops=dict(arrowstyle="->", color="red", lw=1.8), annotation_clip=False)
    ax.plot(4.15, 4.68, marker="o", markersize=22, color="#7294D4", markeredgecolor="white", clip_on=False, zorder=6)
    ax.annotate("", xy=(8.15, 4.48), xytext=(7.45, 5.35), arrowprops=dict(arrowstyle="->", color="red", lw=1.8, connectionstyle="arc3,rad=0.2"), annotation_clip=False)
    ax.set_xlim(4.3, 8.3); ax.set_ylim(1.8, 4.7)
    ax.set_xticks([5, 6, 7, 8]); ax.set_xlabel("Sepal.Length", fontsize=11); ax.set_ylabel("Sepal.Width", fontsize=11)
    ax.legend(title="Species", frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(top=0.80, left=0.12, right=0.80)
    return fig


def py_4_9(data=None, **kw):
    import seaborn as sns
    mp = _load_mpg_local()
    classes = ["2seater", "compact", "midsize", "minivan", "pickup", "subcompact", "suv"]
    fig = plt.figure(figsize=(11.2, 5.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1], wspace=0.12, hspace=0.25)
    # Left: facet_wrap 2x4 for 7 classes
    gs_l = gs[:, 0].subgridspec(2, 4, hspace=0.45, wspace=0.12)
    for i, cl in enumerate(classes):
        r, c = divmod(i, 4)
        ax = fig.add_subplot(gs_l[r, c])
        _gg_grey_style(ax)
        sub = mp[mp["class"] == cl]
        ax.scatter(sub["displ"], sub["hwy"], s=16, color="black", edgecolor="none")
        ax.set_title(cl, fontsize=8.5, pad=3, bbox=dict(boxstyle="square,pad=0.25", facecolor="#D9D9D9", edgecolor="none"))
        ax.set_xlim(1, 8); ax.set_ylim(11, 47)
        ax.tick_params(labelsize=6.5)
        if r == 1: ax.set_xticks([2, 3, 4, 5, 6, 7])
        else: ax.set_xticklabels([])
        if c == 0: ax.set_yticks([20, 30, 40])
        else: ax.set_yticklabels([])
    ax4_empty = fig.add_subplot(gs_l[1, 3]); ax4_empty.axis("off")
    fig.text(0.03, 0.94, "A", fontsize=14, fontweight="bold")
    fig.text(0.25, 0.04, "displ", fontsize=10); fig.text(0.02, 0.5, "hwy", fontsize=10, rotation=90, va="center")

    # Right: facet_grid drv (rows) x cyl (cols)
    gs_r = gs[:, 1].subgridspec(3, 4, hspace=0.08, wspace=0.08)
    cyls = ["4", "5", "6", "8"]
    cyl_labs = ["Four", "Five", "Six", "Eight"]
    drvs = ["4", "f", "r"]
    drv_labs = {"4": "4", "f": "f", "r": "r"}
    drv_tags = ["r", "f", "4"]  # top row in book is 4? Book right strips on right: top row label 'f'? Let's use 4, f, r with grid labels standard
    drvs = ["4", "f", "r"]
    for r_i, dv in enumerate(drvs):
        for c_i, cy in enumerate(cyls):
            ax = fig.add_subplot(gs_r[r_i, c_i])
            _gg_grey_style(ax)
            sub = mp[(mp["drv"] == dv) & (mp["cyl"].astype(str) == cy)]
            ax.scatter(sub["displ"], sub["hwy"], s=16, color="black", edgecolor="none")
            if r_i == 0:
                ax.set_title(cyl_labs[c_i], fontsize=8, pad=3, bbox=dict(boxstyle="square,pad=0.25", facecolor="#D9D9D9", edgecolor="none"))
            if c_i == 3:
                # right strip label rotated
                ax.text(1.08, 0.5, dv, transform=ax.transAxes, rotation=270, va="center", ha="center", fontsize=7.5,
                        bbox=dict(boxstyle="square,pad=0.2", facecolor="#D9D9D9", edgecolor="none"))
            ax.set_xlim(1, 8); ax.set_ylim(12, 47)
            ax.tick_params(labelsize=6)
            ax.set_xticks([2, 3, 4, 5, 6, 7])
            if r_i < 2: ax.set_xticklabels([])
            if c_i > 0: ax.set_yticklabels([])
            else: ax.set_yticks([20, 30, 40])
    fig.text(0.51, 0.94, "B", fontsize=14, fontweight="bold")
    fig.text(0.73, 0.04, "displ", fontsize=10); fig.text(0.49, 0.5, "hwy", fontsize=10, rotation=90, va="center")
    return fig





_SKILL_DATA_DIR = Path(__file__).resolve().parents[2] / "assets" / "book_data"


def _load_book_df(name):
    """Load exact textbook dataset exported from R (identical row values & order to R)."""
    return pd.read_csv(_SKILL_DATA_DIR / f"{name}.csv")


def _load_pal_defs():
    import json
    with open(_SKILL_DATA_DIR / "palette_defs.json", encoding="utf-8") as f:
        return json.load(f)


def _r_hue(n):
    """ggplot2 default discrete hue palette hex values for n <= 9."""
    pal8 = ["#F8766D", "#7CAE00", "#00BFC4", "#C77CFF", "#E76BF3", "#00B0F6", "#C49A00", "#00BFC4"]
    all_pal = {
        2: ["#F8766D", "#00BFC4"],
        3: ["#F8766D", "#00BA38", "#619CFF"],
        4: ["#F8766D", "#7CAE00", "#00BFC4", "#C77CFF"],
        5: ["#F8766D", "#A3A500", "#00BF7D", "#00B0F6", "#E76BF3"],
        6: ["#F8766D", "#B79F00", "#00BA38", "#00BFC4", "#619CFF", "#F564E3"],
        7: ["#F8766D", "#C49A00", "#7CAE00", "#00BE67", "#00BFC4", "#00A9FF", "#C77CFF"],
        8: ["#F8766D", "#CD9600", "#7CAE00", "#00BE67", "#00BFC4", "#00A9FF", "#C77CFF", "#F564E3"],
    }
    return all_pal.get(n, all_pal[8][:n])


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


# Fix older overrides to use exact R iris/gapminder CSVs instead of sklearn / approximations
def _load_iris_local():
    return _load_book_df("iris")


def _load_mpg_local():
    return _load_book_df("mpg")


def _load_faithful_local():
    return _load_book_df("faithful")


def py_4_6(data=None, **kw):
    from matplotlib.colors import LinearSegmentedColormap
    iris = _load_iris_local()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.0))
    _classic_theme(ax1, grid=False)
    ax1.spines["top"].set_visible(True); ax1.spines["bottom"].set_visible(False)
    ax1.xaxis.tick_top()
    cols1 = {"setosa": "#F8766D", "versicolor": "#00BA38", "virginica": "#619CFF"}
    for sp, c in cols1.items():
        s = iris[iris["Species"] == sp]
        ax1.scatter(s["Sepal.Length"], s["Sepal.Width"], s=24, color=c, edgecolor="none", label=sp)
    ax1.set_xlim(4, 10); ax1.set_xticks([4, 6, 8, 10]); ax1.set_xticklabels(["4", "6", "8", "10"])
    ax1.set_xlabel("sepal.length", fontsize=10); ax1.xaxis.set_label_position("top")
    ax1.xaxis.set_tick_params(pad=4)
    ax1.set_ylabel("Sepal.Width", fontsize=10)
    ax1.legend(title="Species", frameon=False, fontsize=8, title_fontsize=9, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax1.text(0.5, -0.16, "(a) scale_x_continuous函数输出结果", transform=ax1.transAxes, ha="center", fontsize=10.5)

    _classic_theme(ax2, grid=False)
    cols2 = {"setosa": "#788FCE", "versicolor": "#E6956F", "virginica": "#A88AD2"}
    for sp in ["versicolor", "setosa", "virginica"]:
        s = iris[iris["Species"] == sp]
        ax2.scatter(s["Sepal.Length"], s["Sepal.Width"], s=24, color=cols2[sp], edgecolor="none")
    ax2.set_ylabel("Sepal.Width", fontsize=10); ax2.set_xlabel("Sepal.Length", fontsize=10)
    # Legend only shows A and B entries (setosa->A, virginica->B? book breaks c("setosa","virginica") labels c("A","B"))
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=cols2["setosa"], markersize=7, label="A"),
               plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=cols2["virginica"], markersize=7, label="B")]
    ax2.legend(handles=handles, title="group", frameon=False, fontsize=9, title_fontsize=10, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax2.text(0.5, -0.16, "(b) scale_color_manual()函数输出结果", transform=ax2.transAxes, ha="center", fontsize=10.5)
    fig.subplots_adjust(wspace=0.5)
    return fig


def py_4_7(data=None, **kw):
    iris = _load_iris_local()
    fig, ax = plt.subplots(figsize=(6.8, 5.6))
    _classic_theme(ax)
    cols = {"setosa": "#F8766D", "versicolor": "#222222", "virginica": "#3C5488"}
    # Match R book code: default 3 hue colors setosa red, versicolor green, virginica blue (in book print dark)
    cols = {"setosa": "#F8766D", "versicolor": "#00BA38", "virginica": "#619CFF"}
    for sp, c in cols.items():
        s = iris[iris["Species"] == sp]
        ax.scatter(s["Sepal.Length"], s["Sepal.Width"], s=26, color=c, edgecolor="none", label=sp)
    ax.text(0.5, 0.5, "some text", transform=ax.transAxes, ha="center", va="center", fontsize=28, alpha=0.5, color="black")
    ax.plot([4.5, 7.5], [2.5, 4.0], color="red", lw=2.0)
    ax.annotate("", xy=(5.0, 4.2), xytext=(4.45, 4.0), arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.25", color="black", lw=1.8, connectionstyle="arc3,rad=-0.3"))
    ax.set_xlim(4.3, 8.3); ax.set_ylim(1.9, 4.6)
    ax.set_xticks([5, 6, 7, 8]); ax.set_ylabel("Width", fontsize=11); ax.set_xlabel("")
    ax.set_title("iris", loc="left", fontweight="bold", fontsize=12, pad=22)
    ax.text(0.0, 1.05, "Length-Width", transform=ax.transAxes, fontsize=11)
    ax.text(1.0, -0.07, "data:comes from iris", transform=ax.transAxes, ha="right", fontsize=9)
    ax.legend(title="Species", frameon=False, fontsize=9, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(right=0.78)
    return fig


def py_4_10(data=None, **kw):
    from scipy.stats import gaussian_kde
    from matplotlib.colors import LinearSegmentedColormap
    iris = _load_iris_local()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 5.2))
    _gg_grey_style(ax1)
    cols = _r_hue(3)
    for sp, c in zip(["setosa", "versicolor", "virginica"], cols):
        s = iris[iris["Species"] == sp]
        ax1.scatter(s["Sepal.Length"], s["Sepal.Width"], s=36, color=c, alpha=0.6, edgecolor="none")
    ax1.set_title("guide_legend", loc="left", fontsize=11)
    ax1.text(-0.12, 1.03, "A", transform=ax1.transAxes, fontsize=14, fontweight="bold")
    ax1.set_xlabel("Sepal.Length"); ax1.set_ylabel("Sepal.Width")
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=c, markersize=11, alpha=0.6, label=lab)
               for c, lab in zip(cols[::-1], ["virginica", "versicolor", "setosa"])]
    leg = ax1.legend(handles=handles, title="group", frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.55), labelspacing=1.2)
    for t in leg.get_texts():
        t.set_rotation(90); t.set_va("center")

    faith = _load_faithful_local()
    kde = gaussian_kde(np.vstack([faith["waiting"], faith["eruptions"]]))
    xx, yy = np.meshgrid(np.linspace(43, 96, 60), np.linspace(1.5, 5.3, 50))
    zz = kde(np.vstack([xx.ravel(), yy.ravel()])).reshape(xx.shape)
    cmap = LinearSegmentedColormap.from_list("ggblue", ["#132B43", "#56B1F7"])
    im = ax2.imshow(zz, origin="lower", extent=[43, 96, 1.5, 5.3], cmap=cmap, aspect="auto", interpolation="bilinear")
    ax2.set_facecolor("#EBEBEB")
    ax2.set_title("guide_colourbar", loc="left", fontsize=11)
    ax2.text(-0.12, 1.03, "B", transform=ax2.transAxes, fontsize=14, fontweight="bold")
    ax2.set_xlabel("waiting"); ax2.set_ylabel("eruptions")
    cb = fig.colorbar(im, ax=ax2, fraction=0.045, pad=0.04)
    cb.outline.set_edgecolor("red")
    fig.subplots_adjust(wspace=0.5)
    return fig


def py_4_11(data=None, **kw):
    from matplotlib.colors import LinearSegmentedColormap
    mp = _load_mpg_local()
    fig, ax = plt.subplots(figsize=(7.2, 6.0))
    _gg_grey_style(ax)
    cmap = LinearSegmentedColormap.from_list("ggblue", ["#132B43", "#56B1F7"])
    drv_mk = {"4": "o", "f": "^", "r": "s"}
    drv_keys = sorted(mp["drv"].astype(str).unique())
    # In R drv has 3 levels: 4, f, r
    for dv in ["4", "f", "r"]:
        s = mp[mp["drv"] == dv]
        alphas = 0.3 + 0.7 * (s["cyl"] - s["cyl"].min()) / (s["cyl"].max() - s["cyl"].min() + 1e-9)
        sc = ax.scatter(s["displ"], s["hwy"], c=s["cty"], cmap=cmap, s=28 + (s["year"] - 1999) * 14,
                        marker=drv_mk.get(dv, "o"), alpha=None, edgecolor="none")
    # plot individually to allow varying alpha
    ax.collections[0].remove() if ax.collections else None
    for dv in ["4", "f", "r"]:
        s = mp[mp["drv"] == dv]
        for _, r in s.iterrows():
            al = 0.3 + 0.7 * (r["cyl"] - 4) / 4.0
            ax.scatter(r["displ"], r["hwy"], c=[cmap((r["cty"] - mp["cty"].min()) / (mp["cty"].max() - mp["cty"].min()))],
                       s=28 + (r["year"] - 1999) * 14, marker=drv_mk.get(dv, "o"), alpha=al, edgecolor="none")
    ax.set_xlabel("displ"); ax.set_ylabel("hwy")
    ax.set_title("guide_colourbar+guide_legend", loc="center", fontsize=11)
    cb = fig.colorbar(sc, ax=ax, orientation="horizontal", fraction=0.05, pad=0.12, label="cty")
    cb.ax.xaxis.set_label_position("bottom")
    # size legend top (year 2000..2008 -> 2000, 2002, 2004, 2006, 2008)
    yrs = [2000, 2002, 2004, 2006, 2008]
    handles_yr = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="black", markersize=3 + (y - 2000) * 0.4, label=str(y)) for y in yrs]
    ax.legend(handles=handles_yr, title="year", frameon=False, ncol=5, loc="lower center", bbox_to_anchor=(0.35, 1.01), fontsize=8, title_fontsize=9)
    # drv shape legend on right
    handles_dr = [plt.Line2D([0], [0], marker=drv_mk[d], color="w", markerfacecolor="black", markersize=7, label=d) for d in ["4", "f", "r"]]
    leg = ax.legend(handles=handles_dr, title="drv", frameon=False, loc="center left", bbox_to_anchor=(1.02, 0.5))
    # alpha legend inside
    alph_vals = [4, 5, 6, 7, 8]
    handles_al = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="black", alpha=0.3 + 0.7*(a-4)/4.0, markersize=5, label=str(a)) for a in alph_vals]
    ax.add_artist(leg)
    ax.legend(handles=handles_al, title="cyl", frameon=True, facecolor="white", framealpha=0.85, edgecolor="none", fontsize=7, title_fontsize=8, loc="upper center", bbox_to_anchor=(0.62, 0.80), labelspacing=0.35)
    return fig




def py_4_14(data=None, **kw):
    iris = _load_iris_local()
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 5.2))
    cols = _r_hue(3)
    for ax, kg in zip(axes, ["crossbar", "vpath"]):
        _gg_grey_style(ax)
        for sp, c in zip(["setosa", "versicolor", "virginica"], cols):
            s = iris[iris["Species"] == sp]
            ax.scatter(s["Sepal.Length"], s["Petal.Length"], s=30, color=c, edgecolor="none")
        ax.set_xlabel("Sepal.Length"); ax.set_ylabel("Petal.Length")
        handles = []
        for c in cols:
            if kg == "crossbar":
                h = plt.Line2D([0], [0], marker="s", color="w", markerfacecolor="none", markeredgecolor=c, markersize=11, markeredgewidth=1.4)
            else:
                h = plt.Line2D([0], [0], marker="|", color=c, markersize=14, markeredgewidth=2.0)
            handles.append(h)
        leg = ax.legend(handles=handles, labels=["setosa", "versicolor", "virginica"], title=kg, frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=10)
    fig.subplots_adjust(wspace=0.55)
    return fig




def py_4_17(data=None, **kw):
    mp = _load_mpg_local()
    sub = mp[mp["drv"].isin(["f", "r"])]
    fig = plt.figure(figsize=(11.0, 5.4))
    classes = sorted(mp["class"].unique())
    hues7 = ["#F8766D", "#C49A00", "#7CAE00", "#00BE67", "#00BFC4", "#00A9FF", "#C77CFF"]
    pal = dict(zip(classes, hues7))
    # Left p (default grey theme)
    gs_l = fig.add_gridspec(1, 2, left=0.06, right=0.37, top=0.85, bottom=0.12, wspace=0.0)
    for i, dv in enumerate(["f", "r"]):
        ax = fig.add_subplot(gs_l[i])
        _gg_grey_style(ax)
        for cl in classes:
            s = sub[(sub["drv"] == dv) & (sub["class"] == cl)]
            if len(s): ax.scatter(s["displ"], s["hwy"], s=22, color=pal[cl], edgecolor="none")
        ax.set_title(dv, fontsize=10, pad=4, bbox=dict(boxstyle="square,pad=0.25", facecolor="#D9D9D9", edgecolor="none"))
        ax.set_xlim(1.5, 7.5); ax.set_ylim(13, 43); ax.tick_params(labelsize=7.5)
        if i > 0: ax.set_yticklabels([])
    fig.text(0.21, 0.92, "Fuel Efficiency vs. Engine Displacement", ha="center", fontsize=10.5, fontweight="bold")
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal[c], markersize=6, label=c) for c in classes]
    fig.legend(handles=handles, title="class", frameon=False, loc="center left", bbox_to_anchor=(0.38, 0.5), fontsize=8)

    # Right custom theme p
    gs_r = fig.add_gridspec(1, 2, left=0.56, right=0.81, top=0.85, bottom=0.12, wspace=0.0)
    for i, dv in enumerate(["f", "r"]):
        ax = fig.add_subplot(gs_r[i])
        ax.set_facecolor("white"); ax.grid(False)
        for sp in ax.spines.values(): sp.set_visible(True); sp.set_color("black")
        for cl in classes:
            s = sub[(sub["drv"] == dv) & (sub["class"] == cl)]
            if len(s): ax.scatter(s["displ"], s["hwy"], s=22, color=pal[cl], edgecolor="none")
        ax.set_title(dv, fontsize=10, fontweight="bold", pad=4, bbox=dict(boxstyle="square,pad=0.25", facecolor="grey", edgecolor="grey"))
        ax.set_xlim(1.5, 7.5); ax.set_ylim(13, 43); ax.tick_params(labelsize=7.5, colors="black")
        if i > 0: ax.set_yticklabels([])
    fig.text(0.68, 0.92, "Fuel Efficiency vs. Engine Displacement", ha="center", fontsize=10)
    leg = fig.legend(handles=handles, title="class", frameon=True, loc="center left", bbox_to_anchor=(0.82, 0.46), fontsize=8, labelspacing=0.55)
    leg.get_frame().set_edgecolor("black"); leg.get_frame().set_facecolor("white")
    return fig


def py_4_18(data=None, **kw):
    iris = _load_iris_local()
    fig = plt.figure(figsize=(8.4, 4.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[2, 1], wspace=0.28)
    ax1 = fig.add_subplot(gs[0]); ax2 = fig.add_subplot(gs[1])
    _gg_grey_style(ax1); _gg_grey_style(ax2)
    ax1.scatter(iris["Sepal.Length"], iris["Sepal.Width"], s=26, color="black", edgecolor="none")
    ax1.set_xlabel("Sepal.Length"); ax1.set_ylabel("Sepal.Width")
    cols = _r_hue(3)
    for sp, c in zip(["setosa", "versicolor", "virginica"], cols):
        vals = iris.loc[iris["Species"] == sp, "Sepal.Length"]
        pos = ["setosa", "versicolor", "virginica"].index(sp) + 1
        ax2.boxplot([vals], positions=[pos], widths=0.5, patch_artist=True,
                    boxprops=dict(facecolor=c, edgecolor="black"), medianprops=dict(color="black"),
                    whiskerprops=dict(color="black"), capprops=dict(color="black"), showfliers=True)
    ax2.set_xticks([1, 2, 3]); ax2.set_xticklabels(["setosa", "versicolor", "virginica"], fontsize=9)
    ax2.set_xlabel("Species"); ax2.set_ylabel("Sepal.Length"); ax2.set_ylim(4.3, 8.3)
    handles = [mpatches.Patch(facecolor=c, edgecolor="black", label=sp) for sp, c in zip(["setosa", "versicolor", "virginica"], cols)]
    ax2.legend(handles=handles, title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(right=0.80)
    return fig


def py_4_19(data=None, **kw):
    iris = _load_iris_local()
    fig = plt.figure(figsize=(7.6, 5.8))
    gs = fig.add_gridspec(2, 3, height_ratios=[2, 1], hspace=0.42, wspace=0.16, left=0.09, right=0.82, top=0.95, bottom=0.08)
    cols = _r_hue(3)
    for j, sp in enumerate(["setosa", "versicolor", "virginica"]):
        ax = fig.add_subplot(gs[0, j])
        _gg_grey_style(ax)
        s = iris[iris["Species"] == sp]
        ax.scatter(s["Sepal.Length"], s["Sepal.Width"], s=22, color="black", edgecolor="none")
        ax.set_title(sp, fontsize=9.5, pad=4, bbox=dict(boxstyle="square,pad=0.25", facecolor="#D9D9D9", edgecolor="none"))
        ax.set_xlim(4, 8.6); ax.set_ylim(1.9, 4.6)
        ax.set_xticks([5, 6, 7, 8]); ax.tick_params(labelsize=8)
        if j == 0: ax.set_ylabel("Sepal.Width")
        else: ax.set_yticklabels([])
        if j == 1: ax.set_xlabel("Sepal.Length")
    axb = fig.add_subplot(gs[1, :])
    _gg_grey_style(axb)
    for i, (sp, c) in enumerate(zip(["setosa", "versicolor", "virginica"], cols)):
        vals = iris.loc[iris["Species"] == sp, "Sepal.Length"]
        axb.boxplot([vals], positions=[i + 1], widths=0.5, patch_artist=True,
                    boxprops=dict(facecolor=c, edgecolor="black"), medianprops=dict(color="black"),
                    whiskerprops=dict(color="black"), capprops=dict(color="black"))
    axb.set_xticks([1, 2, 3]); axb.set_xticklabels(["setosa", "versicolor", "virginica"], fontsize=9)
    axb.set_ylim(4.3, 8.3); axb.set_ylabel("Sepal.Length"); axb.set_xlabel("Species")
    handles = [mpatches.Patch(facecolor=c, edgecolor="black", label=sp) for sp, c in zip(["setosa", "versicolor", "virginica"], cols)]
    fig.legend(handles=handles, title="Species", frameon=False, loc="center left", bbox_to_anchor=(0.83, 0.25))
    return fig



def py_4_21(data=None, **kw):
    iris = _load_iris_local()
    fig = plt.figure(figsize=(7.6, 5.8))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 0.35, 1], left=0.08, right=0.97, top=0.90, bottom=0.09)
    ax1 = fig.add_subplot(gs[0]); _gg_grey_style(ax1)
    ax1.scatter(iris["Sepal.Length"], iris["Sepal.Width"], s=24, color="black", edgecolor="none")
    ax1.set_xlabel("Sepal.Length"); ax1.set_ylabel("Sepal.Width")
    ax1.text(-0.18, 1.12, "A", transform=ax1.transAxes, fontsize=15)

    gs_r = gs[2].subgridspec(1, 3, wspace=0.05)
    for j, sp in enumerate(["setosa", "versicolor", "virginica"]):
        ax = fig.add_subplot(gs_r[j]); _gg_grey_style(ax)
        s = iris[iris["Species"] == sp]
        ax.scatter(s["Sepal.Length"], s["Sepal.Width"], s=18, color="black", edgecolor="none")
        ax.set_title(sp, fontsize=8, pad=3, bbox=dict(boxstyle="square,pad=0.2", facecolor="#D9D9D9", edgecolor="none"))
        ax.set_xlim(4, 8.6); ax.set_ylim(1.9, 4.6); ax.set_xticks([5, 6, 7, 8]); ax.tick_params(labelsize=7)
        if j == 0:
            ax.set_ylabel("Sepal.Width"); ax.text(-0.32, 1.10, "B", transform=ax.transAxes, fontsize=15)
        else:
            ax.set_yticklabels([])
        ax.set_xlabel("Sepal.Length", fontsize=8.5)
    return fig


def py_4_22(data=None, **kw):
    iris = _load_iris_local()
    fig, ax1 = plt.subplots(figsize=(8.2, 5.8))
    _gg_grey_style(ax1)
    ax1.scatter(iris["Sepal.Length"], iris["Sepal.Width"], s=26, color="black", edgecolor="none")
    ax1.set_xlabel("Sepal.Length"); ax1.set_ylabel("Sepal.Width")
    # inset axes at [0.58, 0.44, 0.36, 0.46]
    ax_in = fig.add_axes([0.55, 0.43, 0.36, 0.47])
    _gg_grey_style(ax_in)
    ax_in.set_facecolor("white")
    ax_in.patch.set_alpha(1.0)
    for sp, c in zip(["setosa", "versicolor", "virginica"], _r_hue(3)):
        vals = iris.loc[iris["Species"] == sp, "Sepal.Length"]
        pos = ["setosa", "versicolor", "virginica"].index(sp) + 1
        ax_in.boxplot([vals], positions=[pos], widths=0.5, patch_artist=True, boxprops=dict(facecolor=c, edgecolor="black"), medianprops=dict(color="black"), showfliers=True)
    ax_in.set_xticks([1, 2, 3]); ax_in.set_xticklabels(["setosa", "versicolor", "virginica"], fontsize=7.5)
    ax_in.set_ylim(4.3, 8.3); ax_in.set_ylabel("Sepal.Length", fontsize=8.5); ax_in.set_xlabel("Species", fontsize=8.5); ax_in.tick_params(labelsize=8)
    handles = [mpatches.Patch(facecolor=c, edgecolor="black", label=sp) for sp, c in zip(["setosa", "versicolor", "virginica"], _r_hue(3))]
    ax_in.legend(handles=handles, title="Species", frameon=False, fontsize=7.5, title_fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    return fig


def py_5_1(data=None, **kw):
    pal_defs = _load_pal_defs()
    brew = pal_defs["brew_all"]
    order_pals = ["YlOrRd", "YlOrBr", "YlGnBu", "YlGn", "Reds", "RdPu", "Purples", "PuRd",
                  "PuBuGn", "PuBu", "OrRd", "Oranges", "Greys", "Greens", "GnBu", "BuPu", "BuGn", "Blues",
                  "Set2", "Paired", "Dark2", "Set1", "Set3", "Accent", "Pastel1", "Pastel2",
                  "RdYlBu", "RdBu", "PuOr", "PRGn", "PiYG", "BrBG", "RdGy", "RdYlGn", "Spectral"]
    groups = [order_pals[:18], order_pals[18:26], order_pals[26:]]
    fig, ax = plt.subplots(figsize=(7.6, 9.6))
    ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(0, 44)
    ycur = 43
    for gi, grp in enumerate(groups):
        for nm in grp:
            cols = brew[nm]
            nc = len(cols)
            for k, c in enumerate(cols):
                w = 9.5 / nc
                ax.add_patch(Rectangle((1.8 + k * w, ycur - 0.36), w, 0.72, facecolor=c, edgecolor="white", lw=0.3))
            ax.text(1.6, ycur, nm, ha="right", va="center", fontsize=8.5, fontweight="bold")
            ycur -= 1.0
        ycur -= 0.9
    return fig



def py_5_3(data=None, **kw):
    # scico_palette_show default draws sequential + diverging multi-colour ribbons by palette name.
    # Use R-verified palette names; generate exact scico hex colors via exported list? We have corkO plus brew_all.
    # To render faithful scico ribbons in Python offline, load pre-exported scico preview colors.
    import json
    pal_defs = _load_pal_defs()
    # Use all 39 scico palette names in 6 columns; if full scico sample hexes present use them, else fallback to scico-like scientific ramps
    scico_ramps = pal_defs.get("scico_ramps")
    names = pal_defs["scico_names"]
    fig, ax = plt.subplots(figsize=(9.4, 6.2))
    ax.axis("off"); ax.set_xlim(0, 6); ax.set_ylim(0, 7.5)
    if scico_ramps is None:
        scico_ramps = {}
    for i, nm in enumerate(names):
        r, c = divmod(i, 6)
        y = 6.8 - r
        x = c + 0.05
        cols = scico_ramps.get(nm, pal_defs["corkO"][::32])
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list(nm, cols)
        ax.imshow(np.linspace(0, 1, 128).reshape(1, -1), extent=[x, x + 0.85, y - 0.22, y + 0.18], aspect="auto", cmap=cmap)
        ax.text(x + 0.425, y + 0.31, nm, ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    return fig


def py_5_4(data=None, **kw):
    from matplotlib.colors import LinearSegmentedColormap
    vol = _load_book_df("volcano")
    grid_z = vol.pivot(index="y", columns="x", values="height").values
    pal = _load_pal_defs()["corkO"][::16]
    cmap = LinearSegmentedColormap.from_list("corkO", pal)
    fig, ax = plt.subplots(figsize=(6.8, 5.4))
    ax.imshow(grid_z, origin="lower", extent=[1, grid_z.shape[1], 1, grid_z.shape[0]], cmap=cmap, aspect="auto", interpolation="nearest")
    ax.set_xlabel("x"); ax.set_ylabel("y")
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=matplotlib.colors.Normalize(vmin=vol["height"].min(), vmax=vol["height"].max()))
    fig.colorbar(sm, ax=ax, fraction=0.045, pad=0.04, label="height")
    return fig


def py_5_5(data=None, **kw):
    wes = _load_pal_defs()["wes_all"]
    nms = list(wes.keys())
    half = (len(nms) + 1) // 2
    cols_left = nms[:half]; cols_right = nms[half:]
    max_rows = max(len(cols_left), len(cols_right))
    fig, ax = plt.subplots(figsize=(9.6, 8.6))
    ax.axis("off"); ax.set_xlim(0, 12.4); ax.set_ylim(0, max_rows * 1.35 + 0.6)
    for col_i, arr in enumerate([cols_left, cols_right]):
        for ii, nm in enumerate(arr):
            cs = wes[nm]; nc = len(cs)
            y0 = (len(arr) - ii) * 1.35
            for k, c in enumerate(cs):
                xl = col_i * 6.2 + k * (5.4 / nc)
                ax.add_patch(Rectangle((xl, y0 - 0.38), 5.4 / nc, 0.70, facecolor=c, edgecolor="#444444", lw=0.3))
                ax.text(xl + 2.7 / nc, y0 - 0.03, c, ha="center", va="center", fontsize=5.2, color="#333333", fontweight="bold")
            ax.text(col_i * 6.2 + 2.7, y0 + 0.52, nm, ha="center", va="center", fontsize=8, fontweight="bold")
    return fig


def py_5_6(data=None, **kw):
    from matplotlib.colors import LinearSegmentedColormap
    pal_defs = _load_pal_defs()
    cmap = LinearSegmentedColormap.from_list("zissou1", pal_defs["zissou1"])
    lv_x = ["P", "O", "M", "I", "K", "J", "L", "N", "G", "E", "D", "C", "A", "B", "H", "F"]
    lv_y = ["b", "a", "d", "c", "f", "e", "h", "g", "i"]
    rng = np.random.default_rng(123)
    R = np.arange(1, len(lv_y) + 1)[:, None]
    C = np.arange(1, len(lv_x) + 1)[None, :]
    base = -6 + (C / 16.0) * 11 + np.sin(R) * 1.5
    mat = base + rng.normal(0, 1.2, size=(len(lv_y), len(lv_x)))
    mat[:, :3] -= 8
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 5.0), gridspec_kw={"width_ratios": [1.25, 1]})
    ax1.imshow(mat, origin="lower", cmap=cmap, aspect="auto", vmin=-10, vmax=7)
    ax1.set_xticks(range(16)); ax1.set_xticklabels(lv_x, fontsize=8)
    ax1.set_yticks(range(9)); ax1.set_yticklabels(lv_y, fontsize=8)
    for s in ax1.spines.values(): s.set_visible(False)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=matplotlib.colors.Normalize(-10, 7))
    fig.colorbar(sm, ax=ax1, fraction=0.045, pad=0.03, label="value")

    _classic_theme(ax2, grid=True)
    iris = _load_iris_local()
    z5 = pal_defs["zissou1_5"][:3]
    # Zissou1 discrete: #3B9AB2 (blue), #78B7C5 (light blue), #EBCC2A (yellow) etc -> take distinct indices 0,2,4 for 3 groups
    z_dis = pal_defs["zissou1_5"]
    cols = [z_dis[0], z_dis[len(z_dis)//2], z_dis[-1]]
    for sp, c in zip(["setosa", "versicolor", "virginica"], cols):
        s = iris[iris["Species"] == sp]
        ax2.scatter(s["Sepal.Length"], s["Sepal.Width"], s=26, color=c, edgecolor="none", label=sp)
    ax2.set_xlabel("Sepal.Length"); ax2.set_ylabel("Sepal.Width")
    ax2.legend(title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(wspace=0.35, right=0.86)
    return fig


def py_5_7(data=None, **kw):
    met = _load_pal_defs()["met_all"]
    nms = list(met.keys())
    ncol_p = 4
    per_col = (len(nms) + ncol_p - 1) // ncol_p
    fig, ax = plt.subplots(figsize=(10.0, 10.8))
    ax.axis("off"); ax.set_xlim(0, ncol_p * 3.0); ax.set_ylim(0, per_col * 1.2 + 0.6)
    for col_i in range(ncol_p):
        arr = nms[col_i * per_col: min((col_i + 1) * per_col, len(nms))]
        for ii, nm in enumerate(arr):
            cs = met[nm]; nc = len(cs)
            y0 = (per_col - ii) * 1.2
            for k, c in enumerate(cs):
                xl = col_i * 3.0 + k * (2.5 / nc)
                ax.add_patch(Rectangle((xl, y0 - 0.28), 2.5 / nc, 0.54, facecolor=c, edgecolor="#555555", lw=0.2))
            ax.text(col_i * 3.0 + 1.3, y0 + 0.42, nm, ha="center", va="center", fontsize=7.2, fontweight="bold")
    return fig


def py_5_8(data=None, **kw):
    from matplotlib.colors import LinearSegmentedColormap
    pal_defs = _load_pal_defs()
    iris = _load_iris_local()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 5.0))
    _classic_theme(ax1, grid=True)
    for sp, c in zip(["setosa", "versicolor", "virginica"], pal_defs["met_Renoir"][:3]):
        s = iris[iris["Species"] == sp]
        ax1.scatter(s["Sepal.Length"], s["Sepal.Width"], s=20, color=c, edgecolor="none", label=sp)
    ax1.set_xlabel("Sepal.Length"); ax1.set_ylabel("Sepal.Width")
    ax1.legend(title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))

    _classic_theme(ax2, grid=True)
    cmap = LinearSegmentedColormap.from_list("cassatt", pal_defs["met_Cassatt1"])
    norm = matplotlib.colors.Normalize(vmin=iris["Sepal.Width"].min(), vmax=iris["Sepal.Width"].max())
    for xpos, sp in zip([0, 1, 2], ["setosa", "versicolor", "virginica"]):
        vals = iris.loc[iris["Species"] == sp, "Sepal.Width"].values
        ax2.scatter(np.full(len(vals), xpos), vals, c=cmap(norm(vals)), s=28, edgecolor="none")
    ax2.set_xticks([0, 1, 2]); ax2.set_xticklabels(["setosa", "versicolor", "virginica"])
    ax2.set_xlabel("Species"); ax2.set_ylabel("Sepal.Width")
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    fig.colorbar(sm, ax=ax2, fraction=0.05, pad=0.04, label="Sepal.Width")
    fig.subplots_adjust(wspace=0.42, right=0.86)
    return fig


def py_4_12(data=None, **kw):
    fig, ax = plt.subplots(figsize=(8.6, 6.2))
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.add_patch(Rectangle((0.06, 0.09), 0.052, 0.82, facecolor="#4DAF4A", edgecolor="black", lw=1.4))
    ax.text(0.086, 0.5, "plot", rotation=90, ha="center", va="center", fontsize=13, fontweight="bold")
    ax.text(0.145, 0.5, "legend.box.spacing", rotation=90, ha="center", va="center", fontsize=9.5)

    def leg_box(yc):
        ax.add_patch(Rectangle((0.21, yc - 0.18), 0.56, 0.36, facecolor="#9E9E9E", edgecolor="none"))
        ax.add_patch(Rectangle((0.23, yc + 0.10), 0.52, 0.06, facecolor="#FDE725", edgecolor="black"))
        ax.text(0.24, yc + 0.13, "title", va="center", fontsize=10, fontweight="bold")
        for r in range(3):
            for c in range(2):
                x0 = 0.23 + c * 0.26
                y0 = yc + 0.005 - r * 0.082 - 0.03 + 0.03
                y0 = yc + 0.035 - r * 0.082 - 0.03
                ax.add_patch(Rectangle((x0, y0), 0.062, 0.06, facecolor="#C51B8A", edgecolor="black"))
                ax.text(x0 + 0.031, y0 + 0.03, "key", ha="center", va="center", fontsize=8, color="white")
                ax.add_patch(Rectangle((x0 + 0.062, y0), 0.18, 0.06, facecolor="#2C7FB8", edgecolor="black"))
                ax.text(x0 + 0.062 + 0.09, y0 + 0.03, "label", ha="center", va="center", fontsize=8, color="white")

    leg_box(0.68)
    leg_box(0.26)
    arr = dict(arrowstyle="->", color="black", lw=1.1)
    ax.annotate("", xy=(0.77, 0.80), xytext=(0.81, 0.80), arrowprops=arr)
    ax.text(0.815, 0.80, "legend.title = element_text(margin = margin(b = ...))", va="center", fontsize=7.6)
    ax.annotate("", xy=(0.77, 0.68), xytext=(0.81, 0.68), arrowprops=arr)
    ax.text(0.815, 0.68, "legend.key.spacing.y", va="center", fontsize=8.2)
    ax.annotate("", xy=(0.59, 0.615), xytext=(0.66, 0.615), arrowprops=arr)
    ax.text(0.665, 0.615, "legend.key.spacing.x", va="center", fontsize=8)
    ax.annotate("", xy=(0.40, 0.56), xytext=(0.40, 0.50), arrowprops=arr)
    ax.text(0.41, 0.515, "legend.text = element_text(margin = margin(l = ...))", va="center", fontsize=7.4)
    ax.annotate("", xy=(0.18, 0.43), xytext=(0.18, 0.49), arrowprops=dict(arrowstyle="<->", color="black", lw=1.1))
    ax.text(0.172, 0.46, "legend.spacing.y", ha="right", va="center", fontsize=7.6)
    ax.annotate("", xy=(0.77, 0.46), xytext=(0.81, 0.46), arrowprops=arr)
    ax.text(0.815, 0.46, "legend.margin", va="center", fontsize=8.2)
    ax.annotate("", xy=(0.77, 0.40), xytext=(0.81, 0.40), arrowprops=arr)
    ax.text(0.815, 0.40, "legend.box.margin", va="center", fontsize=8.2)
    return fig


def py_4_13(data=None, **kw):
    # Draw 12 key-glyph legend samples faithfully matching R's extracted guide-box legends
    fig = plt.figure(figsize=(10.2, 7.4))
    gs = fig.add_gridspec(3, 4, left=0.02, right=0.98, top=0.95, bottom=0.03, wspace=0.15, hspace=0.15)
    titles = ["timeseries", "boxplot", "pointrange", "vpath", "rect", "crossbar", "label", "polygon", "smooth", "point", "dotplot", "abline"]
    cols3 = ["#F8766D", "#00BA38", "#619CFF"]
    labs = ["setosa", "versicolor", "virginica"]
    for i, t in enumerate(titles):
        r, c = divmod(i, 4)
        ax = fig.add_subplot(gs[r, c])
        ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.text(0.05, 0.88, t, fontsize=12, fontweight="bold", va="center")
        for k, (cc, lb) in enumerate(zip(cols3, labs)):
            yy = 0.66 - k * 0.22
            if t == "timeseries":
                ls = ["solid", "dotted", "dashed"][k]
                ax.plot([0.06, 0.22], [yy, yy], color=cc, lw=1.6, ls=ls)
            elif t == "boxplot":
                ax.add_patch(Rectangle((0.08, yy - 0.06), 0.14, 0.12, facecolor=cc, alpha=0.25, edgecolor=cc, lw=1.2))
                ax.plot([0.08, 0.22], [yy, yy], color=cc, lw=1.4)
                ax.plot([0.15, 0.15], [yy - 0.09, yy - 0.06], color=cc, lw=1.0)
                ax.plot([0.15, 0.15], [yy + 0.06, yy + 0.09], color=cc, lw=1.0)
            elif t == "pointrange":
                ax.plot([0.15, 0.15], [yy - 0.07, yy + 0.07], color=cc, lw=1.2)
                ax.plot(0.15, yy, marker="o", color=cc, markersize=6)
            elif t == "vpath":
                ax.plot([0.15, 0.15], [yy - 0.075, yy + 0.075], color=cc, lw=2.2)
            elif t == "rect":
                ax.add_patch(Rectangle((0.07, yy - 0.06), 0.16, 0.12, facecolor=cc, edgecolor="#555", lw=0.6))
            elif t == "crossbar":
                ax.add_patch(Rectangle((0.07, yy - 0.045), 0.16, 0.09, facecolor="white", edgecolor=cc, lw=1.2))
                ax.plot([0.07, 0.23], [yy, yy], color=cc, lw=1.4)
            elif t == "label":
                ax.text(0.15, yy, "a", ha="center", va="center", fontsize=8, color=cc, bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor=cc, lw=0.8))
            elif t == "polygon":
                ax.add_patch(Polygon([[0.06, yy - 0.06], [0.24, yy - 0.045], [0.21, yy + 0.06], [0.08, yy + 0.045]], closed=True, facecolor=cc, edgecolor="none", alpha=0.85))
            elif t == "smooth":
                xx = np.linspace(0.06, 0.24, 30)
                yy_curve = yy + 0.03 * np.sin(np.linspace(0, 3.5, 30))
                ax.plot(xx, yy_curve, color=cc, lw=1.6)
            elif t == "point":
                ax.plot(0.15, yy, marker="o", color=cc, markersize=7)
            elif t == "dotplot":
                for dx in (-0.04, 0, 0.04):
                    ax.plot(0.15 + dx, yy - 0.02, marker="o", markersize=4, color=cc, markeredgecolor="black", markeredgewidth=0.4)
            elif t == "abline":
                ax.plot([0.06, 0.24], [yy - 0.05, yy + 0.05], color=cc, lw=1.5)
            ax.text(0.32, yy, lb, va="center", fontsize=11, color="black")
    return fig


def py_4_15(data=None, **kw):
    mp = _load_mpg_local()
    fig, axes = plt.subplots(2, 3, figsize=(11.6, 7.2))
    classes = sorted(mp["class"].unique())
    hues7 = ["#F8766D", "#C49A00", "#7CAE00", "#00BE67", "#00BFC4", "#00A9FF", "#C77CFF"]
    pal = dict(zip(classes, hues7))

    def style(ax, kind):
        ax.set_xlim(1.2, 7.4); ax.set_ylim(11, 46)
        for cl, c in pal.items():
            s = mp[mp["class"] == cl]
            ax.scatter(s["displ"], s["hwy"], s=18, color=c, edgecolor="none", label=cl)
        if kind == "default":
            ax.set_facecolor("#EBEBEB"); ax.grid(True, color="white", lw=0.8); ax.set_axisbelow(True)
            for sp in ax.spines.values(): sp.set_visible(False)
            ax.set_xlabel("displ", fontsize=9); ax.set_ylabel("hwy", fontsize=9)
        elif kind == "bw":
            ax.set_facecolor("white"); ax.grid(True, color="#D9D9D9", lw=0.7)
            for sp in ax.spines.values(): sp.set_visible(True); sp.set_color("black")
            ax.set_xlabel("displ", fontsize=9); ax.set_ylabel("hwy", fontsize=9)
        elif kind == "classic":
            ax.set_facecolor("white"); ax.grid(False)
            ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
            ax.set_xlabel("displ", fontsize=9); ax.set_ylabel("hwy", fontsize=9)
        elif kind == "void":
            ax.set_facecolor("white"); ax.grid(False); ax.set_xticks([]); ax.set_yticks([])
            for sp in ax.spines.values(): sp.set_visible(False)
            ax.set_xlabel(""); ax.set_ylabel("")
        elif kind == "test":
            ax.set_facecolor("white"); ax.grid(False)
            for sp in ax.spines.values(): sp.set_visible(True); sp.set_color("black")
            ax.set_xlabel("displ", fontsize=9); ax.set_ylabel("hwy", fontsize=9)
        elif kind == "minimal":
            ax.set_facecolor("white"); ax.grid(True, color="#EBEBEB", lw=0.8); ax.set_axisbelow(True)
            for sp in ax.spines.values(): sp.set_visible(False)
            ax.set_xlabel("displ", fontsize=9); ax.set_ylabel("hwy", fontsize=9)
        ax.tick_params(labelsize=7.5, colors="black")
        ax.legend(title="class", frameon=False, fontsize=7.2, title_fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5), labelspacing=0.4, handletextpad=0.3)

    kinds = [["default", "bw", "classic"], ["void", "test", "minimal"]]
    titles = [["", "theme_bw()", "theme_classic()"], ["theme_void()", "theme_test()", "theme_minimal()"]]
    for r in range(2):
        for c in range(3):
            style(axes[r, c], kinds[r][c])
            axes[r, c].set_title(titles[r][c], fontsize=11.5, pad=8)
    fig.subplots_adjust(wspace=1.05, hspace=0.38, left=0.04, right=0.97, top=0.93, bottom=0.07)
    return fig


def py_4_16(data=None, **kw):
    mp = _load_mpg_local()
    sub = mp[mp["drv"].isin(["f", "r"])]
    fig = plt.figure(figsize=(9.6, 6.8))
    gs = fig.add_gridspec(1, 2, left=0.21, right=0.79, top=0.81, bottom=0.19, wspace=0.0)
    classes = sorted(mp["class"].unique())
    hues7 = ["#F8766D", "#C49A00", "#7CAE00", "#00BE67", "#00BFC4", "#00A9FF", "#C77CFF"]
    pal = dict(zip(classes, hues7))
    for i, dv in enumerate(["f", "r"]):
        ax = fig.add_subplot(gs[i])
        ax.set_facecolor("white"); ax.grid(False)
        for sp in ax.spines.values(): sp.set_visible(True); sp.set_color("#666666")
        for cl in classes:
            s = sub[(sub["drv"] == dv) & (sub["class"] == cl)]
            if len(s):
                ax.scatter(s["displ"], s["hwy"], s=18, color=pal[cl], edgecolor="none")
        ax.set_title(dv, fontsize=10, pad=4, bbox=dict(boxstyle="square,pad=0.25", facecolor="#BFBFBF", edgecolor="black"))
        ax.set_xlim(1.5, 7.5); ax.set_ylim(13, 43)
        if i == 0: ax.set_ylabel("hwy", fontsize=10)
        else: ax.set_yticklabels([])
        ax.set_xticks([2, 3, 4, 5, 6, 7])
        ax.set_xlabel("displ", fontsize=10)
    fig.text(0.50, 0.91, "plot.title", ha="center", fontsize=10.5)
    fig.suptitle("Fuel Efficiency vs. Engine Displacement", x=0.50, y=0.85, fontsize=11, fontweight="bold")
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal[c], markersize=6, label=c) for c in classes]
    fig.legend(handles=handles, title="class", frameon=False, loc="center left", bbox_to_anchor=(0.80, 0.56), fontsize=8.5)

    def fig_arrow(x0, y0, x1, y1):
        from matplotlib.patches import FancyArrowPatch
        p = FancyArrowPatch((x0, y0), (x1, y1), transform=fig.transFigure, arrowstyle="->", mutation_scale=10, color="#8B3A3A", lw=1.1)
        fig.add_artist(p)

    fig_arrow(0.50, 0.90, 0.50, 0.87)
    fig.text(0.01, 0.84, "plot.background\nplot.margin", fontsize=9, va="center")
    fig_arrow(0.62, 0.86, 0.52, 0.82)
    fig.text(0.63, 0.875, "strip.background\nstrip.text", fontsize=9, va="center")
    fig_arrow(0.80, 0.86, 0.74, 0.78)
    fig.text(0.81, 0.88, "legend.title", fontsize=9.5, va="center")
    fig.text(0.86, 0.82, "legend.direction\nlegend.justification\nlegend.box.background", fontsize=8.5, va="center")
    fig_arrow(0.12, 0.65, 0.21, 0.65)
    fig.text(0.01, 0.70, "panel.background\npanel.border\npanel.grid.major\npanel.grid.minor", fontsize=8, va="center")
    fig.text(0.89, 0.64, "legend.text", fontsize=9.5, va="center")
    fig_arrow(0.89, 0.63, 0.80, 0.63)
    fig_arrow(0.09, 0.22, 0.21, 0.22)
    fig.text(0.01, 0.19, "axis.line.x", fontsize=9)
    fig_arrow(0.26, 0.11, 0.28, 0.18)
    fig.text(0.16, 0.07, "axis.text.x", fontsize=9)
    fig_arrow(0.36, 0.12, 0.35, 0.18)
    fig.text(0.31, 0.06, "axis.ticks.x", fontsize=9)
    fig_arrow(0.47, 0.075, 0.44, 0.15)
    fig.text(0.42, 0.03, "axis.title.x", fontsize=9)
    fig_arrow(0.56, 0.06, 0.48, 0.33)
    fig.text(0.56, 0.05, "panel.spacing.x", fontsize=9)
    fig_arrow(0.83, 0.14, 0.77, 0.52)
    fig.text(0.84, 0.10, "legend.key\nlegend.key.height\nlegend.key.width", fontsize=9, va="center")
    return fig


def py_4_20(data=None, **kw):
    iris = _load_iris_local()
    fig = plt.figure(figsize=(8.0, 6.4))
    gs = fig.add_gridspec(2, 2, hspace=0.34, wspace=0.26, left=0.08, right=0.78, top=0.96, bottom=0.08)
    cols = _r_hue(3)
    ax1 = fig.add_subplot(gs[0, 0]); _gg_grey_style(ax1)
    ax1.scatter(iris["Sepal.Length"], iris["Sepal.Width"], s=22, color="black", edgecolor="none")
    ax1.set_xlabel("Sepal.Length"); ax1.set_ylabel("Sepal.Width")

    gs_f = gs[0, 1].subgridspec(1, 3, wspace=0.06)
    for j, sp in enumerate(["setosa", "versicolor", "virginica"]):
        ax = fig.add_subplot(gs_f[j]); _gg_grey_style(ax)
        s = iris[iris["Species"] == sp]
        ax.scatter(s["Sepal.Length"], s["Sepal.Width"], s=14, color="black", edgecolor="none")
        ax.set_title(sp, fontsize=7.5, pad=2, bbox=dict(boxstyle="square,pad=0.2", facecolor="#D9D9D9", edgecolor="none"))
        ax.set_xlim(4, 8.6); ax.set_ylim(1.9, 4.6); ax.set_xticks([5, 6, 7, 8]); ax.tick_params(labelsize=6.5)
        if j == 0: ax.set_ylabel("Sepal.Width", fontsize=8)
        else: ax.set_yticklabels([])
        ax.set_xlabel("Sepal.Length", fontsize=8)

    ax3 = fig.add_subplot(gs[1, 0]); _gg_grey_style(ax3)
    for i, (sp, c) in enumerate(zip(["setosa", "versicolor", "virginica"], cols)):
        vals = iris.loc[iris["Species"] == sp, "Sepal.Length"]
        ax3.boxplot([vals], positions=[i + 1], widths=0.5, patch_artist=True, boxprops=dict(facecolor=c, edgecolor="black"), medianprops=dict(color="black"))
    ax3.set_xticks([1, 2, 3]); ax3.set_xticklabels(["setosa", "versicolor", "virginica"], fontsize=8)
    ax3.set_ylim(4.3, 8.3); ax3.set_ylabel("Sepal.Length"); ax3.set_xlabel("Species")

    ax4 = fig.add_subplot(gs[1, 1]); _gg_grey_style(ax4)
    sums = [iris.loc[iris["Species"] == sp, "Sepal.Length"].sum() for sp in ["setosa", "versicolor", "virginica"]]
    ax4.bar([1, 2, 3], sums, width=0.8, color=cols, edgecolor="black")
    ax4.set_xticks([1, 2, 3]); ax4.set_xticklabels(["setosa", "versicolor", "virginica"], fontsize=8)
    ax4.set_ylabel("Sepal.Length"); ax4.set_xlabel("Species")

    # R original fig 4.20 has two Species guides on right (upper one hollow/darker stroke, lower one solid)
    h1 = [mpatches.Patch(facecolor=c, edgecolor="#777777", lw=1.0, label=sp) for sp, c in zip(["setosa", "versicolor", "virginica"], cols)]
    h2 = [mpatches.Patch(facecolor=c, edgecolor="black", lw=1.0, label=sp) for sp, c in zip(["setosa", "versicolor", "virginica"], cols)]
    leg1 = fig.legend(handles=h1, title="Species", frameon=False, loc="center left", bbox_to_anchor=(0.79, 0.66))
    fig.add_artist(leg1)
    fig.legend(handles=h2, title="Species", frameon=False, loc="center left", bbox_to_anchor=(0.79, 0.34))
    return fig


def py_5_2(data=None, **kw):
    pal_defs = _load_pal_defs()
    set1 = pal_defs["brewer_Set1"][:5]
    cats = ["A", "B", "C", "D", "E"]
    vals = [3, 7, 2, 9, 4]
    fig, ax = plt.subplots(figsize=(6.0, 4.8))
    ax.set_facecolor("white")
    ax.grid(True, color="#EBEBEB", lw=0.9); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_visible(False)
    ax.bar(cats, vals, width=0.8, color=set1, edgecolor="black", linewidth=0.7)
    ax.set_xlabel("category"); ax.set_ylabel("value")
    ax.set_yticks([0.0, 2.5, 5.0, 7.5])
    return fig

_OVERRIDES: Dict[str, Callable[..., Any]] = {
    "3.1": py_3_1, "3.2": py_3_2,
    "4.1": py_4_1, "4.2": py_4_2, "4.3": py_4_3, "4.4": py_4_4, "4.5": py_4_5,    "4.6": py_4_6,    "4.7": py_4_7,

    "4.8": py_4_8,

    "4.9": py_4_9,    "4.10": py_4_10,

    "4.11": py_4_11,    "4.12": py_4_12,    "4.13": py_4_13,

    "4.14": py_4_14,    "4.15": py_4_15,    "4.16": py_4_16,

    "4.17": py_4_17,

    "4.18": py_4_18,

    "4.19": py_4_19,    "4.20": py_4_20,

    "4.21": py_4_21,

    "4.22": py_4_22,

    "5.1": py_5_1,    "5.2": py_5_2,

    "5.3": py_5_3,

    "5.4": py_5_4,

    "5.5": py_5_5,

    "5.6": py_5_6,

    "5.7": py_5_7,

    "5.8": py_5_8,
}


def has_override(fid: str) -> bool:
    return str(fid) in _OVERRIDES





def _autoload_part_overrides():
    """Discover and merge overrides from sibling book_overrides_part_*.py modules safely."""
    import os
    import importlib
    import pkgutil
    pkg_name = __package__ or "sci_plot"
    mod_dir = os.path.dirname(os.path.abspath(__file__))
    for info in pkgutil.iter_modules([mod_dir]):
        if info.name.startswith("book_overrides_part_"):
            try:
                mod = importlib.import_module(f"{pkg_name}.{info.name}")
                extra = getattr(mod, "_OVERRIDES", {})
                for k, v in extra.items():
                    _OVERRIDES[k] = v
            except Exception as _imp_err:
                import warnings as _warn
                _warn.warn(f"book_overrides_part load failed ({info.name}): {_imp_err}")


def draw_book_figure_py_override(fid: str, data=None, palette=None, font_size: Optional[float] = None,
                                 figsize=None, **kwargs) -> Optional[Any]:
    fid_s = str(fid)
    _autoload_part_overrides()
    if fid_s not in _OVERRIDES:
        return None
    plt.close("all")
    fig = _OVERRIDES[fid_s](data=data, palette=palette, **kwargs)
    if fig is None:
        fig = plt.gcf()
    if figsize is not None:
        try:
            fig.set_size_inches(float(figsize[0]), float(figsize[1]))
        except Exception:
            pass
    if font_size is not None:
        import matplotlib.text as mtext
        ratio = max(0.4, min(3.0, float(font_size) / 10.5))
        for t in fig.findobj(mtext.Text):
            try:
                t.set_fontsize(t.get_fontsize() * ratio)
            except Exception:
                pass
    # Outlier protection: never let stray out-of-canvas texts inflate tight bbox when saving
    try:
        fig.canvas.draw()
        W, H = fig.bbox.width, fig.bbox.height
        if W > 0 and H > 0:
            for ax in fig.axes:
                for t in ax.texts:
                    bb = t.get_window_extent()
                    if bb.x1 > W * 1.08 or bb.y1 > H * 1.08 or bb.x0 < -W * 0.12 or bb.y0 < -H * 0.12:
                        t.set_in_layout(False)
    except Exception:
        pass
    return fig

try:
    _autoload_part_overrides()
except Exception:
    pass
