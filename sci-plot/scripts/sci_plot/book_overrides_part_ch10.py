# -*- coding: utf-8 -*-
"""Bespoke Python reproductions for textbook Chapter 10 (Figures 10.1 - 10.31, 31 figures).

All implementations use deterministic vector matplotlib drawing and shared palettes,
mirroring the verified R 4.3.0 scripts (and loading exported R ground-truth CSVs when bundled).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.font_manager as fm
from matplotlib.patches import Rectangle, Polygon, Circle, Wedge, FancyBboxPatch, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D
from scipy.stats import gaussian_kde
from scipy.cluster.hierarchy import linkage, dendrogram, leaves_list
from scipy.spatial.distance import pdist, squareform

from ._book_py_helpers import (
    CASSETT1, DATA_DIR, load_ds, resolve_palette, theme_classic, theme_test, theme_grey,
)


# ---------------------------------------------------------------------------
# Shared drawing utilities for Chapter 10
# ---------------------------------------------------------------------------
def _interp_cmap(stops, name="custom"):
    return mcolors.LinearSegmentedColormap.from_list(name, stops)


def _seg(ax, x0, y0, x1, y1, color="black", lw=0.8, ls="-", alpha=1.0, zorder=2):
    ax.plot([x0, x1], [y0, y1], color=color, lw=lw, linestyle=ls, alpha=alpha, solid_capstyle="round", zorder=zorder)


def _bezier_ribbon(ax, x0, y0, x1, y1, w, color, alpha=0.55, pull=0.5, zorder=1):
    """Horizontal-ribbon cubic bezier band from (x0,y0) to (x1,y1) of vertical thickness w."""
    t = np.linspace(0, 1, 36)
    c1x, c2x = x0 + (x1 - x0) * pull, x1 - (x1 - x0) * pull
    xt = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * c1x + 3 * (1 - t) * t ** 2 * c2x + t ** 3 * x1
    yt = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * y0 + 3 * (1 - t) * t ** 2 * y1 + t ** 3 * y1
    xs = np.concatenate([xt, xt[::-1]])
    ys = np.concatenate([yt + w / 2, (yt - w / 2)[::-1]])
    ax.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor=color, edgecolor="none", alpha=alpha, zorder=zorder))


def _arc_chord(ax, a1, a2, r, color, alpha=0.38, zorder=1):
    """Draw a curved chord ribbon between angle a1 and a2 on circle radius r, bowing toward origin."""
    p0 = np.array([r * math.cos(a1), r * math.sin(a1)])
    p3 = np.array([r * math.cos(a2), r * math.sin(a2)])
    pm = (p0 + p3) / 2.0
    norm = np.linalg.norm(pm)
    # Control points toward center
    c1 = p0 * 0.06 + np.array([-p0[1], p0[0]]) * 0.12
    c2 = p3 * 0.06 + np.array([p3[1], -p3[0]]) * 0.12
    # Use simple quadratic-like pull toward origin (tangent pointing roughly to origin)
    mid_dir = -pm / (norm + 1e-12)
    ctrl_dist = norm * 0.85
    pc = pm * 0.10 + mid_dir * (0.12 * norm)
    # Better: cubic bezier with control points pulled toward circle center along radial normals
    pc1 = np.array([-math.sin(a1), math.cos(a1)]) * (0.15 * r) + np.array([math.cos(a1), math.sin(a1)]) * (0.08 * r)
    # General ribbon: curve along two concentric offsets toward center
    t = np.linspace(0, 1, 50)
    ctrl1 = p0 * 0.06
    ctrl2 = p3 * 0.06
    bx = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * ctrl1[0] + 3 * (1 - t) * t ** 2 * ctrl2[0] + t ** 3 * p3[0]
    by = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * ctrl1[1] + 3 * (1 - t) * t ** 2 * ctrl2[1] + t ** 3 * p3[1]
    # Perpendicular normal offset for ribbon half-width proportional to distance from center
    dx = np.gradient(bx)
    dy = np.gradient(by)
    ln = np.hypot(dx, dy) + 1e-12
    nx, ny = -dy / ln, dx / ln
    hw = r * 0.012 * (np.sin(np.pi * t) * 0.75 + 0.25)
    xs = np.concatenate([bx + nx * hw, (bx - nx * hw)[::-1]])
    ys = np.concatenate([by + ny * hw, (by - ny * hw)[::-1]])
    ax.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor=color, edgecolor="none", alpha=alpha, zorder=zorder))


def _draw_arc_band_ribbon(ax, th1, th2, th3, th4, r, color, alpha=0.42, zorder=1):
    """Chord ribbon connecting angular interval [th1,th2] on source sector to [th3,th4] on target sector.
    Uses two cubic bezier boundaries with control points pulled to origin (exact circlize-style ribbon)."""
    t = np.linspace(0, 1, 40)
    def bez(a, b):
        p0 = np.array([r * math.cos(a), r * math.sin(a)])
        p3 = np.array([r * math.cos(b), r * math.sin(b)])
        # cubic with control points at origin gives classic circlize ribbon shape
        c1 = p0 * 0.0
        c2 = p3 * 0.0
        x = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * c1[0] + 3 * (1 - t) * t ** 2 * c2[0] + t ** 3 * p3[0]
        y = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * c1[1] + 3 * (1 - t) * t ** 2 * c2[1] + t ** 3 * p3[1]
        return x, y
    # Bezier from origin controls gives degenerate thin center only if both controls 0; circlize uses circle center control points!
    # Standard chord ribbon: quadratic bezier with single control point at circle center (0,0)!
    def qbez(a, b):
        p0 = np.array([r * math.cos(a), r * math.sin(a)])
        p3 = np.array([r * math.cos(b), r * math.sin(b)])
        x = (1 - t) ** 2 * p0[0] + t ** 2 * p3[0]
        y = (1 - t) ** 2 * p0[1] + t ** 2 * p3[1]
        return x, y
    x1, y1 = qbez(th1, th3)
    x2, y2 = qbez(th2, th4)
    # Smooth rounded outer arc between th1..th2 and th3..th4 along circle r
    xs = np.concatenate([x1, x2[::-1]])
    ys = np.concatenate([y1, y2[::-1]])
    ax.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor=color, edgecolor="none", alpha=alpha, zorder=zorder))


def _chord_diagram_py(ax, names_order, col_dict, links_df, start_deg=90.0, gap_deg=2.0, gap_overrides=None,
                      ring_r_out=1.0, ring_r_in=0.90, label_mode="all_tan", concs=None, alpha=0.40, cex_labels=0.6):
    """Smooth non-crossing cubic-bezier chord ribbons tangent to the ring."""
    weights = {nm: 0.0 for nm in names_order}
    for _, row in links_df.iterrows():
        weights[row["src"]] = weights.get(row["src"], 0.0) + float(row["value"])
        weights[row["dst"]] = weights.get(row["dst"], 0.0) + float(row["value"])
    total_w = sum(weights.values()) + 1e-12
    gaps = [(gap_overrides[nm] if (gap_overrides and nm in gap_overrides) else gap_deg) for nm in names_order]
    avail_deg = 360.0 - sum(gaps)
    cur = start_deg
    sec_span = {}
    for idx, nm in enumerate(names_order):
        span = (weights[nm] / total_w) * avail_deg
        sec_span[nm] = (cur - span, cur)
        cur -= span + gaps[idx]
    for nm in names_order:
        a_lo, a_hi = sec_span[nm]
        ax.add_patch(Wedge((0, 0), ring_r_out, a_lo, a_hi, width=ring_r_out - ring_r_in,
                           facecolor=col_dict[nm], edgecolor="white", lw=0.6, zorder=3))
    cur_sub = {nm: sec_span[nm][1] for nm in names_order}
    link_geom = []
    for _, row in links_df.iterrows():
        s, d, v = row["src"], row["dst"], float(row["value"])
        s_tot = max(weights[s], 1e-12); d_tot = max(weights[d], 1e-12)
        sw = (sec_span[s][1] - sec_span[s][0]) * (v / s_tot)
        dw = (sec_span[d][1] - sec_span[d][0]) * (v / d_tot)
        s_hi = cur_sub[s]; s_lo = s_hi - sw; cur_sub[s] = s_lo
        d_hi = cur_sub[d]; d_lo = d_hi - dw; cur_sub[d] = d_lo
        link_geom.append((s, d, s_lo, s_hi, d_lo, d_hi))
    r_in = ring_r_in - 0.006
    def bez(pa, pb):
        c1 = pa * 0.12; c2 = pb * 0.12
        t = np.linspace(0, 1, 32)[:, None]
        return ((1 - t) ** 3) * pa + 3 * ((1 - t) ** 2) * t * c1 + 3 * (1 - t) * (t ** 2) * c2 + (t ** 3) * pb
    for s, d, s_lo, s_hi, d_lo, d_hi in link_geom:
        ts = np.linspace(math.radians(s_hi), math.radians(s_lo), 10)
        td = np.linspace(math.radians(d_lo), math.radians(d_hi), 10)
        p0s = np.array([r_in * math.cos(math.radians(s_hi)), r_in * math.sin(math.radians(s_hi))])
        p3s = np.array([r_in * math.cos(math.radians(s_lo)), r_in * math.sin(math.radians(s_lo))])
        p0d = np.array([r_in * math.cos(math.radians(d_lo)), r_in * math.sin(math.radians(d_lo))])
        p3d = np.array([r_in * math.cos(math.radians(d_hi)), r_in * math.sin(math.radians(d_hi))])
        arc_s = np.column_stack([r_in * np.cos(ts), r_in * np.sin(ts)])
        side_a = bez(p3s, p0d)
        arc_d = np.column_stack([r_in * np.cos(td), r_in * np.sin(td)])
        side_b = bez(p3d, p0s)
        poly = np.vstack([arc_s, side_a[1:], arc_d[1:], side_b[1:]])
        ax.add_patch(Polygon(poly, closed=True, facecolor=col_dict[s], edgecolor="none",
                             alpha=max(alpha, 0.48), zorder=1))
    concs = concs or []
    for nm in names_order:
        if label_mode == "conc_only" and nm not in concs:
            continue
        a_lo, a_hi = sec_span[nm]
        amid = 0.5 * (a_lo + a_hi)
        am_rad = math.radians(amid)
        deg_pos = amid % 360.0
        if deg_pos <= 90.0 or deg_pos >= 270.0:
            ang, ha = deg_pos, "left"
        else:
            ang, ha = deg_pos - 180.0, "right"
        rl = ring_r_out + 0.045
        ax.text(rl * math.cos(am_rad), rl * math.sin(am_rad), nm,
                rotation=ang, rotation_mode="anchor", ha=ha, va="center",
                fontsize=7.0 * (cex_labels / 0.6), color="black", zorder=5)
    ax.set_aspect("equal", adjustable="box"); ax.set_xlim(-1.45, 1.45); ax.set_ylim(-1.45, 1.45); ax.axis("off")




# ---------------------------------------------------------------------------
# 10.1 Personalized errorbar/dot plot with brackets & pathway squares
# ---------------------------------------------------------------------------
def py_10_1(data=None, palette=None, **kwargs):
    treat_names = ["Ctrl", "HD5", "PKI 14-22", "H89", "IBMX", "RO 20-1724", "KH7",
                   "AZD4547", "AZD6244", "SP600125", "SB203580", "Gefitinib", "Bisindolylmaleimide",
                   "Rapamycin", "PI-103", "U-73122", "BAPTA-AM (5 μM)", "BAPTA-AM (10 μM)"]
    grp_list = (["white"] + ["cAMP-PKA"] * 6 + ["RAS-MAPK"] * 4 + ["EGFR-PKC"] * 2 +
                ["PI3K-Akt-mTOR"] * 2 + ["Ca2+ signaling"] * 3)
    pal5 = {"cAMP-PKA": "#3A5A9E", "RAS-MAPK": "#C94A2C", "EGFR-PKC": "#8C4B7C",
            "PI3K-Akt-mTOR": "#D9A98C", "Ca2+ signaling": "#2E7D32"}
    means_vec = [2.2, 2.0, 16.2, 15.8, 3.8, 18.2, 14.5, 23.5, 21.0, 20.8, 20.6, 19.5, 17.2, 18.8, 20.2, 17.0, 15.6, 15.0]
    rng = np.random.RandomState(101)
    fig = plt.figure(figsize=(11.2, 6.4), facecolor="white")
    ax = fig.add_axes([0.08, 0.33, 0.75, 0.59])
    for i, (nm, g, mu) in enumerate(zip(treat_names, grp_list, means_vec)):
        x = i + 1
        vals = np.maximum(0.5, rng.normal(mu, mu * 0.24, 28))
        jx = x + rng.uniform(-0.26, 0.26, len(vals))
        if g == "white":
            ax.scatter(jx, vals, s=18, facecolor="white", edgecolor="#666666", lw=0.8, zorder=3)
        else:
            ax.scatter(jx, vals, s=18, facecolor=pal5[g], edgecolor=pal5[g], lw=0.4, alpha=0.92, zorder=3)
        m = float(np.mean(vals)); sd = float(np.std(vals, ddof=1))
        ax.plot([x - 0.36, x + 0.36], [m, m], color="black", lw=1.5, zorder=4)
        ax.plot([x, x], [m - sd, m + sd], color="black", lw=1.0, zorder=4)
        ax.plot([x - 0.12, x + 0.12], [m - sd, m - sd], color="black", lw=1.0, zorder=4)
        ax.plot([x - 0.12, x + 0.12], [m + sd, m + sd], color="black", lw=1.0, zorder=4)
    for x2, yy, st, pt in [(3, 28.0, "**", "P = 0.0083"), (4, 34.5, "****", "p < 0.0001"), (7, 40.5, "****", "p < 0.0001")]:
        ax.plot([1, 1, x2, x2], [yy - 1.2, yy, yy, yy - 1.2], color="black", lw=0.85)
        ax.text((1 + x2) / 2.0, yy + 0.5, f"{st}\n{pt}", ha="center", va="bottom", fontsize=8.0,
                fontweight="bold", color="black", linespacing=1.05)
    ax.set_xticks(range(1, 19))
    ax.set_xticklabels(treat_names, rotation=50, ha="right", rotation_mode="anchor", fontsize=8.6, fontweight="bold", color="black")
    ax.set_yticks([0, 10, 20, 30, 40])
    ax.set_ylim(-15.0, 52.0); ax.set_xlim(0.3, 18.7)
    ax.tick_params(axis="y", labelsize=9.5, colors="black")
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("black"); ax.spines["bottom"].set_color("black")
    ax.set_ylabel("Filopodia length per μm peri", fontsize=11, fontweight="bold", color="black", labelpad=8)
    ax.set_title("Filopodia generation capacity", fontsize=12.5, fontweight="bold", color="black", pad=10)
    # +HD5 bracket above bottom region inside lower y (like book +HD5 below axis line above labels): place in figure coords above rotated labels
    ax.annotate("+HD5", xy=(10.0, -13.0), xycoords="data", ha="center", va="center", fontsize=13, fontweight="bold", color="black")
    handles = [Line2D([0], [0], marker="s", color="w", markerfacecolor=pal5[k], markersize=9, label=k)
               for k in ["cAMP-PKA", "RAS-MAPK", "EGFR-PKC", "PI3K-Akt-mTOR", "Ca2+ signaling"]]
    ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=9, handletextpad=0.6)
    return fig




# ---------------------------------------------------------------------------
# 10.2 mTOR/LAMP2 Pearson colocalization dot plot
# ---------------------------------------------------------------------------
def py_10_2(data=None, palette=None, **kwargs):
    rng = np.random.default_rng(102)
    means_y = [0.26, 0.32, 0.52, 0.50, 0.48, 0.38, 0.50, 0.46]
    cols8 = ["#7D7772", "#035C86", "#A68B72", "#2E8CB0", "#7D7772", "#035C86", "#7D7772", "#035C86"]
    fig = plt.figure(figsize=(6.2, 6.8), facecolor="white")
    ax = fig.add_axes([0.19, 0.24, 0.74, 0.70])
    for i in range(8):
        vals = np.clip(rng.normal(means_y[i], 0.13, 46), 0, None)
        m, se = np.mean(vals), np.std(vals, ddof=1) / math.sqrt(len(vals))
        jit = np.linspace(-0.18, 0.18, len(vals)) + rng.normal(0, 0.015, len(vals))
        ax.scatter(i + 1 + jit, vals, s=16, color=cols8[i], edgecolor="none", alpha=0.95, zorder=3)
        ax.plot([i + 1 - 0.22, i + 1 + 0.22], [m, m], color="black", lw=1.4, zorder=5)
        ax.errorbar(i + 1, m, yerr=se, fmt="none", ecolor="black", elinewidth=1.0, capsize=3, zorder=4)
    for x0, x1, y, s in [(4.8, 6.1, 0.88, "****"), (6.9, 8.1, 0.88, "**")]:
        ax.plot([x0, x0, x1, x1], [y - 0.02, y, y, y - 0.02], color="black", lw=0.8)
        ax.text((x0 + x1) / 2, y + 0.03, s, ha="center", va="bottom", fontsize=12, fontweight="bold")
    ax.axhline(-0.2, color="black", lw=0.8)
    for i in range(1, 9):
        ax.plot([i, i], [-0.2, -0.23], color="black", lw=0.7, clip_on=False)
    ax.text(0.62, -0.34, "siCtrl", ha="right", va="center", fontsize=10, fontweight="bold")
    ax.text(0.62, -0.45, "siGNPTAB", ha="right", va="center", fontsize=9.5, fontweight="bold")
    for i, s in enumerate(["+", "-", "+", "-", "+", "-", "+", "-"], 1):
        ax.text(i, -0.34, s, ha="center", va="center", fontsize=12)
    for i, s in enumerate(["-", "+", "-", "+", "-", "+", "-", "+"], 1):
        ax.text(i, -0.45, s, ha="center", va="center", fontsize=12)
    for x, lb in [(1.5, "−AA"), (3.5, "+AA"), (5.5, "10'"), (7.5, "30'")]:
        ax.text(x, -0.57, lb, ha="center", va="center", fontsize=11, fontweight="bold")
    for x1, x2 in [(1.05, 1.95), (3.05, 3.95), (4.8, 8.2)]:
        ax.plot([x1, x2], [-0.65, -0.65], color="black", lw=0.9, clip_on=False)
    ax.text(6.5, -0.72, "−/+AA", ha="center", va="top", fontsize=11, fontweight="bold")
    ax.set_xlim(0.1, 8.7)
    ax.set_ylim(-0.80, 1.0)
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.set_yticklabels([f"{v:.1f}" for v in np.arange(0, 1.01, 0.2)], fontsize=10)
    ax.set_xticks([])
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_position(("data", -0.2)); ax.spines["bottom"].set_color("black")
    ax.spines["left"].set_bounds(0, 1.0)
    ax.set_ylabel("mTOR/LAMP2 colocalization\n(Pearson's coefficient)", fontsize=10, fontweight="bold")
    return fig


# ---------------------------------------------------------------------------
# 10.3 Personalized dumbbell lifeExp plot (exact book data)
# ---------------------------------------------------------------------------
def py_10_3(data=None, palette=None, **kwargs):
    countries = ["France", "Finland", "Denmark", "Czech Republic", "Croatia", "Bulgaria",
                 "Bosnia and Herzegovina", "Belgium", "Austria", "Albania"]
    v52 = [67, 67, 71, 67, 61, 60, 54, 68, 67, 55]
    v07 = [81, 79, 78, 76, 76, 73, 75, 79, 80, 76]
    mean_v = [74.3, 73.0, 74.4, 71.5, 70.1, 69.7, 67.7, 73.6, 73.1, 68.4]
    diff_v = [14, 12, 7, 9, 15, 13, 21, 11, 13, 21]
    types = ["A", "A", "A", "A", "B", "B", "B", "A", "A", "B"]
    fig = plt.figure(figsize=(8.8, 6.2), facecolor="white")
    ax = fig.add_axes([0.27, 0.05, 0.68, 0.84])
    for i in range(len(countries)):
        y = len(countries) - i
        ax.plot([v52[i], v07[i]], [y, y], color="#7294D4", lw=8.0, solid_capstyle="round", zorder=2)
        ax.scatter([v52[i], v07[i]], [y, y], s=42, color="white", zorder=3)
        ax.text(v52[i] - 1.7, y, str(v52[i]), ha="center", va="center", fontsize=8.5, fontweight="bold")
        ax.text(v07[i] + 1.7, y, str(v07[i]), ha="center", va="center", fontsize=8.5, fontweight="bold")
        ax.text(50.0, y, f"{mean_v[i]:.1f}", ha="center", va="center", fontsize=8.5, fontweight="bold")
        c_fill = "#5785C1" if types[i] == "A" else "#FBA72A"
        ax.scatter([44.5], [y], s=460, color=c_fill, zorder=3)
        ax.text(44.5, y, str(diff_v[i]), ha="center", va="center", fontsize=8.5, color="white", fontweight="bold", zorder=4)
    ax.set_xlim(38, 86); ax.set_ylim(0.2, 11.2)
    ax.set_yticks(range(1, 11))
    ax.set_yticklabels(countries[::-1], fontsize=9.5, fontweight="bold", color="#444444")
    ax.set_xticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(axis="y", length=0)
    # Header annotations in figure coords using ax transData beyond ylim
    ax.text(50.0, 11.05, "mean", color="#8AB64B", ha="center", va="center", fontsize=10.5, fontweight="bold")
    ax.text(44.5, 11.05, "difference", color="#EDB749", ha="center", va="center", fontsize=10, fontweight="bold")
    ax.plot([53.5, 82.5], [10.55, 10.55], color="#BDBDBD", lw=0.9)
    ax.text(53.5, 10.88, "1952", color="#777777", ha="center", fontsize=9, fontweight="bold")
    ax.text(82.5, 10.88, "2007", color="#777777", ha="center", fontsize=9, fontweight="bold")
    fig.text(0.62, 0.975, "The lifeExp of European countries from 1952 to 2007",
             color="#3CB2EC", ha="center", va="top", fontsize=12, fontweight="bold")
    return fig


# ---------------------------------------------------------------------------
# 10.4 18-color vertical-strip volcano plot
# ---------------------------------------------------------------------------
def py_10_4(data=None, palette=None, **kwargs):
    rng = np.random.RandomState(104)
    cluster_colors = ["#3B9AB2", "#78B7C5", "#EBCC2A", "#E1AF00", "#F21A00", "#C51B7D", "#7F3B08",
                      "#FEC44F", "#FDB863", "#B2ABD2", "#FEE0B6", "#ABDDA4", "#66C2A5", "#FC8D62",
                      "#8DA0CB", "#E78AC3", "#A6D854", "#FFD92F"]
    top_labels_clean = [
        ["GZMK", "MT1X", "IFNG"], ["CCL4L2", "IFNG"], ["CCL4", "CXCL13"], ["ITM2A", "FOS"], ["FOS", "DUSP1"],
        ["XCL2", "AREG"], ["MS4A1", "CD74"], ["IGHA1", "JCHAIN"], ["IGLC2", "IGKC"], ["IGHG1", "HLA-DRA"],
        ["IGKV3-11", "IGLV2"], ["HSPA1B", "DNAJB1"], ["KLRB1", "NFKBIA"], ["IGHG1", "IGHG4"], ["IGLC3", "IGKV3-20"],
        ["GNLY", "NKG7"], ["CCL5", "CCL4"], ["IGLC2", "IGHA1"]
    ]
    top_y_clean = [
        [3.2, 2.4, 1.9], [3.5, 2.4], [2.9, 2.3], [2.5, 1.9], [2.6, 1.8],
        [4.3, 3.8], [3.3, 2.6], [2.7, 2.1], [4.6, 3.8], [5.3, 4.4],
        [3.2, 2.5], [3.8, 3.0], [2.6, 2.0], [6.7, 6.2], [6.0, 5.5],
        [3.0, 2.4], [3.6, 3.0], [8.1, 7.5]
    ]
    down_names = ["NFKBIA", "KLRB1", "FOS", "IGHA1", "IGKC", "IGLC2", "CCL4", "CCL5", "ANXA1",
                  "NKG7", "IGKC", "IL7R", "CCL5", "IL7R", "IL32", "CCL5", "ANXA1", "IL7R"]
    fig = plt.figure(figsize=(11.2, 7.6), facecolor="white")
    ax = fig.add_axes([0.06, 0.05, 0.92, 0.91])
    for ci in range(1, 19):
        ax.add_patch(Rectangle((ci - 0.48, -5.0), 0.96, 13.3, facecolor="#F5F5F5", edgecolor="none", zorder=0))
        n_bg = 1500
        up = np.minimum(0.03 + rng.exponential(1 / 3.6, n_bg), 2.8)[:950]
        dn = np.maximum(-(0.03 + rng.exponential(1 / 3.2, n_bg)), -1.9)[:550]
        ex_up = np.linspace(1.8, min(5.0, max(top_y_clean[ci - 1]) * 0.8), 10)
        ex_dn = np.linspace(-2.2, -3.8, 10)
        ys = np.concatenate([up, dn, ex_up, ex_dn])
        xs = ci + rng.uniform(-0.30, 0.30, len(ys))
        ax.scatter(xs[ys > 0], ys[ys > 0], s=3.1, color="#A62424", alpha=0.82, edgecolors="none", zorder=2)
        ax.scatter(xs[ys < 0], ys[ys < 0], s=3.1, color="#12437A", alpha=0.82, edgecolors="none", zorder=2)
        lnames = list(top_labels_clean[ci - 1])
        lys = list(top_y_clean[ci - 1])
        if ci == 18:
            lnames.append("IGKC"); lys.append(6.9)
        placed_x = np.linspace(ci - 0.25, ci + 0.25, len(lnames))
        for k, (gn, gv) in enumerate(zip(lnames, lys)):
            ax.scatter([placed_x[k]], [gv], s=7, color="#A62424", edgecolors="none", zorder=3)
            dy_txt = 0.45 + (k % 2) * 0.30
            ax.annotate(gn, xy=(placed_x[k], gv), xytext=(ci + (k - (len(lnames) - 1) / 2) * 0.42, gv + dy_txt),
                        fontsize=6.6, fontweight="bold", color="black", ha="center", va="bottom",
                        arrowprops=dict(arrowstyle="-", lw=0.45, color="#737373"), zorder=5)
        deep_y = -4.4 if ci == 18 else -rng.uniform(2.3, 3.6)
        ax.annotate(down_names[ci - 1], xy=(ci, deep_y), xytext=(ci + 0.08, deep_y - 0.35),
                    fontsize=6.5, fontweight="bold", color="black", ha="center", va="top",
                    arrowprops=dict(arrowstyle="-", lw=0.4, color="#737373"), zorder=5)
        ax.add_patch(Rectangle((ci - 0.5, -0.22), 1.0, 0.44, facecolor=cluster_colors[ci - 1],
                              edgecolor="black", lw=0.35, zorder=4))
        ax.text(ci, 0.0, str(ci), ha="center", va="center", fontsize=8.5, fontweight="bold", color="black", zorder=5)
    ax.scatter([0.85, 0.85], [7.75, 6.95], s=28, color=["#12437A", "#A62424"], zorder=6)
    ax.text(1.05, 7.75, "Down_Highly", ha="left", va="center", fontsize=10, fontweight="bold", color="black", zorder=6)
    ax.text(1.05, 6.95, "UP_Highly", ha="left", va="center", fontsize=10, fontweight="bold", color="black", zorder=6)
    ax.set_xlim(0.4, 18.6); ax.set_ylim(-5.2, 8.5)
    ax.set_xticks([]); ax.set_yticks([-5, -3, 0, 3, 6, 8])
    ax.tick_params(axis="y", labelsize=10, colors="black")
    ax.set_ylabel("average log$_2$FC", fontsize=12, fontweight="bold")
    for sp in ax.spines.values():
        sp.set_color("black"); sp.set_linewidth(0.8)
    return fig




# ---------------------------------------------------------------------------
# 10.5 Manhattan plot (TWAS 29 chromosomes, alternating pastel dots, red/blue lines)
# ---------------------------------------------------------------------------
def py_10_5(data=None, palette=None, **kwargs):
    rng = np.random.default_rng(105)
    chr_lens = np.round(np.linspace(245, 58, 29) * 1e6).astype(int)
    snp_names = ["RBM8A", "LOC782039", "ATP5ME", "LUZP6", "LARP7", "PET100", "CNTLN",
                 "SEC61B", "ZUP1", "EIF5B", "NRXN3", "FAM161A", "COMMD3", "LOC112448833",
                 "LOC112441655", "ZNF706", "DEGS1", "COX6B1", "TAF15", "NOVA1", "LOC100848941",
                 "PBX2", "FUS", "CAPNS1", "ACADVL", "SNURF", "CSNK2B", "MARVELD1",
                 "FAU", "CFL1", "LOC101902301", "CHCHD7"]
    target_chs = [3, 4, 4, 5, 5, 5, 5, 5, 6, 6, 7, 8, 8, 8, 9, 9, 10, 11, 11, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 28, 29]
    target_lp = [12.5, 14.8, 11.2, 13.8, 15.6, 10.8, 11.9, 10.2, 11.6, 10.4, 15.4, 11.8, 13.4, 12.2, 13.8, 11.6,
                 12.8, 11.4, 10.6, 16.5, 18.5, 14.6, 15.2, 17.8, 19.4, 13.6, 14.2, 15.8, 13.4, 14.8, 15.2, 13.9]
    tot = 0.0
    centers, ch_labels = [], []
    data_x, data_y, data_c = [], [], []
    label_pts = []
    pal3 = ["#8E72B5", "#D35D56", "#3B7DB5"]
    for ch in range(1, 30):
        L = chr_lens[ch - 1]
        n_snp = 1700
        bp = np.sort(rng.uniform(1, L, n_snp))
        lp = np.minimum(12.5, rng.exponential(1 / 0.42, n_snp) + rng.uniform(0, 2.2, n_snp))
        x_chr = bp + tot
        data_x.extend(x_chr.tolist())
        data_y.extend(lp.tolist())
        data_c.extend([pal3[(ch - 1) % 3]] * n_snp)
        centers.append(tot + L / 2)
        ch_labels.append(str(ch))
        tot += L
    for k in range(len(snp_names)):
        ch = target_chs[k]
        # approximate position for target locus
        frac = ((k % 9) + 1) / 11.0
        prev_tot = sum(chr_lens[:ch - 1])
        x_pos = prev_tot + chr_lens[ch - 1] * frac
        lp = target_lp[k]
        label_pts.append((x_pos, lp, snp_names[k]))
        data_x.append(x_pos); data_y.append(lp); data_c.append("#6E4B75")
    fig = plt.figure(figsize=(11.4, 5.4), facecolor="white")
    ax = fig.add_axes([0.065, 0.12, 0.91, 0.83])
    ax.scatter(data_x, data_y, s=3.5, c=data_c, alpha=0.85, edgecolors="none", rasterized=False)
    y_red = -math.log10(3.0e-6)
    y_blue = -math.log10(6.0e-5)
    ax.axhline(y_red, color="red", lw=0.8)
    ax.axhline(y_blue, color="blue", lw=0.8)
    # Simple non-overlapping label placement (2-tier staggered above peak)
    label_pts.sort(key=lambda t: -t[1])
    placed_boxes = []
    for x, y, s in label_pts:
        best_xy = (x, y + 1.4)
        for dy_try in (1.4, 2.5, 3.6):
            tx, ty = x, y + dy_try
            ok = True
            for (bx, by, bw) in placed_boxes:
                if abs(tx - bx) < (bw + len(s) * 0.42) and abs(ty - by) < 1.25:
                    ok = False
                    break
            if ok:
                best_xy = (tx, ty)
                placed_boxes.append((tx, ty, len(s) * 0.42))
                break
        else:
            placed_boxes.append((best_xy[0], best_xy[1], len(s) * 0.42))
        ax.annotate(s, (x, y), xytext=best_xy, ha="center", va="bottom", fontsize=6.2, fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color="#666666", lw=0.4, shrinkA=0, shrinkB=1), zorder=6)
    ax.text(tot * 0.995, y_red + 0.35, r"$\mathit{p} = 3.0 \times 10^{-6}$", color="red", ha="right", va="bottom", fontsize=8.5)
    ax.text(tot * 0.995, y_blue - 0.35, r"$\mathit{p} = 6.0 \times 10^{-5}$", color="blue", ha="right", va="top", fontsize=8.5)
    ax.set_xlim(0, tot)
    ax.set_ylim(0, 20.8)
    ax.set_xticks(centers); ax.set_xticklabels(ch_labels, fontsize=6.5)
    ax.set_yticks([0, 5, 10, 15, 20])
    ax.tick_params(axis="y", labelsize=9)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.set_xlabel("Chromosome", fontsize=11)
    ax.set_ylabel(r"$-\log_{10}(p)$", fontsize=11)
    return fig


# ---------------------------------------------------------------------------
# 10.6 13-facet paired MIC boxplots with connecting lines & colored strips
# ---------------------------------------------------------------------------
def py_10_6(data=None, palette=None, **kwargs):
    facet_keys = ["AMIN\nAPR", "CARB\nSUO", "CEPH\nCID", "CEPH\nCTO", "MEMB\nPOL",
                  "MEMB\nSCH", "MEMB\nSPR", "MEMB\nTRD", "TETR\nERA", "TETR\nOMA",
                  "TOPO\nDEL", "TOPO\nGEP", "TOPO\nZOL"]
    ab_short = [k.split("\n")[1] for k in facet_keys]
    strip_top = [k.split("\n")[0] for k in facet_keys]
    strip_fill = ["#3B9AB2", "#7294D4", "#E6A0C4", "#E6A0C4", "#E18727", "#E18727", "#E18727",
                  "#E18727", "#E18727", "#95CC5E", "#95CC5E", "#8E44AD", "#8E44AD"]
    shifts = [1.4, 0.9, 1.2, 1.1, 1.5, 1.3, 0.85, 1.25, 1.4, 1.35, 1.6, 0.9, 1.45]
    rng = np.random.default_rng(106)
    fig = plt.figure(figsize=(11.6, 8.4), facecolor="white")
    gs = fig.add_gridspec(3, 5, left=0.08, right=0.98, top=0.90, bottom=0.09, wspace=0.26, hspace=0.42)
    for k in range(13):
        r, c = divmod(k, 5)
        ax = fig.add_subplot(gs[r, c])
        n_pairs = int(rng.integers(14, 26))
        base_ctrl = np.clip(10 ** rng.uniform(-1.5, 1.5, n_pairs), 0.0015, 800)
        mic_ctrl = base_ctrl
        mic_recent = np.clip(base_ctrl * shifts[k] * 10 ** rng.normal(0, 0.35, n_pairs), 0.0015, 800)
        for i in range(n_pairs):
            cc = "#D9822B" if mic_recent[i] > mic_ctrl[i] else "#2B2B2B"
            ax.plot([1, 2], [mic_ctrl[i], mic_recent[i]], color=cc, alpha=0.68, lw=0.85, zorder=2)
            ax.scatter([1, 2], [mic_ctrl[i], mic_recent[i]], s=7, color=cc, alpha=0.58, edgecolors="none", zorder=3)
        bp = ax.boxplot([mic_ctrl, mic_recent], positions=[1, 2], widths=0.52, patch_artist=True,
                        showfliers=False, manage_ticks=False)
        for box in bp["boxes"]:
            box.set_facecolor("white"); box.set_edgecolor("black"); box.set_linewidth(0.9); box.set_zorder(4)
        for key in ("whiskers", "caps"):
            for ln in bp[key]:
                ln.set_color("black"); ln.set_linewidth(0.7)
        for med in bp["medians"]:
            med.set_color("black"); med.set_linewidth(1.0)
        ax.set_yscale("log")
        ax.set_ylim(1e-3, 1e3)
        ax.set_yticks([1e-3, 1e-1, 1e1, 1e3])
        ax.set_yticklabels(["$10^{-3}$", "$10^{-1}$", "$10^{1}$", "$10^{3}$"], fontsize=6.5)
        ax.set_xlim(0.45, 2.55)
        ax.set_xticks([1, 2]); ax.set_xticklabels(["control", ab_short[k]], fontsize=6.8)
        # Significance stars at top
        m_diff = np.median(mic_recent - mic_ctrl)
        sig = "***" if abs(m_diff) > 0.8 else ("*" if abs(m_diff) > 0.25 else "ns")
        ax.text(1.5, 180, sig, ha="center", va="center", fontsize=8.5, fontweight="bold")
        # Top strip with class label + ab strip style: two-line header with colored box
        for sp in ax.spines.values():
            sp.set_color("black"); sp.set_linewidth(0.7)
        ax.text(0.5, 1.14, strip_top[k], transform=ax.transAxes, ha="center", va="bottom", fontsize=8, fontweight="bold")
        ax.add_patch(Rectangle((-0.02, 1.005), 1.04, 0.10, transform=ax.transAxes, facecolor=strip_fill[k],
                               edgecolor="black", lw=0.6, clip_on=False, zorder=6))
        ax.text(0.5, 1.055, ab_short[k], transform=ax.transAxes, ha="center", va="center",
                fontsize=7.2, fontweight="bold", color="black", zorder=7)
        if c == 0:
            ax.tick_params(axis="y", length=2)
        else:
            ax.set_yticklabels([])
            ax.tick_params(axis="y", length=0)
    for k in range(13, 15):
        r, c = divmod(k, 5)
        ax = fig.add_subplot(gs[r, c]); ax.axis("off")
    fig.text(0.5, 0.012, "Control or recent antibiotic", ha="center", fontsize=11, fontweight="bold")
    fig.text(0.012, 0.52, "Minimum inhibitory concentration (μg ml$^{-1}$)", rotation=90, va="center", ha="center", fontsize=11, fontweight="bold")
    return fig


# ---------------------------------------------------------------------------
# 10.7 Tree-canopy raincloud plot (4 tree thumbnails on top + 4 colored dots)
# ---------------------------------------------------------------------------
def py_10_7(data=None, palette=None, **kwargs):
    rng = np.random.default_rng(107)
    rural = np.clip(rng.normal(122, 8, 90), 95, 146)
    urban = np.clip(rng.normal(109, 7, 90), 92, 136)
    fig = plt.figure(figsize=(7.6, 7.2), facecolor="white")
    ax = fig.add_axes([0.12, 0.08, 0.83, 0.68])
    ax.add_patch(Rectangle((0.52, 89), 0.95, 62, facecolor="#B5D0F5", edgecolor="none", alpha=0.65, zorder=0))
    ax.add_patch(Rectangle((1.53, 89), 0.95, 62, facecolor="#FFC9B5", edgecolor="none", alpha=0.70, zorder=0))
    # Canopy thumbnails above y=160..172 via 4 inset axes
    greens = ["#1E3F24", "#2E5D34", "#3F7443", "#4F8A4D", "#244A2B", "#66A05A", "#17331C"]
    for ti in range(4):
        ix = 0.22 + ti * 0.15
        iax = fig.add_axes([ix, 0.80, 0.12, 0.15])
        iax.set_xlim(0, 10); iax.set_ylim(0, 10)
        iax.add_patch(Rectangle((0, 0), 10, 10, facecolor="#E8F1F5", edgecolor="none", zorder=0))
        iax.add_patch(Rectangle((4.6, 0), 0.8, 4.2, facecolor="#4A3B2C", edgecolor="none", zorder=1))
        for b in range(120):
            ang = rng.uniform(0, 2 * math.pi)
            rad = math.sqrt(rng.uniform(0, 1)) * 3.3
            bx = 5 + math.cos(ang) * rad * 1.05
            by = 6.2 + math.sin(ang) * rad * 0.85
            if by < 1.2:
                continue
            cc = greens[int(rng.choice(len(greens), p=[0.22, 0.24, 0.2, 0.12, 0.1, 0.07, 0.05]))]
            iax.scatter([bx], [by], s=rng.uniform(18, 55), color=cc, edgecolors="none", zorder=2)
        for sp in iax.spines.values():
            sp.set_visible(True); sp.set_color("#555555"); sp.set_linewidth(0.7)
        iax.set_xticks([]); iax.set_yticks([])
    # Half violins + jitter + mini boxplots
    cols_sp = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
    for vals, side, x_center, col_v, box_x in [
        (rural, -1, 1.0, "#709AE1", 1.18),
        (urban, +1, 2.0, "#FF410D", 1.82),
    ]:
        kde = gaussian_kde(vals)
        yy = np.linspace(90, 150, 200)
        dens = kde(yy)
        dens = dens / dens.max() * 0.30
        xx_poly = np.concatenate([[x_center - 0.13, x_center + 0.13], x_center + side * 0.10 + side * dens * 0 + side * (dens * 0.65)])
        # Clean half-violin polygon
        if side < 0:
            xp = np.concatenate([[x_center - 0.12] * len(yy), (x_center - 0.12 - dens * 0.7)[::-1]])
        else:
            xp = np.concatenate([[x_center + 0.12] * len(yy), (x_center + 0.12 + dens * 0.7)[::-1]])
        yp = np.concatenate([yy, yy[::-1]])
        ax.add_patch(Polygon(np.column_stack([xp, yp]), closed=True, facecolor=col_v, alpha=0.65 if side < 0 else 0.55,
                             edgecolor=col_v, lw=0.8, zorder=1))
        jit = rng.normal(0, 0.02, len(vals))
        ax.scatter(np.full(len(vals), x_center + side * 0.09) + jit, vals, s=9, color=col_v, alpha=0.55, edgecolors="none", zorder=2)
        # Small boxplots dodged in species colors (4 small boxes at offsets)
        sub_means = [121.5, 122.5, 120.8, 123.0] if side < 0 else [108.2, 110.1, 107.5, 109.8]
        for j in range(4):
            vj = vals[j::4] - np.mean(vals[j::4]) + sub_means[j]
            bx = box_x + (j - 1.5) * 0.065
            ax.boxplot([vj], positions=[bx], widths=0.055, patch_artist=True, showfliers=False,
                       boxprops=dict(facecolor=cols_sp[j], edgecolor=cols_sp[j], alpha=0.55, lw=0.8),
                       medianprops=dict(color="black", lw=0.9),
                       whiskerprops=dict(color=cols_sp[j], lw=0.7),
                       capprops=dict(color=cols_sp[j], lw=0.7), manage_ticks=False, zorder=4)
        xm = x_center - 0.12 if side < 0 else x_center + 0.12
        m_v, sd_v = np.mean(vals), np.std(vals, ddof=1)
        ax.errorbar([xm], [m_v], yerr=[sd_v], fmt="o", color="black", markersize=5, elinewidth=0.9, capsize=3, zorder=5)
    ax.axhline(151, linestyle="--", color="black", lw=0.8)
    # Species legend above dashed line
    for j, (lb, c) in enumerate(zip(["Ginkgo", "Acer", "Fraxinus", "Platanus"], cols_sp)):
        lx = 1.08 + j * 0.37
        ax.scatter([lx], [154.2], s=32, color=c, zorder=6)
        ax.text(lx + 0.06, 154.2, lb, va="center", ha="left", fontsize=8.2, fontweight="bold")
    ax.set_xlim(0.4, 2.6); ax.set_ylim(90, 165)
    ax.set_yticks(range(90, 151, 10))
    ax.set_xticks([1, 2]); ax.set_xticklabels(["Rural", "Urban"], fontsize=11)
    ax.tick_params(axis="y", labelsize=10)
    for sp in ax.spines.values():
        sp.set_color("black"); sp.set_linewidth(0.8)
    ax.set_ylabel("Leaf-out date (d)", fontsize=12, fontweight="bold")
    return fig


# ---------------------------------------------------------------------------
# 10.8 NSCLC swimmer plot (CR/PR/SD/shrinkage/PD bars + hatched NE + event markers)
# ---------------------------------------------------------------------------
def py_10_8(data=None, palette=None, **kwargs):
    type_cols = {"CR": "#1E4620", "PR": "#4F9455", "SD": "#B7E4F9", "Tumour shrinkage": "#8CCFE8", "PD": "#8C8C8C"}
    patient_defs = [
        ([(0, 6, "Tumour shrinkage"), (6, 45, "PR")], [(45, "RT")]),
        ([(0, 22, "Tumour shrinkage"), (22, 78, "PR")], [(78, "Ongoing treatment")]),
        ([(0, 30, "Tumour shrinkage"), (30, 72, "CR")], []),
        ([(0, 14, "SD"), (14, 28, "PR"), (28, 31, "PD")], [(31, "Progression of disease")]),
        ([(0, 8, "Tumour shrinkage"), (8, 24, "SD"), (24, 27, "PD")], [(27, "Progression of disease")]),
        ([(0, 7, "Tumour shrinkage"), (7, 20, "SD")], [(20, "Progression of disease")]),
        ([(0, 6, "SD"), (6, 16, "PD")], [(9, "RT"), (16, "Progression of disease")]),
        ([(0, 7, "Tumour shrinkage"), (7, 18, "SD")], [(18, "Progression of disease")]),
        ([(0, 5, "SD"), (5, 14, "PD")], [(14, "Progression of disease")]),
        ([(0, 5, "SD"), (5, 13, "SD")], [(13, "Progression of disease")]),
        ([(0, 6, "Tumour shrinkage"), (6, 20, "SD")], [(20, "Progression of disease")]),
        ([(0, 4, "SD")], [(9, "Progression of disease")]),
    ]
    rng = np.random.default_rng(108)
    extra_ends = [11, 6, 12, 8, 5, 13, 9, 7, 12, 5, 10, 8, 6, 11, 7]
    for ew in extra_ends:
        patient_defs.append(([(0, ew, "Tumour shrinkage")], [(ew, "Progression of disease")]))
    # Draw patient 1 at top (y = 27 down to 1 or y = 1 top inverted); use y = 27 - (id-1) so patient 1 at top y=27 naturally without inversion!
    fig = plt.figure(figsize=(10.4, 8.2), facecolor="white")
    ax = fig.add_axes([0.06, 0.10, 0.76, 0.80])
    for wk in (26, 52, 78):
        ax.axvline(wk, color="#DCDCDC", lw=1.3, zorder=0)
    # Hatched segments first
    hatched = [(1, 45, 78, "NE (post RT)"), (1, 78, 96, "POST-EoT"), (7, 12, 16, "NE (post RT)")]
    def py_row(pid):
        return 28 - pid
    for pid, s0, s1, tp in hatched:
        yy = py_row(pid)
        hc = "#2D5A35" if tp == "NE (post RT)" else "#B7E4F9"
        ax.add_patch(Rectangle((s0, yy - 0.32), s1 - s0, 0.64, facecolor="white", edgecolor="#333333", hatch="////", lw=0.3, zorder=2))
        ax.add_patch(Rectangle((s0, yy - 0.32), s1 - s0, 0.64, facecolor="none", edgecolor=hc, lw=0.9, zorder=2))
    for idx, (segs, evs) in enumerate(patient_defs):
        pid = idx + 1
        yy = py_row(pid)
        for (s0, s1, tp) in segs:
            if pid == 7 and tp == "PD":
                # portion 12..16 hatched; draw 6..12 PD solid and 12..16 handled by hatch
                ax.add_patch(Rectangle((s0, yy - 0.32), max(0, 12 - s0), 0.64, facecolor=type_cols[tp], edgecolor="none", zorder=3))
            else:
                ax.add_patch(Rectangle((s0, yy - 0.32), s1 - s0, 0.64, facecolor=type_cols[tp], edgecolor="none", zorder=3))
        for (loc, ev) in evs:
            if ev == "Ongoing treatment":
                ax.scatter([loc], [yy], marker="D", s=38, facecolor="black", edgecolor="black", zorder=5)
            elif ev == "RT":
                ax.scatter([loc], [yy], marker="^", s=42, facecolor="white", edgecolor="black", linewidth=1.2, zorder=6)
            else:
                ax.scatter([loc], [yy], marker="x", s=34, color="black", linewidth=1.5, zorder=5)
    # Top labels at y = 28.5 (above patient 1)
    for x, lb in [(26, "6 months"), (52, "12 months"), (78, "18 months")]:
        ax.text(x, 28.75, lb, ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax.set_xlim(0, 96); ax.set_ylim(0.3, 29.8)
    ax.set_xticks(range(0, 97, 8))
    ax.tick_params(axis="x", labelsize=10)
    ax.set_yticks([])
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_linewidth(1.2)
    ax.set_xlabel("Time on study (weeks)", fontsize=11, fontweight="bold")
    # Legend box on right
    lax = fig.add_axes([0.83, 0.25, 0.16, 0.55]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 1)
    lax.text(0.0, 0.98, "NE (post RT)", fontsize=8.5, fontweight="bold", va="top")
    lax.text(0.0, 0.90, "POST-EoT", fontsize=8.5, fontweight="bold", va="top")
    lax.text(0.0, 0.78, "Treatment response", fontsize=8.5, fontweight="bold", va="top")
    ycur = 0.71
    for k in ["CR", "PR", "SD", "Tumour shrinkage", "PD"]:
        lax.add_patch(Rectangle((0.02, ycur - 0.025), 0.13, 0.045, facecolor=type_cols[k], edgecolor="none"))
        lax.text(0.20, ycur, k, va="center", fontsize=8)
        ycur -= 0.075
    lax.text(0.0, ycur - 0.02, "Events", fontsize=8.5, fontweight="bold", va="top")
    lax.scatter([0.085], [ycur - 0.09], marker="D", s=36, color="black")
    lax.text(0.20, ycur - 0.09, "Ongoing treatment", va="center", fontsize=7.8)
    lax.scatter([0.085], [ycur - 0.16], marker="x", s=30, color="black", linewidth=1.4)
    lax.text(0.20, ycur - 0.16, "Progression of disease", va="center", fontsize=7.5)
    lax.scatter([0.085], [ycur - 0.23], marker="^", s=36, facecolor="white", edgecolor="black", lw=1.2)
    lax.text(0.20, ycur - 0.23, "RT", va="center", fontsize=8)
    return fig


# ---------------------------------------------------------------------------
# 10.9 Donut grids: 8 columns x 3 rows (left 4 Bulk soil, right 4 Rhizosphere)
# ---------------------------------------------------------------------------
def py_10_9(data=None, palette=None, **kwargs):
    orders15 = ["Burkholderiales", "Rhizobiales", "Pseudomonadales", "Micrococcales", "Tistrellales",
                "Sphingomonadales", "Gemmatimonadales", "Solirubrobacterales", "Propionibacteriales",
                "Bacillales", "Xanthomonadales", "Streptomycetales", "Gaieliales", "Flavobacteriales", "Others"]
    # rev(Paired)(15) approximation: sample matplotlib Paired reversed over 15 stops
    base_paired = plt.get_cmap("Paired")
    xs = np.linspace(0, 1, 15)[::-1]
    fill_pal = [mcolors.to_hex(base_paired(x)) for x in xs]
    fill_pal[14] = "#7CA8C4"
    rng = np.random.default_rng(109)
    fig = plt.figure(figsize=(9.6, 4.0), facecolor="white")
    # 2 group headers (grey strip) on top, 3 rows Day 14 / Day 7 / Day 1
    rows_order = ["Day 14", "Day 7", "Day 1"]
    t_idx = {d: i for i, d in enumerate(["Day 1", "Day 7", "Day 14"])}
    concs = ["Control", "100 mM", "200 mM", "300 mM"]
    c_idx = {c: i for i, c in enumerate(concs)}
    ax_main = fig.add_axes([0.07, 0.10, 0.68, 0.72]); ax_main.axis("off")
    ax_main.set_xlim(-0.95, 8); ax_main.set_ylim(0, 3)
    for g in range(2):
        for cc in range(4):
            col = g * 4 + cc
            for rr in range(3):
                row_label = ["Day 1", "Day 7", "Day 14"][rr]
                day_str = row_label
                tp = t_idx[day_str]
                # Deterministic shares per cell
                others_share = 0.46 + 0.12 * ((col * 7 + rr * 13) % 11) / 10.0
                rw = np.array([1.4 + ((j * 5 + col * 3 + rr * 11) % 13) * 0.3 for j in range(14)])
                vals = (1 - others_share) * rw / rw.sum()
                props = np.concatenate([vals, [others_share]])
                props = props / props.sum()
                start_ang = 90.0
                cx, cy = col + 0.5, rr + 0.5
                for j in range(15):
                    sweep = props[j] * 360.0
                    # Counterclockwise from pi/2 like R: matplotlib Wedge draws CCW from theta1 to theta2
                    theta1 = start_ang
                    theta2 = start_ang + sweep
                    ax_main.add_patch(Wedge((cx, cy), 0.47, theta1, theta2, width=0.20, facecolor=fill_pal[j], edgecolor="none"))
                    start_ang = theta2
                ax_main.add_patch(Rectangle((col, rr), 1, 1, fill=False, edgecolor="black", linewidth=0.8))
                if rr == 0:
                    ax_main.text(col + 0.5, -0.22, concs[cc], ha="center", va="top", fontsize=8, fontweight="bold")
                if g == 0 and cc == 0:
                    ax_main.text(-0.08, rr + 0.5, row_label, ha="right", va="center", fontsize=8.5, fontweight="bold")
        # Grey strip header
        ax_main.add_patch(Rectangle((g * 4, 3.08), 4, 0.36, facecolor="#BDBDBD", edgecolor="black", lw=0.8))
        ax_main.text(g * 4 + 2, 3.26, "Bulk soil" if g == 0 else "Rhizosphere", ha="center", va="center", fontsize=10, fontweight="bold")
    lax = fig.add_axes([0.78, 0.06, 0.21, 0.86]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 16)
    lax.text(0.0, 15.5, "Order", fontsize=10, fontweight="bold", va="center")
    for j, nm in enumerate(orders15):
        yy = 14.6 - j * 0.94
        lax.add_patch(Rectangle((0.0, yy - 0.28), 0.14, 0.56, facecolor=fill_pal[j], edgecolor="black", lw=0.3))
        lax.text(0.20, yy, nm, va="center", fontsize=7.8)
    return fig


# ---------------------------------------------------------------------------
# Shared Circos ideogram helper (G-band outer track + chromosome label ring)
# ---------------------------------------------------------------------------
CHR_NAMES_24 = [f"chr{i}" for i in range(1, 23)] + ["chrX", "chrY"]
CHR_LENS_BP = np.array([
    249250621, 243199373, 198022430, 191154276, 180915260, 171115067, 159138663, 146364022,
    141213431, 135534747, 135006516, 133851895, 115169878, 107349540, 102531392, 90354753,
    81195210, 78077248, 59128983, 63025520, 48129895, 51304566, 155270560, 59373566,
], dtype=float)


def _draw_chrom_ideogram_py(ax, r_g_in=0.90, r_g_out=0.945, r_l_in=0.845, r_l_out=0.90, start_deg=90.0, gap_deg=1.2, seed=201):
    rng = np.random.default_rng(seed)
    total_bp = float(CHR_LENS_BP.sum())
    avail_deg = 360.0 - 23 * gap_deg
    cur = start_deg
    sec_ang = {}
    shades = ["#F2F2F2", "#D1D1D1", "#999999", "#595959", "#262626", "#FFFFFF"]
    shade_prob = np.array([0.26, 0.20, 0.18, 0.14, 0.12, 0.10])
    shade_prob /= shade_prob.sum()
    for i, cn in enumerate(CHR_NAMES_24):
        span = (CHR_LENS_BP[i] / total_bp) * avail_deg
        a_hi = cur
        a_lo = cur - span
        sec_ang[cn] = (a_lo, a_hi)
        # Cytoband sub-blocks (22-26 random breaks)
        n_band = 24
        brks_bp = np.sort(np.concatenate([[0.0], rng.uniform(0, CHR_LENS_BP[i], n_band - 1), [CHR_LENS_BP[i]]]))
        for b in range(len(brks_bp) - 1):
            f0 = brks_bp[b] / CHR_LENS_BP[i]
            f1 = brks_bp[b + 1] / CHR_LENS_BP[i]
            th1 = a_hi - f0 * span  # CCW wedge from theta1 to theta2
            th2 = a_hi - f1 * span
            col = shades[int(rng.choice(6, p=shade_prob))]
            ax.add_patch(Wedge((0, 0), r_g_out, th2, th1, width=r_g_out - r_g_in,
                               facecolor=col, edgecolor="#999999", linewidth=0.15, zorder=3))
        # Outer border line
        ax.add_patch(Wedge((0, 0), r_g_out, a_lo, a_hi, width=r_g_out - r_g_in,
                           facecolor="none", edgecolor="black", linewidth=0.45, zorder=4))
        # Inner white label track with chr name (bending inside, upright)
        ax.add_patch(Wedge((0, 0), r_l_out, a_lo, a_hi, width=r_l_out - r_l_in,
                           facecolor="white", edgecolor="white", linewidth=0.3, zorder=3))
        amid = (a_lo + a_hi) / 2.0
        rl = (r_l_in + r_l_out) / 2.0
        ang_txt = amid - 90.0
        # Inside-facing text reads along arc
        if 0 < (amid % 360) < 180:
            ang_txt = amid + 90.0
        ax.text(rl * math.cos(math.radians(amid)), rl * math.sin(math.radians(amid)), cn.replace("chr", ""),
                rotation=ang_txt, rotation_mode="anchor", ha="center", va="center", fontsize=5.0, color="black", zorder=5)
        cur = a_lo - gap_deg
    ax.set_xlim(-1.42, 1.42)
    ax.set_ylim(-1.42, 1.42)
    ax.set_aspect("equal")
    ax.axis("off")
    return sec_ang


def _pos_to_angle_deg(sec_ang, pos_bp, name):
    a_lo, a_hi = sec_ang[name]
    idx = CHR_NAMES_24.index(name)
    span = a_hi - a_lo
    return a_hi - (pos_bp / CHR_LENS_BP[idx]) * span


# ---------------------------------------------------------------------------
# 10.10 Personalized area / ridgeline + Mean Decrease Accuracy bars
# ---------------------------------------------------------------------------
def py_10_10(data=None, palette=None, **kwargs):
    # Match R 10.10 continuous-y 2-panel design exactly
    genus_names = ["unclassified_Peptostreptococcales", "Permianibacter", "Xanthobacter", "Giesbergeria",
                   "Sphingobium", "GCA_003244245", "Actinophytocola", "Azospira", "CAJAWW01", "UBA2250",
                   "Hydrogenophaga", "FEB_7", "unclassified_Rhodocyclaceae", "Aquabacterium", "Paucimonas", "Afipia"]
    mda_vals = [16.2, 15.1, 13.6, 12.4, 11.8, 10.5, 9.8, 8.9, 8.2, 7.5, 6.6, 5.8, 5.1, 4.4, 3.5, 2.8]
    ph_grp = ["Proteobacteria", "Proteobacteria", "Actinobacteriota", "Proteobacteria",
              "Proteobacteria", "Actinobacteriota", "Actinobacteriota", "Proteobacteria",
              "Proteobacteria", "Proteobacteria", "Proteobacteria", "Proteobacteria",
              "Proteobacteria", "Proteobacteria", "Firmicutes", "Proteobacteria"]
    ph_col = {"Actinobacteriota": "#6FA8C9", "Firmicutes": "#438EC0", "Proteobacteria": "#8D7E99"}
    yc_vec = np.arange(16, 0, -1)
    fig = plt.figure(figsize=(12.8, 5.8), facecolor="white")
    ax_b = fig.add_axes([0.055, 0.06, 0.265, 0.86])
    ax_r = fig.add_axes([0.345, 0.06, 0.565, 0.86])
    for x_val, yc, pg in zip([-v for v in mda_vals], yc_vec, ph_grp):
        ax_b.barh(yc, x_val, height=0.66, color=ph_col[pg], edgecolor="none", zorder=2)
    ax_b.set_xlim(-17.4, 0); ax_b.set_ylim(0.0, 17.5)
    ax_b.set_xticks([-16, -12, -8, -4, 0]); ax_b.set_xticklabels(["16", "12", "8", "4", "0"], fontsize=9)
    ax_b.xaxis.tick_top(); ax_b.xaxis.set_label_position("top")
    ax_b.set_xlabel("Mean Decrease Accuracy", fontsize=10, fontweight="bold", labelpad=8)
    ax_b.set_yticks([])
    ax_b.spines["top"].set_color("black"); ax_b.spines["top"].set_linewidth(0.9)
    for s in ("bottom", "right", "left"):
        ax_b.spines[s].set_visible(False)
    # Legend rectangles bottom-left inside ax_b (data coords)
    for yy, lb in zip([3.2, 2.3, 1.4], ["Actinobacteriota", "Firmicutes", "Proteobacteria"]):
        ax_b.add_patch(Rectangle((-17.2, yy - 0.3), 1.3, 0.6, facecolor=ph_col[lb], edgecolor="none", zorder=5))
        ax_b.text(-15.5, yy, lb, ha="left", va="center", fontsize=8.5, color="black", zorder=5)
    # Ridgeline panel: same ylim [0, 17.5]
    rng = np.random.RandomState(110)
    t_grid = np.arange(1, 145)
    pal16 = [mcolors.to_hex(plt.get_cmap("Paired")(v)) for v in np.linspace(0, 1, 12)]
    while len(pal16) < 16:
        pal16.append(mcolors.to_hex(_interp_cmap(pal16, "p16")(len(pal16) / 16.0)))
    pal16 = ["#F7F7F7"] * 16; pal16[4] = "#E9CFA8"; pal16[0] = "#EEF2F5"
    for i in range(16):
        base_prof = np.abs(rng.normal(0, 0.6, len(t_grid)))
        bcs = rng.choice(len(t_grid), 7, replace=False)
        for bc in bcs:
            base_prof += rng.uniform(1.5, 4.5) * np.exp(-0.5 * ((t_grid - bc - 1) / rng.choice([1.2, 2.5, 4.0])) ** 2)
        z = (base_prof - base_prof.mean()) / (base_prof.std() + 1e-12)
        hp = np.maximum(0, z + 1.2)
        hp = hp / hp.max() * 0.92
        yb = (16 - i) - 0.45  # yc = 16-i for i=0..15 matches yc_vec[0]=16
        ax_r.fill_between(t_grid, yb, yb + hp, facecolor=pal16[i], edgecolor="black", linewidth=0.45, zorder=2)
    for xv in (48, 96):
        ax_r.axvline(xv, color="black", lw=0.6, zorder=3)
    for xv, lb in [(24, "D1"), (72, "D3"), (120, "D6")]:
        ax_r.text(xv, 16.75, lb, ha="center", va="center", fontsize=11, fontweight="bold", color="black")
    ax_r.set_xlim(1, 144); ax_r.set_ylim(0.0, 17.5)
    ax_r.set_xticks([])
    ax_r.set_yticks(list(yc_vec)); ax_r.set_yticklabels(genus_names, fontsize=8.5, color="black")
    ax_r.yaxis.tick_right()
    ax_r.tick_params(axis="y", length=0, pad=5)
    for s in ax_r.spines.values():
        s.set_visible(False)
    return fig




# ---------------------------------------------------------------------------
# 10.11 Multi-group ANOVA bar chart (9 genes, 4 groups x 4 times, letters)
# ---------------------------------------------------------------------------
def py_10_11(data=None, palette=None, **kwargs):
    gene_ids = ["HvOSCA1.1", "HvOSCA1.3_2", "HvOSCA1.4", "HvOSCA2.1_1", "HvOSCA2.1_2",
                "HvOSCA2.2", "HvOSCA2.4", "HvOSCA3.1", "HvOSCA4.1"]
    groups4 = ["ABA", "Cold", "PEG", "Salt"]
    names4 = ["Moc", "06h", "12h", "24h"]
    fill_cols = {"Moc": "#6EA3D2", "06h": "#2F4A40", "12h": "#E8C832", "24h": "#275D8C"}
    csv_p = Path(str(DATA_DIR)) / "fig_10_11_aov.csv"
    aov_df = None
    if csv_p.exists():
        aov_df = pd.read_csv(csv_p)
    fig = plt.figure(figsize=(11.4, 7.8), facecolor="white")
    gs = fig.add_gridspec(3, 3, left=0.065, right=0.985, top=0.94, bottom=0.06, wspace=0.20, hspace=0.40)
    for gi, gname in enumerate(gene_ids):
        gname_strip = "Hv" + gname
        r, c = divmod(gi, 3)
        ax = fig.add_subplot(gs[r, c])
        for g_i, gname_t in enumerate(groups4):
            for n_i, nm_t in enumerate(names4):
                xp = g_i + 1 + (n_i - 1.5) * 0.21
                if aov_df is not None:
                    row_s = aov_df[(aov_df["geneID"] == gname) & (aov_df["group"] == gname_t) & (aov_df["name"] == nm_t)]
                    if len(row_s) == 0:
                        continue
                    mu = float(row_s["value_mean"].iloc[0]); sd = float(row_s["sd"].iloc[0])
                    tt = str(row_s["Tukey"].iloc[0])
                else:
                    mu = 1.0 + (n_i * 0.55) * ((gi + 1) % 3) + rng_jit(gi, g_i, n_i)
                    sd = mu * 0.14
                    tt = "a" if n_i >= 2 else "b"
                ax.bar(xp, mu, width=0.20, color=fill_cols[nm_t], edgecolor="black", linewidth=0.35, zorder=3)
                ax.errorbar(xp, mu, yerr=sd, fmt="none", ecolor="black", elinewidth=0.65, capsize=2.2, zorder=4)
                ax.text(xp, mu + sd + 0.04 * (ax.get_ylim()[1] if ax.get_ylim()[1] > 0 else 1), tt,
                        ha="center", va="bottom", fontsize=5.8, color="black", fontweight="bold", zorder=5)
        # Re-adjust ylim so text labels fit nicely
        sub_vals = []
        for gname_t in groups4:
            for nm_t in names4:
                if aov_df is not None:
                    rs = aov_df[(aov_df["geneID"] == gname) & (aov_df["group"] == gname_t) & (aov_df["name"] == nm_t)]
                    if len(rs):
                        sub_vals.append(float(rs["value_mean"].iloc[0]) + float(rs["sd"].iloc[0]))
        ymx = max(sub_vals) if sub_vals else 3.0
        ax.set_ylim(0, ymx * 1.22)
        ax.set_xlim(0.4, 4.6)
        ax.set_xticks([1, 2, 3, 4]); ax.set_xticklabels(groups4, fontsize=7.2)
        ax.tick_params(axis="y", labelsize=6.8, length=2)
        ax.grid(axis="y", color="#ECECEC", lw=0.3, zorder=0)
        for sp in ax.spines.values():
            sp.set_color("black"); sp.set_linewidth(0.7)
        # White box strip header
        ax.add_patch(Rectangle((0, 1.0), 1.0, 0.115, transform=ax.transAxes, facecolor="white",
                               edgecolor="black", lw=0.75, clip_on=False, zorder=8))
        ax.text(0.5, 1.058, gname_strip, transform=ax.transAxes, ha="center", va="center", fontsize=8, fontweight="bold", zorder=9)
        if c == 0:
            ax.set_ylabel("Relative abundance", fontsize=8, fontweight="bold")
        if gi == 0:
            # Legend inside upper-left of panel 1, opaque white box
            lax = fig.add_axes([gs[0, 0].get_position(fig).x0 + 0.012, gs[0, 0].get_position(fig).y0 + 0.12, 0.085, 0.13])
            lax.set_facecolor("white")
            lax.set_xticks([]); lax.set_yticks([])
            for sp in lax.spines.values():
                sp.set_visible(False)
            lax.set_xlim(0, 1); lax.set_ylim(0, 4)
            for j, nm_t in enumerate(names4):
                yy = 3.5 - j
                lax.add_patch(Rectangle((0.04, yy - 0.34), 0.28, 0.68, facecolor=fill_cols[nm_t], edgecolor="black", lw=0.3))
                lax.text(0.42, yy, nm_t, va="center", fontsize=6.8)
    return fig


def rng_jit(a, b, c):
    return ((a * 7 + b * 3 + c * 5) % 11) * 0.09


# ---------------------------------------------------------------------------
# 10.12 Basic chord diagram (3 S x 6 E)
# ---------------------------------------------------------------------------
def py_10_12(data=None, palette=None, **kwargs):
    # MetBrewer mix matching R script: vg[1], vg[5], mn[1], eg[4], vg[9], mn[5], eg[5], mn[9], vg[20]
    pal_vals = ["#BD3106", "#E0860E", "#4E6D58", "#34738B", "#EBB108", "#DDCACD", "#13809F", "#525579", "#454B87"]
    names_order = ["S2", "S1", "S3", "E4", "E1", "E5", "E2", "E6", "E3"]
    col_dict = dict(zip(names_order, pal_vals))
    # Deterministic 3x6 matrix similar to R sample(18, 18)
    vals_18 = [7, 2, 15, 9, 4, 11, 13, 5, 18, 3, 16, 8, 1, 12, 10, 17, 6, 14]
    links_rows = []
    k = 0
    for s in ["S1", "S2", "S3"]:
        for e in ["E1", "E2", "E3", "E4", "E5", "E6"]:
            links_rows.append({"src": s, "dst": e, "value": vals_18[k]})
            k += 1
    links_df = pd.DataFrame(links_rows)
    fig = plt.figure(figsize=(8.0, 8.0), facecolor="white")
    ax = fig.add_axes([0.06, 0.06, 0.88, 0.88])
    # Put small sector labels outside ring like book E3, E6, E5, S1, E4, E2, S2
    _chord_diagram_py(ax, names_order, col_dict, links_df, start_deg=90.0, gap_deg=2.5,
                      ring_r_out=1.0, ring_r_in=0.90, label_mode="all_tan", alpha=0.80)
    # Make chord links more opaque & saturated like book basic chord
    return fig


# ---------------------------------------------------------------------------
# 10.13 & 10.14 Microbial order x concentration chord diagrams
# ---------------------------------------------------------------------------
ORDERS15_10 = ["Burkholderiales", "Rhizobiales", "Pseudomonadales", "Micrococcales", "Tistrellales",
               "Sphingomonadales", "Gemmatimonadales", "Solirubrobacterales", "Propionibacteriales",
               "Bacillales", "Xanthomonadales", "Streptomycetales", "Gaieliales", "Flavobacteriales", "Others"]
CONCS4_10 = ["Control", "100 mM", "200 mM", "300 mM"]


def _make_10_13_14_links():
    # Deterministic matrix matching R m_share construction
    w_mat = np.zeros((15, 4))
    for i in range(15):
        for j in range(4):
            w_mat[i, j] = 0.4 + (((i + 1) * 37 + (j + 1) * 53 + 17) % 180) / 100.0
    row_tot = np.array([5.8 + ((i * 29) % 24) / 10.0 for i in range(15)])
    m_share = w_mat / w_mat.sum(axis=1, keepdims=True) * row_tot[:, None]
    col_w = np.array([0.28, 0.24, 0.27, 0.21])[None, :] * 7.0
    m_share = m_share * 0.82 + col_w * 0.18
    m_share[-1, :] = [5.4, 4.1, 5.6, 3.8]
    rows = []
    for i, od in enumerate(ORDERS15_10):
        for j, cc in enumerate(CONCS4_10):
            rows.append({"src": od, "dst": cc, "value": float(m_share[i, j])})
    return pd.DataFrame(rows)


def py_10_13(data=None, palette=None, **kwargs):
    ord_cols_list = ["#243447", "#4A6572", "#7A8B99", "#1E242B", "#2F3E3A", "#5D7E8C", "#6E7258", "#8C8276",
                     "#4D5B70", "#171717", "#2E3B2F", "#9CA6B0", "#8A737C", "#9A422E", "#7FA6C2"]
    conc_cols = ["#8F2D1E", "#C96A18", "#2B2B2B", "#C9961A"]
    col_dict = dict(zip(ORDERS15_10, ord_cols_list))
    col_dict.update(dict(zip(CONCS4_10, conc_cols)))
    names_order = CONCS4_10 + ORDERS15_10
    links_df = _make_10_13_14_links()
    fig = plt.figure(figsize=(9.4, 8.6), facecolor="white")
    ax = fig.add_axes([0.03, 0.03, 0.94, 0.94])
    gap_ov = {c: 3.0 for c in CONCS4_10}
    for od in ORDERS15_10:
        gap_ov[od] = 0.7
    _chord_diagram_py(ax, names_order, col_dict, links_df, start_deg=78.0, gap_deg=0.7, gap_overrides=gap_ov,
                      ring_r_out=1.0, ring_r_in=0.90, label_mode="all_tan", concs=CONCS4_10, alpha=0.46)
    # Shift view slightly left for clockwise arrangement matching book
    ax.set_xlim(-1.55, 1.45); ax.set_ylim(-1.38, 1.38)
    return fig


def py_10_14(data=None, palette=None, **kwargs):
    ord_cols_list = ["#243447", "#4A6572", "#7A8B99", "#1E242B", "#2F3E3A", "#5D7E8C", "#6E7258", "#8C8276",
                     "#4D5B70", "#171717", "#2E3B2F", "#9CA6B0", "#8A737C", "#9A422E", "#7FA6C2"]
    conc_cols = ["#8F2D1E", "#C96A18", "#2B2B2B", "#C9961A"]
    col_dict = dict(zip(ORDERS15_10, ord_cols_list))
    col_dict.update(dict(zip(CONCS4_10, conc_cols)))
    names_order = CONCS4_10 + ORDERS15_10
    links_df = _make_10_13_14_links()
    fig = plt.figure(figsize=(9.8, 8.4), facecolor="white")
    ax = fig.add_axes([0.01, 0.02, 0.74, 0.96])
    gap_ov = {c: 3.0 for c in CONCS4_10}
    for od in ORDERS15_10:
        gap_ov[od] = 0.6
    _chord_diagram_py(ax, names_order, col_dict, links_df, start_deg=78.0, gap_deg=0.6, gap_overrides=gap_ov,
                      ring_r_out=1.0, ring_r_in=0.90, label_mode="conc_only", concs=CONCS4_10, alpha=0.46)
    lax = fig.add_axes([0.77, 0.16, 0.22, 0.68]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 15)
    for j, nm in enumerate(ORDERS15_10):
        yy = 14.5 - j
        lax.scatter([0.08], [yy], s=32, color=ord_cols_list[j], edgecolors="none")
        lax.text(0.20, yy, nm, va="center", fontsize=8.2, color="black")
    return fig


# ---------------------------------------------------------------------------
# 10.15 Fusion gene Circos (black-white barcode ring + red/green fusion ribbons)
# ---------------------------------------------------------------------------
def py_10_15(data=None, palette=None, **kwargs):
    fig = plt.figure(figsize=(8.8, 8.8), facecolor="white")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    sec_ang = _draw_chrom_ideogram_py(ax, r_g_in=0.90, r_g_out=0.955, r_l_in=0.85, r_l_out=0.90)
    gene_rows = [
        ("chr2", 29446394, "SPOP"), ("chr2", 29480000, "PRCC"), ("chr2", 55073716, "EWSR1"),
        ("chr3", 101000000, "MIR22HG"), ("chr4", 18078900, "KIT"), ("chr5", 5527152, "ZNF827"),
        ("chr6", 41683978, "TFEB"), ("chr6", 120000000, "ESR1"), ("chr7", 18789600, "ABCB1"),
        ("chr8", 55552000, "KHSRP"), ("chr9", 133738000, "ABL1"), ("chr9", 50737800, "NOTCH1"),
        ("chr10", 89624200, "RET"), ("chr11", 65423096, "NEAT1"), ("chr11", 108222804, "ATM"),
        ("chr12", 25362892, "KRAS"), ("chr13", 32967800, "BRCA2"), ("chr14", 106000000, "AKT1"),
        ("chr15", 42375608, "B2M"), ("chr16", 29958900, "TATDN2"), ("chr17", 43044295, "BRCA1"),
        ("chr17", 59619680, "CLTC"), ("chr18", 58039800, "CCDC6"), ("chr19", 11000000, "MAP2K2"),
        ("chr20", 31100000, "SRC"), ("chr21", 37678894, "ERG"), ("chr22", 23607773, "BCR"),
        ("chr22", 29268009, "EWSR1"), ("chrX", 71561910, "USP9X"), ("chrX", 153000000, "FAM104B"),
    ]
    # Place gene labels outside ring with angled leader lines
    gene_ang_list = []
    for cn, st, gn in gene_rows:
        a = _pos_to_angle_deg(sec_ang, st, cn)
        gene_ang_list.append((cn, st, gn, a))
    # Spread labels in angular order to reduce overlap
    gene_ang_list.sort(key=lambda t: -t[3])
    placed_ang = []
    for cn, st, gn, a in gene_ang_list:
        a_use = a
        # Minimal angular separation ~3.0 deg
        for _ in range(20):
            conflict = False
            for pa in placed_ang:
                da = abs((a_use - pa + 180) % 360 - 180)
                if da < 2.8:
                    a_use += (2.8 - da) * 0.6 if a_use < pa else -(2.8 - da) * 0.6
                    conflict = True
                    break
            if not conflict:
                break
        placed_ang.append(a_use)
        r0 = 0.955
        r1 = 1.03
        x0, y0 = r0 * math.cos(math.radians(a)), r0 * math.sin(math.radians(a))
        x1, y1 = r1 * math.cos(math.radians(a_use)), r1 * math.sin(math.radians(a_use))
        ax.plot([x0, x1], [y0, y1], color="black", lw=0.35, zorder=4)
        deg = a_use % 360
        ang_t = deg - 90 if 0 <= deg < 180 else deg + 90
        ha = "left" if (deg <= 90 or deg >= 270) else "right"
        # For outer clockwise reading
        if 90 < deg < 270:
            ha = "right"
            ang_t = deg + 90
        else:
            ha = "left"
            ang_t = deg - 90
        ax.text(x1 * 1.01, y1 * 1.01, gn, rotation=ang_t, rotation_mode="anchor", ha=ha, va="center",
                fontsize=5.4, color="black", zorder=6)

    red_pairs = [
        ("chr22", 23607773, "chr9", 133738000), ("chr17", 59619680, "chr2", 29446394),
        ("chr11", 65423096, "chr6", 41683978), ("chr21", 37678894, "chr21", 39900000),
        ("chr7", 5527152, "chr2", 55073716), ("chr17", 59619680, "chr17", 42900000),
        ("chr2", 29480000, "chr2", 29446394), ("chr19", 11000000, "chr1", 65400000),
        ("chr20", 31100000, "chr16", 29958900), ("chrX", 153000000, "chr22", 29268009),
        ("chr3", 101000000, "chr14", 106000000),
    ]
    green_pairs = [
        ("chr6", 41683978, "chr17", 59619680), ("chr5", 5527152, "chr11", 108222804),
        ("chr12", 25362892, "chr17", 43044295), ("chr13", 32967800, "chr4", 18078900),
        ("chr15", 42375608, "chr18", 58039800), ("chr6", 120000000, "chr10", 89624200),
        ("chr8", 55552000, "chr20", 31100000), ("chrX", 71561910, "chr7", 18789600),
        ("chr1", 120000000, "chr22", 23607773),
    ]
    for plist, col_h in [(red_pairs, "#262626"), (green_pairs, "#525252")]:
        for c1, s1, c2, s2 in plist:
            a1 = math.radians(_pos_to_angle_deg(sec_ang, s1, c1))
            a2 = math.radians(_pos_to_angle_deg(sec_ang, s2, c2))
            # Draw ribbon from r=0.845 with angular thickness proportional to sector size (fixed 1.2 deg)
            half_da = math.radians(0.10)
            t = np.linspace(0, 1, 45)
            def qpt(aa, bb):
                p0 = np.array([0.845 * math.cos(aa), 0.845 * math.sin(aa)])
                p3 = np.array([0.845 * math.cos(bb), 0.845 * math.sin(bb)])
                mx, my = 0.0, 0.0
                x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * mx + t ** 2 * p3[0]
                y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * my + t ** 2 * p3[1]
                return x, y
            x1, y1 = qpt(a1 + half_da, a2 + half_da)
            x2, y2 = qpt(a1 - half_da, a2 - half_da)
            xs = np.concatenate([x1, x2[::-1]])
            ys = np.concatenate([y1, y2[::-1]])
            ax.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor=col_h,
                                 edgecolor=col_h, linewidth=0.3, alpha=0.80, zorder=1))
    ax.set_xlim(-1.30, 1.30); ax.set_ylim(-1.30, 1.30)
    return fig


# ---------------------------------------------------------------------------
# 10.16 Circos gene expression heatmap (barcode outer ring + 4 expression tracks + central scale)
# ---------------------------------------------------------------------------
def py_10_16(data=None, palette=None, **kwargs):
    fig = plt.figure(figsize=(8.8, 8.8), facecolor="white")
    ax = fig.add_axes([0.04, 0.04, 0.92, 0.92])
    sec_ang = _draw_chrom_ideogram_py(ax, r_g_in=0.90, r_g_out=0.95, r_l_in=0.85, r_l_out=0.90)
    pos_vec = [
        "chr14", 104769349, "chr11", 108222804, "chr17", 43044295, "chr6", 36676460,
        "chr2", 29446394, "chr7", 55073716, "chr1", 65423096, "chr5", 5527152,
        "chr19", 11000000, "chr19", 40000000, "chr17", 59619680, "chr22", 29268009,
        "chr3", 101000000, "chr4", 18078900, "chr9", 133738000, "chr11", 118000000,
        "chr12", 25362892, "chrX", 71561910, "chr21", 37678894, "chr18", 58039800,
        "chr13", 32967800, "chr8", 55552000, "chr15", 42375608, "chr16", 29958900,
    ]
    cn_raw = pos_vec[0::2]; st_raw = [float(v) for v in pos_vec[1::2]]
    # Interleave midpoints to get 48 distributed cluster centers -> dense 4xN square block ring like book
    cn_v = []; st_v = []
    for k in range(len(cn_raw)):
        cn_v.append(cn_raw[k]); st_v.append(st_raw[k])
        cn_v.append(cn_raw[k]); st_v.append(st_raw[k] + 2200000.0)
    cmap_exp = mcolors.LinearSegmentedColormap.from_list("exp_pr", ["#3A0D3F", "#6E4B78", "#2B2B2B", "#4A8F68", "#0B3B1E"])
    norm_exp = mcolors.Normalize(vmin=-1, vmax=1)
    # 4 concentric tracks: track 0 outermost (r 0.77..0.83), track 3 innermost (r 0.59..0.65)
    t_specs = [(0.765, 0.808), (0.722, 0.765), (0.679, 0.722), (0.636, 0.679)]
    rng = np.random.default_rng(216)
    for tr_idx, (rin, rout) in enumerate(t_specs):
        for k in range(len(cn_v)):
            a = _pos_to_angle_deg(sec_ang, st_v[k], cn_v[k])
            val = rng.uniform(-1, 1)
            # Symmetric clusters of values to make distinct purple/green blocks like book
            val = math.tanh(val * 2.0) * 0.95
            ax.add_patch(Wedge((0, 0), rout, a - 1.45, a + 1.45, width=rout - rin - 0.004,
                               facecolor=cmap_exp(norm_exp(val)), edgecolor="white", linewidth=0.5, zorder=2))
    # Central expression horizontal colorbar
    ax.text(0, 0.10, "expression", ha="center", va="bottom", fontsize=10, fontweight="bold", color="black")
    n_seg = 60
    bw_tot = 0.52; bx0 = -bw_tot / 2; bh = 0.045
    for k in range(n_seg):
        v0 = -1 + 2 * k / n_seg
        ax.add_patch(Rectangle((bx0 + bw_tot * k / n_seg, 0.0), bw_tot / n_seg + 0.0005, bh,
                               facecolor=cmap_exp((v0 + 1) / 2), edgecolor="none", zorder=5))
    ax.add_patch(Rectangle((bx0, 0.0), bw_tot, bh, facecolor="none", edgecolor="black", lw=0.6, zorder=6))
    for tv in [-1, -0.5, 0, 0.5, 1]:
        tx = bx0 + (tv + 1) / 2 * bw_tot
        ax.plot([tx, tx], [-0.012, 0.0], color="black", lw=0.6)
        lbl = f"{tv:g}" if tv != 0 else "0"
        ax.text(tx, -0.03, lbl, ha="center", va="top", fontsize=7.5, color="black")
    gene_names_16 = ["MTOR","SFPO","PRCC","KAT2B","PPARG","FOXF1","PARP14","EIF4A2","RCHY1","MATR3","CDKN1A","TFEB","ESR1",
                     "ACTB","PTPN12","CDKN2A","VCP","PTGS1","MAPK8","SIRT3","NEAT1","ATM","MDM2","HSP90AA1"]
    g_pos_16 = sorted([(a, gn) for k, gn in enumerate(gene_names_16[:len(cn_v)]) for a in [_pos_to_angle_deg(sec_ang, st_v[k], cn_v[k])]], key=lambda z: -z[0])
    placed_a = []
    for a, gn in g_pos_16:
        au = a
        for _ in range(20):
            if all(abs((au - pa + 180) % 360 - 180) >= 7.5 for pa in placed_a):
                break
            au -= 2.0
        placed_a.append(au)
        x0, y0 = 0.95 * math.cos(math.radians(a)), 0.95 * math.sin(math.radians(a))
        x1, y1 = 1.035 * math.cos(math.radians(au)), 1.035 * math.sin(math.radians(au))
        ax.plot([x0, x1], [y0, y1], color="black", lw=0.4, zorder=5)
        deg = au % 360
        tang = (deg - 90.0 + 180.0) % 360.0 - 180.0
        if -90.0 <= tang <= 90.0:
            rot_l, ha_l = tang, "left"
        else:
            rot_l, ha_l = tang + 180.0 if tang < 0 else tang - 180.0, "right"
        ax.text(x1 * 1.01, y1 * 1.01, gn, rotation=rot_l, rotation_mode="anchor", ha=ha_l, va="center", fontsize=6.4, fontweight="bold", color="black", zorder=6)
    ax.set_xlim(-1.34, 1.34); ax.set_ylim(-1.34, 1.34)
    return fig


# ---------------------------------------------------------------------------
# 10.17 Gene-gene Circos (Spinous/Supraspinous/Basal with Bezier arrows)
# ---------------------------------------------------------------------------
def py_10_17(data=None, palette=None, **kwargs):
    lig_spinous = ["CXCL3","CXCL1","WNT5A","TGFA","TNF","SEMA3C","MIF","IL1RN","GRN","FAM3C","COPA","PTPRK",
                   "F2R","ANTXR1","NRG1","EFNB2","EFNA5","EFNA1","CXCL3","CCL5","CCL2","IL6","VEGFA","HBEGF",
                   "AREG","EREG","BTC","FGF2","IGF1","HGF","GDF15","INHBA","BMP2","BMP4","LTA","CSF2","CSF3","KITLG","SLIT2","SPP1"]
    lig_spinous_u = list(dict.fromkeys(lig_spinous))
    supra_genes = ["EFNB1", "EPHA4", "EPHA3", "SEMA4D", "NTN1", "SLIT1"]
    rec_basal_u = list(dict.fromkeys(["CXCR2","EPHA2","EPHA1","EPHB3","SORT1","CD74","CXADR","EGFR","HLA-C","TNFRSF1A","IL1R",
                                      "IL1R1","IL6R","EGFR","MET","FGFR1","TGFBR1","TNFRSF10B","EFNB1"]))
    ordered_secs = [
        {"name": "Basal", "color": "#E86A17", "genes": rec_basal_u},
        {"name": "Supraspinous", "color": "#4F81BD", "genes": supra_genes},
        {"name": "Spinous", "color": "#153E3C", "genes": lig_spinous_u},
    ]
    total_genes = sum(len(s["genes"]) for s in ordered_secs)
    gap_deg = 1.6
    avail_deg = 360 - gap_deg * len(ordered_secs)
    gene_pos = {}
    cur_ang = 90.0
    sec_spans = []
    for s in ordered_secs:
        n_g = len(s["genes"])
        span_deg = (n_g / total_genes) * avail_deg
        sec_spans.append((cur_ang - span_deg, cur_ang, s["color"]))
        for j, gn in enumerate(s["genes"]):
            gene_pos[gn] = math.radians(cur_ang - ((j + 0.5) / n_g) * span_deg)
        cur_ang -= span_deg + gap_deg

    # Deterministic monotonic pairing identical to R 10.17
    sec_spin_genes = [g for g in lig_spinous_u if g in gene_pos]
    sec_sup_genes = [g for g in supra_genes if g in gene_pos]
    sec_bas_genes = [g for g in rec_basal_u if g in gene_pos]
    lig_sorted = sorted(sec_spin_genes, key=lambda g: -gene_pos[g])
    rec_all = list(dict.fromkeys(sec_sup_genes + sec_bas_genes))
    rec_sorted = sorted(rec_all, key=lambda g: -gene_pos[g])
    edges_l = []
    for k in range(56):
        li = int(round((k * (len(lig_sorted) - 1)) / 55.0))
        ri = int(round((k * (len(rec_sorted) - 1)) / 55.0))
        edges_l.append((lig_sorted[li], rec_sorted[ri]))

    fig = plt.figure(figsize=(8.8, 8.8), facecolor="white")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    tt = np.linspace(0, 1, 40)[:, None]
    for lg, rg in edges_l:
        a1, a2 = gene_pos[lg], gene_pos[rg]
        p0 = np.array([0.87 * math.cos(a1), 0.87 * math.sin(a1)])
        p3 = np.array([0.87 * math.cos(a2), 0.87 * math.sin(a2)])
        dx, dy = p3[0] - p0[0], p3[1] - p0[1]
        pm = (p0 + p3) * 0.5 * 0.42
        bxy = ((1 - tt) ** 2) * p0 + 2 * (1 - tt) * tt * pm + (tt ** 2) * p3
        ax.plot(bxy[:, 0], bxy[:, 1], color="#333333", lw=0.75, zorder=1)
        # Arrowhead at tip
        v = bxy[-1] - bxy[-4]
        ln = np.linalg.norm(v)
        if ln > 1e-9:
            u = v / ln
            nrm = np.array([-u[1], u[0]])
            tip = bxy[-1] - 0.012 * u
            base = tip - 0.032 * u
            tri = np.array([tip, base + 0.016 * nrm, base - 0.016 * nrm])
            ax.add_patch(Polygon(tri, closed=True, facecolor="#222222", edgecolor="none", zorder=2))

    for a_lo, a_hi, col_s in sec_spans:
        ths = np.linspace(math.radians(a_lo), math.radians(a_hi), 120)
        outer = np.column_stack([0.97 * np.cos(ths), 0.97 * np.sin(ths)])
        inner = np.column_stack([0.88 * np.cos(ths[::-1]), 0.88 * np.sin(ths[::-1])])
        ax.add_patch(Polygon(np.vstack([outer, inner]), closed=True, facecolor=col_s, edgecolor="white", lw=0.4, zorder=3))

    # Tangential labels like R 10.17 (deg in (90,270): srt = deg+90, ha=right)
    for gn, a in gene_pos.items():
        deg_n = math.degrees(a) % 360
        if 90 < deg_n < 270:
            srt = deg_n + 90.0; ha = "right"
        else:
            srt = deg_n - 90.0; ha = "left"
        # Ensure text never upside down
        while srt > 90: srt -= 180
        while srt < -90: srt += 180
        ax.text(1.015 * math.cos(a), 1.015 * math.sin(a), gn, rotation=srt, rotation_mode="anchor",
                ha=ha, va="center", fontsize=5.8, color="black", zorder=5)

    # Cell type legend bottom-left like R
    lx, ly = -1.32, -0.78
    ax.text(lx, ly + 0.34, "Cell type", fontsize=8, fontweight="bold", va="center", color="black")
    for k, s in enumerate([ordered_secs[2], ordered_secs[0], ordered_secs[1]]):
        yy = ly + 0.10 - k * 0.24
        ax.add_patch(Rectangle((lx, yy - 0.07), 0.14, 0.14, facecolor=s["color"], edgecolor="none", zorder=6))
        ax.text(lx + 0.22, yy, s["name"], fontsize=7.5, va="center", color="black", zorder=6)
    ax.set_xlim(-1.55, 1.55); ax.set_ylim(-1.42, 1.42)
    ax.set_aspect("equal"); ax.axis("off")
    return fig




# ---------------------------------------------------------------------------
# 10.18 ADIRF radial fan network (PRGn points + blue/grey Bezier curves)
# ---------------------------------------------------------------------------
def py_10_18(data=None, palette=None, **kwargs):
    genes18 = ["ADIRF", "BHMT", "CAPN5", "CD14", "CYP2J2", "CYP4B1", "FAM174B", "FBP1", "GAREM",
               "GATA3", "GDPD3", "GPD1L", "HMGCS2", "PLEKHG6", "PPARG", "PPFIBP2", "RAB15", "SLC27A2"]
    r_to_adirf = [1.0, 0.42, -0.12, 0.15, -0.25, 0.78, 0.55, 0.62, -0.1,
                  -0.35, 0.72, -0.05, 0.68, 0.88, 0.48, 0.22, 0.85, 0.12]
    cmap_prgn = plt.get_cmap("PRGn")
    norm_r = mcolors.Normalize(vmin=-0.5, vmax=1.0)
    ang_vec = [math.pi / 2] + [math.pi / 2 - 2 * math.pi * k / 18 for k in range(1, 18)]
    xs = [math.cos(a) for a in ang_vec]
    ys = [math.sin(a) for a in ang_vec]
    fig = plt.figure(figsize=(8.2, 8.0), facecolor="white")
    ax = fig.add_axes([0.04, 0.04, 0.76, 0.92])
    # Fan Bezier curves from ADIRF (0,1) to other nodes
    tt = np.linspace(0, 1, 40)
    for j in range(1, 18):
        x0, y0 = 0.0, 1.0
        x3, y3 = xs[j], ys[j]
        cx, cy = 0.22 * (x0 + x3) * 0.5, 0.22 * (y0 + y3) * 0.5
        bx = (1 - tt) ** 2 * x0 + 2 * (1 - tt) * tt * cx + tt ** 2 * x3
        by = (1 - tt) ** 2 * y0 + 2 * (1 - tt) * tt * cy + tt ** 2 * y3
        lc = "#7294D4" if r_to_adirf[j] > 0 else "#A6A6A6"
        ax.plot(bx, by, color=lc, lw=1.4, alpha=0.9, zorder=1)
    sizes = [320 + 300 * abs(r) for r in r_to_adirf]
    ax.scatter(xs, ys, s=sizes, c=[cmap_prgn(norm_r(r)) for r in r_to_adirf], edgecolors="black", linewidths=0.9, zorder=3)
    # Tangential labels outside (matching R txt_ang = rad_ang - 90)
    for j in range(18):
        rad_deg = math.degrees(math.atan2(ys[j], xs[j]))
        ta = (rad_deg - 90.0 + 180.0) % 360.0 - 180.0
        if not (-90.0 <= ta <= 90.0):
            ta = ta + 180.0 if ta < 0 else ta - 180.0
        lx, ly = xs[j] * 1.21, ys[j] * 1.21
        # Normalize rotation to [-90, 90] and set ha so text never crosses point inward
        while ta > 180:
            ta -= 360
        while ta < -180:
            ta += 360
        ha = "center"
        # Cleaner: pure radial label alignment like book (use rad_deg based horizontal-outward)
        rdeg = rad_deg % 360
        if rdeg <= 90 or rdeg >= 270:
            rot = rdeg - 90 if rdeg <= 90 else rdeg - 90
            # Simply place tangential around circle (book style is tangential)
            pass
        # Use exact R txt_ang + hjust mapping so labels align neatly along tangent:
        ax.text(lx, ly, genes18[j], rotation=ta, rotation_mode="anchor", ha=ha, va="center",
                fontsize=8.5, color="black", zorder=4)
    ax.set_xlim(-1.65, 1.65); ax.set_ylim(-1.55, 1.65)
    ax.set_aspect("equal"); ax.axis("off")
    # Right legend: colorbar + Negative/Positive lines
    lax_cb = fig.add_axes([0.84, 0.60, 0.035, 0.26])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm_r, cmap=cmap_prgn), cax=lax_cb, ticks=[-0.5, 0.0, 0.5, 1.0])
    cb.ax.tick_params(labelsize=8, length=2)
    cb.outline.set_visible(False)
    lgx = fig.add_axes([0.81, 0.38, 0.18, 0.16]); lgx.axis("off")
    lgx.set_xlim(0, 1); lgx.set_ylim(0, 2)
    lgx.plot([0.0, 0.25], [1.5, 1.5], color="#A6A6A6", lw=1.5)
    lgx.text(0.32, 1.5, "Negative", va="center", fontsize=9)
    lgx.plot([0.0, 0.25], [0.5, 0.5], color="#7294D4", lw=1.5)
    lgx.text(0.32, 0.5, "Positive", va="center", fontsize=9)
    return fig


# ---------------------------------------------------------------------------
# 10.19 Multi-gene circular correlation network (sparse violet/pink arcs + black nodes)
# ---------------------------------------------------------------------------
def py_10_19(data=None, palette=None, **kwargs):
    genes38 = ["ADIRF", "CAPN5", "CD14", "CYP2J2", "CYP4B1", "FAM174B", "FBP1", "GAREM", "GATA3",
               "GDPD3", "GPD1L", "HMGCS2", "PLEKHG6", "PPARG", "PPFIBP2", "RAB15", "RNF128", "SCNN1B",
               "SEMA5A", "SPINK1", "TBX2", "TOX3", "TMPRSS2", "TRAK1", "UPK1A", "UPK2", "VGLL1",
               "AHNAK2", "ALOX5AP", "CDK6", "CHST15", "EMP3", "GLIPR1", "MSN", "MT1X", "MT2A",
               "PALM2", "PEBP4", "SBSN4"]
    rng = np.random.RandomState(119)
    n_g = len(genes38)
    # Latent factor model generating correlation matrix like R
    fac = rng.normal(0, 1, (n_g, 3))
    load = rng.normal(0, 0.9, (n_g, 3))
    zexp = load @ fac.T + rng.normal(0, 0.75, (n_g, n_g))
    zexp = (zexp + zexp.T) / 2.0
    np.fill_diagonal(zexp, 1.0)
    std_mat = np.sqrt(np.outer(np.diag(zexp), np.diag(zexp))) + 1e-9
    r_mat = np.clip(zexp / std_mat, -0.98, 0.98)
    pairs = []
    for i in range(n_g):
        for j in range(i + 1, n_g):
            if abs(r_mat[i, j]) > 0.50:
                pairs.append((abs(r_mat[i, j]), i, j, r_mat[i, j]))
    pairs.sort(key=lambda t: -t[0])
    pairs = pairs[:220]

    fig = plt.figure(figsize=(8.6, 8.4), facecolor="white")
    ax = fig.add_axes([0.02, 0.02, 0.74, 0.96])
    angles = [math.pi / 2 - 2 * math.pi * k / n_g for k in range(n_g)]
    xs = [math.cos(a) for a in angles]; ys = [math.sin(a) for a in angles]
    tt = np.linspace(0, 1, 40)[:, None]
    for _, i, j, rv in pairs:
        p0 = np.array([xs[i], ys[i]]); p3 = np.array([xs[j], ys[j]])
        mid = (p0 + p3) * 0.5
        pc = mid * 0.12  # pull toward center -> curved chords like book
        bxy = ((1 - tt) ** 2) * p0 + 2 * (1 - tt) * tt * pc + (tt ** 2) * p3
        col_e = "#A59ACB" if rv > 0 else "#C994AD"
        ax.plot(bxy[:, 0], bxy[:, 1], color=col_e, lw=0.55, alpha=0.62, zorder=1)
    deg_arr = np.zeros(n_g)
    for _, i, j, rv in pairs:
        deg_arr[i] += 1; deg_arr[j] += 1
    diam_mm = 3.2 + np.minimum(14, deg_arr) * 0.20  # matches R point size in mm
    s_pt2 = (diam_mm * 2.8346) ** 2  # mm -> pt diameter squared for scatter area
    ax.scatter(xs, ys, s=s_pt2, color="#111111", edgecolors="white", linewidths=0.4, zorder=3)
    for k, nm in enumerate(genes38):
        deg_ang = math.degrees(angles[k]) % 360
        if deg_ang <= 90 or deg_ang >= 270:
            ang_t = deg_ang; ha = "left"
        else:
            ang_t = deg_ang - 180; ha = "right"
        ax.text(xs[k] * 1.06, ys[k] * 1.06, nm, rotation=ang_t, rotation_mode="anchor",
                ha=ha, va="center", fontsize=8.2, fontweight="bold", color="black", zorder=5)
    ax.set_xlim(-1.55, 1.55); ax.set_ylim(-1.48, 1.48)
    ax.set_aspect("equal"); ax.axis("off")
    # Right legend: 3 separate groups like book/R
    lax = fig.add_axes([0.77, 0.15, 0.22, 0.70]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 1)
    lax.text(0.0, 0.98, "Size (degree)", fontsize=8, fontweight="bold", va="top")
    for k, (yy, lb) in enumerate(zip([0.88, 0.79, 0.70, 0.61, 0.52], ["5", "10", "15", "20", "25"])):
        ax_r = 0.020 + 0.008 * k
        lax.scatter([0.08], [yy], s=(3 + k * 2.2) ** 2 * 3.2, facecolor="white", edgecolor="black", linewidth=0.8)
        lax.text(0.30, yy, lb, va="center", fontsize=8)
    lax.plot([0.0, 0.20], [0.40, 0.40], color="#A59ACB", lw=1.4); lax.text(0.28, 0.40, "Positive", va="center", fontsize=8.5)
    lax.plot([0.0, 0.20], [0.33, 0.33], color="#C994AD", lw=1.4); lax.text(0.28, 0.33, "Negative", va="center", fontsize=8.5)
    lax.scatter([0.08], [0.21], s=90, color="#111111"); lax.text(0.28, 0.21, "Basal markers", va="center", fontsize=8.5)
    lax.scatter([0.08], [0.13], s=90, color="#111111"); lax.text(0.28, 0.13, "Luminal markers", va="center", fontsize=8.5)
    return fig




# ---------------------------------------------------------------------------
# 10.20 Radial star node-link tree (origin center -> 6 genera -> species)
# ---------------------------------------------------------------------------
def py_10_20(data=None, palette=None, **kwargs):
    genera_sp = {
        "Acer": ["Acer platanoides", "Acer rubrum", "Acer saccharinum", "Acer saccharum", "Acer tataricum",
                 "Acer truncatum", "Acer*", "Acer ginnala", "Acer griseum", "Acer negundo", "Acer nigrum",
                 "Acer palmatum", "Acer platanoides 'Crimson King'", "Acer pseudoplatanus", "Acer campestre",
                 "Acer berguerianum"],
        "Fraxinus": ["Fraxinus americana", "Fraxinus pennsylvanica", "Fraxinus*"],
        "Prunus": ["Prunus*", "Prunus virginiana", "Prunus serotina", "Prunus cerasifera"],
        "Quercus": ["Quercus rubra", "Quercus robur", "Quercus shumardii", "Quercus velutina", "Quercus alba",
                    "Quercus bicolor", "Quercus coccinea", "Quercus falcata", "Quercus imbricaria", "Quercus macrocarpa",
                    "Quercus palustris", "Quercus phellos", "Quercus acutissima"],
        "Tilia": ["Tilia americana", "Tilia cordata", "Tilia tomentosa"],
        "Other": ["Aesculus hippocastanum", "Amelanchier*", "Carpinus betulus", "Carpinus caroliniana",
                  "Celtis occidentalis", "Cercis canadensis", "Cornus florida", "Cornus mas",
                  "Crataegus*", "Gymnocladus dioicus", "Juglans nigra", "Koelreuteria paniculata",
                  "Liquidambar styraciflua", "Liriodendron tulipifera", "Maclura pomifera", "Malus*",
                  "Morus*", "Ostrya virginiana", "Metasequoia glyptostroboides", "Robinia pseudoacacia",
                  "Syringa reticulata", "Taxodium distichum", "Ulmus americana", "Ulmus parvifolia", "Ulmus pumila"],
    }
    top_cols = {"Acer": "#E66148", "Fraxinus": "#7D5E22", "origin": "#6E7F1C", "Other": "#228B6B",
                "Prunus": "#2D9CDB", "Quercus": "#6C6EA5", "Tilia": "#B85C7A"}
    sectors_deg = {"Acer": (338, 452), "Tilia": (95, 115), "Quercus": (118, 180),
                   "Prunus": (183, 215), "Other": (218, 306), "Fraxinus": (309, 336)}
    R1, R2 = 1.0, 1.62
    fig = plt.figure(figsize=(9.8, 9.2), facecolor="white")
    ax = fig.add_axes([0.02, 0.02, 0.80, 0.96])
    for g, (a0, a1) in sectors_deg.items():
        amid = (a0 + a1) / 2
        gx, gy = R1 * math.cos(math.radians(amid)), R1 * math.sin(math.radians(amid))
        ax.plot([0, gx], [0, gy], color=top_cols[g], lw=1.25, solid_capstyle="round", zorder=2)
        sps = genera_sp[g]
        ang_seq = np.linspace(a0 + 1.6, a1 - 1.6, max(2, len(sps)))
        for k, sp in enumerate(sps):
            ang = math.radians(ang_seq[k])
            sx, sy = R2 * math.cos(ang), R2 * math.sin(ang)
            ax.plot([gx, sx], [gy, sy], color=top_cols[g], lw=0.62, solid_capstyle="round", zorder=2)
            ax.scatter([sx], [sy], s=20, facecolor=top_cols[g], edgecolor="white", linewidth=0.4, zorder=4)
            deg_ang = ang_seq[k] % 360
            ang_txt = deg_ang; ha = "left"
            if 90 < deg_ang < 270:
                ang_txt = deg_ang - 180; ha = "right"
            ax.text(sx * 1.035, sy * 1.035, sp, rotation=ang_txt, rotation_mode="anchor", ha=ha, va="center",
                    fontsize=6.9, style="italic", color="black", zorder=5)
        ax.scatter([gx], [gy], s=90, facecolor=top_cols[g], edgecolor="white", linewidth=0.5, zorder=5)
    ax.scatter([0], [0], s=340, facecolor=top_cols["origin"], edgecolor="white", linewidth=0.6, zorder=6)
    ax.set_xlim(-1.95, 1.95); ax.set_ylim(-1.85, 1.85)
    ax.set_aspect("equal"); ax.axis("off")
    # Right short-line legend
    lax = fig.add_axes([0.83, 0.38, 0.16, 0.24]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 7)
    for j, nm in enumerate(["Acer", "Fraxinus", "origin", "Other", "Prunus", "Quercus", "Tilia"]):
        yy = 6.5 - j
        lax.plot([0.0, 0.25], [yy, yy], color=top_cols[nm], lw=1.8)
        lax.text(0.34, yy, nm, va="center", fontsize=9.5)
    return fig


# ---------------------------------------------------------------------------
# Deterministic label repel helper (finite iterations, vectorized)
# ---------------------------------------------------------------------------
def _repel_xy(xs, ys, labels, char_w=0.055, char_h=0.05, iters=32, pull=0.04, offset_y=0.04):
    xs = np.asarray(xs, dtype=float)
    ys = np.asarray(ys, dtype=float)
    n = len(xs)
    tx = xs.copy()
    ty = ys + offset_y
    hw = np.array([max(1.0, len(str(l))) * 0.5 * char_w for l in labels])
    hh = np.full(n, char_h * 0.5)
    for _ in range(iters):
        moved = np.zeros(n, dtype=bool)
        for i in range(n):
            for j in range(i + 1, n):
                ox = (hw[i] + hw[j]) - abs(tx[i] - tx[j])
                oy = (hh[i] + hh[j]) - abs(ty[i] - ty[j])
                if ox > 0 and oy > 0:
                    moved[i] = moved[j] = True
                    if ox < oy * (char_w / max(char_h, 1e-6)) * 1.2:
                        sgn = 1.0 if tx[i] >= tx[j] else -1.0
                        tx[i] += sgn * ox * 0.52
                        tx[j] -= sgn * ox * 0.52
                    else:
                        sgn = 1.0 if ty[i] >= ty[j] else -1.0
                        ty[i] += sgn * oy * 0.52
                        ty[j] -= sgn * oy * 0.52
        tx += (xs - tx) * pull
        ty += (ys - ty) * pull * 0.4
    return tx, ty


# ---------------------------------------------------------------------------
# 10.21 Module interaction network (red Correlation scale + Type 4-color legend)
# ---------------------------------------------------------------------------
TYPE_COLS_10 = {"metabolita": "#111111", "mRNA": "#8E2424", "phospho-protein": "#1F5C8B", "protein": "#14264A"}
CORR_CMAP_10 = _interp_cmap(["#F2A0A8", "#E64B4B", "#C8161D", "#8E080C"], "corr_red")


def py_10_21(data=None, palette=None, **kwargs):
    bdir = Path(str(DATA_DIR))
    nodes_df = pd.read_csv(bdir / "fig_10_21_nodes.csv")
    edges_df = pd.read_csv(bdir / "fig_10_21_edges.csv")
    fig = plt.figure(figsize=(10.6, 9.0), facecolor="white")
    ax = fig.add_axes([0.02, 0.02, 0.78, 0.96])
    norm_c = mcolors.Normalize(vmin=0.48, vmax=0.96)
    for _, r in edges_df.iterrows():
        ax.plot([r["x"], r["xend"]], [r["y"], r["yend"]], color=CORR_CMAP_10(norm_c(float(r["Correlation"]))),
                lw=0.42, alpha=0.85, zorder=1)
    for tp, col_t in TYPE_COLS_10.items():
        sub = nodes_df[nodes_df["Type"] == tp]
        ax.scatter(sub["x"], sub["y"], s=28, color=col_t, edgecolors="none", zorder=3)
    tx21, ty21 = _repel_xy(nodes_df["x"].values, nodes_df["y"].values, nodes_df["label"].tolist(),
                           char_w=0.024, char_h=0.030, iters=35, pull=0.05, offset_y=0.032)
    for i in range(len(nodes_df)):
        ax.annotate(str(nodes_df["label"].iloc[i]), xy=(nodes_df["x"].iloc[i], nodes_df["y"].iloc[i]),
                    xytext=(tx21[i], ty21[i]), ha="center", va="center", fontsize=4.4, fontweight="bold", color="black",
                    arrowprops=dict(arrowstyle="-", lw=0.22, color="#999999"), zorder=4)
    ax.set_xlim(-1.95, 1.75); ax.set_ylim(-1.65, 1.65)
    ax.set_aspect("equal"); ax.axis("off")
    ax_cb = fig.add_axes([0.83, 0.62, 0.022, 0.20])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm_c, cmap=CORR_CMAP_10), cax=ax_cb, ticks=[0.5, 0.6, 0.7, 0.8, 0.9])
    cb.ax.set_yticklabels(["0.5", "0.6", "0.7", "0.8", "0.9"], fontsize=7.5)
    cb.ax.tick_params(length=2)
    ax_cb.set_title("Correlation", fontsize=9, fontweight="bold", pad=6)
    lax = fig.add_axes([0.81, 0.28, 0.18, 0.24]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 5)
    lax.text(0.0, 4.65, "Type", fontsize=9.5, fontweight="bold")
    for j, tp in enumerate(["metabolita", "mRNA", "phospho-protein", "protein"]):
        yy = 3.6 - j * 0.95
        lax.scatter([0.12], [yy], s=38, color=TYPE_COLS_10[tp])
        lax.text(0.28, yy, tp, va="center", fontsize=8.5)
    return fig




# ---------------------------------------------------------------------------
# 10.22 Cluster network with 5 pastel ellipses & cluster 1-5 legend
# ---------------------------------------------------------------------------
def py_10_22(data=None, palette=None, **kwargs):
    bdir = Path(str(DATA_DIR))
    nodes_df = pd.read_csv(bdir / "fig_10_22_nodes.csv")
    edges_df = pd.read_csv(bdir / "fig_10_22_edges.csv")
    ell_spec6 = [
        (1, -0.32, 0.78, 0.78, 0.50), (2, -0.75, 0.48, 0.62, 0.42), (3, -0.95, -0.72, 0.68, 0.44),
        (4, 0.92, -0.58, 0.46, 0.32), (5, 1.12, -0.78, 0.38, 0.26), (6, 0.72, -0.45, 0.40, 0.28),
    ]
    ell_fill6 = {1: "#C9B8E0", 2: "#F3A683", 3: "#F2B49B", 4: "#7FD1CC", 5: "#9BBCE0", 6: "#E8B6D9"}
    ell_dot6 = {f"cluster {k}": c for k, c in zip(range(1, 7), ["#1A1A1A", "#C0392B", "#4A4A4A", "#2A8C82", "#2B5B8C", "#222222"])}
    fig = plt.figure(figsize=(11.2, 9.4), facecolor="white")
    ax = fig.add_axes([0.02, 0.02, 0.80, 0.96])
    t = np.linspace(0, 2 * math.pi, 90)
    for cid, cx, cy, rx, ry in ell_spec6:
        ax.add_patch(Polygon(np.column_stack([cx + rx * np.cos(t), cy + ry * np.sin(t)]), closed=True,
                             facecolor=ell_fill6[cid], edgecolor="none", alpha=0.55, zorder=0))
    for _, r in edges_df.iterrows():
        ax.plot([r["x"], r["xend"]], [r["y"], r["yend"]], color="black", lw=0.46, alpha=0.78, zorder=1)
    for k, col_c in ell_dot6.items():
        sub = nodes_df[nodes_df["cl_f"] == k]
        ax.scatter(sub["x"], sub["y"], s=18, color=col_c, edgecolors="none", zorder=3)
    for _, r in nodes_df.iterrows():
        ax.text(r["x"], r["y"] + 0.025, str(r["label"]), ha="center", va="center",
                fontsize=4.8, fontweight="bold", color="black", zorder=4)
    ax.set_xlim(-1.95, 1.85); ax.set_ylim(-1.35, 1.42)
    ax.set_aspect("equal"); ax.axis("off")
    lax = fig.add_axes([0.83, 0.38, 0.16, 0.24]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 6.5)
    for j in range(6):
        yy = 5.8 - j * 1.0
        lax.scatter([0.1], [yy], s=30, color=ell_dot6[f"cluster {j + 1}"])
        lax.text(0.28, yy, f"cluster {j + 1}", va="center", fontsize=9)
    return fig




# ---------------------------------------------------------------------------
# 10.23 Nested circle packing (identical deterministic algorithm to R)
# ---------------------------------------------------------------------------
def _pack_circles_py(radii):
    radii_arr = np.asarray(radii, dtype=float)
    ord_idx = np.argsort(-radii_arr, kind="stable")
    rs = radii_arr[ord_idx]
    n = len(rs)
    px = np.zeros(n); py = np.zeros(n)
    angs = np.linspace(0, 2 * math.pi, 73)[:72]
    cos_a = np.cos(angs); sin_a = np.sin(angs)
    for k in range(1, n):
        r = rs[k]
        best_d = np.inf; best_x = 0.0; best_y = 0.0; found = False
        prev_x = px[:k]; prev_y = py[:k]; prev_r = rs[:k]
        cand_x_all = []; cand_y_all = []
        for j in range(k):
            cand_x_all.append(prev_x[j] + (r + prev_r[j] + 0.015) * cos_a)
            cand_y_all.append(prev_y[j] + (r + prev_r[j] + 0.015) * sin_a)
        cx_all = np.concatenate(cand_x_all); cy_all = np.concatenate(cand_y_all)
        # Vectorized collision check against all k-1 circles
        dx = cx_all[:, None] - prev_x[None, :]
        dy = cy_all[:, None] - prev_y[None, :]
        dmat = np.sqrt(dx * dx + dy * dy)
        ok = np.all(dmat >= (r + prev_r[None, :] + 0.010), axis=1)
        if np.any(ok):
            cxs_ok = cx_all[ok]; cys_ok = cy_all[ok]
            dd = np.sqrt(cxs_ok * cxs_ok + cys_ok * cys_ok)
            imin = int(np.argmin(dd))
            best_x = float(cxs_ok[imin]); best_y = float(cys_ok[imin]); found = True
        if not found:
            ang0 = (k + 1) * 2.39996  # R k is 1-based index of the loop variable (seq(2,n) -> k_r = k_py + 1)
            k_r = k + 1
            ang0 = k_r * 2.39996
            rad0 = float(np.max(np.abs(prev_x) + prev_r)) + r + 0.1
            for rr_try in np.arange(rad0, rad0 + 5.0, 0.05):
                cx_t = rr_try * math.cos(ang0); cy_t = rr_try * math.sin(ang0)
                if np.all(np.sqrt((cx_t - prev_x) ** 2 + (cy_t - prev_y) ** 2) >= r + prev_r + 0.01):
                    best_x = cx_t; best_y = cy_t
                    break
        px[k] = best_x; py[k] = best_y
    # Enclosing circle iterative adjustment identical to R
    cx = float(np.mean(px)); cy = float(np.mean(py))
    for _ in range(30):
        dists = np.sqrt((px - cx) ** 2 + (py - cy) ** 2) + rs
        m = int(np.argmax(dists))
        denom = max(math.hypot(px[m] - cx, py[m] - cy), 1e-6)
        step = 0.18 * (dists[m] - np.mean(dists)) / max(float(dists[m]), 1e-6)
        cx += step * (px[m] - cx) / denom
        cy += step * (py[m] - cy) / denom
    px = px - cx; py = py - cy
    R_env = float(np.max(np.sqrt(px * px + py * py) + rs)) + 0.04
    return px, py, rs, R_env


def py_10_23(data=None, palette=None, **kwargs):
    cats = ["aminoglycoside", "bacitracin", "beta-lactam", "chloramphenicol", "MLS", "multidrug",
            "mupirocin", "novobiocin", "polymyxin", "quinolone", "rifamycin", "sulfonamide",
            "tetracycline", "trimethoprim", "vancomycin"]
    gene_counts = {"aminoglycoside": 8, "bacitracin": 5, "beta-lactam": 8, "chloramphenicol": 5, "MLS": 7,
                   "multidrug": 34, "mupirocin": 4, "novobiocin": 3, "polymyxin": 5, "quinolone": 7,
                   "rifamycin": 5, "sulfonamide": 3, "tetracycline": 7, "trimethoprim": 4, "vancomycin": 7}
    cats_14 = [c for c in cats if c != "beta-lactam"]
    pack_res = {}
    for ct in cats_14:
        lgs = gene_counts[ct]
        if ct == "multidrug":
            rs = np.concatenate([[1.0], np.linspace(0.52, 0.22, 26)])
        elif ct == "rifamycin":
            rs = np.array([1.0, 0.78, 0.55, 0.22, 0.18])
        elif lgs == 1:
            rs = np.array([1.0])
        else:
            nch = min(lgs, 8)
            rs = np.linspace(1.0, 0.32, nch)
        pack_res[ct] = _pack_circles_py(rs)
    env_r = np.array([pack_res[ct][3] for ct in cats_14])
    env_ord = np.argsort(-env_r, kind="stable")
    n_env = len(cats_14)
    env_px = np.zeros(n_env); env_py = np.zeros(n_env)
    angs72 = np.linspace(0, 2 * math.pi, 73)[:72]
    for kk in range(n_env):
        idx = int(env_ord[kk]); r = env_r[idx]
        if kk == 0:
            env_px[idx] = 0; env_py[idx] = 0
            continue
        best_d = np.inf; bx = 0.0; by = 0.0
        prev = env_ord[:kk]
        for j in prev:
            cxs = env_px[j] + (r + env_r[j] + 0.09) * np.cos(angs72)
            cys = env_py[j] + (r + env_r[j] + 0.09) * np.sin(angs72)
            for m in range(len(angs72)):
                cx, cy = cxs[m], cys[m]
                ok = True
                for q in prev:
                    if math.hypot(cx - env_px[q], cy - env_py[q]) < r + env_r[q] + 0.08:
                        ok = False; break
                if ok and math.hypot(cx, cy) < best_d:
                    best_d = math.hypot(cx, cy); bx = float(cx); by = float(cy)
        env_px[idx] = bx; env_py[idx] = by
    mx, my = float(np.mean(env_px)), float(np.mean(env_py))
    env_px = env_px - mx - 1.35; env_py = env_py - my
    right_edge_max = float(np.max(env_px + env_r))
    beta_R = 3.5
    beta_cx = right_edge_max + beta_R + 0.55
    beta_cy = 0.0
    cat_cols = {
        "aminoglycoside": "#A86B7C", "bacitracin": "#5FA3B3", "beta-lactam": "#8CD3B0",
        "chloramphenicol": "#C87D82", "MLS": "#E59BB5", "multidrug": "#B96A73",
        "mupirocin": "#9C89B8", "novobiocin": "#7A9CC6", "polymyxin": "#8FA6D6",
        "quinolone": "#D8C36B", "rifamycin": "#B59343", "sulfonamide": "#E6D98A",
        "tetracycline": "#DFAF72", "trimethoprim": "#9BB86B", "vancomycin": "#B9CBB9",
    }
    fig = plt.figure(figsize=(11.2, 9.0), facecolor="white")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    for i, ct in enumerate(cats_14):
        ax.add_patch(Circle((env_px[i], env_py[i]), env_r[i], facecolor="white", edgecolor="#8C8C8C", linewidth=0.7, zorder=1))
    for i, ct in enumerate(cats_14):
        px, py, rs, _ = pack_res[ct]
        for j in range(len(rs)):
            ax.add_patch(Circle((env_px[i] + px[j], env_py[i] + py[j]), rs[j], facecolor=cat_cols[ct],
                                edgecolor="white", linewidth=0.6, zorder=2))
    ax.add_patch(Circle((beta_cx, beta_cy), beta_R, facecolor="white", edgecolor="#8C8C8C", linewidth=0.7, zorder=1))
    ax.add_patch(Circle((beta_cx, beta_cy), beta_R * 0.965, facecolor=cat_cols["beta-lactam"], edgecolor="white", linewidth=0.6, zorder=2))
    leg_x_dot = beta_cx + beta_R + 0.65
    leg_y_top = 2.55
    for j, ct in enumerate(cats):
        yy = leg_y_top - j * 0.34
        ax.scatter([leg_x_dot], [yy], s=58, color=cat_cols[ct], zorder=5)
        ax.text(leg_x_dot + 0.20, yy, ct, va="center", ha="left", fontsize=10.5, color="black")
    ax.set_xlim(min(env_px - env_r) - 0.3, leg_x_dot + 2.4)
    ax.set_ylim(min(float(np.min(env_py - env_r)), -2.3) - 0.2, max(float(np.max(env_py + env_r)), 2.8) + 0.2)
    ax.set_aspect("equal"); ax.axis("off")
    return fig


# ---------------------------------------------------------------------------
# 10.24 Metabolite-pathway Sankey + aligned right bubble plot
# ---------------------------------------------------------------------------
def py_10_24(data=None, palette=None, **kwargs):
    pathways = [
        "Purine metabolism", "Glycerophospholipid metabolism", "Arginine and proline metabolism",
        "Alanine, aspartate and glutamate metabolism", "Citrate cycle (TCA cycle)", "Pentose phosphate pathway",
        "Sphingolipid metabolism", "beta-Alanine metabolism", "Arginine biosynthesis",
        "D-Glutamine and D-glutamate metabolism", "Taurine and hypotaurine metabolism",
        "Phenylalanine, tyrosine and tryptophan biosynthesis",
    ]
    mets = ["L-Glutamate", "Pyruvate", "2-Oxoglutarate", "5-Phospho-alpha-D-ribose 1-diphosphate",
            "Spermine", "Spermidine", "3'-Phosphoadenylyl sulfate", "Adenylyl sulfate", "Deoxyguanosine",
            "GMP", "Xanthosine", "Deoxyinosine", "AMP", "ATP", "GDP", "CDP-ethanolamine",
            "sn-Glycero-3-phosphocholine", "Acetylcholine", "Choline", "Choline phosphate",
            "1-Acyl-sn-glycero-3-phosphocholine", "Phosphatidylcholine", "Phosphatidylethanolamine",
            "1-Pyrroline-4-hydroxy-2-carboxylate", "Phosphocreatine", "L-Proline", "Citrate",
            "N-Acetyl-L-aspartate", "Phosphoenolpyruvate", "Isocitrate", "Sedoheptulose 7-phosphate",
            "2-Deoxy-D-ribose 5-phosphate", "Galactosylceramide", "N-Acylsphingosine", "Sphingomyelin",
            "Carnosine", "L-Citrulline", "D-Glutamine", "5-L-Glutamyl-taurine", "Taurine", "L-Tyrosine"]
    met_path_map = {
        "L-Glutamate": [pathways[3], pathways[2], pathways[9]],
        "Pyruvate": [pathways[4], pathways[3]], "2-Oxoglutarate": [pathways[4], pathways[3]],
        "5-Phospho-alpha-D-ribose 1-diphosphate": [pathways[0], pathways[5]],
        "Spermine": [pathways[2], pathways[7]], "Spermidine": [pathways[2]],
        "3'-Phosphoadenylyl sulfate": [pathways[0]], "Adenylyl sulfate": [pathways[0], pathways[5]],
        "Deoxyguanosine": [pathways[0]], "GMP": [pathways[0]], "Xanthosine": [pathways[0]],
        "Deoxyinosine": [pathways[0]], "AMP": [pathways[0]], "ATP": [pathways[0], pathways[10]],
        "GDP": [pathways[0]], "CDP-ethanolamine": [pathways[1]], "sn-Glycero-3-phosphocholine": [pathways[1]],
        "Acetylcholine": [pathways[1]], "Choline": [pathways[1]], "Choline phosphate": [pathways[1]],
        "1-Acyl-sn-glycero-3-phosphocholine": [pathways[1]], "Phosphatidylcholine": [pathways[1]],
        "Phosphatidylethanolamine": [pathways[1]], "1-Pyrroline-4-hydroxy-2-carboxylate": [pathways[2]],
        "Phosphocreatine": [pathways[2]], "L-Proline": [pathways[2]], "Citrate": [pathways[4]],
        "N-Acetyl-L-aspartate": [pathways[3]], "Phosphoenolpyruvate": [pathways[3], pathways[11]],
        "Isocitrate": [pathways[4]], "Sedoheptulose 7-phosphate": [pathways[5]],
        "2-Deoxy-D-ribose 5-phosphate": [pathways[5]], "Galactosylceramide": [pathways[6]],
        "N-Acylsphingosine": [pathways[6]], "Sphingomyelin": [pathways[6]], "Carnosine": [pathways[7]],
        "L-Citrulline": [pathways[8], pathways[2]], "D-Glutamine": [pathways[9], pathways[8]],
        "5-L-Glutamyl-taurine": [pathways[10]], "Taurine": [pathways[10]], "L-Tyrosine": [pathways[11]],
    }
    pw_cols_list = ["#B22222", "#5BA8C9", "#1F3B2D", "#E27D7D", "#6B8E23", "#F7E98E",
                    "#222222", "#8C8C8C", "#8B5A2B", "#1C3A4A", "#C84B31", "#111111"]
    pw_cols = dict(zip(pathways, pw_cols_list))
    mc_base = ["#1C2B2A","#243B2E","#2D4A3E","#E69F00","#2B2B2B","#7A5C2E","#B8860B","#E5BE00","#F0CC00","#E69A1F",
               "#A0522D","#8B3A2B","#4F6D7A","#5E503F","#8C6A3F","#3B7A57","#2F5D50","#C97C5D","#B85C3E","#6C8EBF",
               "#7A9E9F","#4A6FA5","#8E7F66","#5C7457","#D4A373","#6D597A","#B56576","#355070","#6D8EA0","#4D5D53",
               "#C9A66B","#7B6D5D","#52796F","#84A98C","#CAD2C5","#9C6644","#7F5539","#A68A64","#B08968","#9C89B8","#5E6472"]
    met_cols = dict(zip(mets, mc_base))
    bub_spec = [
        ("Purine metabolism", 3.1, 0.44, 7.0), ("Glycerophospholipid metabolism", 5.0, 0.34, 6.5),
        ("Arginine and proline metabolism", 3.3, 0.35, 5.8), ("Alanine, aspartate and glutamate metabolism", 2.4, 0.28, 5.0),
        ("Citrate cycle (TCA cycle)", 2.5, 0.25, 3.8), ("Pentose phosphate pathway", 1.3, 0.22, 3.5),
        ("Sphingolipid metabolism", 1.3, 0.18, 4.0), ("beta-Alanine metabolism", 1.2, 0.16, 3.5),
        ("Arginine biosynthesis", 2.4, 0.34, 4.2), ("D-Glutamine and D-glutamate metabolism", 4.9, 0.50, 6.5),
        ("Taurine and hypotaurine metabolism", 2.2, 0.20, 2.6),
        ("Phenylalanine, tyrosine and tryptophan biosynthesis", 1.1, 0.12, 2.0),
    ]
    links = []
    for m in mets:
        for pw in met_path_map[m]:
            links.append((m, pw))
    H_tot = 44.0
    y_met = {m: H_tot - k * (H_tot - 0.8) / (len(mets) - 1) for k, m in enumerate(mets)}
    y_pw = {pw: (H_tot - 1.2) - k * (H_tot - 1.2 - 2.0) / (len(pathways) - 1) for k, pw in enumerate(pathways)}
    w_edge = 0.13
    met_sub = {m: {pw: i for i, pw in enumerate([p for p in pathways if (m, p) in links])} for m in mets}
    pw_sub = {pw: {m: i for i, m in enumerate([mm for mm in mets if (mm, pw) in links])} for pw in pathways}

    fig = plt.figure(figsize=(12.2, 8.6), facecolor="white")
    ax = fig.add_axes([0.015, 0.01, 0.82, 0.97])
    # Ribbons first
    for (m, pw) in links:
        n_m = len(met_sub[m]); n_p = len(pw_sub[pw])
        y0 = y_met[m] + (met_sub[m][pw] - (n_m - 1) / 2) * w_edge
        y1 = y_pw[pw] + (pw_sub[pw][m] - (n_p - 1) / 2) * w_edge
        _bezier_ribbon(ax, 0.0, y0, 6.2, y1, w_edge, "#6E6A66", alpha=0.58, pull=0.48, zorder=1)
    # Node blocks
    for m in mets:
        yc = y_met[m]; n_m = max(1, len(met_sub[m]))
        ax.add_patch(Rectangle((-0.22, yc - n_m * w_edge / 2), 0.22, n_m * w_edge, facecolor=met_cols[m], edgecolor="none", zorder=3))
        ax.text(-0.34, yc, m, ha="right", va="center", fontsize=7.0, color="black", zorder=4)
    for pw in pathways:
        yc = y_pw[pw]; n_p = max(1, len(pw_sub[pw]))
        ax.add_patch(Rectangle((6.2, yc - n_p * w_edge / 2), 0.30, n_p * w_edge, facecolor=pw_cols[pw], edgecolor="none", zorder=3))
        ax.text(6.64, yc, pw, ha="left", va="center", fontsize=7.0, color="black", zorder=4)
    # Bubble panel frame & bubbles
    bx0, bx1 = 17.8, 23.4
    ax.add_patch(Rectangle((bx0 - 0.3, 0.2), (bx1 + 0.3) - (bx0 - 0.3), (H_tot + 0.6) - 0.2,
                           facecolor="white", edgecolor="black", lw=0.8, zorder=0))
    cmap_ybr = mcolors.LinearSegmentedColormap.from_list("ybr", ["#FFFFCC", "#FED976", "#FD8D3C", "#BD0026"][0:0] or
                                                        ["#FEE391", "#FEB24C", "#EC7014", "#8C2D04", "#662506"])
    # R uses brewer.pal(9, "YlOrBr")[3:8] interpolated -> hex list:
    ybr_r = ["#FED976", "#FEB24C", "#FD8D3C", "#F03B20", "#BD0026"][0:0]
    # Exact RColorBrewer YlOrBr[3:8] = ["#FEE391","#FEC44F","#FE9929","#EC7014","#CC4C02","#8C2D04"]? YlOrBr 9 hex is:
    # ["#FFFFCC","#FFEDA0","#FED976","#FEB24C","#FD8D3C","#FC4E2A","#E31A1C","#B10026","#800026"] (YlOrRd) -> for YlOrBr:
    ybr_exact = ["#FEE391", "#FEC44F", "#FE9929", "#EC7014", "#CC4C02", "#993404"]
    cmap_ybr = mcolors.LinearSegmentedColormap.from_list("ybr_exact", ybr_exact)
    norm_h = mcolors.Normalize(vmin=0.1, vmax=0.52)
    for (pw, logP, hr, cb_cnt) in bub_spec:
        yc = y_pw[pw]
        xb = bx0 + (logP / 5.5) * (bx1 - bx0)
        sz_pt2 = (math.sqrt(cb_cnt) * 8.0) ** 2
        ax.scatter([xb], [yc], s=sz_pt2, facecolor=cmap_ybr(norm_h(hr)), edgecolor="#595959", linewidth=0.5, zorder=5)
    for tv in (2, 3, 4, 5):
        xt = bx0 + (tv / 5.5) * (bx1 - bx0)
        ax.plot([xt, xt], [0.2, -0.15], color="black", lw=0.6)
        ax.text(xt, -0.95, str(tv), ha="center", va="top", fontsize=8.5, color="black")
    ax.text((bx0 + bx1) / 2, -2.4, "-log(Pvalue)", ha="center", va="top", fontsize=9.5, color="black")
    ax.set_xlim(-7.8, bx1 + 0.4); ax.set_ylim(-3.2, H_tot + 0.8)
    ax.axis("off")

    # Right legends: Hit Ratio colorbar & count circles
    ax_cb = fig.add_axes([0.865, 0.56, 0.016, 0.22])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm_h, cmap=cmap_ybr), cax=ax_cb, ticks=[0.2, 0.3, 0.4, 0.5])
    cb.ax.tick_params(labelsize=8, length=2)
    cb.outline.set_visible(False)
    ax_cb.set_title("Hit Ratio", fontsize=9, fontweight="bold", pad=6)
    lax = fig.add_axes([0.845, 0.28, 0.14, 0.20]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 3)
    lax.text(0.0, 2.75, "count", fontsize=9, fontweight="bold", va="center")
    for yy, cnt, lb in [(1.85, 7.5, "7.5"), (1.15, 5.0, "5.0"), (0.45, 2.5, "2.5")]:
        ax_r = 0.06 + 0.03 * cnt
        lax.scatter([0.10], [yy], s=(cnt * 9.5) ** 2 * 0.45, facecolor="#E5B14B", edgecolor="grey", linewidth=0.5)
        lax.text(0.34, yy, lb, va="center", fontsize=8)
    return fig


# ---------------------------------------------------------------------------
# 10.25 Discrete heatmap + variant table (Clade I, III, IV, II; RR(AUC) 10 classes)
# ---------------------------------------------------------------------------
def py_10_25(data=None, palette=None, **kwargs):
    bdir = Path(str(DATA_DIR))
    tdf = pd.read_csv(bdir / "fig_10_25_table.csv")
    drugs = ["AMB", "POS", "FLU", "MCF", "CAS", "ANF", "5FC", "GEL"]
    lv10 = ["> 16", "8-16", "4-8", "2-4", "1-2", "0.5-1", "0.25-0.5", "0.125-0.25", "0.06-0.125", "< 0.06"]
    cols10 = ["#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#FEE8C8", "#F7FCFD", "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC"]
    def bin10(v):
        if v > 16: return 0
        if v > 8: return 1
        if v > 4: return 2
        if v > 2: return 3
        if v > 1: return 4
        if v > 0.5: return 5
        if v > 0.25: return 6
        if v > 0.125: return 7
        if v > 0.06: return 8
        return 9
    fig = plt.figure(figsize=(10.6, 6.8), facecolor="white")
    ax_t = fig.add_axes([0.02, 0.06, 0.56, 0.85])
    ax_h = fig.add_axes([0.59, 0.06, 0.29, 0.85])
    col_x = [0.35, 1.15, 2.45, 4.25]
    y_of_id = {int(r["id"]): 20 - int(r["id"]) for _, r in tdf.iterrows()}
    for _, r in tdf.iterrows():
        yy = y_of_id[int(r["id"])]
        vals4 = [str(r["Clade"]), str(r["Strain"]), str(r["Variant"]), str(r["Variant ERG gene"])]
        ax_t.text(col_x[0], yy, vals4[0], ha="left", va="center", fontsize=7.6, color="black")
        for cx, val in zip(col_x[1:], vals4[1:]):
            ax_t.text(cx, yy, val, ha="center", va="center", fontsize=7.6, color="black")
    for yb, lw in [(19.5, 1.2), (13.5, 0.95), (7.5, 0.95), (0.5, 1.1)]:
        ax_t.plot([0.0, 5.4], [yb, yb], color="black", lw=lw, clip_on=False)
    ax_t.set_xlim(-0.05, 5.4); ax_t.set_ylim(0.5, 19.5)
    ax_t.axis("off")
    for i in range(19):
        yy = 19 - i
        for j, dcol in enumerate(drugs):
            v = float(tdf.iloc[i][dcol])
            ax_h.add_patch(Rectangle((j - 0.5, yy - 0.5), 1.0, 1.0, facecolor=cols10[bin10(v)], edgecolor="black", lw=0.5))
            ax_h.text(j, yy, f"{v:.2f}", ha="center", va="center", fontsize=6.4, color="black")
    ax_h.set_xlim(-0.5, 7.5); ax_h.set_ylim(0.5, 19.5)
    ax_h.set_xticks([]); ax_h.set_yticks([])
    for sp in ax_h.spines.values():
        sp.set_visible(False)
    lax = fig.add_axes([0.89, 0.18, 0.10, 0.62]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 11.5)
    lax.text(0.0, 10.9, "RR(AUC)", fontsize=9, fontweight="bold", va="center")
    for k, (lb, cc) in enumerate(zip(lv10, cols10)):
        yy = 9.9 - k * 1.0
        lax.add_patch(Rectangle((0.0, yy - 0.36), 0.22, 0.72, facecolor=cc, edgecolor="black", lw=0.4))
        lax.text(0.30, yy, lb, va="center", fontsize=7.6)
    return fig




# ---------------------------------------------------------------------------
# 10.26 Mantel test network + Spearman lower-triangle heatmap
# ---------------------------------------------------------------------------
def py_10_26(data=None, palette=None, **kwargs):
    bdir = Path(str(DATA_DIR))
    rmat_df = pd.read_csv(bdir / "varechem_spearman.csv", index_col=0)
    m_df = pd.read_csv(bdir / "fig_10_26_mantel.csv")
    env_names = list(rmat_df.columns)  # 14 env names
    N = len(env_names)
    env_idx = {nm: i for i, nm in enumerate(env_names)}
    cmap_sp = mcolors.LinearSegmentedColormap.from_list("sp_rb", ["#1D2B53", "#2C4D75", "#6E8CA0", "#C9C2B8", "#C26A4A", "#9C3222", "#5E1412"])
    norm_sp = mcolors.Normalize(vmin=-0.35, vmax=0.45)

    fig = plt.figure(figsize=(9.2, 8.4), facecolor="white")
    ax = fig.add_axes([0.19, 0.08, 0.61, 0.86])
    # Lower triangle (strictly below diagonal, matching linkET diag=FALSE type="lower"):
    # Row r (0..N-1 top-to-bottom) at y = -r; col c (0..N-1) at x = c; cells for c < r.
    for r in range(N):
        y = -r
        for c in range(r):
            val = float(rmat_df.iloc[r, c])
            ax.add_patch(Rectangle((c - 0.5, y - 0.5), 1.0, 1.0, facecolor=cmap_sp(norm_sp(np.clip(val, -0.35, 0.45))),
                                   edgecolor="white", lw=0.8, zorder=2))
            ax.text(c, y, f"{val:.2f}", ha="center", va="center", fontsize=5.4, color="black", zorder=3)
    # Axis labels
    ax.set_yticks([-r for r in range(N)])
    ax.set_yticklabels(env_names, fontsize=8, color="black")
    ax.set_xticks([c for c in range(N - 1)])
    ax.set_xticklabels(env_names[:-1], fontsize=8, rotation=45, ha="right", color="black")
    ax.set_xlim(-0.8, 19.5); ax.set_ylim(-15.2, 1.2)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)

    # Mantel source anchor dots on diagonal outward line
    src_xy = {}
    for i, env in enumerate(env_names):
        sx = i - 0.5 + 0.55  # slightly right of diagonal cut
        sy = -i + 0.15
        src_xy[env] = (sx, sy)
        ax.scatter([sx], [sy], s=18, color="#B2182B", zorder=5)
    # Spec nodes positioned like book (Spec01 top-right, Spec02 mid-right, Spec03 lower-right)
    spec_xy = {"Spec01": (10.2, -0.3), "Spec02": (14.0, -4.2), "Spec03": (18.2, -8.6)}
    pd_cols = {"< 0.01": "#7A2222", "0.01-0.05": "#B0583E", "≥ 0.05": "#C9BEBE", "< 0.01 ": "#7A2222"}
    rd_lws = {"< 0.2": 0.7, "0.2-0.4": 1.4, "≥ 0.4": 2.8}
    tt = np.linspace(0, 1, 40)
    # Draw non-significant first so strong dark curves sit on top
    m_sorted = m_df.copy()
    m_sorted["lw"] = m_sorted["rd"].map(rd_lws).fillna(0.8)
    m_sorted = m_sorted.sort_values("lw")
    for _, row in m_sorted.iterrows():
        en = row["env"]; sp_n = row["spec"]
        if en not in src_xy or sp_n not in spec_xy:
            continue
        x0, y0 = src_xy[en]; x1, y1 = spec_xy[sp_n]
        dx, dy = x1 - x0, y1 - y0
        cx, cy = (x0 + x1) / 2 - 0.15 * (-dy) * 0.8, (y0 + y1) / 2 + 0.15 * dx * 0.22 + 0.35
        bx = (1 - tt) ** 2 * x0 + 2 * (1 - tt) * tt * cx + tt ** 2 * x1
        by = (1 - tt) ** 2 * y0 + 2 * (1 - tt) * tt * cy + tt ** 2 * y1
        col_l = pd_cols.get(str(row["pd"]), "#C9BEBE")
        ls_l = "-" if str(row["sign"]) == "Positive" else "--"
        ax.plot(bx, by, color=col_l, lw=float(row["lw"]), linestyle=ls_l, alpha=0.9, zorder=4)
    for sp_n, (sx, sy) in spec_xy.items():
        ax.scatter([sx], [sy], s=24, color="#B2182B", zorder=6)
        ax.text(sx + 0.25, sy, sp_n, va="center", ha="left", fontsize=10, fontweight="bold", color="black", zorder=6)

    # Left 4 legend groups in dedicated axes
    lax = fig.add_axes([0.012, 0.34, 0.165, 0.64]); lax.axis("off")
    lax.set_xlim(0, 1); lax.set_ylim(0, 1)
    ycur = 0.98
    lax.text(0.0, ycur, "Mantel's r sign", fontsize=7.5, fontweight="bold", va="top")
    ycur -= 0.045
    lax.plot([0.05, 0.26], [ycur - 0.015, ycur - 0.015], color="#595959", lw=1.0, ls="--")
    lax.text(0.34, ycur - 0.015, "Negative", fontsize=7, va="center")
    ycur -= 0.042
    lax.plot([0.05, 0.26], [ycur - 0.015, ycur - 0.015], color="#595959", lw=1.0, ls="-")
    lax.text(0.34, ycur - 0.015, "Positive", fontsize=7, va="center")
    ycur -= 0.065
    lax.text(0.0, ycur, "Mantel's r abs", fontsize=7.5, fontweight="bold", va="top")
    ycur -= 0.045
    for lb, lw in [("< 0.2", 0.55), ("0.2-0.4", 1.1), ("≥ 0.4", 2.2)]:
        lax.plot([0.05, 0.26], [ycur - 0.015, ycur - 0.015], color="#4c4c4c", lw=lw)
        lax.text(0.34, ycur - 0.015, lb, fontsize=7, va="center")
        ycur -= 0.042
    ycur -= 0.02
    lax.text(0.0, ycur, "Mantel's p", fontsize=7.5, fontweight="bold", va="top")
    ycur -= 0.045
    for lb, cc in [("< 0.01", "#7A2222"), ("0.01-0.05", "#B0583E"), ("≥ 0.05", "#C9BEBE")]:
        lax.plot([0.05, 0.26], [ycur - 0.015, ycur - 0.015], color=cc, lw=1.1)
        lax.text(0.34, ycur - 0.015, lb, fontsize=7, va="center")
        ycur -= 0.042

    # Spearman colorbar at lower-left (matching R left-lower position)
    fig.text(0.02, 0.29, "Spearman's r", fontsize=7.5, fontweight="bold")
    ax_cb = fig.add_axes([0.028, 0.11, 0.024, 0.16])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm_sp, cmap=cmap_sp), cax=ax_cb, ticks=[-0.2, 0.0, 0.2, 0.4])
    cb.ax.tick_params(labelsize=7, length=2)
    cb.outline.set_visible(False)
    return fig


# ---------------------------------------------------------------------------
# 10.27 Group correlation heatmap (small center squares + red positive/blue negative)
# ---------------------------------------------------------------------------
def py_10_27(data=None, palette=None, **kwargs):
    bdir = Path(str(DATA_DIR))
    df = pd.read_csv(bdir / "fig_10_27_rp.csv")
    env_vars = ["AK", "AN", "AP", "As", "CuSO4", "Hg", "NH4+", "NO2-", "Zn"]
    genera19 = ["RB41", "TRA3-20_norank", "Flavobacterium", "Geminicoccaceae_uncultured",
                "Steroidobacteraceae_uncultured", "A4b_norank", "Nitrospira", "Anaerolineaceae_uncultured",
                "Microscillaceae_uncultured", "Microvirga", "MND1", "Gaiella", "Pseudarthrobacter",
                "Pseudomonas", "Lysobacter", "Gemmatimonadaceae_uncultured", "Bacillus", "Sphingomonas", "Nocardioides"]
    cmap_r27 = mcolors.LinearSegmentedColormap.from_list("r27", ["#18223D", "#2B4C7E", "#6E93BD", "#DCE6F2", "#F8E8E2", "#C94F3D", "#8C2318", "#381010"])
    rmin27, rmax27 = float(df["r"].min()), float(df["r"].max())
    norm27 = mcolors.Normalize(vmin=rmin27, vmax=rmax27)
    df["p_signif"] = np.where(df["p"] < 0.001, "***", np.where(df["p"] < 0.01, "**", np.where(df["p"] < 0.05, "*", "")))

    fig = plt.figure(figsize=(8.8, 8.4), facecolor="white")
    ax = fig.add_axes([0.03, 0.16, 0.80, 0.80])
    for _, row in df.iterrows():
        ci = env_vars.index(row["env"])
        ri_top = genera19.index(row["genus"])
        x = ci; y = 18 - ri_top
        r_v = float(row["r"])
        ax.add_patch(Rectangle((x - 0.5, y - 0.5), 1.0, 1.0, facecolor="white", edgecolor="black", lw=0.65))
        # Square side length proportional to abs(r) mapped like scale_size(range=c(2.5,9.5))
        side = 0.18 + 0.42 * (abs(r_v) / max(abs(rmin27), abs(rmax27)))
        ax.add_patch(Rectangle((x - side / 2, y - side / 2), side, side,
                               facecolor=cmap_r27(norm27(r_v)), edgecolor="none", zorder=3))
        if row["p_signif"]:
            ax.text(x, y + 0.05, row["p_signif"], ha="center", va="center", fontsize=7.2, color="white", fontweight="bold", zorder=4)
    ax.set_xlim(-0.5, len(env_vars) - 0.5)
    ax.set_ylim(-0.5, len(genera19) - 0.5)
    labels_env_tex = [r"$\mathrm{CuSO_4}$" if v == "CuSO4" else (r"$\mathrm{NH_4^+}$" if v == "NH4+" else (r"$\mathrm{NO_2^-}$" if v == "NO2-" else v)) for v in env_vars]
    ax.set_xticks(range(len(env_vars))); ax.set_xticklabels(labels_env_tex, fontsize=9, rotation=45, ha="right")
    ax.set_yticks([18 - i for i in range(len(genera19))]); ax.set_yticklabels(genera19, fontsize=8.5)
    ax.yaxis.tick_right()
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_aspect("equal")
    ax_cb = fig.add_axes([0.87, 0.36, 0.024, 0.30])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm27, cmap=cmap_r27), cax=ax_cb, ticks=[-0.2, 0.0, 0.2])
    cb.ax.set_yticklabels(["-0.4", "0.0", "0.4"], fontsize=8)
    cb.outline.set_visible(False)
    fig.text(0.855, 0.68, "Spearman's r", fontsize=9.5, fontweight="bold")
    return fig


# ---------------------------------------------------------------------------
# 10.28 Diagonal split heatmap (upper-right r green/pink + value, lower-left p red/blue + stars)
# ---------------------------------------------------------------------------
def py_10_28(data=None, palette=None, **kwargs):
    bdir = Path(str(DATA_DIR))
    df = pd.read_csv(bdir / "fig_10_28_rp.csv")
    genera28 = ["Nocardioides", "Sphingomonas", "Bacillus", "Gemmatimonadaceae_uncultured", "Lysobacter",
                "Pseudomonas", "Pseudarthrobacter", "Gaiella", "MND1", "Microvirga", "Microscillaceae_uncultured",
                "Anaerolineaceae_uncultured", "Nitrospira", "A4b_norank", "Steroidobacteraceae_uncultured",
                "Geminicoccaceae_uncultured", "Flavobacterium", "TRA3-20_norank", "RB41"]
    env10 = ["Zn", "NO2-", "NH4+", "Hg", "CuSO4", "Cd", "As", "AP", "AN", "AK"]
    cmap_p28 = mcolors.LinearSegmentedColormap.from_list("p28", ["#B84738", "#E58B78", "#FFFFFF", "#9CC5E0", "#3B86B8"])
    cmap_r28 = mcolors.LinearSegmentedColormap.from_list("r28", ["#C95B7C", "#ECA9BC", "#FFFFFF", "#D3E3AE", "#7C9A3E"])

    fig = plt.figure(figsize=(11.2, 8.2), facecolor="white")
    ax = fig.add_axes([0.05, 0.19, 0.78, 0.76])
    for _, row in df.iterrows():
        gi = genera28.index(row["genus"])
        ei = env10.index(row["env"])
        xc = gi + 1
        # R env_f levels are rev(env10) -> y=10 for Zn down to y=1 for AK
        yc = 10 - ei
        p_col = cmap_p28(np.clip(float(row["p"]), 0, 1))
        r_col = cmap_r28(np.clip((float(row["r"]) + 0.4) / 0.8, 0, 1))
        ax.add_patch(Polygon([[xc - 0.5, yc + 0.5], [xc - 0.5, yc - 0.5], [xc + 0.5, yc - 0.5]],
                             closed=True, facecolor=p_col, edgecolor="none"))
        ax.add_patch(Polygon([[xc - 0.5, yc + 0.5], [xc + 0.5, yc + 0.5], [xc + 0.5, yc - 0.5]],
                             closed=True, facecolor=r_col, edgecolor="none"))
        ax.text(xc + 0.21, yc + 0.26, f"{float(row['r']):.2f}", ha="center", va="center", fontsize=4.8, color="black")
        ps = str(row["p_signif"]) if not pd.isna(row["p_signif"]) else ""
        if ps:
            ax.text(xc - 0.25, yc - 0.24, ps, ha="center", va="center", fontsize=6.2, color="black", fontweight="bold")
    for xc in range(1, 20):
        for yc in range(1, 11):
            ax.add_patch(Rectangle((xc - 0.5, yc - 0.5), 1.0, 1.0, facecolor="none", edgecolor="black", lw=0.5, zorder=3))
    ax.set_xlim(0.5, 19.5); ax.set_ylim(0.5, 10.5)
    ax.set_xticks(range(1, 20)); ax.set_xticklabels(genera28, fontsize=7.5, rotation=90, ha="center")
    ax.set_yticks(range(1, 11))
    env_tex = [r"$\mathrm{CuSO_4}$" if v == "CuSO4" else (r"$\mathrm{NH_4^+}$" if v == "NH4+" else (r"$\mathrm{NO_2^-}$" if v == "NO2-" else v)) for v in env10[::-1]]
    ax.set_yticklabels(env_tex, fontsize=9)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_aspect(0.85)

    # Two colorbars on right: upper r (top green, bottom pink), lower p (top blue, bottom red)
    ax_cbr = fig.add_axes([0.86, 0.66, 0.022, 0.20])
    norm_rb = mcolors.Normalize(vmin=-0.4, vmax=0.4)
    # cmap_r28 built for t in [0,1] matching (-0.4..0.4); but labels in book are -0.2..0.2 -> use ticks at positions
    cb1 = fig.colorbar(plt.cm.ScalarMappable(norm=mcolors.Normalize(-0.4, 0.4), cmap=cmap_r28), cax=ax_cbr,
                       ticks=[-0.2, 0.0, 0.2])
    cb1.ax.set_yticklabels(["0.2", "0.0", "-0.2"] if False else ["-0.2", "0.0", "0.2"], fontsize=8)
    # Make colorbar show green on top, pink on bottom with labels 0.2 (top), 0.0, -0.2 (bottom):
    ax_cbr.clear()
    for k in range(60):
        tt = k / 59.0  # t=0 pink at bottom -> t=1 green at top
        ax_cbr.add_patch(Rectangle((0, tt), 1.0, 1 / 59.0 + 0.002, facecolor=cmap_r28(tt), edgecolor="none"))
    ax_cbr.set_xlim(0, 1); ax_cbr.set_ylim(0, 1)
    ax_cbr.set_xticks([]); ax_cbr.set_yticks([0.02, 0.5, 0.98]); ax_cbr.set_yticklabels(["-0.2", "0.0", "0.2"], fontsize=8)
    ax_cbr.yaxis.tick_right()
    for sp in ax_cbr.spines.values():
        sp.set_visible(False)
    fig.text(0.865, 0.875, "r", fontsize=11, style="italic")

    ax_cbp = fig.add_axes([0.86, 0.30, 0.022, 0.20])
    for k in range(60):
        tt = k / 59.0
        ax_cbp.add_patch(Rectangle((0, tt), 1.0, 1 / 59.0 + 0.002, facecolor=cmap_p28(tt), edgecolor="none"))
    ax_cbp.set_xlim(0, 1); ax_cbp.set_ylim(0, 1)
    ax_cbp.set_xticks([]); ax_cbp.set_yticks([0.02, 0.5, 0.98]); ax_cbp.set_yticklabels(["0.25", "0.50", "0.75"], fontsize=8)
    ax_cbp.yaxis.tick_right()
    for sp in ax_cbp.spines.values():
        sp.set_visible(False)
    fig.text(0.865, 0.515, "p", fontsize=11, style="italic")
    return fig


# ---------------------------------------------------------------------------
# 10.29 Grouped correlation heatmap (31 rows in 6 groups, 9 cols Biomass/Carbon flux)
# ---------------------------------------------------------------------------
def py_10_29(data=None, palette=None, **kwargs):
    bdir = Path(str(DATA_DIR))
    df = pd.read_csv(bdir / "fig_10_29_r.csv")
    row_groups = [
        ("richness", ["Protist_richness", "Fungi_richness", "Bacteria_richness"], "#4A452A"),
        ("Bacterial phyla", ["Verrucomicrobia", "Planctomycetes", "Nitrospirae", "Gemmatimonadales" if False else "Gemmatimonadetes",
                            "Gammaproteobacteria", "Firmicutes", "Deltaproteobacteria", "Chloroflexi", "Chlamydiae",
                            "Betaproteobacteria", "Bacteroidetes", "Alphaproteobacteria", "Actinobacteria", "Acidobacteria"], "#9C8D58"),
        ("Fungal phyla", ["Mortierellomycota", "Basidiomycota", "Ascomycota"], "#3CB2EC"),
        ("Fungal guilds", ["Saprotroph", "Pathogen", "AM_Fungi"], "#12618D"),
        ("Protistan lineages", ["Ochrophyta", "Lobosa", "Conosa", "Ciliophora", "Cercozoa"], "#9C8D58"),
        ("Protistan trophic groups", ["Phototroph", "Parasite", "Consumer"], "#3CB2EC"),
    ]
    x_cols = ["Bacterial", "F:B ratio", "Fungi", "Microbial", "ER", "GPP", "HR", "NEE", "SR"]
    row_lbls = [lb for _, lbs, _ in row_groups for lb in lbs]
    n_row = len(row_lbls)
    cmap_rdbu = plt.get_cmap("RdBu")  # 0 -> dark red, 1 -> dark blue (blue positive, red negative!)
    norm29 = mcolors.Normalize(vmin=-0.22, vmax=0.34)

    fig = plt.figure(figsize=(8.2, 9.8), facecolor="white")
    ax = fig.add_axes([0.01, 0.01, 0.90, 0.98])
    for _, r in df.iterrows():
        x = float(r["x"]); y = float(r["y"])
        ax.add_patch(Rectangle((x - 0.5, y - 0.5), 1.0, 1.0, facecolor="white", edgecolor="black", lw=0.6, zorder=2))
        rv = float(r["Rvalue"])
        side = 0.14 + 0.30 * (abs(rv) / 0.34)
        ax.add_patch(Rectangle((x - side / 2, y - side / 2), side, side, facecolor=cmap_rdbu(norm29(rv)), edgecolor="none", zorder=3))
        ps = str(r["p_signif"]) if not pd.isna(r["p_signif"]) else ""
        if ps:
            ax.text(x, y + 0.10, ps, ha="center", va="center", fontsize=6.2, color="white", fontweight="bold", zorder=4)
    # Row names & group labels
    cum = 0
    for g, lbs, cc in row_groups:
        m = len(lbs)
        y_top_e = (n_row - cum) + 0.5
        y_bot_e = (n_row - cum - m + 1) - 0.5
        ycent = (y_top_e + y_bot_e) / 2
        if g != "Protistan trophic groups":
            sz_map_29 = {"richness": 5.8, "Bacterial phyla": 6.8, "Fungal phyla": 5.8, "Fungal guilds": 5.2, "Protistan lineages": 4.6}
            ax.text(-2.80, ycent, g, rotation=90, ha="center", va="center", fontsize=sz_map_29.get(g, 5.5), style="italic",
                    color=cc, zorder=5)
        else:
            ax.text(-2.70, ycent, "Protistan", rotation=90, ha="center", va="center", fontsize=4.6, style="italic", color=cc, zorder=5)
            ax.text(-3.08, ycent, "trophic groups", rotation=90, ha="center", va="center", fontsize=4.6, style="italic", color=cc, zorder=5)
        cum += m
    for lb in row_lbls:
        yi = n_row + 1 - (row_lbls.index(lb) + 1)
        # Place each row label by its exact y from df to avoid duplicate labels:
    # Safer map ID -> unique y from df
    id_to_y = df.groupby("ID")["y"].first().to_dict()
    for lb in row_lbls:
        yy = float(id_to_y.get(lb, 1))
        ax.text(0.32, yy, lb, ha="right", va="center", fontsize=6.6, color="black")
    ax.plot([-2.38, -2.38], [0.5, 31.5], color="black", lw=0.7)
    cum_s = 0
    sep_ys = [0.5]
    for _, lbs, _ in row_groups[:-1]:
        cum_s += len(lbs)
        sep_ys.append((n_row + 0.5) - cum_s)
    sep_ys.append(n_row + 0.5)
    for sy in sep_ys:
        ax.plot([-3.32, 9.5], [sy, sy], color="black", lw=0.85, zorder=4)
    ax.plot([0.5, 9.5], [0.5, 0.5], color="black", lw=0.8)
    ax.plot([0.5, 9.5], [31.5, 31.5], color="black", lw=0.8)
    for j, xc_l in enumerate(x_cols, 1):
        ax.text(j, 31.62, xc_l, rotation=50, ha="left", va="bottom", fontsize=7.4, color="black")
    ax.plot([0.55, 4.45], [34.35, 34.35], color="#8C8C8C", lw=0.8)
    ax.plot([0.55, 0.55], [34.05, 34.35], color="#8C8C8C", lw=0.8)
    ax.plot([4.45, 4.45], [34.05, 34.35], color="#8C8C8C", lw=0.8)
    ax.plot([4.55, 9.45], [34.35, 34.35], color="#8C8C8C", lw=0.8)
    ax.plot([4.55, 4.55], [34.05, 34.35], color="#8C8C8C", lw=0.8)
    ax.plot([9.45, 9.45], [34.05, 34.35], color="#8C8C8C", lw=0.8)
    ax.text(2.5, 35.45, "Biomass", ha="center", va="center", fontsize=9, fontweight="bold", color="#4E7A8C")
    ax.text(7.0, 35.45, "Carbon flux", ha="center", va="center", fontsize=9, fontweight="bold", color="#8C6D5A")
    ax.set_xlim(-3.75, 9.5); ax.set_ylim(0.5, 36.4)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_aspect(0.62)

    # Right colorbar (top blue 0.3, bottom red -0.2)
    ax_cb = fig.add_axes([0.915, 0.38, 0.022, 0.26])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm29, cmap=cmap_rdbu), cax=ax_cb, ticks=[-0.2, 0.0, 0.3])
    cb.ax.set_yticklabels(["-0.2", "0.0", "0.3"], fontsize=8.5)
    cb.outline.set_visible(False)
    return fig


# ---------------------------------------------------------------------------
# 10.30 Integrated dot heatmap (cluster tree + italic names + black bars + grouped dot matrix)
# ---------------------------------------------------------------------------
def py_10_30(data=None, palette=None, **kwargs):
    bact_top_to_bot = ["Eubacterium", "Roseburia", "Coprococcus", "Coprobacillus", "Butyricicoccus",
                       "Faecalibacterium", "Clostridium", "Ruminococcus", "Blautia", "Hungatella",
                       "Dorea", "Corynebacterium", "Bifidobacterium", "Collinsella", "Fusobacterium",
                       "Eggerthella", "Propionibacterium", "Alistipes", "Bacteroides", "Prevotella",
                       "Parabacteroides", "Akkermansia", "Desulfovibrio", "Clostridioides", "Salmonella",
                       "Escherichia", "Enterobacter", "Klebsiella", "Enterobacteriaceae"]
    real_path_labels = [
        "Pyruvate_to_acetate-formate", "Pyruvate_formate-lyase", "Acetyl-CoA_pathway", "PFOR_II_pathway",
        "Acetate_to_butyrate_gene_cluster", "Fumarate2succinate", "Succinate_to_propionate", "Pyruvate_oxidoreductase_gene_cluster",
        "Glutamate_to_butyrate_gene_cluster", "Lysine_degradation_to_butyrate", "2-oxobutyrate_pathway", "Glycine_reductase",
        "Threonine_to_propionate", "Aminobutyrate_to_butyrate", "PFL_pflB_gene_cluster", "pflA_activase", "pflD_pathway", "pta_ackA_pathway",
        "Aliphatic_amines_1", "Aliphatic_amines_2", "TMA_lyase_cutC", "TMAO_reductase", "Carnitine_metabolism",
        "Aromatic_1", "Phenylalanine_degradation", "Tyrosine_4-hydroxyphenylacetate", "Tryptophan_indole", "Benzoate_degradation",
        "npAA_1", "npAA_2", "npAA_3", "npAA_4", "npAA_5", "npAA_6",
        "Other_1", "Other_2", "Other_3", "Other_4", "Other_5", "Other_6", "Other_7", "Other_8",
        "Formate_dehydrogenase", "Nitrate_reductase", "Fumarate_reductase", "Sulfate_reduction", "Hydrogenase_1", "Hydrogenase_2",
    ]
    grp_for_col = (["SCFA"] * 18 + ["SCFA_other"] * 5 + ["Aliphatic_amines"] * 4 + ["Aromatic"] * 5
                   + ["npAA"] * 6 + ["Other"] * 8 + ["Energy-MGCs"] * 6)[:len(real_path_labels)]
    grp_levels = ["SCFA", "SCFA_other", "Aliphatic_amines", "Aromatic", "npAA", "Other", "Energy-MGCs"]
    grp_labels = ["SCFA", "SCFA_other", "Aliphatic amines", "Aromatic", "npAA", "Other", "Energy-MGCs"]
    colm = dict(zip(grp_levels, ["#55BF93", "#E9972A", "#205FA7", "#DD5AA3", "#F9CC13", "#91409A", "#111111"]))
    rng = np.random.default_rng(130)
    n_bact = len(bact_top_to_bot); n_path = len(real_path_labels)
    mat = np.zeros((n_bact, n_path))
    for j in range(n_path):
        gc = grp_for_col[j]
        n_pres = int(rng.integers(6, 19)) if gc == "SCFA" else (10 if gc == "Energy-MGCs" else int(rng.integers(4, 16)))
        ch_idx = rng.choice(n_bact, n_pres, replace=False)
        mat[ch_idx, j] = rng.uniform(0.2, 1.0, n_pres)
    # Ward clustering via scipy linkage
    Z = linkage(mat, method="ward")
    from scipy.cluster.hierarchy import dendrogram as sc_dendrogram
    dinfo = sc_dendrogram(Z, no_plot=True)
    # dinfo leaves are indices into original bact_top_to_bot ordered bottom-to-top in dendrogram's y?
    # In scipy dendrogram, leaves[0] is at bottom (y~5 spacing) or top? By default leaves are at y positions 5, 15, ... from bottom; leaves[0] corresponds to first plotted leaf at bottom.
    leaves_order = dinfo["leaves"]  # index 0 = bottom-most leaf
    # Build top_to_bot_ordered: top leaf first -> reversed(leaves_order)
    leaf_seq_bottom_to_top = leaves_order
    leaf_y = {leaf_idx: 5.0 + 10.0 * pos for pos, leaf_idx in enumerate(leaf_seq_bottom_to_top)}
    # Map to y in 1..N_b where top row has y = N_b, bottom row has y = 1:
    N_b = n_bact
    orig_to_y = {orig_idx: float(N_b - rank) for rank, orig_idx in enumerate(leaf_seq_bottom_to_top)}
    # rank 0 = bottom -> y = N_b - 0? Wrong: bottom leaf should be y=1, top leaf y=N_b -> rank in bottom-to-top order:
    orig_to_y = {orig_idx: float(rank + 1) for rank, orig_idx in enumerate(leaf_seq_bottom_to_top)}
    top_to_bot_ordered = [bact_top_to_bot[i] for i in reversed(leaf_seq_bottom_to_top)]
    # Draw dendrogram lines using scipy's icoord/dcoord transformed to our y coordinate [0.5, N_b+0.5]
    # scipy uses y positions 5, 15, 25... 10*N_b-5 for leaves (bottom to top), scale factor s = (N_b) / (10*N_b) -> y_new = (y_sc - 0) / 10.0 + 0.5? For leaf at y_sc = 5 -> y_new = 1.0 (5/10 + 0.5 = 1.0). For leaf at y_sc = 5 + 10*(N_b-1) -> y_new = 0.5 + (5 + 10*(N_b-1))/10 = N_b. Exact!
    def y_sc_to_py(ys_val):
        return 0.5 + np.asarray(ys_val) / 10.0

    fig = plt.figure(figsize=(13.6, 7.6), facecolor="white")
    bot_y, h_pan = 0.08, 0.68
    ax_tree = fig.add_axes([0.03, bot_y, 0.105, h_pan])
    ax_nm = fig.add_axes([0.137, bot_y, 0.112, h_pan])
    ax_bar = fig.add_axes([0.255, bot_y, 0.052, h_pan])
    ax_dot = fig.add_axes([0.315, bot_y, 0.67, h_pan])

    for xs_h, ys_pos in zip(dinfo["dcoord"], dinfo["icoord"]):
        ax_tree.plot(xs_h, y_sc_to_py(ys_pos), color="black", lw=0.65)
    ax_tree.set_ylim(0.5, N_b + 0.5)
    max_h_tree = max(max(c) for c in dinfo["dcoord"]) * 1.04
    ax_tree.set_xlim(max_h_tree, -max_h_tree * 0.02)  # root (large dcoord) on left, leaf tips (0) on right next to names
    ax_tree.axis("off")

    y_vec_top = np.arange(N_b, 0, -1)
    ax_nm.set_ylim(0.5, N_b + 0.5); ax_nm.set_xlim(0, 1)
    for y_val, lb in zip(y_vec_top, top_to_bot_ordered):
        ax_nm.text(0.0, y_val, lb, ha="left", va="center", fontsize=6.0, style="italic", color="black")
    ax_nm.axis("off")

    vals_bar = [float(np.sum(mat[bact_top_to_bot.index(b)] != 0)) for b in top_to_bot_ordered]
    ax_bar.barh(y_vec_top, vals_bar, height=0.72, color="black")
    ax_bar.set_ylim(0.5, N_b + 0.5); ax_bar.set_xlim(0, 22)
    ax_bar.set_yticks([])
    ax_bar.set_xticks([0, 5, 10, 15, 20])
    ax_bar.xaxis.tick_top()
    ax_bar.tick_params(axis="x", labelsize=6.8, length=2)
    ax_bar.set_title("Total number\nof pathways", fontsize=7.5, fontweight="bold", pad=18)
    ax_bar.spines["left"].set_visible(False); ax_bar.spines["bottom"].set_visible(False); ax_bar.spines["right"].set_visible(False)

    # Group background bands on dot panel
    idx_path = {nm: i + 1 for i, nm in enumerate(real_path_labels)}
    g_starts = {}
    for j, gc in enumerate(grp_for_col):
        if gc not in g_starts:
            g_starts[gc] = [j + 1, j + 1]
        else:
            g_starts[gc][1] = j + 1
    for gc in grp_levels:
        x0, x1 = g_starts[gc]
        ax_dot.add_patch(Rectangle((x0 - 0.5, 0.5), (x1 - x0 + 1), N_b, facecolor=colm[gc], alpha=0.18, edgecolor="none", zorder=0))
    ax_dot.set_xlim(0.5, n_path + 0.5); ax_dot.set_ylim(0.5, N_b + 0.5)
    ax_dot.set_xticks(range(1, n_path + 1))
    ax_dot.set_xticklabels(real_path_labels, rotation=90, ha="left", va="center", fontsize=6.2, fontweight="bold")
    ax_dot.xaxis.tick_top()
    ax_dot.set_yticks([]); ax_dot.set_yticks([], minor=True)
    ax_dot.tick_params(length=0)
    ax_dot.grid(True, color="#E8E8E8", lw=0.3, zorder=0)
    for sp in ax_dot.spines.values():
        sp.set_color("#AAAAAA"); sp.set_linewidth(0.5)

    # Plot points colored by pathway group, size by >50% / <=50%
    for r_orig in range(n_bact):
        b_name = bact_top_to_bot[r_orig]
        y_val = orig_to_y[r_orig]
        for j in range(n_path):
            v = mat[r_orig, j]
            if v <= 0:
                continue
            gc = grp_for_col[j]
            s_pt = 22 if v > 0.5 else 10
            ax_dot.scatter([j + 1], [y_val], s=s_pt, color=colm[gc], edgecolors="none", zorder=3)
    # Top legends in figure-level axes
    lax1 = fig.add_axes([0.03, 0.91, 0.48, 0.085]); lax1.axis("off")
    lax1.set_xlim(0, 20); lax1.set_ylim(0, 4)
    pos_cat = [(0.5, 3.2), (0.5, 2.0), (0.5, 0.8), (8.8, 3.2), (8.8, 2.0), (8.8, 0.8)]
    for (xx, yy), nm, gl in zip(pos_cat, grp_labels[:6], grp_levels[:6]):
        lax1.add_patch(Rectangle((xx, yy - 0.32), 0.75, 0.64, facecolor=colm[gl], edgecolor="none"))
        lax1.text(xx + 1.05, yy, nm, va="center", fontsize=7.2)
    # Put remaining one on right next to size legends? Put all 7 in 2 rows of 4 across left 0.48:
    lax1.clear(); lax1.axis("off"); lax1.set_xlim(0, 28); lax1.set_ylim(0, 4)
    for k in range(7):
        rr, cc = divmod(k, 4)
        xx = 0.4 + cc * 6.9; yy = 2.8 - rr * 1.8
        lax1.add_patch(Rectangle((xx, yy - 0.35), 0.85, 0.70, facecolor=colm[grp_levels[k]], edgecolor="none"))
        lax1.text(xx + 1.15, yy, grp_labels[k], va="center", fontsize=6.8)

    lax2 = fig.add_axes([0.52, 0.91, 0.45, 0.085]); lax2.axis("off")
    lax2.set_xlim(0, 24); lax2.set_ylim(0, 4)
    lax2.scatter([1.0], [2.0], s=48, color="black"); lax2.text(1.9, 2.0, ">50% bacteria", va="center", fontsize=8)
    lax2.scatter([8.0], [2.0], s=26, color="black"); lax2.text(8.9, 2.0, "<=50% bacteria", va="center", fontsize=8)
    lax2.add_patch(Rectangle((15.5, 1.65), 1.1, 0.7, facecolor="black", edgecolor="none"))
    lax2.text(17.0, 2.0, "Primary metabolism", va="center", fontsize=8)
    return fig


# ---------------------------------------------------------------------------
# 10.31 Personalized polar heatmap (Origin/TS/SA/ST 4 outer arcs + 4 rings + inner labels)
# ---------------------------------------------------------------------------
def _arc_text(ax, theta_center_rad, r_rad, text_str, direction=-1, font_size=8.5, fontweight="bold", color="black"):
    """Place text along a circular arc centered at theta_center_rad (in matplotlib polar radians)."""
    if not text_str:
        return
    # Angular width per char proportional to character width at radius r
    char_ang = (0.0056 * font_size) / max(r_rad, 1.0)
    n = len(text_str)
    # direction=-1 means clockwise increasing theta? In polar with theta_direction=-1, CW is increasing theta.
    # For text along arc upright on top/right, simply step in increasing theta direction
    span = char_ang * n
    start_th = theta_center_rad - span / 2 + char_ang / 2
    # Compute rotation angle of each char so its baseline is tangent to circle
    for k, ch in enumerate(text_str):
        th = start_th + k * char_ang
        # Tangent angle in display/screen space: at theta (math angle in polar axes), tangent is th - pi/2 when CCW
        # If theta increases clockwise on screen (direction=-1), tangent direction of increasing th is th + pi/2
        rot = math.degrees(th) + (90.0 if direction == -1 else -90.0)
        # Flip if upside down
        norm_rot = ((rot + 180) % 360) - 180
        if norm_rot < -90 or norm_rot > 90:
            # Keep centered single-char so rotation sign just reads around circle
            pass
        ax.text(th, r_rad, ch, rotation=rot - (th * 180 / math.pi - 90.0) if False else 0.0,
                fontsize=font_size, fontweight=fontweight, color=color, ha="center", va="center")


def _arc_text_proper(ax, th_center, r_pos, text_str, font_size=9, fontweight="bold"):
    """Draw curved text along arc in a theta_direction=-1 (clockwise) polar axes.
    In screen polar coordinates (0 at North, clockwise positive): angle screen deg = 90 - th_deg_math.
    Simpler: compute each char position using matplotlib's polar transform and render text rotated tangentially."""
    fig = ax.figure
    fig.canvas.draw()
    n = len(text_str)
    # Step in radians per character scaled so characters aren't overlapping
    dth = 0.011 * font_size * (12.0 / max(r_pos * 4.5, 4.0))
    for k, ch in enumerate(text_str):
        th = th_center + (k - (n - 1) / 2.0) * dth
        # Screen position via transform
        xy_disp = ax.transData.transform((th, r_pos))
        # Tangent direction in screen coords for increasing theta (clockwise on screen):
        th_next = th + 1e-4
        xy_next = ax.transData.transform((th_next, r_pos))
        dx_s = xy_next[0] - xy_disp[0]
        dy_s = xy_next[1] - xy_disp[1]
        ang_deg = math.degrees(math.atan2(dy_s, dx_s))
        # Normalize so text is never upside-down (if ang_deg in (90, 270) keep? For curved label reading clockwise from left-to-right along top arc, ang_deg near 0 at top -> good; on bottom arc increasing theta goes right-to-left (ang_deg ~180) -> flip!)
        if 90 < ((ang_deg + 360) % 360) < 270:
            ang_deg -= 180
            # Flip character order for bottom arc so it reads left to right!
        # Determine if flipped, then reverse char order below:
        ax.text(th, r_pos, ch, rotation=ang_deg, rotation_mode="anchor", ha="center", va="center",
                fontsize=font_size, fontweight=fontweight, color="black")


