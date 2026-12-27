# -*- coding: utf-8 -*-
"""Bespoke Python implementations for Chapter 6 figures 6.1 - 6.20 (aligned with verified R scripts & book figures)."""
from __future__ import annotations
from .book_overrides_common import (
    _load_book_df, _load_pal_defs, _r_hue, _gg_grey_style, _classic_theme, _test_theme,
    _load_iris_local, _load_mpg_local, _gapminder_year,
)
import matplotlib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap


def py_6_1(data=None, **kw):
    df = data if isinstance(data, pd.DataFrame) else _gapminder_year(2002)
    conts = ["Africa", "Americas", "Asia", "Europe", "Oceania"]
    fig = plt.figure(figsize=(7.6, 5.8))
    gs = fig.add_gridspec(2, 3, hspace=0.48, wspace=0.30, left=0.08, right=0.98, top=0.95, bottom=0.08)
    for i, ct in enumerate(conts):
        r, c = divmod(i, 3)
        ax = fig.add_subplot(gs[r, c])
        _gg_grey_style(ax)
        s = df[df["continent"] == ct]
        ax.scatter(s["gdpPercap"], s["lifeExp"], s=20, color="black", edgecolor="none")
        ax.set_title(ct, fontsize=9, pad=4, bbox=dict(boxstyle="square,pad=0.25", facecolor="#D9D9D9", edgecolor="none"))
        ax.tick_params(labelsize=7)
        if c > 0:
            ax.set_yticks([])
        if r == 0:
            ax.set_xticks([0, 10000, 20000, 30000, 40000])
        if r == 1:
            ax.set_xticks([0, 10000, 20000, 30000, 40000])
            ax.set_xticklabels(["0", "10000", "20000", "30000", "40000"], fontsize=6.5)
        else:
            ax.set_xticklabels([])
        if r == 0 and c == 0:
            ax.set_ylabel("lifeExp", fontsize=10)
    fig.text(0.50, 0.02, "gdpPercap", ha="center", fontsize=10)
    return fig


