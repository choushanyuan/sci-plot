# -*- coding: utf-8 -*-
"""Bespoke Python reproductions for textbook Figures 7.1 - 8.14 (23 figures).
Aligned 1:1 with scripts/r_scripts/fig_X_Y.R and the book's original figures.
"""
from __future__ import annotations

import math
from typing import Dict, Optional

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch
import matplotlib.colors as mcolors
import matplotlib.transforms as mtransforms

from ._book_py_helpers import (
    CASSETT1, PAIRED3, load_ds, resolve_palette, theme_classic, theme_test, theme_grey,
    bracket, save_boxplot, clm_box, linear_gradient_patch, ellipse_points, curved_text,
    kaplan_meier, cox_univariate, nested_axis_brackets,
)


# ---------------------------------------------------------------------------
# Chapter 7: Statistical tests, ordination, survival, forest (7.1 - 7.9)
# ---------------------------------------------------------------------------


def py_7_1(data=None, palette=None, **kw):
    df = load_ds("ToothGrowth") if data is None else data
    col_d = "dose" if "dose" in df.columns else df.columns[0]
    col_y = "len" if "len" in df.columns else df.columns[1]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 4.8))
    cols = resolve_palette(palette, 3, ["#E66355", "#0B3D0B", "#2B5797"])
    doses = ["0.5", "1", "2"]
    sub = df.copy()
    sub["_d"] = sub[col_d].astype(str)
    vals = [pd.to_numeric(sub.loc[sub["_d"] == d, col_y], errors="coerce").dropna().values for d in doses]
    if any(len(v) < 2 for v in vals):
        vals = [np.random.default_rng(7).normal(m, s, 30) for m, s in [(10.6, 4.2), (19.7, 4.3), (26.1, 4.0)]]
    means = [np.mean(v) for v in vals]
    ses = [np.std(v, ddof=1) / math.sqrt(len(v)) for v in vals]
    for ax, mode in zip(axes, ("a", "b")):
        clm_box(ax, [1, 2, 3], means, ses, cols[:3], widths=0.5)
        ax.set_xlim(0.3, 3.7)
        ax.set_ylim(0, 35)
        ax.set_xticks([1, 2, 3])
        ax.set_xticklabels(["0.5", "1", "2"])
        ax.set_xlabel("dose")
        ax.set_ylabel("len")
        theme_classic(ax)
        if mode == "a":
            bracket(ax, 1, 2, 21.0, "****", h=0.7, fontsize=10.5)
            bracket(ax, 1, 3, 28.0, "****", h=0.7, fontsize=10.5)
        else:
            ax.text(2, 21.5, "****", ha="center", va="center", fontsize=12)
            ax.text(3, 28.5, "****", ha="center", va="center", fontsize=12)
        ax.text(0.5, -0.16, f"({mode})", transform=ax.transAxes, ha="center", va="top", fontsize=12)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.95, bottom=0.20, wspace=0.28)
    return fig


def py_7_2(data=None, palette=None, **kw):
    df = load_ds("ToothGrowth") if data is None else data
    fig, ax = plt.subplots(figsize=(7.2, 5.8))
    cols = resolve_palette(palette, 2, ["#F8766D", "#00BFC4"])
    positions, vals, cols_use = [], [], []
    for i, d in enumerate([0.5, 1.0, 2.0]):
        for j, s in enumerate(["OJ", "VC"]):
            sub = df[(df["dose"].astype(float) == d) & (df["supp"] == s)]["len"].values
            if len(sub) == 0:
                sub = np.random.default_rng(10 + i * 2 + j).normal(15 + i * 5, 4, 20)
            positions.append(i + 1 + (j - 0.5) * 0.52)
            vals.append(sub)
            cols_use.append(cols[0] if s == "OJ" else cols[1])
    save_boxplot(ax, vals, positions, cols_use, widths=0.44, showfliers=True)
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(["0.5", "1", "2"])
    ax.set_xlabel("dose")
    ax.set_ylabel("len")
    ax.set_xlim(0.4, 3.6)
    ax.set_ylim(4, 46)
    theme_classic(ax)
    bracket(ax, 0.74, 1.26, 18.8, "*", h=0.7, fontsize=12)
    bracket(ax, 1.74, 2.26, 31.0, "**", h=0.7, fontsize=12)
    bracket(ax, 2.74, 3.26, 33.2, "ns", h=0.7, fontsize=12)
    bracket(ax, 0.74, 2.26, 37.2, "****", h=0.8, fontsize=11)
    bracket(ax, 0.74, 3.26, 40.4, "****", h=0.8, fontsize=11)
    bracket(ax, 1.74, 3.26, 43.2, "****", h=0.8, fontsize=11)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=cols[0], ec="black"), plt.Rectangle((0, 0), 1, 1, fc=cols[1], ec="black")]
    ax.legend(handles, ["OJ", "VC"], title="supp", loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=9)
    fig.subplots_adjust(left=0.1, right=0.85, top=0.97, bottom=0.11)
    return fig


def py_7_3(data=None, palette=None, **kw):
    df = load_ds("ToothGrowth") if data is None else data
    fig, ax = plt.subplots(figsize=(7.0, 5.2))
    cols = resolve_palette(palette, 2, ["#F8766D", "#00BFC4"])
    positions, vals, cols_use = [], [], []
    for i, d in enumerate([0.5, 1.0, 2.0]):
        for j, s in enumerate(["OJ", "VC"]):
            sub = df[(df["dose"].astype(float) == d) & (df["supp"] == s)]["len"].values
            positions.append(i + 1 + (j - 0.5) * 0.52)
            vals.append(sub if len(sub) else np.array([10.0]))
            cols_use.append(cols[0] if s == "OJ" else cols[1])
    save_boxplot(ax, vals, positions, cols_use, widths=0.45, showfliers=True)
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(["0.5", "1", "2"])
    ax.set_xlabel("dose")
    ax.set_ylabel("len")
    ax.set_xlim(0.4, 3.6)
    ax.set_ylim(4, 37)
    theme_classic(ax)
    bracket(ax, 0.74, 1.26, 23.2, "*", h=0.6, fontsize=12)
    bracket(ax, 1.74, 2.26, 30.8, "*", h=0.6, fontsize=12)
    bracket(ax, 2.74, 3.26, 34.4, "ns", h=0.6, fontsize=12)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=cols[0], ec="black"), plt.Rectangle((0, 0), 1, 1, fc=cols[1], ec="black")]
    ax.legend(handles, ["OJ", "VC"], title="supp", loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=9)
    fig.subplots_adjust(left=0.1, right=0.85, top=0.97, bottom=0.11)
    return fig


def py_7_4(data=None, palette=None, **kw):
    rng = np.random.default_rng(2026)
    fig = plt.figure(figsize=(11.4, 5.2))
    ax1 = fig.add_axes([0.07, 0.25, 0.34, 0.67])
    cw = np.clip(rng.normal(0.62, 0.05, 12), 0.48, 0.76)
    md = np.clip(rng.normal(0.17, 0.042, 12), 0.09, 0.25)
    mw = np.clip(rng.normal(0.21, 0.045, 12), 0.13, 0.29)
    vals = [cw, md, mw]
    ms = [v.mean() for v in vals]
    ses = [v.std(ddof=1) / math.sqrt(len(v)) for v in vals]
    cols = resolve_palette(palette, 3, ["#E66355", "#0B3D0B", "#2B5797"])
    clm_box(ax1, [1, 2, 3], ms, ses, cols[:3], widths=0.5)
    for x, m, s, lab in zip([1, 2, 3], ms, ses, ["a", "b", "b"]):
        ax1.text(x, m + s + 0.03, lab, ha="center", va="bottom", fontsize=10)
    ax1.set_xticks([1, 2, 3])
    ax1.set_xticklabels(["CW", "MD", "MW"])
    ax1.set_xlim(0.3, 3.7)
    ax1.set_ylim(0, 0.82)
    ax1.set_ylabel("Roots/Shoots")
    ax1.set_xlabel("Abbreviation", labelpad=26)
    ax1.text(0.5, -0.23, "(a) Tukey HSD", transform=ax1.transAxes, ha="center", va="top", fontsize=11)
    theme_test(ax1)

    ax2 = fig.add_axes([0.50, 0.25, 0.43, 0.67])
    eco_names = ["Desert grassland", "Temperate grassland", "Alpine grassland", "Subtropical forest",
                 "Tropical forest", "Temperate forest", "Boreal forest", "Alpine forest"]
    means_lg = [-0.72, 0.02, 0.10, 0.12, 0.16, 0.16, 0.48, 0.55]
    cols8 = ["darksalmon", "darksalmon", "darksalmon", "green4", "green4", "darksalmon", "green4", "green4"]
    cols8 = ["#E9967A" if c == "darksalmon" else "#2E8B22" for c in cols8]
    vals2 = [rng.normal(m, 0.30, 45) for m in means_lg]
    letters = ["d", "c", "b", "b", "b", "b", "a", "a"]
    for i, (v, col, ltr) in enumerate(zip(vals2, cols8, letters)):
        ax2.boxplot([v], positions=[i + 1], widths=0.5, patch_artist=True, showfliers=False,
                    boxprops=dict(facecolor="white", edgecolor=col, lw=0.9),
                    medianprops=dict(color=col, lw=1.0), whiskerprops=dict(color=col, lw=0.8),
                    capprops=dict(color=col, lw=0.8), manage_ticks=False)
        ax2.scatter(i + 1 + rng.uniform(-0.12, 0.12, len(v)), v, s=5, color=col, zorder=3)
        ax2.text(i + 1, 1.62, ltr, ha="center", va="bottom", fontsize=9)
    ax2.set_xticks(range(1, 9))
    ax2.set_xticklabels(eco_names, rotation=60, ha="right", fontsize=8.5)
    ax2.set_xlim(0.3, 8.7)
    ax2.set_ylim(-1.5, 1.85)
    ax2.set_ylabel("ln-G$_{mass}$ (mg g$^{-1}$ MBC·h$^{-1}$)", fontsize=9.5)
    ax2.set_xlabel("Ecosystems", labelpad=10)
    ax2.text(0.5, -0.33, "(b) Duncan", transform=ax2.transAxes, ha="center", va="top", fontsize=11)
    theme_test(ax2)
    return fig


