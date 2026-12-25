# -*- coding: utf-8 -*-
"""Advanced ggplot2 charts for Chapter 9 (non-heatmap family) and distributions.

33 public recipe functions; all support real user DataFrames / files or demo data.
"""
from __future__ import annotations

import math
import warnings
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch, PathPatch, Wedge, FancyArrowPatch
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D
from matplotlib.transforms import blended_transform_factory
from scipy import stats as sps
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import pdist, squareform

from . import common as C
from .demo_data import make_demo_data
from .recipes_basic import get_demo, loess_predict, ols_stats, format_equation, draw_strip, _cat_values_summary, _resolve_cat_y_g

C.apply_style()


def _flow_cm(palette=None):
    if palette is not None:
        return C.get_colormap(palette, "sequential")
    # vivid saturated progression (deep blue -> cyan-teal -> gold -> crimson) never washing out to white
    return C.LinearSegmentedColormapSpec("sci_vivid_flow", ["#2B3A8F", "#1C8FC9", "#00A087", "#F2B138", "#E64B35"]).cmap



def _points_per_data_unit(ax):
    fig = ax.figure
    fig.canvas.draw()
    bbox = ax.get_window_extent(renderer=fig.canvas.get_renderer())
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    return min((bbox.width * 72.0 / fig.dpi) / (abs(x1 - x0) or 1.0), (bbox.height * 72.0 / fig.dpi) / (abs(y1 - y0) or 1.0))


# ---------------------------------------------------------------------------
# 9.1 Bubbles, packed bubbles, marginals, fits, density, trajectory
# ---------------------------------------------------------------------------

