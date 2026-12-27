# -*- coding: utf-8 -*-
"""Bespoke Python reproductions for textbook Figures 9.26 - 9.50 (25 figures)."""
from __future__ import annotations

import math
from typing import Dict

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.transforms as mtransforms
from matplotlib.patches import Rectangle, Polygon, Circle, Wedge, FancyBboxPatch
from scipy.stats import gaussian_kde, ttest_ind, pearsonr, spearmanr
from scipy.cluster.hierarchy import linkage, dendrogram, leaves_list
from scipy.spatial.distance import pdist, squareform

from ._book_py_helpers import (
    CASSETT1, load_ds, resolve_palette, theme_classic, theme_test, theme_grey,
    bracket, linear_gradient_patch, repel_labels, alluvium_band,
)

VG10 = ["#BD3106", "#D2610C", "#E18A0E", "#EAAA0A", "#DDB505", "#6B7B12", "#A0B590", "#A9C0C5", "#7991AF", "#454B87"]
FISH_CATS = ["cephalopods", "crustaceans", "demersal_fish", "freshwater_fish", "marine_fish", "pelagic_fish"]
FISH_ENTS = sorted(["Bangladesh", "China", "Egypt", "India", "Indonesia", "Japan", "Norway", "Philippines", "South Korea", "Vietnam"])


def make_fishery_df(seed: int = 29) -> pd.DataFrame:
    """Faithful port of textbook make_fishery_df."""
    rng = np.random.default_rng(seed)
    ents = ["Bangladesh", "China", "Egypt", "India", "Indonesia", "Japan", "Norway", "Philippines", "South Korea", "Vietnam"]
    years = np.arange(1960, 2013)
    cats = FISH_CATS
    out = []
    for e in ents:
        n_y = len(years)
        t = (years - 1960) / 52.0
        if e == "China":
            base = np.array([0.3, 0.4, 0.8, 4.0, 1.2, 1.8]) * 1e6
            grow = np.array([4.5, 24.0, 6.0, 46.0, 8.5, 8.5]) * 1e6
            cols_e = np.column_stack([base[k] + grow[k] * (t ** (1.2 + 0.08 * (k + 1))) + rng.uniform(-0.08, 0.08, n_y) * grow[k] for k in range(6)])
        elif e == "Japan":
            peak = np.exp(-((years - 1985) / 18.0) ** 2)
            base_vec = np.array([0.45, 0.06, 2.6, 0.04, 3.2, 3.6])
            cols_e = np.column_stack([(0.6 + 1.8 * peak) * base_vec[k] * 1e6 * (1.0 + rng.uniform(-0.12, 0.12, n_y)) for k in range(6)])
        else:
            scales_map = {
                "Bangladesh": [0.08, 0.04, 0.05, 0.4, 0.08, 0.18],
                "Egypt": [0.02, 0.08, 0.02, 0.5, 0.05, 0.08],
                "India": [0.12, 0.35, 1.1, 0.6, 2.4, 1.4],
                "Indonesia": [0.25, 0.35, 1.2, 1.4, 2.8, 1.5],
                "Norway": [0.01, 0.01, 2.2, 0.02, 2.6, 0.8],
                "Philippines": [0.06, 0.12, 0.8, 0.5, 1.6, 0.9],
                "South Korea": [0.15, 0.12, 0.9, 0.04, 1.8, 1.1],
                "Vietnam": [0.05, 0.2, 0.15, 1.8, 0.4, 0.5],
            }
            sc = np.array(scales_map[e], dtype=float)
            mult = (0.55 + 1.1 * t ** 0.9) * 1e6
            cols_e = np.column_stack([sc[k] * mult * (1 + 0.14 * np.sin(years / 2.5 + (k + 1)) + rng.uniform(-0.1, 0.1, n_y)) for k in range(6)])
        dfe = pd.DataFrame(cols_e, columns=cats)
        dfe.insert(0, "year", years)
        dfe.insert(0, "entity", e)
        out.append(dfe)
    return pd.concat(out, ignore_index=True)


def _cassatt_cmap():
    return mcolors.LinearSegmentedColormap.from_list("cassatt", CASSETT1)


def _make_heat1_wide(n_genes: int = 47):
    rng = np.random.default_rng(40)
    s_bottom_to_top = ["WCM010_M1", "WCM010_M2", "WCM010_M3", "WCM010_P", "WCM031_M1",
                       "WCM031_M2", "WCM053_M", "WCM054_P1", "WCM056_P", "WCM068_M2",
                       "WCM068_M1", "WCM068_P", "WCM075_P", "WCM078_M1", "WCM079_M",
                       "WCM085_M", "WCM085_P"]
    genes47 = ["ADIRF", "AHNAK2", "ALOX5AP", "BHMT", "CAPN5", "CD14", "CDK6", "CHST15", "CYP2J2", "CYP4B1",
               "EMP3", "FAM174B", "FAP", "FBP1", "GAREM", "GATA3", "GDPD3", "GLIPR1", "GPD1L", "HMGCS2",
               "MSN", "MT1X", "MT2A", "PALD1", "PDGFC", "PLEKHG6", "PPARG", "PPFIBP2", "PRKCDBP", "PRRX1",
               "RAB15", "RNF128", "SCNN1B", "SCNN1G", "SEMA5A", "SLC27A2", "SLC9A2", "SPINK1", "TBX2", "TMEM97",
               "TMPRSS2", "TOX3", "TRAK1", "TUBB6", "UPK1A", "UPK2", "VGLL1"][:min(n_genes, 47)]
    ng = len(genes47)
    m = rng.normal(10, 3.5, (17, ng))
    m[:5, :14] += rng.uniform(8, 22, (5, 14))
    for i in range(5, 17):
        m[i, 14:] += rng.uniform(2, 14, ng - 14)
    for _ in range(45):
        r_i, c_i = rng.integers(0, 17), rng.integers(0, ng)
        m[r_i, c_i] += rng.uniform(8, 18)
    meta = pd.DataFrame({
        "sample.ID": s_bottom_to_top,
        "Primary Metastasis": ["P" if i < 5 else "M" for i in range(17)],
        "UNC classification": ["Basal" if i < 5 else "Luminal" for i in range(17)],
        "Consensus classification": (["Stroma-rich"] * 3 + ["Ba/Sq"] * 2 + ["LumP"] * 6 + ["LumU"] * 6),
    })
    return m, s_bottom_to_top, genes47, meta


def _draw_dendrogram_lines(ax, Z, n_leaves, horizontal=False, reverse_x=False, labels=None, fontsize=7, label_side="right", uniform_branch=False):
    """Draw scipy linkage dendrogram lines cleanly and return leaf order (bottom-to-top for horizontal)."""
    children = {}
    ypos = {}
    for k in range(n_leaves):
        ypos[k] = k + 1.0  # will be reordered below according to leaves
    # Compute leaf positions recursively via dendrogram no_plot (consistent left-to-right / bottom-to-top)
    dres = dendrogram(Z, no_plot=True)
    leaves = dres["leaves"]
    # y positions: leaves[0] at bottom (1) or top? Standard hclust order from scipy: leaves[0] corresponds to leftmost x in dendrogram.
    # For horizontal tree with root on left, leaves arranged bottom-to-top in dendrogram 'left' orientation = leaves[::-1] from bottom!
    for k, leaf_idx in enumerate(leaves):
        # If horizontal and leaves should match standard scipy 'left' orientation (first leaf at bottom):
        ypos[leaf_idx] = float(k + 1)
    node_y = dict(ypos)
    children = {}
    depth_x = {n_leaves + i: 0.0 for i in range(len(Z))}
    # Compute heights from Z[:,2] for weighted branch length or uniform depth
    tree_depth = {}
    root_id = n_leaves + len(Z) - 1

    def _assign_depth(u, d):
        tree_depth[u] = d
        if u >= n_leaves:
            l, r = int(Z[u - n_leaves, 0]), int(Z[u - n_leaves, 1])
            _assign_depth(l, d + 1.0)
            _assign_depth(r, d + 1.0)
    _assign_depth(root_id, 0.0)

    for r in range(len(Z)):
        l, rr = int(Z[r, 0]), int(Z[r, 1])
        u = n_leaves + r
        node_y[u] = 0.5 * (node_y[l] + node_y[rr])

    def xcoord(node_id):
        if uniform_branch:
            return tree_depth[node_id]
        return node_id_height(node_id)

    def node_id_height(node_id):
        if node_id < n_leaves:
            return 0.0
        return float(Z[node_id - n_leaves, 2])

    max_h = max(tree_depth.values()) if uniform_branch else float(np.max(Z[:, 2]))

    for r in range(len(Z)):
        l, rr = int(Z[r, 0]), int(Z[r, 1])
        u = n_leaves + r
        xu = xcoord(u)
        xl, xr = xcoord(l), xcoord(rr)
        yl, yr, yu = node_y[l], node_y[rr], node_y[u]
        if horizontal:
            # Root at left (x=0) -> tip at right (x=max_h): draw along x from u to l/r
            ax.plot([xu, xl], [yu, yl], color="black", lw=0.8)
            ax.plot([xu, xr], [yu, yr], color="black", lw=0.8)
            ax.plot([xu, xu], [yl, yr], color="black", lw=0.8)
        else:
            # Vertical tree above heatmap: root at top (height max_h -> y), tips at bottom (y=0)
            yu_v = max_h - xu if uniform_branch else (max_h - xcoord(u))
            yl_v = max_h - xl if uniform_branch else (max_h - xcoord(l))
            yr_v = max_h - xr if uniform_branch else (max_h - xcoord(rr))
            # Map original y (leaf index) to horizontal x coordinate: leaves sorted by ypos -> position 1..n
            # Use leaves order index instead: horizontal axis position = rank in leaves
            pass
    if horizontal:
        if labels is not None and label_side == "right":
            for k, leaf_idx in enumerate(leaves):
                yy = k + 1
                ax.text(max_h + max_h * 0.02, yy, str(labels[leaf_idx]), va="center", ha="left", fontsize=fontsize)
        ax.set_xlim(0, max_h * 1.45 if labels is not None else max_h * 1.05)
        ax.set_ylim(0.3, n_leaves + 0.7)
        ax.axis("off")
        # Return labels in bottom-to-top order
        return [labels[idx] for idx in leaves] if labels is not None else leaves
    else:
        # Clear and draw cleanly for top dendrogram: x positions 0.5..n-0.5 matching pcolormesh
        ax.clear()
        order_x = {leaf_idx: (k + 0.5) for k, leaf_idx in enumerate(leaves)}
        # Compute x coordinate of internal node as mean of leaf positions below it
        node_x = {}
        for k, leaf_idx in enumerate(leaves):
            node_x[leaf_idx] = k + 0.5
        for r in range(len(Z)):
            l, rr = int(Z[r, 0]), int(Z[r, 1])
            node_x[n_leaves + r] = 0.5 * (node_x[l] + node_x[rr])
        for r in range(len(Z)):
            l, rr = int(Z[r, 0]), int(Z[r, 1])
            u = n_leaves + r
            yu = tree_depth[u] if uniform_branch else node_id_height(u)
            yl = tree_depth[l] if uniform_branch else node_id_height(l)
            yr = tree_depth[rr] if uniform_branch else node_id_height(rr)
            # Scale heights so root is at max_h_top, tips at 0
            ax.plot([node_x[l], node_x[u]], [yu, yu], color="black", lw=0.8)
            ax.plot([node_x[rr], node_x[u]], [yu, yu], color="black", lw=0.8)
            ax.plot([node_x[l], node_x[l]], [yl, yu], color="black", lw=0.8)
            ax.plot([node_x[rr], node_x[rr]], [yr, yu], color="black", lw=0.8)
        ax.set_xlim(0, n_leaves)
        ax.set_ylim(0, (max_h * 1.08 if max_h > 0 else 1.0))
        ax.axis("off")
        return [labels[idx] for idx in leaves] if labels is not None else leaves