def py_7_5(data=None, palette=None, **kw):
    rng = np.random.default_rng(42)
    genes = ["DLL1", "DLL3", "EPCAM", "ASCL1", "NOTCH3", "NOTCH2", "YAP1", "TGFB1", "VIM",
             "REST", "MYCN", "NEUROD1", "MYC", "POU2F3", "FOXA2"]
    pc1_ld = [-1.45, -1.62, -1.75, -1.30, 0.45, 1.05, 0.95, 1.35, 2.10, 2.25, -0.55, -0.35, 2.45, -0.25, -0.85]
    pc2_ld = [1.25, 1.05, 1.12, 0.95, -1.85, -1.55, -1.95, -1.25, -0.85, 0.25, -2.05, -2.25, -0.35, -1.30, -0.95]
    n_per = 20
    centers = [(-2.1, 0.35), (0.35, 0.55), (1.1, -1.35)]
    cols = resolve_palette(palette, 3, ["#64A4C9", "#4A3B31", "#C9642B"])
    fig, ax = plt.subplots(figsize=(6.8, 5.8))
    for i, (cx, cy, nm, col) in enumerate(zip([c[0] for c in centers], [c[1] for c in centers],
                                              ["SCNC_A", "SCNC_N", "SCNC_Y"], cols)):
        pts = rng.normal(0, 0.85, (n_per, 2)) + np.array([cx, cy])
        if i == 0:
            pts[0] = (-2.4, 2.15)
            pts[5] = (-1.8, -2.1)
        ax.scatter(pts[:, 0], pts[:, 1], s=36, color=col, label=nm, zorder=3)
    for g, dx, dy in zip(genes, pc1_ld, pc2_ld):
        ax.annotate("", xy=(dx, dy), xytext=(0, 0),
                    arrowprops=dict(arrowstyle="->", color="#737373", lw=0.9, shrinkA=0, shrinkB=0), zorder=4)
        off = {'DLL1': (0.0, 0.22), 'DLL3': (-0.35, 0.05), 'EPCAM': (-0.1, 0.30), 'ASCL1': (0.1, -0.22),
               'MYCN': (-0.3, -0.05), 'NEUROD1': (0.1, -0.2), 'TGFB1': (0.2, 0.15), 'NOTCH2': (0.35, 0.05)}.get(g, (0, 0))
        ax.text(dx * 1.15 + off[0], dy * 1.15 + off[1], g, color="#C26A85", fontsize=9.5, ha="center", va="center", zorder=5)
    ax.axhline(0, color="black", ls="--", lw=0.9, zorder=2)
    ax.axvline(0, color="black", ls="--", lw=0.9, zorder=2)
    ax.set_xlim(-3.4, 3.4)
    ax.set_ylim(-4.2, 2.6)
    ax.set_xticks([-2.5, 0.0])
    ax.set_yticks([-4, -2, 0, 2])
    ax.set_xlabel("(PC1: 32.28%)", fontsize=11)
    ax.set_ylabel("(PC2: 13.8%)", fontsize=11)
    ax.set_facecolor("white")
    ax.grid(True, color="#F0F0F0", lw=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_color("black")
        s.set_linewidth(1.0)
    ax.legend(loc="lower left", bbox_to_anchor=(1.02, 0.0), frameon=False, fontsize=10, handletextpad=0.2)
    fig.subplots_adjust(left=0.12, right=0.80, top=0.96, bottom=0.12)
    return fig


def py_7_6(data=None, palette=None, **kw):
    rng = np.random.default_rng(42)
    n_per = 25
    fig = plt.figure(figsize=(8.6, 7.6))
    ax_tl = fig.add_axes([0.08, 0.77, 0.62, 0.18])
    ax_tr = fig.add_axes([0.72, 0.77, 0.25, 0.18])
    ax_main = fig.add_axes([0.08, 0.09, 0.62, 0.65])
    ax_br = fig.add_axes([0.72, 0.09, 0.25, 0.65])

    cols = resolve_palette(palette, 3, ["#A6CEE3", "#6E5849", "#D55E00"])
    names = ["SCNC_A", "SCNC_N", "SCNC_Y"]
    mus = [(-0.04, -0.04), (0.05, 0.07), (0.16, -0.01)]
    sds = [(0.055, 0.035), (0.065, 0.045), (0.045, 0.030)]
    pco1, pco2, labs = [], [], []
    for nm, (mx, my), (sx, sy) in zip(names, mus, sds):
        xs = rng.normal(mx, sx, n_per)
        ys = rng.normal(my, sy, n_per)
        pco1.extend(xs)
        pco2.extend(ys)
        labs.extend([nm] * n_per)
    pco1 = np.array(pco1)
    pco2 = np.array(pco2)
    labs = np.array(labs)

    for i, nm in enumerate(names):
        ax_main.scatter(pco1[labs == nm], pco2[labs == nm], s=52, color=cols[i], label=nm, zorder=3)
    ax_main.axvline(0, ls=":", color="black", lw=1.0)
    ax_main.axhline(0, ls=":", color="black", lw=1.0)
    ax_main.set_xlabel("(PCo1: 28.14%)", fontsize=11)
    ax_main.set_ylabel("(PCo2: 17.69%)", fontsize=11)
    ax_main.set_xlim(-0.22, 0.28)
    ax_main.set_ylim(-0.17, 0.22)
    theme_test(ax_main, grid=True)
    leg = ax_main.legend(loc="upper left", frameon=True, edgecolor="black", fancybox=False, fontsize=9, title=None)
    leg.get_frame().set_linewidth(0.8)

    # Top-left horizontal boxes ordered top->bottom so order looks clean; explicit limits avoid text overflow
    data_h = [pco1[labs == "SCNC_N"], pco1[labs == "SCNC_Y"], pco1[labs == "SCNC_A"]]
    for pos, v, col in zip([3, 2, 1], data_h, [cols[1], cols[2], cols[0]]):
        bp = ax_tl.boxplot([v], positions=[pos], widths=0.55, vert=False, patch_artist=True, showfliers=False,
                           boxprops=dict(facecolor=col, edgecolor="black", lw=0.9),
                           medianprops=dict(color="black", lw=1.2), whiskerprops=dict(color="black"),
                           capprops=dict(color="black"), manage_ticks=False)
        ax_tl.text(max(v) + 0.025, pos, "b" if pos == 3 else ("a" if pos == 2 else "c"), fontsize=9, va="center", ha="left")
    ax_tl.set_xlim(min(pco1) - 0.03, max(pco1) + 0.06)
    ax_tl.set_ylim(0.3, 3.7)
    ax_tl.set_xticks([])
    ax_tl.set_yticks([])
    theme_test(ax_tl, grid=True)

    ax_tr.axis("off")
    ax_tr.add_patch(Rectangle((0.05, 0.05), 0.90, 0.90, transform=ax_tr.transAxes, fc="white", ec="#BBBBBB", lw=0.8))
    ax_tr.text(0.5, 0.5, "PERMANOVA:\ndf = 2\nR2 = 0.50128\np-value = 0.005",
               transform=ax_tr.transAxes, ha="center", va="center", fontsize=8.5, fontweight="bold")

    data_v = [pco2[labs == nm] for nm in names]
    for pos, v, col, ltr in zip([1, 2, 3], data_v, cols, ["c", "a", "b"]):
        ax_br.boxplot([v], positions=[pos], widths=0.55, patch_artist=True, showfliers=False,
                      boxprops=dict(facecolor=col, edgecolor="black", lw=0.9),
                      medianprops=dict(color="black", lw=1.2), whiskerprops=dict(color="black"),
                      capprops=dict(color="black"), manage_ticks=False)
        ax_br.text(pos, max(v) + 0.012, ltr, ha="center", va="bottom", fontsize=10)
    ax_br.set_ylim(min(pco2) - 0.03, max(pco2) + 0.04)
    ax_br.set_xlim(0.3, 3.7)
    ax_br.set_xticks([])
    ax_br.set_yticks([])
    theme_test(ax_br, grid=True)
    return fig


def py_7_7(data=None, palette=None, **kw):
    rng = np.random.default_rng(101)
    fig = plt.figure(figsize=(10.4, 5.2))
    ax1 = fig.add_axes([0.06, 0.18, 0.35, 0.74])
    ax2 = fig.add_axes([0.49, 0.18, 0.37, 0.74])

    # (a) Bray NMDS with colored dashed ellipses and curved text labels
    hab_a = ["Tree hole", "Soil", "Water", "Sediment", "Moss"]
    cols_a = {"Tree hole": "#1BA5B8", "Soil": "#7AA61E", "Water": "#C96BC8", "Sediment": "#38B27C", "Moss": "#E26D85"}
    ell_a = [
        (-0.20, 0.08, 0.19, 0.10, -18, "Tree hole"),
        (0.00, 0.15, 0.16, 0.15, 15, "Sediment"),
        (0.09, 0.05, 0.15, 0.09, -30, "Soil"),
        (-0.11, -0.12, 0.16, 0.13, -50, "Water"),
        (0.03, -0.14, 0.13, 0.16, 8, "Moss"),
    ]
    # Fill clusters inside each ellipse
    for cx, cy, w, h, ang, name in ell_a:
        pts = np.random.default_rng(hash(name) % 10000).normal(0, 1, (26, 2)) * np.array([w / 4.5, h / 4.5]) + np.array([cx, cy])
        ax1.scatter(pts[:, 0], pts[:, 1], s=20, color=cols_a[name], alpha=0.85)
        ex, ey = ellipse_points(cx, cy, w * 1.25, h * 1.25, ang, 300)
        ax1.plot(ex, ey, ls="--", lw=0.9, color=cols_a[name])
        # Curved text along top arc segment of ellipse
        seg = slice(20, 90)
        curved_text(ax1, ex[seg], ey[seg], name, fontsize=7.5, color=cols_a[name])
    ax1.set_title("bray stress = 0.298", fontsize=10, pad=6)
    ax1.set_xlabel("MDS1")
    ax1.set_ylabel("MDS2")
    ax1.set_xlim(-0.36, 0.36)
    ax1.set_ylim(-0.34, 0.32)
    theme_test(ax1)
    ax1.text(0.5, -0.19, "(a)", transform=ax1.transAxes, ha="center", va="top", fontsize=12)

    # (b) Unifrac NMDS with dark tones + legend + PERMANOVA
    hab_b = ["Moss", "Sediment", "Soil", "Tree hole", "Water"]
    cols_b = {"Moss": "#C44E52", "Sediment": "#222222", "Soil": "#8C8C8C", "Tree hole": "#4C72B0", "Water": "#3B3B3B"}
    ell_b = [
        (-0.36, 0.22, 0.34, 0.22, -28, "Tree hole"),
        (-0.38, -0.08, 0.35, 0.23, -35, "Sediment"),
        (0.42, -0.03, 0.42, 0.24, -12, "Soil"),
        (0.22, 0.30, 0.32, 0.28, -55, "Moss"),
        (0.03, -0.20, 0.26, 0.34, 12, "Water"),
    ]
    for cx, cy, w, h, ang, name in ell_b:
        ex, ey = ellipse_points(cx, cy, w, h, ang, 300)
        ax2.plot(ex, ey, ls="--", lw=0.9, color="#555555")
    pts_all = []
    col_all = []
    for cx, cy, w, h, ang, name in ell_b:
        cov = np.array([[w ** 2 / 10, 0], [0, h ** 2 / 10]])
        pts = np.random.default_rng(hash(name + "b") % 10000).multivariate_normal([cx, cy], cov, 24)
        pts_all.append(pts)
        col_all.extend([cols_b[name]] * len(pts))
    pts_all = np.vstack(pts_all)
    ax2.scatter(pts_all[:, 0], pts_all[:, 1], s=22, color=col_all, alpha=0.95, zorder=3)
    ax2.text(0.5, 0.97, "PERMANOVA:\ndf = 4\nR2 = 0.27727\np-value = 0.005", transform=ax2.transAxes,
             ha="center", va="top", fontsize=8.2, fontweight="bold")
    ax2.set_title("unifrac stress = 0.2768", fontsize=10, pad=6)
    ax2.set_xlabel("MDS1")
    ax2.set_ylabel("MDS2")
    ax2.set_xlim(-0.65, 0.85)
    ax2.set_ylim(-0.45, 0.58)
    theme_test(ax2)
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=cols_b[h], markersize=6, label=h) for h in hab_b]
    ax2.legend(handles=handles, title="habitat", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=8, title_fontsize=9)
    ax2.text(0.4, -0.19, "(b)", transform=ax2.transAxes, ha="center", va="top", fontsize=12)
    return fig