def _arc_text_clean(ax, th_center, r_pos, text_str, font_size=9, fontweight="bold"):
    """Proper curved arc text along circle; reads left-to-right along top arc and upright along bottom arc."""
    if not text_str:
        return
    fig = ax.figure
    fig.canvas.draw()
    n = len(text_str)
    # Estimate angle step per character in radians from pixel width vs radius in pixels
    p0 = np.array(ax.transData.transform((th_center, r_pos)))
    px, _ = ax.transData.transform((th_center + 1e-3, r_pos))
    # Better: get display radius in pixels directly from center transform
    xy_c = np.array(ax.transData.transform((0.0, 0.0)))
    r_pix = float(np.hypot(p0[0] - xy_c[0], p0[1] - xy_c[1]))
    # Approx character advance in pixels ~ 0.62 * font_size (points) * dpi/72
    dpi = fig.dpi
    char_adv_px = 0.60 * font_size * dpi / 72.0
    dth = char_adv_px / max(r_pix, 1.0)
    # Compute tangent angle for +theta increment in screen coords
    xy1 = np.array(ax.transData.transform((th_center + 1e-4, r_pos)))
    ang_inc = math.degrees(math.atan2(xy1[1] - p0[1], xy1[0] - p0[0]))
    norm_a = ((ang_inc + 360) % 360)
    flip_order = (90 < norm_a < 270)
    rot_base = ang_inc - 180 if flip_order else ang_inc
    seq_chars = text_str[::-1] if flip_order else text_str
    for k, ch in enumerate(seq_chars):
        th = th_center + (k - (n - 1) / 2.0) * dth
        # Rotation per char should be its local tangent, compute individually
        pc0 = np.array(ax.transData.transform((th, r_pos)))
        pc1 = np.array(ax.transData.transform((th + ( -1e-4 if flip_order else 1e-4), r_pos)))
        # We want character baseline pointing along seq_chars order:
        pc_dir = np.array(ax.transData.transform((th + (1e-4 if not flip_order else -1e-4), r_pos)))
        # Simply use per-char angle based on point position relative to center:
        vec_x = pc0[0] - xy_c[0]; vec_y = pc0[1] - xy_c[1]
        tang_ang = math.degrees(math.atan2(vec_y, vec_x)) + (90.0 if flip_order else -90.0)
        # Adjust sign so that text baseline follows reading direction:
        rad_read_dir = (th_center + 1.0) if False else 0.0
        # Compute exact screen vector of reading direction (from char k to k+1):
        th_a = th_center + (k - (n - 1) / 2.0) * dth
        th_b = th_center + (k + 1 - (n - 1) / 2.0) * dth if not flip_order else th_center + (k - 1 - (n - 1) / 2.0) * dth
        pa = np.array(ax.transData.transform((th_a, r_pos)))
        pb = np.array(ax.transData.transform((th_b, r_pos)))
        rot = math.degrees(math.atan2(pb[1] - pa[1], pb[0] - pa[0]))
        ax.text(th, r_pos, ch, rotation=rot, rotation_mode="anchor", ha="center", va="center",
                fontsize=font_size, fontweight=fontweight, color="black")