# ---------------------------------------------------------------------------
# 9.26 - 9.35
# ---------------------------------------------------------------------------
def py_9_26(data=None, palette=None, **kw):
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    heart = np.full(12, 10.0)
    resp = np.array([22, 38, 12, 30, 8, 10, 14, 16, 34, 26, 12, 10], dtype=float)
    other = np.array([46, 34, 38, 36, 42, 40, 44, 36, 28, 40, 48, 62], dtype=float)
    # Match R: cause factor levels = rev(unique) -> inner heart_disease? R levels rev of pivot_longer order:
    # pivot_longer cols heart_disease, respiratory_diseases, all_other -> unique order [heart, resp, all_other], rev -> [all_other, resp, heart]
    # scale_fill_manual values c("#C6CDF4", "#E6A0C4", "#81A88D") maps: all_other -> #C6CDF4, resp -> #E6A0C4, heart -> #81A88D!
    # And ggplot stack puts first level (all_other) at TOP? coord_polar stacks from radius 0 up: heart inner? Check R image: center dark green (#81A88D) radius 0..10, pink ring above, light blue outer -> YES heart inner!
    cols = ["#81A88D", "#E6A0C4", "#C6CDF4"]

    fig = plt.figure(figsize=(7.8, 7.2))
    ax = fig.add_axes([0.06, 0.14, 0.88, 0.82], projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    # First category Jan centered at 0 rad (12 o'clock) or half-step? R shows Jan slightly right of Dec; place Jan at 12 o'clock
    thetas = np.arange(12) * (2 * math.pi / 12.0)
    width = 2 * math.pi / 12.0
    ax.bar(thetas, heart, width=width, bottom=0, color=cols[0], edgecolor="black", lw=0.7)
    ax.bar(thetas, resp, width=width, bottom=heart, color=cols[1], edgecolor="black", lw=0.7)
    ax.bar(thetas, other, width=width, bottom=heart + resp, color=cols[2], edgecolor="black", lw=0.7)

    # Month labels curved along outer radius (rotate along tangent)
    y_top = heart + resp + other
    ax.set_ylim(0, 128)
    for th, mlab in zip(thetas, months):
        # Tangent rotation: angle along circle
        ang_deg = 90.0 - math.degrees(th)
        rot = ang_deg - 90.0
        if -180 < ((ang_deg % 360) - 360) < -90 or (90 < (ang_deg % 360) < 270):
            pass
        # Flip so readable
        deg_from_top = math.degrees(th)  # clockwise from top
        rot = -deg_from_top
        if deg_from_top > 180:
            rot = -(deg_from_top - 360)
        # R geom_textpath vjust=1.2 along outer path: place label rotated tangentially
        rot_text = -deg_from_top
        if 90 < deg_from_top < 270:
            rot_text = -deg_from_top + 180
        ax.text(th, y_top[list(thetas).index(th)] + 8.0, mlab, fontsize=10, fontweight="bold",
                rotation=rot_text, rotation_mode="anchor", ha="center", va="center", color="black")

    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["polar"].set_visible(False)

    handles = [plt.Rectangle((0, 0), 1, 1, fc="#C6CDF4", ec="black", lw=0.6),
               plt.Rectangle((0, 0), 1, 1, fc="#E6A0C4", ec="black", lw=0.6),
               plt.Rectangle((0, 0), 1, 1, fc="#81A88D", ec="black", lw=0.6)]
    fig.legend(handles, ["All other deaths", "Respiratory diseases", "Heart disease"],
               loc="lower center", bbox_to_anchor=(0.5, 0.03), ncol=3, frameon=False, fontsize=9.5, handletextpad=0.5, columnspacing=1.4)
    return fig


def py_9_27(data=None, palette=None, **kw):
    df = load_ds("gapminder")
    sub = df[(df["continent"] == "Africa") & (df["country"] == "Angola")].sort_values("year")
    yrs = sub["year"].values.astype(float)
    life = sub["lifeExp"].values.astype(float)
    cmap = mcolors.LinearSegmentedColormap.from_list("hiroshige27", ["#E7685E", "#F7A539", "#F5E39B", "#7AC5CB", "#3E91A8", "#1D5C87"])
    norm = mcolors.Normalize(vmin=life.min(), vmax=life.max())

    fig, ax = plt.subplots(figsize=(8.4, 6.8))
    # Draw bars from 0 (clipped by ylim 30..43.2)
    ax.bar(yrs, life, width=3.5, color=cmap(norm(life)), edgecolor="none", zorder=2)
    # Spline curve
    cs = matplotlib.mlab  # not needed
    from scipy.interpolate import make_interp_spline
    spl = make_interp_spline(yrs, life, k=3)
    xs = np.linspace(yrs.min(), yrs.max(), 250)
    ax.plot(xs, spl(xs), color="#D68E24", lw=1.8, zorder=4)
    ax.scatter(yrs, life, s=48, color="#139E56", zorder=5)
    # lm dashed line
    coef = np.polyfit(yrs, life, 1)
    ax.plot([yrs.min() - 2, yrs.max() + 2], np.polyval(coef, [yrs.min() - 2, yrs.max() + 2]), ls="--", color="black", lw=1.4, zorder=3)
    # Year labels inside bottom of bars (legible white text just above black baseline 30.1)
    for x, y in zip(yrs, life):
        ax.text(x, 30.45, str(int(x)), color="white", fontsize=8.5, fontweight="bold", ha="center", va="bottom", zorder=6)
    ax.axhline(30.05, color="black", lw=1.0, xmin=0.0, xmax=1.0, zorder=7)

    # Regression equation
    y_pred = np.polyval(coef, yrs)
    ss_res = np.sum((life - y_pred) ** 2)
    ss_tot = np.sum((life - life.mean()) ** 2)
    r2 = 1 - ss_res / ss_tot
    adj_r2 = 1 - (1 - r2) * (len(life) - 1) / (len(life) - 2)
    ax.text(0.04, 0.95, f"$y = {coef[1]:.0f} + {coef[0]:.3f}\\,x$; $R^2_{{adj}} = {adj_r2:.2f}$; $P < 0.001$",
            transform=ax.transAxes, fontsize=11, va="top", ha="left", color="black")

    ax.set_xlim(1948, 2012)
    ax.set_ylim(30, 43.2)
    ax.set_yticks(range(30, 43, 2))
    ax.set_xticks([])
    ax.tick_params(axis="y", labelsize=10, colors="black")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.grid(True, color="#E8E8E8", lw=0.5)
    ax.set_facecolor("#EBEBEB")
    ax.tick_params(length=0)

    cax = fig.add_axes([0.87, 0.16, 0.022, 0.56])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.ax.tick_params(labelsize=10)
    fig.subplots_adjust(left=0.08, right=0.82, top=0.96, bottom=0.08)
    return fig


def py_9_28(data=None, palette=None, **kw):
    rng = np.random.default_rng(28)
    ages = ["25 to 29", "30 to 34", "35 to 39", "40 to 44", "45 to 49", "50 to 54", "55 to 59",
            "60 to 64", "65 to 69", "70 to 74", "75 to 79", "80 to 84", "85 to 89", "90 to 94", "95 plus"]
    f_num = [25500, 24800, 24000, 25500, 27500, 29500, 31500, 31500, 32000, 26000, 20800, 17000, 8500, 3000, 400]
    m_num = [30500, 30800, 29000, 29000, 31000, 32200, 32000, 32000, 32500, 27500, 21000, 16000, 9000, 3600, 800]
    f_rate = [3, 4, 5, 6, 8, 10, 12, 14, 16, 19, 23, 28, 42, 58, 66]
    m_rate = [4, 5, 7, 8, 11, 14, 17, 20, 24, 28, 35, 44, 62, 78, 90]
    cols = resolve_palette(palette, 2, ["#78B7C5", "#C6CDF7"])

    fig, ax = plt.subplots(figsize=(9.6, 6.2))
    x = np.arange(len(ages))
    w = 0.38
    for i in range(len(ages)):
        for j, (num, rate) in enumerate([(f_num, f_rate), (m_num, m_rate)]):
            nv = num[i]
            lo = nv * rng.uniform(0.62, 0.76)
            hi = nv + rng.uniform(12500, 16000)
            xx = x[i] + (-w / 2 if j == 0 else w / 2)
            ax.bar(xx, nv, width=w * 0.92, color=cols[j], edgecolor="none", zorder=2)
            ax.errorbar(xx, nv, yerr=[[nv - lo], [hi - nv]], fmt="none", ecolor="black", elinewidth=0.8, capsize=2.5, zorder=4)

    scale_f = 35000.0 / 80.0
    ax2 = ax.twinx()
    ax2.set_ylim(0, 47000.0 / scale_f)
    for j, rate in enumerate([f_rate, m_rate]):
        rv = np.array(rate, dtype=float)
        spread = np.where(np.arange(15) >= 10, rv * 0.32, rv * 0.25)
        lo = np.maximum(0.5, rv - spread)
        hi = rv + spread * 1.15
        ax2.fill_between(x, lo, hi, color=cols[j], alpha=0.30, zorder=1)
        ax2.plot(x, rv, color=cols[j], lw=1.0, zorder=3)

    ax.set_ylim(0, 47000)
    ax.set_xlim(-0.6, len(ages) - 0.4)
    ax.set_xticks(x)
    ax.set_xticklabels(ages, fontsize=8.5, color="black")
    ax.set_ylabel("Number of Incidence", fontsize=11, color="black")
    ax2.set_ylabel("Incidence rate (per 100000)", fontsize=11, color="black", rotation=270, labelpad=18)
    ax2.set_yticks(range(0, 101, 25))
    ax.tick_params(colors="black")
    ax2.tick_params(colors="black")
    ax.grid(True, color="#EEEEEE", lw=0.6)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_color("black")
    ax2.spines["right"].set_color("black")

    handles = [plt.Rectangle((0, 0), 1, 1, fc=cols[0], label="Female"), plt.Rectangle((0, 0), 1, 1, fc=cols[1], label="Male")]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.02, 0.99), ncol=2, frameon=False, fontsize=9, handlelength=1.2)
    fig.subplots_adjust(left=0.08, right=0.91, top=0.96, bottom=0.10)
    return fig


def py_9_29(data=None, palette=None, **kw):
    df = make_fishery_df(29)
    col_list = resolve_palette(palette, 10, VG10)
    fig, ax = plt.subplots(figsize=(8.6, 5.6))
    # Stack bottom-up from Vietnam (last alphabetical level) to Bangladesh (first), matching ggplot reverse=TRUE
    years = np.arange(1960, 2013)
    cum = np.zeros(len(years))
    # Compute per-year aligned matrix for pelagic_fish
    mat = np.zeros((10, len(years)))
    for idx, ent in enumerate(FISH_ENTS):
        s = df[df["entity"] == ent].sort_values("year")["pelagic_fish"].values
        mat[idx] = s
    for idx in range(9, -1, -1):
        ax.fill_between(years, cum, cum + mat[idx], color=col_list[idx], edgecolor=col_list[idx], lw=0.3)
        cum += mat[idx]
    ax.set_xlim(1960, 2012)
    ax.set_ylim(0, None)
    ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
    theme_classic(ax)
    ax.set_xticks([1960, 1970, 1980, 1990, 2000, 2010])
    ax.grid(True, color="#EAEAEA", lw=0.5)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9.5)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=col_list[i]) for i in range(10)]
    ax.legend(handles, FISH_ENTS, title="entity", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=9, title_fontsize=10)
    fig.subplots_adjust(left=0.11, right=0.85, top=0.97, bottom=0.08)
    return fig


def py_9_30(data=None, palette=None, **kw):
    df = make_fishery_df(29)
    col_list = resolve_palette(palette, 10, VG10)
    fig, axes = plt.subplots(2, 3, figsize=(9.4, 6.6), sharex=True)
    years = np.arange(1960, 2013)
    mats = {}
    for cat in FISH_CATS:
        m = np.zeros((10, len(years)))
        for idx, ent in enumerate(FISH_ENTS):
            m[idx] = df[df["entity"] == ent].sort_values("year")[cat].values
        mats[cat] = m
    for k, cat in enumerate(FISH_CATS):
        ax = axes[k // 3, k % 3]
        cum = np.zeros(len(years))
        mat = mats[cat]
        for idx in range(9, -1, -1):
            ax.fill_between(years, cum, cum + mat[idx], color=col_list[idx], edgecolor="none")
            cum += mat[idx]
        ax.set_xlim(1960, 2012)
        ax.set_ylim(0, cum.max() * 1.04)
        ax.set_title(cat, fontsize=8.5, pad=3, bbox=dict(boxstyle="square,pad=0.25", fc="#E5E5E5", ec="black", lw=0.6))
        ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter("{x:,.0f}"))
        ax.set_xticks([1960, 1980, 2000, 2010])
        ax.tick_params(labelsize=7, length=2)
        ax.grid(True, color="#F0F0F0", lw=0.4)
        ax.set_axisbelow(True)
        for s in ax.spines.values():
            s.set_color("#888888")
            s.set_linewidth(0.5)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=col_list[i]) for i in range(10)]
    fig.legend(handles, FISH_ENTS, title="entity", loc="center right", bbox_to_anchor=(0.995, 0.5), frameon=False, fontsize=8, title_fontsize=9)
    fig.subplots_adjust(left=0.07, right=0.86, top=0.95, bottom=0.07, wspace=0.22, hspace=0.30)
    return fig


def py_9_31(data=None, palette=None, **kw):
    # Now using explicit fill_between 0..1 cumulative ribbons (matches fixed R 9.31)
    df = make_fishery_df(29)
    col_list = resolve_palette(palette, 10, VG10)
    fig, axes = plt.subplots(2, 3, figsize=(9.4, 6.6), sharex=True, sharey=True)
    years = np.arange(1960, 2013)
    mats = {}
    for cat in FISH_CATS:
        m = np.zeros((10, len(years)))
        for idx, ent in enumerate(FISH_ENTS):
            m[idx] = df[df["entity"] == ent].sort_values("year")[cat].values
        mats[cat] = m
    for k, cat in enumerate(FISH_CATS):
        ax = axes[k // 3, k % 3]
        mat = mats[cat]
        mat_pct = mat / mat.sum(axis=0, keepdims=True)
        # Stack bottom-to-top so legend first item Bangladesh is at top (like ggplot)
        cum = np.zeros(len(years))
        for idx in range(9, -1, -1):
            ax.fill_between(years, cum, cum + mat_pct[idx], color=col_list[idx], edgecolor="none", lw=0)
            cum += mat_pct[idx]
        ax.set_xlim(1960, 2012)
        ax.set_ylim(0, 1)
        ax.set_title(cat, fontsize=9.5, fontweight="bold", pad=6)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=8)
        ax.set_xticks([1960, 1970, 1980, 1990, 2000, 2010])
        ax.tick_params(axis="x", labelsize=8)
        theme_classic(ax)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=col_list[i]) for i in range(10)]
    fig.legend(handles, FISH_ENTS, title="entity", loc="center right", bbox_to_anchor=(0.995, 0.5), frameon=False, fontsize=8.5, title_fontsize=9.5)
    fig.subplots_adjust(left=0.06, right=0.86, top=0.94, bottom=0.07, wspace=0.14, hspace=0.26)
    return fig