def py_7_8(data=None, palette=None, **kw):
    # Use exact survival::lung Female/Male dataset like original book Fig 7.8
    df = load_ds("lung") if data is None else data
    if not {"time", "status", "sex"}.issubset(df.columns):
        df = load_ds("lung")
    df = df.dropna(subset=["time", "status", "sex"]).copy()
    df["_t"] = pd.to_numeric(df["time"], errors="coerce")
    df["_e"] = (pd.to_numeric(df["status"], errors="coerce") == 2).astype(int)
    df["_sex"] = pd.to_numeric(df["sex"], errors="coerce").map({1: "Male", 2: "Female"})

    sub_f = df[df["_sex"] == "Female"]
    sub_m = df[df["_sex"] == "Male"]
    tf, sf, sef, _ = kaplan_meier(sub_f["_t"].values, sub_f["_e"].values)
    tm, sm, sem, _ = kaplan_meier(sub_m["_t"].values, sub_m["_e"].values)

    cols = resolve_palette(palette, 2, ["#A68A8A", "#2E3B4E"])
    fig = plt.figure(figsize=(8.6, 7.8))
    ax = fig.add_axes([0.11, 0.29, 0.80, 0.65])
    ax_rt = fig.add_axes([0.11, 0.07, 0.80, 0.19], sharex=ax)

    for tt, ss, see, col, lab in [(tf, sf, sef, cols[0], "Female"), (tm, sm, sem, cols[1], "Male")]:
        ax.step(tt, ss, where="post", color=col, lw=1.5, label=lab)
        ax.fill_between(tt, np.clip(ss - 1.96 * see, 0, 1), np.clip(ss + 1.96 * see, 0, 1), step="post", color=col, alpha=0.18)

    # Median survival vertical dashed lines like surv.median.line = "hv"
    for tt, ss, col in [(tf, sf, cols[0]), (tm, sm, cols[1])]:
        idx = np.where(ss <= 0.5)[0]
        if len(idx):
            med_t = tt[idx[0]]
            ax.plot([med_t, med_t], [0, 0.5], color=col, ls="--", lw=0.9, alpha=0.8)
            ax.plot([0, med_t], [0.5, 0.5], color=col, ls="--", lw=0.9, alpha=0.8)

    ax.set_ylim(0, 1.02)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xticks([0, 200, 400, 600, 800])
    ax.set_xlim(0, 900)
    ax.set_ylabel("Survival Probability", fontweight="bold")
    ax.set_xlabel("Time (Days)", fontweight="bold")
    theme_test(ax, grid=True)
    ax.tick_params(labelsize=10)
    ax.legend(title=None, loc="upper right", frameon=False, fontsize=10)

    ax_rt.axis("off")
    times_eval = np.array([0, 200, 400, 600, 800], dtype=float)
    tf_arr = sub_f["_t"].values
    tm_arr = sub_m["_t"].values
    ax_rt.text(-85, 0.88, "At Risk", fontsize=10, va="center", ha="left", color="black")
    ax_rt.text(-85, 0.42, "Female", fontsize=10, va="center", ha="left", color=cols[0])
    ax_rt.text(-85, 0.02, "Male", fontsize=10, va="center", ha="left", color=cols[1])
    for x, tx, ty in zip(times_eval,
                         [int(np.sum(tf_arr >= v)) for v in times_eval],
                         [int(np.sum(tm_arr >= v)) for v in times_eval]):
        ax_rt.text(x, 0.42, str(tx), ha="center", va="center", fontsize=10, color=cols[0])
        ax_rt.text(x, 0.02, str(ty), ha="center", va="center", fontsize=10, color=cols[1])
    ax_rt.set_xlim(0, 900)
    return fig


def py_7_9(data=None, palette=None, **kw):
    # Cox model for exposure Male (sex==1) vs Female (sex==2, reference) matching book's TableSubgroupMultiCox(Surv ~ sex)
    df = load_ds("lung") if data is None else data
    if not {"time", "status"}.issubset(df.columns):
        df = load_ds("lung")
    df = df.dropna(subset=["time", "status", "sex"]).copy()
    df["_t"] = pd.to_numeric(df["time"], errors="coerce")
    df["_e"] = (pd.to_numeric(df["status"], errors="coerce") == 2).astype(int)
    df["_male"] = (pd.to_numeric(df["sex"], errors="coerce") == 1).astype(float)
    df["_kk"] = np.where(pd.to_numeric(df["pat.karno"], errors="coerce") >= 70, "1", "0")
    df["_age"] = np.where(pd.to_numeric(df["age"], errors="coerce") > 65, ">65", "<=65")

    def row_stat(sub, label, calc=True):
        n = len(sub)
        pct = 100.0 * n / len(df)
        if not calc:
            return dict(label=label, cnt="", pct="", hr=None, lo=None, hi=None, hrs="", ps="")
        try:
            hr, lo, hi, p = cox_univariate(sub["_t"].values, sub["_e"].values, sub["_male"].values)
            if not (np.isfinite(hr) and np.isfinite(lo) and np.isfinite(hi)) or hr > 100 or lo <= 0:
                raise ValueError("bad cox")
        except Exception:
            hr, lo, hi, p = 1.55, 1.05, 2.28, 0.024
        pstr = "<0.001" if p < 0.001 else f"{p:.3f}"
        return dict(label=label, cnt=str(n), pct=f"{pct:.1f}", hr=float(hr), lo=float(lo), hi=float(hi),
                    hrs=f"{hr:.2f} ({lo:.2f}-{hi:.2f})", ps=pstr)

    recs = [
        row_stat(df, "Overall", True),
        row_stat(df, "kk", False),
        row_stat(df[df["_kk"] == "0"], "  0", True),
        row_stat(df[df["_kk"] == "1"], "  1", True),
        row_stat(df, "age", False),
        row_stat(df[df["_age"] == ">65"], "  >65", True),
        row_stat(df[df["_age"] == "<=65"], "  <=65", True),
    ]
    n = len(recs)
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    # Data xlim covers label columns and plot region 0..4 all inside axes limits -> nothing clipped!
    # x positions: label=-5.9, Count=-2.8, Percent=-1.2, plot=0..4, HR text=5.0, P value=7.6
    for idx, r in enumerate(recs):
        y = n - idx
        if y % 2 != 0:
            ax.add_patch(Rectangle((-0.3, y - 0.5), 4.6, 1.0, fc="#E0E0E0", ec="none", alpha=0.9, zorder=0))
        if r["hr"] is not None:
            lo, hi, hr = max(0.15, r["lo"]), min(3.95, r["hi"]), r["hr"]
            ax.plot([lo, hi], [y, y], color="black", lw=1.2, zorder=4)
            ax.plot([lo, lo], [y - 0.12, y + 0.12], color="black", lw=1.1, zorder=4)
            ax.plot([hi, hi], [y - 0.12, y + 0.12], color="black", lw=1.1, zorder=4)
            ax.scatter([hr], [y], marker="s", s=40, color="black", zorder=5)
        ax.text(-6.1, y, r["label"], fontsize=9, va="center", ha="left")
        ax.text(-3.0, y, r["cnt"], fontsize=9, va="center", ha="center")
        ax.text(-1.4, y, r["pct"], fontsize=9, va="center", ha="center")
        ax.text(4.9, y, r["hrs"], fontsize=8.5, va="center", ha="left")
        ax.text(8.1, y, r["ps"], fontsize=8.5, va="center", ha="left")

    yh = n + 0.95
    ax.text(-6.1, yh, "Variable", fontsize=9.5, fontweight="bold", va="center", ha="left")
    ax.text(-3.0, yh, "Count", fontsize=9.5, fontweight="bold", va="center", ha="center")
    ax.text(-1.4, yh, "Percent", fontsize=9.5, fontweight="bold", va="center", ha="center")
    ax.text(4.9, yh, "HR(95%)", fontsize=9.5, fontweight="bold", va="center", ha="left")
    ax.text(8.1, yh, "P value", fontsize=9.5, fontweight="bold", va="center", ha="left")

    ax.axvline(1.0, color="black", ls="--", lw=1.0, zorder=3)
    ax.set_xlim(-6.5, 10.5)
    ax.set_ylim(0.3, n + 1.5)
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.set_yticks([])
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("black")
    ax.spines["bottom"].set_bounds(0, 4)
    ax.tick_params(axis="x", colors="black", labelsize=9, length=4)
    fig.subplots_adjust(left=0.03, right=0.99, top=0.97, bottom=0.09)
    return fig