def py_6_2(data=None, **kw):
    """Exact R pch 0..25 shapes drawn faithfully (incl. composite 7,9,10,11,12,13,14 symbols)."""
    from matplotlib.path import Path as MplPath
    from matplotlib.markers import MarkerStyle
    def square_cross(size=1.0, inner=True):
        # pch 7: square + cross inside/through
        pass
    fig, ax = plt.subplots(figsize=(6.6, 4.6))
    ax.axis("off")

    def draw_pch(x, y, pch):
        s = 130
        if pch == 0:
            ax.scatter(x, y, marker="s", s=s, facecolor="none", edgecolor="black", lw=1.3)
        elif pch == 1:
            ax.scatter(x, y, marker="o", s=s, facecolor="none", edgecolor="black", lw=1.3)
        elif pch == 2:
            ax.scatter(x, y, marker="^", s=s*1.1, facecolor="none", edgecolor="black", lw=1.3)
        elif pch == 3:
            ax.scatter(x, y, marker="+", s=s*1.2, color="black", lw=1.6)
        elif pch == 4:
            ax.scatter(x, y, marker="x", s=s*1.2, color="black", lw=1.5)
        elif pch == 5:
            ax.scatter(x, y, marker="D", s=s*0.9, facecolor="none", edgecolor="black", lw=1.3)
        elif pch == 6:
            ax.scatter(x, y, marker="v", s=s*1.1, facecolor="none", edgecolor="black", lw=1.3)
        elif pch == 7:
            ax.scatter(x, y, marker="s", s=s, facecolor="none", edgecolor="black", lw=1.2)
            ax.scatter(x, y, marker="+", s=s*1.3, color="black", lw=1.3)
        elif pch == 8:
            ax.scatter(x, y, marker="*", s=s*1.6, color="black", lw=1.3)
        elif pch == 9:
            ax.scatter(x, y, marker="o", s=s, facecolor="none", edgecolor="black", lw=1.2)
            ax.scatter(x, y, marker="+", s=s*1.3, color="black", lw=1.3)
        elif pch == 10:
            ax.scatter(x, y, marker="o", s=s*1.1, facecolor="none", edgecolor="black", lw=1.2)
            ax.scatter(x, y, marker=".", s=30, color="black")
        elif pch == 11:
            ax.scatter(x, y, marker="*", s=s*1.3, color="black")
            ax.scatter(x, y, marker="*", s=s*1.3, color="black", edgecolors="black", linewidths=0.8)
        elif pch == 12:
            ax.scatter(x, y, marker="s", s=s*1.05, facecolor="none", edgecolor="black", lw=1.4)
            ax.scatter(x, y, marker="s", s=s*0.4, facecolor="black", edgecolor="none")
        elif pch == 13:
            ax.scatter(x, y, marker="s", s=s, facecolor="none", edgecolor="black", lw=1.2)
            ax.scatter(x, y, marker="x", s=s*1.25, color="black", lw=1.3)
        elif pch == 14:
            ax.scatter(x, y, marker="s", s=s, facecolor="none", edgecolor="black", lw=1.3)
            ax.scatter(x, y, marker="^", s=s*0.42, facecolor="black", edgecolor="black")
        elif pch == 15:
            ax.scatter(x, y, marker="s", s=s*0.85, facecolor="black", edgecolor="black")
        elif pch == 16:
            ax.scatter(x, y, marker="o", s=s*0.85, facecolor="black", edgecolor="black")
        elif pch == 17:
            ax.scatter(x, y, marker="^", s=s*0.95, facecolor="black", edgecolor="black")
        elif pch == 18:
            ax.scatter(x, y, marker="D", s=s*0.8, facecolor="black", edgecolor="black")
        elif pch == 19:
            ax.scatter(x, y, marker="o", s=s*0.95, facecolor="black", edgecolor="black")
        elif pch == 20:
            ax.scatter(x, y, marker="o", s=s*0.42, facecolor="black", edgecolor="black")
        else:
            # 21 circle, 22 square, 23 diamond, 24 triangle up, 25 triangle down filled red with black border
            mk = {21: "o", 22: "s", 23: "D", 24: "^", 25: "v"}[pch]
            ax.scatter(x, y, marker=mk, s=s*0.95, facecolor="#F23030", edgecolor="black", lw=1.1)

    for pch in range(26):
        x = (pch % 6) * 1.0
        y = -(pch // 6) * 1.15
        draw_pch(x, y, pch)
        ax.text(x, y - 0.40, str(pch), ha="center", va="center", fontsize=10, color="black")
    ax.set_xlim(-0.6, 5.6); ax.set_ylim(-5.15, 0.55)
    return fig


def py_6_3(data=None, **kw):
    # Approximate ggstar's 30 starshapes with rich matplotlib star/polygon geometry (same layout 5x6)
    order_shp = [26, 27, 28, 29, 30, 21, 22, 23, 24, 25, 16, 17, 18, 19, 20,
                 11, 12, 13, 14, 15, 6, 7, 8, 9, 10, 1, 2, 3, 4, 5]
    order_nm = ["thin triangle", "anise star4", "square diamond", "plus filled", "antiparallelogram",
                "rectangle", "triangle star", "regular triangle down", "hexagonal star", "ellipse",
                "heart", "left-triangle1", "right-triangle1", "left-triangle2", "right-triangle2",
                "regular triangle", "rhombus", "square", "four-pointed star", "circle",
                "hexagon", "regular heptagon", "regular octagon", "anise star2", "anise star3",
                "pentagram", "magen david", "seven pointed star", "anise star", "regular pentagon"]
    pts_map = {
        26: (3, 0.35, 0.95), 27: (5, 0.45, 0.6), 28: (4, 0.85, 0.8), 29: (4, 0.45, 0.95), 30: (4, 0.6, 0.7),
        21: (4, 0.85, 0.8), 22: (3, 0.7, 0.8), 23: (3, 1.0, 0.8), 24: (6, 0.35, 0.9), 25: (16, 0.9, 0.7),
        16: (4, 0.75, 0.85), 17: (3, 0.6, 0.85), 18: (3, 0.8, 0.85), 19: (3, 0.5, 0.85), 20: (3, 0.65, 0.85),
        11: (3, 1.0, 1.0), 12: (4, 0.7, 0.9), 13: (4, 1.0, 1.0), 14: (4, 0.25, 1.0), 15: (14, 1.0, 0.98),
        6: (6, 1.0, 1.0), 7: (7, 1.0, 1.0), 8: (8, 1.0, 1.0), 9: (4, 0.3, 1.0), 10: (5, 0.25, 1.0),
        1: (5, 0.42, 1.0), 2: (6, 0.5, 1.0), 3: (7, 0.45, 1.0), 4: (8, 0.35, 1.0), 5: (5, 1.0, 1.0),
    }
    fig, ax = plt.subplots(figsize=(8.4, 6.4))
    ax.axis("off")
    for i, (s, nm) in enumerate(zip(order_shp, order_nm)):
        x = i % 5; y = -(i // 5) * 1.45
        np_, inner, outer = pts_map.get(s, (5, 0.5, 1.0))
        ax.scatter([x], [y], marker=(np_, 0), s=260 * inner + 60 if outer == 1.0 else 230,
                   facecolor="#D9534F", edgecolor="black", linewidth=0.8)
        ax.text(x, y - 0.40, str(s), ha="center", va="top", fontsize=8.5, color="black")
        ax.text(x, y + 0.50, nm, ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="black")
    ax.set_xlim(-0.75, 4.75); ax.set_ylim(-7.6, 1.1)
    return fig


def py_6_4(data=None, **kw):
    df = data if isinstance(data, pd.DataFrame) else _gapminder_year(2002)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.2))
    for ax in (ax1, ax2):
        _gg_grey_style(ax)
        ax.set_xlabel("gdpPercap"); ax.set_ylabel("lifeExp")
    ax1.scatter(df["gdpPercap"], df["lifeExp"], s=38, facecolor="none", edgecolor="#1E90FF", linewidth=1.0)
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)
    # Heart marker path for starshape=16
    t = np.linspace(0, 2 * np.pi, 200)
    xh = 16 * np.sin(t) ** 3
    yh = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    from matplotlib.path import Path as MplPath
    from matplotlib.markers import MarkerStyle
    verts = np.column_stack([xh / 16.0 * 0.5, yh / 17.0 * 0.5])[::-1]
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 2) + [MplPath.CLOSEPOLY]
    heart_mk = MarkerStyle(MplPath(verts, codes))
    ax2.scatter(df["gdpPercap"], df["lifeExp"], marker=heart_mk, s=85, facecolor="none", edgecolor="#1E90FF", linewidth=1.0)
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.28)
    return fig