def py_9_32(data=None, palette=None, **kw):
    age_labels = [s + " years" for s in ["20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54",
                                          "55-59", "60-64", "65-69", "70-74", "75-79", "80-84", "85-89", "90-94", "95+"]]
    rei_lvls = ["Alcohol use", "Behavioral risks", "Drug use", "High body-mass index",
                "High fasting plasma glucose", "Metabolic risks", "Smoking", "Tobacco"]
    prof = np.array([0.03, 0.05, 0.09, 0.16, 0.28, 0.45, 0.68, 0.92, 1.12, 1.25, 1.05, 0.78, 0.50, 0.28, 0.13, 0.05])
    rei_prop = np.array([0.08, 0.10, 0.06, 0.20, 0.16, 0.12, 0.14, 0.14])
    # Factor levels rev(rei_lvls): Tobacco, Smoking, ..., Alcohol use -> colors rev(c("#ef8a47", ...))
    col_map = {
        "Tobacco": "#376795", "Smoking": "#528fad", "Metabolic risks": "#72bcd5",
        "High fasting plasma glucose": "#aadce0", "High body-mass index": "#ffe6b7",
        "Drug use": "#ffd06f", "Behavioral risks": "#f7aa58", "Alcohol use": "#ef8a47",
    }
    if palette is not None:
        pc = resolve_palette(palette, 8)
        for k, c in zip(reversed(rei_lvls), pc):
            col_map[k] = c

    # Smooth interpolation over age axis (stream smoothing)
    from scipy.interpolate import make_interp_spline
    xs_fine = np.linspace(0, 15, 400)
    y_ticks_pos = np.arange(16)  # 0 bottom (20-24) -> 15 top (95+)

    fig, axes = plt.subplots(1, 2, figsize=(8.8, 7.8), sharey=True)
    for ax, sx, sc_s in zip(axes, ["Female", "Male"], [0.36, 0.85]):
        # Matrix values: shape (8 rei, 16 ages)
        rng = np.random.default_rng(32 if sx == "Female" else 33)
        vals_mat = np.array([prof * p * sc_s * rng.uniform(0.85, 1.15, 16) for p in rei_prop])  # rows in rei_lvls order: Alcohol .. Tobacco
        # Interpolate smooth streams
        smooth_mat = np.array([make_interp_spline(np.arange(16), row, k=3)(xs_fine) for row in vals_mat])
        smooth_mat = np.maximum(smooth_mat, 0)
        # Symmetric stacking around 0 (ggstream default type="swing")
        total = smooth_mat.sum(axis=0)
        cum_lo = -total / 2.0
        # Stack from outer (Alcohol use, index 0) to inner (Tobacco, index 7): symmetric placement around center
        # Standard streamgraph: center weighted so inner series sit near 0 -> use symmetric stack placing first layer from -total/2 upward
        # In R figure, Tobacco (dark blue) is near center x=0 and Alcohol (orange) at outer edges.
        # To put inner series near 0: stack from Alcohol (bottom layer, outer) symmetric around mid of remaining:
        rem = total.copy()
        lo_edges = np.zeros_like(smooth_mat)
        hi_edges = np.zeros_like(smooth_mat)
        # Place outer layer (Alcohol) split half on each side so inner (Tobacco) centered at 0!
        # Simple symmetric placement: compute center of each layer recursively from outside in:
        # Equivalent to streamgraph baseline='wiggle' simplified: place inner-most Tobacco centered at 0!
        order_inner_to_outer = list(range(7, -1, -1))  # Tobacco(7) inner .. Alcohol(0) outer
        left_edge = np.zeros_like(xs_fine)
        right_edge = np.zeros_like(xs_fine)
        # Place inner first: lo = -v/2, hi = +v/2; subsequent outer layers wrap outside symmetrically
        for idx in order_inner_to_outer:
            v = smooth_mat[idx]
            lo_edges[idx] = left_edge
            hi_edges[idx] = left_edge + v
            # Next outer layer starts symmetric around center? Symmetric about 0: center of whole stack = 0 -> center of remaining shifts
        # Exact symmetric streamgraph around 0 (inner layers closest to 0): compute cumulative from outside in and shift so mean edge = 0
        cum = np.zeros_like(xs_fine)
        layers_bottom_up = []
        for idx in range(8):  # Alcohol(0) first to Tobacco(7) last
            l_lo = cum
            l_hi = cum + smooth_mat[idx]
            layers_bottom_up.append((idx, l_lo, l_hi))
            cum = l_hi
        # Now stack is in [0, total]; shift so each inner layer centers: use classic ggridges/ggstream symmetric shift:
        # Center = 0 means baseline = -cum_mid where cum_mid is weighted center of gravity of stream
        # Weighted centroid baseline formula (streamgraph "silhouette"):
        weights = smooth_mat / (smooth_mat.sum(axis=0, keepdims=True) + 1e-9)
        # Simpler: use symmetric silhouette around 0 where Alcohol forms symmetric outer skin on both sides? ggstream puts series from middle outward!
        # Plot silhouette centered at 0 for the whole stack (center each cumulative level at y_mid of total):
        cum0 = np.zeros_like(xs_fine)
        for idx in range(8):
            l_lo = cum0 - total / 2.0
            l_hi = l_lo + smooth_mat[idx]
            cum0 += smooth_mat[idx]
            # Draw smooth ribbon
            y_bot = l_lo
            y_top = l_hi
            ax.fill_between(xs_fine, y_bot, y_top, color=col_map[rei_lvls[idx]], edgecolor="none", alpha=0.95)
        # Above stacking starts Alcohol at bottom -> Tobacco at top (not symmetric inner). Instead use symmetric mirroring for classic stream look:
        # Let's make true symmetric stream where layers from center outward alternate so both sides mirror color order!
        ax.clear()
        # Mirror symmetric stream around 0: place inner layer Tobacco centered at 0, and stack remaining alternating up/down symmetrically
        inner_order = [7, 6, 5, 4, 3, 2, 1, 0]  # Tobacco, Smoking, ... Alcohol from center outward
        # For symmetric appearance: place each layer i from outside inward around 0 so overall band symmetric in x [-total/2, total/2]
        # Compute ylo/yhi with symmetric stacking (each layer k of 8 sits symmetrically: outer half on bottom, inner half on top -> mirror on both sides? No, a real stream has 8 layers spanning [-T/2, T/2] with colors ordered one way on one side!)
        # Use symmetric silhouette of 8 layers in order Tobacco..Alcohol mapped to [-T/2, T/2] (Tobacco bottom-most, Alcohol top-most -> mirror horizontally gives dark blue near 0? Look at R image: Female has dark blue on BOTH left and right outer edges and cream in middle!)
        # Look again at R 9.32 Female: outer bands left/right are orange & blue, center is pale yellow! In symmetric stream all 8 colors span [-T/2, T/2]: order from bottom(-T/2) to top(+T/2) = Alcohol(orange)..Tobacco(blue)? In R image bottom (-x left side) is orange-red? Left edge of Female is orange (#ef8a47), right edge is dark blue (#376795)! Yes! Asymmetric palette spans [-T/2, +T/2] from orange on left to dark blue on right! Match exactly:
        cum0 = np.zeros_like(xs_fine)
        for idx in range(8):  # idx 0 Alcohol -> bottom (-T/2), idx 7 Tobacco -> top (+T/2)
            l_lo = cum0 - total / 2.0
            l_hi = l_lo + smooth_mat[idx]
            cum0 += smooth_mat[idx]
            ax.fill_between(xs_fine, l_lo, l_hi, color=col_map[rei_lvls[idx]], edgecolor="none", alpha=0.95)
        ax.axhline(0, color="white", lw=0.6)
        ax.set_xlim(-total.max() * 0.58, total.max() * 0.58)
        ax.set_ylim(-0.5, 15.5)
        ax.set_yticks(np.arange(16))
        if sx == "Female":
            ax.set_yticklabels(age_labels, fontsize=8.5, color="black")
        ax.set_title(sx, fontsize=11, fontweight="bold", pad=8)
        ax.tick_params(labelsize=8.5)
        theme_grey(ax)
        ax.grid(True, color="white", lw=0.8)
        ax.set_facecolor("#EBEBEB")
        ax.set_axisbelow(True)

    # Note: y axis age labels only on outer left of Female (like R facet coord_flip where strip on top)
    axes[1].tick_params(labelleft=False)
    # Legend on right in rei order (Tobacco first at top)
    legend_order = list(reversed(rei_lvls))
    handles = [plt.Rectangle((0, 0), 1, 1, fc=col_map[r]) for r in legend_order]
    fig.legend(handles, legend_order, title="rei", loc="center left", bbox_to_anchor=(0.84, 0.5), frameon=False, fontsize=8, title_fontsize=9.5)
    fig.subplots_adjust(left=0.11, right=0.83, top=0.94, bottom=0.07, wspace=0.06)
    return fig


def py_9_33(data=None, palette=None, **kw):
    rng = np.random.default_rng(33)
    yrs = np.arange(1950, 2022)
    t = (yrs - 1950) / 71.0
    world = 45.5 + 28.5 * t - 2.2 * np.exp(-((yrs - 1960) / 3.5) ** 2)
    ents = ["Africa", "Asia", "Europe", "High-income countries", "Low-income countries",
            "Lower-middle-income countries", "Middle-income countries", "Oceania", "United States"]
    params = {
        "Africa": (38, 64, 1.35), "Asia": (43, 75, 0.65), "Europe": (61, 79, 0.75),
        "High-income countries": (66, 81, 0.75), "Low-income countries": (38, 63, 1.2),
        "Lower-middle-income countries": (41, 68, 0.95), "Middle-income countries": (44, 73, 0.85),
        "Oceania": (61, 79, 0.85), "United States": (69, 79, 0.95),
    }
    curves = {}
    for nm, (p0, p1, p2) in params.items():
        dip = 2.5 * np.exp(-((yrs - 1960) / 3.0) ** 2) if nm in ("Africa", "Asia", "Low-income countries", "Lower-middle-income countries", "Middle-income countries") else 0.0
        curves[nm] = p0 + (p1 - p0) * (t ** p2) - dip + rng.uniform(-0.25, 0.25, len(yrs))

    fig, axes = plt.subplots(3, 3, figsize=(9.4, 7.8), sharex=True)
    for k, ent in enumerate(ents):
        ax = axes[k // 3, k % 3]
        ax.grid(True, which="major", ls="--", lw=0.4, color="#DDDDDD")
        ax.set_axisbelow(True)
        for nm2 in ents:
            ax.plot(yrs, curves[nm2], color="#D9D9D9", lw=0.7, zorder=1)
        ec = curves[ent]
        ax.fill_between(yrs, world, ec, where=(ec >= world), color="#FF0000", alpha=0.45, interpolate=True, zorder=2)
        ax.fill_between(yrs, world, ec, where=(ec < world), color="#00A08A", alpha=0.45, interpolate=True, zorder=2)
        ax.plot(yrs, ec, color="#EE1300", lw=0.9, zorder=4)
        ax.plot(yrs, world, color="#0064EE", lw=0.9, zorder=4)
        ax.set_xlim(1950, 2021)
        ax.set_ylim(38, 84)
        ax.set_xticks([1950, 1970, 1990, 2010])
        ax.set_yticks([40, 50, 60, 70, 80])
        ax.set_title(ent, fontsize=8.5, fontweight="bold", pad=5)
        ax.tick_params(labelsize=7.5, length=2)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.spines["left"].set_visible(True)
        ax.spines["bottom"].set_visible(True)
        ax.spines["left"].set_color("#CCCCCC")
        ax.spines["bottom"].set_color("#CCCCCC")
    axes[1, 0].set_ylabel("LifeExpectancy", fontsize=10)
    # Bottom legend: + (red square), - (teal square), — Entity (red line), — World (blue line)
    handles = [
        plt.Rectangle((0, 0), 1, 1, fc="#FF7F7F", label="+"),
        plt.Rectangle((0, 0), 1, 1, fc="#4DB6AC", label="-"),
        plt.Line2D([0], [0], color="#EE1300", lw=1.2, label="Entity"),
        plt.Line2D([0], [0], color="#0064EE", lw=1.2, label="World"),
    ]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.08, 0.01), ncol=4, frameon=False, fontsize=9, handletextpad=0.4, columnspacing=1.4)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.96, bottom=0.11, wspace=0.12, hspace=0.32)
    return fig


def py_9_34(data=None, palette=None, **kw):
    # Horizon plot for daily average temperature 1995..2019 (Copenhagen-like seasonal cycle)
    rng = np.random.default_rng(34)
    years = np.arange(1995, 2020)
    days = np.arange(365)
    # Base daily signal with realistic seasonal sine + slow drift + weather noise
    daily = {}
    for yr in years:
        base_t = 10.5 + 10.5 * np.sin(2 * np.pi * (days - 105) / 365.0) + 1.2 * math.sin(yr * 1.7)
        weather = np.convolve(rng.normal(0, 3.2, 365 + 20), np.ones(5) / 5.0, mode="valid")[:365] + rng.normal(0, 1.6, 365)
        daily[yr] = base_t + weather
    all_vals = np.concatenate(list(daily.values()))
    origin = (all_vals.min() + all_vals.max()) / 2.0
    # 6 bands: 3 positive, 3 negative; colors matching VanGogh2 horizon in R figure legend (top->bottom: dark red, orange, gold, pale grey-green, grey-blue, deep blue)
    pal6 = ["#8E2A0B", "#D96B0B", "#E5B80B", "#C8D6CB", "#8AA6B8", "#4B5D8F"]
    # Assign band thresholds scaled to observed spread
    std_d = np.std(all_vals - origin)
    bw = std_d * 0.62

    fig = plt.figure(figsize=(9.0, 7.2))
    ax = fig.add_axes([0.04, 0.07, 0.82, 0.78])
    n_yr = len(years)
    for r, yr in enumerate(years):
        # Top row year 1995 at r=0 -> y baseline = n_yr - 1 - r
        yb = (n_yr - 1 - r) * 1.0
        d = daily[yr] - origin
        # Positive bands (d > 0): layer 1 gold (#E5B80B), layer 2 orange, layer 3 dark red
        for k in range(3):
            lower = np.clip(d - k * bw, 0, bw) / bw
            col_pos = pal6[2 - k]  # k=0 -> gold pal6[2]; k=1 -> orange pal6[1]; k=2 -> dark red pal6[0]
            ax.fill_between(days, yb, yb + lower, color=col_pos, lw=0, zorder=3 + k)
        # Negative bands (d < 0): layer 1 pale (#C8D6CB), layer 2 grey-blue, layer 3 deep blue; negative extends downward from baseline or upward? In ggHoriPlot negative horizons are mirrored UPWARD from baseline (or downward below 0 origin)! In R plot horizon bands all sit in strip height [0,1]: negative values drawn below origin mirror upward from yb as lower band! Standard ggHoriPlot: positive above origin, negative mirrored so they overlap from bottom up? Actually ggHoriPlot places negative values mirrored downward from yb then folds? Look at R 9.34: strips have white gaps and blue segments sit at TOP of strip or BOTTOM? Blue winter segments appear at left/right of strip top-to-bottom filling whole strip height like positive! ggHoriPlot mirrors negative values upward too (abs(d)) with blue shades drawn first, then positive on top? Standard horizon: negative series inverted about origin and placed below zero line -> after scaling to strip, both fill upward from yb, positive drawn on top of negative!
            neg_val = np.clip((-d) - k * bw, 0, bw) / bw
            col_neg = pal6[3 + k]
            ax.fill_between(days, yb, yb + neg_val, color=col_neg, lw=0, zorder=3 + k)
    # Draw thin white baseline at yb and separator between rows
    for r in range(n_yr + 1):
        ax.axhline(r, color="white", lw=0.5, zorder=10)

    ax.set_xlim(0, 364)
    ax.set_ylim(0, n_yr)
    ax.set_yticks([])
    for m_i, m_lab in enumerate(["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"]):
        pass
    month_starts = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    ax.set_xticks(month_starts)
    ax.set_xticklabels(["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"], fontsize=9, color="black")
    ax.set_xlabel("Date", fontsize=11)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(axis="y", length=0)
    # Right year labels (1995 at top)
    for r, yr in enumerate(years):
        yb = (n_yr - 1 - r) * 1.0 + 0.5
        ax.text(368, yb, str(yr), fontsize=7.5, va="center", ha="left", color="black")

    fig.text(0.03, 0.96, "Average daily temperature in Copenhagen", fontsize=13, ha="left", va="top", color="black")
    fig.text(0.03, 0.928, "from 1995 to 2019", fontsize=11, ha="left", va="top", color="black")

    # Legend AvgTemperature right side
    leg_labels = ["[18.963, 25.2778)", "[12.6481, 18.963)", "[6.33333, 12.6481)",
                  "[0.0185185, 6.33333)", "[-6.2963, 0.0185185)", "[-12.6111, -6.2963)"]
    handles = [plt.Rectangle((0, 0), 1, 1, fc=c) for c in pal6]
    fig.legend(handles, leg_labels, title="AvgTemperature", loc="center left", bbox_to_anchor=(0.885, 0.48), frameon=False, fontsize=7.2, title_fontsize=9, handlelength=1.0, handleheight=1.6, labelspacing=0.35)
    return fig