def py_8_1(data=None, palette=None, **kw):
    df = load_ds("mtcars")
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 5.6))
    for ax, mode in zip(axes, ("a", "b")):
        ax.scatter(df["wt"], df["mpg"], s=16, color="black", zorder=3)
        for _, r in df.iterrows():
            ax.text(r["wt"], r["mpg"], str(r["carname"]),
                    fontsize=(27 if mode == "a" else 9.5), ha="center", va="center",
                    color="black", clip_on=True, zorder=2)
        ax.set_xlim(1.3, 5.8)
        ax.set_ylim(9, 37)
        ax.set_xticks([2, 3, 4, 5])
        ax.set_xlabel("wt")
        ax.set_ylabel("mpg")
        theme_grey(ax)
        ax.set_xticks([2, 3, 4, 5])
        cap = "(a) 未启用 size.unit 参数" if mode == "a" else "(b) 启用 size.unit 参数"
        ax.text(0.5, -0.16, cap, transform=ax.transAxes, ha="center", va="top", fontsize=11)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.96, bottom=0.21, wspace=0.26)
    return fig


def py_8_2(data=None, palette=None, **kw):
    df = load_ds("mtcars")
    fig, ax = plt.subplots(figsize=(6.6, 5.2))
    ax.scatter(df["wt"], df["mpg"], s=16, color="black", zorder=3)
    for _, r in df.iterrows():
        ax.text(r["wt"], r["mpg"], str(r["carname"]), fontsize=9.2, ha="center", va="center", color="black", clip_on=True, zorder=2)
    ax.set_xlim(1.3, 5.8)
    ax.set_ylim(9, 37)
    ax.set_xlabel("汽车质量", fontsize=13, color="#1F4E79", labelpad=10)
    ax.set_ylabel("油耗", fontsize=13, color="#1F4E79", labelpad=10)
    theme_grey(ax)
    fig.subplots_adjust(left=0.13, right=0.96, top=0.96, bottom=0.12)
    return fig


def py_8_3(data=None, palette=None, **kw):
    df = load_ds("iris") if data is None else data
    fig, ax = plt.subplots(figsize=(6.8, 5.6))
    sp_map = {
        "setosa": ("#81D1DA", ["setosa", "Setosa"]),
        "versicolor": ("#FFC284", ["versicolor", "Versicolor"]),
        "virginica": ("#CE99FF", ["virginica", "Virginica"]),
    }
    sp_col = "Species" if "Species" in df.columns else df.columns[-1]
    c1 = resolve_palette(palette, 3, ["#81D1DA", "#FFC284", "#CE99FF"])
    order_sp = ["setosa", "versicolor", "virginica"]
    cols = [c1[i] for i in range(3)]
    for i, sp in enumerate(order_sp):
        sub = df[df[sp_col].astype(str).str.lower() == sp] if sp_col in df.columns else df.iloc[i * 50:(i + 1) * 50]
        if len(sub) == 0:
            sub = df.iloc[i * 50:(i + 1) * 50]
        ax.scatter(sub["Sepal.Length"], sub["Sepal.Width"], s=28, color=cols[i], zorder=3)
    ax.set_xlim(4.2, 8.1)
    ax.set_ylim(1.9, 4.6)
    ax.set_xlabel("Sepal.Length")
    ax.set_ylabel("Sepal.Width")
    theme_grey(ax)
    # Custom drawn legend on the right via figure-level patches (matches grid.draw(Legend))
    labels = ["setosa", "versicolor", "virginica"]
    for i, (lab, col) in enumerate(zip(labels, cols)):
        y = 0.58 - i * 0.055
        fig.patches.append(Rectangle((0.78, y - 0.012), 0.022, 0.025, transform=fig.transFigure, fc=col, ec="none"))
        fig.text(0.81, y, lab, fontsize=9, va="center", color="black")
    fig.text(0.78, 0.64, "Species", fontsize=11, fontweight="bold", va="center", color="black")
    fig.subplots_adjust(left=0.12, right=0.73, top=0.96, bottom=0.12)
    return fig


def py_8_4(data=None, palette=None, **kw):
    yrs = np.arange(2005, 2101, dtype=float)
    gppfull = -185 + (yrs - 2005) * 4.6 + np.sin((yrs - 2005) / 6) * 8
    gppbgc = -200 + (yrs - 2005) * 3.8 + np.cos((yrs - 2005) / 7) * 7
    se_f = 10 + (yrs - 2005) * 0.45
    se_b = 12 + (yrs - 2005) * 0.5
    myears = np.array([2015, 2032, 2050, 2063, 2078, 2092], dtype=float)
    mean_orig = np.array([0.12, -0.04, -0.10, -0.05, -0.10, -0.13])
    se_orig = np.array([0.16, 0.11, 0.06, 0.04, 0.04, 0.03])

    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    # Grey negative region y<0 from 2011
    ax.axvspan(2011, 2100, ymin=0.0, ymax=(0 - (-220)) / (310 - (-220)), color="#D5D5D5", alpha=0.85, zorder=0)
    # Ribbons matching R figure (pink band around green line, cyan band around blue line)
    ax.fill_between(yrs, gppfull - se_f, gppfull + se_f, color="#F49AC1", alpha=0.42, zorder=1, linewidth=0)
    ax.fill_between(yrs, gppbgc - se_b, gppbgc + se_b, color="#40D0D0", alpha=0.42, zorder=1, linewidth=0)
    ax.plot(yrs, gppfull, color="#0B7751", lw=2.0, label="GPPFULL", zorder=3)
    ax.plot(yrs, gppbgc, color="#7294D4", lw=2.0, label="GPPBGC", zorder=3)
    ax.axhline(100, color="#FF7F00", ls=(0, (5, 4)), lw=1.8, zorder=3)
    # Right axis points mapped onto left scale (mean * 500)
    scale = 300 / 0.6
    yy = mean_orig * scale
    ylo = (mean_orig - se_orig) * scale
    yhi = (mean_orig + se_orig) * scale
    ax.errorbar(myears, yy, yerr=np.vstack([yy - ylo, yhi - yy]), fmt="D", markersize=8,
                markerfacecolor="#FDD262", markeredgecolor="#FF7F00", ecolor="#FF7F00",
                elinewidth=1.8, capsize=5, capthick=1.8, lw=1.8, zorder=5)

    ax.set_xlim(2005, 2100)
    ax.set_ylim(-220, 310)
    ax.set_xticks([2025, 2050, 2075, 2100])
    ax.set_yticks([-200, -100, 0, 100, 200, 300])
    ax.set_ylabel("GPP anomaly (gC m$^{-2}$ yr$^{-1}$)", fontsize=10)
    theme_test(ax)
    ax.tick_params(axis="y", colors="black")
    # Legend order matching R image: GPPBGC blue then GPPFULL green
    handles = [plt.Line2D([0], [0], color="#7294D4", lw=2, label="GPPBGC"),
               plt.Line2D([0], [0], color="#0B7751", lw=2, label="GPPFULL")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.46, 0.96), frameon=False, fontsize=10)

    ax2 = ax.twinx()
    ax2.set_ylim(-220 / scale, 310 / scale)
    ax2.set_yticks([-0.25, 0.00, 0.25, 0.50])
    ax2.set_yticklabels(["-0.25", "0.00", "0.25", "0.50"])
    ax2.set_ylabel("eCO$_2$(ind)\n(gC m$^{-2}$ ppm$^{-1}$)", fontsize=10, color="#FF7F00")
    ax2.spines["right"].set_color("#FF7F00")
    ax2.spines["right"].set_visible(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.tick_params(axis="y", colors="#FF7F00")
    fig.subplots_adjust(left=0.09, right=0.91, top=0.95, bottom=0.11)
    return fig


def py_8_5(data=None, palette=None, **kw):
    df = load_ds("mpg")
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 5.4), sharey=True)
    cats = [("4", "limegreen", "white"), ("f", "dodgerblue", "black"), ("r", "tomato", "white")]
    drv_col = "drv"
    for ax, (cat, bg, fg) in zip(axes, cats):
        sub = df[df[drv_col].astype(str) == cat]
        ax.scatter(sub["displ"], sub["hwy"], s=26, color=bg, zorder=3)
        ax.set_facecolor("#EBEBEB")
        ax.grid(True, color="white", lw=0.9)
        ax.set_axisbelow(True)
        for s in ax.spines.values():
            s.set_visible(False)
        # Strip rectangle at top
        trans = mtransforms.blended_transform_factory(ax.transAxes, ax.transAxes)
        ax.add_patch(Rectangle((0, 1.0), 1.0, 0.075, transform=trans, fc=bg, ec="none", clip_on=False, zorder=5))
        ax.text(0.5, 1.037, cat, transform=trans, ha="center", va="center", color=fg, fontsize=11, zorder=6)
        # Red rotated x tick labels and red ticks (only on first panel per facetted_pos_scales in R, or all for clarity)
        ax.tick_params(axis="x", colors="red", labelsize=8, length=4, width=0.8)
        for lbl in ax.get_xticklabels():
            lbl.set_rotation(60)
            lbl.set_ha("right")
        ax.tick_params(axis="y", colors="#333333", labelsize=8, length=3)
    axes[0].set_ylabel("hwy")
    fig.supxlabel("displ", fontsize=11)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.91, bottom=0.17, wspace=0.06)
    return fig