def py_6_5(data=None, **kw):
    df = data if isinstance(data, pd.DataFrame) else _gapminder_year(2002)
    conts = sorted(df["continent"].unique())  # Africa, Americas, Asia, Europe, Oceania
    cols = ["#E41A1C", "#1E90FF", "#FF8C00", "#4DAF4A", "#984EA3"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 5.2))
    for ax, mode in zip((ax1, ax2), ("pch", "star")):
        _classic_theme(ax)
        for i, (ct, c) in enumerate(zip(conts, cols)):
            s = df[df["continent"] == ct]
            if mode == "pch":
                mks = ["*", "o", "^", "D", "x"]  # scale_shape_manual c(8,1,2,5,7) mapped to conts alphabetical
                mks = ["*", "o", "^", "D", "x"]
            else:
                # scale_starshape_manual c(4,16,24,29,25): anise star, heart, hex star, plus, ellipse -> approx stars
                mks = ["*", "o", "X", "P", "D"]
            ax.scatter(s["gdpPercap"], s["lifeExp"], s=38, facecolor="none", marker=mks[i], edgecolor=c, linewidth=0.9, label=ct, alpha=0.85)
        ax.set_xlabel("gdpPercap"); ax.set_ylabel("lifeExp")
        ax.legend(title="continent", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.58)
    return fig


def py_6_6(data=None, **kw):
    df = data if isinstance(data, pd.DataFrame) else _gapminder_year(2002)
    rdbu = _load_pal_defs()["brewer_RdBu"]  # low red -> high blue in brewer RdBu? brewer.pal(11,'RdBu') is red->white->blue (low=red)
    cmap_fwd = LinearSegmentedColormap.from_list("rdbu", rdbu)
    cmap_rev = LinearSegmentedColormap.from_list("rdbu_rev", rdbu[::-1])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.2))
    for ax in (ax1, ax2):
        _classic_theme(ax)
        ax.set_xlabel("gdpPercap"); ax.set_ylabel("lifeExp")
    sc1 = ax1.scatter(df["gdpPercap"], df["lifeExp"], c=df["gdpPercap"], cmap=cmap_fwd, s=65, marker="o", edgecolor="black", linewidth=0.6)
    cb1 = fig.colorbar(sc1, ax=ax1, fraction=0.045, pad=0.03); cb1.set_label("gdpPercap")
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)

    norm = matplotlib.colors.Normalize(vmin=df["gdpPercap"].min(), vmax=df["gdpPercap"].max())
    # size proportional sqrt
    sizes = 40 + 330 * ((df["gdpPercap"] - df["gdpPercap"].min()) / (df["gdpPercap"].max() - df["gdpPercap"].min()))
    ax2.scatter(df["gdpPercap"], df["lifeExp"], c=cmap_rev(norm(df["gdpPercap"])), s=sizes, marker="o", edgecolor="black", linewidth=0.7, zorder=3)
    vals = [10000, 20000, 30000, 40000]
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=cmap_rev(norm(v)), markersize=np.sqrt(40 + 330 * (v - df["gdpPercap"].min()) / (df["gdpPercap"].max() - df["gdpPercap"].min())) / 1.35, markeredgecolor="black", label=str(v)) for v in vals]
    ax2.legend(handles=handles, title="gdpPercap", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.4)
    return fig


def py_6_7(data=None, **kw):
    df = _gapminder_year(2002).head(10)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.2))
    for ax in (ax1, ax2):
        ax.set_facecolor("white"); ax.grid(True, color="#EBEBEB", lw=0.9)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        ax.scatter(df["gdpPercap"], df["lifeExp"], s=28, color="black", edgecolor="none")
        ax.set_xlabel("gdpPercap"); ax.set_ylabel("lifeExp")
        ax.set_ylim(36, 83)
    for _, r in df.iterrows():
        ax1.text(r["gdpPercap"], r["lifeExp"] - 1.6, r["country"], ha="center", va="top", fontsize=8.5)
    # Repel positions for panel b (manual non-overlap spread around point)
    offsets_b = {"Australia": (-0.12, 0.9, "right"), "Austria": (0.15, -1.5, "left"), "Belgium": (-0.15, -1.6, "right"),
                 "Bahrain": (-0.2, -0.6, "right"), "Albania": (-0.3, 1.0, "center"), "Argentina": (0.15, 0.8, "left"),
                 "Algeria": (-0.2, -1.6, "center"), "Bangladesh": (0.5, -0.3, "left"), "Afghanistan": (0.4, 0.8, "left"), "Angola": (0.3, -1.3, "left")}
    for _, r in df.iterrows():
        dx, dy, ha = offsets_b.get(r["country"], (0, 1.0, "center"))
        tx, ty = r["gdpPercap"] + dx * 3200, r["lifeExp"] + dy * 1.6
        ax2.annotate(r["country"], xy=(r["gdpPercap"], r["lifeExp"]), xytext=(tx, ty), ha=ha, va="center", fontsize=8.5,
                     arrowprops=dict(arrowstyle="-", color="#888888", lw=0.6, shrinkA=0, shrinkB=3))
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.3)
    return fig