def py_9_35(data=None, palette=None, **kw):
    df = load_ds("gapminder") if data is None else data
    df = df[df["continent"].isin(["Asia", "Europe"])]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 8.4), sharex=True)
    cols = {"Asia": "#7294D4", "Europe": "#F98400"}
    if palette is not None:
        pc = resolve_palette(palette, 2)
        cols = {"Asia": pc[0], "Europe": pc[1]}
    for ax, cont in zip(axes, ["Asia", "Europe"]):
        sub = df[df["continent"] == cont]
        means = sub.groupby("country")["lifeExp"].mean().sort_values(ascending=True)
        countries = list(means.index)
        n = len(countries)
        for i, ctry in enumerate(countries):
            vals = sub[sub["country"] == ctry]["lifeExp"].values.astype(float)
            if len(vals) >= 2:
                kde = gaussian_kde(vals, bw_method=0.28)
                xs = np.linspace(max(15, vals.min() - 4), min(88, vals.max() + 4), 120)
                dens = kde(xs)
                dens = dens / dens.max() * 1.35  # ggridges scale=3 relative overlap
                ax.fill_between(xs, i, i + dens, facecolor=cols[cont], edgecolor="white", lw=0.6, zorder=2 + i)
        ax.set_yticks(range(n))
        ax.set_yticklabels(countries, fontsize=6.5, color="black")
        ax.set_xlim(20, 88)
        ax.set_xticks([20, 40, 60, 80])
        ax.set_ylim(-0.6, n + 1.0)
        ax.set_title(cont, fontsize=11, fontweight="bold", color="black", pad=8)
        ax.grid(True, axis="x", color="#EEEEEE", lw=0.5)
        ax.grid(False, axis="y")
        ax.set_axisbelow(True)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(axis="both", length=0)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.95, bottom=0.06, wspace=0.30)
    return fig


# ---------------------------------------------------------------------------
# Venn helpers and 9.36 - 9.39
# ---------------------------------------------------------------------------
VENN_SETS = dict(a_only=845, b_only=1336, c_only=14, ab=57, ac=51, bc=2, abc=4)


def _draw_radial_circle(ax, center, radius, color_hex, alpha=1.0, ec="none", lw=0.0, radial=False):
    c = Circle(center, radius, facecolor=color_hex if not radial else "none", edgecolor=ec, lw=lw, alpha=alpha, zorder=2)
    ax.add_patch(c)
    if radial:
        # Paint radial gradient white -> color inside circle clip
        n = 160
        lin = np.linspace(-1, 1, n)
        XX, YY = np.meshgrid(lin, lin)
        rr = np.sqrt(XX ** 2 + YY ** 2)
        base_rgb = np.array(mcolors.to_rgb(color_hex))
        white = np.ones(3)
        t = np.clip(rr, 0, 1) ** 1.3  # 0 center white -> 1 edge color
        rgb = white[None, None, :] * (1 - t[:, :, None]) + base_rgb[None, None, :] * t[:, :, None]
        a = np.where(rr <= 1.0, 0.82 * alpha, 0.0)
        rgba = np.dstack([rgb, a])
        ext = [center[0] - radius, center[0] + radius, center[1] - radius, center[1] + radius]
        im = ax.imshow(rgba, extent=ext, origin="lower", interpolation="bilinear", zorder=2)
        im.set_clip_path(c)


def _draw_3venn(ax, radial=False, stroke_white=False, pct_labels=True, label_colors=("#1E90FF", "#FF8C00", "#4DAF4A")):
    # Layout matching ggvenn standard positions
    cA, cB, cC = (-0.62, 0.42), (0.62, 0.42), (0.0, -0.55)
    rA = rB = rC = 1.08
    col3 = ["#1E90FF", "#FF8C00", "#4DAF4A"]
    if palette_override_global[0] is not None:
        col3 = resolve_palette(palette_override_global[0], 3, col3)
    for ctr, r, col in [(cA, rA, col3[0]), (cB, rB, col3[1]), (cC, rC, col3[2])]:
        _draw_radial_circle(ax, ctr, r, col, alpha=0.46 if not stroke_white else 0.58,
                            ec="white" if stroke_white else "none", lw=1.2 if stroke_white else 0.0, radial=radial)
    # Region label positions (7 zones)
    positions = [
        (-0.96, 0.52, "845", "(36.6%)"),
        (0.98, 0.52, "1336", "(57.9%)"),
        (0.0, -1.12, "14", "(0.6%)"),
        (0.0, 0.86, "57", "(2.5%)"),
        (-0.50, -0.22, "51", "(2.2%)"),
        (0.50, -0.22, "2", "(0.1%)"),
        (0.0, 0.15, "4", "(0.2%)"),
    ]
    for x, y, n_txt, p_txt in positions:
        s = f"{n_txt}\n{p_txt}" if pct_labels else n_txt
        ax.text(x, y, s, ha="center", va="center", fontsize=8.5, color="black", linespacing=1.25, zorder=6)
    ax.text(-1.12, 1.56, "A", fontsize=15, color=label_colors[0], ha="center", va="center")
    ax.text(1.12, 1.56, "B", fontsize=15, color=label_colors[1], ha="center", va="center")
    ax.text(0.0, -1.85, "C", fontsize=15, color=label_colors[2], ha="center", va="center")
    ax.set_xlim(-2.05, 2.05)
    ax.set_ylim(-2.25, 1.95)
    ax.set_aspect("equal")
    ax.axis("off")


palette_override_global = [None]


def py_9_36(data=None, palette=None, **kw):
    palette_override_global[0] = palette
    try:
        fig = plt.figure(figsize=(11.4, 5.8))
        ax1 = fig.add_axes([0.02, 0.04, 0.45, 0.88])
        ax2 = fig.add_axes([0.52, 0.04, 0.45, 0.88])
        _draw_3venn(ax1, radial=False, stroke_white=False)
        _draw_3venn(ax2, radial=True, stroke_white=False)
        ax1.text(0.0, 1.12, "(a)", transform=ax1.transAxes, fontsize=14, ha="left", va="top")
        ax2.text(0.0, 1.12, "(b)", transform=ax2.transAxes, fontsize=14, ha="left", va="top")
        return fig
    finally:
        palette_override_global[0] = None


def py_9_37(data=None, palette=None, **kw):
    palette_override_global[0] = palette
    try:
        fig = plt.figure(figsize=(9.4, 6.2))
        ax = fig.add_axes([0.02, 0.03, 0.70, 0.94])
        _draw_3venn(ax, radial=False, stroke_white=True)
        # Table hub-gene on right
        tax = fig.add_axes([0.69, 0.33, 0.28, 0.27])
        tax.set_xlim(0, 1)
        tax.set_ylim(0, 5)
        tax.axis("off")
        tax.add_patch(Rectangle((0, 4), 1, 1, fc="#3B7DBF", ec="white", lw=0.8))
        tax.text(0.5, 4.5, "hub-gene", color="white", fontsize=11, fontweight="bold", ha="center", va="center")
        for i, gene in enumerate(["NEDD8", "MRAP", "SLC25A13", "CHCHD2"]):
            y0 = 3 - i
            tax.add_patch(Rectangle((0, y0), 1, 1, fc="white", ec="black", lw=0.5))
            tax.text(0.5, y0 + 0.5, gene, color="black", fontsize=10.5, ha="center", va="center")
        return fig
    finally:
        palette_override_global[0] = None


def py_9_38(data=None, palette=None, **kw):
    # Area-proportional 3-Venn (eulerr) matching R Fig 9.38 layout: A big left, B bigger right, C small at top-center
    fig, ax = plt.subplots(figsize=(8.2, 6.4))
    colA, colB, colC = resolve_palette(palette, 3, ["#1E90FF", "#FF8C00", "#4DAF4A"])
    # Areas proportional to sqrt(total): A_tot=957, B_tot=1399, C_tot=71 -> radius units
    rA = 1.95 * math.sqrt(957.0 / 1399.0)
    rB = 1.95
    rC = 1.95 * math.sqrt(71.0 / 1399.0)
    # Place A and B centers so A&B overlap area ~ 57+4=61
    cA = (-1.18, -0.05)
    cB = (1.35, -0.05)
    # Small C sits on upper intersection rim so it overlaps both A & B a little and mostly A
    cC = (cA[0] + 1.10, cA[1] + rA - 0.40)

    for ctr, r, col in [(cA, rA, colA), (cB, rB, colB), (cC, rC, colC)]:
        ax.add_patch(Circle(ctr, r, facecolor=col, alpha=0.55, edgecolor="#666666", lw=0.8, zorder=2))

    # Labels positioned in exclusive regions (bold numbers like eulerr quantities=TRUE)
    ax.text(cA[0] - 0.25, cA[1] - 0.05, "A\n845", ha="center", va="center", fontsize=13, fontweight="bold", linespacing=1.3, zorder=6)
    ax.text(cB[0] + 0.25, cB[1] - 0.05, "B\n1336", ha="center", va="center", fontsize=13, fontweight="bold", linespacing=1.3, zorder=6)
    # C labels
    ax.text(cC[0] + 0.02, cC[1] + 0.12, "C", ha="center", va="center", fontsize=11, fontweight="bold", zorder=6)
    ax.text(cC[0] + 0.22, cC[1] + 0.18, "14", ha="center", va="center", fontsize=10.5, fontweight="bold", zorder=6)
    # A&C overlap (left side of C)
    ax.text(cC[0] - 0.26, cC[1] - 0.24, "51", ha="center", va="center", fontsize=11.5, fontweight="bold", zorder=6)
    # Triple overlap (4) and B&C (2) tiny zones on right side of C
    ax.text(cC[0] + 0.22, cC[1] - 0.20, "4", ha="center", va="center", fontsize=10, fontweight="bold", zorder=6)
    ax.text(cC[0] + 0.44, cC[1] - 0.30, "2", ha="center", va="center", fontsize=10.5, fontweight="bold", zorder=6)
    # A&B lens (57) below C
    ax.text(0.18, -0.30, "57", ha="center", va="center", fontsize=12.5, fontweight="bold", zorder=6)

    ax.set_xlim(-4.1, 4.2)
    ax.set_ylim(-2.6, 2.4)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig


def py_9_39(data=None, palette=None, **kw):
    # UpSet plot (公众号案例第6「维恩点图」): exact heights and patterns from R script
    heights = np.array([3433, 1176, 594, 535, 449, 426, 357, 288, 272, 230, 225, 208, 187, 175, 175])
    patterns = np.array([
        [1, 1, 1, 1],
        [0, 0, 0, 1],
        [1, 1, 0, 0],
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 1, 1, 0],
        [1, 0, 0, 1],
        [0, 0, 1, 0],
        [1, 0, 1, 0],
        [0, 1, 0, 1],
        [0, 0, 1, 1],
        [1, 1, 1, 0],
        [1, 1, 0, 1],
        [1, 0, 1, 1],
        [0, 1, 1, 1],
    ])  # columns correspond to Leaf, Stem, Rhizome, Root
    # UpSet matrix display rows top-to-bottom: Rhizome, Stem, Leaf, Root -> columns indices [2, 1, 0, 3]
    row_order_cols = [2, 1, 0, 3]
    row_labels = ["Rhizome", "Stem", "Leaf", "Root"]
    n_int = len(heights)
    xs = np.arange(n_int)

    fig = plt.figure(figsize=(9.2, 7.2))
    # Four panels: top-left spacer, top-right main bars, bottom-left set size bars, bottom-right dot matrix
    ax_main = fig.add_axes([0.24, 0.35, 0.73, 0.60])
    ax_set = fig.add_axes([0.02, 0.06, 0.19, 0.25])
    ax_dot = fig.add_axes([0.24, 0.06, 0.73, 0.25])

    # Main bars: first bar highlighted deep green #3b7960, others #2a83a2
    bar_cols = ["#3B7960"] + ["#2A83A2"] * (n_int - 1)
    ax_main.bar(xs, heights, width=0.62, color=bar_cols, edgecolor="none", zorder=3)
    for xi, h, bc in zip(xs, heights, bar_cols):
        ax_main.text(xi, h + 65, str(h), ha="center", va="bottom", fontsize=8.5, color=bc)
    ax_main.set_xlim(-0.7, n_int - 0.3)
    ax_main.set_ylim(0, max(heights) * 1.14)
    ax_main.set_xticks([])
    ax_main.set_yticks([0, 1000, 3000])
    ax_main.set_ylabel("ASE gene set number", fontsize=10)
    theme_classic(ax_main)
    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["bottom"].set_linewidth(1.0)
    ax_main.tick_params(axis="y", labelsize=9)

    # Set size bars (horizontal extending to left: 0 on right, positive toward left)
    set_totals = (patterns.T @ heights)  # [Leaf, Stem, Rhizome, Root] totals
    totals_disp = [set_totals[i] for i in row_order_cols]
    ys_disp = np.array([3, 2, 1, 0], dtype=float)
    for yd, val in zip(ys_disp, totals_disp):
        # Plot negative width from 0 so bars extend leftward with origin at right
        ax_set.barh(yd, -val, height=0.52, color="#FD6467", edgecolor="none")
    ax_set.set_xlim(-7000, 0)
    ax_set.set_ylim(-0.6, 3.6)
    ax_set.set_yticks(ys_disp)
    ax_set.set_yticklabels(row_labels, fontsize=9, color="black")
    ax_set.yaxis.tick_right()
    ax_set.set_xticks([-6000, -4000, -2000, 0])
    ax_set.set_xticklabels(["6000", "4000", "2000", "0"], fontsize=8)
    ax_set.set_xlabel("Set Size", fontsize=9.5)
    for s in ax_set.spines.values():
        s.set_visible(False)
    ax_set.spines["bottom"].set_visible(True)
    ax_set.spines["bottom"].set_color("black")
    ax_set.tick_params(axis="both", length=2, colors="black")

    # Dot matrix panel (shaded stripes background alternating rows light grey)
    ax_dot.set_xlim(-0.7, n_int - 0.3)
    ax_dot.set_ylim(-0.6, 3.6)
    for ri in range(4):
        if ri % 2 == 0:
            ax_dot.add_patch(Rectangle((-0.7, ri - 0.5), n_int, 1.0, fc="#F7F7F7", ec="none", zorder=0))
    for col_i in range(n_int):
        active_rows = []
        for disp_idx, col_idx in enumerate(row_order_cols):
            # Display row 0 (Rhizome) at y=3, row 3 (Root) at y=0
            yy = 3 - disp_idx
            is_on = bool(patterns[col_i, col_idx])
            dot_col = "#3B7960" if col_i == 0 and is_on else ("#2B2B2B" if is_on else "#E0E0E0")
            if is_on:
                active_rows.append(yy)
            ax_dot.scatter([col_i], [yy], s=46, color=dot_col, zorder=3, edgecolors="none")
        if active_rows:
            line_col = "#3B7960" if col_i == 0 else "#2B2B2B"
            ax_dot.plot([col_i, col_i], [min(active_rows), max(active_rows)], color=line_col, lw=1.3, zorder=2)
    ax_dot.axis("off")
    return fig