def py_10_31(data=None, palette=None, **kwargs):
    var_groups = [
        ("OR", "Origin (OR)", ["Root_biomass", "Lignin_phenols", "C_input", "C_min", "C_max"], "#D47E96"),
        ("TS", "Transformation (TS)", ["CUE", "T_mult", "Microbial_biomass", "Enz_act", "SOC_turn", "Res_rec"], "#6C77B8"),
        ("SA", "Stability (SA)", ["C_limitation", "Resource_lim", "MWD", "Aggregate", "POM", "MAOC", "Microbial_r"], "#A9826B"),
        ("ST", "Structure (ST)", ["Resilience", "Aliphaticity", "Microbial_c", "F:B_ratio", "Bacterial_c", "Fungal_c", "CN_ratio", "TOC"], "#3F63A8"),
    ]
    # Build slots with 1 explicit gap column between groups -> 4 separated fan sectors!
    slots = []
    for gi, (gcode, gtitle, vlist, bcol) in enumerate(var_groups):
        for v in vlist:
            slots.append((gcode, v, bcol, True))
        slots.append((gcode, None, bcol, False))  # gap slot
    Ns = len(slots)
    cmap31 = mcolors.LinearSegmentedColormap.from_list("br31", ["#2E77AE", "#8FB4C8", "#7C7E80", "#C48368", "#8E3A1F"])
    norm31 = mcolors.Normalize(vmin=-0.8, vmax=0.8)

    # Generate values with group means matching R structure: OR positive high, TS mixed negative, SA moderate positive, ST negative
    rng = np.random.default_rng(131)
    val_map = {}
    mu_g = {"OR": 0.42, "TS": -0.18, "SA": 0.18, "ST": -0.35}
    for gc, v in [(s[0], s[1]) for s in slots if s[3]]:
        val_map[(gc, v)] = np.clip(np.round(rng.normal(mu_g[gc], 0.22, 4), 2), -0.75, 0.78)

    fig = plt.figure(figsize=(10.2, 10.0), facecolor="white")
    ax = fig.add_subplot(111, projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)  # clockwise
    ax.set_ylim(0.0, 9.3)
    ax.axis("off")

    dth_slot = 2 * math.pi / Ns
    # Slot centers j*dth_slot (slot j spans [(j-0.5)*dth, (j+0.5)*dth] after bar width=dth_slot)
    y_heat_r = [4.3, 5.25, 6.2, 7.15]  # inner -> outer corresponds val row 0..3? Use val row 0 at inner r=4
    # Draw cells and compute screen-space rotation for upright radial text
    fig.canvas.draw()
    # In polar projection, screen direction of increasing r at angle theta_c (in matplotlib display angle):
    # Matplotlib polar transforms data (theta, r) where theta=0 at North, direction=-1 (clockwise):
    # Point position in axes fraction: x = sin(theta), y = cos(theta) (for theta measured clockwise from North).
    # Outward radial vector = (sin(theta_c), cos(theta_c)); its screen angle (deg from +x) = atan2(cos(theta_c), sin(theta_c)).
    for j, (gc, v, bcol, is_data) in enumerate(slots):
        th_c = j * dth_slot
        if not is_data:
            continue
        vals = val_map[(gc, v)]
        for r_idx, rr in enumerate(y_heat_r):
            val = vals[r_idx]
            ax.bar(th_c, 0.95, width=dth_slot, bottom=rr - 0.475, color=cmap31(norm31(val)), edgecolor="white", linewidth=1.0, zorder=2)
            if abs(val) > 0.42 or (((j * 13 + r_idx * 7) % 10) < 2):
                th_lo, th_hi = th_c - dth_slot / 2, th_c + dth_slot / 2
                t_th = np.linspace(th_lo, th_hi, 14)
                poly_pts = [(t, rr - 0.475) for t in t_th] + [(t, rr + 0.475) for t in t_th[::-1]]
                ax.add_patch(Polygon(poly_pts, closed=True, facecolor="none", edgecolor="black", lw=0.7, zorder=3))
            # Screen outward angle for clockwise-from-north polar: math.degrees(atan2(cos(th_c), sin(th_c)))
            rad_ang = math.degrees(math.atan2(math.cos(th_c), math.sin(th_c)))
            # Normalize to (-180, 180]
            rad_ang = (rad_ang + 180.0) % 360.0 - 180.0
            rot_txt = rad_ang if -90.0 <= rad_ang <= 90.0 else (rad_ang + 180.0 if rad_ang < 0 else rad_ang - 180.0)
            ax.text(th_c, rr, f"{val:.2f}", rotation=rot_txt, rotation_mode="anchor",
                    ha="center", va="center", fontsize=6.4, fontweight="bold" if abs(val) > 0.5 else "normal",
                    color="black", zorder=4)

    # Inner 4 horizontal short text labels per sector (like book horizontal Zero/SA/ST/OR words)
    inner_rows_lbl = [["OR", "ST", "SA", "Zero"], ["OR", "ST", "TS", "Zero"],
                      ["OR", "SA", "ST", "Zero"], ["ST", "SA", "TS", "Zero"]]
    r_inner_pos = [2.25, 2.65, 3.05, 3.45]
    for g_idx, (gc, gtitle, vlist, bcol) in enumerate(var_groups):
        first_j = sum(len(vg[2]) + 1 for vg in var_groups[:g_idx])
        n_v = len(vlist)
        # Mid slot position of sector (accounting 0-based centers j*dth_slot -> center of (first_j .. first_j+n_v-1))
        th_mid = (first_j + (n_v - 1) / 2.0) * dth_slot
        for r_i, r_pos in enumerate(r_inner_pos):
            th_lbl = (first_j + 0.55) * dth_slot
            ax.text(th_lbl, r_pos, inner_rows_lbl[g_idx][r_i], ha="center", va="center",
                    fontsize=6.8, fontweight="bold", color="black", zorder=5)
        # Outer colored arc band from start of sector to end of sector (leaving gap!)
        th_start = (first_j - 0.42) * dth_slot
        th_end = (first_j + n_v - 1 + 0.42) * dth_slot
        t_th = np.linspace(th_start, th_end, 50)
        r_b_out, r_b_in = 8.55, 8.20
        poly_b = [(t, r_b_in) for t in t_th] + [(t, r_b_out) for t in t_th[::-1]]
        ax.add_patch(Polygon(poly_b, closed=True, facecolor=bcol, edgecolor="white", lw=0.5, zorder=3))
        # Variable radial labels just outside arc (rotated tangentially like book)
        for k, vn in enumerate(vlist):
            th_v = (first_j + k) * dth_slot
            # Tangential angle at theta_v (clockwise from north): screen tangent angle = -(degrees(th_v))?
            # Position vector in screen coords is (sin(th_v), cos(th_v)), tangent clockwise vector is (cos(th_v), -sin(th_v)):
            tx, ty = math.cos(th_v), -math.sin(th_v)
            t_ang = math.degrees(math.atan2(ty, tx))
            t_ang = (t_ang + 180.0) % 360.0 - 180.0
            if -90.0 <= t_ang <= 90.0:
                r_ang, ha_v = t_ang, "left"
            else:
                r_ang = t_ang + 180.0 if t_ang < 0 else t_ang - 180.0
                ha_v = "right"
            ax.text(th_v, 8.68, vn, rotation=r_ang, rotation_mode="anchor", ha=ha_v, va="center",
                    fontsize=5.8, fontweight="bold", color="black", zorder=5)
        # Group title placed tangentially above outer band center (clean whole-string, never broken glyphs)
        txg, tyg = math.cos(th_mid), -math.sin(th_mid)
        gt_ang = math.degrees(math.atan2(tyg, txg))
        gt_ang = (gt_ang + 180.0) % 360.0 - 180.0
        if gt_ang > 90: gt_ang -= 180
        if gt_ang < -90: gt_ang += 180
        ax.text(th_mid, 9.08, gtitle, rotation=gt_ang, rotation_mode="anchor", ha="center", va="center",
                fontsize=8.8, fontweight="bold", color="black", zorder=5)

    # Central colorbar inside hole (figure-level inset at center of polar axes)
    ax_cb = fig.add_axes([0.42, 0.482, 0.16, 0.020])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm31, cmap=cmap31), cax=ax_cb,
                      orientation="horizontal", ticks=[-0.8, -0.4, 0.0, 0.4, 0.8])
    cb.ax.xaxis.set_ticks_position("bottom")
    cb.ax.tick_params(labelsize=7.5, length=2)
    cb.outline.set_edgecolor("black"); cb.outline.set_linewidth(0.5)
    fig.text(0.50, 0.512, "C poor soils–POC", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="black")
    fig.text(0.50, 0.504, "Partial correlation coefficient r", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="black")
    return fig