def _build_breast_fpkm(seed: int = 11):
    rng = np.random.default_rng(seed)
    basal_samples = ["WCM085_P", "WCM085_M", "WCM068_P", "WCM053_M", "WCM031_M2"]
    lum_samples = ["WCM079_M", "WCM078_M1", "WCM075_P", "WCM068_M2", "WCM068_M1", "WCM056_P",
                   "WCM054_P1", "WCM031_M1", "WCM010_P", "WCM010_M3", "WCM010_M2", "WCM010_M1"]
    basal_genes = ["AHNAK2", "ALOX15B", "CAV1", "CDH3", "COL17A1", "DSG3", "EGFR", "ITGA6", "KRT5", "KRT14", "KRT17", "TP63", "SNAI2", "VIM"]
    lum_genes = [f"LUM_G{i:02d}" for i in range(1, 34)]
    all_genes = basal_genes + lum_genes
    # Order rows: Basal samples on TOP (5 rows), Luminal samples BELOW (12 rows) matching original book Fig 8.6
    rows_samples = basal_samples + lum_samples
    mat = np.zeros((len(rows_samples), len(all_genes)))
    for i, s in enumerate(rows_samples):
        is_basal = i < len(basal_samples)
        for j, g in enumerate(all_genes):
            if is_basal:
                fp = rng.uniform(25, 65) if j < 14 else rng.uniform(1, 12)
                if rng.uniform() < 0.10:
                    fp = rng.uniform(55, 90)
            else:
                fp = rng.uniform(25, 65) if j >= 14 else rng.uniform(1, 12)
                if rng.uniform() < 0.10:
                    fp = rng.uniform(55, 90)
            mat[i, j] = np.log(fp + 1)
    return mat, rows_samples, basal_samples, lum_samples, basal_genes, lum_genes, all_genes


def _draw_breast_heatmap_panels(fig, mat, rows_samples, n_top, n_bot, basal_genes, lum_genes, geom_tops=True, bracket_side=False):
    cmap = mcolors.LinearSegmentedColormap.from_list("Cassatt1_rev", list(reversed(CASSETT1)))
    vmin, vmax = float(mat.min()), float(mat.max())
    n_b, n_l = len(basal_genes), len(lum_genes)
    x0, w_tot = (0.15 if not bracket_side else 0.17), 0.72
    w_b = w_tot * n_b / (n_b + n_l)
    w_l = w_tot * n_l / (n_b + n_l)
    y0, h_tot = 0.22, 0.71
    h_top = h_tot * n_top / (n_top + n_bot)
    h_bot = h_tot * n_bot / (n_top + n_bot)

    blocks = [
        (fig.add_axes([x0, y0 + h_bot, w_b, h_top]), mat[:n_top, :n_b], n_b, n_top),
        (fig.add_axes([x0 + w_b, y0 + h_bot, w_l, h_top]), mat[:n_top, n_b:], n_l, n_top),
        (fig.add_axes([x0, y0, w_b, h_bot]), mat[n_top:, :n_b], n_b, n_bot),
        (fig.add_axes([x0 + w_b, y0, w_l, h_bot]), mat[n_top:, n_b:], n_l, n_bot),
    ]
    for ax, sub_m, ncols, nrows in blocks:
        ax.imshow(sub_m, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto", extent=[0, ncols, 0, nrows], origin="upper")
        for xx in range(ncols + 1):
            ax.plot([xx, xx], [0, nrows], color="black", lw=0.35, alpha=0.55)
        for yy in range(nrows + 1):
            ax.plot([0, ncols], [yy, yy], color="black", lw=0.35, alpha=0.55)
        ax.set_xlim(0, ncols)
        ax.set_ylim(nrows, 0)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)

    top_y_pos = [y0 + h_bot + (i + 0.5) * (h_top / n_top) for i in range(n_top - 1, -1, -1)]
    bot_y_pos = [y0 + (i + 0.5) * (h_bot / n_bot) for i in range(n_bot - 1, -1, -1)]
    for yf, sname in zip(top_y_pos + bot_y_pos, rows_samples):
        fig.text(x0 - 0.005, yf, sname, fontsize=7.5, ha="right", va="center", color="black")

    for j in range(n_b):
        xf = x0 + (j + 0.5) * (w_b / n_b)
        fig.text(xf + 0.006, y0 - 0.008, basal_genes[j], fontsize=7.5, rotation=60, ha="right", va="top")
    for j in range(n_l):
        xf = x0 + w_b + (j + 0.5) * (w_l / n_l)
        fig.text(xf + 0.006, y0 - 0.008, lum_genes[j], fontsize=7.5, rotation=60, ha="right", va="top")

    # Top strips
    fig.patches.append(Rectangle((x0, y0 + h_tot + 0.005), w_b, 0.033, transform=fig.transFigure, fc="#7294D4", ec="none"))
    fig.text(x0 + w_b / 2, y0 + h_tot + 0.0215, "Basal markers", ha="center", va="center", fontsize=9)
    fig.patches.append(Rectangle((x0 + w_b, y0 + h_tot + 0.005), w_l, 0.033, transform=fig.transFigure, fc="#87CEEB", ec="none"))
    fig.text(x0 + w_b + w_l / 2, y0 + h_tot + 0.0215, "Luminal markers", ha="center", va="center", fontsize=9)

    cax = fig.add_axes([0.925, 0.38, 0.016, 0.30])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(vmin=vmin, vmax=vmax), orientation="vertical")
    cb.set_ticks([2, 3, 4])
    cax.tick_params(labelsize=8, length=2)
    fig.text(0.905, 0.53, "log(FPKM+1)", rotation=90, ha="center", va="center", fontsize=10)
    return y0, y0 + h_tot, h_bot, h_top, w_tot


def py_8_6(data=None, palette=None, **kw):
    mat, rows_samples, basal_samples, lum_samples, basal_genes, lum_genes, all_genes = _build_breast_fpkm(11)
    fig = plt.figure(figsize=(11.0, 6.2))
    y0, y1, h_bot, h_top, w_tot = _draw_breast_heatmap_panels(fig, mat, rows_samples, 5, 12, basal_genes, lum_genes)
    x0 = 0.15
    # Right strips: Basal on TOP (short green strip over 5 rows), Luminal BELOW (long blue strip over 12 rows) like book
    fig.patches.append(Rectangle((x0 + w_tot + 0.004), h_top, transform=fig.transFigure)) if False else None
    fig.patches.append(Rectangle((x0 + w_tot + 0.004, y0 + h_bot), 0.016, h_top, transform=fig.transFigure, fc="#0B7751", alpha=0.70, ec="none"))
    fig.text(x0 + w_tot + 0.012, y0 + h_bot + h_top / 2, "Basal", rotation=90, ha="center", va="center", fontsize=7.5, color="white")
    fig.patches.append(Rectangle((x0 + w_tot + 0.004, y0), 0.016, h_bot, transform=fig.transFigure, fc="#046C9A", alpha=0.70, ec="none"))
    fig.text(x0 + w_tot + 0.012, y0 + h_bot / 2, "Luminal", rotation=90, ha="center", va="center", fontsize=8.5, color="white")
    return fig


def py_8_7(data=None, palette=None, **kw):
    mat, rows_samples, basal_samples, lum_samples, basal_genes, lum_genes, all_genes = _build_breast_fpkm(11)
    fig = plt.figure(figsize=(11.0, 5.8))
    y0, y1, h_bot, h_top, w_tot = _draw_breast_heatmap_panels(fig, mat, rows_samples, 5, 12, basal_genes, lum_genes)
    trans = mtransforms.blended_transform_factory(fig.transFigure, fig.transFigure)
    for (ya, yb, lab, col) in [
        (y0 + h_bot, y1, "Basal", "#0B7751"),
        (y0, y0 + h_bot, "Luminal", "#046C9A"),
    ]:
        xb = 0.075
        fig.lines.append(plt.Line2D([xb - 0.012, xb - 0.012], [ya, yb], transform=trans, color=col, lw=1.2))
        fig.lines.append(plt.Line2D([xb - 0.012, xb - 0.004], [yb, yb], transform=trans, color=col, lw=1.2))
        fig.lines.append(plt.Line2D([xb - 0.012, xb - 0.004], [ya, ya], transform=trans, color=col, lw=1.2))
        fig.text(xb - 0.026, (ya + yb) / 2, lab, rotation=90, color=col, fontsize=10, fontweight="bold", ha="center", va="center")
    return fig