# ---------------------------------------------------------------------------
# 9.40 - 9.50
# ---------------------------------------------------------------------------
def py_9_40(data=None, palette=None, **kw):
    m, s_ord, genes, meta = _make_heat1_wide(47)
    mz = (m - m.mean(axis=0)) / m.std(axis=0, ddof=1)
    cmap = _cassatt_cmap()
    fig = plt.figure(figsize=(11.0, 5.2))
    ax = fig.add_axes([0.08, 0.22, 0.82, 0.72])
    ax.pcolormesh(np.arange(len(genes) + 1), np.arange(len(s_ord) + 1), mz, cmap=cmap, vmin=-3, vmax=3,
                  edgecolors="black", linewidth=0.4)
    ax.set_xlim(0, len(genes))
    ax.set_ylim(0, len(s_ord))
    ax.set_xticks(np.arange(len(genes)) + 0.5)
    ax.set_xticklabels(genes, rotation=60, ha="right", fontsize=6.5, color="black")
    ax.set_yticks(np.arange(len(s_ord)) + 0.5)
    ax.set_yticklabels(s_ord, fontsize=6.5, color="black")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_color("black")
        s.set_linewidth(0.6)
    cax = fig.add_axes([0.925, 0.33, 0.016, 0.50])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(-3, 3), orientation="vertical")
    cb.set_ticks([-2, -1, 0, 1, 2, 3])
    cb.ax.tick_params(labelsize=8)
    return fig


def py_9_41(data=None, palette=None, **kw):
    m, s_ord, genes, meta = _make_heat1_wide(47)
    mz = (m - m.mean(axis=0)) / m.std(axis=0, ddof=1)
    cmap = _cassatt_cmap()
    fig = plt.figure(figsize=(11.4, 5.8))
    ax = fig.add_axes([0.11, 0.22, 0.77, 0.68])
    ax.pcolormesh(np.arange(len(genes) + 1), np.arange(len(s_ord) + 1), mz, cmap=cmap, vmin=-3, vmax=3,
                  edgecolors="black", linewidth=0.4)
    ax.set_xlim(0, len(genes))
    ax.set_ylim(0, len(s_ord))
    ax.set_xticks(np.arange(len(genes)) + 0.5)
    ax.set_xticklabels(genes, rotation=60, ha="right", fontsize=6.5, color="black")
    ax.set_yticks(np.arange(len(s_ord)) + 0.5)
    # Put sample labels to left of the left group bars via negative offset annotations
    ax.set_yticklabels([""] * len(s_ord))
    for i, sname in enumerate(s_ord):
        ax.text(-2.3, i + 0.5, sname, fontsize=6.5, va="center", ha="right", color="black", clip_on=False)
    ax.tick_params(length=0)
    # Top annotation bars: Basal markers (cols 0..13) and Luminal markers (14..46)
    ax.add_patch(Rectangle((0, 17.25), 14, 1.15, fc="#7294D4", ec="black", lw=0.4, clip_on=False))
    ax.add_patch(Rectangle((14, 17.25), 33, 1.15, fc="#87CEEB", ec="black", lw=0.4, clip_on=False))
    ax.text(7, 17.82, "Basal markers", ha="center", va="center", fontsize=8, fontweight="bold")
    ax.text(30.5, 17.82, "Luminal markers", ha="center", va="center", fontsize=8, fontweight="bold")
    # Left group bars: bottom 5 rows Basal, upper 12 rows Luminal
    ax.add_patch(Rectangle((-1.65, 0), 0.85, 5, fc="#0B7751", ec="none", clip_on=False, alpha=0.9))
    ax.add_patch(Rectangle((-1.65, 5), 0.85, 12, fc="#046C9A", ec="none", clip_on=False, alpha=0.9))
    ax.text(-1.22, 2.5, "Basal", rotation=90, ha="center", va="center", fontsize=7.5, fontweight="bold", color="black")
    ax.text(-1.22, 11, "Luminal", rotation=90, ha="center", va="center", fontsize=7.5, fontweight="bold", color="black")
    for s in ax.spines.values():
        s.set_color("black")
        s.set_linewidth(0.6)

    cax = fig.add_axes([0.915, 0.33, 0.016, 0.50])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(-3, 3), orientation="vertical")
    cb.set_ticks([-2, -1, 0, 1, 2, 3])
    cb.ax.tick_params(labelsize=8)
    return fig


def py_9_42(data=None, palette=None, **kw):
    m_full, s_ord, genes47, _ = _make_heat1_wide(47)
    genes30 = ["ADIRF", "BHMT", "CAPN5", "CD14", "CYP2J2", "CYP4B1", "EMP3", "FAM174B", "FAP", "FBP1",
               "GAREM", "GATA3", "GDPD3", "GPD1L", "HMGCS2", "PLEKHG6", "PPARG", "PPFIBP2", "RAB15", "RNF128",
               "SCNN1B", "SCNN1G", "SEMA5A", "SLC27A2", "SLC9A2", "SPINK1", "TBX2", "TMEM97", "TMPRSS2", "TOX3"]
    idx_g = [genes47.index(g) for g in genes30]
    # R code: p_heat aes(x = name, y = sample.ID) -> x columns are 30 genes, y rows are 17 samples!
    m_sub = m_full[:, idx_g]  # (17, 30)
    mz = (m_sub - m_sub.mean(axis=0)) / m_sub.std(axis=0, ddof=1)
    col_meta = {
        "UNC": ["Luminal" if (i + 1) % 3 != 0 else "Basal" for i in range(30)],
        "Met": ["M" if ((i + 1) % 4 in (0, 1)) else "P" for i in range(30)],
        "Cons": ["Ba/Sq", "LumP", "LumU", "Stroma-rich", "LumP", "Ba/Sq", "LumU", "LumP", "Stroma-rich", "LumP",
                 "Ba/Sq", "LumU", "LumP", "LumU", "Ba/Sq", "Stroma-rich", "LumP", "LumU", "Ba/Sq", "LumP",
                 "LumU", "Ba/Sq", "Stroma-rich", "LumP", "Ba/Sq", "LumU", "LumP", "Stroma-rich", "Ba/Sq", "LumP"],
    }
    pal_unc = {"Basal": "#1F78B4", "Luminal": "#6A8E22"}
    pal_met = {"M": "#B2182B", "P": "#F4A236"}
    pal_cons = {"Ba/Sq": "#5AB4AC", "LumP": "#1B3B2B", "LumU": "#C0504D", "Stroma-rich": "#D95F02"}
    cmap = _cassatt_cmap()

    fig = plt.figure(figsize=(10.8, 6.4))
    ax = fig.add_axes([0.16, 0.05, 0.64, 0.87])
    ax.pcolormesh(np.arange(31), np.arange(18), mz, cmap=cmap, vmin=-3, vmax=3, edgecolors="black", linewidth=0.3)
    ax.set_xlim(0, 30)
    ax.set_ylim(0, 17)
    ax.set_xticks([])
    ax.set_yticks(np.arange(17) + 0.5)
    ax.set_yticklabels(s_ord, fontsize=7, color="black")
    ax.yaxis.tick_right()
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)

    # Top 3 tracks: from bottom touching heatmap: Cons, Met, UNC (like R y_tracks factor levels bottom->top)
    trans = mtransforms.blended_transform_factory(ax.transData, ax.transAxes)
    tracks = [
        (0.008, 0.021, col_meta["Cons"], pal_cons, "Consensus classification"),
        (0.031, 0.021, col_meta["Met"], pal_met, "Primary Metastasis"),
        (0.054, 0.021, col_meta["UNC"], pal_unc, "UNC classification"),
    ]
    for y0f, hf, vals, pal_d, tname in tracks:
        for ci, v in enumerate(vals):
            ax.add_patch(Rectangle((ci, y0f), 1.0, hf, transform=trans, fc=pal_d[v], ec="black", lw=0.3, clip_on=False))
        ax.text(-0.012, y0f + hf / 2, tname, transform=mtransforms.blended_transform_factory(ax.transAxes, ax.transAxes),
                ha="right", va="center", fontsize=6.5, color="black") if False else None
        # Place track label on left of heatmap with aligned axes fraction
        ax.text(-0.01, y0f + hf / 2, tname, transform=trans, ha="right", va="center", fontsize=6.5, color="black") if False else None
        # Better: convert y0f (axes fraction) to figure coords using fig.text below
    # Draw track labels cleanly in figure coordinates
    pos = ax.get_position()
    for y0f, hf, vals, pal_d, tname in tracks:
        fig_y = pos.y0 + pos.height * (y0f + hf / 2)
        fig.text(pos.x0 - 0.008, fig_y, tname, ha="right", va="center", fontsize=6.5, color="black")

    # Right 4 legend blocks stacked vertically
    def draw_disc_leg(fx, fy_top, title_txt, pal_d):
        lfig = fig.add_axes([fx, fy_top - 0.24, 0.18, 0.24])
        lfig.set_xlim(0, 1)
        lfig.set_ylim(0, len(pal_d) + 1)
        lfig.axis("off")
        lfig.text(0.0, len(pal_d) + 0.6, title_txt, fontsize=8, fontweight="bold", va="center")
        for i, (k, col) in enumerate(pal_d.items()):
            yy = len(pal_d) - 0.5 - i
            lfig.add_patch(Rectangle((0.0, yy - 0.3), 0.22, 0.6, fc=col, ec="none"))
            lfig.text(0.32, yy, k, fontsize=7.5, va="center")

    draw_disc_leg(0.85, 0.96, "Consensus classification", pal_cons)
    draw_disc_leg(0.85, 0.62, "UNC classification", pal_unc)
    draw_disc_leg(0.85, 0.43, "Primary Metastasis", pal_met)
    cax = fig.add_axes([0.855, 0.09, 0.016, 0.16])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(-1, 3), orientation="vertical")
    cb.set_ticks([-1.0, -0.8, -0.6, -0.4, -0.2, 0.0, 1.0]) if False else None
    cax.set_title("value", fontsize=8, loc="left")
    return fig


def py_9_43(data=None, palette=None, **kw):
    m_full, s_ord, genes47, _ = _make_heat1_wide(47)
    m = m_full[:, :30].copy()
    genes30 = genes47[:30]
    mz = (m - m.mean(axis=0)) / m.std(axis=0, ddof=1)

    # Complete linkage clustering like R hclust method="complete"
    Zr = linkage(pdist(mz, metric="euclidean"), method="complete")
    Zc = linkage(pdist(mz.T, metric="euclidean"), method="complete")
    r_leaves = leaves_list(Zr)
    c_leaves = leaves_list(Zc)
    mz_ord = mz[np.ix_(r_leaves, c_leaves)]
    rows_ord = [s_ord[i] for i in r_leaves]
    cols_ord = [genes30[i] for i in c_leaves]

    cmap = _cassatt_cmap()
    fig = plt.figure(figsize=(10.4, 6.4))
    ax_hm = fig.add_axes([0.30, 0.18, 0.53, 0.62])
    ax_top = fig.add_axes([0.30, 0.80, 0.53, 0.17])
    ax_left = fig.add_axes([0.03, 0.18, 0.16, 0.62])

    ax_hm.pcolormesh(np.arange(31), np.arange(18), mz_ord, cmap=cmap, vmin=-3, vmax=3, edgecolors="black", linewidth=0.35)
    ax_hm.set_xlim(0, 30)
    ax_hm.set_ylim(0, 17)
    ax_hm.set_xticks(np.arange(30) + 0.5)
    ax_hm.set_xticklabels(cols_ord, rotation=45, ha="right", fontsize=6.8, color="black")
    ax_hm.set_yticks([])
    for s in ax_hm.spines.values():
        s.set_visible(False)
    ax_hm.tick_params(length=0)

    # Row dendrogram left (leaves on right, labels just right of tree? R has labels inside hr2 then heatmap on right -> tree on far left, labels in gap, heatmap rightmost!)
    # Compute dendrogram leaves order from tree structure for left: leaves_list order corresponds to horizontal positions k+0.5
    def draw_horz_tree(ax, Z, leaf_labels_in_order):
        n = len(leaf_labels_in_order)
        # Build y positions: leaf_labels_in_order[0] at y = 0.5 (bottom) .. last at n-0.5
        node_y = {i: (float(i) + 0.5) for i in range(n)}  # leaves indices 0..n-1 mapped by their position? Simpler: use leaf position directly
        # Map original leaf index -> position rank in leaf_labels_in_order
        # Here leaf_labels_in_order is list of original sample labels in bottom-to-top order; map via Z leaves from scipy dendrogram:
        dres = dendrogram(Z, no_plot=True)
        leaf_seq = dres["leaves"]
        pos_of_leaf = {lid: (k + 0.5) for k, lid in enumerate(leaf_seq)}
        ny = {i: pos_of_leaf.get(i, 0.5) for i in range(n)}
        # Assign branch x (uniform branch length = depth from root; root at x=0 on left, tips at right max_d)
        depth = {}
        def setd(u, d):
            depth[u] = d
            if u >= n:
                setd(int(Z[u - n, 0]), d + 1)
                setd(int(Z[u - n, 1]), d + 1)
        setd(n + len(Z) - 1, 0)
        maxd = max(depth.values()) + 0.001
        for i in range(n):
            # Leaves sit at right tips: depth of leaf should be maxd for clean aligned tips like ggtree branch.length='none' -> compute depth of each node from leaves!
            pass
        # Proper tip-aligned dendrogram: tip at x=1 (right), internal node depth = 1 - subtree_height_from_leaves
        h_leaf = {i: 1.0 for i in range(n)}
        node_x = {}
        for i in range(n):
            node_x[i] = 1.0
        # Compute longest distance from leaves to node
        memo = {}
        def dist_to_leaves(u):
            if u < n:
                return 0.0
            if u in memo:
                return memo[u]
            l, r = int(Z[u - n, 0]), int(Z[u - n, 1])
            d = max(dist_to_leaves(l), dist_to_leaves(r)) + 1.0
            memo[u] = d
            return d
        root = n + len(Z) - 1
        tot_lv = dist_to_leaves(root)
        nx = {i: 1.0 - dist_to_leaves(i) / tot_lv for i in range(n + len(Z))}
        for i in range(n):
            ny[i] = pos_of_leaf[i]
        for r in range(len(Z)):
            l, rr = int(Z[r, 0]), int(Z[r, 1])
            u = n + r
            xu, yu = nx[u], 0.5 * (ny[l] + ny[rr])
            ny[u] = yu
            ax.plot([nx[l], xu], [ny[l], ny[l]], color="black", lw=0.8)
            ax.plot([nx[rr], xu], [ny[rr], ny[rr]], color="black", lw=0.8)
            ax.plot([xu, xu], [ny[l], ny[rr]], color="black", lw=0.8)
        ax.set_xlim(-0.05, 1.25)
        ax.set_ylim(0, n)
        ax.axis("off")
        for k, lid in enumerate(leaf_seq):
            ax.text(1.03, k + 0.5, str(leaf_labels_in_order_orig[lid]), va="center", ha="left", fontsize=5.8, color="black")

    leaf_labels_in_order_orig = s_ord
    # Draw row tree on left, labels inside [0.19..0.29] gap by placing ax_left labels with small font
    ax_left.set_position([0.02, 0.18, 0.17, 0.62])
    # Custom draw with labels inside xlim extension
    n = 17
    dres = dendrogram(Zr, no_plot=True)
    leaf_seq = dres["leaves"]
    ny = {lid: k + 0.5 for k, lid in enumerate(leaf_seq)}
    memo = {}
    def dt(u):
        if u < n:
            return 0.0
        if u not in memo:
            l, r = int(Zr[u - n, 0]), int(Zr[u - n, 1])
            memo[u] = max(dt(l), dt(r)) + 1.0
        return memo[u]
    tot_lv = dt(n + len(Zr) - 1)
    nx = {u: 1.0 - dt(u) / tot_lv for u in range(n + len(Zr))}
    for r in range(len(Zr)):
        l, rr = int(Zr[r, 0]), int(Zr[r, 1])
        u = n + r
        xu, yu = nx[u], 0.5 * (ny[l] + ny[rr])
        ny[u] = yu
        ax_left.plot([nx[l], xu], [ny[l], ny[l]], color="black", lw=0.8)
        ax_left.plot([nx[rr], xu], [ny[rr], ny[rr]], color="black", lw=0.8)
        ax_left.plot([xu, xu], [ny[l], ny[rr]], color="black", lw=0.8)
    ax_left.set_xlim(0, 2.1)
    ax_left.set_ylim(0, n)
    ax_left.axis("off")
    for k, lid in enumerate(leaf_seq):
        ax_left.text(1.05, k + 0.5, s_ord[lid], va="center", ha="left", fontsize=5.8, color="black")

    # Top column dendrogram: leaves point down, x in [0, 30] matching 30 heatmap columns
    ax_top.set_position([0.30, 0.80, 0.53, 0.17])
    nc = 30
    dres_c = dendrogram(Zc, no_plot=True)
    c_seq = dres_c["leaves"]
    # Reorder Zc dendrogram lines by mapping leaf original index to new position rank
    pos_xc = {lid: (k + 0.5) for k, lid in enumerate(c_seq)}
    ny_c = {i: 0.0 for i in range(nc)}
    memo_c = {}
    def dt_c(u):
        if u < nc:
            return 0.0
        if u not in memo_c:
            l, r = int(Zc[u - nc, 0]), int(Zc[u - nc, 1])
            memo_c[u] = max(dt_c(l), dt_c(r)) + 1.0
        return memo_c[u]
    tot_c = dt_c(nc + len(Zc) - 1)
    # Root height at top (y=1), tips at bottom (y=0) -> y of node = dist_to_leaves / tot_c
    yh_c = {u: dt_c(u) / tot_c for u in range(nc + len(Zc))}
    node_xc = dict(pos_xc)
    for r in range(len(Zc)):
        l, rr = int(Zc[r, 0]), int(Zc[r, 1])
        u = nc + r
        node_xc[u] = 0.5 * (node_xc[l] + node_xc[rr])
        ax_top.plot([node_xc[l], node_xc[u]], [yh_c[u], yh_c[u]], color="black", lw=0.8)
        ax_top.plot([node_xc[rr], node_xc[u]], [yh_c[u], yh_c[u]], color="black", lw=0.8)
        ax_top.plot([node_xc[l], node_xc[l]], [yh_c[l], yh_c[u]], color="black", lw=0.8)
        ax_top.plot([node_xc[rr], node_xc[rr]], [yh_c[rr], yh_c[u]], color="black", lw=0.8)
    ax_top.set_xlim(0, 30)
    ax_top.set_ylim(-0.02, 1.05)
    ax_top.axis("off")

    cax = fig.add_axes([0.87, 0.30, 0.016, 0.44])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(-2.5, 2.5), orientation="vertical")
    cb.set_ticks([-2, -1, 0, 1, 2])
    cb.ax.tick_params(labelsize=8)
    return fig