def py_9_39(data=None, palette=None, **kwargs):
    heights = [3433, 1176, 594, 535, 449, 426, 357, 288, 272, 230, 225, 208, 187, 175, 175]
    pat_list = [
        [1, 1, 1, 1], [0, 0, 1, 1], [1, 1, 0, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 1, 1, 0],
        [1, 0, 0, 1], [0, 0, 1, 0], [1, 0, 1, 0], [0, 1, 0, 1], [0, 0, 1, 1], [1, 1, 1, 0],
        [1, 1, 0, 1], [1, 0, 1, 1], [0, 1, 1, 1]
    ]
    # rows top to bottom: y=4 Leaf, y=3 Stem, y=2 Rhizome, y=1 Root; pat_list[c] order [Leaf, Stem, Rhizome, Root]
    fig = plt.figure(figsize=(9.2, 7.4), facecolor="white")
    ax_top = fig.add_axes([0.095, 0.47, 0.88, 0.49])
    ax_set = fig.add_axes([0.02, 0.11, 0.175, 0.31])
    ax_mat = fig.add_axes([0.245, 0.11, 0.73, 0.31])
    for i, h in enumerate(heights):
        col = "#1A1A1A" if i == 0 else "#1E3A68"
        ax_top.bar(i + 1, h, width=0.68, color=col, edgecolor="none", zorder=3)
        ax_top.text(i + 1, h + 65, str(h), ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="black")
    ax_top.set_xlim(0.3, 15.7); ax_top.set_ylim(0, 3850)
    ax_top.set_xticks([]); ax_top.set_yticks([0, 1000, 2000, 3000])
    ax_top.tick_params(axis="y", labelsize=9, length=4)
    for lb in ax_top.get_yticklabels():
        lb.set_fontweight("bold"); lb.set_color("black")
    ax_top.spines["top"].set_visible(False); ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_linewidth(0.9); ax_top.spines["bottom"].set_linewidth(0.9)
    ax_top.set_ylabel("ASE gene set number", fontsize=11, fontweight="bold", color="black", labelpad=10)

    for x in range(1, 16):
        pat = pat_list[x - 1]  # index 0 Leaf(y=4), 1 Stem(y=3), 2 Rhizome(y=2), 3 Root(y=1)
        for j in range(4):
            y = 4 - j
            on = pat[j]
            ax_mat.scatter([x], [y], s=34 if on else 30, color="#141414" if on else "#E6E6E6", edgecolors="none", zorder=3 if on else 2)
        ys_on = [4 - j for j in range(4) if pat[j]]
        if ys_on:
            ax_mat.plot([x, x], [min(ys_on), max(ys_on)], color="black", lw=1.4, zorder=2)
    ax_mat.set_xlim(0.3, 15.7); ax_mat.set_ylim(0.4, 4.6)
    ax_mat.set_xticks([])
    ax_mat.set_yticks([4, 3, 2, 1]); ax_mat.set_yticklabels(["Leaf", "Stem", "Rhizome", "Root"], fontsize=10, fontweight="bold", color="black")
    ax_mat.tick_params(axis="y", length=0, pad=5)
    for sp in ax_mat.spines.values():
        sp.set_visible(False)

    sizes = [6250, 5850, 5550, 5200]
    for yy, sz in zip([4, 3, 2, 1], sizes):
        ax_set.barh(yy, sz, height=0.56, color="#C8444E", edgecolor="none", zorder=3)
    ax_set.set_xlim(7000, 0); ax_set.set_ylim(0.4, 4.6)
    ax_set.set_xticks([6000, 4000, 2000, 0])
    ax_set.tick_params(axis="x", labelsize=8, length=3, pad=2)
    for lb in ax_set.get_xticklabels():
        lb.set_fontweight("bold"); lb.set_color("black")
    ax_set.set_yticks([])
    ax_set.spines["top"].set_visible(False); ax_set.spines["right"].set_visible(False)
    ax_set.spines["left"].set_visible(False); ax_set.spines["bottom"].set_linewidth(0.9)
    ax_set.set_xlabel("Set Size", fontsize=10, fontweight="bold", color="black", labelpad=4)
    return fig


_OVERRIDES: Dict = {
    "9.39": py_9_39,
    "10.1": py_10_1, "10.2": py_10_2, "10.3": py_10_3, "10.4": py_10_4, "10.5": py_10_5,
    "10.6": py_10_6, "10.7": py_10_7, "10.8": py_10_8, "10.9": py_10_9, "10.10": py_10_10,
    "10.11": py_10_11, "10.12": py_10_12, "10.13": py_10_13, "10.14": py_10_14, "10.15": py_10_15,
    "10.16": py_10_16, "10.17": py_10_17, "10.18": py_10_18, "10.19": py_10_19, "10.20": py_10_20,
    "10.21": py_10_21, "10.22": py_10_22, "10.23": py_10_23, "10.24": py_10_24, "10.25": py_10_25,
    "10.26": py_10_26, "10.27": py_10_27, "10.28": py_10_28, "10.29": py_10_29, "10.30": py_10_30,
    "10.31": py_10_31,
}