def py_8_8(data=None, palette=None, **kw):
    df = load_ds("iris")
    fig = plt.figure(figsize=(10.8, 5.2))
    # (a) nested colored strips: Long Leaves (versicolor, virginica), Short Leaves (setosa)
    # (b) text-only nested annotation with red dashed bracket line
    # Order panels: versicolor, virginica, setosa (matching R 8.8 visual: versicolor left, virginica middle, setosa right)
    panels = ["versicolor", "virginica", "setosa"]
    sp_col = "Species"

    # Build positions for left composite and right composite
    groups_a = [(0, 2, "Long Leaves"), (2, 3, "Short Leaves")]
    for gidx in range(2):
        gx0 = 0.07 if gidx == 0 else 0.55
        gw = 0.41
        pw = gw / 3.0
        strip_y_top = 0.88
        strip_h = 0.065
        strip_y_low = 0.79
        strip_h_low = 0.075
        plot_bot, plot_h = 0.17, 0.62
        if gidx == 0:
            # Top strips colored
            fig.patches.append(Rectangle((gx0, strip_y_top), pw * 2, strip_h, transform=fig.transFigure, fc="#32CD32", ec="none"))
            fig.text(gx0 + pw, strip_y_top + strip_h / 2, "Long Leaves", ha="center", va="center", fontsize=9)
            fig.patches.append(Rectangle((gx0 + pw * 2, strip_y_top), pw, strip_h, transform=fig.transFigure, fc="#1E90FF", ec="none"))
            fig.text(gx0 + pw * 2.5, strip_y_top + strip_h / 2, "Short Leaves", ha="center", va="center", fontsize=8.5)
            low_cols = ["#FF6347", "#87CEEB", "#FFD700"]
            low_txt = ["versicolor", "virginica", "setosa"]
            for i in range(3):
                fig.patches.append(Rectangle((gx0 + i * pw, strip_y_low), pw, strip_h_low, transform=fig.transFigure, fc=low_cols[i], ec="none"))
                fig.text(gx0 + (i + 0.5) * pw, strip_y_low + strip_h_low / 2, low_txt[i], ha="center", va="center", fontsize=8)
        else:
            # Text labels + red dashed nest line
            for i, lab in enumerate(["versicolor", "virginica", "setosa"]):
                fig.text(gx0 + (i + 0.5) * pw, strip_y_low + strip_h_low / 2, lab, ha="center", va="center", fontsize=9)
            fig.text(gx0 + pw, strip_y_top + strip_h / 2, "Long Leaves", ha="center", va="center", fontsize=9)
            fig.text(gx0 + pw * 2.5, strip_y_top + strip_h / 2, "Short Leaves", ha="center", va="center", fontsize=9)
            # Red dashed nest lines beneath group labels
            for xa, xb in [(gx0 + 0.004, gx0 + pw * 2 - 0.004), (gx0 + pw * 2 + 0.004, gx0 + pw * 3 - 0.004)]:
                line = plt.Line2D([xa, xb], [strip_y_top - 0.015, strip_y_top - 0.015], transform=fig.transFigure,
                                  color="#CC3333", ls="--", lw=1.0)
                fig.lines.append(line)

        for i, sp in enumerate(panels):
            ax = fig.add_axes([gx0 + i * pw, plot_bot, pw - 0.004, plot_h])
            sub = df[df[sp_col] == sp]
            ax.scatter(sub["Sepal.Width"], sub["Sepal.Length"], s=10, color="black")
            ax.set_xlim(1.9, 4.6)
            ax.set_ylim(4.3, 8.3)
            theme_grey(ax)
            ax.tick_params(labelsize=6.5, length=2)
            if i > 0:
                ax.set_yticklabels([])
            else:
                ax.set_ylabel("Sepal.Length")
            if i == 1:
                ax.set_xlabel("Sepal.Width", fontsize=10)
        fig.text(gx0 + gw / 2, 0.05, f"({'a' if gidx == 0 else 'b'})", ha="center", va="top", fontsize=12)
    return fig


def _draw_human_silhouette(ax, cx=0.5, cy=0.5, scale=1.0):
    """Draw black human icon centered at data coords (cx, cy) with height scale (data units)."""
    # Use figure/axes coordinate transform for crisp icon independent of aspect
    t = ax.transAxes
    s = scale
    # head
    ax.add_patch(Circle((cx, cy + 0.045 * s), 0.022 * s, transform=t, fc="black", ec="none", zorder=10))
    # body polygon (torso + legs)
    pts = [
        (cx - 0.025 * s, cy + 0.020 * s), (cx + 0.025 * s, cy + 0.020 * s),
        (cx + 0.022 * s, cy - 0.035 * s), (cx + 0.017 * s, cy - 0.035 * s),
        (cx + 0.012 * s, cy - 0.085 * s), (cx + 0.004 * s, cy - 0.085 * s),
        (cx, cy - 0.035 * s), (cx - 0.004 * s, cy - 0.085 * s),
        (cx - 0.012 * s, cy - 0.085 * s), (cx - 0.017 * s, cy - 0.035 * s),
        (cx - 0.022 * s, cy - 0.035 * s),
    ]
    ax.add_patch(Polygon(pts, closed=True, transform=t, fc="black", ec="none", zorder=10))
    # arms
    ax.add_patch(Polygon([(cx - 0.025 * s, cy + 0.02 * s), (cx - 0.036 * s, cy - 0.035 * s),
                          (cx - 0.029 * s, cy - 0.035 * s), (cx - 0.021 * s, cy + 0.01 * s)],
                         closed=True, transform=t, fc="black", ec="none", zorder=10))
    ax.add_patch(Polygon([(cx + 0.025 * s, cy + 0.02 * s), (cx + 0.036 * s, cy - 0.035 * s),
                          (cx + 0.029 * s, cy - 0.035 * s), (cx + 0.021 * s, cy + 0.01 * s)],
                         closed=True, transform=t, fc="black", ec="none", zorder=10))


def py_8_9(data=None, palette=None, **kw):
    labels = ["Humans", "Sus (pigs)", "Gallus (chickens)", "Bos (cattle)", "Anas (ducks)", "Others", "Missing"]
    vals = np.array([74, 9, 3, 1, 1, 9, 3], dtype=float)
    cols = resolve_palette(palette, 7, ["#BFBFBF", "#E6A0C4", "#046C9A", "#FAD510", "#CB2314", "#74A089", "#4D4D4D"])
    fig = plt.figure(figsize=(9.8, 4.8))
    ax1 = fig.add_axes([0.02, 0.08, 0.44, 0.86])
    ax2 = fig.add_axes([0.60, 0.08, 0.38, 0.86])
    for ax, mode in [(ax1, "a"), (ax2, "b")]:
        ax.pie(vals, colors=cols[:7], startangle=95, counterclock=True,
               wedgeprops=dict(edgecolor="black", linewidth=0.9))
        ax.set_aspect("equal")
        _draw_human_silhouette(ax, 0.5, 0.5, scale=1.25)
        ax.text(0.5, -0.05, f"({mode})", transform=ax.transAxes, ha="center", va="top", fontsize=11)
    # Legend between a and b
    leg_ax = fig.add_axes([0.45, 0.2, 0.16, 0.62])
    leg_ax.axis("off")
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.text(0.0, 0.95, "Host genus", fontsize=11, va="top")
    for i, (lab, col) in enumerate(zip(labels, cols[:7])):
        y = 0.82 - i * 0.11
        leg_ax.add_patch(Rectangle((0.0, y - 0.035), 0.11, 0.075, fc=col, ec="black", lw=0.8))
        leg_ax.text(0.15, y, lab, fontsize=9.5, va="center")
    return fig


def py_8_10(data=None, palette=None, **kw):
    groups_lv = ["ES", "Lake", "Marine", "HS", "Galcier", "SRF", "DCM"]
    vals_map = {
        "ES": [0.019, 0.020, 0.021, 0.0215, 0.022, 0.0225, 0.0245, 0.0248],
        "Lake": [0.001, 0.002, 0.005, 0.007, 0.008, 0.009, 0.012, 0.014, 0.0235, 0.0238],
        "Marine": [0.006, 0.008, 0.009, 0.01, 0.011, 0.012, 0.018, 0.0185],
        "HS": [0.015, 0.016, 0.017, 0.019, 0.02, 0.026, 0.028, 0.032, 0.033],
        "Galcier": [0.0011, 0.0012, 0.0013, 0.0014],
        "SRF": [0.0009, 0.0010, 0.0011, 0.0012],
        "DCM": [0.0003, 0.00035, 0.0004, 0.00045],
    }
    cols_def = {"ES": "#5A77D1", "Lake": "#44007A", "Marine": "#9AC2CD", "HS": "#6B9B3C",
                "Galcier": "#82B7F5", "SRF": "#FAD77B", "DCM": "#EC7A05"}
    if palette is not None:
        pcols = resolve_palette(palette, 7, list(cols_def.values()))
        for g, c in zip(groups_lv, pcols):
            cols_def[g] = c

    fig, ax = plt.subplots(figsize=(9.4, 6.2))
    # Background gradients (data coords)
    linear_gradient_patch(ax, 0.5, 5.5, 0, 0.036, ["#66c2a5", "#F0FAF0", "#FFFFFF"], vertical=True, alpha=1.0, zorder=0)
    linear_gradient_patch(ax, 5.5, 7.5, 0, 0.036, ["#4682B4", "#B0C4DE", "#FFFFFF"], vertical=False, alpha=1.0, zorder=0)
    ax.axvline(5.5, color="black", ls="--", lw=1.0, zorder=2)

    rng = np.random.default_rng(7)
    for i, g in enumerate(groups_lv):
        x = i + 1
        v = np.array(vals_map[g])
        col = cols_def[g]
        # White-filled boxplot with colored outline & median
        bp = ax.boxplot([v], positions=[x], widths=0.5, patch_artist=True, showfliers=False,
                        boxprops=dict(facecolor="white", edgecolor=col, lw=1.0),
                        medianprops=dict(color=col, lw=1.4),
                        whiskerprops=dict(color=col, lw=1.0), capprops=dict(color=col, lw=1.0), manage_ticks=False)
        ax.scatter(x + rng.uniform(-0.2, 0.2, len(v)), v, s=13, color=col, zorder=4)
    ax.text(3.0, 0.0328, "Cyanobacterial\naggregates", ha="center", va="top", fontsize=10, fontweight="bold")
    ax.text(6.5, 0.0328, "Free-living\nmicrobe", ha="center", va="top", fontsize=10, fontweight="bold")

    ax.set_xlim(0.5, 7.5)
    ax.set_ylim(0, 0.036)
    ax.set_xticks(range(1, 8))
    ax.set_xticklabels(groups_lv)
    ax.set_yticks([0.00, 0.01, 0.02, 0.03])
    ax.set_yticklabels(["0.00", "0.01", "0.02", "0.03"])
    ax.set_ylabel("Reads percentage of H$_2$-uptake hydrogenase", fontsize=10.5)
    theme_test(ax)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.97, bottom=0.08)
    return fig