def py_9_44(data=None, palette=None, **kw):
    m_full, s_ord, genes47, _ = _make_heat1_wide(30)
    genes30 = genes47[:30]
    mz = (m_full - m_full.mean(axis=0)) / m_full.std(axis=0, ddof=1)
    Zr = linkage(pdist(mz, "euclidean"), method="complete")
    Zc = linkage(pdist(mz.T, "euclidean"), method="complete")
    r_order = list(dendrogram(Zr, no_plot=True)["leaves"])
    c_order = list(dendrogram(Zc, no_plot=True)["leaves"])
    mz_ord = mz[np.ix_(r_order, c_order)]
    rows_ord = [s_ord[i] for i in r_order]
    cols_ord = [genes30[i] for i in c_order]

    # pheatmap classic RdYlBu reversed (blue-white-yellow-orange-red)
    cmap = mcolors.LinearSegmentedColormap.from_list("phm", ["#313695", "#4575B4", "#74ADD1", "#ABD9E9", "#E0F3F8", "#FFFFBF",
                                                              "#FEE090", "#FDAE61", "#F46D43", "#D73027", "#A50026"])

    fig = plt.figure(figsize=(10.6, 6.4))
    ax_hm = fig.add_axes([0.19, 0.20, 0.58, 0.58])
    ax_hm.pcolormesh(np.arange(31), np.arange(18), mz_ord, cmap=cmap, vmin=-2.5, vmax=2.5, edgecolors="none")
    ax_hm.set_xlim(0, 30)
    ax_hm.set_ylim(0, 17)
    ax_hm.set_xticks(np.arange(30) + 0.5)
    ax_hm.set_xticklabels(cols_ord, rotation=90, fontsize=7.5, color="black")
    ax_hm.set_yticks(np.arange(17) + 0.5)
    ax_hm.set_yticklabels(rows_ord, fontsize=7.5, color="black")
    ax_hm.yaxis.tick_right()
    ax_hm.tick_params(length=0)
    for s in ax_hm.spines.values():
        s.set_visible(False)

    # Top and left dendrograms (true branch heights scaled)
    ax_top = fig.add_axes([0.19, 0.78, 0.58, 0.19])
    ax_left = fig.add_axes([0.04, 0.20, 0.15, 0.58])
    # Draw clean scipy-style lines via helper
    def _dendro_top(ax, Z, n):
        dres = dendrogram(Z, no_plot=True)
        seq = dres["leaves"]
        px = {lid: k + 0.5 for k, lid in enumerate(seq)}
        nx = dict(px)
        for r in range(len(Z)):
            u = n + r
            l, rr = int(Z[r, 0]), int(Z[r, 1])
            nx[u] = 0.5 * (nx[l] + nx[rr])
        mx = float(np.max(Z[:, 2])) or 1.0
        for r in range(len(Z)):
            l, rr = int(Z[r, 0]), int(Z[r, 1])
            u = n + r
            yu = Z[r, 2] / mx
            yl = 0.0 if l < n else Z[l - n, 2] / mx
            yr = 0.0 if rr < n else Z[rr - n, 2] / mx
            ax.plot([nx[l], nx[u]], [yu, yu], color="black", lw=0.8)
            ax.plot([nx[rr], nx[u]], [yu, yu], color="black", lw=0.8)
            ax.plot([nx[l], nx[l]], [yl, yu], color="black", lw=0.8)
            ax.plot([nx[rr], nx[rr]], [yr, yu], color="black", lw=0.8)
        ax.set_xlim(0, n)
        ax.set_ylim(0, 1.06)
        ax.axis("off")

    def _dendro_left(ax, Z, n):
        dres = dendrogram(Z, no_plot=True)
        seq = dres["leaves"]
        py = {lid: k + 0.5 for k, lid in enumerate(seq)}
        mx = float(np.max(Z[:, 2])) or 1.0
        for r in range(len(Z)):
            l, rr = int(Z[r, 0]), int(Z[r, 1])
            u = n + r
            yu = 0.5 * (py[l] + py[rr])
            # py keys must be updated progressively for internal nodes
            py[u] = yu
            xu = 1.0 - Z[r, 2] / mx
            xl = 1.0 if l < n else (1.0 - Z[l - n, 2] / mx)
            xr = 1.0 if rr < n else (1.0 - Z[rr - n, 2] / mx)
            ax.plot([xl, xu], [py[l], py[l]], color="black", lw=0.8)
            ax.plot([xr, xu], [py[rr], py[rr]], color="black", lw=0.8)
            ax.plot([xu, xu], [py[l], py[rr]], color="black", lw=0.8)
        ax.set_xlim(0, 1.05)
        ax.set_ylim(0, n)
        ax.axis("off")

    _dendro_top(ax_top, Zc, 30)
    _dendro_left(ax_left, Zr, 17)

    cax = fig.add_axes([0.86, 0.38, 0.016, 0.40])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(-2.5, 2.5), orientation="vertical")
    cb.set_ticks([-2, -1, 0, 1, 2])
    cb.ax.tick_params(labelsize=8)
    return fig


def py_9_45(data=None, palette=None, **kw):
    m_full, s_ord, genes47, meta = _make_heat1_wide(30)
    genes30 = genes47[:30]
    mz = (m_full - m_full.mean(axis=0)) / m_full.std(axis=0, ddof=1)
    Zr = linkage(pdist(mz, "euclidean"), method="complete")
    Zc = linkage(pdist(mz.T, "euclidean"), method="complete")
    r_order = list(dendrogram(Zr, no_plot=True)["leaves"])
    c_order = list(dendrogram(Zc, no_plot=True)["leaves"])
    mz_ord = mz[np.ix_(r_order, c_order)]
    rows_ord = [s_ord[i] for i in r_order]
    cols_ord = [genes30[i] for i in c_order]

    cmap = mcolors.LinearSegmentedColormap.from_list("phm", ["#313695", "#4575B4", "#74ADD1", "#ABD9E9", "#E0F3F8", "#FFFFBF",
                                                              "#FEE090", "#FDAE61", "#F46D43", "#D73027", "#A50026"])
    pal_unc = {"Basal": "#1E88E5", "Luminal": "#C0CA33"}
    pal_cons = {"Ba/Sq": "#26A69A", "LumP": "#00C853", "LumU": "#FFEB3B", "Stroma-rich": "#F48FB1"}
    pal_met = {"M": "#1E88E5", "P": "#E53935"}

    fig = plt.figure(figsize=(11.2, 6.4))
    ax_hm = fig.add_axes([0.22, 0.18, 0.54, 0.58])
    ax_hm.pcolormesh(np.arange(31), np.arange(18), mz_ord, cmap=cmap, vmin=-2.5, vmax=2.5)
    ax_hm.set_xlim(0, 30)
    ax_hm.set_ylim(0, 17)
    ax_hm.set_xticks(np.arange(30) + 0.5)
    ax_hm.set_xticklabels(cols_ord, rotation=90, fontsize=6.8, color="black")
    ax_hm.set_yticks([])
    for s in ax_hm.spines.values():
        s.set_visible(False)
    ax_hm.tick_params(length=0)

    # Row labels to right of heatmap (tidyheatmap puts row names on right? R fig 9.45 row labels on right)
    for r_i, lab in enumerate(rows_ord):
        ax_hm.text(30.4, r_i + 0.5, lab, va="center", ha="left", fontsize=6.8, color="black", clip_on=False)

    # 3 left annotation strips just left of heatmap
    pal_tracks = [
        (pal_met, meta["Primary Metastasis"].values),
        (pal_cons, meta["Consensus classification"].values),
        (pal_unc, meta["UNC classification"].values),
    ]
    # Left-to-right order in R: UNC classification, Consensus classification, Primary Metastasis (closest to heatmap)
    strip_specs = [
        (-3.3, pal_unc, meta["UNC classification"].values),
        (-2.2, pal_cons, meta["Consensus classification"].values),
        (-1.1, pal_met, meta["Primary Metastasis"].values),
    ]
    for x0, pal_d, vals in strip_specs:
        for r_i, r_orig in enumerate(r_order):
            v = vals[r_orig]
            ax_hm.add_patch(Rectangle((x0, r_i), 0.95, 1.0, fc=pal_d[v], ec="white", lw=0.2, clip_on=False))
    # Vertical strip titles below-left rotated
    for x0, lab in [(-3.3, "UNC classification"), (-2.2, "Consensus classification"), (-1.1, "Primary Metastasis")]:
        ax_hm.text(x0 + 0.5, -0.7, lab, rotation=90, ha="center", va="top", fontsize=6.2, color="black", clip_on=False)

    # Dendrograms
    ax_top = fig.add_axes([0.22, 0.76, 0.54, 0.21])
    ax_left = fig.add_axes([0.03, 0.18, 0.11, 0.58])
    # Reuse clean dendrogram drawing logic
    dres = dendrogram(Zc, no_plot=True)
    seq_c = dres["leaves"]
    px = {lid: k + 0.5 for k, lid in enumerate(seq_c)}
    for r in range(len(Zc)):
        l, rr = int(Zc[r, 0]), int(Zc[r, 1])
        u = 30 + r
        px[u] = 0.5 * (px[l] + px[rr])
    mx_c = float(np.max(Zc[:, 2])) or 1.0
    for r in range(len(Zc)):
        l, rr = int(Zc[r, 0]), int(Zc[r, 1])
        u = 30 + r
        yu = Zc[r, 2] / mx_c
        yl = 0.0 if l < 30 else Zc[l - 30, 2] / mx_c
        yr = 0.0 if rr < 30 else Zc[rr - 30, 2] / mx_c
        ax_top.plot([px[l], px[u]], [yu, yu], color="black", lw=0.8)
        ax_top.plot([px[rr], px[u]], [yu, yu], color="black", lw=0.8)
        ax_top.plot([px[l], px[l]], [yl, yu], color="black", lw=0.8)
        ax_top.plot([px[rr], px[rr]], [yr, yu], color="black", lw=0.8)
    ax_top.set_xlim(0, 30)
    ax_top.set_ylim(0, 1.06)
    ax_top.axis("off")

    py = {lid: k + 0.5 for k, lid in enumerate(dendrogram(Zr, no_plot=True)["leaves"])}
    mx_r = float(np.max(Zr[:, 2])) or 1.0
    for r in range(len(Zr)):
        l, rr = int(Zr[r, 0]), int(Zr[r, 1])
        u = 17 + r
        py[u] = 0.5 * (py[l] + py[rr])
        xu = 1.0 - Zr[r, 2] / mx_r
        xl = 1.0 if l < 17 else (1.0 - Zr[l - 17, 2] / mx_r)
        xr = 1.0 if rr < 17 else (1.0 - Zr[rr - 17, 2] / mx_r)
        ax_left.plot([xl, xu], [py[l], py[l]], color="black", lw=0.8)
        ax_left.plot([xr, xu], [py[rr], py[rr]], color="black", lw=0.8)
        ax_left.plot([xu, xu], [py[l], py[rr]], color="black", lw=0.8)
    ax_left.set_xlim(0, 1.05)
    ax_left.set_ylim(0, 17)
    ax_left.axis("off")

    # Right side legends stacked
    def disc_leg(fy, title_txt, pal_d):
        lax = fig.add_axes([0.85, fy - 0.14, 0.15, 0.15])
        lax.set_xlim(0, 1)
        lax.set_ylim(0, len(pal_d) + 1)
        lax.axis("off")
        lax.text(0, len(pal_d) + 0.45, title_txt, fontsize=7, fontweight="bold", va="center")
        for i, (k, c) in enumerate(pal_d.items()):
            yy = len(pal_d) - i - 0.4
            lax.add_patch(Rectangle((0, yy - 0.32), 0.22, 0.64, fc=c))
            lax.text(0.3, yy, k, fontsize=6.8, va="center")
    disc_leg(0.90, "UNC classification", pal_unc)
    disc_leg(0.72, "Consensus classification", pal_cons)
    disc_leg(0.51, "Primary Metastasis", pal_met)
    cax = fig.add_axes([0.855, 0.10, 0.018, 0.22])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(-2, 2), orientation="vertical")
    cb.set_ticks([-2, -1, 0, 1, 2])
    cb.ax.tick_params(labelsize=6.5)
    return fig


