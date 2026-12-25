# -*- coding: utf-8 -*-
"""Heatmap & correlation-matrix recipe family (Chapter 9.26, 9.27 + reused in Ch 8 & Ch 10).

Includes:
heatmap_basic, heatmap_annotated, heatmap_multi_annot, heatmap_cluster (with pheatmap variant),
heatmap_tidy, bubble_heatmap, heatmap_3d (oblique extruded cubes like ComplexHeatmap::Heatmap3D),
ring_heatmap, ring_heatmap_advanced (3-layer radial heatmap+group+bars like geomtextpath),
corr_circle_heatmap, corr_pval_heatmap, corr_pie_heatmap (corrplot methods).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, Polygon, Wedge, Circle, FancyBboxPatch
from matplotlib.lines import Line2D
from scipy import stats as sps
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster, leaves_list
from scipy.spatial.distance import pdist, squareform

from . import common as C
from .demo_data import make_demo_data

C.apply_style()


def _prep_mat(data=None, row=None, col=None, value=None, z_score: str | None = None):
    if data is None:
        mat_df = make_demo_data("matrix").copy()
        mat_df.index = [str(i) for i in mat_df.index]
        mat_df.columns = [str(c) for c in mat_df.columns]
    else:
        mat_df = C.to_matrix(data, row=row, col=col, value=value)
        mat_df.index = [str(i) for i in mat_df.index]
        mat_df.columns = [str(c) for c in mat_df.columns]
    M = mat_df.values.astype(float)
    M = np.nan_to_num(M, nan=float(np.nanmean(M)) if np.isfinite(np.nanmean(M)) else 0.0)
    mat_df[:] = M
    if z_score in ("row", "rows"):
        mu = M.mean(axis=1, keepdims=True)
        sd = M.std(axis=1, keepdims=True)
        M = (M - mu) / np.where(sd < 1e-9, 1.0, sd)
    elif z_score in ("col", "column", "cols"):
        mu = M.mean(axis=0, keepdims=True)
        sd = M.std(axis=0, keepdims=True)
        M = (M - mu) / np.where(sd < 1e-9, 1.0, sd)
    mat_df[:] = M
    return mat_df, M


def _align_group_labels(spec, index_values: Sequence, default_n: int = 3, prefix: str = "Group"):
    n = len(index_values)
    idx_str = [str(v) for v in index_values]
    if spec is None:
        labels = []
        for i in range(n):
            g = min(default_n - 1, int(i * default_n / max(1, n)))
            labels.append(f"{prefix} {g+1}")
        return labels
    if isinstance(spec, dict):
        return [str(spec.get(v, spec.get(str(v), spec.get(i, "Other")))) for i, (v, s) in enumerate(zip(index_values, idx_str))]
    vals = list(spec)
    if len(vals) == n:
        return [str(v) for v in vals]
    return [str(vals[i % len(vals)]) for i in range(n)]




def _points_per_data_unit(ax):
    fig = ax.figure
    fig.canvas.draw()
    bbox = ax.get_window_extent(renderer=fig.canvas.get_renderer())
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    span_x = abs(x1 - x0) or 1.0
    span_y = abs(y1 - y0) or 1.0
    ppdu_x = (bbox.width * 72.0 / fig.dpi) / span_x
    ppdu_y = (bbox.height * 72.0 / fig.dpi) / span_y
    return min(ppdu_x, ppdu_y)


def _draw_right_legend_blocks(fig, ax_leg, tracks, cm, norm, cb_label, cb_frac=0.18):
    """tracks: list of (track_title, [(label, hex_color), ...])."""
    ax_leg.set_xlim(0, 1); ax_leg.set_ylim(0, 1); ax_leg.axis("off")
    b = ax_leg.get_position()
    cax = fig.add_axes([b.x0 + b.width * 0.02, b.y0, b.width * 0.26, b.height * cb_frac])
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=cm), cax=cax)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=6.5, length=2)
    cb_title_y = cb_frac + 0.012
    ax_leg.text(0.0, cb_title_y, cb_label, fontsize=7.2, va="bottom", color="#333333")
    total_rows = sum(1.35 + len(items) for _, items in tracks) or 1
    avail = 0.97 - (cb_title_y + 0.03)
    row_h = min(0.06, avail / total_rows)
    y = 0.98
    for trk_title, items in tracks:
        if y < cb_title_y + 0.02:
            break
        ax_leg.text(0.06, y, trk_title, fontsize=7.5, fontweight="bold", va="center")
        y -= row_h * 1.15
        for lbl, col_hex in items:
            if y < cb_title_y - 0.01:
                break
            ax_leg.add_patch(Rectangle((0.03, y - row_h * 0.32), 0.11, row_h * 0.62,
                                       facecolor=col_hex, edgecolor="#555555", lw=0.35))
            ax_leg.text(0.19, y, str(lbl)[:14], fontsize=6.8, va="center")
            y -= row_h
        y -= row_h * 0.35



def _palette_kind_for(M, palette=None, diverging=None):
    if diverging is not None:
        is_div = bool(diverging)
    else:
        lo, hi = float(np.min(M)), float(np.max(M))
        is_div = (lo < 0 < hi) and (min(abs(lo), abs(hi)) > 0.15 * max(abs(lo), abs(hi)))
    kind = "diverging" if is_div else "sequential"
    pal = palette if palette is not None else ("RdBu_r" if is_div else "scico_batlow")
    return pal, kind, is_div


def _cell_text_color(val, norm, cm):
    rgba = cm(norm(val))
    lum = 0.2126 * rgba[0] + 0.7152 * rgba[1] + 0.0722 * rgba[2]
    return "#111111" if lum > 0.58 else "#FFFFFF"


_COLOR_CACHE: Dict[Tuple[str, str], str] = {}


def _track_color_dict(u_labels: Sequence[str], palette=None) -> Dict[str, str]:
    cols = C.get_qualitative_colors(max(len(u_labels), 1), palette or "Set2")
    return {lbl: cols[i % len(cols)] for i, lbl in enumerate(u_labels)}


def _prep_track_colors(title, labels):
    u = list(dict.fromkeys(labels))
    cmap = _track_color_dict(u, None)
    # distinct per track family palette to avoid cross-track confusion
    fam_pal = "Set3" if "col2" in title or "Batch" in title else "Set2"
    cols = C.get_qualitative_colors(max(len(u), 1), fam_pal)
    cmap = {lbl: cols[i % len(cols)] for i, lbl in enumerate(u)}
    for lbl in u:
        _COLOR_CACHE[(title, lbl)] = cmap[lbl]
    return cmap, [cmap[l] for l in labels]


def heatmap_basic(data=None, row=None, col=None, value=None, palette=None, title=None, figsize=None,
                  z_score=None, show_values=False, vmin=None, vmax=None, **params):
    mat_df, M = _prep_mat(data, row, col, value, z_score=z_score)
    nr, nc = M.shape
    pal, kind, is_div = _palette_kind_for(M, palette, params.get("diverging"))
    cm = C.get_colormap(pal, kind)
    lo = np.min(M) if vmin is None else vmin
    hi = np.max(M) if vmax is None else vmax
    norm = mcolors.TwoSlopeNorm(vmin=lo, vcenter=0.0, vmax=hi) if is_div and lo < 0 < hi else mcolors.Normalize(lo, hi)
    fig, ax = plt.subplots(figsize=figsize or (max(5.4, nc * 0.36 + 1.8), max(4.4, nr * 0.3 + 1.8)))
    ax.imshow(M, cmap=cm, norm=norm, aspect="auto", interpolation="nearest")
    ax.set_xticks(range(nc)); ax.set_xticklabels(mat_df.columns, rotation=90, fontsize=7.5)
    ax.set_yticks(range(nr)); ax.set_yticklabels(mat_df.index, fontsize=7.5)
    if show_values or (nr * nc <= 80 and params.get("auto_values", False)):
        for i in range(nr):
            for j in range(nc):
                ax.text(j, i, f"{M[i,j]:.1f}" if abs(M[i, j]) < 100 else f"{M[i,j]:.0f}",
                        ha="center", va="center", fontsize=6.8, color=_cell_text_color(M[i, j], norm, cm))
    cb = fig.colorbar(ax.images[0], ax=ax, fraction=0.04, pad=0.03)
    cb.outline.set_visible(False)
    cb.set_label(params.get("cb_label", "Value"), fontsize=8)
    for s in ax.spines.values():
        s.set_visible(False)
    if title:
        ax.set_title(title, fontsize=10, pad=8)
    return fig


def heatmap_annotated(data=None, row=None, col=None, value=None, palette=None, title=None, figsize=None,
                      col_groups=None, row_groups=None, z_score="row", show_values=False, **params):
    """Heatmap + one top column-annotation track + one left row-annotation track."""
    mat_df, M = _prep_mat(data, row, col, value, z_score=z_score)
    nr, nc = M.shape
    cl_labels = _align_group_labels(col_groups, list(mat_df.columns), default_n=3, prefix="Group")
    rl_labels = _align_group_labels(row_groups, list(mat_df.index), default_n=3, prefix="Cluster")
    u_c = list(dict.fromkeys(cl_labels))
    u_r = list(dict.fromkeys(rl_labels))
    cols_c_list = C.get_qualitative_colors(len(u_c), "Set2")
    cmap_c = {k: cols_c_list[i] for i, k in enumerate(u_c)}
    cols_r_list = C.get_qualitative_colors(len(u_r), "Set3")
    cmap_r = {k: cols_r_list[i] for i, k in enumerate(u_r)}

    pal, kind, is_div = _palette_kind_for(M, palette, params.get("diverging"))
    cm = C.get_colormap(pal, kind)
    lo, hi = float(np.min(M)), float(np.max(M))
    if is_div and lo < 0 < hi:
        m_abs = max(abs(lo), abs(hi))
        norm = mcolors.TwoSlopeNorm(0, vmin=-m_abs, vmax=m_abs)
    else:
        norm = mcolors.Normalize(lo, hi)

    fig = plt.figure(figsize=figsize or (max(7.4, nc * 0.35 + 3.4), max(5.2, nr * 0.28 + 2.8)))
    gs = fig.add_gridspec(2, 4, width_ratios=[0.065, 0.022, 1.0, 0.21], height_ratios=[0.04, 1.0],
                          wspace=0.03, hspace=0.03, left=0.14, right=0.96, top=0.92, bottom=0.14)
    ax_col = fig.add_subplot(gs[0, 2])
    ax_hm = fig.add_subplot(gs[1, 2], sharex=ax_col)
    ax_row = fig.add_subplot(gs[1, 1], sharey=ax_hm)
    ax_leg = fig.add_subplot(gs[1, 3])
    ax_rname = fig.add_subplot(gs[1, 0], sharey=ax_hm)  # row labels column left of row colorbar

    ax_hm.imshow(M, cmap=cm, norm=norm, aspect="auto", extent=[-0.5, nc - 0.5, nr - 0.5, -0.5], interpolation="nearest")
    ax_col.set_xlim(-0.5, nc - 0.5); ax_col.set_ylim(0, 1)
    for j in range(nc):
        ax_col.add_patch(Rectangle((j - 0.5, 0), 1, 1, facecolor=cmap_c[cl_labels[j]], edgecolor="white", lw=0.3))
    ax_row.set_ylim(nr - 0.5, -0.5); ax_row.set_xlim(0, 1)
    for i in range(nr):
        ax_row.add_patch(Rectangle((0, i - 0.5), 1, 1, facecolor=cmap_r[rl_labels[i]], edgecolor="white", lw=0.3))

    ax_rname.set_xlim(0, 1); ax_rname.set_ylim(nr - 0.5, -0.5)
    for i, nm in enumerate(mat_df.index):
        ax_rname.text(0.95, i, str(nm), ha="right", va="center", fontsize=7)
    for a in (ax_col, ax_row, ax_rname):
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
    ax_hm.set_yticks([])
    ax_hm.set_xticks(range(nc)); ax_hm.set_xticklabels(mat_df.columns, rotation=90, fontsize=7)
    if show_values:
        for i in range(nr):
            for j in range(nc):
                ax_hm.text(j, i, f"{M[i,j]:.1f}", ha="center", va="center", fontsize=6.2, color=_cell_text_color(M[i, j], norm, cm))
    tracks_lg = [
        ("Column group", [(k, cmap_c[k]) for k in u_c]),
        ("Row group", [(k, cmap_r[k]) for k in u_r]),
    ]
    _draw_right_legend_blocks(fig, ax_leg, tracks_lg, cm, norm, params.get("cb_label", "Z-score" if z_score else "Value"))
    if title:
        fig.suptitle(title, fontsize=11, y=0.98)
    return fig


def heatmap_multi_annot(data=None, row=None, col=None, value=None, palette=None, title=None, figsize=None,
                        z_score="row", **params):
    """Heatmap + 2 top column-annotation tracks + 2 left row-annotation tracks."""
    mat_df, M = _prep_mat(data, row, col, value, z_score=z_score)
    nr, nc = M.shape
    c1 = _align_group_labels(params.get("col_groups"), list(mat_df.columns), default_n=3, prefix="Condition")
    c2 = _align_group_labels(params.get("batch_groups"), list(mat_df.columns), default_n=2, prefix="Batch")
    r1 = _align_group_labels(params.get("row_groups"), list(mat_df.index), default_n=3, prefix="Module")
    r2 = _align_group_labels(params.get("row_type_groups"), list(mat_df.index), default_n=2, prefix="Class")

    def mk_cmap(labels, pal):
        u = list(dict.fromkeys(labels))
        cs = C.get_qualitative_colors(len(u), pal)
        return {k: cs[i] for i, k in enumerate(u)}, u

    cmap_c1, uc1 = mk_cmap(c1, "Set2")
    cmap_c2, uc2 = mk_cmap(c2, "Paired")
    cmap_r1, ur1 = mk_cmap(r1, "Set1")
    cmap_r2, ur2 = mk_cmap(r2, "Dark2")

    pal, kind, is_div = _palette_kind_for(M, palette, params.get("diverging"))
    cm = C.get_colormap(pal, kind)
    lo, hi = float(np.min(M)), float(np.max(M))
    if is_div and lo < 0 < hi:
        m_abs = max(abs(lo), abs(hi))
        norm = mcolors.TwoSlopeNorm(0, vmin=-m_abs, vmax=m_abs)
    else:
        norm = mcolors.Normalize(lo, hi)

    fig = plt.figure(figsize=figsize or (max(8.2, nc * 0.36 + 3.8), max(5.8, nr * 0.28 + 3.2)))
    gs = fig.add_gridspec(2, 5, width_ratios=[0.06, 0.045, 0.022, 1.0, 0.21], height_ratios=[0.075, 1.0],
                          wspace=0.025, hspace=0.03, left=0.13, right=0.96, top=0.92, bottom=0.14)
    ax_col = fig.add_subplot(gs[0, 3])
    ax_hm = fig.add_subplot(gs[1, 3], sharex=ax_col)
    ax_row = fig.add_subplot(gs[1, 2], sharey=ax_hm)
    ax_r1 = fig.add_subplot(gs[1, 1], sharey=ax_hm)
    ax_rname = fig.add_subplot(gs[1, 0], sharey=ax_hm)
    ax_leg = fig.add_subplot(gs[1, 4])

    ax_hm.imshow(M, cmap=cm, norm=norm, aspect="auto", extent=[-0.5, nc - 0.5, nr - 0.5, -0.5], interpolation="nearest")
    ax_col.set_xlim(-0.5, nc - 0.5); ax_col.set_ylim(2, 0)
    for j in range(nc):
        ax_col.add_patch(Rectangle((j - 0.5, 0), 1, 1, facecolor=cmap_c1[c1[j]], edgecolor="white", lw=0.5))
        ax_col.add_patch(Rectangle((j - 0.5, 1), 1, 1, facecolor=cmap_c2[c2[j]], edgecolor="white", lw=0.5))
    ax_row.set_ylim(nr - 0.5, -0.5); ax_row.set_xlim(0, 1)
    for i in range(nr):
        ax_row.add_patch(Rectangle((0, i - 0.5), 1, 1, facecolor=cmap_r2[r2[i]], edgecolor="white", lw=0.4))
    ax_r1.set_ylim(nr - 0.5, -0.5); ax_r1.set_xlim(0, 1)
    for i in range(nr):
        ax_r1.add_patch(Rectangle((0, i - 0.5), 1, 1, facecolor=cmap_r1[r1[i]], edgecolor="white", lw=0.4))

    ax_rname.set_xlim(0, 1); ax_rname.set_ylim(nr - 0.5, -0.5)
    for i, nm in enumerate(mat_df.index):
        ax_rname.text(0.95, i, str(nm), ha="right", va="center", fontsize=7)
    for a in (ax_col, ax_row, ax_r1, ax_rname):
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
    ax_hm.set_yticks([])
    ax_hm.set_xticks(range(nc)); ax_hm.set_xticklabels(mat_df.columns, rotation=90, fontsize=7)

    tracks_lg = [
        ("Condition", [(k, cmap_c1[k]) for k in uc1]),
        ("Batch", [(k, cmap_c2[k]) for k in uc2]),
        ("Module", [(k, cmap_r1[k]) for k in ur1]),
        ("Class", [(k, cmap_r2[k]) for k in ur2]),
    ]
    _draw_right_legend_blocks(fig, ax_leg, tracks_lg, cm, norm, "Z-score" if z_score else "Value", cb_frac=0.16)
    if title:
        fig.suptitle(title, fontsize=11, y=0.98)
    return fig


def heatmap_cluster(data=None, row=None, col=None, value=None, palette=None, title=None, figsize=None,
                    z_score="row", variant="default", cut_row: int | None = None, cut_col: int | None = None,
                    cluster_rows=True, cluster_cols=True, **params):
    """Hierarchical clustered heatmap with dendrograms and top/left annotation color bars.

    variant='pheatmap' adds pheatmap-style cluster gaps/separators (cut_row, cut_col).
    """
    mat_df, M = _prep_mat(data, row, col, value, z_score=z_score)
    nr, nc = M.shape
    Zr = linkage(pdist(M, metric="euclidean"), method=params.get("method", "average")) if (cluster_rows and nr > 2) else None
    Zc = linkage(pdist(M.T, metric="euclidean"), method=params.get("method", "average")) if (cluster_cols and nc > 2) else None

    dn_r = dendrogram(Zr, no_plot=True) if Zr is not None else {"leaves": list(range(nr)), "dcoord": None, "icoord": None, "ivl": list(range(nr))}
    dn_c = dendrogram(Zc, no_plot=True) if Zc is not None else {"leaves": list(range(nc)), "dcoord": None, "icoord": None, "ivl": list(range(nc))}
    r_ord, c_ord = dn_r["leaves"], dn_c["leaves"]
    M_ord = M[np.ix_(r_ord, c_ord)]
    r_names = [str(mat_df.index[i]) for i in r_ord]
    c_names = [str(mat_df.columns[j]) for j in c_ord]

    # cluster color vectors ordered by leaves
    r_g = np.array(_align_group_labels(params.get("row_groups"), list(mat_df.index), default_n=max(2, cut_row or 3), prefix="R"))[r_ord].tolist()
    c_g = np.array(_align_group_labels(params.get("col_groups"), list(mat_df.columns), default_n=max(2, cut_col or 3), prefix="C"))[c_ord].tolist()

    pal, kind, is_div = _palette_kind_for(M_ord, palette, params.get("diverging"))
    cm = C.get_colormap(pal, kind)
    lo, hi = float(np.min(M_ord)), float(np.max(M_ord))
    if is_div and lo < 0 < hi:
        m_abs = max(abs(lo), abs(hi)); norm = mcolors.TwoSlopeNorm(0, vmin=-m_abs, vmax=m_abs)
    else:
        norm = mcolors.Normalize(lo, hi)

    # Use extent [0, 10*n] to match scipy dendrogram leaf positions (leaves centered at 5, 15, ...)
    fig = plt.figure(figsize=figsize or (max(8.8, nc * 0.35 + 4.5), max(6.2, nr * 0.3 + 3.5)))
    gs = fig.add_gridspec(4, 5, width_ratios=[0.065, 0.085, 0.024, 1.0, 0.16],
                          height_ratios=[0.14, 0.035, 1.0, 0.03],
                          wspace=0.012, hspace=0.012, left=0.05, right=0.97, top=0.94, bottom=0.13)
    ax_dt = fig.add_subplot(gs[0, 3])
    ax_colann = fig.add_subplot(gs[1, 3])
    ax_dr = fig.add_subplot(gs[2, 0])
    ax_rname = fig.add_subplot(gs[2, 1])
    ax_rowann = fig.add_subplot(gs[2, 2])
    ax_hm = fig.add_subplot(gs[2, 3])
    ax_leg = fig.add_subplot(gs[0:3, 4])

    if Zc is not None:
        dendrogram(Zc, ax=ax_dt, color_threshold=0, above_threshold_color="#444444", link_color_func=lambda _: "#444444")
        ax_dt.set_xlim(0, 10 * nc)
    else:
        ax_dt.set_xlim(0, 10 * nc)
    ax_dt.set_xticks([]); ax_dt.set_yticks([])
    for sp in ax_dt.spines.values():
        sp.set_visible(False)

    ax_colann.set_xlim(0, 10 * nc); ax_colann.set_ylim(1, 0)
    _, cols_cg_list = _prep_track_colors("ColGroup", c_g)
    u_cg = list(dict.fromkeys(c_g))
    cols_cg_list_local = C.get_qualitative_colors(len(u_cg), "Set2")
    cmap_cg_local = {k: cols_cg_list_local[i] for i, k in enumerate(u_cg)}
    for j in range(nc):
        ax_colann.add_patch(Rectangle((j * 10, 0), 10, 1, facecolor=cmap_cg_local[c_g[j]], edgecolor="none"))
    ax_colann.set_xticks([]); ax_colann.set_yticks([])
    for sp in ax_colann.spines.values():
        sp.set_visible(False)

    if Zr is not None:
        dendrogram(Zr, ax=ax_dr, orientation="left", color_threshold=0, above_threshold_color="#444444", link_color_func=lambda _: "#444444")
        ax_dr.set_ylim(10 * nr, 0)
    else:
        ax_dr.set_ylim(10 * nr, 0)
    ax_dr.axis("off")

    ax_rname.set_xlim(0, 1); ax_rname.set_ylim(10 * nr, 0)
    for i, nm in enumerate(r_names):
        ax_rname.text(0.94, i * 10 + 5, str(nm), ha="right", va="center", fontsize=7)
    ax_rname.axis("off")

    ax_rowann.set_xlim(0, 1); ax_rowann.set_ylim(10 * nr, 0)
    u_rg = list(dict.fromkeys(r_g))
    cols_rg_list_local = C.get_qualitative_colors(len(u_rg), "Set3")
    cmap_rg_local = {k: cols_rg_list_local[i] for i, k in enumerate(u_rg)}
    for i in range(nr):
        ax_rowann.add_patch(Rectangle((0, i * 10), 1, 10, facecolor=cmap_rg_local[r_g[i]], edgecolor="none"))
    ax_rowann.set_xticks([]); ax_rowann.set_yticks([])
    for sp in ax_rowann.spines.values():
        sp.set_visible(False)

    ax_hm.imshow(M_ord, cmap=cm, norm=norm, aspect="auto", extent=[0, 10 * nc, 10 * nr, 0], interpolation="nearest")
    ax_hm.set_xticks(np.arange(nc) * 10 + 5)
    ax_hm.set_xticklabels(c_names, rotation=90, fontsize=7)
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.7)

    is_pheat = (variant == "pheatmap") or cut_row is not None or cut_col is not None
    if is_pheat and Zr is not None:
        kr = cut_row or 3
        cl_r = fcluster(Zr, t=kr, criterion="maxclust")[r_ord]
        cl_c = fcluster(Zc, t=cut_col or 3, criterion="maxclust")[c_ord] if Zc is not None else np.zeros(nc)
        for i in range(1, nr):
            if cl_r[i] != cl_r[i - 1]:
                ax_hm.axhline(i * 10, color="white", lw=2.4, zorder=5)
        for j in range(1, nc):
            if cl_c[j] != cl_c[j - 1]:
                ax_hm.axvline(j * 10, color="white", lw=2.4, zorder=5)

    tracks_lg = [
        ("Column group", [(k, cmap_cg_local[k]) for k in u_cg]),
        ("Row group", [(k, cmap_rg_local[k]) for k in u_rg]),
    ]
    _draw_right_legend_blocks(fig, ax_leg, tracks_lg, cm, norm, "Z-score" if z_score else "Value", cb_frac=0.20)
    if title:
        fig.suptitle(title, fontsize=11, y=0.99)
    return fig


def heatmap_tidy(data=None, row=None, col=None, value=None, palette=None, title=None, figsize=None, **params):
    """tidyheatmaps-style clean tidy heatmap with row/col group colors and clean scaled legend."""
    return heatmap_annotated(data=data, row=row, col=col, value=value, palette=palette or "RdBu",
                             title=title or None, figsize=figsize, z_score=params.get("z_score", "row"), **params)


def bubble_heatmap(data=None, row=None, col=None, value=None, size_col=None, palette=None, title=None, figsize=None, **params):
    """Bubble/dot heatmap: bubble area mapped to magnitude/value (and color mapped to value)."""
    if data is not None and size_col and size_col in C.load_table(data).columns and (col is None or col in data.columns):
        pass
    mat_df, M = _prep_mat(data, row, col, value, z_score=params.get("z_score"))
    # Optional separate size matrix
    if params.get("size_data") is not None:
        S = C.to_matrix(params["size_data"]).values.astype(float)
        if S.shape != M.shape:
            S = np.resize(S, M.shape)
    else:
        S = np.abs(M)
    nr, nc = M.shape
    cmap_obj = C.get_colormap(palette or "RdBu_r", "diverging" if (np.min(M) < 0 < np.max(M)) else "sequential")
    lo, hi = float(np.min(M)), float(np.max(M))
    norm = mcolors.TwoSlopeNorm(0, vmin=-max(abs(lo), abs(hi)), vmax=max(abs(lo), abs(hi))) if (lo < 0 < hi) else mcolors.Normalize(lo, hi)
    smax = np.percentile(S, 97) if np.max(S) > 0 else 1.0
    fig, ax = plt.subplots(figsize=figsize or (max(6.0, nc * 0.38 + 2.0), max(4.8, nr * 0.32 + 2.0)))
    ax.set_facecolor("white")
    # faint background grid squares like ComplexHeatmap dotplot / single-cell dot plot
    for i in range(nr):
        for j in range(nc):
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor="#FAFBFC", edgecolor="#EFEFEF", lw=0.4, zorder=0))
    ax.set_xlim(-0.5, nc - 0.5); ax.set_ylim(nr - 0.5, -0.5)
    ax.set_aspect("equal")
    ppdu = _points_per_data_unit(ax)
    for i in range(nr):
        for j in range(nc):
            frac_v = max(0.0, float(S[i, j])) / (smax + 1e-12)
            rad_data = (0.08 + 0.40 * math.sqrt(min(1.0, frac_v)))  # max radius 0.48 cell unit
            diam_pts = 2.0 * rad_data * ppdu
            ax.scatter([j], [i], s=diam_pts ** 2, color=cmap_obj(norm(M[i, j])), edgecolor="white", lw=0.4, alpha=0.95, zorder=3)
    ax.set_xlim(-0.6, nc - 0.4); ax.set_ylim(nr - 0.4, -0.6)
    ax.set_xticks(range(nc)); ax.set_xticklabels(mat_df.columns, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(nr)); ax.set_yticklabels(mat_df.index, fontsize=8)
    ax.set_aspect("equal")
    for sp in ax.spines.values():
        sp.set_visible(False)
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap_obj)
    cb = fig.colorbar(sm, ax=ax, fraction=0.035, pad=0.06)
    cb.outline.set_visible(False)
    cb.set_label(params.get("cb_label", "Mean value"), fontsize=8)
    # size legend dots in upper right margin via scatter legend
    hs = []
    for frac_val, lab in [(0.2, "20%"), (0.5, "50%"), (1.0, "100%")]:
        rad_data = 0.08 + 0.40 * math.sqrt(frac_val)
        hs.append(Line2D([0], [0], marker="o", color="none", markerfacecolor="#666666", markersize=2 * rad_data * ppdu, label=lab))
    ax.legend(handles=hs, title=params.get("size_legend", "Size (value)"), loc="upper left", bbox_to_anchor=(1.08, 0.75), frameon=False, labelspacing=1.3, borderpad=0.8, fontsize=7.5)
    if title:
        ax.set_title(title, fontsize=10.5, pad=12)
    return fig


def heatmap_3d(data=None, row=None, col=None, value=None, palette=None, title=None, figsize=None, **params):
    """图9.47 3D热图 (ComplexHeatmap::Heatmap3D style oblique 3D extruded tiles in 2D vector patches).

    Each matrix cell is drawn as an oblique cube: colored square face (value -> colormap),
    top and right side faces extruded diagonally with neutral shading and thin outlines.
    """
    mat_df, M = _prep_mat(data, row, col, value, z_score=params.get("z_score"))
    nr, nc = M.shape
    lo, hi = float(np.min(M)), float(np.max(M))
    if lo == hi:
        hi = lo + 1.0
    cm = C.get_colormap(palette or "BuPu" if "BuPu" in C.palette_db().get("RColorBrewer", {}) else palette or "YlGnBu", "sequential")
    norm = mcolors.Normalize(lo, hi)
    fig, ax = plt.subplots(figsize=figsize or (max(7.2, nc * 0.48 + 2.5), max(5.2, nr * 0.45 + 2.2)))
    ax.set_aspect("equal")
    # draw from back-left to front-right (i descending so front rows overlap back row side faces properly? In oblique extrusion up-right, draw from top-left/back to bottom-right/front)
    ext = float(params.get("depth", 0.28))  # extrusion offset (dx, dy)
    dx, dy = ext * 0.85, ext * 0.95
    # iterate rows from bottom to top in screen coords? Screen y increases downward here:
    # Use standard math coords y up: row 0 at top -> y = (nr - i)
    for i in range(nr - 1, -1, -1):  # bottom rows drawn first, top rows later (higher z) so side faces visible
        for j in range(nc):
            val = M[i, j]
            y0 = (nr - 1 - i)
            x0 = j
            # side colors (top & right faces)
            top_face = [(x0, y0 + 1), (x0 + dx, y0 + 1 + dy), (x0 + 1 + dx, y0 + 1 + dy), (x0 + 1, y0 + 1)]
            right_face = [(x0 + 1, y0), (x0 + 1 + dx, y0 + dy), (x0 + 1 + dx, y0 + 1 + dy), (x0 + 1, y0 + 1)]
            front_face = [(x0, y0), (x0 + 1, y0), (x0 + 1, y0 + 1), (x0, y0 + 1)]
            col_rgba = cm(norm(val))
            # top face slightly lighter, right side slightly darker
            top_c = tuple(min(1.0, c * 1.08 + 0.03) for c in col_rgba[:3])
            side_c = tuple(c * 0.72 for c in col_rgba[:3])
            ax.add_patch(Polygon(top_face, closed=True, facecolor=top_c, edgecolor="#333333", lw=0.6, zorder=2))
            ax.add_patch(Polygon(right_face, closed=True, facecolor=side_c, edgecolor="#333333", lw=0.6, zorder=2))
            ax.add_patch(Polygon(front_face, closed=True, facecolor=col_rgba, edgecolor="#222222", lw=0.7, zorder=3))
    ax.set_xlim(-0.6, nc + dx + 0.6)
    ax.set_ylim(-0.6, nr + dy + 0.6)
    ax.set_xticks([j + 0.5 + dx * 0.3 for j in range(nc)])
    ax.set_xticklabels(mat_df.columns, rotation=65, ha="right", fontsize=8)
    ax.set_yticks([(nr - 1 - i) + 0.5 for i in range(nr)])
    ax.set_yticklabels(mat_df.index, fontsize=8)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = fig.colorbar(sm, ax=ax, fraction=0.03, pad=0.03)
    cb.set_label(params.get("cb_label", "mat"), fontsize=8)
    cb.outline.set_visible(False)
    if title:
        ax.set_title(title, fontsize=10.5, pad=10)
    return fig


def _wedge_for_sector(cx, cy, r_in, r_out, th1_clock_from_north_deg, th2_clock_from_north_deg, facecolor, edgecolor="white", lw=0.5, alpha=1.0, zorder=3):
    """Create matplotlib Wedge (CCW from East) for sector defined clockwise from North."""
    e1 = 90.0 - th2_clock_from_north_deg
    e2 = 90.0 - th1_clock_from_north_deg
    w = Wedge((cx, cy), r_out, e1, e2, width=r_out - r_in, facecolor=facecolor, edgecolor=edgecolor, lw=lw, alpha=alpha, zorder=zorder)
    return w


def _polar_xy(r, th_clock_from_north_deg):
    rad = math.radians(th_clock_from_north_deg)
    return r * math.sin(rad), r * math.cos(rad)


def _radial_label_params(th_clock_from_north_deg):
    """Return (rotation_deg_in_[-90,90], ha) so text runs outward from center along radial line."""
    out_deg = ((90.0 - th_clock_from_north_deg + 180.0) % 360.0) - 180.0
    if -90.0 <= out_deg <= 90.0:
        return out_deg, "left"
    else:
        rot = out_deg + 180.0 if out_deg < 0 else out_deg - 180.0
        return rot, "right"


def ring_heatmap(data=None, row=None, col=None, value=None, palette=None, title=None, figsize=None, z_score="row", **params):
    """图9.48 环状热图: concentric rings × angular sectors with crisp white gaps, outer group ring & colorbar."""
    mat_df, M = _prep_mat(data, row, col, value, z_score=z_score)
    # limit angular sectors to <= 24 for crisp legible ring segments
    max_c = int(params.get("max_cols", 24))
    if M.shape[1] > max_c:
        M = M[:, :max_c]
        mat_df = mat_df.iloc[:, :max_c]
    max_r = int(params.get("max_rings", 10))
    if M.shape[0] > max_r:
        M = M[:max_r, :]
        mat_df = mat_df.iloc[:max_r, :]
    nr, nc = M.shape
    # Diverging colormap by default so positive/negative Z-score ring sectors pop with clear white gaps
    pal = palette or "RdBu_r"
    cm = C.get_colormap(pal, "diverging" if palette is None else None)
    if palette is not None:
        cm = C.get_colormap(palette)
    absmax = float(np.max(np.abs(M))) or 1.0
    norm = mcolors.Normalize(-absmax, absmax) if palette is None else mcolors.Normalize(float(np.min(M)), float(np.max(M)))

    fig, ax = plt.subplots(figsize=figsize or (8.4, 7.8))
    r_inner = 1.75
    ring_w = 0.42
    span_per_col = 360.0 / nc
    # 3 outer group bands partitioning angular sectors
    grp_defs = [("Group I", 0, max(1, nc // 3), "#4DBBD5"), ("Group II", max(1, nc // 3), max(2, 2 * nc // 3), "#E64B35"),
                ("Group III", max(2, 2 * nc // 3), nc, "#00A087")]
    r_ring_top = r_inner + nr * ring_w

    for j in range(nc):
        th1 = j * span_per_col + 0.35
        th2 = (j + 1) * span_per_col - 0.35
        th_mid = (th1 + th2) / 2.0
        for i in range(nr):
            ri = r_inner + i * ring_w
            ro = ri + ring_w
            col_hex = C.rgb_to_hex(np.array(cm(norm(M[i, j]))[:3]))
            ax.add_patch(_wedge_for_sector(0, 0, ri, ro, th1, th2, col_hex, edgecolor="white", lw=0.85, zorder=3))
        # Outer group annotation ring
        for gname, a_j, b_j, gcol in grp_defs:
            if a_j <= j < b_j:
                ax.add_patch(_wedge_for_sector(0, 0, r_ring_top + 0.08, r_ring_top + 0.46, th1 - 0.35, th2 + 0.35, gcol, edgecolor="white", lw=0.4, zorder=3))
        # Outer gene label tangential along arc
        r_lab = r_ring_top + 0.74
        lx, ly = _polar_xy(r_lab, th_mid)
        rot_t = 90.0 - th_mid
        norm_r = ((rot_t + 90.0) % 180.0) - 90.0
        ax.text(lx, ly, str(mat_df.columns[j])[:9], rotation=norm_r, rotation_mode="anchor",
                ha="center", va="center", fontsize=6.8, fontweight="bold", color="#222222")

    # Inner white hub with clean label
    ax.add_patch(Circle((0, 0), r_inner * 0.97, facecolor="white", edgecolor="#DDDDDD", lw=0.8, zorder=4))
    ax.text(0, 0, f"Ring heatmap\n{nr} rings × {nc} sectors", ha="center", va="center", fontsize=7.5, color="#444444", zorder=5)
    # Radial guide line at North spoke to show inner->outer direction
    r_outer = r_ring_top + 0.46
    ax.plot([0, 0], [r_inner * 0.98, r_ring_top], color="#333333", lw=0.7, ls="--", zorder=5)
    ax.set_xlim(-r_outer * 1.30, r_outer * 1.30)
    ax.set_ylim(-r_outer * 1.26, r_outer * 1.28)
    ax.set_aspect("equal")
    ax.axis("off")

    cax = fig.add_axes([0.88, 0.26, 0.024, 0.42])
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=cm), cax=cax)
    cb.outline.set_visible(False)
    cb.set_label("Z-score" if palette is None else "Value", fontsize=8)
    handles_g = [Line2D([0], [0], marker="s", color="none", markerfacecolor=g[3], markersize=9, label=g[0]) for g in grp_defs]
    ax.legend(handles=handles_g, title="Outer groups", loc="upper left", bbox_to_anchor=(0.0, 1.0), frameon=False, fontsize=8)
    if title:
        fig.suptitle(title, fontsize=11, y=0.98)
    return fig


def ring_heatmap_advanced(data=None, palette=None, title=None, figsize=None, **params):
    """图9.49 进阶版环状热图: inner discrete category ring + outer group color ring + outer sector bars + radial labels.

    Uses Wedge geometry (identical layout to geom_tile + geom_rect with coord_radial on Cartesian canvas).
    """
    rng = np.random.default_rng(int(params.get("seed", 42)))
    n_items = int(params.get("n_items", 40))
    group_names = params.get("group_names") or ["Microbiota", "Metabolites", "Pathways", "Immune"]
    groups = [group_names[i % len(group_names)] for i in range(n_items)]
    discrete_vals = [rng.choice(["A", "B", "C"]) for _ in range(n_items)]
    counts = rng.integers(8, 60, n_items)
    labels = [f"F{i+1:02d}" for i in range(n_items)]

    if data is not None:
        df = C.load_table(data)
        if "group" in df.columns:
            groups = df["group"].astype(str).tolist()
        if "category" in df.columns:
            discrete_vals = df["category"].astype(str).tolist()
        if "value" in df.columns:
            counts = C.to_numeric(df["value"]).fillna(0).values
        elif "count" in df.columns:
            counts = C.to_numeric(df["count"]).fillna(0).values
        if "label" in df.columns:
            labels = df["label"].astype(str).tolist()
        n_items = len(df)
        group_names = C.as_categories(pd.Series(groups))

    cat_levels = C.as_categories(pd.Series(discrete_vals))
    cat_cols = C.get_qualitative_colors(max(len(cat_levels), 1), "Set1")
    cat_cmap = {c: cat_cols[i] for i, c in enumerate(cat_levels)}
    grp_cols_list = C.get_qualitative_colors(max(len(group_names), 1), "Paired")
    grp_cmap = {g: grp_cols_list[i % len(grp_cols_list)] for i, g in enumerate(group_names)}

    fig, ax = plt.subplots(figsize=figsize or (8.8, 8.2))
    r_tile_in, r_tile_out = 1.75, 3.35
    r_grp_in, r_grp_out = 3.48, 3.95
    r_bar_bottom = 4.10
    counts_arr = np.asarray(counts, dtype=float)
    max_h_bar = 1.55
    bar_scale = max_h_bar / (float(np.max(counts_arr)) + 1e-9)
    span = 360.0 / n_items

    for i in range(n_items):
        th1 = i * span + 0.6
        th2 = (i + 1) * span - 0.6
        th_mid = (i + 0.5) * span
        # inner multi-ring heatmap sectors (3 concentric rings with continuous values) + thin discrete marker ring
        cm_adv = C.get_colormap("scico_vik", "diverging")
        for hr_i in range(3):
            r_a = r_tile_in + hr_i * 0.53
            r_b = r_a + 0.53
            syn_val = ((counts_arr[i] / (max(counts_arr) + 1e-9)) - 0.5) * 2.0 + (hr_i - 1) * 0.55 + math.sin(i * 0.7 + hr_i) * 0.45
            norm_v = float(np.clip((syn_val + 1.5) / 3.0, 0.0, 1.0))
            fc_hr = C.rgb_to_hex(np.array(cm_adv(norm_v)[:3]))
            ax.add_patch(_wedge_for_sector(0, 0, r_a, r_b, th1, th2, fc_hr, edgecolor="white", lw=0.65))
        # discrete annotation strip between heatmap and group ring
        ax.add_patch(_wedge_for_sector(0, 0, 3.40, 3.45, th1, th2, cat_cmap[discrete_vals[i]], edgecolor="none", lw=0))
        # middle group color ring
        ax.add_patch(_wedge_for_sector(0, 0, r_grp_in, r_grp_out, th1, th2, grp_cmap[groups[i]], edgecolor="white", lw=0.4))
        # outer radial bar sector
        hb = max(0.05, counts_arr[i] * bar_scale)
        ax.add_patch(_wedge_for_sector(0, 0, r_bar_bottom, r_bar_bottom + hb, th1, th2, grp_cmap[groups[i]], edgecolor="white", lw=0.2, alpha=0.92))
        # radial label outside bar
        lx, ly = _polar_xy(r_bar_bottom + hb + 0.14, th_mid)
        rot, ha = _radial_label_params(th_mid)
        ax.text(lx, ly, str(labels[i]), rotation=rot, rotation_mode="anchor", ha=ha, va="center", fontsize=7, color="#222222")

    # Inner hole circle + label
    ax.add_patch(Circle((0, 0), r_tile_in * 0.98, facecolor="white", edgecolor="none", zorder=5))
    ax.text(0, 0, "Radial\nannotated\nheatmap", ha="center", va="center", fontsize=8.5, color="#333333", zorder=6, linespacing=1.3)
    lim = r_bar_bottom + max_h_bar + 1.55
    ax.set_xlim(-lim * 1.12, lim * 1.12)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axis("off")

    handles_cat = [Line2D([0], [0], marker="s", color="none", markerfacecolor=cat_cmap[c], markersize=8, label=f"Category {c}") for c in cat_levels]
    handles_grp = [Line2D([0], [0], marker="s", color="none", markerfacecolor=grp_cmap[g], markersize=8, label=str(g)) for g in group_names]
    leg1 = ax.legend(handles=handles_cat, title="Inner ring (Set1)", loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False, fontsize=8, title_fontsize=8.5)
    ax.add_artist(leg1)
    ax.legend(handles=handles_grp, title="Group (Paired)", loc="upper left", bbox_to_anchor=(1.02, 0.74), frameon=False, fontsize=8, title_fontsize=8.5)
    if title:
        fig.suptitle(title, fontsize=11.5, y=0.97)
    return fig


# ---------------------------------------------------------------------------
# Correlation heatmaps (corrplot circle / pie + significance)
# ---------------------------------------------------------------------------

def _compute_corr(data=None, row=None, col=None, method="pearson"):
    if data is None:
        return make_demo_data("corr_square").values, list(make_demo_data("corr_square").columns), None
    # If numeric square-ish matrix already -> treat as correlation matrix if all |values| <= 1.05; else compute corr across columns
    df = C.load_table(data)
    ncols = C.numeric_cols(df)
    if len(ncols) >= 2 and len(ncols) == len(df.columns) and len(df) == len(ncols):
        vals = df[ncols].values.astype(float)
        if np.max(np.abs(vals)) <= 1.05 and np.allclose(np.diag(vals), 1.0, atol=0.05):
            return vals, list(df.columns), None
    mat_df = C.to_matrix(data, row=row, col=col, value=params_get_value(params)) if (row or col) else df[ncols]
    X = mat_df.values.astype(float)
    n_vars = X.shape[1]
    names = [str(c) for c in mat_df.columns]
    R = np.eye(n_vars)
    P = np.ones((n_vars, n_vars))
    for i in range(n_vars):
        for j in range(i + 1, n_vars):
            fn = sps.spearmanr if method == "spearman" else sps.pearsonr
            r, p = fn(X[:, i], X[:, j])
            R[i, j] = R[j, i] = r if np.isfinite(r) else 0.0
            P[i, j] = P[j, i] = p if np.isfinite(p) else 1.0
    return R, names, P


def params_get_value(params):
    return params.get("value")


def _hclust_order(R):
    d = np.clip(1.0 - np.abs(R), 0, 2)
    np.fill_diagonal(d, 0.0)
    # condensed upper triangle
    iu = np.triu_indices_from(d, k=1)
    Z = linkage(d[iu], method="average")
    return leaves_list(Z)


def corr_circle_heatmap(data=None, row=None, col=None, palette=None, title=None, figsize=None, **params):
    """图9.50 组内相关性热图: corrplot(method='circle', order='hclust') style."""
    R, names, _ = _compute_corr(data, row, col, method=params.get("method", "pearson"))
    n = len(names)
    order = _hclust_order(R) if params.get("order_hclust", True) and n > 2 else list(range(n))
    R = R[np.ix_(order, order)]
    names_ord = [names[i] for i in order]
    cm = C.get_colormap(palette or "RdBu_r", "diverging")
    norm = mcolors.TwoSlopeNorm(0, vmin=-1, vmax=1)
    ptype = params.get("type", "full")  # 'full', 'lower', 'upper'
    shape = params.get("shape", "circle")  # 'circle' or 'square'

    fig, ax = plt.subplots(figsize=figsize or (max(6.4, n * 0.42 + 2.2), max(5.8, n * 0.42 + 2.0)))
    ax.set_xlim(-0.5, n - 0.5)
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_aspect("equal")
    ppdu = _points_per_data_unit(ax)
    max_r_data = 0.45
    for i in range(n):  # display row 0 at top
        for j in range(n):
            y = i
            x = j
            if ptype == "lower" and j > i:
                continue
            if ptype == "upper" and j < i:
                continue
            r = float(np.clip(R[i, j], -1, 1))
            col_hex = C.rgb_to_hex(np.array(cm(norm(r))[:3]))
            if shape == "square":
                side_data = 0.90 * (0.25 + 0.75 * abs(r))
                s_pts2 = (side_data * ppdu) ** 2
                ax.scatter([x], [y], marker="s", s=s_pts2, color=col_hex, edgecolor="white", lw=0.6, zorder=3)
            else:
                # corrplot circle: radius proportional to |r| (with tiny floor for visibility of near-zero values)
                rad_data = max_r_data * abs(r) if abs(r) > 0.01 else 0.02
                diam_pts = 2.0 * rad_data * ppdu
                ax.scatter([x], [y], marker="o", s=diam_pts ** 2, color=col_hex, edgecolor="#444444", lw=0.35, zorder=3)
            if params.get("show_numbers", False):
                ax.text(x, y, f"{r:.2f}", ha="center", va="center", fontsize=6, color=C.readable_text_color(col_hex) if abs(r) > 0.4 else "#222222", zorder=4)
    ax.set_xlim(-0.65, n - 0.35)
    ax.set_ylim(n - 0.35, -0.65)
    ax.set_xticks(range(n)); ax.set_xticklabels(names_ord, rotation=45, ha="left", fontsize=8)
    ax.xaxis.tick_top()
    ax.set_yticks(range(n)); ax.set_yticklabels(names_ord, fontsize=8)
    ax.set_aspect("equal")
    ax.grid(True, color="#EEEEEE", lw=0.5)
    for sp in ax.spines.values():
        sp.set_visible(False)
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = fig.colorbar(sm, ax=ax, fraction=0.035, pad=0.04, ticks=[-1, -0.5, 0, 0.5, 1])
    cb.outline.set_visible(False)
    cb.set_label("Correlation r", fontsize=8)
    ax.set_title(title or "Correlation matrix heatmap (corrplot circle, hclust order)", fontsize=10, pad=38)
    return fig


def corr_pval_heatmap(data=None, row=None, col=None, palette=None, title=None, figsize=None, **params):
    """图9.51 组内相关性热图添加P值: tiles colored by r + real p-value significance stars."""
    R, names, P = _compute_corr(data, row, col, method=params.get("method", "spearman"))
    n = len(names)
    if P is None:
        # Reconstruct p-values from correlation r via t-distribution given effective sample size n_obs
        n_obs = float(params.get("n_obs", 50))
        P = np.ones((n, n), dtype=float)
        for ii in range(n):
            for jj in range(ii + 1, n):
                rr = min(abs(float(R[ii, jj])), 0.9999)
                t_stat = rr * math.sqrt((n_obs - 2.0) / max(1e-6, 1.0 - rr * rr))
                pv_ij = float(2.0 * sps.t.sf(t_stat, max(1.0, n_obs - 2.0)))
                P[ii, jj] = P[jj, ii] = pv_ij
        np.fill_diagonal(P, 0.0)
    order = _hclust_order(R) if params.get("order_hclust", True) and n > 2 else list(range(n))
    R = R[np.ix_(order, order)]
    P = P[np.ix_(order, order)]
    names_ord = [names[i] for i in order]
    cm = C.get_colormap(palette or "RdBu_r", "diverging")
    norm = mcolors.TwoSlopeNorm(0, vmin=-1, vmax=1)
    fig, ax = plt.subplots(figsize=figsize or (max(6.4, n * 0.42 + 2.2), max(5.8, n * 0.42 + 2.0)))
    for i in range(n):
        for j in range(n):
            r = float(np.clip(R[i, j], -1, 1))
            p = float(P[i, j])
            alpha_cell = 1.0 if (i == j or p < 0.05) else (0.32 if params.get("dim_ns", True) else 1.0)
            col_hex = C.rgb_to_hex(np.array(cm(norm(r))[:3]))
            rect = Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=col_hex, edgecolor="white", lw=1.0, alpha=alpha_cell, zorder=2)
            ax.add_patch(rect)
            if i != j:
                stars = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
                if stars:
                    ax.text(j, i, stars, ha="center", va="center", fontsize=11, color="#111111", fontweight="bold", zorder=4)
                elif params.get("cross_ns", False):
                    ax.plot([j - 0.3, j + 0.3], [i - 0.3, i + 0.3], color="#888888", lw=0.7, zorder=4)
                    ax.plot([j - 0.3, j + 0.3], [i + 0.3, i - 0.3], color="#888888", lw=0.7, zorder=4)
                if params.get("show_r", True):
                    ax.text(j, i + 0.24, f"{r:.2f}", ha="center", va="center", fontsize=5.8, color="#333333", zorder=4)
    ax.set_xlim(-0.5, n - 0.5); ax.set_ylim(n - 0.5, -0.5)
    ax.set_xticks(range(n)); ax.set_xticklabels(names_ord, rotation=45, ha="left", fontsize=8)
    ax.xaxis.tick_top()
    ax.set_yticks(range(n)); ax.set_yticklabels(names_ord, fontsize=8)
    ax.set_aspect("equal")
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = fig.colorbar(sm, ax=ax, fraction=0.035, pad=0.04, ticks=[-1, -0.5, 0, 0.5, 1])
    cb.outline.set_visible(False)
    fig.text(0.5, 0.015, "* P < 0.05    ** P < 0.01    *** P < 0.001  (浅色 = P ≥ 0.05)", ha="center", fontsize=8, color="#333333")
    ax.set_title(title or "Correlation heatmap with significance stars (P 值相关热图)", fontsize=10, pad=42)
    return fig


def corr_pie_heatmap(data=None, row=None, col=None, palette=None, title=None, figsize=None, **params):
    """图9.52 饼状热图: corrplot(method='pie') — sector angle proportional to |r|."""
    R, names, _ = _compute_corr(data, row, col, method=params.get("method", "pearson"))
    n = len(names)
    order = _hclust_order(R) if params.get("order_hclust", True) and n > 2 else list(range(n))
    R = R[np.ix_(order, order)]
    names_ord = [names[i] for i in order]
    cm = C.get_colormap(palette or "RdBu_r", "diverging")
    norm = mcolors.TwoSlopeNorm(0, vmin=-1, vmax=1)
    fig, ax = plt.subplots(figsize=figsize or (max(6.4, n * 0.42 + 2.2), max(5.8, n * 0.42 + 2.0)))
    for i in range(n):
        for j in range(n):
            r = float(np.clip(R[i, j], -1, 1))
            col_hex = C.rgb_to_hex(np.array(cm(norm(r))[:3]))
            # background circle (white/pale gray)
            ax.add_patch(Circle((j, i), 0.38, facecolor="#F7F7F7", edgecolor="none", zorder=1))
            # pie wedge: corrplot fills proportion |r| of full circle (360*|r| degrees) starting from top
            span_deg = 360.0 * abs(r)
            th1 = 90 - span_deg
            th2 = 90
            if span_deg > 0.5:
                ax.add_patch(Wedge((j, i), 0.38, th1, th2, facecolor=col_hex, edgecolor=col_hex, lw=0.3, zorder=2))
            ax.add_patch(Circle((j, i), 0.38, facecolor="none", edgecolor="#666666", lw=0.6, zorder=3))
    ax.set_xlim(-0.6, n - 0.4); ax.set_ylim(n - 0.4, -0.6)
    ax.set_xticks(range(n)); ax.set_xticklabels(names_ord, rotation=45, ha="left", fontsize=8)
    ax.xaxis.tick_top()
    ax.set_yticks(range(n)); ax.set_yticklabels(names_ord, fontsize=8)
    ax.set_aspect("equal")
    for sp in ax.spines.values():
        sp.set_visible(False)
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = fig.colorbar(sm, ax=ax, fraction=0.035, pad=0.04, ticks=[-1, -0.5, 0, 0.5, 1])
    cb.outline.set_visible(False)
    cb.set_label("Correlation r", fontsize=8)
    ax.set_title(title or "Pie-sector correlation heatmap (corrplot method='pie')", fontsize=10, pad=42)
    return fig