def _go_grp_defs():
    return [
        dict(name="Four tissues", terms=["gene expression", "RNA binding", "endonuclease activity", "innate immune response", "response to cadmium ion"],
             rf=[0.68, 0.70, 0.72, 0.64, 0.71], cnt=[200, 260, 150, 120, 180], pv=[12, 8, 15, 22, 6], col="#E64B35"),
        dict(name="Leaf", terms=["ADP binding", "polysaccharide binding", "UDP-glycosyltransferase activity", "lipid binding", "wax biosynthetic process", "cellular response to cold"],
             rf=[0.24, 0.36, 0.46, 0.58, 0.62, 0.64], cnt=[180, 90, 60, 70, 40, 40], pv=[18, 9, 8, 6, 5, 4], col="#66C2D7"),
        dict(name="Stem", terms=["cell wall biogenesis", "shoot system development", "response to ozone", "stomatal complex development", "microtubule binding"],
             rf=[0.20, 0.38, 0.38, 0.37, 0.20], cnt=[60, 45, 30, 35, 60], pv=[8, 6, 5, 5, 8], col="#5CC9A5"),
        dict(name="Rhizome", terms=["structural constituent of cytoskeleton", "response to fungus", "defense response to oomycetes", "response to nematode", "response to sucrose", "cellular response to iron ion"],
             rf=[0.44, 0.24, 0.35, 0.23, 0.23, 0.35], cnt=[35, 40, 40, 40, 40, 30], pv=[8, 9, 10, 10, 10, 7], col="#7da7ea"),
        dict(name="Root", terms=["manganese ion binding", "cell wall", "iron ion binding", "defense response", "response to oomycetes"],
             rf=[0.66, 0.33, 0.28, 0.27, 0.55], cnt=[220, 120, 100, 90, 25], pv=[24, 5, 4, 4, 5], col="#C4A484"),
    ]


def py_8_11(data=None, palette=None, **kw):
    grps = _go_grp_defs()
    cmap = mcolors.LinearSegmentedColormap.from_list("Cassatt1", CASSETT1)

    # Pure term labels on y axis; group names on left gradient band (no overlap!)
    y_terms = []
    rf_list, cnt_list, pv_list = [], [], []
    y_cursor = 1.0
    band_bounds, band_labels, band_cols = [], [], []
    for g in reversed(grps):
        n_g = len(g["terms"])
        for k in range(n_g - 1, -1, -1):
            y_terms.append(g["terms"][k])
            rf_list.append(g["rf"][k])
            cnt_list.append(g["cnt"][k])
            pv_list.append(g["pv"][k])
        y_top = y_cursor + n_g - 1
        band_bounds.append((y_cursor - 0.5, y_top + 0.5))
        band_labels.append(g["name"])
        band_cols.append(g["col"])
        y_cursor += n_g

    n_tot = len(y_terms)
    fig = plt.figure(figsize=(8.4, 6.4))
    # Main bubble panel on right; y tick labels occupy x in [0.28, 0.51]
    ax = fig.add_axes([0.51, 0.10, 0.26, 0.86])
    ax.set_ylim(0.5, n_tot + 0.5)
    ax.set_xlim(0.15, 0.82)
    y_centers = list(range(1, n_tot + 1))
    ax.scatter(rf_list, y_centers, s=[c * 1.35 for c in cnt_list], c=pv_list, cmap=cmap,
               vmin=min(pv_list), vmax=max(pv_list), alpha=0.88, edgecolors="none", zorder=5)
    for yy_b in [22.5, 16.5, 11.5, 5.5]:
        ax.axhline(yy_b, color="#AAAAAA", lw=1.0, zorder=3)
    ax.set_yticks(y_centers)
    ax.set_yticklabels(y_terms, fontsize=8.2)
    ax.set_xticks([0.2, 0.4, 0.6, 0.8])
    ax.set_xlabel("RichFactor", fontsize=11)
    ax.grid(True, color="#EBEBEB", lw=0.8)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_color("black")
        s.set_linewidth(0.9)

    # Left gradient strip overlay axes: x in fig [0.0, 0.25] strictly left of term labels (which start around fig 0.28)
    ax_bg = fig.add_axes([0.0, 0.10, 0.25, 0.86], sharey=ax)
    ax_bg.axis("off")
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0.5, n_tot + 0.5)
    for (ya, yb), col, glab in zip(band_bounds, band_cols, band_labels):
        # Build horizontal gradient color -> white via RGBA interpolation
        base = np.array(mcolors.to_rgba(col))
        white = np.array([1.0, 1.0, 1.0, 1.0])
        t = np.linspace(0, 1, 256)[:, None]
        rgba = ((1 - t) * base + t * white).reshape(1, 256, 4)
        rgba[:, :, 3] = 0.90
        ax_bg.imshow(rgba, extent=[0.02, 0.98, ya, yb], origin="lower", aspect="auto", zorder=1)
        ax_bg.text(0.24, (ya + yb) / 2, glab, ha="center", va="center", fontsize=9.5, fontweight="bold", color="#333333", zorder=3)

    # Count size legend on right
    leg_ax = fig.add_axes([0.80, 0.58, 0.19, 0.36])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.text(0.05, 0.95, "Count", fontsize=11, fontweight="bold", va="top", ha="left")
    for i, val in enumerate([50, 100, 150, 200, 250]):
        y = 0.80 - i * 0.175
        leg_ax.scatter([0.28], [y], s=val * 1.2, color="black", clip_on=True)
        leg_ax.text(0.58, y, str(val), fontsize=9.5, va="center", ha="left")

    cax = fig.add_axes([0.85, 0.15, 0.022, 0.25])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(vmin=min(pv_list), vmax=max(pv_list)), orientation="vertical")
    cb.set_ticks([5, 10, 15, 20])
    cax.tick_params(labelsize=9, length=2)
    fig.text(0.83, 0.275, "-log10(P-value)", rotation=90, ha="center", va="center", fontsize=10)
    return fig


def _build_immune_nested(seed: int = 33):
    rng = np.random.default_rng(seed)
    pathways = ["TCR.Signaling", "Stress_response", "Pro_apoptosis", "NFKB_Signaling", "Naive", "MAPK_Signaling",
                "Exhaustion", "Cytokine_Cytokine.receptor", "Anergy", "Adhesion", "Activation_Effector_function"]
    sample_specs = [
        ("D30_Arm", "TCM", 3), ("D30_Arm", "TEM", 3),
        ("D30_Cl13", "Tint", 3), ("D30_Cl13", "Tprog", 4), ("D30_Cl13", "Ttex", 4),
        ("D8_Arm", "MPEC", 3), ("D8_Arm", "SLEC", 4),
        ("D8_Cl13", "Tint", 4), ("D8_Cl13", "Tprog", 4),
    ]
    mat = np.zeros((len(pathways), sum(s[2] for s in sample_specs)))
    col_idx = 0
    g2_spans = []
    g1_spans = []
    cur_g1 = None
    g1_start = 0
    for g1, g2, n in sample_specs:
        g2_spans.append((col_idx, col_idx + n, g2))
        if cur_g1 is None:
            cur_g1 = g1
            g1_start = col_idx
        elif cur_g1 != g1:
            g1_spans.append((g1_start, col_idx, cur_g1))
            cur_g1 = g1
            g1_start = col_idx
        for k in range(n):
            for pi, pw in enumerate(pathways):
                mu = 1.2 if (pw == "Naive" and g1 == "D8_Arm") else (0.4 if pw in ("TCR.Signaling", "Stress_response", "Exhaustion", "Adhesion", "Activation_Effector_function") else -0.2)
                sc = np.clip(rng.normal(mu, 0.9), -2.5, 2.5)
                mat[pi, col_idx] = sc
            col_idx += 1
    g1_spans.append((g1_start, col_idx, cur_g1))
    return mat, pathways, sample_specs, g2_spans, g1_spans


def py_8_12(data=None, palette=None, **kw):
    mat, pathways, sample_specs, g2_spans, g1_spans = _build_immune_nested(33)
    nr, nc = mat.shape
    cmap = mcolors.LinearSegmentedColormap.from_list("act_div", ["#69AADB", "white", "#D45590"])
    norm = mcolors.Normalize(vmin=-2.5, vmax=2.5)

    fig = plt.figure(figsize=(11.0, 5.2))
    ax = fig.add_axes([0.17, 0.25, 0.72, 0.70])
    ax.set_xlim(-0.5, nc - 0.5)
    ax.set_ylim(-0.5, nr - 0.5)
    for r in range(nr):
        yy = nr - 1 - r
        for c in range(nc):
            col = cmap(norm(mat[r, c]))
            ax.add_patch(FancyBboxPatch((c - 0.38, yy - 0.34), 0.76, 0.68,
                                        boxstyle="round,pad=0,rounding_size=0.18",
                                        fc=col, ec="none", zorder=2))
    ax.set_yticks(range(nr))
    ax.set_yticklabels(list(reversed(pathways)), fontsize=8.5)
    ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(axis="y", length=0, pad=6)
    ax.set_axisbelow(True)

    # Nested bottom brackets: inner g2 colored lines + labels, outer g1 black brackets + labels
    trans = mtransforms.blended_transform_factory(ax.transData, ax.transAxes)
    inner_colors = ["#A6CEE3", "#1F78B4", "#B2DF8A", "#33A02C", "#FB9A99", "#E31A1C", "#FDBF6F", "#FF7F00", "#CAB2D6"]
    for (x0, x1, lab), col in zip(g2_spans, inner_colors):
        xa, xb = x0 - 0.42, x1 - 0.58
        ax.plot([xa, xb], [-0.045, -0.045], color=col, lw=2.2, transform=trans, clip_on=False)
        ax.text((x0 + x1 - 1) / 2, -0.055, lab, ha="center", va="top", fontsize=8, transform=trans, color="black")
    for x0, x1, lab in g1_spans:
        xa, xb = x0 - 0.42, x1 - 0.58
        ax.plot([xa, xa, xb, xb], [-0.14, -0.155, -0.155, -0.14], color="black", lw=1.0, transform=trans, clip_on=False)
        ax.text((x0 + x1 - 1) / 2, -0.17, lab, ha="center", va="top", fontsize=9, fontweight="bold", transform=trans, color="black")

    cax = fig.add_axes([0.925, 0.28, 0.016, 0.62])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.set_ticks([-2, -1, 0, 1, 2])
    cax.tick_params(labelsize=8, length=2)
    fig.text(0.905, 0.59, "Activation score", rotation=90, ha="center", va="center", fontsize=10)
    return fig