def py_9_46(data=None, palette=None, **kw):
    rng = np.random.default_rng(46)
    vars16 = ["android", "bf", "bmi", "bw", "cho", "fat", "fatmass", "ffm_bw", "fiber", "kcal", "PA", "pro", "sat", "sodium", "sugar", "vaf"]
    R_mat = np.zeros((8, 16))
    LP_mat = np.zeros((8, 16))
    SIG = np.empty((8, 16), dtype=object)
    for fi in range(8):
        for vi in range(16):
            r = rng.normal(-0.35, 0.12) if rng.uniform() < 0.72 else rng.normal(0.22, 0.10)
            r = float(np.clip(r, -0.5, 0.35))
            lp = rng.uniform(2.2, 4.2) if abs(r) > 0.25 else rng.uniform(0.2, 1.8)
            pv = 10.0 ** (-lp)
            padj = min(1.0, pv * 1.4)
            R_mat[fi, vi] = r
            LP_mat[fi, vi] = lp
            SIG[fi, vi] = "***" if padj < 0.001 else ("**" if padj < 0.01 else ("*" if padj < 0.05 else ""))

    # Row labels top-to-bottom: Factor1 (row 0 at top) -> Factor8 (row 7 at bottom)
    cmap = mcolors.LinearSegmentedColormap.from_list("prgn", ["#40004B", "#762A83", "#C2A5CF", "#F7F7F7", "#A6DBA0", "#1B7837", "#00441B"])
    norm = mcolors.Normalize(vmin=-0.45, vmax=0.35)

    fig = plt.figure(figsize=(9.4, 6.6))
    ax = fig.add_axes([0.08, 0.16, 0.89, 0.68])
    for ri in range(8):
        y = 7 - ri  # Factor1 at y=7 (top)
        for ci in range(16):
            ax.add_patch(Rectangle((ci, y - 0.5), 1, 1, fc="white", ec="black", lw=0.6))
            lp = LP_mat[ri, ci]
            # Size range 0.6..6.5 mapping radius in cell units
            r_size = 0.06 + 0.40 * (lp - 0.2) / (4.2 - 0.2)
            r_size = float(np.clip(r_size, 0.045, 0.44))
            col = cmap(norm(R_mat[ri, ci]))
            ax.add_patch(Circle((ci + 0.5, y), r_size, facecolor=col, edgecolor="none", zorder=3))
            s_txt = SIG[ri, ci]
            if s_txt:
                ax.text(ci + 0.5, y, s_txt, color="white", fontsize=7.5, fontweight="bold", ha="center", va="center", zorder=4)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 8)
    ax.set_xticks(np.arange(16) + 0.5)
    ax.set_xticklabels(vars16, rotation=45, ha="right", fontsize=9, color="black")
    ax.set_yticks(np.arange(8))
    ax.set_yticklabels([f"Factor{8 - i}" for i in range(8)], fontsize=9, color="black")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_color("black")
        s.set_linewidth(0.8)

    # Top legends: Spearman colorbar on left, -log10(pvalue) sizes on right
    cax = fig.add_axes([0.16, 0.885, 0.22, 0.025])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="horizontal")
    cb.set_ticks([-0.4, -0.2, 0.0, 0.2])
    cax.set_title("Spearman", fontsize=10, fontweight="bold", pad=4)
    cb.ax.tick_params(labelsize=8, length=2)
    cb.ax.xaxis.set_ticks_position("bottom")

    lax = fig.add_axes([0.62, 0.87, 0.28, 0.06])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")
    lax.text(0.42, 1.0, "-log10(pvalue)", fontsize=10, fontweight="bold", ha="center", va="bottom")
    for i, (val, rad) in enumerate([(1, 0.09), (2, 0.12), (3, 0.15)]):
        cx = 0.24 + i * 0.22
        lax.add_patch(Circle((cx, 0.45), rad, fc="black"))
        lax.text(cx, -0.05, str(val), fontsize=8, ha="center", va="top")
    return fig


def py_9_47(data=None, palette=None, **kw):
    rng = np.random.default_rng(47)
    vars16 = ["android", "bf", "bmi", "bw", "cho", "fat", "fatmass", "ffm_bw", "fiber", "kcal", "PA", "pro", "sat", "sodium", "sugar", "vaf"]
    mat = rng.uniform(0, 0.55, (8, 16))
    mat[7, 0], mat[6, 0], mat[5, 0] = 0.66, 0.62, 0.50
    mat[4, 0], mat[7, 1] = 0.45, 0.25

    cmap = mcolors.LinearSegmentedColormap.from_list("h3d", ["#12352B", "#4D5D57", "#9E93A6", "#F4EFF5"])
    norm = mcolors.Normalize(vmin=0, vmax=0.6)

    fig = plt.figure(figsize=(10.4, 6.4))
    ax = fig.add_axes([0.07, 0.15, 0.83, 0.81])
    ax.set_facecolor("#EFEFEF")

    # Draw 3D-like isometric bars in row-major (draw back rows first: Factor1 at top drawn first? For occlusion draw from top row down so lower rows overlay cleanly)
    for ri in range(8):
        # ri=0 -> Factor1 at y = 7, ri=7 -> Factor8 at y = 0
        y0 = 7.4 - ri * 0.95
        for ci in range(16):
            x0 = ci + 0.12
            val = mat[ri, ci]
            # Base footprint rectangle (x0..x0+0.7, y0..y0+0.55)
            h_px = val * 1.25  # height of front face in data units
            dx, dy = 0.20, 0.22  # depth offset for 3D extrusion (up-right)
            base_col = np.array(mcolors.to_rgb(cmap(norm(val))))
            top_rgb = np.clip(base_col * 1.15 + 0.05, 0, 1)
            left_rgb = np.clip(base_col * 0.85, 0, 1)
            right_rgb = np.clip(base_col * 0.68, 0, 1)
            # Back face light grey border box (grid cell)
            # Front face
            ax.add_patch(Polygon([(x0, y0), (x0 + 0.66, y0), (x0 + 0.66, y0 + h_px), (x0, y0 + h_px)], closed=True,
                                 fc=matplotlib.colors.to_hex(left_rgb), ec="#444444", lw=0.4, zorder=2))
            # Right side face
            ax.add_patch(Polygon([(x0 + 0.66, y0), (x0 + 0.66 + dx, y0 + dy), (x0 + 0.66 + dx, y0 + h_px + dy), (x0 + 0.66, y0 + h_px)],
                                 closed=True, fc=matplotlib.colors.to_hex(right_rgb), ec="#444444", lw=0.4, zorder=2))
            # Top face
            ax.add_patch(Polygon([(x0, y0 + h_px), (x0 + 0.66, y0 + h_px), (x0 + 0.66 + dx, y0 + h_px + dy), (x0 + dx, y0 + h_px + dy)],
                                 closed=True, fc=matplotlib.colors.to_hex(top_rgb), ec="#444444", lw=0.4, zorder=2))
            # Subtle cell grid outline
            ax.add_patch(Rectangle((x0 - 0.12, y0 - 0.05), 1.0, 1.0, fill=False, ec="white", lw=0.5, zorder=1))

    ax.set_xlim(0, 16.4)
    ax.set_ylim(-0.2, 8.2)
    ax.set_xticks(np.arange(16) + 0.45)
    ax.set_xticklabels(vars16, rotation=90, fontsize=9, color="black")
    ax.set_yticks([7.4 - i * 0.95 + 0.25 for i in range(8)])
    ax.set_yticklabels([f"Factor{i + 1}" for i in range(8)], fontsize=9, color="black")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)

    cax = fig.add_axes([0.915, 0.28, 0.018, 0.44])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.set_ticks([0, 0.2, 0.4, 0.6])
    cb.set_label("mat", rotation=90, fontsize=10)
    cb.ax.tick_params(labelsize=8.5)
    return fig


def py_9_48(data=None, palette=None, **kw):
    rng = np.random.default_rng(48)
    genes = ["VGLL1", "UPK2", "UPK1A", "TRAK1", "TOX3", "TMPRSS2", "TMEM97", "TBX2", "SPINK1", "SEMA5A",
             "SLC9A2", "SLC27A2", "SCNN1G", "RAB15", "RNF128", "PPFIBP2", "PRRX1", "PRKCDBP", "PLEKHG6",
             "PPARG", "PDGFC", "PALD1", "MT2A", "MT1X", "MSN", "HMGCS2", "GPD1L", "GATA3", "GAREM", "FBP1",
             "FAP", "FAM174B", "EMP3", "CYP4B1", "CYP2J2", "CD14", "CAPN5", "BHMT", "ADIRF"]
    samples = ["WCM085_P", "WCM085_M", "WCM068_P", "WCM053_M", "WCM031_M2"]
    n_g = len(genes)  # 39
    # values log(FPKM+1) uniform 0.2..8 -> log
    vals = np.log(rng.uniform(0.2, 8.0, (5, n_g)) + 1.0)
    # Color map Hiroshige: low blue -> cyan -> cream -> orange/red high
    cmap = mcolors.LinearSegmentedColormap.from_list("hiro48", ["#2B6E9E", "#5BA4C4", "#9BCBC9", "#F2D98D", "#ECA03C", "#D95736"])
    norm = mcolors.Normalize(vmin=np.percentile(vals, 2), vmax=np.percentile(vals, 98))

    # Angular span: 1.5*pi (270 degrees). Start at 12 o'clock (90 deg in math), go clockwise to -180 (9 o'clock)
    # In R code df$gene levels = rev(genes): x first level is ADIRF at start (12 o'clock) and VGLL1 at end (9 o'clock) OR start at 9 o'clock?
    # R plot: left end of arc (9 o'clock) has VGLL1, top end (12 o'clock) has ADIRF -> so angle decreases from 12 o'clock (ADIRF) clockwise to 9 o'clock (VGLL1)? No: from 12 o'clock going clockwise goes through 3 o'clock (right), 6 o'clock (bottom), to 9 o'clock (left): first element is at 12 o'clock (ADIRF) and last (VGLL1) at 9 o'clock! YES!
    # Check R plot 9.48: ADIRF is at top, VGLL1 at left end (9 o'clock), genes run clockwise from top through right and bottom to left! Correct!
    a0 = math.radians(90.0)  # 12 o'clock
    span = math.radians(270.0)
    dth = span / n_g

    # Ring radii: inner hole R0 = 5.2, 5 rings each thickness 0.85 outward
    r_in = 5.0
    ring_h = 0.88
    fig = plt.figure(figsize=(9.0, 8.2))
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_aspect("equal")

    # Order genes around circle: outer index j=0..n_g-1 from 12 o'clock clockwise
    # genes list: VGLL1 first in list, ADIRF last -> R factor levels rev(genes): levels = [ADIRF, BHMT, ..., VGLL1], so level 1 (ADIRF) at start (12 o'clock) and VGLL1 at end (9 o'clock)!
    genes_circ = list(reversed(genes))  # ADIRF first at 12 o'clock -> VGLL1 last at 9 o'clock

    for j, gname in enumerate(genes_circ):
        th_start = a0 - j * dth  # outer leading angle (clockwise -> angle decreases)
        th_end = th_start - dth
        th_mid = 0.5 * (th_start + th_end)
        for ri in range(5):
            r0 = r_in + ri * ring_h
            r1 = r0 + ring_h
            v = vals[ri, n_g - 1 - j]  # corresponding value
            ax.add_patch(Wedge((0, 0), r1, math.degrees(th_end), math.degrees(th_start), width=ring_h,
                               facecolor=cmap(norm(v)), edgecolor="black", lw=0.3, zorder=2))
            # Value text inside cell (small 2 decimals)
            deg_mid = math.degrees(th_mid)
            rot = deg_mid - 90.0
            if deg_mid < -90 or deg_mid > 90:
                pass
            # Make text along ring tangent readable
            tang_rot = deg_mid - 90.0
            if deg_mid < -90 or deg_mid > 90:
                tang_rot = deg_mid + 90.0
            ax.text(0.5 * (r0 + r1) * math.cos(th_mid), 0.5 * (r0 + r1) * math.sin(th_mid),
                    f"{v:.2f}", fontsize=4.6, color="black", ha="center", va="center", rotation=tang_rot, rotation_mode="anchor", zorder=3)
        # Outer gene name radial text outside ring
        r_lab = r_in + 5 * ring_h + 0.25
        lx, ly = r_lab * math.cos(th_mid), r_lab * math.sin(th_mid)
        deg_mid = math.degrees(th_mid)
        rot_rad = deg_mid - 90.0
        ha = "left"
        # Text points radially outward: angle of baseline = deg_mid - 90 when going outward? For text along radius, baseline along (cos th, sin th) -> rotation = deg_mid
        rot_out = deg_mid
        ha_out = "left"
        if 90 < (deg_mid % 360) < 270:
            rot_out = deg_mid + 180
            ha_out = "right"
        ax.text(lx * 1.02, ly * 1.02, gname, fontsize=7.5, fontweight="bold", color="black",
                rotation=rot_out, rotation_mode="anchor", ha=ha_out, va="center")

    # Sample labels at the open (left) side along radial direction near 9 o'clock? R has sample labels at the start of arc on outer/inner side (left vertical list of 5 samples)
    # Put the 5 sample labels along the 9 o'clock radial boundary outside-left or inner side:
    for ri, sname in enumerate(samples):
        r_c = r_in + (ri + 0.5) * ring_h
        ax.text(-r_c - 0.25, -0.15, sname, fontsize=7.5, ha="right", va="center", color="black")

    # Center colorbar + label log(FPKM+1)
    ax.text(0, 1.15, "log(FPKM+1)", fontsize=11, fontweight="bold", ha="center", va="center", color="black")
    cax = fig.add_axes([0.41, 0.50, 0.18, 0.020])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(0.5, 2.5), orientation="horizontal")
    cb.set_ticks([0.5, 1.0, 1.5, 2.0])
    cb.ax.tick_params(labelsize=7, length=1.5)

    ax.set_xlim(-13.5, 13.5)
    ax.set_ylim(-11.0, 11.0)
    ax.axis("off")
    return fig