def bubble_plot(data=None, x=None, y=None, size=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    size = size or ("z" if "z" in ncols and "z" not in (x, y) else ncols[2 % len(ncols)])
    if group is None and "group" in df.columns and not params.get("color_by_value", False):
        group = "group"
    sv = C.to_numeric(df[size]).values
    s_norm = (sv - np.nanmin(sv)) / (np.ptp(sv) + 1e-12)
    s_pts = 25 + s_norm * 520  # bubble area in points^2

    fig, ax = (plt.subplots(figsize=figsize or (6.6, 5.0)) if ax is None else (ax.figure, ax))
    xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
    if group and group in df.columns:
        gs, cmap = C.groups_and_colors(df, group, palette)
        for g, col in cmap.items():
            m = (df[group] == g).values
            ax.scatter(xv[m], yv[m], s=s_pts[m], color=col, alpha=params.get("alpha", 0.78), edgecolor="white", lw=0.6, label=str(g), zorder=3)
        ax.legend(title=group, loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False)
    else:
        col = C.get_qualitative_colors(1, palette)[0]
        ax.scatter(xv, yv, s=s_pts, color=col, alpha=params.get("alpha", 0.75), edgecolor="white", lw=0.6, zorder=3)
        # size legend
        ppdu = _points_per_data_unit(ax)  # compute after scatter
        qs = [np.percentile(sv, 20), np.percentile(sv, 50), np.percentile(sv, 85)]
        hs = []
        for q in qs:
            sq = 25 + ((q - np.min(sv)) / (np.ptp(sv) + 1e-12)) * 520
            hs.append(Line2D([0], [0], marker="o", color="none", markerfacecolor="#8FA8C8", markeredgecolor="white", markersize=math.sqrt(sq), label=f"{q:.0f}"))
        ax.legend(handles=hs, title=f"{size} (size)", loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False, labelspacing=1.3)
    ax.margins(0.12)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def packed_bubble(data=None, group=None, value=None, size=None, palette=None, title=None, figsize=None, **params):
    """图9.2 堆砌气泡图: packed non-overlapping circles, area ∝ pop/size, continuous fill via MetBrewer Hiroshige."""
    if data is None:
        rng = np.random.default_rng(11)
        countries = [
            ("China", 1420, 12500), ("India", 1400, 8800), ("United States", 335, 68000), ("Indonesia", 276, 14500),
            ("Pakistan", 240, 6500), ("Nigeria", 223, 5800), ("Brazil", 216, 16800), ("Bangladesh", 172, 7200),
            ("Russia", 144, 28500), ("Mexico", 128, 21500), ("Japan", 124, 42500), ("Ethiopia", 126, 4200),
            ("Philippines", 115, 10500), ("Egypt", 112, 12800), ("Vietnam", 98, 13200), ("DR Congo", 99, 3100),
            ("Turkey", 85, 28000), ("Iran", 89, 18500), ("Germany", 84, 52000), ("Thailand", 72, 19800),
            ("United Kingdom", 67, 49000), ("France", 68, 48500), ("Italy", 59, 44000), ("South Africa", 60, 14800),
            ("Tanzania", 67, 3800), ("Myanmar", 54, 5200), ("Kenya", 55, 4600), ("South Korea", 52, 46500),
            ("Colombia", 52, 16200), ("Spain", 47, 37500), ("Uganda", 48, 3400), ("Argentina", 46, 23200),
            ("Algeria", 45, 13500), ("Sudan", 48, 3800), ("Ukraine", 38, 14000), ("Canada", 39, 52000),
            ("Morocco", 38, 10500), ("Saudi Arabia", 37, 33000), ("Uzbekistan", 36, 8800), ("Peru", 34, 14200),
            ("Afghanistan", 41, 2600), ("Malaysia", 34, 31000), ("Angola", 35, 6200), ("Mozambique", 33, 3400),
            ("Ghana", 34, 5800), ("Yemen", 34, 3100), ("Nepal", 31, 4400), ("Venezuela", 28, 14200),
            ("Madagascar", 30, 2900), ("Cameroon", 27, 4800), ("Côte d'Ivoire", 28, 5400), ("North Korea", 26, 3900),
            ("Australia", 26, 59000), ("Niger", 26, 2100), ("Sri Lanka", 22, 12800), ("Burkina Faso", 23, 2800),
            ("Mali", 23, 2600), ("Romania", 19, 26500), ("Malawi", 20, 2100), ("Chile", 19, 29500),
            ("Kazakhstan", 20, 26500), ("Zambia", 20, 4200), ("Guatemala", 18, 8200), ("Ecuador", 18, 11800),
            ("Syria", 22, 5200), ("Netherlands", 18, 56000), ("Senegal", 18, 4600), ("Cambodia", 17, 5400),
            ("Chad", 18, 2400), ("Somalia", 18, 2200), ("Zimbabwe", 16, 4100), ("Guinea", 14, 3100),
            ("Rwanda", 14, 3300), ("Benin", 14, 3600), ("Burundi", 13, 1900), ("Tunisia", 12, 14200),
            ("Bolivia", 12, 8400), ("Belgium", 12, 51500), ("Haiti", 12, 3100), ("Cuba", 11, 12800),
            ("South Sudan", 11, 1800), ("Dominican Republic", 11, 18200), ("Czechia", 11, 42500), ("Greece", 10, 29500),
            ("Jordan", 11, 11200), ("Portugal", 10, 35500), ("Azerbaijan", 10, 15800), ("Sweden", 10, 56500),
            ("Honduras", 10, 6900), ("United Arab Emirates", 10, 44500), ("Hungary", 10, 34200), ("Tajikistan", 10, 4200),
            ("Belarus", 9, 20200), ("Austria", 9, 52800), ("Papua New Guinea", 10, 4800), ("Serbia", 9, 21500),
            ("Israel", 10, 50500), ("Switzerland", 9, 78500), ("Togo", 9, 2800), ("Sierra Leone", 9, 2100),
        ][:90]
        rows = [(nm, pop * 1e6 * rng.uniform(0.85, 1.15), gdp * rng.uniform(0.75, 1.25)) for nm, pop, gdp in countries]
        df = pd.DataFrame(rows, columns=["country", "pop", "gdpPercap"])
    else:
        df = C.load_table(data)
    label = group or params.get("label") or next((c for c in ["country", "label", "name", "id"] if c in df.columns), df.columns[0])
    size = size or next((c for c in ["pop", "area", "size", "value"] if c in df.columns and pd.api.types.is_numeric_dtype(df[c])), C.numeric_cols(df)[0])
    value = value or next((c for c in ["gdpPercap", "value", "fill", "score"] if c in df.columns and pd.api.types.is_numeric_dtype(df[c]) and c != size), C.numeric_cols(df)[-1])

    areas = C.to_numeric(df[size]).clip(lower=0).values
    vals = C.to_numeric(df[value]).values
    labels = df[label].astype(str).tolist()
    rads = np.sqrt(areas / (np.max(areas) + 1e-12))
    pos, outer = C.circle_pack_positions(rads, iterations=500)

    # continuous fill colormap: default MetBrewer Hiroshige (yellow-orange-red-teal-navy aesthetic of book)
    if palette is None:
        entry = C.palette_db().get("MetBrewer", {}).get("Hiroshige", {})
        cols = entry.get("continuous_colors") or ["#E76254", "#EF8A47", "#F7AA58", "#FFD06F", "#AADCE0", "#72BCD5", "#376795", "#1E2D53"]
        cm = C.LinearSegmentedColormapSpec("met_hiroshige_packed", cols).cmap
    else:
        cm = C.get_colormap(palette, "sequential")
    norm = mcolors.Normalize(float(np.min(vals)), float(np.max(vals)))

    fig, ax = plt.subplots(figsize=figsize or (7.6, 7.4))
    ax.set_aspect("equal")
    # normalize positions into nice range
    scale_xy = 10.0 / max(outer, 1e-9)
    for i in range(len(df)):
        r = rads[i] * scale_xy
        x, y = pos[i] * scale_xy
        col_hex = C.rgb_to_hex(np.array(cm(norm(vals[i]))[:3]))
        ax.add_patch(Circle((x, y), r, facecolor=col_hex, edgecolor="#555555", lw=0.35, alpha=0.95, zorder=3))
        # label inside large bubbles (font scaled with radius, readable color by luminance)
        diam_px_equiv = r
        if r > outer * scale_xy * 0.032:
            fs = max(4.8, min(12.0, r * 2.2))
            txt_col = C.readable_text_color(col_hex)
            short = labels[i] if len(labels[i]) <= 14 else labels[i][:12] + "…"
            ax.text(x, y, short, ha="center", va="center", fontsize=fs, fontweight="bold", color=txt_col, zorder=5)
    ax.set_xlim(-outer * scale_xy * 1.08, outer * scale_xy * 1.08)
    ax.set_ylim(-outer * scale_xy * 1.08, outer * scale_xy * 1.08)
    ax.axis("off")
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = fig.colorbar(sm, ax=ax, fraction=0.035, pad=0.03)
    cb.outline.set_visible(False)
    cb.set_label(value, fontsize=9)
    if title:
        ax.set_title(title, fontsize=10.5, pad=8)
    return fig


def marginal_plot(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.3 散点图添加边际分布: scatter + top & right marginal density/histogram."""
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    group = group if (group and group in df.columns) else ("group" if "group" in df.columns else None)
    mtype = params.get("marginal_type", "density")  # 'density' or 'hist'

    fig = plt.figure(figsize=figsize or (6.8, 6.4))
    gs = fig.add_gridspec(2, 2, width_ratios=[4.2, 1.3], height_ratios=[1.3, 4.2], hspace=0.06, wspace=0.06,
                          left=0.10, right=0.96, top=0.94, bottom=0.10)
    ax = fig.add_subplot(gs[1, 0])
    ax_top = fig.add_subplot(gs[0, 0], sharex=ax)
    ax_right = fig.add_subplot(gs[1, 1], sharey=ax)
    for slot in (gs[0, 1],):
        pass

    xv = C.to_numeric(df[x]).values
    yv = C.to_numeric(df[y]).values
    gs_g, cmap = C.groups_and_colors(df, group, palette)
    groups_iter = list(cmap.items()) if group else [(None, C.get_qualitative_colors(1, palette)[0])]
    for g, col in groups_iter:
        m = np.ones(len(df), bool) if g is None else (df[group] == g).values
        ax.scatter(xv[m], yv[m], s=26, color=col, alpha=0.85, edgecolor="white", lw=0.4, label=str(g) if g is not None else None, zorder=3)
        xs, ys = xv[m][np.isfinite(xv[m])], yv[m][np.isfinite(yv[m])]
        if mtype == "hist":
            bins = 18
            ax_top.hist(xs, bins=bins, density=True, color=col, alpha=0.42, edgecolor="white")
            ax_right.hist(ys, bins=bins, orientation="horizontal", density=True, color=col, alpha=0.42, edgecolor="white")
        else:
            if len(xs) >= 4:
                kx = sps.gaussian_kde(xs); gyx = np.linspace(np.min(xv), np.max(xv), 200)
                ax_top.plot(gyx, kx(gyx), color=col, lw=1.5)
                ax_top.fill_between(gyx, 0, kx(gyx), color=col, alpha=0.25)
            if len(ys) >= 4:
                ky = sps.gaussian_kde(ys); gyy = np.linspace(np.min(yv), np.max(yv), 200)
                ax_right.plot(ky(gyy), gyy, color=col, lw=1.5)
                ax_right.fill_betweenx(gyy, 0, ky(gyy), color=col, alpha=0.25)

    ax.set_xlim(np.nanmin(xv) - 0.05 * np.ptp(xv), np.nanmax(xv) + 0.05 * np.ptp(xv))
    ax.set_ylim(np.nanmin(yv) - 0.05 * np.ptp(yv), np.nanmax(yv) + 0.05 * np.ptp(yv))
    ax_top.set_xlim(ax.get_xlim())
    ax_right.set_ylim(ax.get_ylim())
    ax.set_xlabel(x); ax.set_ylabel(y)
    ax_top.set_yticks([]); ax_right.set_xticks([])
    ax_top.tick_params(labelbottom=False); ax_right.tick_params(labelleft=False)
    for a in (ax_top, ax_right):
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
    if group:
        ax.legend(title=group, loc="best", frameon=True, framealpha=0.9)
    if title:
        ax_top.set_title(title, fontsize=10.5, pad=10)
    return fig


def multi_fit_scatter(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.4 多类别拟合曲线散点图: scatter colored by group with per-group fitted lines + R² labels."""
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    group = group or ("group" if "group" in df.columns else None)
    fig, ax = plt.subplots(figsize=figsize or (6.8, 5.2))
    gs, cmap = C.groups_and_colors(df, group, palette)
    method = params.get("method", "linear")
    y_text = 0.98
    leg_handles = []
    for i, (g, col) in enumerate(cmap.items() if group else [(None, "#3360A7")]):
        s2 = df if g is None else df[df[group] == g]
        xv, yv = C.to_numeric(s2[x]).values, C.to_numeric(s2[y]).values
        ax.scatter(xv, yv, s=22, color=col, alpha=0.55, edgecolor="none", label=None, zorder=2)
        if method == "loess":
            xg, yg = loess_predict(xv, yv, span=params.get("span", 0.65))
            ols = ols_stats(xv, yv, 1)
        else:
            ols = ols_stats(xv, yv, 1)
            xg = np.linspace(np.min(xv), np.max(xv), 100)
            yg = ols["beta"][0] + ols["beta"][1] * xg
        ls_g = ["-", "--", "-."][i % 3]
        ax.plot(xg, yg, color=col, lw=2.2, ls=ls_g, zorder=4)
        leg_handles.append(Line2D([0], [0], color=col, lw=2.0, ls=ls_g, marker="o", markersize=5, label=str(g) if g is not None else "Series"))
        if method == "linear":
            txt_col_i = C.rgb_to_hex(C.hex_to_rgb(col) * 0.72)
            ax.text(0.03, y_text - i * 0.07, f"{g}: y = {ols['beta'][1]:.2f}x + {ols['beta'][0]:.2f}, $R^2$={ols['r2']:.2f}",
                    transform=ax.transAxes, fontsize=7.8, color=txt_col_i, fontweight="bold", va="top",
                    bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.88))
    # expand y top so info block sits cleanly above point clouds
    ax.margins(0.12)
    ylo, yhi = ax.get_ylim()
    ax.set_ylim(ylo, yhi + (yhi - ylo) * 0.25)
    ax.set_xlabel(x); ax.set_ylabel(y)
    ax.legend(handles=leg_handles, title=group, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def density_scatter(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图9.5 密度散点图: scatter points colored by local 2D KDE density (single-cell CNS classic)."""
    if data is None:
        rng = np.random.default_rng(77)
        n_mix = 2000
        which = rng.choice(4, n_mix, p=[0.32, 0.26, 0.24, 0.18])
        centers = np.array([[0, 0], [5.5, 4.5], [-4.8, 5.2], [4.0, -4.6]])
        covs = np.array([[1.4, 0.7], [1.1, -0.3], [0.9, 0.4], [1.6, 0.2]])
        xs_l, ys_l = [], []
        for ci in range(4):
            mm = which == ci
            pts = rng.multivariate_normal(centers[ci], covs[ci] * [[1.4, 0.8], [1.1, -0.4]][0:1][0] if False else np.array([[1.2, 0.6], [0.6, 1.1]]) * (1.0 + 0.25 * ci), mm.sum())
            xs_l.extend(pts[:, 0]); ys_l.extend(pts[:, 1])
        df = pd.DataFrame({"UMAP1": xs_l, "UMAP2": ys_l})
        x = x or "UMAP1"; y = y or "UMAP2"
    else:
        df = get_demo("xy_group", data)
        ncols = C.numeric_cols(df)
        x = x or ("x" if "x" in df.columns else ncols[0])
        y = y or ("y" if "y" in df.columns else ncols[1])
    xv = C.to_numeric(df[x]).values
    yv = C.to_numeric(df[y]).values
    m = np.isfinite(xv) & np.isfinite(yv)
    xv, yv = xv[m], yv[m]
    # standardized KDE so bandwidth scale-free
    sx, sy = np.std(xv) + 1e-12, np.std(yv) + 1e-12
    kde = sps.gaussian_kde(np.vstack([(xv - np.mean(xv)) / sx, (yv - np.mean(yv)) / sy]))
    dens = kde(np.vstack([(xv - np.mean(xv)) / sx, (yv - np.mean(yv)) / sy]))
    order = np.argsort(dens)  # draw dense points on top so dense cores pop

    # CNS default continuous density colormap (blue -> yellow -> red like MetBrewer/scico)
    if palette is None:
        pal_cols = ["#F5F5F7", "#C9D6E8", "#7FB3D5", "#2E86AB", "#F4D35E", "#EE964B", "#D64550"]
        cm = C.LinearSegmentedColormapSpec("cns_dens", pal_cols).cmap
    else:
        cm = C.get_colormap(palette, "sequential")
    fig, ax = plt.subplots(figsize=figsize or (6.0, 5.0))
    sc = ax.scatter(xv[order], yv[order], c=dens[order], cmap=cm, s=params.get("s", 12), alpha=0.9, edgecolors="none")
    cb = fig.colorbar(sc, ax=ax, fraction=0.042, pad=0.03)
    cb.outline.set_visible(False)
    cb.set_label("Density", fontsize=9)
    ax.set_xlabel(x); ax.set_ylabel(y)
    ax.margins(0.06)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def trajectory_plot(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.6 轨迹点图: ordered trajectory with colored path segments, points and direction arrows."""
    df = get_demo("trajectory", data)
    x = x or ("x" if "x" in df.columns else C.numeric_cols(df)[0])
    y = y or ("y" if "y" in df.columns else C.numeric_cols(df)[1])
    xv = C.to_numeric(df[x]).values
    yv = C.to_numeric(df[y]).values
    order = np.argsort(C.to_numeric(df["t"]).values if "t" in df.columns else np.arange(len(df)))
    xv, yv = xv[order], yv[order]
    fig, ax = plt.subplots(figsize=figsize or (6.4, 5.0))
    cmap_obj = _flow_cm(palette)
    n = len(xv)
    norm = mcolors.Normalize(0, max(1, n - 1))
    for i in range(n - 1):
        col = C.rgb_to_hex(np.array(cmap_obj(norm(i))[:3]))
        ax.plot(xv[i:i+2], yv[i:i+2], color=col, lw=2.2, zorder=2)
        if i % max(4, n // 7) == 1:
            dx, dy = xv[i+1] - xv[i], yv[i+1] - yv[i]
            ax.annotate("", xy=(xv[i] + dx * 0.75, yv[i] + dy * 0.75), xytext=(xv[i] + dx * 0.35, yv[i] + dy * 0.35),
                        arrowprops=dict(arrowstyle="-|>", color=col, lw=1.8, mutation_scale=13), zorder=4)
    pts_cols = [C.rgb_to_hex(np.array(cmap_obj(norm(i))[:3])) for i in range(n)]
    ax.scatter(xv, yv, s=42, c=pts_cols, edgecolor="white", lw=0.8, zorder=3)
    # start / end markers
    ax.scatter([xv[0]], [yv[0]], marker="o", s=120, facecolor="none", edgecolor="#111111", lw=1.4, label="Start", zorder=5)
    ax.scatter([xv[-1]], [yv[-1]], marker="*", s=180, color="#222222", label="End", zorder=5)
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.01), ncol=2, frameon=False, fontsize=8)
    ax.axhline(0, color="#DDDDDD", lw=0.7, ls=":"); ax.axvline(0, color="#DDDDDD", lw=0.7, ls=":")
    ax.set_xlabel(x); ax.set_ylabel(y)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def time_trend_scatter(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.7 时间趋势变化散点图: time scatter colored by group/time with trend curves."""
    df = get_demo("time", data)
    x = x or ("time" if "time" in df.columns else C.numeric_cols(df)[0])
    y = y or ("y" if "y" in df.columns else C.numeric_cols(df)[1])
    group = group if (group and group in df.columns) else ("group" if "group" in df.columns else None)
    fig, ax = plt.subplots(figsize=figsize or (6.6, 4.8))
    if group:
        gs, cmap = C.groups_and_colors(df, group, palette)
        for g, col in cmap.items():
            s2 = df[df[group] == g]
            xv, yv = C.to_numeric(s2[x]).values, C.to_numeric(s2[y]).values
            ax.scatter(xv, yv, s=14, color=col, alpha=0.3, edgecolor="none")
            m = np.isfinite(xv) & np.isfinite(yv)
            xg, yg = loess_predict(xv[m], yv[m], span=0.35)
            ax.plot(xg, yg, color=col, lw=2.2, label=str(g), zorder=4)
        ax.legend(title=group, loc="best", frameon=False)
    else:
        xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
        cm = C.get_colormap(palette or "scico_batlow", "sequential")
        ax.scatter(xv, yv, c=xv, cmap=cm, s=18, alpha=0.8, edgecolor="none")
        xg, yg = loess_predict(xv, yv, span=0.35)
        ax.plot(xg, yg, color="#222222", lw=2.0, zorder=4)
    ax.set_xlabel(x); ax.set_ylabel(y)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


# ---------------------------------------------------------------------------
# Lollipop, dumbbell, bump, ternary, diverging & radial bars
# ---------------------------------------------------------------------------

def lollipop_plot(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    """棒棒糖图 (图9.8 正负分布棒棒糖图; also positive-only & group-colored)."""
    df = get_demo("cat_posneg" if (data is None or params.get("posneg", False)) else "cat_value", data) if data is not None or params.get("posneg", True) else make_demo_data("cat_value")
    if data is None and params.get("mode") == "category":
        df = make_demo_data("cat_value")
    x_col, y_col, g_col = _resolve_cat_y_g(df, x, y, group, prefer_x="category")
    sub = df.dropna(subset=[x_col, y_col]).copy()
    sub["_v"] = C.to_numeric(sub[y_col])
    if params.get("sort", True):
        sub = sub.sort_values("_v", ascending=params.get("ascending", True))
    cats = sub[x_col].astype(str).tolist()
    vals = sub["_v"].values
    horizontal = bool(params.get("horizontal", True))

    fig, ax = (plt.subplots(figsize=figsize or (6.8, 5.0)) if ax is None else (ax.figure, ax))
    pos_c = params.get("pos_color") or C.get_qualitative_colors(2, palette or "Set1")[0]
    neg_c = params.get("neg_color") or C.get_qualitative_colors(2, palette or "Set1")[1]
    cols = [pos_c if v >= 0 else neg_c for v in vals] if (np.min(vals) < 0 < np.max(vals) or params.get("posneg", True)) else C.get_qualitative_colors(len(vals), palette or "Set2")

    pos = np.arange(len(cats))
    if horizontal:
        for p, v, c in zip(pos, vals, cols):
            ax.plot([0, v], [p, p], color=c, lw=2.0, alpha=0.85, zorder=2)
        ax.scatter(vals, pos, s=params.get("s", 68), color=cols, edgecolor="white", lw=0.8, zorder=3)
        span = np.ptp(vals) or 1.0
        for p, v in zip(pos, vals):
            ax.text(v + (0.018 * span if v >= 0 else -0.018 * span), p, f"{v:.1f}", va="center",
                    ha="left" if v >= 0 else "right", fontsize=7.5, fontweight="bold")
        ax.axvline(0, color="#444444", lw=0.9, zorder=1)
        ax.set_yticks(pos); ax.set_yticklabels(cats, fontsize=8)
        ax.invert_yaxis()
        ax.set_xlim(min(0, vals.min()) - span * 0.14, max(0, vals.max()) + span * 0.15)
        ax.set_xlabel(y_col); ax.set_ylabel(x_col)
    else:
        for p, v, c in zip(pos, vals, cols):
            ax.plot([p, p], [0, v], color=c, lw=2.0, alpha=0.85, zorder=2)
        ax.scatter(pos, vals, s=params.get("s", 68), color=cols, edgecolor="white", lw=0.8, zorder=3)
        ax.axhline(0, color="#444444", lw=0.9)
        ax.set_xticks(pos); ax.set_xticklabels(cats, rotation=30, ha="right", fontsize=8)
        ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def dumbbell_plot(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    """基础哑铃图 (图9.9): two conditions per category connected by horizontal segment + endpoint dots."""
    if data is None:
        cats = ["Gene " + chr(65 + i) + str(i+1) for i in range(12)]
        rng = np.random.default_rng(9)
        v1 = rng.uniform(15, 45, 12)
        v2 = v1 + rng.uniform(-14, 18, 12)
        df = pd.DataFrame({"category": cats, "T0 (Baseline)": np.round(v1, 2), "T1 (After)": np.round(v2, 2)})
        x = x or "category"
    else:
        df = C.load_table(data)
    x_col = x or next((c for c in ["category", "gene", "label", "term"] if c in df.columns), df.columns[0])
    ncols = [c for c in C.numeric_cols(df) if c != x_col]
    g_cols = None
    if y and isinstance(y, (list, tuple)) and len(y) == 2:
        y1, y2 = y[0], y[1]
    elif group and group in df.columns and len(C.as_categories(df[group])) == 2:
        # long format: pivot category x group
        val_col = y if (y and y in ncols) else ncols[0]
        piv = df.pivot_table(index=x_col, columns=group, values=val_col, aggfunc="mean", sort=False)
        glev = C.as_categories(df[group])
        y1_name, y2_name = str(glev[0]), str(glev[1])
        v1_arr, v2_arr = piv.iloc[:, 0].values, piv.iloc[:, 1].values
    elif len(ncols) >= 2:
        y1_name, y2_name = str(ncols[0]), str(ncols[1])
        v1_arr, v2_arr = C.to_numeric(df[y1_name]).values, C.to_numeric(df[y2_name]).values
    else:
        v1 = C.to_numeric(df[ncols[0]]).values
        v2 = v1 * 0.8 + np.random.default_rng(3).normal(0, 3, len(v1))
        y1_name, y2_name = str(ncols[0]), "Group 2"
        v1_arr, v2_arr = v1, v2

    if data is not None and group and group in df.columns and len(C.as_categories(df[group])) == 2:
        xlev = C.as_categories(df[x_col])
        cats = [str(v) for v in xlev]
    else:
        cats = df[x_col].astype(str).tolist()

    # sort by difference (largest increase on top)
    diffs = np.asarray(v2_arr) - np.asarray(v1_arr)
    order_idx = np.argsort(diffs)
    v1_s, v2_s, c_s, d_s = np.asarray(v1_arr)[order_idx], np.asarray(v2_arr)[order_idx], [cats[i] for i in order_idx], diffs[order_idx]

    fig, ax = (plt.subplots(figsize=figsize or (7.2, 5.4)) if ax is None else (ax.figure, ax))
    c1, c2 = C.get_qualitative_colors(2, palette or "Set1")
    pos = np.arange(len(c_s))
    for i in pos:
        col_line = "#C0392B" if d_s[i] >= 0 else "#2E6FBB"
        ax.plot([v1_s[i], v2_s[i]], [i, i], color=col_line, lw=2.2, alpha=0.55, zorder=2)
    ax.scatter(v1_s, pos, s=68, color=c1, edgecolor="white", lw=0.7, label=y1_name, zorder=4)
    ax.scatter(v2_s, pos, s=68, color=c2, edgecolor="white", lw=0.7, label=y2_name, zorder=4)
    if params.get("show_diff", True):
        span = np.ptp(np.concatenate([v1_s, v2_s])) or 1.0
        for i in pos:
            xr = max(v1_s[i], v2_s[i]) + span * 0.018
            ax.text(xr, i, f"{d_s[i]:+.1f}", va="center", ha="left", fontsize=7.2,
                    color="#C0392B" if d_s[i] >= 0 else "#2E6FBB", fontweight="bold")
    ax.set_yticks(pos); ax.set_yticklabels(c_s, fontsize=8)
    ax.legend(loc="upper left", bbox_to_anchor=(1.04, 1.0), frameon=False, title="Condition")
    ax.set_xlabel(y if isinstance(y, str) else "Value")
    ax.set_ylabel(x_col)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def _bezier_segment(ax, p0, p1, color, lw=2.0, alpha=0.9, zorder=3, bend=0.5):
    x0, y0 = p0; x1, y1 = p1
    dx = (x1 - x0)
    verts = [(x0, y0), (x0 + dx * bend, y0), (x1 - dx * (1 - bend), y1), (x1, y1)]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    ax.add_patch(PathPatch(MplPath(verts, codes), facecolor="none", edgecolor=color, lw=lw, alpha=alpha, zorder=zorder, capstyle="round"))


def bump_plot(data=None, x=None, group=None, value=None, palette=None, title=None, figsize=None, **params):
    """图9.10 凹凸图: smooth Bezier rank trajectories across time points (ggbump / geom_sigmoid style)."""
    df = get_demo("rank", data)
    x = x or next((c for c in ["time", "year", "x", "stage"] if c in df.columns), df.columns[0])
    item_col = group or next((c for c in ["item", "group", "country", "method"] if c in df.columns), df.columns[1])
    rank_col = next((c for c in ["rank", "r"] if c in df.columns), None)
    val_col = value or next((c for c in ["value", "score"] if c in df.columns), C.numeric_cols(df)[-1])
    xlev = C.as_categories(df[x])
    items = C.as_categories(df[item_col])
    piv = df.pivot_table(index=item_col, columns=x, values=(rank_col or val_col), aggfunc="mean", sort=False).reindex(index=items, columns=xlev)
    # If rank wasn't precomputed, compute descending rank (higher value = rank 1)
    if rank_col is None:
        ranks_mat = piv.rank(ascending=False, axis=0).values
    else:
        ranks_mat = piv.values
    # Align item order to first column rank for clean initial ordering
    first_order = np.argsort(ranks_mat[:, 0])
    items = [items[i] for i in first_order]
    ranks_mat = ranks_mat[first_order, :]

    fig, ax = plt.subplots(figsize=figsize or (8.0, 5.6))
    cols = C.get_qualitative_colors(len(items), palette or "Dark2")
    xs = np.arange(len(xlev), dtype=float)
    for i, it in enumerate(items):
        ys = ranks_mat[i]
        for k in range(len(xs) - 1):
            _bezier_segment(ax, (xs[k], ys[k]), (xs[k+1], ys[k+1]), cols[i], lw=2.4, alpha=0.88, bend=0.48)
        ax.scatter(xs, ys, s=40, color=cols[i], edgecolor="white", lw=0.8, zorder=4)
    # Side labels with 1D vertical non-overlap
    n_it = len(items)
    min_gap = 1.02
    for side, xs_side, col_x in [("left", xs[0], -0.18), ("right", xs[-1], len(xs) - 1 + 0.18)]:
        ycol = ranks_mat[:, 0 if side == "left" else -1]
        idx_ord = np.argsort(ycol)
        ys_sorted = ycol[idx_ord]
        # simple relaxation pass for side labels
        ys_pl = ys_sorted.copy()
        for _ in range(30):
            for k in range(1, len(ys_pl)):
                if ys_pl[k] - ys_pl[k-1] < min_gap:
                    mid = (ys_pl[k] + ys_pl[k-1]) / 2
                    ys_pl[k-1] = mid - min_gap / 2
                    ys_pl[k] = mid + min_gap / 2
        for rank_pos, yy in zip(idx_ord, ys_pl):
            if side == "left":
                ax.text(xs_side, yy, str(items[rank_pos]), ha="right", va="center", fontsize=8, color=cols[rank_pos], fontweight="bold")
            else:
                ax.text(xs_side, yy, str(items[rank_pos]), ha="left", va="center", fontsize=8, color=cols[rank_pos], fontweight="bold")
    ax.set_xlim(-len(xlev) * 0.5 - 1.8, len(xs) - 1 + len(xlev) * 0.5 + 1.8)
    ax.set_xticks(xs)
    ax.set_xticklabels([str(v) for v in xlev], fontsize=9, fontweight="bold")
    ax.invert_yaxis()
    ax.set_yticks(range(1, len(items) + 1))
    ax.set_yticklabels([f"Rank {r}" for r in range(1, len(items) + 1)], fontsize=8)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.set_ylabel("Rank")
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def ternary_plot(data=None, x=None, y=None, z=None, group=None, size=None, palette=None, title=None, figsize=None, **params):
    """图9.11 三元气泡图 / 三元相图: ternary coordinates with grid, rotated axis labels & ticks."""
    df = get_demo("ternary", data)
    x = x or next((c for c in ["comp1", "A"] if c in df.columns), C.numeric_cols(df)[0])
    y = y or next((c for c in ["comp2", "B"] if c in df.columns), C.numeric_cols(df)[1])
    z = z or next((c for c in ["comp3", "C"] if c in df.columns), C.numeric_cols(df)[2])
    group = group if (group and group in df.columns) else ("group" if "group" in df.columns else None)
    size = size if (size and size in df.columns) else ("size" if "size" in df.columns else None)

    fig, ax = plt.subplots(figsize=figsize or (7.2, 6.8))
    # Vertices: A=(0,0) bottom-left, B=(1,0) bottom-right, C=(0.5, sqrt(3)/2) top
    h_tri = math.sqrt(3.0) / 2.0
    A_v = np.array([0.0, 0.0]); B_v = np.array([1.0, 0.0]); C_v = np.array([0.5, h_tri])
    ax.add_patch(Polygon([A_v, B_v, C_v], closed=True, facecolor="#FCFDFE", edgecolor="#222222", lw=1.2, zorder=1))

    # Gridlines at 0.2, 0.4, 0.6, 0.8
    for t in [0.2, 0.4, 0.6, 0.8]:
        # comp1 (A weight) = t -> parallel to BC
        p1 = A_v * t + B_v * (1 - t); p2 = A_v * t + C_v * (1 - t)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color="#CCCCCC", lw=0.7, zorder=2)
        # comp2 (B weight) = t -> parallel to AC
        p3 = B_v * t + A_v * (1 - t); p4 = B_v * t + C_v * (1 - t)
        ax.plot([p3[0], p4[0]], [p3[1], p4[1]], color="#CCCCCC", lw=0.7, zorder=2)
        # comp3 (C weight) = t -> parallel to AB
        p5 = C_v * t + A_v * (1 - t); p6 = C_v * t + B_v * (1 - t)
        ax.plot([p5[0], p6[0]], [p5[1], p6[1]], color="#CCCCCC", lw=0.7, zorder=2)
        # tick labels along three edges
        ax.text(p1[0] - 0.02, p1[1] - 0.02, f"{t:.1f}", fontsize=7.5, rotation=60, ha="right", va="center", color="#555555")  # along AC
        ax.text(p5[0] + 0.02, p5[1] + 0.02, f"{t:.1f}", fontsize=7.5, rotation=-60, ha="left", va="center", color="#555555")  # parallel to AB right side

    # Axis titles on 3 sides (rotated parallel to edges)
    ax.text(0.5, -0.11, f"{x} (%) →", ha="center", va="top", fontsize=10, fontweight="bold")  # bottom axis comp1? label orientation clear
    ax.text(-0.09, h_tri / 2.0, f"{y} (%)", ha="center", va="center", rotation=60, fontsize=10, fontweight="bold")
    ax.text(1.09, h_tri / 2.0, f"{z} (%)", ha="center", va="center", rotation=-60, fontsize=10, fontweight="bold")

    # Ternary conversion: (comp1, comp2, comp3) weights -> Cartesian = c1*A_v + c2*B_v + c3*C_v (sum=1)
    c1 = C.to_numeric(df[x]).values; c2 = C.to_numeric(df[y]).values; c3 = C.to_numeric(df[z]).values
    ssum = c1 + c2 + c3 + 1e-12
    c1, c2, c3 = c1 / ssum, c2 / ssum, c3 / ssum
    px = c2 + 0.5 * c3
    py = h_tri * c3

    if size and size in df.columns:
        sv = C.to_numeric(df[size]).values
        sn = (sv - np.min(sv)) / (np.ptp(sv) + 1e-12)
        sz = 40 + sn * 240
    else:
        sz = 55
    gs, cmap = C.groups_and_colors(df, group, palette)
    if group:
        for g, col in cmap.items():
            m = (df[group] == g).values
            ax.scatter(px[m], py[m], s=sz[m] if isinstance(sz, np.ndarray) else sz, color=col, alpha=0.78, edgecolor="white", lw=0.5, label=str(g), zorder=4)
        ax.legend(title=group, loc="upper left", bbox_to_anchor=(1.03, 1.0), frameon=False)
    else:
        col = C.get_qualitative_colors(1, palette)[0]
        ax.scatter(px, py, s=sz, color=col, alpha=0.78, edgecolor="white", lw=0.5, zorder=4)
    ax.set_aspect("equal")
    ax.set_xlim(-0.22, 1.22); ax.set_ylim(-0.18, h_tri + 0.14)
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=11, pad=8)
    return fig


def diverging_bar(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图9.14 正负分布条形图: horizontal diverging bars from 0 (positive right, negative left)."""
    df = get_demo("cat_posneg", data)
    x_col, y_col, g_col = _resolve_cat_y_g(df, x, y, None, prefer_x="category")
    sub = df.dropna(subset=[x_col, y_col]).copy()
    sub["_v"] = C.to_numeric(sub[y_col])
    sub = sub.sort_values("_v", ascending=True)
    cats = sub[x_col].astype(str).tolist()
    vals = sub["_v"].values
    cols = [params.get("pos_color", "#E64B35") if v >= 0 else params.get("neg_color", "#3C5488") for v in vals]
    if palette:
        cols2 = C.get_qualitative_colors(2, palette)
        cols = [cols2[0] if v >= 0 else cols2[1] for v in vals]

    fig, ax = plt.subplots(figsize=figsize or (7.4, 5.2))
    pos = np.arange(len(cats))
    ax.barh(pos, vals, height=0.68, color=cols, edgecolor="white", lw=0.6, zorder=3)
    span = np.ptp(vals) or 1.0
    # category labels on outer left margin (clean diverging bar style)
    left_bound = min(0.0, vals.min())
    for p, v, c in zip(pos, vals, cols):
        if v >= 0:
            ax.text(v + span * 0.012, p, f"{v:+.1f}", va="center", ha="left", fontsize=8, fontweight="bold", color=c)
        else:
            ax.text(v - span * 0.012, p, f"{v:+.1f}", va="center", ha="right", fontsize=8, fontweight="bold", color=c)
    ax.axvline(0, color="#333333", lw=1.0, zorder=4)
    ax.set_yticks(pos)
    ax.set_yticklabels(cats, fontsize=8.5, fontweight="bold")
    # place category labels neatly on far left via tick position outside negative bars: standard left axis works
    ax.set_xlim(min(0.0, vals.min()) - span * 0.18, max(0.0, vals.max()) + span * 0.18)
    ax.set_xlabel(y_col)
    ax.set_ylabel("")
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def _arc_text(ax, r, theta_deg, text, color="#222222", fontsize=8, fontweight="normal", inward=False):
    """Curved text along circle using MEASURED pixel widths of glyphs so character spacing & order are exact."""
    fig = ax.figure
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ax_box = ax.get_window_extent(renderer=renderer)
    span_y = abs(ax.get_ylim()[1] - ax.get_ylim()[0]) or 1.0
    px_per_data = ax_box.height / span_y
    if px_per_data <= 0:
        return

    char_widths = []
    for ch in text:
        tc = ax.text(0, 0, ch, fontsize=fontsize, fontweight=fontweight)
        char_widths.append(max(tc.get_window_extent(renderer=renderer).width, 1.0))
        tc.remove()
    sum_cw = sum(char_widths)
    total_w_px = sum_cw * 1.06  # 6% breathing space
    circ_px = 2.0 * math.pi * max(r, 1e-6) * px_per_data
    total_span_deg = (total_w_px / circ_px) * 360.0

    fracs = []
    acc = 0.0
    for cw in char_widths:
        fracs.append(acc + cw / 2.0)
        acc += cw

    t_plus_norm = ((theta_deg + 90.0 + 180.0) % 360.0) - 180.0
    dir_th = 1.0 if (-90.0 <= t_plus_norm <= 90.0) else -1.0
    if inward:
        dir_th = -dir_th

    for k, ch in enumerate(text):
        off_frac = (fracs[k] - sum_cw / 2.0) / sum_cw
        th = theta_deg + dir_th * off_frac * total_span_deg
        rad = math.radians(th)
        x = r * math.cos(rad)
        y = r * math.sin(rad)
        rot_exact = th + 90.0 * dir_th
        if inward:
            rot_exact += 180.0
        ax.text(x, y, ch, rotation=rot_exact, rotation_mode="anchor", ha="center", va="center",
                fontsize=fontsize, color=color, fontweight=fontweight, zorder=6)


def radial_bar(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.16 径向条形图: bars radiating outward from inner circle with arc labels and value labels."""
    df = get_demo("cat_value", data)
    x_col, y_col, g_col = _resolve_cat_y_g(df, x, y, group, prefer_x="category")
    xlev = C.as_categories(df[x_col])[:int(params.get("max_bars", 20))]
    vals = np.array([C.to_numeric(df.loc[df[x_col] == c, y_col]).mean() for c in xlev], dtype=float)
    vals = np.clip(vals, 0, None)
    n = len(xlev)
    cols = C.get_qualitative_colors(max(len(C.as_categories(df[g_col])) if g_col else n, 1), palette or "Set2")
    glev = C.as_categories(df[g_col]) if g_col else []

    fig, ax = plt.subplots(figsize=figsize or (8.0, 8.0))
    r0 = max(float(np.max(vals)) * 0.28, 1.0)  # inner hole radius
    max_span_deg = float(params.get("span_deg", 300.0))
    start_ang = 90.0 + max_span_deg / 2.0  # start from bottom-left going clockwise? Use CCW from bottom-left:
    # Distribute evenly clockwise from top-left around circle
    step = max_span_deg / n
    v_max = float(np.max(vals)) or 1.0
    max_bar_len = v_max * 1.15

    # concentric background grid circles
    for frac in (0.25, 0.5, 0.75, 1.0):
        rr = r0 + max_bar_len * frac
        ax.add_patch(Circle((0, 0), rr, facecolor="none", edgecolor="#E5E7EB", lw=0.8, ls="--", zorder=1))
        ax.text(0.06 * max_bar_len, rr, f"{vals.max()*frac:.0f}", fontsize=6.5, color="#888888", va="bottom")

    arc_labels = []
    for i in range(n):
        # angle decreasing (clockwise) from start_ang
        ang_deg = (90.0 - (i + 0.5) * step)
        th = math.radians(ang_deg)
        bar_len = (vals[i] / v_max) * max_bar_len
        half_ang = math.radians(step * 0.36)
        t1, t2 = math.degrees(th - half_ang), math.degrees(th + half_ang)
        # Wedge angles CCW from East: (t1, t2) where t2 > t1 since ang_deg order already CCW
        col = cols[i % len(cols)]
        if g_col and glev:
            # mode category color by group of first matching row
            row_g = df.loc[df[x_col] == xlev[i], g_col].iloc[0]
            col = cols[glev.index(row_g) % len(cols)]
        ax.add_patch(Wedge((0, 0), r0 + bar_len, t1, t2, width=bar_len, facecolor=col, edgecolor="white", lw=0.8, alpha=0.92, zorder=3))
        # value label just beyond bar tip along radial direction
        r_val = r0 + bar_len + v_max * 0.035
        xv, yv = r_val * math.cos(th), r_val * math.sin(th)
        ax.text(xv, yv, f"{vals[i]:.1f}", fontsize=7.5, fontweight="bold", ha="center", va="center", color="#333333")
        arc_labels.append((r0 + max_bar_len * 1.18, ang_deg, str(xlev[i])))

    ax.add_patch(Circle((0, 0), r0 * 0.96, facecolor="white", edgecolor="#EEEEEE", lw=1.0, zorder=5))
    ax.text(0, 0, f"Total\n{vals.sum():.0f}", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#2C3E50", zorder=6, linespacing=1.2)
    lim = r0 + max_bar_len * 1.72
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axis("off")
    for r_l, a_l, txt_l in arc_labels:
        _arc_text(ax, r_l, a_l, txt_l, color="#222222", fontsize=8.5, fontweight="bold")
    if g_col and glev:
        handles = [Line2D([0], [0], marker="s", color="none", markerfacecolor=cols[i], markersize=8, label=str(g)) for i, g in enumerate(glev)]
        ax.legend(handles=handles, title=g_col, loc="upper left", bbox_to_anchor=(1.0, 1.0), frameon=False)
    if title:
        ax.set_title(title, fontsize=11, pad=4)
    return fig


# ---------------------------------------------------------------------------
# Bar combinations, pyramid, alluvial, stacked variants, polar bars, area, horizon, ridges
# ---------------------------------------------------------------------------

def bar_scatter(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.17 柱状图叠加散点: bar mean + error bars + overlaid jittered raw points + significance brackets."""
    df = get_demo("group_value", data)
    x_col, y_col, _ = _resolve_cat_y_g(df, x, y, None, prefer_x="group")
    xlev = C.as_categories(df[x_col])
    samples = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]
    fig, ax = plt.subplots(figsize=figsize or (6.2, 5.0))
    cols = C.get_qualitative_colors(len(xlev), palette)
    means = np.array([np.mean(s) if len(s) else 0.0 for s in samples])
    sds = np.array([np.std(s, ddof=1) if len(s) > 1 else 0.0 for s in samples])
    pos = np.arange(1, len(xlev) + 1)
    ax.bar(pos, means, width=0.56, color=cols, alpha=0.55, edgecolor="#333333", lw=0.8, zorder=2)
    ax.errorbar(pos, means, yerr=sds, fmt="none", ecolor="#222222", elinewidth=1.1, capsize=4, zorder=4)
    rng = np.random.default_rng(19)
    for i, s in enumerate(samples):
        ax.scatter(np.full(len(s), pos[i]) + rng.uniform(-0.18, 0.18, len(s)), s,
                   s=24, color=cols[i], edgecolor="black", lw=0.4, alpha=0.88, zorder=5)
    ax.set_xticks(pos); ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col); ax.set_ylabel(f"{y_col} (mean ± SD)")
    if params.get("signif", True) and len(xlev) <= 6:
        tests = C.pairwise_tests(samples, groups=xlev, method=params.get("test_method", "welch"), adjust="holm")
        ymax_map = {g: float(np.max(s) + (sds[i] if len(s) else 0)) for i, (g, s) in enumerate(zip(xlev, samples))}
        all_v = np.concatenate(samples)
        C.place_significance(ax, {g: i + 1 for i, g in enumerate(xlev)}, tests, ymax_map, float(np.ptp(all_v)) or 1.0, show_ns=True, stars_only=True)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def paired_bar_connect(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.18 配对连线柱状图: condition mean bars + paired subject lines connecting across conditions."""
    df = get_demo("paired", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    subj = params.get("subject_col") or ("subject" if "subject" in df.columns else None)
    xlev = C.as_categories(df[x_col])[:2] if len(C.as_categories(df[x_col])) > 2 else C.as_categories(df[x_col])
    fig, ax = plt.subplots(figsize=figsize or (5.8, 5.0))
    cols = C.get_qualitative_colors(len(xlev), palette)
    pos = np.arange(1, len(xlev) + 1)
    vals_list = []
    for i, g in enumerate(xlev):
        vals_list.append(C.to_numeric(df.loc[df[x_col] == g, y_col]).dropna().values)
    means = [np.mean(v) for v in vals_list]
    sds = [np.std(v, ddof=1) for v in vals_list]
    ax.bar(pos, means, width=0.5, color=cols, alpha=0.55, edgecolor="#333333", lw=0.8, zorder=2)
    ax.errorbar(pos, means, yerr=sds, fmt="none", ecolor="#222222", elinewidth=1.1, capsize=3.5, zorder=4)

    if subj and subj in df.columns and len(xlev) == 2:
        piv = df.pivot_table(index=subj, columns=x_col, values=y_col, aggfunc="mean").dropna(subset=xlev[:2])
        rng = np.random.default_rng(12)
        for s_id, row in piv.iterrows():
            y_a, y_b = row[xlev[0]], row[xlev[1]]
            # draw line between fixed x positions (slightly spread so overlapping lines visible)
            off = rng.uniform(-0.12, 0.12)
            ax.plot([1 + off, 2 + off], [y_a, y_b], color="#666666", lw=0.8, alpha=0.55, zorder=3)
            ax.scatter([1 + off, 2 + off], [y_a, y_b], s=18, color=[cols[0], cols[1]], edgecolor="white", lw=0.3, zorder=5)
        try:
            _, p = sps.wilcoxon(piv[xlev[0]], piv[xlev[1]])
        except Exception:
            p = 1.0
        top_y = max(np.max(vals_list[0]), np.max(vals_list[1])) + max(sds) * 1.5
        C.draw_bracket(ax, 1, 2, top_y, top_y * 0.03, f"Paired Wilcoxon P = {C.format_p(p)}", fontsize=8.5)
        ax.set_ylim(top=max(ax.get_ylim()[1], top_y * 1.18))
    ax.set_xticks(pos); ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def population_pyramid(data=None, age_col=None, group=None, value=None, palette=None, title=None, figsize=None, **params):
    """图9.19 金字塔图: population pyramid with two opposing horizontal bars."""
    if data is None:
        ages = ["0-14", "15-24", "25-34", "35-44", "45-54", "55-64", "65-74", "75+"]
        male = np.array([18.5, 15.2, 14.8, 12.4, 10.8, 8.6, 6.2, 3.4])
        female = np.array([17.8, 14.6, 14.2, 12.8, 11.6, 9.8, 7.8, 5.4])
        df = pd.DataFrame({"age": ages, "Male": male, "Female": female})
    else:
        df = C.load_table(data)
    non_num = [c for c in df.columns if c not in C.numeric_cols(df)]
    age_col = age_col or (non_num[0] if non_num else df.columns[0])
    ncols = [c for c in C.numeric_cols(df) if c != age_col][:2]
    # also support long format with group column (Male/Female) and value column
    if group and group in df.columns and value and value in df.columns:
        piv = df.pivot_table(index=age_col, columns=group, values=value, aggfunc="sum", sort=False)
        ncols = list(piv.columns)[:2]
        sub = piv
    else:
        sub = df
    c1_name = str(ncols[0]); c2_name = str(ncols[1])
    v1 = C.to_numeric(sub[ncols[0]]).values.astype(float)
    v2 = C.to_numeric(sub[ncols[1]]).values.astype(float)
    ages = [str(v) for v in sub[age_col].values]

    fig, ax = plt.subplots(figsize=figsize or (7.4, 5.4))
    c1, c2 = C.get_qualitative_colors(2, palette or "Paired")
    pos = np.arange(len(ages))
    ax.barh(pos, -v1, height=0.74, color=c1, edgecolor="white", lw=0.6, label=c1_name, zorder=3)
    ax.barh(pos, v2, height=0.74, color=c2, edgecolor="white", lw=0.6, label=c2_name, zorder=3)
    mx = max(v1.max(), v2.max())
    for p, a, b in zip(pos, v1, v2):
        ax.text(-a - mx * 0.015, p, f"{a:.1f}", ha="right", va="center", fontsize=7.5, color="#333333")
        ax.text(b + mx * 0.015, p, f"{b:.1f}", ha="left", va="center", fontsize=7.5, color="#333333")
        # age labels centered on zero line with white bbox so readable
        ax.text(0, p, str(a if False else ages[p]), ha="center", va="center", fontsize=8, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.85), zorder=6)
    ax.axvline(0, color="#333333", lw=0.8)
    ax.set_xlim(-mx * 1.24, mx * 1.24)
    ax.set_yticks([])  # central age labels used
    ax.set_xticks([-mx, -mx/2, 0, mx/2, mx])
    ax.set_xticklabels([f"{abs(v):.0f}" for v in ax.get_xticks()])
    ax.set_xlabel(params.get("x_label", "Percentage (%)") if False else params.get("x_label", "Population share (%)"))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.09), ncol=2, frameon=False, title="")
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    if title:
        ax.set_title(title, fontsize=10.5, pad=28)
    return fig


def alluvial_plot(data=None, cat_cols=None, palette=None, title=None, figsize=None, **params):
    """图9.20 冲积图 & 图9.21 多阶段分类冲积图: smooth Bezier alluvial flows between categorical axes."""
    if data is None:
        df = make_demo_data("alluvial")
        if params.get("n_axes", 2) == 2:
            df = df[["Baseline", "Response"]]
    else:
        df = C.load_table(data)
    if cat_cols:
        cols = [c for c in cat_cols if c in df.columns]
    else:
        # pick non-numeric categorical columns (exclude ID-like or numeric value columns)
        cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
        if len(cols) < 2:
            # try all columns with modest cardinality
            cols = [c for c in df.columns if df[c].nunique() <= 12][:3]
    max_axes = int(params.get("max_axes", len(cols)))
    cols = cols[:max_axes]
    if len(cols) < 2:
        raise ValueError("Alluvial plot needs >= 2 categorical columns (pass cat_cols=[...]).")

    df_sub = df[cols].dropna().copy()
    for c in cols:
        df_sub[c] = df_sub[c].astype(str)
    # stratum levels per axis (appearance order or sorted)
    strata_levels = {c: C.as_categories(df_sub[c]) for c in cols}
    K = len(cols)
    # count combinations
    grp_counts = df_sub.groupby(cols, sort=False).size().reset_index(name="n")
    combos = grp_counts[cols].values.tolist()
    weights = grp_counts["n"].values.astype(float)
    total_n = float(np.sum(weights))

    # compute cumulative y intervals for each stratum at each axis
    # Order strata by level list; flows stacked by combination lexicographic order
    gap = total_n * 0.025
    n_total_slots = max(len(strata_levels[c]) for c in cols)
    usable_h = 100.0
    stratum_scale = (usable_h - (len(strata_levels[cols[0]]) - 1) * 1.6) / max(1.0, max(len(strata_levels[c]) for c in cols))  # per axis independent scale!
    # Better: each axis has its own scale so strata fill the full height on every axis (standard ggalluvial fixed y scale uses common value scale:
    # all strata heights use the SAME data scale = sum of heights + gaps -> since total weight is the same on every axis, sum of stratum heights = total_n on every axis!
    # So all axes fill identical vertical height H!)
    gap_h = 1.6  # in plot y units (0..100)
    avail_h = 100.0 - (max(len(strata_levels[c]) for c in cols)) * gap_h
    # compute stratum rectangles (y_bottom, y_top) at each axis x
    axis_x = np.arange(K, dtype=float)
    stratum_boxes: Dict[Tuple[int, str], Tuple[float, float]] = {}
    for k, c in enumerate(cols):
        n_s = len(strata_levels[c])
        gap_h_k = min(1.8, 100.0 / (n_s * 8.0))
        avail_h_k = 100.0 - (n_s - 1) * gap_h_k
        scale_k = avail_h_k / total_n
        y_cur = 0.0
        for lv in strata_levels[c]:
            cnt_k = float((df_sub[c] == lv).sum())
            h_k = cnt_k * scale_k
            stratum_boxes[(k, lv)] = (y_cur, y_cur + h_k)
            y_cur += h_k + gap_h_k

    # Assign flow intervals within each stratum for each alluvium (combination)
    # Track offsets per (k, stratum_value)
    offsets = {key: box[0] for key, box in stratum_boxes.items()}
    intervals: List[List[Tuple[float, float]]] = [[] for _ in range(len(combos))]
    # order combos consistently by axis categories rank sequence to minimize crossings
    rank_maps = [{lv: i for i, lv in enumerate(strata_levels[c])} for c in cols]
    sorted_idx = sorted(range(len(combos)), key=lambda i: tuple(rank_maps[k][combos[i][k]] for k in range(K)))
    scale_per_k = []
    for k, c in enumerate(cols):
        n_s = len(strata_levels[c])
        gap_h_k = min(1.8, 100.0 / (n_s * 8.0))
        scale_per_k.append((100.0 - (n_s - 1) * gap_h_k) / total_n)

    for i in sorted_idx:
        combo = combos[i]
        w = weights[i]
        for k in range(K):
            key = (k, combo[k])
            y0 = offsets[key]
            h = w * scale_per_k[k]
            offsets[key] += h
            intervals[i].append((y0, y0 + h))

    fig, ax = plt.subplots(figsize=figsize or (max(7.5, K * 2.3), 6.2))
    color_by_axis = int(params.get("color_by_axis", 0))
    colors_for_l0 = C.get_qualitative_colors(len(strata_levels[cols[color_by_axis]]), palette or "Set2")
    l0_color_map = {lv: colors_for_l0[i] for i, lv in enumerate(strata_levels[cols[color_by_axis]])}
    w_box = float(params.get("stratum_width", 0.30))

    for i, combo in enumerate(combos):
        base_col = l0_color_map[combo[color_by_axis]]
        for k in range(K - 1):
            x0 = axis_x[k] + w_box / 2.0
            x1 = axis_x[k + 1] - w_box / 2.0
            y0_top, y0_bot = intervals[i][k][1], intervals[i][k][0]
            y1_top, y1_bot = intervals[i][k + 1][1], intervals[i][k + 1][0]
            xm = (x0 + x1) / 2.0
            verts = [
                (x0, y0_bot), (xm, y0_bot), (xm, y1_bot), (x1, y1_bot),
                (x1, y1_top), (xm, y1_top), (xm, y0_top), (x0, y0_top), (x0, y0_bot),
            ]
            codes = [
                MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
                MplPath.LINETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CLOSEPOLY,
            ]
            ax.add_patch(PathPatch(MplPath(verts, codes), facecolor=base_col, edgecolor="none", alpha=0.62, zorder=2))

    # Draw strata boxes on top of flow ends (like geom_stratum)
    stratum_fill = params.get("stratum_color", "#FFFFFF")
    for k, c in enumerate(cols):
        for lv in strata_levels[c]:
            y0, y1 = stratum_boxes[(k, lv)]
            ax.add_patch(Rectangle((axis_x[k] - w_box / 2.0, y0), w_box, y1 - y0,
                                   facecolor=stratum_fill, edgecolor="#333333", lw=0.9, zorder=4))
            # label inside stratum (or above/below if narrow)
            cnt_lv = int((df_sub[c] == lv).sum())
            h_rel = y1 - y0
            import textwrap as _tw
            label_txt = _tw.fill(str(lv), 8) if len(str(lv)) > 8 else str(lv)
            if h_rel >= 8.0:
                ax.text(axis_x[k], (y0 + y1) / 2.0, f"{label_txt}\n({cnt_lv})", ha="center", va="center",
                        fontsize=7.2, fontweight="bold", color="#222222", zorder=5, linespacing=1.2)
            else:
                ax.text(axis_x[k], (y0 + y1) / 2.0, label_txt.split("\n")[0], ha="center", va="center", fontsize=6.8, color="#222222", zorder=5)
        # axis title below strata
        ax.text(axis_x[k], -4.2, str(c), ha="center", va="top", fontsize=10, fontweight="bold", color="#1A2B3C")

    ax.set_xlim(-0.45, K - 1 + 0.45)
    ax.set_ylim(-10, 103)
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=11, pad=6)
    return fig


def clustered_stacked_bar(data=None, group=None, category=None, value=None, palette=None, title=None, figsize=None, **params):
    """图9.22 聚类堆砌柱状图: left dendrogram clustering bars by composition + right ordered stacked bars."""
    df = get_demo("cat_value", data) if data is not None else make_demo_data("alluvial")
    if data is None:
        # generate 12 samples x 5 types composition
        rng = np.random.default_rng(5)
        samples = [f"Sample {i+1:02d}" for i in range(14)]
        types = ["Type A", "Type B", "Type C", "Type D", "Type E"]
        profiles = []
        for i in range(14):
            mu = np.array([0.5, 0.3, 0.1, 0.05, 0.05]) if i < 5 else (np.array([0.1, 0.15, 0.5, 0.15, 0.1]) if i < 10 else np.array([0.1, 0.1, 0.1, 0.3, 0.4]))
            v = rng.dirichlet(mu * 18) * 100
            profiles.append(v)
        mat = pd.DataFrame(np.round(profiles, 2), index=samples, columns=types)
    else:
        # build matrix from wide numeric columns or tidy group/category/value
        raw = C.load_table(data)
        if category and category in raw.columns and group and group in raw.columns and value and value in raw.columns:
            mat = raw.pivot_table(index=category, columns=group, values=value, aggfunc="sum", fill_value=0, sort=False)
        else:
            ncols = C.numeric_cols(raw)
            if len(ncols) >= 2 and len(raw) >= 3:
                id_c = next((c for c in raw.columns if c not in ncols), None)
                mat = raw[ncols].copy()
                if id_c:
                    mat.index = raw[id_c].astype(str)
                else:
                    mat.index = [f"Row {i+1}" for i in range(len(mat))]
                mat.columns = [str(c) for c in mat.columns]
            else:
                raise ValueError("Provide wide numeric composition columns or tidy category/group/value columns.")

    M = mat.values.astype(float)
    row_sums = M.sum(axis=1, keepdims=True) + 1e-12
    prop = M / row_sums  # composition proportions for clustering
    Z = linkage(pdist(prop, metric="euclidean"), method="average")
    dn = dendrogram(Z, no_plot=True)
    order = dn["leaves"]
    labels_ord = [str(mat.index[i]) for i in order]
    prop_ord = prop[order]

    fig = plt.figure(figsize=figsize or (8.6, max(5.0, len(mat) * 0.38 + 1.8)))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.5, 4.5], wspace=0.04, left=0.12, right=0.84, top=0.88, bottom=0.12)
    ax_tree = fig.add_subplot(gs[0])
    ax_bar = fig.add_subplot(gs[1], sharey=ax_tree)

    dendrogram(Z, ax=ax_tree, orientation="left", color_threshold=0, above_threshold_color="#444444", link_color_func=lambda _: "#444444")
    ax_tree.set_ylim(len(mat) * 10, 0)  # inverted once; ax_bar shares y via sharey
    ax_tree.set_xticks([]); ax_tree.set_yticks([])
    for sp in ax_tree.spines.values():
        sp.set_visible(False)

    # Bar positions matching dendrogram leaf centers (leaf k at y=10*k+5 counting from bottom; inverted y puts leaf 0 near top)
    # For orientation='left' dendrogram leaves go from bottom (y=5) to top (y=10*(N-1)+5); with ylim(N*10,0) leaf 0 is at bottom!
    # So reverse order of rows so first leaf in dendrogram leaf order sits at top (y smallest): invert via y_pos descending
    y_pos = (len(mat) - 1 - np.arange(len(mat))) * 10 + 5  # top leaf gets largest y? With ylim(N*10,0) smaller y is top!
    # Careful: dendrogram leaf order index 0 is at y=5 (bottom with ylim(N*10,0)); order dendrogram no_plot leaves are in display bottom->top order.
    # Let's simply set ylim(0, N*10) without inversion (leaf 0 at bottom, labels match y_pos = i*10+5):
    ax_tree.set_ylim(0, len(mat) * 10)
    y_pos = np.arange(len(mat)) * 10 + 5
    ax_bar.set_ylim(0, len(mat) * 10)

    types_cols = C.get_qualitative_colors(mat.shape[1], palette or "Dark2")
    left = np.zeros(len(mat))
    for j, col_name in enumerate(mat.columns):
        vals = prop_ord[:, j] * 100.0
        ax_bar.barh(y_pos, vals, left=left, height=7.2, color=types_cols[j], edgecolor="white", lw=0.5, label=str(col_name), zorder=3)
        left += vals
    ax_bar.set_yticks([])  # labels drawn in clean left margin via ax_tree y ticks on outer left
    ax_tree.set_yticks(y_pos)
    ax_tree.set_yticklabels(labels_ord, fontsize=7.5)
    ax_tree.tick_params(axis="y", length=0, pad=4)
    ax_tree.spines["left"].set_visible(True)
    ax_tree.spines["left"].set_color("#CCCCCC")
    ax_bar.set_xlim(0, 100)
    ax_bar.set_xlabel("Relative composition (%)")
    ax_bar.spines["top"].set_visible(False); ax_bar.spines["right"].set_visible(False)
    ax_bar.legend(title="Component", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False)
    if title:
        fig.suptitle(title, fontsize=11, y=0.96)
    return fig


def annotated_stacked_bar(data=None, palette=None, title=None, figsize=None, **params):
    """图9.23 多重注释堆砌柱状图: stacked composition bars + multi-track group annotation strips on top."""
    rng = np.random.default_rng(17)
    n_s = 16
    cats = [f"Sample_{i+1}" for i in range(n_s)]
    comp_cols = ["Cluster A", "Cluster B", "Cluster C", "Cluster D"]
    if data is not None:
        mat_df = C.to_matrix(data)
        M = mat_df.values.astype(float)
        cats = [str(c) for c in mat_df.index]
        comp_cols = [str(c) for c in mat_df.columns]
        n_s = len(cats)
        pct = M / (M.sum(axis=1, keepdims=True) + 1e-12) * 100
    else:
        P = np.array([rng.dirichlet(np.array([6, 3, 2, 2]) if i < 8 else np.array([2, 3, 6, 3])) for i in range(n_s)])
        pct = P * 100.0

    t1 = ["Group 1"] * (n_s // 2) + ["Group 2"] * (n_s - n_s // 2)
    t2 = ["High"] * 4 + ["Mid"] * 4 + ["High"] * 4 + ["Low"] * (n_s - 12)

    fig = plt.figure(figsize=figsize or (8.8, 5.8))
    gs = fig.add_gridspec(3, 2, width_ratios=[1.0, 0.16], height_ratios=[0.045, 0.045, 1.0],
                          hspace=0.035, wspace=0.04, left=0.10, right=0.97, top=0.91, bottom=0.14)
    ax_t1 = fig.add_subplot(gs[0, 0])
    ax_t2 = fig.add_subplot(gs[1, 0])
    ax_bar = fig.add_subplot(gs[2, 0], sharex=ax_t1)
    ax_leg = fig.add_subplot(gs[1:, 1])

    cols = C.get_qualitative_colors(len(comp_cols), palette or "Set2")
    bottom = np.zeros(n_s)
    xs = np.arange(n_s)
    for j, cn in enumerate(comp_cols):
        ax_bar.bar(xs, pct[:, j], bottom=bottom, width=0.85, color=cols[j], edgecolor="white", lw=0.5, label=str(cn), zorder=3)
        bottom += pct[:, j]
    ax_bar.set_ylim(0, 100)
    ax_bar.set_xticks(xs); ax_bar.set_xticklabels(cats, rotation=45, ha="right", fontsize=8)
    ax_bar.set_ylabel("Relative abundance (%)")
    ax_bar.set_yticks([0, 25, 50, 75, 100])

    # top tracks in exact shared x coordinates
    tr1_cols = ["#E64B35" if v == "Group 1" else "#3C5488" for v in t1]
    tr2_cols = ["#00A087" if v == "High" else ("#F39B7F" if v == "Mid" else "#BFBFBF") for v in t2]
    for ax_t, c_arr, ylabel_t in [(ax_t1, tr1_cols, "Group"), (ax_t2, tr2_cols, "Grade")]:
        ax_t.set_xlim(-0.5, n_s - 0.5); ax_t.set_ylim(0, 1)
        for i in range(n_s):
            ax_t.add_patch(Rectangle((i - 0.5, 0), 1, 1, facecolor=c_arr[i], edgecolor="white", lw=0.5))
        ax_t.set_xticks([]); ax_t.set_yticks([])
        for sp in ax_t.spines.values():
            sp.set_visible(False)
        ax_t.text(-0.8, 0.5, ylabel_t, ha="right", va="center", fontsize=7.5, fontweight="bold")

    ax_leg.axis("off")
    # legends via matplotlib figure legends outside right of ax_bar
    leg1 = ax_bar.legend(title="Stack components", loc="upper left", bbox_to_anchor=(1.03, 1.0), frameon=False, fontsize=7.5)
    ax_bar.add_artist(leg1)
    # draw compact color notes in ax_leg using handles? use legend proxies via invisible handles
    h_t1 = [Line2D([0], [0], marker="s", color="none", markerfacecolor=c, markersize=7, label=l) for c, l in [("#E64B35", "Group 1"), ("#3C5488", "Group 2")]]
    h_t2 = [Line2D([0], [0], marker="s", color="none", markerfacecolor=c, markersize=7, label=l) for c, l in [("#00A087", "High"), ("#F39B7F", "Mid"), ("#BFBFBF", "Low")]]
    lg2 = fig.legend(handles=h_t1, title="Group track", loc="lower left", bbox_to_anchor=(0.80, 0.45), frameon=False, fontsize=7)
    fig.legend(handles=h_t2, title="Grade track", loc="lower left", bbox_to_anchor=(0.80, 0.22), frameon=False, fontsize=7)
    if title:
        fig.suptitle(title, fontsize=11, y=0.98)
    return fig


def rounded_stacked_bar(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.24 圆角分段柱状图 (ggchicklet geom_chicklet equivalent with rounded FancyBboxPatch segments)."""
    rng = np.random.default_rng(28)
    cats = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta"]
    seg_names = ["S1", "S2", "S3"]
    if data is None:
        vals_mat = rng.uniform(4, 15, (len(cats), len(seg_names))) * np.array([[1.4, 1.0, 0.6], [1.0, 1.3, 0.8], [0.8, 1.2, 1.5], [1.2, 0.9, 1.1], [1.3, 1.1, 0.7], [0.9, 1.4, 0.9]])
        xlev = cats; glev = seg_names
    else:
        df = C.load_table(data)
        x_col, y_col, g_col = _resolve_cat_y_g(df, x, y, group, prefer_x="category")
        xlev = C.as_categories(df[x_col]); glev = C.as_categories(df[g_col]) if g_col else [str(c) for c in C.numeric_cols(df)[:3]]
        vals_mat = np.zeros((len(xlev), len(glev)))
        for i, xv in enumerate(xlev):
            for j, gv in enumerate(glev):
                if g_col:
                    vals_mat[i, j] = C.to_numeric(df.loc[(df[x_col] == xv) & (df[g_col] == gv), y_col]).sum()
                else:
                    vals_mat[i, j] = float(df.loc[df[x_col] == xv, gv].iloc[0])

    fig, ax = plt.subplots(figsize=figsize or (6.6, 4.8))
    cols = C.get_qualitative_colors(len(glev), palette or "Set2")
    total_max = float(np.max(vals_mat.sum(axis=1)))
    # compute rounding radius proportional to y unit and bar width
    width = 0.64
    rad = 0.085
    sep = total_max * 0.014
    for i, xv in enumerate(xlev):
        y_cur = 0.0
        for j, gv in enumerate(glev):
            h = vals_mat[i, j]
            if h <= 0:
                continue
            # inset slightly to create chicklet separation
            y0 = y_cur + sep * 0.5
            hh = max(0.05, h - sep)
            fb = FancyBboxPatch((i - width / 2.0, y0), width, hh,
                                boxstyle=f"round,pad=0,rounding_size={rad}",
                                facecolor=cols[j], edgecolor="white", lw=0.6, zorder=3,
                                mutation_aspect=1.0 / (total_max * 1.2 / 6.0))  # keep corner radius visually balanced
            ax.add_patch(fb)
            y_cur += h
        ax.text(i, y_cur + total_max * 0.015, f"{y_cur:.0f}", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_xlim(-0.6, len(xlev) - 0.4)
    ax.set_ylim(0, total_max * 1.14)
    ax.set_xticks(range(len(xlev))); ax.set_xticklabels([str(v) for v in xlev], fontsize=8.5)
    ax.set_xlabel(x if x else "Category")
    ax.set_ylabel(y if y else "Value")
    handles = [Rectangle((0, 0), 1, 1, facecolor=cols[j], label=str(g)) for j, g in enumerate(glev)]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def ring_bar(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.25 环状柱状图: polar sector bars (geom_col + coord_polar) with textpath arc labels outside."""
    df = get_demo("cat_value", data)
    x_col, y_col, _ = _resolve_cat_y_g(df, x, y, None, prefer_x="category")
    xlev = C.as_categories(df[x_col])
    vals = np.array([C.to_numeric(df.loc[df[x_col] == c, y_col]).mean() for c in xlev], dtype=float)
    vals = np.clip(vals, 0, None)
    n = len(xlev)
    cols = C.get_qualitative_colors(n, palette or "Set2")

    fig, ax = plt.subplots(figsize=figsize or (7.8, 7.4))
    v_max = float(np.max(vals)) or 1.0
    # map values to inner-to-outer radius (start small inner radius like ggplot2 geom_col + coord_polar with ylim starting negative)
    r_min = v_max * 0.25
    r_scale = (v_max * 1.2) / v_max  # outer bar at r_max*1.45
    r_outer_max = v_max * 1.55
    span_deg = 330.0  # small 30 degree gap for polar bars (like coord_polar with expand)
    start_east_deg = 90.0 + span_deg / 2.0  # top-left going clockwise
    step = span_deg / n
    # concentric reference circles
    for frac in (0.25, 0.5, 0.75, 1.0):
        rr = r_min + (r_outer_max - r_min) * frac
        ax.add_patch(Circle((0, 0), rr, facecolor="none", edgecolor="#E2E6EA", lw=0.7, zorder=1))
        ax.text(0, rr + v_max * 0.012, f"{v_max * frac:.0f}", ha="center", fontsize=6.5, color="#888888")

    ring_arc_labels = []
    for i in range(n):
        ang_center_east = 90.0 - (i + 0.5) * step  # clockwise from North-ish start
        half_w_deg = step * 0.40
        r_out = r_min + (vals[i] / v_max) * (r_outer_max - r_min)
        col = cols[i % len(cols)]
        ax.add_patch(Wedge((0, 0), r_out, ang_center_east - half_w_deg, ang_center_east + half_w_deg, width=r_out - 0.5,
                           facecolor=col, edgecolor="white", lw=0.6, alpha=0.9, zorder=3))
        # value label at outer end (radial orientation)
        out_deg = ang_center_east
        norm_out = ((out_deg + 180) % 360) - 180
        if -90 <= norm_out <= 90:
            rot, ha = norm_out, "left"
        else:
            rot = norm_out + 180 if norm_out < 0 else norm_out - 180
            ha = "right"
        from .recipes_heatmaps import _polar_xy, _radial_label_params
        # helper _polar_xy expects clockwise from North -> convert east angle: th_clock = 90 - out_deg
        th_clock = 90.0 - out_deg
        rot_r, ha_r = _radial_label_params(th_clock)
        vx, vy = _polar_xy(r_out + v_max * 0.04, th_clock)
        ax.text(vx, vy, f"{vals[i]:.1f}", rotation=rot_r, rotation_mode="anchor", ha=ha_r, va="center", fontsize=7, fontweight="bold", color="#333333")
        # curved category label along arc outside bars
        ring_arc_labels.append((r_outer_max + v_max * 0.14, ang_center_east, str(xlev[i])))

    ax.add_patch(Circle((0, 0), r_min * 0.95, facecolor="white", edgecolor="#EEEEEE", lw=1.0, zorder=4))
    ax.text(0, 0, f"Mean\n{np.mean(vals):.1f}", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#2C3E50", zorder=5, linespacing=1.2)
    lim = r_outer_max + v_max * 0.38
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
    ax.set_aspect("equal"); ax.axis("off")
    for r_l, a_l, txt_l in ring_arc_labels:
        _arc_text(ax, r_l, a_l, txt_l, fontsize=8.5, fontweight="bold", color="#222222")
    if title:
        ax.set_title(title, fontsize=11, pad=4)
    return fig


def nightingale(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.26 南丁格尔图 (Coxcomb / Nightingale rose chart: equal-angle sectors with radius proportional to value)."""
    if data is None:
        cats = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        vals = np.array([22, 26, 35, 42, 48, 56, 64, 61, 52, 44, 33, 25], dtype=float)
        df = pd.DataFrame({"category": cats, "value": vals})
    else:
        df = get_demo("cat_value", data)
    x_col, y_col, _ = _resolve_cat_y_g(df, x, y, None, prefer_x="category")
    xlev = C.as_categories(df[x_col])[:int(params.get("max_sectors", 12))]
    vals = np.array([C.to_numeric(df.loc[df[x_col] == c, y_col]).mean() for c in xlev], dtype=float)
    vals = np.clip(vals, 0, None)
    n = len(xlev)
    cols = C.get_qualitative_colors(n, palette or "Set2")
    v_max = float(np.max(vals)) or 1.0
    r0 = v_max * 0.06  # tiny inner hole like coxcomb origin

    fig = plt.figure(figsize=figsize or (8.6, 5.4))
    ax = fig.add_subplot(121, projection="polar")
    # Draw on polar axes using bar patches (matplotlib polar bar handles wedges cleanly & uniformly)
    theta = np.linspace(0, 2 * np.pi, n, endpoint=False) + math.pi / 2.0
    width = 2 * np.pi / n * 0.98
    for i in range(n):
        # Nightingale uses radius^2 ∝ value for equal area or radius ∝ value? Book uses geom_col + coord_polar -> height = value mapped from r_min
        # In coxcomb, area proportional to value (radius ∝ sqrt(value)) is classic Florence Nightingale; offer both via radius_mode
        if params.get("radius_mode", "value") == "area":
            rr = r0 + math.sqrt(vals[i] / v_max) * (v_max * 0.92)
        else:
            rr = r0 + vals[i]  # geom_col + coord_polar behavior: y value maps to radius
        r_plot = rr if params.get("radius_mode") == "value" else rr
        # scale to nice ring radius (0..12 units)
        r_disp = 1.0 + (vals[i] / v_max) * 10.0
        ax.bar(theta[i], r_disp, width=width, bottom=0.5, color=cols[i], edgecolor="white", lw=1.2, alpha=0.88, zorder=3)
        deg = math.degrees(theta[i]) % 360
        # labels outside in Cartesian-like orientation on polar axes
        ax.text(theta[i], r_disp + 1.0, str(xlev[i]), ha="center", va="center", fontsize=8, fontweight="bold")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_ylim(0, 14.5)
    ax.set_yticks([]); ax.set_xticks([])
    ax.spines["polar"].set_visible(False)
    ax.grid(False)

    # Right legend with exact values
    ax2 = fig.add_subplot(122)
    ax2.axis("off")
    handles = [Rectangle((0, 0), 1, 1, facecolor=cols[i], alpha=0.88, label=f"{xlev[i]}: {vals[i]:.1f}") for i in range(n)]
    ax2.legend(handles=handles, title=y_col or "Value", loc="center left", frameon=False, fontsize=8.5, labelspacing=1.1)
    if title:
        fig.suptitle(title, fontsize=11, y=0.97)
    return fig


def bar_fit_eq(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图9.27 柱状图添加拟合曲线与回归方程: mean bars + fitted line (lm/loess) + equation & R² box."""
    df = get_demo("cat_value", data)
    x_col, y_col, _ = _resolve_cat_y_g(df, x, y, None, prefer_x="category")
    xlev = C.as_categories(df[x_col])
    means = np.array([C.to_numeric(df.loc[df[x_col] == c, y_col]).mean() for c in xlev])
    sds = np.array([C.to_numeric(df.loc[df[x_col] == c, y_col]).std(ddof=1) for c in xlev])
    # numeric x positions 1..n
    xn = np.arange(1, len(xlev) + 1, dtype=float)

    fig, ax = plt.subplots(figsize=figsize or (6.4, 4.8))
    col_bar = C.get_qualitative_colors(1, palette)[0]
    col_line = "#E64B35"
    ax.bar(xn, means, width=0.6, color=col_bar, alpha=0.5, edgecolor="#3B6E9F", lw=0.9, label=f"{y_col} mean", zorder=2)
    ax.errorbar(xn, means, yerr=sds, fmt="none", ecolor="#555555", elinewidth=1.0, capsize=3, zorder=3)
    xg = np.linspace(xn.min(), xn.max(), 120)
    method = params.get("method", "linear")
    if method == "loess":
        yg = loess_predict(xn, means, span=0.6)[1]
        ax.plot(xg, yg, color=col_line, lw=2.2, label="Fitted curve (loess)", zorder=4)
    else:
        ols = ols_stats(xn, means, 1)
        yg = ols["beta"][0] + ols["beta"][1] * xg
        ax.plot(xg, yg, color=col_line, lw=2.2, label="Fitted line (lm)", zorder=4)
        p_txt = "< 0.001" if ols["p"] < 0.001 else f"= {ols['p']:.3f}"
        ax.text(0.05, 0.95, f"y = {ols['beta'][1]:.2f}x + {ols['beta'][0]:.2f}\n$R^2$ = {ols['r2']:.3f},  P {p_txt}",
                transform=ax.transAxes, va="top", fontsize=9, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.35", fc="#FFF8F0", ec="#E64B35", lw=0.8))
    ax.set_xticks(xn); ax.set_xticklabels([str(v) for v in xlev], rotation=20, ha="right", fontsize=8)
    ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    ax.legend(loc="lower right", frameon=True, framealpha=0.9)
    ax.set_ylim(min(0, ax.get_ylim()[0]), ax.get_ylim()[1] * 1.08)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def area_plot(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, mode="stacked", **params):
    """Chapter 9.22 area charts: stacked, faceted, percent, time-series gradient, line_area."""
    if mode == "timeseries":
        df = get_demo("time_series", data)
        x_col = x or ("date" if "date" in df.columns else ("time" if "time" in df.columns else df.columns[0]))
        y_col = y or ("y" if "y" in df.columns else "value")
        fig, ax = plt.subplots(figsize=figsize or (7.4, 4.4))
        is_dt = np.issubdtype(np.asarray(df[x_col]).dtype, np.datetime64)
        xv_plot = pd.to_datetime(df[x_col]) if is_dt else C.to_numeric(df[x_col]).values
        yv = C.to_numeric(df[y_col]).values.astype(float)
        ax.plot(xv_plot, yv, color="#2B6CB0", lw=1.6, zorder=4)
        base = min(0.0, float(np.min(yv)))
        top = float(np.max(yv)) * 1.05
        x_nums = mpl.dates.date2num(pd.to_datetime(df[x_col])) if is_dt else np.asarray(xv_plot, dtype=float)
        from matplotlib.patches import Polygon as MplPoly
        poly2 = MplPoly(np.column_stack([np.concatenate([x_nums, x_nums[::-1]]), np.concatenate([yv, np.full_like(yv, base)])]),
                        closed=True, facecolor="none", edgecolor="none")
        ax.add_patch(poly2)
        grad = np.linspace(0, 1, 256).reshape(-1, 1)
        cm = C.get_colormap(palette or "Blues", "sequential")
        im = ax.imshow(grad, extent=[float(np.min(x_nums)), float(np.max(x_nums)), base, top], aspect="auto", origin="lower", cmap=cm, zorder=1)
        im.set_clip_path(poly2)
        ax.set_xlim(float(np.min(x_nums)), float(np.max(x_nums)))
        ax.set_ylim(base, top)
        ax.set_xlabel(x_col); ax.set_ylabel(y_col)
        fig.autofmt_xdate()
        if title:
            ax.set_title(title, fontsize=10.5)
        return fig

    if mode == "line_area":
        # Line + area combination (图9.33 折线面积图): bold trend lines with translucent area fill + endpoint markers
        df = get_demo("time", data)
        x_col = x or ("time" if "time" in df.columns else C.numeric_cols(df)[0])
        y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[1])
        g_col = group or ("group" if "group" in df.columns else None)
        fig, ax = plt.subplots(figsize=figsize or (8.0, 4.8))
        gs, cmap_g = C.groups_and_colors(df, g_col, palette or "NPG")
        for i_g, (g_v, col_g) in enumerate(cmap_g.items() if g_col else [(None, "#3360A7")]):
            sub_g = df if g_v is None else df[df[g_col] == g_v]
            g_agg = sub_g.groupby(x_col)[y_col].mean().sort_index()
            xv_g = np.array([float(v) for v in g_agg.index]) if not np.issubdtype(g_agg.index.dtype, np.datetime64) else np.arange(len(g_agg))
            if np.issubdtype(g_agg.index.dtype, np.datetime64) or isinstance(g_agg.index[0], (pd.Timestamp, str)):
                xv_plot = g_agg.index
                xv_fill = mpl.dates.date2num(pd.to_datetime(g_agg.index)) if np.issubdtype(np.asarray(g_agg.index).dtype, np.datetime64) else g_agg.index
            else:
                xv_plot = g_agg.index.values
            yv_g = g_agg.values.astype(float)
            # if string x categories, plot on integer positions with labels
            if isinstance(xv_plot[0], str):
                x_pos = np.arange(len(xv_plot))
                ax.fill_between(x_pos, 0, yv_g, color=col_g, alpha=0.18, zorder=1)
                ax.plot(x_pos, yv_g, color=col_g, lw=2.2, marker="o", markersize=5, label=str(g_v), zorder=3)
                ax.set_xticks(x_pos); ax.set_xticklabels(xv_plot, fontsize=8)
            else:
                ax.fill_between(xv_plot, 0, yv_g, color=col_g, alpha=0.18, zorder=1)
                ax.plot(xv_plot, yv_g, color=col_g, lw=2.2, marker="o", markersize=4.5, label=str(g_v) if g_v is not None else None, zorder=3)
        ax.set_xlabel(x_col); ax.set_ylabel(y_col)
        if g_col:
            ax.legend(title=g_col, loc="best", frameon=False)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        if title:
            ax.set_title(title, fontsize=10.5)
        return fig

    df = get_demo("time", data)
    x_col = x or ("time" if "time" in df.columns else C.numeric_cols(df)[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[1])
    g_col = group or ("group" if "group" in df.columns else None)

    if mode == "facet":
        if g_col is None:
            cat_c = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
            g_col = cat_c[0] if cat_c else df.columns[-1]
        glev = C.as_categories(df[g_col])
        ncol = min(3, len(glev))
        nrow = int(math.ceil(len(glev) / ncol))
        fig, axes = plt.subplots(nrow, ncol, figsize=figsize or (max(8.0, ncol * 3.4), max(3.6, nrow * 2.8)), squeeze=False)
        cols = C.get_qualitative_colors(len(glev), palette)
        for i, g in enumerate(glev):
            a = axes.ravel()[i]
            sub = df[df[g_col] == g].groupby(x_col, sort=False)[y_col].mean().reset_index().sort_values(x_col)
            xv, yv = sub[x_col].values, C.to_numeric(sub[y_col]).values
            a.fill_between(xv, 0, yv, color=cols[i % len(cols)], alpha=0.55, zorder=2)
            a.plot(xv, yv, color=cols[i % len(cols)], lw=1.2, zorder=3)
            draw_strip(a, str(g), position="top")
            a.set_ylim(0, max(yv) * 1.2 if len(yv) else 1)
            a.set_xlabel(x_col if i >= (nrow - 1) * ncol else "", fontsize=8)
            a.tick_params(labelsize=7)
        for j in range(len(glev), nrow * ncol):
            axes.ravel()[j].axis("off")
        fig.subplots_adjust(hspace=0.55, wspace=0.25, top=0.91)
        if title:
            fig.suptitle(title, fontsize=11)
        return fig

    # stacked or percent: aggregate by x & group
    xlev = sorted(pd.unique(C.to_numeric(df[x_col]) if pd.api.types.is_numeric_dtype(df[x_col]) else df[x_col]))
    glev = C.as_categories(df[g_col]) if g_col else [str(c) for c in C.numeric_cols(df)[:4]]
    mat = np.zeros((len(glev), len(xlev)))
    for j, g in enumerate(glev):
        for i, xv in enumerate(xlev):
            sub = df[(df[x_col] == xv) & ((df[g_col] == g) if g_col else True)]
            mat[j, i] = float(C.to_numeric(sub[y_col]).mean()) if g_col else float(C.to_numeric(sub[y_col]).mean())
    if mode == "percent":
        mat = mat / (mat.sum(axis=0, keepdims=True) + 1e-12) * 100.0

    fig, ax = plt.subplots(figsize=figsize or (7.2, 4.8))
    cols = C.get_qualitative_colors(len(glev), palette or "Set2")
    xp = np.array(xlev, dtype=float) if np.issubdtype(np.array(xlev).dtype, np.number) else np.arange(len(xlev))
    ax.stackplot(xp, mat, labels=[str(g) for g in glev], colors=cols, alpha=0.88, edgecolor="white", lw=0.4)
    ax.set_xlabel(x_col)
    ax.set_ylabel("Percentage (%)" if mode == "percent" else y_col)
    ax.set_xlim(min(xp), max(xp))
    ax.legend(title=g_col, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def horizon_plot(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.34 地平线图 (ggstream geom_horizon style): multi-band horizon slices mirrored above baseline."""
    if data is None:
        rng = np.random.default_rng(22)
        t = np.linspace(0, 100, 260)
        rows = []
        for i, name in enumerate(["Signal A", "Signal B", "Signal C", "Signal D", "Signal E"]):
            wave = 8 * np.sin(t / (7 + i)) + 5 * np.sin(t / 2.7 + i * 1.3) + np.cumsum(rng.normal(0, 0.45, len(t)))
            wave = wave - np.mean(wave)
            for ti, vi in zip(t, wave):
                rows.append((ti, vi, name))
        df = pd.DataFrame(rows, columns=["time", "value", "series"])
    else:
        df = C.load_table(data)
    x_col = x or ("time" if "time" in df.columns else df.columns[0])
    y_col = y or next((c for c in ["value", "y"] if c in df.columns and c != x_col), C.numeric_cols(df)[1])
    s_col = group or next((c for c in ["series", "group", "id"] if c in df.columns and c != x_col), None)
    series_list = C.as_categories(df[s_col]) if s_col else [None]
    n_bands = int(params.get("n_bands", 4))
    # Positive bands in blue gradient, negative mirrored upward in red/orange tones (classic Mirrored horizon)
    pos_cols = ["#C6DBEF", "#9ECAE1", "#6BAED6", "#2171B5"][:n_bands]
    neg_cols = ["#FCBBA1", "#FC9272", "#FB6A4A", "#CB181D"][:n_bands]
    if palette:
        pal_c = C.get_colormap(palette, "sequential")
        pos_cols = [C.rgb_to_hex(np.array(pal_c(0.3 + 0.16 * i)[:3])) for i in range(n_bands)]

    fig, axes = plt.subplots(len(series_list), 1, figsize=figsize or (9.0, max(4.8, len(series_list) * 1.25)),
                             sharex=True, squeeze=False)
    for si, s_name in enumerate(series_list):
        ax = axes[si, 0]
        sub = df if s_name is None else df[df[s_col] == s_name]
        sub = sub.sort_values(x_col)
        xv = C.to_numeric(sub[x_col]).values
        yv = C.to_numeric(sub[y_col]).values
        # compute band step from positive and negative maxima
        max_pos = max(float(np.max(yv)), 1e-6)
        min_neg = min(float(np.min(yv)), -1e-6)
        step_pos = max_pos / n_bands
        step_neg = abs(min_neg) / n_bands
        # Positive horizon bands stacked upward
        for b in range(n_bands):
            lo_b = b * step_pos
            hi_b = (b + 1) * step_pos
            # draw horizontal band [lo_b, hi_b] filled wherever yv > lo_b
            band_mask = yv >= lo_b
            ax.fill_between(xv, lo_b, np.minimum(yv, hi_b), where=band_mask, color=pos_cols[b], interpolate=True, lw=0, zorder=2)
        # Negative horizon mirrored above 0 (folded upward: value -yv in bands [lo, hi] placed at [0, ...])
        for b in range(n_bands):
            lo_b = b * step_neg
            hi_b = (b + 1) * step_neg
            neg_v = -yv
            ax.fill_between(xv, 0.0, np.minimum(neg_v, hi_b), where=(neg_v >= lo_b), color=neg_cols[b], interpolate=True, lw=0, zorder=3, alpha=0.92)
        ax.axhline(0, color="#333333", lw=0.7)
        ax.set_ylim(0, max(step_pos * n_bands * 1.05, step_neg * n_bands * 1.05))
        ax.set_yticks([])
        ax.set_ylabel(str(s_name)[:10] if s_name is not None else y_col, rotation=0, ha="right", va="center", fontsize=8, fontweight="bold", labelpad=14)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
    axes[-1, 0].set_xlabel(x_col)
    fig.subplots_adjust(hspace=0.18, left=0.14, right=0.97, top=0.92, bottom=0.1)
    # Legend explaining blue positive vs red negative mirrored bands
    handles = [
        Line2D([0], [0], color=pos_cols[-1], lw=6, label=f"Positive (up to +{step_pos*n_bands:.1f})"),
        Line2D([0], [0], color=neg_cols[-1], lw=6, label=f"Negative mirrored (down to {min_neg:.1f})"),
    ]
    fig.legend(handles=handles, loc="upper right", ncol=2, frameon=False, fontsize=7.5, bbox_to_anchor=(0.97, 0.995))
    if title:
        fig.suptitle(title, fontsize=11, y=0.995)
    return fig


def ridgeline_plot(data=None, x=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.35 山脊图 (ggridges geom_density_ridges style): overlapping KDE filled ridges."""
    df = get_demo("group_value", data)
    val_col = x if (x and x in df.columns and pd.api.types.is_numeric_dtype(df[x])) else y_or_default(df)
    g_col = group or ("group" if "group" in df.columns else df.columns[0])
    glev = C.as_categories(df[g_col])
    # sort groups by mean value (classic ridgeline ordering)
    means = {g: float(C.to_numeric(df.loc[df[g_col] == g, val_col]).mean()) for g in glev}
    if params.get("sort_by_mean", True):
        glev = sorted(glev, key=means.get)

    fig, ax = plt.subplots(figsize=figsize or (7.6, max(4.6, len(glev) * 0.68 + 1.5)))
    cols = C.get_qualitative_colors(len(glev), palette or "Set2")
    vals_all = C.to_numeric(df[val_col]).values
    vmin, vmax = float(np.min(vals_all)), float(np.max(vals_all))
    gx = np.linspace(vmin - 0.1 * (vmax - vmin), vmax + 0.1 * (vmax - vmin), 300)

    # overlap factor: max density height in y spacing units (standard ridge_overlap ~ 1.25)
    densities = []
    for g in glev:
        v = C.to_numeric(df.loc[df[g_col] == g, val_col]).dropna().values
        kde = sps.gaussian_kde(v)
        densities.append(kde(gx))
    max_d = max(float(np.max(d)) for d in densities if np.max(d) > 0) or 1.0
    amp = 1.0 * (len(glev) * 0.5) * 2.0  # peak height relative to 1 unit y spacing -> tune
    ridge_height = float(params.get("scale", 1.35)) * len(glev)  # data scale in y index units below
    # simpler: heights scaled so max peak = scale in y-index units (default 2.0 -> 1 unit overlap with neighbor!)
    peak_scale = float(params.get("overlap_scale", 1.85)) / max_d

    n_g = len(glev)
    for i, g in enumerate(glev):
        # plot from top group at top (y = n_g - i) or bottom -> standard ggridges first level at bottom
        y0 = float(i)  # i=0 lowest group at bottom
        d_scaled = densities[i] * peak_scale
        ax.fill_between(gx, y0, y0 + d_scaled, color=cols[i % len(cols)], alpha=0.82, zorder=2 * i + 2)
        ax.plot(gx, y0 + d_scaled, color="#222222", lw=0.9, zorder=2 * i + 3)

    ax.set_yticks(range(n_g))
    ax.set_yticklabels([str(g) for g in glev], fontsize=9)
    ax.set_ylim(-0.3, n_g - 1 + float(params.get("overlap_scale", 1.85)) + 0.5)
    ax.set_xlabel(val_col)
    ax.set_ylabel(g_col, labelpad=8)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    if title:
        ax.set_title(title, fontsize=10.5, pad=10)
    return fig


def y_or_default(df):
    return "y" if "y" in df.columns else C.numeric_cols(df)[0]


# ---------------------------------------------------------------------------
# Advanced boxplot, split violin, raincloud family (9.28 - 9.30)
# ---------------------------------------------------------------------------

def box_signif(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.53 箱线图添加显著性: boxplot + jitter + real statistical comparison brackets."""
    df = get_demo("group_value", data)
    x_col, y_col, g_col = _resolve_cat_y_g(df, x, y, group, prefer_x="group")
    xlev = C.as_categories(df[x_col])
    # If x is group_value group and subgroup exists and group passed -> clustered? Keep simple per x category or per (x, group) combos
    if g_col and g_col in df.columns and g_col != x_col and params.get("cluster_by_group", False):
        xlev = [f"{xv}|{gv}" for xv in xlev for gv in C.as_categories(df[g_col])]
        samples = []
        for comb in xlev:
            xv, gv = comb.split("|", 1)
            samples.append(C.to_numeric(df.loc[(df[x_col].astype(str) == xv) & (df[g_col].astype(str) == gv), y_col]).dropna().values)
    else:
        samples = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]

    fig, ax = plt.subplots(figsize=figsize or (6.4, 5.2))
    cols = C.get_qualitative_colors(len(samples), palette)
    bp = ax.boxplot(samples, positions=np.arange(1, len(samples) + 1), widths=0.52, patch_artist=True, showfliers=False, zorder=3,
                    boxprops=dict(linewidth=0.9), medianprops=dict(linewidth=1.5, color="black"),
                    whiskerprops=dict(linewidth=0.9), capprops=dict(linewidth=0.9))
    for p, c in zip(bp["boxes"], cols):
        p.set_facecolor(c); p.set_alpha(0.8)
    rng = np.random.default_rng(4)
    for i, s in enumerate(samples):
        ax.scatter(np.full(len(s), i + 1) + rng.uniform(-0.13, 0.13, len(s)), s, s=18, color=cols[i], edgecolor="black", lw=0.25, alpha=0.85, zorder=4)

    method = params.get("test_method", "wilcoxon")
    comps = params.get("comparisons")
    tests = C.pairwise_tests(samples, groups=list(range(len(samples))), method=method, adjust=params.get("adjust", "holm"),
                             comparisons=comps)
    # remap indices to original xlev labels if list indices returned
    mapped_tests = []
    for a, b, p in tests:
        ga = xlev[a] if isinstance(a, (int, np.integer)) and a < len(xlev) else a
        gb = xlev[b] if isinstance(b, (int, np.integer)) and b < len(xlev) else b
        mapped_tests.append((ga, gb, p))
    pos_map = {g: i + 1 for i, g in enumerate(xlev)}
    ymax_map = {g: float(np.max(s)) if len(s) else 0.0 for g, s in zip(xlev, samples)}
    all_v = np.concatenate([s for s in samples if len(s)])
    y_rng = float(np.ptp(all_v)) or 1.0
    C.place_significance(ax, pos_map, mapped_tests, ymax_map, y_rng, show_ns=True, stars_only=True, fontsize=9)
    ax.set_xticks(range(1, len(xlev) + 1)); ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    if title:
        ax.set_title(title or f"Boxplot with {method} significance (*P<0.05, **P<0.01, ***P<0.001)", fontsize=10)
    return fig


def super_boxplot(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图9.54 全能型箱线图: violin + boxplot + mean ± SD + raw jitter + outlier points + mean connecting line."""
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    samples = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]

    fig, ax = plt.subplots(figsize=figsize or (6.6, 5.2))
    cols = C.get_qualitative_colors(len(xlev), palette)
    pos = np.arange(1, len(xlev) + 1)
    # Layer 1: wide background violin
    vp = ax.violinplot(samples, positions=pos, widths=0.85, showmeans=False, showmedians=False, showextrema=False)
    for body, col in zip(vp["bodies"], cols):
        body.set_facecolor(col); body.set_alpha(0.32); body.set_edgecolor(col); body.set_linewidth(0.9)
    # Layer 2: narrower boxplot
    bp = ax.boxplot(samples, positions=pos, widths=0.26, patch_artist=True, showfliers=False, zorder=4,
                    boxprops=dict(linewidth=1.0, edgecolor="#222222"),
                    medianprops=dict(linewidth=1.8, color="#B2182B"),
                    whiskerprops=dict(linewidth=1.0, color="#222222"), capprops=dict(linewidth=1.0, color="#222222"))
    for p, c in zip(bp["boxes"], cols):
        p.set_facecolor(c); p.set_alpha(0.85)
    # Layer 3: mean ± SD points with error bars
    means = [float(np.mean(s)) for s in samples]
    sds = [float(np.std(s, ddof=1)) for s in samples]
    ax.errorbar(pos, means, yerr=sds, fmt="none", ecolor="#111111", elinewidth=1.3, capsize=4, zorder=6)
    ax.scatter(pos, means, marker="D", s=44, color="#FFD700", edgecolor="#111111", lw=0.8, zorder=7, label="Mean ± SD")
    ax.plot(pos, means, color="#111111", lw=1.0, ls="--", zorder=5)
    # Layer 4: jittered points + outliers explicitly outside whiskers
    rng = np.random.default_rng(33)
    for i, s in enumerate(samples):
        ax.scatter(np.full(len(s), pos[i]) + rng.uniform(-0.12, 0.12, len(s)), s, s=14, color="#333333", alpha=0.45, edgecolor="none", zorder=3)
        q1, q3 = np.percentile(s, [25, 75])
        iqr = q3 - q1
        out = s[(s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)]
        ax.scatter(np.full(len(out), pos[i]) + rng.uniform(-0.05, 0.05, len(out)), out, marker="^", s=28, color="#C0392B", zorder=8, label="Outliers" if i == 0 and len(out) else None)
    handles, labels_l = ax.get_legend_handles_labels()
    by_lab = dict(zip(labels_l, handles))
    ax.legend(by_lab.values(), by_lab.keys(), loc="best", frameon=True, framealpha=0.92)
    ax.set_xticks(pos); ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def half_boxplot(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图9.55 半侧箱线图: half-width box on left side of slot + jittered strip points on right side."""
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    samples = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]

    fig, ax = plt.subplots(figsize=figsize or (6.0, 5.0))
    cols = C.get_qualitative_colors(len(xlev), palette)
    pos = np.arange(1, len(xlev) + 1)
    half_shift = -0.14
    widths = 0.24
    bp = ax.boxplot(samples, positions=pos + half_shift, widths=widths, patch_artist=True, showfliers=False, zorder=4,
                    boxprops=dict(linewidth=1.0, edgecolor="#222222"), medianprops=dict(linewidth=1.6, color="black"),
                    whiskerprops=dict(linewidth=0.9), capprops=dict(linewidth=0.9))
    for p, c in zip(bp["boxes"], cols):
        p.set_facecolor(c); p.set_alpha(0.88)
    rng = np.random.default_rng(41)
    for i, s in enumerate(samples):
        # jitter points on right half [pos+0.04, pos+0.26]
        jit_x = pos[i] + 0.04 + np.abs(rng.normal(0, 0.065, len(s)))
        jit_x = np.clip(jit_x, pos[i] + 0.03, pos[i] + 0.28)
        ax.scatter(jit_x, s, s=22, color=cols[i], edgecolor="black", lw=0.4, alpha=0.85, zorder=3)
    ax.set_xlim(0.35, len(xlev) + 0.65)
    ax.set_xticks(pos); ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    if title:
        ax.set_title(title or "Half-boxplot with right-half raw points (半侧箱线图)", fontsize=10.5)
    return fig


def violin_facet(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.56 分面小提琴图: faceted violins by group (facet) or by subgroup x group grid."""
    df = get_demo("group_value", data)
    x_col = x or ("subgroup" if "subgroup" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    f_col = group or ("group" if "group" in df.columns else df.columns[-1])
    f_levels = C.as_categories(df[f_col])
    cats = C.as_categories(df[x_col])
    ncol = min(2, len(f_levels))
    nrow = int(math.ceil(len(f_levels) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=figsize or (max(7.2, ncol * 3.8), max(4.4, nrow * 3.2)), sharey=True, squeeze=False)
    cols = C.get_qualitative_colors(len(cats), palette)
    for i, f in enumerate(f_levels):
        a = axes.ravel()[i]
        dl = [C.to_numeric(df.loc[(df[f_col] == f) & (df[x_col] == c), y_col]).dropna().values for c in cats]
        vp = a.violinplot(dl, positions=np.arange(1, len(cats) + 1), widths=0.78, showextrema=False, showmedians=False)
        for b, col in zip(vp["bodies"], cols):
            b.set_facecolor(col); b.set_alpha(0.7); b.set_edgecolor("black"); b.set_linewidth(0.7)
        a.boxplot(dl, positions=np.arange(1, len(cats) + 1), widths=0.12, patch_artist=True, showfliers=False,
                  boxprops=dict(facecolor="white", lw=0.7), medianprops=dict(lw=1.1, color="black"))
        draw_strip(a, str(f), position="top")
        a.set_xticks(np.arange(1, len(cats) + 1)); a.set_xticklabels([str(c) for c in cats], fontsize=8)
        a.set_ylim(float(np.min(C.to_numeric(df[y_col]).values)) - 1, float(np.max(C.to_numeric(df[y_col]).values)) + 1)
        a.set_ylabel(y_col if i % ncol == 0 else "")
        a.set_xlabel(x_col if i // ncol == nrow - 1 else "")
    for j in range(len(f_levels), nrow * ncol):
        axes.ravel()[j].axis("off")
    fig.subplots_adjust(hspace=0.5, wspace=0.18, top=0.91)
    if title:
        fig.suptitle(title, fontsize=11)
    return fig


def split_violin(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.57 分裂小提琴图: two groups share one half each per x category (geom_split_violin)."""
    df = get_demo("group_value", data)
    # Convention: x = outer category (e.g. group), split = subgroup (Male/Female) unless explicit group param
    if x is None:
        x_col = "group" if "group" in df.columns else df.columns[0]
    else:
        x_col = x
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    split_col = group if (group and group in df.columns and group != x_col) else next(
        (c for c in ["subgroup", "batch"] if c in df.columns and c != x_col), None)
    xlev = C.as_categories(df[x_col])
    s_lev = C.as_categories(df[split_col])[:2] if split_col else ["Left", "Right"]

    # ensure two sides have data even when no natural split col (split by median of y? better fallback synthetic split)
    if split_col is None:
        df = df.copy()
        mid = df[y_col].median()
        df["_split_tmp"] = np.where(df[y_col] <= mid, "Lower half", "Upper half")
        split_col = "_split_tmp"
        s_lev = ["Lower half", "Upper half"]

    fig, ax = plt.subplots(figsize=figsize or (6.8, 5.0))
    cols = C.get_qualitative_colors(2, palette or "Set1")
    half_w = 0.38
    pos = np.arange(1, len(xlev) + 1)

    # global y grid for smooth KDE
    all_v = C.to_numeric(df[y_col]).dropna().values
    y_min, y_max = float(all_v.min()) - 0.1 * np.ptp(all_v), float(all_v.max()) + 0.1 * np.ptp(all_v)

    for xi, xv in zip(pos, xlev):
        x0 = float(xi)
        for side_i, sv in enumerate(s_lev[:2]):
            vals = C.to_numeric(df.loc[(df[x_col] == xv) & (df[split_col] == sv), y_col]).dropna().values
            if len(vals) < 3:
                vals = vals if len(vals) else np.array([0.0, 0.1, 0.2])
            kde = sps.gaussian_kde(vals)
            # trim grid to data range for clean cut ends (like ggplot2 trim=TRUE)
            lo, hi = float(np.min(vals)), float(np.max(vals))
            pad = max(1e-6, (hi - lo) * 0.08)
            yg = np.linspace(lo - pad, hi + pad, 120)
            dens = kde(yg)
            w = dens / (np.max(dens) + 1e-12) * half_w
            if side_i == 0:
                # left half: from x0 - w to x0
                ax.fill_betweenx(yg, x0 - w, x0, color=cols[0], alpha=0.75, zorder=3)
                ax.plot(x0 - w, yg, color="black", lw=0.8, zorder=4)
                # small IQR bar on left of center line
                q1, med, q3 = np.percentile(vals, [25, 50, 75])
                ax.plot([x0 - 0.05, x0 - 0.05], [q1, q3], color="black", lw=3.5, zorder=5)
                ax.plot([x0 - 0.05, x0 - 0.05], [med, med], color="white", lw=1.4, zorder=6)
            else:
                ax.fill_betweenx(yg, x0, x0 + w, color=cols[1], alpha=0.75, zorder=3)
                ax.plot(x0 + w, yg, color="black", lw=0.8, zorder=4)
                q1, med, q3 = np.percentile(vals, [25, 50, 75])
                ax.plot([x0 + 0.05, x0 + 0.05], [q1, q3], color="black", lw=3.5, zorder=5)
                ax.plot([x0 + 0.05, x0 + 0.05], [med, med], color="white", lw=1.4, zorder=6)
        ax.axvline(x0, color="none", lw=0)

    ax.set_xticks(pos); ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlim(0.4, len(xlev) + 0.6)
    ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    handles = [Line2D([0], [0], color=cols[i], lw=7, alpha=0.8, label=f"{s_lev[i]} ({'left' if i==0 else 'right'} half)") for i in range(2)]
    ax.legend(handles=handles, title=split_col, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def raincloud_plot(data=None, x=None, y=None, palette=None, title=None, figsize=None, show_mean_line=True, **params):
    """图9.58 云雨图: cloud (half-violin) + narrow box + rain (jittered points) per category.

    Layout per slot: cloud on right (+x), narrow box at center, rain on left (-x) -- classic CNS raincloud.
    """
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    samples = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]

    fig, ax = plt.subplots(figsize=figsize or (6.4, 5.4))
    cols = C.get_qualitative_colors(len(xlev), palette or "Set2")
    pos = np.arange(1, len(xlev) + 1, dtype=float)
    rng = np.random.default_rng(52)

    for i, (xv_pos, vals) in enumerate(zip(pos, samples)):
        if len(vals) < 2:
            continue
        # Cloud: KDE scaled to right side width <= 0.36 slot units
        lo, hi = float(vals.min()), float(vals.max())
        pad = max(1e-6, (hi - lo) * 0.06)
        yg = np.linspace(lo - pad, hi + pad, 150)
        kde = sps.gaussian_kde(vals)
        d = kde(yg)
        w = d / (d.max() + 1e-12) * 0.36
        x_edge = xv_pos + 0.06
        ax.fill_betweenx(yg, x_edge, x_edge + w, color=cols[i], alpha=0.48, edgecolor="none", zorder=2)
        ax.plot(x_edge + w, yg, color=cols[i], lw=1.1, zorder=3)

        # Narrow box at center-left of slot (x_box_center = xv_pos - 0.06)
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        wlo = max(lo, q1 - 1.5 * iqr); whi = min(hi, q3 + 1.5 * iqr)
        bw = 0.075
        xb = xv_pos - 0.065
        ax.plot([xb, xb], [wlo, whi], color="#333333", lw=1.0, zorder=4)
        ax.add_patch(Rectangle((xb - bw / 2, q1), bw, q3 - q1, facecolor=cols[i], edgecolor="#222222", lw=1.0, zorder=5))
        ax.plot([xb - bw / 2, xb + bw / 2], [med, med], color="black", lw=1.8, zorder=6)

        # Rain points on far left of slot
        rain_x = xv_pos - 0.20 - np.abs(rng.normal(0, 0.055, len(vals)))
        rain_y = vals + rng.normal(0, pad * 0.02, len(vals))
        ax.scatter(rain_x, vals, s=16, color=cols[i], alpha=0.55, edgecolor="none", zorder=3)

    means = [np.mean(s) for s in samples]
    if show_mean_line:
        ax.plot(pos, means, color="#C0392B", lw=1.3, ls="--", marker="o", markersize=5, label="Group mean trend", zorder=7)
        ax.legend(loc="best", frameon=True, framealpha=0.9, fontsize=8)
    ax.set_xticks(pos); ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlim(0.3, len(xlev) + 0.65)
    ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    if title:
        ax.set_title(title or "Raincloud plot (云 + 箱线 + 雨点)", fontsize=10.5)
    return fig


def paired_raincloud(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图9.59 配对连线云雨图: raincloud with paired lines connecting each subject across 2 conditions."""
    df = get_demo("paired", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    subj = params.get("subject_col") or ("subject" if "subject" in df.columns else None)
    xlev = C.as_categories(df[x_col])[:2]

    fig, ax = plt.subplots(figsize=figsize or (6.2, 5.4))
    cols = C.get_qualitative_colors(2, palette or "Set1")
    pos = [1.0, 2.0]
    samples = []
    rng = np.random.default_rng(61)
    rain_offsets_per_group = []
    for i, g in enumerate(xlev):
        vals = C.to_numeric(df.loc[df[x_col] == g, y_col]).dropna().values
        samples.append(vals)
        offs = rng.normal(0, 0.04, len(vals))
        rain_offsets_per_group.append(offs)

    # Draw clouds & boxes first on left/right slots; rain points at fixed subject-specific x positions for pairing lines
    rain_coords = []
    for i, xv_pos in enumerate(pos):
        vals = samples[i]
        lo, hi = float(vals.min()), float(vals.max())
        pad = max(1e-6, (hi - lo) * 0.06)
        yg = np.linspace(lo - pad, hi + pad, 150)
        kde = sps.gaussian_kde(vals)
        d = kde(yg)
        w = d / (d.max() + 1e-12) * 0.34
        # cloud extends upward/right from baseline position: use right side
        x_edge = xv_pos + 0.06
        ax.fill_betweenx(yg, x_edge, x_edge + w, color=cols[i], alpha=0.42, zorder=2)
        ax.plot(x_edge + w, yg, color=cols[i], lw=1.1, zorder=3)
        # box at xv_pos
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        bw = 0.08
        ax.add_patch(Rectangle((xv_pos - bw / 2, q1), bw, q3 - q1, facecolor=cols[i], edgecolor="black", lw=1.0, zorder=5))
        ax.plot([xv_pos - bw / 2, xv_pos + bw / 2], [med, med], color="black", lw=1.5, zorder=6)
        # rain point x positions (deterministic per subject order)
        rx = xv_pos - 0.22 + rain_offsets_per_group[i]
        rain_coords.append(rx)
        ax.scatter(rx, vals, s=20, color=cols[i], alpha=0.85, edgecolor="black", lw=0.3, zorder=4)

    if subj and subj in df.columns:
        # connect in order of subject sorted by first condition value so lines don't cross excessively (sorted by Control value)
        s1_sorted = df[df[x_col] == xlev[0]].sort_values(y_col)
        s2_sorted = df[df[x_col] == xlev[1]].sort_values(y_col)
        # pair by subject ID explicitly if available
        piv = df.pivot_table(index=subj, columns=x_col, values=y_col, aggfunc="mean").dropna(subset=xlev)
        y1_sorted = np.sort(piv[xlev[0]].values)
        y2_sorted = np.sort(piv[xlev[1]].values)
        n_p = min(len(y1_sorted), len(y2_sorted))
        rx1 = pos[0] - 0.22 + np.linspace(-0.06, 0.06, n_p)
        rx2 = pos[1] - 0.22 + np.linspace(-0.06, 0.06, n_p)
        # connect matched quantiles (or subject-matched order)
        s1_ord = piv[xlev[0]].sort_values().index
        for idx_k, sid in enumerate(s1_ord[:n_p]):
            ya = piv.loc[sid, xlev[0]]
            yb = piv.loc[sid, xlev[1]]
            # spread x by rank position
            ax.plot([rx1[idx_k], rx2[idx_k]], [ya, yb], color="#888888", lw=0.7, alpha=0.5, zorder=1)
        try:
            _, p = sps.wilcoxon(piv[xlev[0]], piv[xlev[1]])
        except Exception:
            p = 1.0
        top_y = max(np.max(samples[0]), np.max(samples[1])) + np.ptp(np.concatenate(samples)) * 0.08
        C.draw_bracket(ax, pos[0], pos[1], top_y, top_y * 0.025, f"Paired Wilcoxon P = {C.format_p(p)}", fontsize=8.5)
        ax.set_ylim(top=ax.get_ylim()[1] + np.ptp(np.concatenate(samples)) * 0.12)

    ax.set_xticks(pos); ax.set_xticklabels([str(v) for v in xlev], fontsize=9)
    ax.set_xlim(0.45, 2.65)
    ax.set_xlabel(x_col); ax.set_ylabel(y_col)
    if title:
        ax.set_title(title or "Paired raincloud plot (配对连线云雨图)", fontsize=10.5)
    return fig