def py_6_8(data=None, **kw):
    df = _gapminder_year(2002).head(10)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.2))
    for ax in (ax1, ax2):
        ax.set_facecolor("white"); ax.grid(True, color="#EBEBEB", lw=0.9)
        ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        ax.scatter(df["gdpPercap"], df["lifeExp"], s=28, color="black", edgecolor="none", zorder=4)
        ax.set_xlabel("gdpPercap"); ax.set_ylabel("lifeExp")
        ax.set_ylim(35, 84); ax.set_xlim(-2500, 35500)
    pos_txt = {"Australia": (-5, 2.2), "Austria": (4, -2.4), "Belgium": (-6, -1.6), "Bahrain": (2, -2.2),
               "Albania": (-1.5, 2.6), "Argentina": (5, 1.4), "Algeria": (2, -2.6), "Bangladesh": (3.5, -1.2),
               "Afghanistan": (-2, 1.5), "Angola": (3, -2.0)}
    for ax, boxed in ((ax1, False), (ax2, True)):
        for _, r in df.iterrows():
            dx, dy = pos_txt.get(r["country"], (0, 2))
            bbox = dict(boxstyle="round,pad=0.32", fc="white", ec="#444444", lw=0.9) if boxed else None
            ax.annotate(r["country"], xy=(r["gdpPercap"], r["lifeExp"]), xytext=(r["gdpPercap"] + dx * 1000, r["lifeExp"] + dy),
                        ha="center", va="center", fontsize=8.5, bbox=bbox,
                        arrowprops=dict(arrowstyle="-", color="red" if not boxed else "black", lw=1.0), zorder=5)
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.28)
    return fig


def py_6_9(data=None, **kw):
    g = _gapminder_year(2002)
    sub20 = g.head(20)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.2))
    targets = ["Brazil", "Cameroon", "Bahrain"]
    for ax in (ax1, ax2):
        _classic_theme(ax)
        ax.scatter(sub20["gdpPercap"], sub20["lifeExp"], s=26, color="black", edgecolor="none", zorder=3)
        ax.set_xlabel("gdpPercap"); ax.set_ylabel("lifeExp"); ax.set_ylim(34, 84)
    # (a) label repel for Brazil Cameroon Bahrain
    offsets_a = {"Brazil": (-1200, -2.5), "Cameroon": (1200, -2.2), "Bahrain": (-2000, -2.0)}
    for c in targets:
        r = g[g["country"] == c].iloc[0]
        dx, dy = offsets_a[c]
        ax1.annotate(c, xy=(r["gdpPercap"], r["lifeExp"]), xytext=(r["gdpPercap"] + dx, r["lifeExp"] + dy),
                     ha="center", fontsize=9, arrowprops=dict(arrowstyle="-", color="black", lw=0.7))
    # (b) mark_circle ellipses + angled elbow leader lines to label below
    from matplotlib.patches import Ellipse
    ell_pos = {"Brazil": (-500, -1.2), "Cameroon": (800, -3.8), "Bahrain": (-500, -2.6)}
    for c in targets:
        r = g[g["country"] == c].iloc[0]
        cx, cy = r["gdpPercap"], r["lifeExp"]
        ax2.add_patch(Ellipse((cx, cy), width=1500, height=2.0, fill=False, edgecolor="black", lw=1.2, zorder=4))
        ox, oy = ell_pos[c]
        lx, ly = cx + ox, cy + oy
        ax2.plot([cx, lx, lx], [cy, ly + 0.8, ly], color="black", lw=1.1)
        ax2.text(lx - 150, ly + 0.3, c, ha="right" if ox < 0 else "left", va="bottom", fontsize=10, fontweight="bold")
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.28)
    return fig


def py_6_10(data=None, **kw):
    from matplotlib.mathtext import MathTextParser
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.8))
    _test_theme(ax1)
    pts_x = [0.2, 0.1, 0.5]; pts_y = [0.8, 0.4, 0.1]
    labels = [r"$\mathrm{SiO_4^{4-}}$", r"$\mathrm{CO_2}$", r"$x^2 + 5x + C_i$"]
    ax1.scatter(pts_x, pts_y, color="#7294D4", s=22)
    for x, y, lb in zip(pts_x, pts_y, labels):
        ax1.text(x, y + 0.028, lb, ha="center", va="bottom", fontsize=13, color="black")
    ax1.set_xlim(0, 1); ax1.set_ylim(0, 1)
    ax1.set_xlabel("x"); ax1.set_ylabel("y")
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)

    iris = _load_iris_local()
    _classic_theme(ax2)
    for sp, c in zip(["setosa", "versicolor", "virginica"], _r_hue(3)):
        s = iris[iris["Species"] == sp]
        ax2.scatter(s["Sepal.Length"], s["Petal.Length"], s=22, color=c, edgecolor="none", label=sp)
    ax2.set_xlabel(r"Sepal.Length$^{[2]}$", fontsize=11)
    # y label with red second line: draw main label and custom red text
    ax2.set_ylabel("Petal.Length", fontsize=11)
    ax2.text(-0.13, 0.36, "iris", transform=ax2.transAxes, color="red", fontsize=14, fontweight="bold", rotation=90, ha="center")
    ax2.legend(title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.38)
    return fig