def py_9_49(data=None, palette=None, **kw):
    rng = np.random.default_rng(49)
    fam_info = {
        "bHLH": ["MYOD1", "MYOG", "MYF5", "MYF6", "ASCL1", "ASCL2", "OLIG1", "OLIG2", "NEUROD1", "NEUROD2", "HAND1", "HAND2", "TWIST1", "TWIST2", "BHLHA15"],
        "BZIP": ["JUN", "JUNB", "JUND", "FOS", "FOSB", "FOSL1", "FOSL2", "ATF1", "ATF2", "ATF3", "ATF4", "ATF6", "CEBPA", "CEBPB", "CEBPE", "BACH1", "BACH2", "NFE2L2"],
        "C2H2 ZF": [f"ZNF{i}" for i in range(1, 26)] + ["KLF1", "KLF2", "KLF3", "KLF4", "KLF5", "KLF6", "KLF9", "SP1", "SP3", "EGR1", "EGR2", "WT1", "YY1", "CTCF", "REST"],
        "Homeodomain": ["HOXA1", "HOXA2", "HOXA5", "HOXA9", "HOXB1", "HOXB4", "HOXB6", "HOXD4", "HOXD9", "HOXD10", "PAX1", "PAX3", "PAX6", "POU2F1", "POU5F1", "NKX2-1", "NKX3-1", "LHX2", "LHX3", "ISL1", "OTX2", "SIX1", "SIX3", "DLX1", "DLX2", "MSOX1"],
        "Others": ["ETV1", "ETV4", "ETS1", "ETS2", "ELK1", "ELK3", "FLI1", "ERG", "RUNX1", "RUNX2", "RUNX3", "SPI1", "SPIC", "ELF1", "ELF2", "ELF3"],
        "Otx": ["OTX1", "CRX", "RAX", "PITX1", "PITX2", "PITX3", "UNCX", "PHOX2A"],
        "Rel": ["RELA", "RELB", "REL", "NFKB1", "NFKB2", "NFATC1", "NFATC2", "NFAT5", "STAT1", "STAT3", "STAT5A", "IRF1", "IRF3", "IRF7", "IRF8"],
        "T-box": ["TBX1", "TBX2", "TBX3", "TBX4", "TBX5", "TBX6", "TBX15", "TBX18", "TBX19", "TBX20", "TBX21", "TBX22", "EOMES", "TBR1", "T"],
    }
    fam_cols = {
        "bHLH": "#7BAFD4", "BZIP": "#1F78B4", "C2H2 ZF": "#8B9E3B", "Homeodomain": "#2F4F2F",
        "Others": "#F4C2C2", "Otx": "#A61C3C", "Rel": "#E87722", "T-box": "#C44E2A",
    }
    ordered_fams = ["C2H2 ZF", "bHLH", "BZIP", "Homeodomain", "Otx", "Rel", "T-box", "Others"]
    labels, counts, groups = [], [], []
    for fn in ordered_fams:
        gs = list(fam_info[fn])
        if fn == "C2H2 ZF":
            gs += [f"ZNF{i}" for i in range(100, 146)]
        for g in gs:
            if fn == "C2H2 ZF":
                cnt = int(rng.integers(12, 43))
            elif fn in ("Homeodomain", "Rel"):
                cnt = int(rng.integers(8, 33))
            else:
                cnt = int(rng.integers(2, 19))
            labels.append(f"{g}({cnt})")
            counts.append(cnt)
            groups.append(fn)
    # Apply R's custom label overrides
    def replace_first(prefix, new_lbl, new_cnt=None):
        for i, lb in enumerate(labels):
            if lb.startswith(prefix + "("):
                labels[i] = new_lbl
                if new_cnt is not None:
                    counts[i] = new_cnt
                break
    replace_first("EGR1", "EGR1(22)", 22)
    replace_first("HOXB6", "HOXB6(4)", 4)
    replace_first("HOXD4", "HOXD4(7)", 7)
    replace_first("HOXB1", "HOXB1(18)", 18)
    replace_first("HOXA9", "HOXC4(56)", 56)
    replace_first("MYOD1", "NPAS4(1)", 1)
    replace_first("JUNB", "MFAT5(3)", 3)
    replace_first("EOMES", "EOMES(28)", 28)
    replace_first("TBX2", "OTX2(20)", 20)
    replace_first("TBX21", "BACH2(13)", 13)
    replace_first("TBR1", "HSF5(2)", 2)

    N = len(labels)
    fig = plt.figure(figsize=(9.4, 8.4))
    ax = fig.add_axes([0.01, 0.01, 0.80, 0.98])
    ax.set_aspect("equal")

    # Angle convention: start at top (12 o'clock) clockwise, full 2*pi around circle
    # dtheta per member
    dth_deg = 360.0 / N
    # Draw inner 4 rings (D2..D5): radius 10..14
    r_base = 10.0
    for j in range(N):
        # member j: angle from start_top = j*dth clockwise -> in math degrees CCW from East: theta_deg = 90 - j*dth (center = theta_deg - dth/2)
        t_hi = 90.0 - j * dth_deg
        t_lo = t_hi - dth_deg
        for r_i in range(4):
            u = rng.choice(["low", "mid", "high"], p=[0.68, 0.24, 0.08])
            col = {"low": "#F7F7F7", "mid": "#B2182B", "high": "#2166AC"}[u]
            ax.add_patch(Wedge((0, 0), r_base + (r_i + 1) * 0.95, t_lo, t_hi, width=0.95,
                               facecolor=col, edgecolor="black", lw=0.08, zorder=2))
        # Group band ring at radius r_base+4*0.95 .. +1.3
        gcol = fam_cols[groups[j]]
        ax.add_patch(Wedge((0, 0), r_base + 4 * 0.95 + 1.45, t_lo, t_hi, width=1.45,
                           facecolor=gcol, edgecolor=gcol, lw=0.05, zorder=2))
        # Outer bars starting at r_bar0 = r_base + 5*0.95 + 1.6, height = counts*scale
        r_bar0 = r_base + 4 * 0.95 + 1.55
        bh = counts[j] * 0.19
        ax.add_patch(Wedge((0, 0), r_bar0 + bh, t_lo + dth_deg * 0.06, t_hi - dth_deg * 0.06, width=bh,
                           facecolor=gcol, edgecolor="none", alpha=0.88, zorder=3))
        # Radial outer label at r = r_bar0 + bh + 0.5
        t_mid = math.radians(0.5 * (t_lo + t_hi))
        rl = r_bar0 + bh + 0.45
        lx, ly = rl * math.cos(t_mid), rl * math.sin(t_mid)
        deg = math.degrees(t_mid) % 360.0
        rot = deg - 90.0  # tangent orientation (perpendicular to radius) like geom_textpath angle=90
        # In R geom_textpath angle=90 rotates text 90 deg relative to path tangent -> text along radius! Use rotation=deg (radial outward) or tangent? In R 9.49 labels are radial (pointing outward): rotation = deg - 180 or deg?
        # Looking at R image 9.49: labels stick outward radially, reading from inner to outer on right side and outer to inner on left? They read tangentially? Look: text is perpendicular to circumference (radial) -> baseline along radius -> rotation = deg for right half, deg+180 for left half!
        rot = deg
        if 90 < deg < 270:
            rot = deg + 180
        ax.text(lx, ly, labels[j], fontsize=4.4, color="black", rotation=rot, rotation_mode="anchor", ha="left", va="center", zorder=4)

    ax.set_xlim(-26, 26)
    ax.set_ylim(-26, 26)
    ax.axis("off")

    # Right legends: group (8 families) and value (high, low, mid)
    lax = fig.add_axes([0.81, 0.25, 0.18, 0.52])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")
    lax.text(0.0, 0.99, "group", fontsize=10, fontweight="bold", va="top")
    fam_leg_order = ["C2H2 ZF", "bHLH", "BZIP", "Homeodomain", "Otx", "Rel", "T-box", "Others"]
    for i, k in enumerate(fam_leg_order):
        yy = 0.90 - i * 0.068
        lax.add_patch(Rectangle((0.02, yy - 0.022), 0.13, 0.042, fc=fam_cols[k], ec="none"))
        lax.text(0.20, yy, k, fontsize=8.5, va="center", color="black")
    lax.text(0.0, 0.34, "value", fontsize=10, fontweight="bold", va="top")
    for i, (k, c) in enumerate([("high", "#B2182B"), ("low", "#F7F7F7"), ("mid", "#2166AC")]):
        yy = 0.27 - i * 0.07
        lax.add_patch(Rectangle((0.02, yy - 0.022), 0.13, 0.042, fc=c, ec="#CCCCCC", lw=0.3))
        lax.text(0.20, yy, k, fontsize=8.5, va="center", color="black")
    return fig


def py_9_50(data=None, palette=None, **kw):
    df = load_ds("mtcars")
    num_cols = ["mpg", "cyl", "disp", "hp", "drat", "wt", "qsec", "vs", "am", "gear", "carb"]
    # Fall back if CSV names differ
    cols_use = [c for c in num_cols if c in df.columns]
    if len(cols_use) < 11:
        cols_use = list(df.select_dtypes(include=[np.number]).columns)[:11]
    M = df[cols_use].values.astype(float)
    C = np.corrcoef(M.T)  # (11, 11)
    p_names = cols_use
    # Order by hclust like corrplot order="hclust" (average linkage on 1-r distance)
    dist_c = np.clip(1 - C, 0, 2)
    np.fill_diagonal(dist_c, 0)
    dist_c = 0.5 * (dist_c + dist_c.T); np.fill_diagonal(dist_c, 0.0); Z = linkage(squareform(dist_c, checks=False), method="average")
    order = list(leaves_list(Z))
    # hclust leaf order from scipy leaves_list may place carb first etc; plot full matrix in that order
    C_ord = C[np.ix_(order, order)]
    names_ord = [p_names[i] for i in order]

    cmap = mcolors.LinearSegmentedColormap.from_list("cor_r", ["#67001F", "#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#F7F7F7",
                                                                "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC", "#053061"])
    norm = mcolors.Normalize(-1, 1)

    fig = plt.figure(figsize=(11.6, 6.4))
    ax1 = fig.add_axes([0.06, 0.06, 0.38, 0.84])
    ax2 = fig.add_axes([0.55, 0.06, 0.36, 0.84])

    # Left: full matrix circles
    n = len(names_ord)
    ax1.set_aspect("equal")
    for r_i in range(n):
        # r_i = 0 top row
        y = n - 1 - r_i
        for c_i in range(n):
            r = C_ord[r_i, c_i]
            rad = 0.48 * math.sqrt(abs(r))
            ax1.add_patch(Circle((c_i, y), rad, facecolor=cmap(norm(r)), edgecolor="none", zorder=2))
            txt = f"{r:.2f}".replace("0.", ".").replace("-0.", "-.")
            txt_col = "white" if abs(r) > 0.65 else "black"
            ax1.text(c_i, y, txt, ha="center", va="center", fontsize=5.5, color=txt_col, zorder=3)
    ax1.set_xlim(-0.6, n - 0.4)
    ax1.set_ylim(-0.6, n - 0.4)
    ax1.set_xticks(range(n))
    ax1.set_xticklabels(names_ord, rotation=90, fontsize=8.5, color="black")
    ax1.xaxis.tick_top()
    ax1.set_yticks(range(n))
    ax1.set_yticklabels(names_ord[::-1], fontsize=8.5, color="black")
    ax1.tick_params(length=0)
    for s in ax1.spines.values():
        s.set_color("#DDDDDD")

    # Right: lower triangle circles (bottom-left below diagonal): top row r_i=0 has circle only at c_i=0? corrplot type="lower" shows lower-left triangle (col <= row from bottom-left)
    # In R 9.50 right plot: diagonal goes from bottom-left (carb) up-right to top-right (gear)? R 9.50 right top-left is carb circle at top-left? R image: diagonal circles run from TOP-LEFT (carb) down to BOTTOM-RIGHT (gear) and dots below diagonal -> that's UPPER-left? Look at R 9.50 right: top row has big carb circle at far left, then numbers 0.43...; so type="lower" in corrplot with default coords puts row 0 (carb) at top, col 0 (carb) at left, and keeps where col_index <= row_index -> lower-left triangle with diagonal from top-left to bottom-right? No, if r_i is row index from top (0..n-1), lower triangle in matrix means j <= i -> cells left of and on diagonal from top-left to bottom-right! In R image 9.50 right, top-left cell is big circle and diagonal steps right going down: yes! So for r_i=0 top, keep c_i <= r_i, and labels on right/top of diagonal:
    ax2.set_aspect("equal")
    # Build a separate arrangement matching corrplot type="lower": circles on upper-left? Simpler exact visual: for each row r_i (top to bottom), draw circles for columns c_i <= r_i, and draw variable names at diagonal just above-right
    ax2.clear()
    ax2.set_aspect("equal")
    for r_i in range(n):
        y = n - 1 - r_i
        for c_i in range(r_i + 1):
            r = C_ord[r_i, c_i]
            rad = 0.48 * math.sqrt(abs(r))
            ax2.add_patch(Circle((c_i, y), rad, facecolor=cmap(norm(r)), edgecolor="none", zorder=2))
            txt = f"{r:.2f}".replace("0.", ".").replace("-0.", "-.")
            ax2.text(c_i, y, txt, ha="center", va="center", fontsize=5.5, color="white" if abs(r) > 0.65 else "black", zorder=3)
    ax2.set_xlim(-0.7, n + 0.8)
    ax2.set_ylim(-1.2, n - 0.2)
    ax2.set_xticks([])
    ax2.set_yticks([])
    # Variable names along diagonal upper-right (corrplot type="lower" tl.pos="d" diagonal labels)
    for i, nm in enumerate(names_ord):
        x_lbl = i + 0.45
        y_lbl = (n - 1 - i) + 0.48
        ax2.text(x_lbl, y_lbl, nm, fontsize=8.5, color="black", ha="left", va="bottom", rotation=0)
    for s in ax2.spines.values():
        s.set_visible(False)

    # Colorbar bottom spanning both like R (corrplot cl.pos="b" in second call -> bottom)
    cax = fig.add_axes([0.56, 0.045, 0.32, 0.022])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="horizontal")
    cb.set_ticks(np.arange(-1, 1.01, 0.2))
    cb.ax.tick_params(labelsize=8)
    return fig


_OVERRIDES: Dict = {
    "9.26": py_9_26, "9.27": py_9_27, "9.28": py_9_28, "9.29": py_9_29, "9.30": py_9_30,
    "9.31": py_9_31, "9.32": py_9_32, "9.33": py_9_33, "9.34": py_9_34, "9.35": py_9_35,
    "9.36": py_9_36, "9.37": py_9_37, "9.38": py_9_38, "9.39": py_9_39, "9.40": py_9_40,
    "9.41": py_9_41, "9.42": py_9_42, "9.43": py_9_43, "9.44": py_9_44, "9.45": py_9_45,
    "9.46": py_9_46, "9.47": py_9_47, "9.48": py_9_48, "9.49": py_9_49, "9.50": py_9_50,
}