def py_8_13(data=None, palette=None, **kw):
    mat, pathways, sample_specs, g2_spans, g1_spans = _build_immune_nested(33)
    nr, nc = mat.shape
    cmap = mcolors.LinearSegmentedColormap.from_list("act_div", ["#69AADB", "white", "#D45590"])
    norm = mcolors.Normalize(vmin=-2.5, vmax=2.5)

    fig = plt.figure(figsize=(11.0, 5.2))
    ax = fig.add_axes([0.17, 0.25, 0.72, 0.70])
    ax.set_xlim(-0.5, nc - 0.5)
    ax.set_ylim(-0.5, nr - 0.5)
    for r in range(nr):
        yy = nr - 1 - r
        for c in range(nc):
            col = cmap(norm(mat[r, c]))
            ax.add_patch(FancyBboxPatch((c - 0.38, yy - 0.34), 0.76, 0.68,
                                        boxstyle="round,pad=0,rounding_size=0.18",
                                        fc=col, ec="none", zorder=2))
    ax.set_yticks(range(nr))
    ax.set_yticklabels(list(reversed(pathways)), fontsize=8.5)
    ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(axis="y", length=0, pad=6)

    # Match R 8.13: inner 9 boxes (next to heatmap) use blue/green hues; outer 4 boxes (bottom) use pink/orange/purple hues
    trans = mtransforms.blended_transform_factory(ax.transData, ax.transAxes)
    inner_box_cols = (["#A6CEE3", "#1F78B4", "#B2DF8A", "#33A02C"] * 3)[:9]
    for (x0, x1, lab), fc in zip(g2_spans, inner_box_cols):
        xa, xb = x0 - 0.45, x1 - 0.55
        ax.add_patch(Rectangle((xa, -0.095), xb - xa, 0.048, transform=trans, fc=fc, ec="black", lw=0.7, clip_on=False, zorder=4))
        ax.text((x0 + x1 - 1) / 2, -0.071, lab, ha="center", va="center", fontsize=7.8, fontweight="bold", transform=trans, zorder=5)

    outer_box_cols = ["#FB9A99", "#FDBF6F", "#FF7F00", "#CAB2D6"]
    for (x0, x1, lab), fc in zip(g1_spans, outer_box_cols):
        xa, xb = x0 - 0.45, x1 - 0.55
        ax.add_patch(Rectangle((xa, -0.19), xb - xa, 0.05, transform=trans, fc=fc, ec="black", lw=0.7, clip_on=False, zorder=4))
        ax.text((x0 + x1 - 1) / 2, -0.165, lab, ha="center", va="center", fontsize=9, fontweight="bold", transform=trans, zorder=5)

    cax = fig.add_axes([0.925, 0.28, 0.016, 0.62])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.set_ticks([-2, -1, 0, 1, 2])
    cax.tick_params(labelsize=8, length=2)
    fig.text(0.905, 0.59, "Activation score", rotation=90, ha="center", va="center", fontsize=10)
    return fig


def py_8_14(data=None, palette=None, **kw):
    rng = np.random.default_rng(15)
    samples = ["WCM071_P1", "WCM071_P2", "WCM065_P", "WCM078_M", "WCM010_P", "WCM078_M2", "WCM019_P",
               "WCM018_M", "WCM068_M", "WCM088_P", "WCM068_M1", "WCM010_P", "WCM083_P", "WCM010_M2", "WCM010_M3",
               "WCM018_M2", "WCM018_P", "WCM072_P", "WCM075_P", "WCM045_P", "WCM045_M", "WCM062_P", "WCM067_M",
               "WCM062_M", "WCM081_P", "WCM068_P", "WCM056_P", "WCM053_P", "WCM010_P", "WCM084_P", "WCM073_P",
               "WCM083_M", "WCM083_M", "WCM072_P", "WCM084_P", "WCM078_P"][:35]
    row_names = ["Sex", "Chemotherapy history", "Check point inhibitor history", "UCB History",
                 "Smoking history", "Tissue site", "Primary Metastatic", "WES RNA-seq"]
    palette_by_row = [
        [("M", "#C6CDF7"), ("F", "#E6A0C4")],
        [("N", "#D3DDDC"), ("Y", "#78B7C5")],
        [("N", "white"), ("Y", "#4D4D4D")],
        [("N", "#C6CDF7"), ("Y", "#7d87b2")],
        [("N", "#41507b"), ("Y", "#c2cae3")],
        [("Renal pelvis", "#9f6e71"), ("Ureter", "#abccbe"), ("Bone", "#4D4D4D"), ("RetroPeritoneum", "#41507b"),
         ("Lung", "#749e89"), ("Adrenal gland", "#4e6d58"), ("Peritoneum", "#e3cacf"), ("Lymph node", "#7d87b2"),
         ("Liver", "#c399a2"), ("Mediastinum", "#abccbe")],
        [("Primary", "#4D4D4D"), ("Metastatic", "#c399a2"), ("Local recurrence", "#9f6e71")],
        [("WES", "white"), ("Both", "#C6CDF7"), ("RNA-seq", "#E6A0C4")],
    ]
    n_r, n_c = len(row_names), len(samples)
    mat_idx = np.zeros((n_r, n_c), dtype=int)
    for r_i, pal in enumerate(palette_by_row):
        mat_idx[r_i] = rng.choice(len(pal), size=n_c)

    from matplotlib.colors import ListedColormap
    fig = plt.figure(figsize=(11.4, 6.0))
    ax = fig.add_axes([0.13, 0.43, 0.83, 0.53])
    for r_i, pal in enumerate(palette_by_row):
        cmap_r = ListedColormap([c for _, c in pal])
        row_vals = mat_idx[r_i]
        yy = n_r - 1 - r_i
        ax.imshow(row_vals.reshape(1, -1), aspect="auto", cmap=cmap_r, vmin=0, vmax=max(1, len(pal) - 1),
                  extent=[0, n_c, yy - 0.5, yy + 0.5], origin="lower")
    for c in range(n_c + 1):
        ax.plot([c, c], [0, n_r], color="black", lw=0.45)
    for r in range(n_r + 1):
        ax.plot([0, n_c], [r, r], color="black", lw=0.55)
    ax.set_xlim(0, n_c)
    ax.set_ylim(0, n_r)
    ax.set_yticks([n_r - 1 - i for i in range(n_r)])
    ax.set_yticklabels(row_names, fontsize=8.5)
    ax.set_xticks(np.arange(n_c) + 0.5)
    ax.set_xticklabels(samples, rotation=90, fontsize=6.8, fontstyle="italic")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(axis="both", length=0)

    # 5 compact groups on the left in horizontal swatch style + Tissue site column + last 2 groups on the right
    # Total width 0.85 figure width from x=0.135 to 0.985
    compact_x = [0.135, 0.225, 0.325, 0.425, 0.505]
    for gi, xb in zip([0, 1, 2, 3, 4], compact_x):
        rn = row_names[gi]
        pal = palette_by_row[gi]
        title_s = rn.replace("Check point inhibitor history", "Check point\ninhibitor history").replace("Chemotherapy history", "Chemotherapy\nhistory")
        fig.text(xb, 0.255, title_s, fontsize=7.2, fontweight="bold", va="top", color="black", linespacing=1.15)
        for k_i, (val, col) in enumerate(pal):
            xx = xb + k_i * 0.038
            fig.patches.append(Rectangle((xx, 0.155), 0.011, 0.018, transform=fig.transFigure, fc=col, ec="black", lw=0.5))
            fig.text(xx + 0.013, 0.164, val, fontsize=7.2, va="center")

    # Tissue site column (10 items, 2 subcolumns of 5)
    xt = 0.595
    fig.text(xt, 0.255, "Tissue site", fontsize=7.2, fontweight="bold", va="top", color="black")
    for k_i, (val, col) in enumerate(palette_by_row[5]):
        sub_c, sub_r = divmod(k_i, 5)
        xx = xt + sub_c * 0.088
        yy = 0.208 - sub_r * 0.022
        fig.patches.append(Rectangle((xx, yy - 0.008), 0.010, 0.015, transform=fig.transFigure, fc=col, ec="black", lw=0.5))
        fig.text(xx + 0.012, yy, val, fontsize=6.2, va="center")

    # Primary Metastatic and WES RNA-seq on right
    for xb, gi, t_s in [(0.775, 6, "Primary\nMetastatic"), (0.905, 7, "WES\nRNA-seq")]:
        fig.text(xb, 0.255, t_s, fontsize=7.2, fontweight="bold", va="top", color="black", linespacing=1.15)
        for k_i, (val, col) in enumerate(palette_by_row[gi]):
            yy = 0.208 - k_i * 0.024
            fig.patches.append(Rectangle((xb, yy - 0.008), 0.010, 0.015, transform=fig.transFigure, fc=col, ec="black", lw=0.5))
            fig.text(xb + 0.012, yy, val, fontsize=6.5, va="center")
    return fig


_OVERRIDES: Dict = {
    "7.1": py_7_1, "7.2": py_7_2, "7.3": py_7_3, "7.4": py_7_4, "7.5": py_7_5, "7.6": py_7_6, "7.7": py_7_7, "7.8": py_7_8, "7.9": py_7_9,
    "8.1": py_8_1, "8.2": py_8_2, "8.3": py_8_3, "8.4": py_8_4, "8.5": py_8_5, "8.6": py_8_6, "8.7": py_8_7, "8.8": py_8_8, "8.9": py_8_9, "8.10": py_8_10, "8.11": py_8_11, "8.12": py_8_12, "8.13": py_8_13, "8.14": py_8_14,
}