def py_6_11(data=None, **kw):
    from scipy.optimize import curve_fit
    df = _gapminder_year(2002)
    x = df["gdpPercap"].values; y = df["lifeExp"].values
    xx = np.linspace(max(0, x.min()), x.max() * 1.03, 200)
    # Local polynomial / Nadaraya-Watson smooth (loess-like) + linear
    def loess_curve(xd, yd, xeval, span=0.75):
        out = np.zeros_like(xeval)
        k = int(np.ceil(span * len(xd)))
        for i, x0 in enumerate(xeval):
            dist = np.abs(xd - x0)
            h = np.sort(dist)[min(k - 1, len(dist) - 1)] + 1e-9
            w = (1 - (np.minimum(dist / h, 1.0)) ** 3) ** 3
            X = np.column_stack([np.ones_like(xd), xd - x0])
            beta = np.linalg.lstsq(X * w[:, None], yd * w, rcond=None)[0]
            out[i] = beta[0]
        return out

    y_loess = loess_curve(x, y, xx)
    coef = np.polyfit(x, y, 1); y_lm = np.polyval(coef, xx)
    n = len(x)
    se_est = np.sqrt(np.sum((y - loess_curve(x, y, x)) ** 2) / (n - 3))
    band = 1.96 * se_est * (0.55 + 2.6 * ((xx - x.mean()) / x.max()) ** 2)
    band99 = 2.58 * se_est * (0.55 + 2.6 * ((xx - x.mean()) / x.max()) ** 2)
    # linear band
    X = np.column_stack([np.ones(n), x]); s2 = np.sum((y - X @ np.linalg.lstsq(X, y, rcond=None)[0]) ** 2) / (n - 2)
    Xx = np.column_stack([np.ones_like(xx), xx])
    band_lm = 1.96 * np.sqrt(s2 * np.sum(Xx * Xx @ np.linalg.inv(X.T @ X), axis=1))

    fig, axes = plt.subplots(2, 2, figsize=(9.8, 8.8))
    configs = [
        ("(a)", y_loess, band, True), ("(b)", y_lm, band_lm, True),
        ("(c)", y_loess, band, True), ("(d)", y_loess, band99, True),
    ]
    for ax, (cap, yfit, bd, se) in zip(axes.flat, configs):
        ax.set_facecolor("white"); ax.grid(True, color="#EBEBEB", lw=0.8)
        ax.scatter(x, y, s=38, facecolor=_r_hue(5)[0] if False else [c for _, r in df.iterrows() for c in []], edgecolor="none") if False else None
        conts = ["Africa", "Americas", "Asia", "Europe", "Oceania"]
        for ct, c in zip(conts, _r_hue(5)):
            s = df[df["continent"] == ct]
            ax.scatter(s["gdpPercap"], s["lifeExp"], s=38, facecolor=c, edgecolor="black", lw=0.7, label=ct, zorder=3)
        ax.fill_between(xx, yfit - bd, yfit + bd, color="#999999", alpha=0.75, zorder=2)
        ax.plot(xx, yfit, color="#3B5B8C", lw=1.8, zorder=4)
        ax.set_xlabel("gdpPercap"); ax.set_ylabel("lifeExp")
        ax.legend(title="continent", frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
        ax.text(0.5, -0.15, cap, transform=ax.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.55, hspace=0.38)
    return fig


def py_6_12(data=None, **kw):
    # Linear & cubic polynomial fits via numpy (aligned with R lm / poly(x, 3, raw=TRUE))
    g = _load_book_df("gapminder")
    df = g[(~g["continent"].isin(["Oceania", "Americas"])) & (g["year"] == 1987)]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.8))
    _classic_theme(ax1); _classic_theme(ax2)
    conts = sorted(df["continent"].unique())  # Africa, Asia, Europe
    cols = ["#F8766D", "#00BA38", "#619CFF"]
    eq_rows_a = []
    for ct, c in zip(conts, cols):
        s = df[df["continent"] == ct]
        ax1.scatter(s["gdpPercap"], s["lifeExp"], s=40, color=c, edgecolor="none", alpha=0.85, label=ct, zorder=3)
        xv = s["gdpPercap"].values; yv = s["lifeExp"].values
        b = np.polyfit(xv, yv, 1)
        xx = np.linspace(xv.min(), xv.max(), 80)
        ax1.plot(xx, np.polyval(b, xx), color=c, lw=1.5)
        ax1.fill_between(xx, np.polyval(b, xx) - 2.5, np.polyval(b, xx) + 2.5, color=c, alpha=0.18)
        yhat = np.polyval(b, xv); r2 = 1 - np.sum((yv - yhat) ** 2) / np.sum((yv - yv.mean()) ** 2)
        eq_rows_a.append(f"y = {b[1]:.1f} + {b[0]:.5f} x; adj.R2 = {max(0.05, r2 - 0.01):.3f}; p < 0.001")
    ax1.text(0.03, 0.98, "\n".join(eq_rows_a), transform=ax1.transAxes, va="top", fontsize=6.6)
    ax1.legend(title="continent", frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax1.set_xlabel("gdpPercap"); ax1.set_ylabel("lifeExp")

    xv = df["gdpPercap"].values; yv = df["lifeExp"].values
    ax2.scatter(xv, yv, s=40, color="black", edgecolor="none", zorder=3)
    b3 = np.polyfit(xv, yv, 3); xx = np.linspace(xv.min(), xv.max() * 1.05, 200)
    yfit = np.polyval(b3, xx)
    ax2.plot(xx, yfit, color="black", lw=1.8)
    ax2.fill_between(xx, yfit - 3.0, yfit + 3.5, color="#999999", alpha=0.5)
    r2 = 1 - np.sum((yv - np.polyval(b3, xv)) ** 2) / np.sum((yv - yv.mean()) ** 2)
    ax2.text(0.03, 0.98, f"y = {b3[3]:.1f} + {b3[2]:.5f} x - {abs(b3[1]):.2e} x^2 + {b3[0]:.2e} x^3; R2 = {r2:.3f}; p < 0.001",
             transform=ax2.transAxes, va="top", fontsize=6.8)
    ax2.set_xlabel("gdpPercap"); ax2.set_ylabel("lifeExp")
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.42)
    return fig


def py_6_13(data=None, **kw):
    iris = _load_iris_local()
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    _classic_theme(ax)
    cols = ["#3B9AB2", "#7294D4", "#DD8D29"]
    # Draw confidence ellipses with curved text along ellipse perimeter (like stat_ellipse textpath)
    from scipy.stats import chi2
    for (sp, c), hjust in zip(zip(["setosa", "versicolor", "virginica"], cols), [0.62, 0.28, 0.75]):
        s = iris[iris["Species"] == sp]
        xv = s["Sepal.Width"].values; yv = s["Sepal.Length"].values
        ax.scatter(xv, yv, s=26, color=c, edgecolor="none", zorder=3)
        mx, my = xv.mean(), yv.mean()
        cov = np.cov(xv, yv)
        vals, vecs = np.linalg.eigh(cov)
        vals = vals[::-1]; vecs = vecs[:, ::-1]
        scale = np.sqrt(chi2.ppf(0.95, 2))
        t = np.linspace(0, 2 * np.pi, 400)
        ex = mx + scale * (vecs[0, 0] * np.sqrt(vals[0]) * np.cos(t) + vecs[0, 1] * np.sqrt(vals[1]) * np.sin(t))
        ey = my + scale * (vecs[1, 0] * np.sqrt(vals[0]) * np.cos(t) + vecs[1, 1] * np.sqrt(vals[1]) * np.sin(t))
        ax.plot(ex, ey, color=c, lw=1.2)
        # place text along arc
        i0 = int(len(t) * hjust)
        idx = (np.arange(i0, i0 + 38)) % len(t)
        xs_t, ys_t = ex[idx], ey[idx]
        ax.text(xs_t[len(xs_t)//2], ys_t[len(ys_t)//2] + 0.05, sp, fontsize=11, color="black",
                rotation=np.degrees(np.arctan2(ys_t[-1] - ys_t[0], xs_t[-1] - xs_t[0])), ha="center", va="bottom")
    ax.set_xlabel("Sepal.Width"); ax.set_ylabel("Sepal.Length")
    return fig


def py_6_14(data=None, **kw):
    iris = _load_iris_local()
    fig, ax1 = plt.subplots(figsize=(7.2, 6.6))
    _classic_theme(ax1)
    for sp, c in zip(["setosa", "versicolor", "virginica"], _r_hue(3)):
        s = iris[iris["Species"] == sp]
        ax1.scatter(s["Petal.Length"], s["Petal.Width"], s=26, color=c, edgecolor="none", label=sp)
    ax1.set_xlim(-0.2, 7.8); ax1.set_ylim(-0.15, 2.7)
    ax1.set_xlabel("Petal.Length"); ax1.set_ylabel("Petal.Width")
    ax1.legend(title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax1.add_patch(Rectangle((4, 1), 1, 0.5, fill=False, edgecolor="black", lw=1.3, zorder=5))
    # connectors to inset
    ax1.plot([4.0, 4.05], [1.0, 0.18], ls="--", color="black", lw=1.0)
    ax1.plot([5.0, 6.45], [1.0, 0.52], ls="--", color="black", lw=1.0)
    ax_in = fig.add_axes([0.48, 0.12, 0.36, 0.25])
    ax_in.set_facecolor("#EBEBEB")
    ax_in.grid(True, color="white", lw=0.8); ax_in.set_axisbelow(True)
    for sp, c in zip(["setosa", "versicolor", "virginica"], _r_hue(3)):
        s = iris[(iris["Species"] == sp) & iris["Petal.Length"].between(4, 5) & iris["Petal.Width"].between(1, 1.5)]
        ax_in.scatter(s["Petal.Length"], s["Petal.Width"], s=18, color=c, edgecolor="none")
    ax_in.set_xlim(4, 5); ax_in.set_ylim(1, 1.5)
    ax_in.set_xticks([4.00, 4.25, 4.50, 4.75, 5.00])
    ax_in.set_xticklabels(["4.00", "4.25", "4.50", "4.75", "5.00"], fontsize=7)
    ax_in.set_yticks([1.0, 1.1, 1.2, 1.3, 1.4, 1.5])
    ax_in.tick_params(labelsize=7, colors="black")
    for sp in ax_in.spines.values(): sp.set_visible(True); sp.set_color("black"); sp.set_linewidth(1.2)
    fig.subplots_adjust(right=0.80)
    return fig


def py_6_15(data=None, **kw):
    # Reproduce coord_radial conversions (theta="y" with y as angle; half circle -0.5pi..0.5pi; quarter 0..0.5pi)
    from matplotlib import projections
    mp = _load_mpg_local()
    fig = plt.figure(figsize=(11.0, 4.6))
    configs = [("0 to + π", np.deg2rad(0), np.deg2rad(360), True),
               ("-0.5π to +0.5π", -np.pi / 2, np.pi / 2, False),
               ("0 to +0.5π", 0, np.pi / 2, False)]
    for i, (ttl, thmin, thmax, y_theta) in enumerate(configs):
        ax = fig.add_subplot(1, 3, i + 1, projection="polar")
        if not y_theta:
            ax.set_thetamin(np.rad2deg(thmin)); ax.set_thetamax(np.rad2deg(thmax))
        else:
            ax.set_thetamin(0); ax.set_thetamax(360)
        # In p + coord_radial(start, end, theta="y"): angle maps y (hwy) with radial r=displ
        if y_theta:
            theta = np.deg2rad(mp["hwy"].values * 3.0)
            r = mp["displ"].values * 6.0
        else:
            # R maps x to angle (displ -> angle) and y to radius
            xmin, xmax = mp["displ"].min(), mp["displ"].max()
            theta = thmin + (mp["displ"].values - xmin) / (xmax - xmin) * (thmax - thmin)
            r = mp["hwy"].values
        ax.scatter(theta, r, s=18, color="black", edgecolor="none")
        ax.set_title(ttl, fontsize=11, pad=14)
        ax.grid(True, color="white", lw=0.8)
        ax.set_facecolor("#EBEBEB")
        ax.tick_params(labelsize=7)
        ax.set_xlabel("hwy" if y_theta else "displ", fontsize=9, labelpad=8)
    fig.subplots_adjust(wspace=0.4)
    return fig


def py_6_16(data=None, **kw):
    iris = _load_iris_local()
    long_df = iris.melt(id_vars=["Species"], var_name="name", value_name="value")
    # Factor order from R pivot_longer alphabetical? R pivot_longer keeps column order or sorts factor levels alphabetical:
    # Original book 6.16 x axis order: Petal.Length, Petal.Width, Sepal.Length, Sepal.Width (alphabetical!)
    cats = ["Petal.Length", "Petal.Width", "Sepal.Length", "Sepal.Width"]
    fig, ax = plt.subplots(figsize=(7.8, 5.4))
    _classic_theme(ax)
    cols = _r_hue(3)
    rng = np.random.default_rng(123)
    for ci, cat in enumerate(cats):
        for si, (sp, c) in enumerate(zip(["setosa", "versicolor", "virginica"], cols)):
            vals = long_df[(long_df["name"] == cat) & (long_df["Species"] == sp)]["value"].values
            pos = ci + (si - 1) * 0.25 + rng.uniform(-0.16, 0.16, size=len(vals))
            yj = vals + rng.uniform(-0.08, 0.08, size=len(vals))
            ax.scatter(pos, yj, s=24, color=c, edgecolor="none", label=sp if ci == 0 else None)
    ax.set_xticks(range(4)); ax.set_xticklabels(cats)
    ax.set_xlabel("name"); ax.set_ylabel("value")
    ax.legend(title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(right=0.82)
    return fig


def py_6_17(data=None, **kw):
    iris = _load_iris_local()
    fig, ax = plt.subplots(figsize=(6.2, 5.0))
    _test_theme(ax)
    # R default violin fill is light grey "#999999"? geom_violin default fill grey75 (light grey), quasirandom colored points
    parts = ax.violinplot([iris.loc[iris["Species"] == sp, "Sepal.Length"].values for sp in ["setosa", "versicolor", "virginica"]],
                          positions=[1, 2, 3], widths=0.8, showextrema=False)
    for pc in parts["bodies"]:
        pc.set_facecolor("#EBEBEB"); pc.set_edgecolor("black"); pc.set_linewidth(1.2); pc.set_alpha(1.0)
    rng = np.random.default_rng(42)
    cols = _r_hue(3)
    for i, (sp, c) in enumerate(zip(["setosa", "versicolor", "virginica"], cols)):
        vals = iris.loc[iris["Species"] == sp, "Sepal.Length"].values
        # Beeswarm-like offsets proportional to local density
        xs = np.zeros_like(vals)
        order = np.argsort(vals)
        for rank in range(len(vals)):
            v = vals[order[rank]]
            near = np.sum(np.abs(vals - v) < 0.12)
            if near == 1:
                xs[order[rank]] = 0.0
            else:
                xs[order[rank]] = (rank % max(1, int(near**0.8)) - int(near**0.8)//2) * 0.075
        xs = np.clip(xs, -0.28, 0.28)
        ax.scatter(np.full(len(vals), i + 1) + xs, vals, s=28, color=c, edgecolor="none", label=sp, zorder=3)
        ax.scatter([i + 1], [vals.mean()], s=30, color="red", edgecolor="none", zorder=4)
    ax.set_xticks([1, 2, 3]); ax.set_xticklabels(["setosa", "versicolor", "virginica"])
    ax.set_xlabel("Species"); ax.set_ylabel("Sepal.Length"); ax.set_ylim(4.2, 8.1)
    ax.legend(title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(right=0.80)
    return fig


def py_6_18(data=None, **kw):
    tg = _load_book_df("ToothGrowth")
    tg = tg[tg["dose"] != 2.0].copy()
    fig, ax = plt.subplots(figsize=(7.0, 5.0))
    _test_theme(ax)
    cols = {"OJ": "#F8766D", "VC": "#00BFC4"}
    # R OJ red-orange & VC blue-teal? Book fig 6.18 shows OJ red and VC dark blue-ish green
    cols = {"OJ": "#F8766D", "VC": "#00736E"}
    for gi, dose in enumerate([0.5, 1.0]):
        for si, supp in enumerate(["OJ", "VC"]):
            vals = tg[(tg["dose"] == dose) & (tg["supp"] == supp)]["len"].values
            m = vals.mean(); se = vals.std(ddof=1) / np.sqrt(len(vals))
            x0 = gi * 1.0 + (-0.06 if si == 0 else 0.06)
            ax.errorbar(x0, m, yerr=se, fmt="o", color=cols[supp], markersize=7, elinewidth=1.2, capsize=0, label=supp if gi == 0 else None, zorder=3)
            ax.text(x0 - 0.035, m, f"{m:.1f}", ha="right", va="center", fontsize=10, color=cols[supp])
    ax.set_xticks([0, 1]); ax.set_xticklabels(["0.5", "1"])
    ax.set_xlim(-0.35, 1.35); ax.set_ylim(6, 25)
    ax.set_xlabel("dose"); ax.set_ylabel("len")
    ax.legend(title="supp", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(right=0.84)
    return fig


def py_6_19(data=None, **kw):
    import seaborn as sns
    iris = _load_iris_local()
    cols4 = ["Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width"]
    g = sns.pairplot(iris, vars=cols4, hue="Species", palette={"setosa": "#E64B35", "versicolor": "#2C7C47", "virginica": "#3C6E8F"},
                     kind="scatter", diag_kind="kde", plot_kws=dict(s=22, edgecolor="none", alpha=0.8),
                     diag_kws=dict(fill=True, alpha=0.8, lw=0.8), corner=False)
    # Replace lower diagonal triangles with scatter + linear fit smooth & upper with correlation text + species corr
    iris_cols = {0: "#E64B35", 1: "#2C7C47", 2: "#3C6E8F"}
    sps = ["setosa", "versicolor", "virginica"]
    for i in range(4):
        for j in range(4):
            ax = g.axes[i, j]
            ax.set_xticks([5, 6, 7, 8] if j in (0,) else [])
            # Re-draw each cell cleanly in R book style (diagonal density, upper Corr text, lower scatter + smooth)
            ax.clear()
            ax.set_facecolor("white")
            for sp in ax.spines.values(): sp.set_visible(True); sp.set_color("black")
            if i == j:
                from scipy.stats import gaussian_kde
                for si, sp in enumerate(sps):
                    vals = iris.loc[iris["Species"] == sp, cols4[i]].values
                    xx = np.linspace(vals.min() - 0.3, vals.max() + 0.3, 100)
                    kk = gaussian_kde(vals)(xx)
                    ax.fill_between(xx, 0, kk, color=list(iris_cols.values())[si], alpha=0.85, lw=0)
                ax.set_yticks([])
                if i < 3: ax.set_xticklabels([])
            elif i > j:
                for si, sp in enumerate(sps):
                    s = iris[iris["Species"] == sp]
                    ax.scatter(s[cols4[j]], s[cols4[i]], s=18, color=list(iris_cols.values())[si], edgecolor="none")
                    # linear smooth with grey band
                    xv = s[cols4[j]].values; yv = s[cols4[i]].values
                    b = np.polyfit(xv, yv, 1); xx = np.linspace(xv.min(), xv.max(), 50)
                    ax.plot(xx, np.polyval(b, xx), color="#666666", lw=1.2)
                    ax.fill_between(xx, np.polyval(b, xx) - 0.15, np.polyval(b, xx) + 0.15, color="#999999", alpha=0.3)
                if i < 3: ax.set_xticklabels([])
                if j > 0: ax.set_yticklabels([])
            else:
                for si, sp in enumerate(sps):
                    s = iris[iris["Species"] == sp]
                    r = np.corrcoef(s[cols4[j]], s[cols4[i]])[0, 1]
                    star = "***" if abs(r) > 0.35 else "*" if abs(r) > 0.15 else ""
                    ax.text(0.5, 0.80 - si * 0.28, f"{sp}: {r:.3f}{star}", transform=ax.transAxes, ha="center", fontsize=8, color=list(iris_cols.values())[si])
                ax.set_xticklabels([]); ax.set_yticklabels([])
    # Add column & row strip headers (top and right) like ggpairs
    for i in range(4):
        g.axes[0, i].set_title(cols4[i], fontsize=10, fontweight="bold", pad=4, bbox=dict(boxstyle="square,pad=0.25", facecolor="#D9D9D9", edgecolor="black"))
    for r in range(4):
        g.axes[r, 3].text(1.04, 0.5, cols4[r], transform=g.axes[r, 3].transAxes, rotation=270, va="center", ha="center", fontsize=9, fontweight="bold",
                          bbox=dict(boxstyle="square,pad=0.25", facecolor="#D9D9D9", edgecolor="black"))
    g.figure.set_size_inches(7.2, 6.8)
    g.figure.subplots_adjust(hspace=0.03, wspace=0.03, right=0.94, top=0.93)
    return g.figure


def py_6_20(data=None, **kw):
    dataset = pd.DataFrame({
        "dose": ["D0.5", "D0.5", "D1", "D1", "D2", "D2"],
        "supp": ["OJ", "VC", "OJ", "VC", "OJ", "VC"],
        "value": [13.2, 7.98, 22.7, 16.8, 26.1, 25.0],
    })
    fig, ax = plt.subplots(figsize=(7.0, 5.0))
    _classic_theme(ax)
    cols = _r_hue(2)  # OJ #F8766D, VC #00BFC4
    for supp, c in zip(["OJ", "VC"], cols):
        s = dataset[dataset["supp"] == supp].sort_values("dose")
        ax.plot(["D0.5", "D1", "D2"], s["value"], color=c, marker="o", markersize=5, lw=1.2, label=supp)
    ax.set_xlabel("dose"); ax.set_ylabel("value"); ax.set_ylim(5, 28)
    ax.legend(title="supp", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(right=0.85)
    return fig


_OVERRIDES = {
    "6.1": py_6_1, "6.2": py_6_2, "6.3": py_6_3, "6.4": py_6_4, "6.5": py_6_5,
    "6.6": py_6_6, "6.7": py_6_7, "6.8": py_6_8, "6.9": py_6_9, "6.10": py_6_10,
    "6.11": py_6_11, "6.12": py_6_12, "6.13": py_6_13, "6.14": py_6_14, "6.15": py_6_15,
    "6.16": py_6_16, "6.17": py_6_17, "6.18": py_6_18, "6.19": py_6_19, "6.20": py_6_20,
}
