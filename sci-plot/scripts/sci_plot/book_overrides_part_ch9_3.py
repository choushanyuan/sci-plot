# -*- coding: utf-8 -*-
"""Bespoke Python reproductions for textbook Figures 9.51 - 9.79 (29 figures).
Completes Chapter 9 (all 79 figures have bespoke Python implementations).
"""
from __future__ import annotations

import math
from typing import Dict

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.transforms as mtransforms
import matplotlib.font_manager as fm
from matplotlib.patches import Rectangle, Polygon, Circle, Wedge, FancyBboxPatch, PathPatch
from matplotlib.path import Path
from matplotlib.collections import PatchCollection
from scipy.stats import gaussian_kde, ttest_ind, wilcoxon
from scipy.cluster.hierarchy import linkage, dendrogram, leaves_list
from scipy.spatial.distance import pdist, squareform
from scipy.optimize import minimize
from PIL import Image, ImageDraw, ImageFont

from ._book_py_helpers import (
    CASSETT1, DATA_DIR, load_ds, resolve_palette, theme_classic, theme_test, theme_grey,
    bracket, linear_gradient_patch, repel_labels,
)
from .book_overrides_part_ch9_2 import _cassatt_cmap, _make_heat1_wide
from .book_overrides_part_ch9_1 import _heart_marker, _loess_line


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------
def _corrplot_cmap():
    return mcolors.LinearSegmentedColormap.from_list("cor_r", ["#67001F", "#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#F7F7F7",
                                                                "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC", "#053061"])


def _cld_letters(values_by_group: dict) -> dict:
    """Compact letter display from pairwise t-tests (simple greedy assignment)."""
    items = sorted(values_by_group.items(), key=lambda kv: -np.mean(kv[1]))
    letters = {k: "" for k, _ in items}
    alphabet = "abcdefghij"
    assigned_cols = []  # list of (char, set of group keys sharing)
    for k, v in items:
        placed = False
        for idx, (ch, members) in enumerate(assigned_cols):
            ok = True
            for m in members:
                # non-overlapping groups shouldn't share letter if significantly different
                _, pv = ttest_ind(v, values_by_group[m], equal_var=False)
                if pv < 0.05:
                    ok = False
                    break
            if ok:
                letters[k] += ch
                assigned_cols[idx][1].add(k)
                placed = True
        if not placed or letters[k] == "":
            ch = alphabet[len(assigned_cols) % len(alphabet)]
            assigned_cols.append((ch, {k}))
            letters[k] += ch
    return letters


def _draw_table_manual(ax, col_labels, rows_data, col_widths, aligns=None, spanners=None,
                       cell_bg_fn=None, cell_style_fn=None, row_h=0.46, header_h=0.52, title_txt=None, spanner_h=0.42):
    """Render a publication-grade vector table inside ax (coords in unit rows)."""
    ax.axis("off")
    n_cols = len(col_labels)
    total_w = sum(col_widths)
    xs_cum = np.cumsum([0.0] + list(col_widths))
    n_rows = len(rows_data)
    # Vertical coordinate stack from top: title, spanner, header, body
    y_cursor = 0.0
    top_line_y = y_cursor
    if title_txt:
        y_cursor -= 0.55
        ax.text(total_w / 2, y_cursor + 0.27, title_txt, ha="center", va="center", fontsize=12.5, fontweight="bold", color="black")
    y_cursor -= 0.14

    # Spanner row
    if spanners:
        for (label, c_start, c_end) in spanners:
            xa, xb = xs_cum[c_start], xs_cum[c_end]
            ax.text((xa + xb) / 2, y_cursor - spanner_h * 0.42, label, ha="center", va="center", fontsize=10, color="black")
            ax.plot([xa + 0.06, xb - 0.06], [y_cursor - spanner_h + 0.04, y_cursor - spanner_h + 0.04], color="black", lw=0.8)
        y_cursor -= spanner_h

    # Header labels
    y_header_top = y_cursor
    ax.add_patch(Rectangle((0, y_cursor - header_h), total_w, header_h, fc="white", ec="none", zorder=1))
    for j, lab in enumerate(col_labels):
        xc = (xs_cum[j] + xs_cum[j + 1]) / 2
        ha = aligns[j] if aligns else "center"
        tx = xc if ha == "center" else (xs_cum[j] + 0.12 if ha == "left" else xs_cum[j + 1] - 0.12)
        ax.text(tx, y_cursor - header_h / 2, lab, ha=ha, va="center", fontsize=10, fontweight="bold", color="black")
    y_cursor -= header_h
    # Header bottom line & top line
    ax.plot([0, total_w], [top_line_y, top_line_y], color="black", lw=1.3, clip_on=False)
    ax.plot([0, total_w], [y_cursor, y_cursor], color="black", lw=1.0, clip_on=False)

    # Body rows
    for i, rvals in enumerate(rows_data):
        y0 = y_cursor - (i + 1) * row_h
        for j in range(n_cols):
            bg = cell_bg_fn(i, j, rvals) if cell_bg_fn else None
            if bg:
                ax.add_patch(Rectangle((xs_cum[j], y0), col_widths[j], row_h, fc=bg, ec="none", zorder=1))
            txt_col, bold = ("black", False)
            if cell_style_fn:
                txt_col, bold = cell_style_fn(i, j, rvals)
            ha = aligns[j] if aligns else "center"
            xc = (xs_cum[j] + xs_cum[j + 1]) / 2
            tx = xc if ha == "center" else (xs_cum[j] + 0.12 if ha == "left" else xs_cum[j + 1] - 0.12)
            ax.text(tx, y0 + row_h / 2, str(rvals[j]), ha=ha, va="center", fontsize=9.8,
                    color=txt_col, fontweight="bold" if bold else "normal", zorder=3)
    y_bot = y_cursor - n_rows * row_h
    ax.plot([0, total_w], [y_bot, y_bot], color="black", lw=1.3, clip_on=False)
    pad_x = total_w * 0.01
    ax.set_xlim(-pad_x, total_w + pad_x)
    ax.set_ylim(y_bot - row_h * 0.45, top_line_y + 0.32)


def _sankey_band(ax, x0, x1, ya0, yb0, ya1, yb1, color, alpha=0.4, zorder=1, edge="none"):
    """Draw smooth S-curve flow band from source interval [ya0, yb0] at x0 to target [ya1, yb1] at x1."""
    t = np.linspace(0, 1, 40)
    s = 3 * t ** 2 - 2 * t ** 3
    xs = x0 + (x1 - x0) * t
    y_top = yb0 + (yb1 - yb0) * s
    y_bot = ya0 + (ya1 - ya0) * s
    poly = np.column_stack([np.concatenate([xs, xs[::-1]]), np.concatenate([y_top, y_bot[::-1]])])
    ax.add_patch(Polygon(poly, closed=True, facecolor=color, edgecolor=edge, lw=0.3, alpha=alpha, zorder=zorder))
    return poly


def _squarify_layout(sizes, x, y, dx, dy):
    """Classic squarified treemap algorithm returning list of (x, y, w, h) rects matching sizes order."""
    total = float(sum(sizes))
    if total <= 0:
        return []
    norm = [s / total * dx * dy for s in sizes]
    rects = []
    cur = [x, y, dx, dy]

    def worst(row, length):
        if not row:
            return float("inf")
        s = sum(row)
        mx, mn = max(row), min(row)
        return max((length * length * mx) / (s * s), (s * s) / (length * length * mn))

    def layout_row(row):
        nonlocal cur
        s = sum(row)
        cx, cy, cdx, cdy = cur
        out = []
        if cdx >= cdy:
            # vertical strip on left of width s / cdy
            w = s / cdy
            yy = cy
            for r in row:
                hh = r / w if w > 0 else 0
                out.append((cx, yy, w, hh))
                yy += hh
            cur = [cx + w, cy, max(0.0, cdx - w), cdy]
        else:
            hh_tot = s / cdx
            yy = cy
            for r in row:
                ww = r / hh_tot if hh_tot > 0 else 0
                out.append((cx, yy, ww, hh_tot))
                yy += 0  # horizontal row stacked along x
            # Correct horizontal layout along x:
            out = []
            xx = cx
            for r in row:
                ww = r / hh_tot if hh_tot > 0 else 0
                out.append((xx, cy, ww, hh_tot))
                xx += ww
            cur = [cx, cy + hh_tot, cdx, max(0.0, cdy - hh_tot)]
        return out

    remaining = list(norm)
    row = []
    while remaining:
        short = min(cur[2], cur[3])
        val = remaining[0]
        if not row or worst(row + [val], short) <= worst(row, short):
            row.append(val)
            remaining.pop(0)
        else:
            rects.extend(layout_row(row))
            row = []
    if row:
        rects.extend(layout_row(row))
    return rects


def _draw_bamboo(ax):
    """Vector black bamboo icon in unit axes (0..1)."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((0.47, 0.08), 0.06, 0.82, fc="black", ec="none"))
    for yy in [0.27, 0.46, 0.65, 0.82]:
        ax.add_patch(Rectangle((0.455, yy - 0.012), 0.09, 0.024, fc="black", ec="none"))
    ax.plot([0.49, 0.31], [0.28, 0.43], color="black", lw=3.0, solid_capstyle="round")

    def leaf(x0, y0, x1, y1, w):
        ang = math.atan2(y1 - y0, x1 - x0)
        nx, ny = -math.sin(ang) * w, math.cos(ang) * w
        mx, my = (x0 + x1) / 2 + nx, (y0 + y1) / 2 + ny
        mx2, my2 = (x0 + x1) / 2 - nx, (y0 + y1) / 2 - ny
        ax.add_patch(Polygon([(x0, y0), (mx, my), (x1, y1), (mx2, my2)], closed=True, fc="black", ec="none"))

    leaf(0.50, 0.46, 0.28, 0.58, 0.034)
    leaf(0.50, 0.46, 0.73, 0.60, 0.036)
    leaf(0.50, 0.65, 0.68, 0.76, 0.032)
    leaf(0.50, 0.65, 0.34, 0.74, 0.028)
    leaf(0.31, 0.43, 0.20, 0.52, 0.028)
    leaf(0.31, 0.43, 0.22, 0.34, 0.025)


def _wordcloud_vector(ax, words, freqs, mode="oval", seed=42, colors=None, cmap=None, norm=None, max_words=240):
    """Pixel-mask collision-free vector word cloud; words rendered as editable matplotlib text."""
    rng = np.random.default_rng(seed)
    Wg, Hg = 440, 360
    occ = np.zeros((Hg, Wg), dtype=bool)
    yy, xx = np.mgrid[0:Hg, 0:Wg]
    xn = (xx - Wg / 2) / (Wg * 0.46)
    yn = (Hg / 2 - yy) / (Hg * 0.46)
    if mode == "heart":
        f = (xn ** 2 + yn ** 2 - 1.0) ** 3 - (xn ** 2) * (yn ** 3)
        allowed = f <= 0.0
    else:
        allowed = (xn / 1.0) ** 2 + (yn / 0.95) ** 2 <= 1.0

    font_path = fm.findfont("DejaVu Sans")
    # Pre-load font cache by size
    font_cache = {}

    def get_font(px_size):
        key = max(8, int(px_size))
        if key not in font_cache:
            font_cache[key] = ImageFont.truetype(font_path, key)
        return font_cache[key]

    pairs = sorted(zip(words, freqs), key=lambda t: -t[1])[:max_words]
    fmax = max(p[1] for p in pairs)
    fmin = min(p[1] for p in pairs)

    # Output canvas mapping: x in [-10, 10], y in [-8, 8]
    X0, X1, Y0, Y1 = -10.0, 10.0, -8.0, 8.0
    ax.set_xlim(X0, X1)
    ax.set_ylim(Y0, Y1)
    ax.set_aspect("equal")
    ax.axis("off")

    placed_count = 0
    for idx, (w, fr) in enumerate(pairs):
        # Area-proportional font size in figure points
        frac = (fr - fmin) / max(1e-6, fmax - fmin)
        if mode == "heart":
            fs = 5.0 + 26.0 * (frac ** 1.35)
            max_try = 900
        else:
            fs = 5.5 + 30.0 * (frac ** 1.35)
            max_try = 700
        # Pixel size at our mask resolution (approx scale 440 px / 20 units / 72dpi; ~2.4 px per pt)
        px_size = fs * 1.55
        is_vert = (rng.uniform() < (0.14 if mode != "heart" else 0.08))
        fnt = get_font(px_size)
        tmp_im = Image.new("L", (int(px_size * max(len(w), 4) * 0.9) + 40, int(px_size * 2.2) + 30), 0)
        dr = ImageDraw.Draw(tmp_im)
        dr.text((12, 8), w, font=fnt, fill=255)
        arr = (np.array(tmp_im) > 100)
        rows_nz = np.where(arr.any(axis=1))[0]
        cols_nz = np.where(arr.any(axis=0))[0]
        if len(rows_nz) == 0 or len(cols_nz) == 0:
            continue
        crop = arr[rows_nz[0]:rows_nz[-1] + 1, cols_nz[0]:cols_nz[-1] + 1]
        if is_vert:
            crop = np.rot90(crop, k=1)
        ch, cw = crop.shape
        if ch >= Hg - 2 or cw >= Wg - 2:
            continue
        # Spiral search around center
        found = None
        a0 = rng.uniform(0, 2 * math.pi)
        for step in range(max_try):
            th = a0 + step * 0.42
            rad = 0.65 * step ** 0.92
            cx = int(Wg / 2 + rad * math.cos(th))
            cy = int(Hg / 2 + rad * math.sin(th) * 0.92)
            x0p = cx - cw // 2
            y0p = cy - ch // 2
            if x0p < 1 or y0p < 1 or x0p + cw >= Wg - 1 or y0p + ch >= Hg - 1:
                continue
            sub_allowed = allowed[y0p:y0p + ch, x0p:x0p + cw]
            if not np.all(sub_allowed[crop]):
                continue
            sub_occ = occ[y0p:y0p + ch, x0p:x0p + cw]
            if np.any(sub_occ[crop]):
                continue
            found = (x0p, y0p)
            break
        if found is None:
            continue
        x0p, y0p = found
        occ[y0p:y0p + ch, x0p:x0p + cw] |= crop
        # Map pixel center to data coords
        px_cx = x0p + cw / 2.0
        px_cy = y0p + ch / 2.0
        dx_data = X0 + (px_cx / Wg) * (X1 - X0)
        dy_data = Y1 - (px_cy / Hg) * (Y1 - Y0)
        if colors is not None:
            col = colors[idx % len(colors)]
        else:
            col = cmap(norm(math.log(fr))) if cmap is not None else "#333333"
        ax.text(dx_data, dy_data, w, fontsize=fs, color=col, rotation=90 if is_vert else 0,
                ha="center", va="center", fontweight="normal", zorder=3)
        placed_count += 1
    return placed_count


# ---------------------------------------------------------------------------
# 9.51 - 9.59
# ---------------------------------------------------------------------------
def py_9_51(data=None, palette=None, **kw):
    df = load_ds("mtcars")
    cols_use = ["mpg", "cyl", "disp", "hp", "drat", "wt", "qsec", "vs", "am", "gear", "carb"]
    cols_use = [c for c in cols_use if c in df.columns]
    M = df[cols_use].values.astype(float)
    n_v = len(cols_use)
    # Pairwise correlation and p-values
    from scipy.stats import pearsonr
    C = np.eye(n_v)
    P = np.zeros((n_v, n_v))
    for i in range(n_v):
        for j in range(n_v):
            if i != j:
                r, pv = pearsonr(M[:, i], M[:, j])
                C[i, j] = r
                P[i, j] = pv
    # corrplot order="hclust"
    dist_c = np.clip(1 - C, 0, 2)
    dist_c = 0.5 * (dist_c + dist_c.T)
    np.fill_diagonal(dist_c, 0)
    Z = linkage(squareform(dist_c, checks=False), method="average")
    order = list(leaves_list(Z))
    C_ord = C[np.ix_(order, order)]
    P_ord = P[np.ix_(order, order)]
    names_ord = [cols_use[i] for i in order]

    cmap = _corrplot_cmap()
    norm = mcolors.Normalize(-1, 1)
    fig = plt.figure(figsize=(7.6, 6.8))
    ax = fig.add_axes([0.13, 0.15, 0.78, 0.78])
    ax.set_aspect("equal")

    # R corrplot type="lower": row 0 (carb) at TOP-left, lower-left triangle col_idx <= row_idx (like R plot 9.51 where carb is top row and has 1 big circle at left!)
    for r_i in range(n_v):
        y = n_v - 1 - r_i
        for c_i in range(r_i + 1):
            r = C_ord[r_i, c_i]
            rad = 0.47 * math.sqrt(abs(r))
            ax.add_patch(Circle((c_i, y), rad, facecolor=cmap(norm(r)), edgecolor="none", zorder=2))
            if r_i == c_i or True:
                # R 9.51: diagonal cells have "***" in white, off-diagonal cells have significance stars only? Look at R 9.51:
                # In R 9.51 diagonal cells have "***" (white) and off-diagonal cells ALSO have "***" or "*" in white (insig="label_sig" labels all significant cells with stars, not numbers)!
                pv = P_ord[r_i, c_i]
                stars = "***" if pv < 0.001 else ("**" if pv < 0.01 else ("*" if pv < 0.05 else ""))
                # R 9.51 shows stars on ALL off-diagonal/diagonal sig cells (red ns? insignificant cells shown pale circle with '*'). Add stars white centered.
                if stars:
                    ax.text(c_i, y, stars, ha="center", va="center", fontsize=9.5 if len(stars) == 3 else 10.5,
                            color="white", fontweight="bold", zorder=4)

    # Grid cell borders light grey like corrplot
    for i in range(n_v + 1):
        ax.plot([0, i, i], [i - 0.5, i - 0.5, i - 0.5], color="none")
    ax.set_xlim(-0.6, n_v - 0.3)
    ax.set_ylim(-0.7, n_v + 0.1)
    # Diagonal variable labels above-right of each diagonal circle (tl.srt=0)
    for i, nm in enumerate(names_ord):
        ax.text(i + 0.5, (n_v - 1 - i) + 0.42, nm, fontsize=9.5, color="black", ha="left", va="bottom")
    ax.set_xticks([])
    ax.set_yticks(np.arange(n_v))
    ax.set_yticklabels(names_ord[::-1], fontsize=9.5, color="black")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)

    cax = fig.add_axes([0.22, 0.055, 0.62, 0.03])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="horizontal")
    cb.set_ticks(np.arange(-1, 1.01, 0.2))
    cb.ax.tick_params(labelsize=8.5)
    return fig


def py_9_52(data=None, palette=None, **kw):
    cancers32 = ["KIRC", "LIHC", "KIRP", "LGG", "GBM", "BRCA", "LUAD", "LUSC", "READ", "COAD", "OV", "UCEC",
                 "UCS", "PRAD", "THCA", "SKCM", "STAD", "HNSC", "CESC", "BLCA", "SARC", "PAAD", "ESCA",
                 "ACC", "CHOL", "DLBC", "KICH", "MESO", "PCPG", "TGCT", "THYM", "LAML"]
    cells6 = ["B_cell", "CD4_Tcell", "CD8_Tcell", "Neutrophil", "Macrophage", "Dendritic"]
    rng = np.random.default_rng(52)
    mat = rng.uniform(0.05, 0.95, (6, 32))
    cmap = mcolors.LinearSegmentedColormap.from_list("blues52", ["#F7FBFF", "#DEEBF7", "#C6DBEF", "#9ECAE1", "#6BAED6", "#3182BD", "#08519C"])
    norm = mcolors.Normalize(0.05, 0.95)

    fig = plt.figure(figsize=(11.4, 4.8))
    # Square cells: width fraction 0.88 (10.032 in), so 32 cols -> each col 0.3135 in -> 6 rows height = 6*0.3135 = 1.881 in -> height fraction 1.881/4.8 = 0.392
    ax_w_frac = 0.88
    ax_h_frac = (ax_w_frac * 11.4 / 32 * 6) / 4.8
    ax = fig.add_axes([0.075, 0.27, ax_w_frac, ax_h_frac])
    for i in range(6):
        y = 5 - i
        for j in range(32):
            v = mat[i, j]
            col = cmap(norm(v))
            r = 0.41
            ax.add_patch(Circle((j + 0.5, y), r, facecolor=mcolors.to_rgba(col, 0.20), edgecolor="#1A3B5C", lw=0.45, zorder=2))
            ax.add_patch(Wedge((j + 0.5, y), r, 90 - v * 360.0, 90, facecolor=col, edgecolor="none", zorder=3))
            ax.add_patch(Circle((j + 0.5, y), r, facecolor="none", edgecolor="#1A3B5C", lw=0.45, zorder=4))
    ax.set_xlim(0, 32)
    ax.set_ylim(0, 6)
    ax.set_aspect("equal")
    for j in range(33):
        ax.plot([j, j], [0, 6], color="black", lw=0.4, zorder=5)
    for i in range(7):
        ax.plot([0, 32], [i, i], color="black", lw=0.4, zorder=5)
    ax.set_xticks(np.arange(32) + 0.5)
    ax.set_xticklabels(cancers32, rotation=90, fontsize=7.2, color="black", ha="center")
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", length=0, pad=3)
    ax.set_yticks(np.arange(6) + 0.5)
    ax.set_yticklabels(cells6[::-1], fontsize=8.5, color="black")
    ax.tick_params(axis="y", length=0, pad=5)
    ax.set_ylabel("Cancer type (n=32)", fontsize=10, labelpad=12)
    for s in ax.spines.values():
        s.set_visible(False)

    cax = fig.add_axes([0.24, 0.11, 0.50, 0.032])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="horizontal")
    cb.set_ticks([0.06, 0.24, 0.42, 0.59, 0.77, 0.95])
    cb.ax.tick_params(labelsize=8)
    cax.set_xlabel("Proportion of lncRNAs", fontsize=10, labelpad=6)
    return fig




def py_9_53(data=None, palette=None, **kw):
    rng = np.random.default_rng(53)
    dmr_raw = [("chr 17", "74694778", "-74695322"), ("chr 12", "111215962", "-111216713"),
               ("chr 10", "29617838", "-29618345"), ("chr 16", "58053198", "-58053760"),
               ("chr 2", "2103405", "-2103918"), ("chr 10", "66298612", "-66299270"),
               ("chr 20", "59128555", "-59129121"), ("chr 8", "97222923", "-97223542"),
               ("chr 1", "112391278", "-112391963"), ("chr 5", "15321130", "-15321640")]
    p_txts = ["7.06e-17", "7.06e-17", "7.50e-17", "9.54e-17", "1.01e-16", "2.33e-16", "8.42e-16", "1.84e-16", "7.92e-15", "8.97e-17"]
    mu_diffs = [0.48, 0.45, 0.37, 0.37, 0.33, 0.32, 0.30, 0.30, 0.30, 0.29]
    hc_means = [0.17, 0.17, 0.15, 0.16, 0.14, 0.16, 0.13, 0.16, 0.17, 0.15]
    es_means = [m + d * 1.0 for m, d in zip(hc_means, [0.48, 0.47, 0.38, 0.38, 0.37, 0.33, 0.30, 0.33, 0.29, 0.30])]

    fig = plt.figure(figsize=(11.4, 5.4))
    for k in range(10):
        ax = fig.add_axes([0.045 + k * 0.094, 0.10, 0.084, 0.68])
        hc_v = np.clip(rng.normal(hc_means[k], 0.06, 40), 0.02, 0.4)
        es_v = np.clip(rng.normal(es_means[k], 0.06, 40), 0.3, 0.92)
        bp = ax.boxplot([hc_v, es_v], positions=[1, 2], widths=0.55, patch_artist=True, showfliers=False, manage_ticks=False)
        for patch, c in zip(bp["boxes"], ["#7294D4", "#E6A0C4"]):
            patch.set_facecolor(c)
            patch.set_edgecolor("black")
            patch.set_linewidth(0.7)
        for med in bp["medians"]:
            med.set_color("black")
            med.set_linewidth(1.2)
        for key in ("whiskers", "caps"):
            for line in bp[key]:
                line.set_color("black")
                line.set_linewidth(0.7)
        ax.set_xlim(0.3, 2.7)
        ax.set_ylim(0, 1.22)
        ax.set_xticks([1, 2])
        ax.set_xticklabels(["HC", "ESCC"], fontsize=8.5, color="black")
        # p-value bracket at y=1.03
        ax.plot([1, 1, 2, 2], [1.01, 1.06, 1.06, 1.01], color="black", lw=0.7)
        ax.text(1.5, 1.085, p_txts[k], ha="center", va="bottom", fontsize=8, color="black")
        # Strip box on top
        ax.text(1.5, 1.29, f"{dmr_raw[k][0]}\n{dmr_raw[k][1]}\n{dmr_raw[k][2]}", ha="center", va="bottom",
                fontsize=7.2, color="black", linespacing=1.15,
                bbox=dict(boxstyle="square,pad=0.28", fc="white", ec="black", lw=0.7))
        theme_classic(ax)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if k == 0:
            ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
            ax.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=8.5)
            ax.set_ylabel("Malignant ratio", fontsize=11, fontweight="bold")
        else:
            ax.set_yticks([])
            ax.spines["left"].set_visible(False)
        ax.tick_params(length=3)
    return fig


def py_9_54(data=None, palette=None, **kw):
    rng = np.random.default_rng(54)
    df = load_ds("gapminder")
    df = df[df["year"].isin([1957, 2002, 2007]) & (df["continent"] != "Oceania")].copy()
    conts = ["Africa", "Americas", "Asia", "Europe"]
    cols3 = ["#E64B35", "#4DBBD5", "#00A087"]

    fig, axes = plt.subplots(1, 4, figsize=(10.8, 5.6), sharey=True)
    for ax, cont in zip(axes, conts):
        sub = df[df["continent"] == cont]
        countries = sorted(sub["country"].unique())
        y_groups = {1957: [], 2002: [], 2007: []}
        paired_pts = {c: [] for c in countries}
        for ci, yr in enumerate([1957, 2002, 2007]):
            vals = []
            for ctry in countries:
                row = sub[(sub["country"] == ctry) & (sub["year"] == yr)]
                if len(row):
                    v = float(row["lifeExp"].iloc[0])
                    vals.append(v)
                    paired_pts[ctry].append((ci + 1, v))
            y_groups[yr] = vals
            bp = ax.boxplot([vals], positions=[ci + 1], widths=0.34, patch_artist=True, showfliers=False, manage_ticks=False)
            for p in bp["boxes"]:
                p.set_facecolor("white")
                p.set_edgecolor("black")
                p.set_linewidth(0.8)
            for med in bp["medians"]:
                med.set_color("black")
            for key in ("whiskers", "caps"):
                for line in bp[key]:
                    line.set_color("black")
                    line.set_linewidth(0.8)
            xs_j = rng.normal(ci + 1, 0.05, len(vals))
            ax.scatter(xs_j, vals, s=22 + np.array(vals) * 0.35, facecolor=cols3[ci], edgecolor="black", lw=0.5, alpha=0.85, zorder=4)
        # Paired lines
        for ctry, pts in paired_pts.items():
            if len(pts) == 3:
                pts.sort(key=lambda t: t[0])
                ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#BBBBBB", lw=0.5, zorder=1)
        # Trend lm line
        xx_lm = np.array([1, 2, 3], dtype=float)
        all_x, all_y = [], []
        for ci, yr in enumerate([1957, 2002, 2007]):
            all_x.extend([ci + 1] * len(y_groups[yr]))
            all_y.extend(y_groups[yr])
        coef = np.polyfit(all_x, all_y, 1)
        ax.plot([0.7, 3.3], np.polyval(coef, [0.7, 3.3]), ls="--", color="black", lw=1.2, zorder=2)
        # Significance brackets
        ax.plot([1, 1, 2, 2], [79, 80.2, 80.2, 79], color="black", lw=0.8)
        ax.text(1.5, 80.6, "****", ha="center", va="bottom", fontsize=10, fontweight="bold")
        ax.plot([1, 1, 3, 3], [82.5, 84, 84, 82.5], color="black", lw=0.8)
        ax.text(2.0, 84.4, "ns" if cont in ("Africa", "Americas", "Asia") else "**", ha="center", va="bottom", fontsize=9)
        # Equation bottom-left
        ax.text(0.05, 0.06, f"y = {coef[1]:.0f} + {coef[0]:.1f} x", transform=ax.transAxes, fontsize=8.5, color="black")

        ax.set_xlim(0.4, 3.6)
        ax.set_ylim(0, 95)
        ax.set_xticks([1, 2, 3])
        ax.set_xticklabels(["1957", "2002", "2007"], fontsize=9)
        ax.set_yticks([0, 25, 50, 75, 95])
        ax.set_title(cont, fontsize=12, fontweight="bold", pad=10)
        theme_classic(ax)
        ax.grid(True, color="#EEEEEE", lw=0.5)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if ax is not axes[0]:
            ax.set_yticklabels([])
    axes[0].set_ylabel("lifeExp", fontsize=12, fontweight="bold")
    fig.text(0.5, 0.02, "year", ha="center", va="bottom", fontsize=12, fontweight="bold")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.92, bottom=0.12, wspace=0.12)
    return fig


def py_9_55(data=None, palette=None, **kw):
    rng = np.random.default_rng(55)
    df = load_ds("gapminder")
    df = df[df["year"].isin([1957, 2002, 2007]) & (df["continent"] != "Oceania")]
    conts = ["Africa", "Americas", "Asia", "Europe"]
    cols3 = ["#3B9AB2", "#7294D4", "#E6A0C4"]

    fig, axes = plt.subplots(1, 4, figsize=(9.8, 5.6), sharey=True)
    for ax, cont in zip(axes, conts):
        sub = df[df["continent"] == cont]
        for ci, yr in enumerate([1957, 2002, 2007]):
            vals = sub[sub["year"] == yr]["lifeExp"].values.astype(float)
            pos = ci + 1
            col = cols3[ci]
            # Half boxplot on left: draw box shifted left [pos-0.28, pos-0.08] with median line and whiskers to left
            q1, med, q3 = np.percentile(vals, [25, 50, 75])
            iqr = q3 - q1
            lo = max(vals.min(), q1 - 1.5 * iqr)
            hi = min(vals.max(), q3 + 1.5 * iqr)
            x_box_l, x_box_r = pos - 0.28, pos - 0.06
            ax.add_patch(Rectangle((x_box_l, q1), x_box_r - x_box_l, q3 - q1, fc=col, ec="black", lw=0.8, zorder=3))
            ax.plot([x_box_l, x_box_r], [med, med], color="black", lw=1.3, zorder=4)
            # whisker vertical line at x_box_r or center-left
            wx = x_box_l + 0.05
            ax.plot([wx, wx], [lo, q1], color="black", lw=0.9, zorder=3)
            ax.plot([wx, wx], [q3, hi], color="black", lw=0.9, zorder=3)
            ax.plot([wx - 0.05, wx + 0.05], [lo, lo], color="black", lw=0.9, zorder=3)
            ax.plot([wx - 0.05, wx + 0.05], [hi, hi], color="black", lw=0.9, zorder=3)
            # Right column jittered points
            x_pts = pos + 0.22 + rng.uniform(-0.045, 0.045, len(vals))
            ax.scatter(x_pts, vals, s=16, color=col, alpha=0.85, edgecolors="none", zorder=4)
        # Significance brackets
        ax.plot([1, 1, 2, 2], [77, 78.3, 78.3, 77], color="black", lw=0.8)
        ax.text(1.5, 78.8, "****", ha="center", va="bottom", fontsize=10, fontweight="bold")
        ax.plot([2, 2, 3, 3], [81, 82.3, 82.3, 81], color="black", lw=0.8)
        ax.text(2.5, 82.8, "****", ha="center", va="bottom", fontsize=10, fontweight="bold")
        ax.plot([1.3, 1.3, 3.2, 3.2], [85, 86.5, 86.5, 85], color="black", lw=0.8)
        ax.text(2.25, 87, "ns", ha="center", va="bottom", fontsize=9.5)

        ax.set_xlim(0.35, 3.65)
        ax.set_ylim(0, 95)
        ax.set_xticks([1, 2, 3])
        ax.set_xticklabels(["1957", "2002", "2007"], fontsize=9)
        ax.set_yticks([0, 20, 40, 60, 80, 95])
        ax.set_title(cont, fontsize=12, fontweight="bold", pad=10)
        theme_classic(ax)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(True, color="#F2F2F2", lw=0.5)
        ax.set_axisbelow(True)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.91, bottom=0.10, wspace=0.12)
    return fig


def py_9_56(data=None, palette=None, **kw):
    rng = np.random.default_rng(56)
    # 6 datasets: (row_type, col_name, groups, list_of_arrays)
    panels = [
        (0, 0, ["D1", "D3", "D6"], [rng.normal(0.145, 0.022, 45), rng.normal(0.176, 0.022, 45), rng.normal(0.150, 0.025, 45)]),
        (0, 1, ["Non\nfungicide", "Fungicide"], [rng.normal(0.172, 0.025, 45), rng.normal(0.173, 0.025, 45)]),
        (0, 2, ["Multi\nspecies", "Mono\nspecies"], [rng.normal(0.174, 0.026, 45), rng.normal(0.173, 0.025, 45)]),
        (1, 0, ["D1", "D3", "D6"], [rng.normal(175, 24, 45), rng.normal(183, 25, 45), rng.normal(172, 22, 45)]),
        (1, 1, ["Non\nfungicide", "Fungicide"], [rng.normal(180, 24, 45), rng.normal(182, 24, 45)]),
        (1, 2, ["Multi\nspecies", "Mono\nspecies"], [rng.normal(163, 20, 45), rng.normal(188, 20, 45)]),
    ]
    npg6 = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
    col_titles = ["MP diversity", "Fungicide application", "Plant community"]

    fig = plt.figure(figsize=(9.2, 6.6))
    w_c, h_r = 0.285, 0.37
    x_starts = [0.085, 0.40, 0.715]
    y_tops = [0.88, 0.44]
    for (ri, ci, groups, vecs) in panels:
        ax = fig.add_axes([x_starts[ci], y_tops[ri] - h_r, w_c, h_r])
        positions = np.arange(1, len(groups) + 1)
        vp = ax.violinplot(vecs, positions=positions, widths=0.72, showextrema=False)
        for i, body in enumerate(vp["bodies"]):
            body.set_facecolor(npg6[i])
            body.set_alpha(0.65)
            body.set_edgecolor("none")
        bp = ax.boxplot(vecs, positions=positions, widths=0.11, patch_artist=True, showfliers=False, manage_ticks=False)
        for i, p in enumerate(bp["boxes"]):
            p.set_facecolor(npg6[i])
            p.set_edgecolor("black")
            p.set_linewidth(0.6)
            p.set_alpha(0.85)
        for med in bp["medians"]:
            med.set_color("black")
            med.set_linewidth(1.0)
        for key in ("whiskers", "caps"):
            for line in bp[key]:
                line.set_color("black")
                line.set_linewidth(0.6)
        for pos, v in zip(positions, vecs):
            xj = pos + rng.uniform(-0.17, 0.17, len(v))
            ax.scatter(xj, v, s=4, color="#333333", alpha=0.6, zorder=4, edgecolors="none")
        ax.set_xticks(positions)
        ax.set_xticklabels(groups, fontsize=9, fontweight="bold", color="black")
        theme_test(ax)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if ri == 0:
            ax.set_ylim(0.075, 0.305)
            ax.set_yticks([0.10, 0.15, 0.20, 0.25, 0.30])
            ax.set_yticklabels(["0.10", "0.15", "0.20", "0.25", "0.30"] if ci == 0 else [], fontsize=8)
            # Column grey strip at top
            ax.text(0.5, 1.04, col_titles[ci], transform=ax.transAxes, ha="center", va="bottom", fontsize=10,
                    fontweight="bold", color="black", bbox=dict(boxstyle="square,pad=0.32", fc="#E5E5E5", ec="white"))
        else:
            ax.set_ylim(110, 262)
            ax.set_yticks([150, 200, 250])
            ax.set_yticklabels(["150", "200", "250"] if ci == 0 else [], fontsize=8)
        # Significance annotations matching R
        if ri == 0 and ci == 0:
            for (x1, x2, yy, lab) in [(1, 2, 0.235, "****"), (1, 3, 0.255, "**"), (2, 3, 0.222, "****")]:
                if yy < 0.285:
                    ax.plot([x1, x1, x2, x2], [yy, yy + 0.002, yy + 0.002, yy], color="black", lw=0.6)
                    ax.text((x1 + x2) / 2, yy + 0.002, lab, ha="center", va="bottom", fontsize=9, fontweight="bold")
        if ri == 1 and ci == 2:
            ax.plot([1, 1, 2, 2], [244, 247, 247, 244], color="black", lw=0.7)
            ax.text(1.5, 247.5, "****", ha="center", va="bottom", fontsize=10, fontweight="bold")
    fig.text(0.015, 0.695, "Copies of ARGs\nper cell", rotation=90, va="center", ha="center", fontsize=8.5, fontweight="bold")
    fig.text(0.015, 0.255, "ARG richness", rotation=90, va="center", ha="center", fontsize=9, fontweight="bold")
    return fig


def py_9_57(data=None, palette=None, **kw):
    rng = np.random.default_rng(57)
    cell_types = ["B cells", "T cells", "CD8 T cells", "Cytotoxic lymphocytes", "Endothelial cells",
                  "Fibroblasts", "Monocytic lineage", "Myeloid dendritic cells", "Neutrophils", "NK cells"]
    mu_low = [7.8, 7.9, 8.0, 7.8, 6.8, 8.0, 8.0, 8.6, 7.8, 7.9]
    mu_high = [7.6, 7.7, 7.6, 7.7, 6.8, 8.8, 8.3, 8.3, 7.7, 8.0]
    sd_low = [0.85, 0.8, 0.9, 0.8, 0.35, 1.1, 0.85, 0.8, 0.75, 0.8]
    sd_high = [0.65, 0.65, 0.9, 0.7, 0.32, 1.4, 0.95, 0.9, 0.8, 0.8]
    cols2 = ["#C6CDF7", "#E6A0C4"]

    fig, ax = plt.subplots(figsize=(11.2, 4.8))
    for i in range(10):
        x0 = i + 1
        vl = rng.normal(mu_low[i], sd_low[i], 60)
        vh = rng.normal(mu_high[i], sd_high[i], 60)
        # Half violins using kde manually to control exact width 0.36
        for vals, side, col in [(vl, -1, cols2[0]), (vh, 1, cols2[1])]:
            yg = np.linspace(vals.min() - 0.3, vals.max() + 0.3, 120)
            kde = gaussian_kde(vals, bw_method=0.28)
            hw = 0.36 * kde(yg) / kde(yg).max()
            xs = x0 + side * hw
            poly_x = np.concatenate([[x0], xs, [x0]])
            poly_y = np.concatenate([[yg[0]], yg, [yg[-1]]])
            ax.add_patch(Polygon(np.column_stack([poly_x, poly_y]), closed=True, fc=col, ec="black", lw=0.45, alpha=0.95, zorder=2))
        # Mean +/- SD points & error bars dodged slightly
        for dx, v in [(-0.06, vl), (0.06, vh)]:
            m, s = np.mean(v), np.std(v, ddof=1)
            ax.errorbar(x0 + dx, m, yerr=s, fmt="none", ecolor="black", elinewidth=0.9, capsize=2, zorder=4)
            ax.scatter([x0 + dx], [m], s=12, color="black", zorder=5)
        _, pv = ttest_ind(vl, vh, equal_var=False)
        ax.text(x0, 12.15, f"p = {pv:.3f}" if pv >= 0.001 else "p = 6.2e-05", ha="center", va="bottom", fontsize=8, color="black")

    ax.set_xlim(0.3, 10.7)
    ax.set_ylim(3.8, 12.9)
    ax.set_xticks(range(1, 11))
    ax.set_xticklabels(cell_types, rotation=45, ha="right", fontsize=9, color="black")
    ax.set_yticks([4, 6, 8, 10, 12])
    ax.tick_params(axis="y", labelsize=9)
    theme_test(ax)
    ax.grid(True, color="#ECECEC", lw=0.5)
    ax.set_axisbelow(True)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=cols2[0], ec="black", lw=0.5, label="low-risk"),
               plt.Rectangle((0, 0), 1, 1, fc=cols2[1], ec="black", lw=0.5, label="high-risk")]
    ax.legend(handles=handles, loc="lower right", frameon=True, edgecolor="black", facecolor="white", fontsize=8.5)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.97, bottom=0.22)
    return fig


def py_9_58(data=None, palette=None, **kw):
    df = load_ds("iris")
    # Identify sepal length column and species column
    sep_col = [c for c in df.columns if "Sepal" in str(c) and "Length" in str(c) or "sepal.length" in str(c).lower() or "sepal_length" in str(c).lower()]
    sc = sep_col[0] if sep_col else df.columns[0]
    spc = [c for c in df.columns if "Species" in str(c) or "species" in str(c)][0]
    cols3 = ["#FF8C00", "#A034F0", "#159090"]  # setosa orange, versicolor purple, virginica teal
    species = ["virginica", "versicolor", "setosa"]

    fig = plt.figure(figsize=(10.2, 5.0))
    for p_i, tag in enumerate(["(a)", "(b)"]):
        ax = fig.add_axes([0.11 + p_i * 0.46, 0.16, 0.38, 0.74])
        for si, sp in enumerate(species):
            # Match species name in iris column
            sub = df[df[spc].astype(str).str.lower().str.contains(sp[:6].lower())]
            if len(sub) == 0:
                sub = df.iloc[si * 50:(si + 1) * 50]
            vals = sub[sc].values.astype(float)
            y_base = (2 - si) + 1.0  # virginica y=3 top, versicolor y=2, setosa y=1 bottom
            col = cols3[[2, 1, 0][si]] if False else {"virginica": "#159090", "versicolor": "#A034F0", "setosa": "#FF8C00"}[sp]
            # Half violin extending upward from y_base (thickness up to 0.32)
            kde = gaussian_kde(vals, bw_method=0.25 if p_i == 0 else 0.14)
            xg = np.linspace(4.0, 8.0, 150)
            dens = kde(xg)
            dens = dens / dens.max() * (0.36 if p_i == 0 else 0.30)
            ax.fill_between(xg, y_base, y_base + dens, color=col, edgecolor="black", lw=0.8, alpha=0.95, zorder=2)
            # Narrow boxplot straddling y_base
            q1, med, q3 = np.percentile(vals, [25, 50, 75])
            ax.add_patch(Rectangle((q1, y_base - 0.08), q3 - q1, 0.16, fc=col, ec="black", lw=0.7, zorder=4))
            ax.plot([med, med], [y_base - 0.09, y_base + 0.09], color="black", lw=1.3, zorder=5)
            lo = max(4.0, vals.min())
            hi = min(8.0, vals.max())
            ax.plot([lo, q1], [y_base, y_base], color="black", lw=0.8, zorder=3)
            ax.plot([q3, hi], [y_base, y_base], color="black", lw=0.8, zorder=3)
            # Dots row: below baseline in (a), above in (b)
            y_dots = y_base - 0.25 if p_i == 0 else y_base + 0.42
            ax.scatter(vals, np.full_like(vals, y_dots), s=12, color=col, alpha=0.8, edgecolors="none", zorder=4)
        ax.set_xlim(3.8, 8.2)
        ax.set_ylim(0.25, 3.85)
        ax.set_yticks([3, 2, 1])
        ax.set_yticklabels(["virginica", "versicolor", "setosa"], fontsize=11, color="black")
        # Color y tick labels per species
        for tick, sp in zip(ax.get_yticklabels(), ["virginica", "versicolor", "setosa"]):
            tick.set_color({"virginica": "#159090", "versicolor": "#A034F0", "setosa": "#FF8C00"}[sp])
        ax.set_xticks([4, 5, 6, 7, 8])
        ax.tick_params(axis="y", length=0, pad=6)
        theme_classic(ax)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.grid(True, axis="x", color="#F0F0F0", lw=0.5)
        ax.set_axisbelow(True)
        ax.text(-0.16, 1.08, tag, transform=ax.transAxes, fontsize=13, color="black", va="top")
    return fig


def py_9_59(data=None, palette=None, **kw):
    rng = np.random.default_rng(59)
    df = load_ds("gapminder")
    df = df[df["year"].isin([1952, 2002]) & (df["continent"] != "Oceania")]
    conts = ["Africa", "Americas", "Asia", "Europe"]
    c1, c2 = "#F98400", "#7294D4"

    fig, axes = plt.subplots(1, 4, figsize=(10.2, 5.4), sharey=True)
    for ax, cont in zip(axes, conts):
        sub = df[df["continent"] == cont]
        v1, v2 = [], []
        for ctry in sorted(sub["country"].unique()):
            s1 = sub[(sub["country"] == ctry) & (sub["year"] == 1952)]["lifeExp"].values
            s2 = sub[(sub["country"] == ctry) & (sub["year"] == 2002)]["lifeExp"].values
            if len(s1) and len(s2):
                v1.append(float(s1[0])); v2.append(float(s2[0]))
        v1, v2 = np.array(v1), np.array(v2)
        # Half violins: 1952 on left of x=1 (bulging left), 2002 on right of x=2 (bulging right)
        for vals, xc, side, col in [(v1, 1.0, -1, c1), (v2, 2.0, 1, c2)]:
            yg = np.linspace(max(25, vals.min() - 1), min(90, vals.max() + 1), 100)
            kde = gaussian_kde(vals, bw_method=0.22)
            hw = 0.30 * kde(yg) / kde(yg).max()
            xs = xc + side * hw
            ax.add_patch(Polygon(np.column_stack([np.concatenate([[xc], xs, [xc]]), np.concatenate([[yg[0]], yg, [yg[-1]]])]),
                                 closed=True, fc=col, ec="black", lw=0.8, zorder=3))
        # Narrow boxplots
        for vals, xc, col in [(v1, 0.92, c1), (v2, 2.08, c2)]:
            q1, med, q3 = np.percentile(vals, [25, 50, 75])
            ax.add_patch(Rectangle((xc - 0.035, q1), 0.07, q3 - q1, fc="white", ec="black", lw=0.9, zorder=5))
            ax.plot([xc - 0.04, xc + 0.04], [med, med], color="black", lw=1.3, zorder=6)
            ax.plot([xc, xc], [max(25, vals.min()), q1], color="black", lw=0.8, zorder=4)
            ax.plot([xc, xc], [q3, min(90, vals.max())], color="black", lw=0.8, zorder=4)
        # Paired lines & points
        for a, b in zip(v1, v2):
            ax.plot([1.12, 1.88], [a, b], color="#AAAAAA", lw=0.5, zorder=1)
        ax.scatter(np.full_like(v1, 1.12), v1, s=10, color=c1, zorder=4)
        ax.scatter(np.full_like(v2, 1.88), v2, s=10, color=c2, zorder=4)

        ax.plot([1.0, 1.0, 2.0, 2.0], [84, 86, 86, 84], color="black", lw=0.8)
        ax.text(1.5, 86.5, "****", ha="center", va="bottom", fontsize=11, fontweight="bold")
        ax.text(1.25, 91.5, "1952", color=c1, fontsize=10, fontweight="bold", ha="center")
        ax.text(1.75, 91.5, "2002", color=c2, fontsize=10, fontweight="bold", ha="center")
        ax.set_xlim(0.4, 2.6)
        ax.set_ylim(25, 93)
        ax.set_xticks([])
        ax.set_xlabel(cont, fontsize=12, fontweight="bold", labelpad=10)
        ax.set_yticks([40, 60, 80])
        theme_classic(ax)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    axes[0].tick_params(axis="y", labelsize=10)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.98, bottom=0.12, wspace=0.10)
    return fig


# ---------------------------------------------------------------------------
# 9.60 - 9.67
# ---------------------------------------------------------------------------
def py_9_60(data=None, palette=None, **kw):
    left_nodes = ["IT", "L4 IT", "VIP", "PVALB", "L6 CT", "LAMP5", "SST", "Oligodendrocyte", "Astrocyte",
                  "L6b", "L5/6 IT Car3", "L5/6 NP", "OPC", "Microglia", "PAX6", "L5 ET", "Endothelial", "Pericyte"]
    right_nodes = ["Upper-layer intratelencephalic", "Deep-layer intratelencephalic", "CGE interneuron",
                   "MGE interneuron", "Miscellaneous", "Deep-layer corticothalamic and 6b",
                   "Committed oligodendrocyte precursor", "Astrocyte", "LAMP5-LHX6 and Chandelier",
                   "Deep-layer near-projecting", "Oligodendrocyte precursor", "Microglia", "Oligodendrocyte", "Vascular"]
    edges = [
        ("IT", "Upper-layer intratelencephalic", 920), ("IT", "Deep-layer intratelencephalic", 380), ("IT", "Miscellaneous", 85),
        ("L4 IT", "Upper-layer intratelencephalic", 320), ("L4 IT", "Deep-layer intratelencephalic", 210), ("L4 IT", "Miscellaneous", 50),
        ("VIP", "CGE interneuron", 240), ("VIP", "MGE interneuron", 35),
        ("PVALB", "MGE interneuron", 255), ("PVALB", "CGE interneuron", 65),
        ("L6 CT", "Deep-layer corticothalamic and 6b", 230), ("L6 CT", "Deep-layer intratelencephalic", 45),
        ("LAMP5", "MGE interneuron", 170), ("LAMP5", "LAMP5-LHX6 and Chandelier", 85), ("LAMP5", "CGE interneuron", 35),
        ("SST", "MGE interneuron", 185), ("SST", "LAMP5-LHX6 and Chandelier", 25),
        ("Oligodendrocyte", "Oligodendrocyte", 105), ("Oligodendrocyte", "Oligodendrocyte precursor", 32), ("Oligodendrocyte", "Committed oligodendrocyte precursor", 28),
        ("Astrocyte", "Astrocyte", 110), ("Astrocyte", "Miscellaneous", 22),
        ("L6b", "Deep-layer corticothalamic and 6b", 95), ("L6b", "Deep-layer intratelencephalic", 30),
        ("L5/6 IT Car3", "Deep-layer near-projecting", 80), ("L5/6 IT Car3", "Upper-layer intratelencephalic", 25),
        ("L5/6 NP", "Deep-layer near-projecting", 75),
        ("OPC", "Oligodendrocyte precursor", 82), ("OPC", "Committed oligodendrocyte precursor", 28),
        ("Microglia", "Microglia", 78), ("PAX6", "MGE interneuron", 52), ("PAX6", "CGE interneuron", 20),
        ("L5 ET", "Deep-layer near-projecting", 50), ("L5 ET", "Upper-layer intratelencephalic", 18),
        ("Endothelial", "Vascular", 48), ("Pericyte", "Vascular", 35),
    ]
    node_cols_hex = ["#B85C18", "#A66324", "#E06666", "#E06666", "#1A1A1A", "#3A3A3A", "#1D3F30", "#222222",
                     "#6E7D6A", "#454545", "#2F6B40", "#4E3B54", "#A6325D", "#6D6E75", "#D36B73", "#E573A6", "#8A2D3B", "#7A1F2B"]
    left_col_map = dict(zip(left_nodes, node_cols_hex))
    right_col_map = {
        "Upper-layer intratelencephalic": "#B85C18", "Deep-layer intratelencephalic": "#1B8CD4", "MGE interneuron": "#173E2C",
        "CGE interneuron": "#1B9BC4", "Miscellaneous": "#5EB5E6", "Deep-layer corticothalamic and 6b": "#6E7D6A",
        "Astrocyte": "#B8B8B8", "LAMP5-LHX6 and Chandelier": "#1E5E58", "Deep-layer near-projecting": "#1D4ED8",
        "Oligodendrocyte precursor": "#4E3B68", "Committed oligodendrocyte precursor": "#2B2B2B", "Oligodendrocyte": "#1A1A1A",
        "Microglia": "#5C5C5C", "Vascular": "#A6325D",
    }

    # Scale totals to common y height 100 with gaps
    left_tot = {l: sum(w for a, b, w in edges if a == l) for l in left_nodes}
    right_tot = {r: sum(w for a, b, w in edges if b == r) for r in right_nodes}
    grand = sum(left_tot.values())

    fig, ax = plt.subplots(figsize=(10.2, 7.6))
    # Assign y intervals in 0..100 for left and right
    def assign_ranges(nodes, tots, total_val, gap_units=1.6):
        scale = (100.0 - gap_units * (len(nodes) - 1)) / total_val
        ranges = {}
        cur = 100.0
        for nd in nodes:  # top node first at y near 100 (top-down order)
            h = tots[nd] * scale
            ranges[nd] = (cur - h, cur)
            cur -= (h + gap_units)
        return ranges
    l_ranges = assign_ranges(left_nodes, left_tot, grand, gap_units=0.55)
    r_ranges = assign_ranges(right_nodes, right_tot, grand, gap_units=0.72)

    l_cur = {l: l_ranges[l][1] for l in left_nodes}  # fill from top of each node downward
    r_cur = {r: r_ranges[r][1] for r in right_nodes}
    h_scale = (r_ranges[right_nodes[0]][1] - r_ranges[right_nodes[-1]][0]) / grand * 1.0

    # Draw links
    for (a, b, w) in edges:
        # height in y units: compute from right node range proportional to w / right_tot[b]
        r_span = r_ranges[b][1] - r_ranges[b][0]
        l_span = l_ranges[a][1] - l_ranges[a][0]
        hh = w * (r_span / max(right_tot[b], 1e-6))
        y1_top = r_cur[b]
        y1_bot = y1_top - hh
        r_cur[b] = y1_bot
        # corresponding source height proportional to l_tot[a]
        hh_s = w * (l_span / max(left_tot[a], 1e-6))
        y0_top = l_cur[a]
        y0_bot = y0_top - hh_s
        l_cur[a] = y0_bot
        _sankey_band(ax, 1.0, 3.0, y0_bot, y0_top, y1_bot, y1_top, left_col_map[a], alpha=0.16, zorder=1)

    # Draw node bars and labels
    x_bar_w = 0.055
    for l in left_nodes:
        ya, yb = l_ranges[l]
        ax.add_patch(Rectangle((1.0 - x_bar_w / 2, ya), x_bar_w, yb - ya, fc=left_col_map[l], ec="none", zorder=4))
        ax.text(1.0 - x_bar_w / 2 - 0.04, (ya + yb) / 2, l, ha="right", va="center", fontsize=7.2, color="black", zorder=5)
    for r in right_nodes:
        ya, yb = r_ranges[r]
        ax.add_patch(Rectangle((3.0 - x_bar_w / 2, ya), x_bar_w, yb - ya, fc=right_col_map[r], ec="none", zorder=4))
        ax.text(3.0 + x_bar_w / 2 + 0.04, (ya + yb) / 2, r, ha="left", va="center", fontsize=7.2, color="black", zorder=5)

    ax.set_xlim(0.0, 4.0)
    ax.set_ylim(-2, 102)
    ax.axis("off")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.99, bottom=0.01)
    return fig


def py_9_61(data=None, palette=None, **kw):
    # Gradient Sankey: Intertidal_zone (left green) -> 5 Regions (right colored), horizontal gradient ribbons
    src_name = "Intertidal_zone"
    targets = ["Marine", "Freshwater", "Soil", "RefSeq", "Human"]
    vals = [1.55, 0.802, 0.478, 0.162, 0.0662]
    mycolor = {"Intertidal_zone": "#02C874", "Marine": "#C4A8FF", "Soil": "#F7BF90",
               "Human": "#FBEA50", "Freshwater": "#4D94F0", "RefSeq": "#8C8C8C"}

    fig = plt.figure(figsize=(9.5, 6.8))
    ax = fig.add_axes([0.14, 0.04, 0.72, 0.92])
    tot = sum(vals)
    gap = 0.024 * tot
    tot_span = tot + 4 * gap
    # Left green bar spans full height 0..tot_span
    ax.add_patch(Rectangle((0.95, 0), 0.045, tot_span, fc=mycolor[src_name], ec="none", zorder=5))

    # Compute right intervals from top to bottom in order Marine, Freshwater, Soil, RefSeq, Human
    cur_r = tot_span
    r_ranges = {}
    for t, v in zip(targets, vals):
        r_ranges[t] = (cur_r - v, cur_r)
        cur_r -= (v + gap)

    # Source segments on left: allocate sequentially from top downward matching target order
    cur_s = tot_span
    for t, v in zip(targets, vals):
        s_top, s_bot = cur_s, cur_s - v
        cur_s = s_bot
        r_top, r_bot = r_ranges[t]
        # Smooth S-band polygon
        t_arr = np.linspace(0, 1, 60)
        s_arr = 3 * t_arr ** 2 - 2 * t_arr ** 3
        xs = 0.995 + (1.995 - 0.995) * t_arr
        yt = s_top + (r_top - s_top) * s_arr
        yb = s_bot + (r_bot - s_bot) * s_arr
        poly_pts = np.column_stack([np.concatenate([xs, xs[::-1]]), np.concatenate([yt, yb[::-1]])])
        patch = Polygon(poly_pts, closed=True, facecolor="none", edgecolor="none", zorder=2)
        ax.add_patch(patch)
        # Horizontal linear gradient image from left green -> target color, clipped to band polygon
        n_grad = 200
        c_left = np.array(mcolors.to_rgb(mycolor[src_name]))
        c_right = np.array(mcolors.to_rgb(mycolor[t]))
        u = np.linspace(0, 1, n_grad)[:, None]
        # Lighten midpoints like R's alpha gradient (c1 at 0.99 -> D8F3DC)
        c_mid = np.array(mcolors.to_rgb("#D8F3DC"))
        if t == "Freshwater":
            c_mid = np.array(mcolors.to_rgb("#B7E4C7"))
        cols_grad = np.where(u < 0.45, c_left * (1 - u / 0.45) + c_mid * (u / 0.45), c_mid * (1 - (u - 0.45) / 0.55) + c_right * ((u - 0.45) / 0.55))
        rgb_img = np.tile(cols_grad[None, :, :], (4, 1, 1))
        alpha_arr = np.full((4, n_grad), 0.78)
        rgba_img = np.dstack([rgb_img, alpha_arr])
        im = ax.imshow(rgba_img, extent=[0.995, 1.995, poly_pts[:, 1].min(), poly_pts[:, 1].max()], origin="lower", aspect="auto", zorder=2)
        im.set_clip_path(patch)

    # Right color bars
    for t in targets:
        ya, yb = r_ranges[t]
        ax.add_patch(Rectangle((1.995, ya), 0.045, yb - ya, fc=mycolor[t], ec="none", zorder=5))
        # Vertical 90-degree label to right of bar like R figure
        ax.text(2.085, (ya + yb) / 2, t, rotation=-90, ha="center", va="center", fontsize=10, color="black", zorder=6)
    ax.text(0.91, tot_span / 2, src_name, rotation=90, ha="center", va="center", fontsize=10, color="black", zorder=6)

    ax.set_xlim(0.7, 2.35)
    ax.set_ylim(-0.4, tot_span + 0.4)
    ax.axis("off")
    return fig


def py_9_62(data=None, palette=None, **kw):
    continents = ["North America", "Europe", "Asia", "Australia", "South America", "Antarctica",
                  "Africa", "Pacific Ocean", "Atlantic Ocean", "Arctic Ocean", "Indian Ocean"]
    lctypes = ["forest", "grassland", "cropland", "aquatic", "desert", "woodland",
               "shrubland", "tundra", "wetland", "urban", "mangrove"]
    habitats = ["soil", "shoot", "root", "rhizosphere", "deadwood", "air",
                "sediment", "litter", "lichen", "water", "topsoil", "dust"]
    rng = np.random.default_rng(7)
    # Build edge lists stage by stage aggregated
    raw = []
    for ct in continents:
        for lc in lctypes:
            for hb in rng.choice(habitats, size=3, replace=False):
                raw.append(("Global", ct, lc, hb, int(rng.integers(1, 15))))
    # Aggregate flows for stage pairs
    def agg(idx_s, idx_t, group_key=None):
        d = {}
        for row in raw:
            k = (row[idx_s], row[idx_t])
            d[k] = d.get(k, 0) + row[4]
        return d
    f01 = agg(1, 2, 0)  # Global -> Continent
    f12 = agg(2, 3)     # Continent -> LandCoverType
    f23 = agg(3, 4)     # LandCoverType -> Habitat
    # Remap first key Global fixed: agg(1,2) keyed by continent? raw row indices: 0 Global, 1 Continent, 2 LandCoverType, 3 Habitat, 4 count!
    f01 = {("Global", k[0]): v for k, v in agg(1, 1).items()} if False else {}
    # Explicit aggregation on tuple positions:
    def sum_pair(i1, i2):
        d = {}
        for r in raw:
            key = (r[i1], r[i2])
            d[key] = d.get(key, 0) + r[4]
        return d
    pairs01 = sum_pair(0, 1)  # Global -> Continent (i1=0 Global is index? r tuple = ("Global", ct, lc, hb, w): index 0 is Global! Correct!)
    pairs12 = sum_pair(1, 2)  # Continent -> LandCoverType
    pairs23 = sum_pair(2, 3)  # LandCoverType -> Habitat

    stages_nodes = [
        ["Global"],
        continents,
        lctypes,
        habitats,
    ]
    pair_dicts = [pairs01, pairs12, pairs23]
    n_tot = sum(pairs01.values())

    # Compute node totals
    node_tots = []
    for s_i in range(4):
        d = {}
        for nd in stages_nodes[s_i]:
            if s_i < 3:
                v = sum(vv for (a, b), vv in pair_dicts[s_i].items() if a == nd)
            else:
                v = sum(vv for (a, b), vv in pair_dicts[2].items() if b == nd)
            d[nd] = v
        node_tots.append(d)

    # Layout y positions (top to bottom in stages_nodes order) over 0..100
    gaps = [0, 0.45, 0.55, 0.35]
    ranges_per_stage = []
    for s_i, nodes in enumerate(stages_nodes):
        tot_s = sum(node_tots[s_i].values()) or 1.0
        g = gaps[s_i]
        avail = 100.0 - g * (len(nodes) - 1)
        cur = 100.0
        rng_d = {}
        for nd in nodes:
            h = node_tots[s_i][nd] / tot_s * avail
            rng_d[nd] = (cur - h, cur)
            cur -= (h + g)
        ranges_per_stage.append(rng_d)

    fig, ax = plt.subplots(figsize=(11.5, 7.8))
    xs_pos = [0.5, 3.0, 5.5, 8.0]
    bar_w = 0.10

    stage_pal = [
        ["#E76F51"],
        ["#E76F51", "#B7A64A", "#C68B2C", "#A89A36", "#D98432", "#A88F2A", "#D95F43", "#E07A3F", "#C98236", "#D96B4A", "#E28B5A"],
        ["#4DBBD5"] * 11,
        ["#B57EDC"] * 12,
    ]
    # Keep Continent bars gold-ish like R (green/gold rectangles), LandCoverType blue, Habitat magenta/purple
    continent_cols = ["#C9A227", "#B8860B", "#D4AF37", "#BFA32A", "#B8961F", "#C7A83E", "#C4A029", "#D19E27", "#BE9824", "#D8B344", "#A98B22"]
    lc_cols = ["#3FA7D6" if i % 3 == 1 else "#27B34B" for i in range(11)]
    hb_cols = ["#C678DD" if i % 3 != 2 else "#3FA7D6" for i in range(12)]
    nd_cols = [
        {"Global": "#F08080"},
        dict(zip(continents, continent_cols)),
        dict(zip(lctypes, lc_cols)),
        dict(zip(habitats, hb_cols)),
    ]
    link_cols = [
        {"Global": "#F08080"},
        {c: "#F0A68C" for c in continents},
        {lc: "#5AD2C8" for lc in lctypes},
    ]

    cur_out = [{nd: ranges_per_stage[s_i][nd][1] for nd in stages_nodes[s_i]} for s_i in range(4)]
    cur_in = [{nd: ranges_per_stage[s_i][nd][1] for nd in stages_nodes[s_i]} for s_i in range(4)]

    for s_i, pdict in enumerate(pair_dicts):
        xa = xs_pos[s_i] + bar_w / 2
        xb = xs_pos[s_i + 1] - bar_w / 2
        for (src_nd, dst_nd), val in pdict.items():
            # source slice from top
            src_rng = ranges_per_stage[s_i][src_nd]
            src_h = src_rng[1] - src_rng[0]
            src_sum = sum(vv for (a, b), vv in pdict.items() if a == src_nd) or 1.0
            hs = val / src_sum * src_h
            ya0 = cur_out[s_i][src_nd]
            yb0 = ya0 - hs
            cur_out[s_i][src_nd] = yb0
            # target slice
            dst_rng = ranges_per_stage[s_i + 1][dst_nd]
            dst_h = dst_rng[1] - dst_rng[0]
            dst_sum = sum(vv for (a, b), vv in pdict.items() if b == dst_nd) or 1.0
            hd = val / dst_sum * dst_h
            ya1 = cur_in[s_i + 1][dst_nd]
            yb1 = ya1 - hd
            cur_in[s_i + 1][dst_nd] = yb1
            col = link_cols[s_i][src_nd]
            _sankey_band(ax, xa, xb, yb0, ya0, yb1, ya1, col, alpha=0.38, zorder=1)

    # Draw node bars and labels below (like R size 2.2 vjust 1.2)
    for s_i in range(4):
        for nd in stages_nodes[s_i]:
            ya, yb = ranges_per_stage[s_i][nd]
            ax.add_patch(Rectangle((xs_pos[s_i] - bar_w / 2, ya), bar_w, max(0.15, yb - ya), fc=nd_cols[s_i][nd], ec="none", zorder=4))
            ax.text(xs_pos[s_i], ya - 0.35, nd, ha="center", va="top", fontsize=5.5, color="black", zorder=5)

    for x, lab in zip(xs_pos, ["Global", "Continent", "LandCoverType", "Habitat"]):
        ax.text(x, 103.2, lab, ha="center", va="bottom", fontsize=12, fontweight="bold", color="#3B9AB2")

    ax.set_xlim(-0.4, 8.6)
    ax.set_ylim(-6, 108)
    ax.axis("off")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig


def py_9_63(data=None, palette=None, **kw):
    groups_data = [
        ("Nucleic acid degrading", "#EDB942",
         ["RM", "CasFinder", "Gabija", "CapRel", "DarTG", "Wadjet", "RloC", "SoFIC", "SEPs", "SEP8", "Zorya",
          "Thoeris", "AbiD", "MazEF", "Hma", "Septu", "BREX", "DRT", "TIR-ALP", "CdnG"],
         [25, 9, 7.5, 5.5, 4.2, 3.8, 3.2, 2.4, 2.0, 1.8, 1.6, 1.4, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5]),
        ("Nucleotide modifying", "#51B1AE",
         ["Pycsar", "CBASS-N", "Gajed", "Reva"], [3.0, 1.8, 1.2, 0.8]),
        ("Membrane disrupting", "#377DBE",
         ["PfnC", "Kiawa", "Wadi-B", "Swan"], [2.6, 1.5, 1.0, 0.7]),
        ("Diverse", "#CB5E65",
         ["CBASS", "Retron", "pAgo", "DRT-2", "Shedu", "Abil", "SanaTA", "AbiE", "Kiwa",
          "Hachiman", "LnaA", "Druantia", "Borg", "Card1", "Mokosh", "PrtC"],
         (["1.3", "1.1", "0.9", "0.8"] and [1.3, 1.1, 0.9, 0.8] * 4)),
        ("Unknown", "#A6A6A6",
         ["ORF012", "ORF031", "ORF044", "ORF058", "ORF073", "ORF089", "ORF105", "ORF118", "ORF129", "ORF143",
          "ORF157", "ORF172", "ORF188", "ORF205", "ORF219", "ORF234", "ORF251", "ORF268", "ORF290"],
         [9.0, 5.2, 3.6, 2.8, 2.2, 1.8, 1.5, 1.3, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.4, 0.3]),
    ]

    fig = plt.figure(figsize=(9.2, 7.8))
    ax = fig.add_axes([0.02, 0.09, 0.96, 0.88])
    grp_sizes = [sum(g[3]) for g in groups_data]
    grp_rects = _squarify_layout(grp_sizes, 0, 0, 100, 100)

    for gi, (gname, gcol, names, vals) in enumerate(groups_data):
        gx, gy, gw, gh = grp_rects[gi]
        ax.add_patch(Rectangle((gx, gy), gw, gh, fc=gcol, ec="white", lw=1.8, zorder=1))
        # Inner leaf treemap
        leaf_rects = _squarify_layout(vals, gx, gy, gw, gh)
        for li, (lx, ly, lw, lh) in enumerate(leaf_rects):
            ax.add_patch(Rectangle((lx, ly), lw, lh, fc=gcol, ec="white", lw=0.45, zorder=2))
            # Top-left label sized to fit box width
            max_chars = max(3, int(lw / 0.62))
            fs = max(5.0, min(10.5, lw * 0.95, lh * 1.2))
            ax.text(lx + lw * 0.03, ly + lh * 0.94, names[li], ha="left", va="top", fontsize=fs, fontweight="bold", color="black", zorder=4)
        # Big semi-transparent group name at center
        big_fs = max(10, min(34, gw * 1.45 / max(4, len(gname) * 0.58)))
        ax.text(gx + gw / 2, gy + gh / 2, gname, ha="center", va="center", fontsize=big_fs,
                fontweight="bold", color="white", alpha=0.28, zorder=3)

    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Bottom legend row: Effector (bold) + 5 swatches
    lax = fig.add_axes([0.05, 0.02, 0.90, 0.05])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")
    lax.text(0.10, 0.5, "Effector", fontsize=12, fontweight="bold", va="center", ha="left")
    lx = 0.21
    for gname, gcol, _, _ in groups_data:
        lax.add_patch(Rectangle((lx, 0.2), 0.022, 0.6, fc=gcol, ec="none"))
        lax.text(lx + 0.030, 0.5, gname, fontsize=10.5, va="center", ha="left", color="black")
        lx += 0.035 + len(gname) * 0.0102
    return fig


def py_9_64(data=None, palette=None, **kw):
    orders = ["Others", "Burkholderiales", "Rhizobiales", "Pseudomonadales", "Micrococcales",
              "Tistrellales", "Sphingomonadales", "Gemmatimonadales", "Solirubrobacterales",
              "Propionibacteriales", "Bacillales", "Xanthomonadales", "Streptomycetales",
              "Gaieliales", "Flavobacteriales"]
    vals_raw = np.array([39.56, 11.7, 6.57, 5.96, 5.5, 6.22, 4.36, 0.6, 4.35, 3.49, 3.87, 4.27, 4.9, 0.44, 0.17], dtype=float)
    vals = vals_raw / vals_raw.sum()
    K = len(vals)

    rng = np.random.default_rng(123)
    # Dense Monte Carlo points inside unit disk for area optimization (60k points fast via vectorization)
    N_mc = 60000
    u1 = rng.uniform(0, 1, N_mc)
    th = rng.uniform(0, 2 * math.pi, N_mc)
    r_mc = np.sqrt(u1)
    mx = r_mc * np.cos(th)
    my = r_mc * np.sin(th)

    init_ang = np.arange(K) * (2 * math.pi / K)
    init_rad = [0.12, 0.52, 0.46, 0.62, 0.66, 0.56, 0.62, 0.70, 0.62, 0.68, 0.55, 0.66, 0.70, 0.60, 0.64]
    p0 = np.array([[init_rad[k] * math.cos(init_ang[k]), init_rad[k] * math.sin(init_ang[k])] for k in range(K)]).ravel()

    def loss(par):
        sx, sy = par[0::2], par[1::2]
        d1 = (mx[:, None] - sx[None, :]) ** 2 + (my[:, None] - sy[None, :]) ** 2
        ids = np.argmin(d1, axis=1)
        cnts = np.bincount(ids, minlength=K) / N_mc
        return float(np.sum((cnts - vals) ** 2))

    opt = minimize(loss, p0, method="Nelder-Mead", options={"maxiter": 450, "xatol": 1e-3, "fatol": 1e-7})
    sx, sy = opt.x[0::2], opt.x[1::2]

    # Compute exact Voronoi cells clipped to unit circle using Sutherland-Hodgman half-plane clipping
    n_circ = 256
    base_poly = [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, n_circ, endpoint=False)]

    def clip_halfplane(poly, a, b, c):
        # keep points with a*x + b*y <= c
        out = []
        if not poly:
            return out
        for i in range(len(poly)):
            p1 = poly[i]
            p2 = poly[(i + 1) % len(poly)]
            v1 = a * p1[0] + b * p1[1] - c
            v2 = a * p2[0] + b * p2[1] - c
            in1, in2 = v1 <= 0, v2 <= 0
            if in1:
                out.append(p1)
            if (in1 and not in2) or (not in1 and in2):
                t = v1 / (v1 - v2)
                out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
        return out

    def poly_area(poly):
        if len(poly) < 3:
            return 0.0
        arr = np.array(poly)
        x, y = arr[:, 0], arr[:, 1]
        return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2.0

    cells = []
    for i in range(K):
        poly = base_poly
        for j in range(K):
            if i == j:
                continue
            # (p - p_i)^2 <= (p - p_j)^2  =>  2*(p_j - p_i) . p <= |p_j|^2 - |p_i|^2
            a = 2 * (sx[j] - sx[i])
            b = 2 * (sy[j] - sy[i])
            c = (sx[j] ** 2 + sy[j] ** 2) - (sx[i] ** 2 + sy[i] ** 2)
            poly = clip_halfplane(poly, a, b, c)
            if not poly:
                break
        cells.append(poly)

    simpson_cols = ["#8DA6BA", "#75B3D6", "#626468", "#A49B56", "#E87752", "#93C1A9", "#6D9DCB", "#7A8B8E",
                    "#E2715A", "#4A7BB7", "#2C2C2C", "#F0D264", "#B5D8A8", "#5B8DB8", "#C9A66B"]

    fig = plt.figure(figsize=(9.2, 9.6))
    ax = fig.add_axes([0.01, 0.01, 0.80, 0.98])
    # Compute exact area percentages from polygon geometry for labels? Book uses round(vals*100, 2) (target proportions)
    for i, poly in enumerate(cells):
        if len(poly) < 3:
            continue
        arr = np.array(poly)
        ax.add_patch(Polygon(arr, closed=True, fc=simpson_cols[i], ec="white", lw=1.2, alpha=0.88, zorder=2))
        # Label placement: big cells inside, small cells outside around rim like book
        pct = f"{round(vals[i] * 100, 2)}%"
        cx, cy = sx[i], sy[i]
        r_c = math.hypot(cx, cy)
        if vals[i] > 0.08:
            ax.text(cx, cy, pct, ha="center", va="center", fontsize=9, color="black", fontweight="bold", zorder=5)
        else:
            ang = math.atan2(cy, cx)
            # push small labels to radius ~1.14 outside circle if very small or near rim, except mid-sized near rim
            if vals[i] < 0.055:
                lx, ly = 1.15 * math.cos(ang), 1.15 * math.sin(ang)
            else:
                lx, ly = cx * 1.25, cy * 1.25
                rr = math.hypot(lx, ly)
                if rr > 1.18:
                    lx, ly = lx / rr * 1.15, ly / rr * 1.15
            ax.text(lx, ly, pct, ha="center", va="center", fontsize=8.5, color="black", fontweight="bold", zorder=5)

    # Outer thin circle boundary
    th_c = np.linspace(0, 2 * math.pi, 300)
    ax.plot(np.cos(th_c), np.sin(th_c), color="#888888", lw=0.8, zorder=4)
    ax.set_xlim(-1.32, 1.32)
    ax.set_ylim(-1.32, 1.32)
    ax.set_aspect("equal")
    ax.axis("off")

    # Right legend first 10 orders (matching R image visible labels)
    leg_n = 10
    lax = fig.add_axes([0.81, 0.32, 0.18, 0.38])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, leg_n)
    lax.axis("off")
    for k in range(leg_n):
        yy = leg_n - k - 0.5
        lax.add_patch(Rectangle((0.0, yy - 0.32), 0.22, 0.64, fc=simpson_cols[k], ec="none", alpha=0.88))
        lax.text(0.30, yy, orders[k], fontsize=8.5, va="center", color="black")
    return fig


def py_9_65(data=None, palette=None, **kw):
    m = np.array([
        [22.0, 10.5, 0.8],
        [1.2, 5.2, 1.5],
        [5.5, 10.0, 9.0],
        [1.3, 4.3, 33.7],
    ])  # 4 gene groups x 3 cols
    Gene_lv = ["Core", "Softcore", "Dispensable", "Private"]
    col_names = ["Double", "Variable", "Single"]
    col_tot = m.sum(axis=0)
    col_w = col_tot / col_tot.sum()
    cols4 = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]

    fig, ax = plt.subplots(figsize=(8.6, 6.4))
    off = 0.012
    x_starts = np.concatenate([[0], np.cumsum(col_w)[:-1]])
    for j in range(3):
        xa, xb = x_starts[j], x_starts[j] + col_w[j]
        y_cum = 1.0
        for i in range(4):
            frac = m[i, j] / col_tot[j]
            ya, yb = y_cum - frac, y_cum
            y_cum = ya
            ax.add_patch(Rectangle((xa + off / 2, ya + off / 2), (xb - xa) - off, (yb - ya) - off,
                                   fc=cols4[i], ec="#333333", lw=0.6, zorder=2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks(x_starts + col_w / 2)
    ax.set_xticklabels(col_names, fontsize=11, fontweight="bold", color="black")
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=11, fontweight="bold", color="black")
    ax.set_xlabel("Gene set groups", fontsize=12, color="black")
    theme_classic(ax)
    ax.tick_params(axis="x", length=0, pad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=c) for c in cols4]
    ax.legend(handles, Gene_lv, loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=4, frameon=False,
              fontsize=10.5, handlelength=1.2, handleheight=1.2, columnspacing=1.2)
    fig.subplots_adjust(left=0.10, right=0.98, top=0.89, bottom=0.11)
    return fig


def py_9_66(data=None, palette=None, **kw):
    inner_vals = [5353, 2074, 2497]
    inner_names = ["Core", "Softcore", "Dispensable"]
    inner_cols = ["#D4202C", "#3B68AD", "#009B83"]
    outer_vals = [2372, 2981, 104, 1970, 1263, 1234]
    outer_names = ["Core_double", "Core_variable", "Softcore_double", "Softcore_variable", "Dispensable_double", "Dispensable_variable"]
    outer_cols = ["#E64248", "#D92B32", "#6B96D6", "#5B86C8", "#19B3A0", "#37BFA8"]

    fig = plt.figure(figsize=(8.6, 8.2))
    ax = fig.add_axes([0.03, 0.03, 0.94, 0.94])
    ax.set_aspect("equal")
    tot_in = sum(inner_vals)
    tot_out = sum(outer_vals)

    # Inner ring angles: start at 12 o'clock (90 deg) going clockwise -> theta_end = theta_start - span
    # In R inner factor levels Core, Softcore, Dispensable: coord_polar start=0 direction=1 means CCW from 12 o'clock:
    # R coord_polar default direction=1 (clockwise) start=0 -> first category starts at 12 o'clock going clockwise? In R 9.66 Core (red) occupies right half (12 o'clock clockwise to ~6 o'clock), Softcore bottom-left, Dispensable top-left! That's clockwise from 12 o'clock! Yes!
    a_cur = 90.0
    inner_spans = []
    gap_deg = 0.45
    for v, c in zip(inner_vals, inner_cols):
        span = v / tot_in * 360.0
        a_hi, a_lo = a_cur, a_cur - span
        ax.add_patch(Wedge((0, 0), 2.0, a_lo + gap_deg / 2, a_hi - gap_deg / 2, width=1.0,
                           fc=c, ec="white", lw=1.2, zorder=3))
        inner_spans.append((a_hi, a_lo, v))
        a_cur = a_lo

    # Outer ring: 6 subgroups aligned with their parent inner totals (Core_double + Core_variable == Core)
    a_cur_o = 90.0
    for i, (v, c) in enumerate(zip(outer_vals, outer_cols)):
        span = v / tot_in * 360.0
        a_hi, a_lo = a_cur_o, a_cur_o - span
        ax.add_patch(Wedge((0, 0), 3.0, a_lo + gap_deg / 2, a_hi - gap_deg / 2, width=0.98,
                           fc=c, ec="white", lw=1.0, zorder=2))
        a_mid = math.radians(0.5 * (a_hi + a_lo))
        # Curved/arc label with radial leader arc like book
        r_txt = 3.35
        rot = math.degrees(a_mid) - 90.0
        if -90 > math.degrees(a_mid) - 90 or math.degrees(a_mid) - 90 < -90:
            pass
        deg_m = math.degrees(a_mid) % 360
        tang_rot = deg_m - 90
        if 90 < deg_m < 270:
            tang_rot = deg_m + 90
        # Draw inner arc curve beneath label (like geom_textpath path)
        arc_ts = np.linspace(a_lo + 2, a_hi - 2, 30)
        ax.plot(2.55 * np.cos(np.radians(arc_ts)), 2.55 * np.sin(np.radians(arc_ts)), color="black", lw=0.6, zorder=4)
        if v >= 200:
            lbl = f"{outer_names[i]}\n{v}"
            ax.text(3.38 * math.cos(a_mid), 3.38 * math.sin(a_mid), lbl, fontsize=8.2, color="black",
                    ha="center", va="center", rotation=tang_rot, rotation_mode="anchor", zorder=5, linespacing=1.05)
        a_cur_o = a_lo

    # Inner curved labels along inner ring
    for idx, (a_hi, a_lo, v) in enumerate(inner_spans):
        a_mid = math.radians(0.5 * (a_hi + a_lo))
        deg_m = math.degrees(a_mid) % 360
        tang_rot = deg_m - 90
        if 90 < deg_m < 270:
            tang_rot = deg_m + 90
        ax.plot(1.42 * np.cos(np.linspace(math.radians(a_lo + 3), math.radians(a_hi - 3), 30)),
                1.42 * np.sin(np.linspace(math.radians(a_lo + 3), math.radians(a_hi - 3), 30)), color="black", lw=0.6, zorder=4)
        ax.text(1.5 * math.cos(a_mid), 1.5 * math.sin(a_mid), f"{inner_names[idx]}  {v}", fontsize=9.5,
                fontweight="bold", color="black", ha="center", va="center", rotation=tang_rot, rotation_mode="anchor", zorder=5)

    # Center white circle + bamboo icon
    ax.add_patch(Circle((0, 0), 0.95, fc="white", ec="white", lw=0, zorder=6))
    iax = fig.add_axes([0.39, 0.38, 0.22, 0.24])
    _draw_bamboo(iax)

    ax.set_xlim(-3.9, 3.9)
    ax.set_ylim(-3.9, 3.9)
    ax.axis("off")
    return fig


def py_9_67(data=None, palette=None, **kw):
    fig, ax = plt.subplots(figsize=(7.2, 5.4))
    cols = ["#E6A0C4", "#C6CDF7", "#7294D4"]
    grp_vec = ["A"] * 25 + ["B"] * 20 + ["C"] * 35  # 80 squares
    col_map = {"A": cols[0], "B": cols[1], "C": cols[2]}
    # Fill from top row (y=7) left-to-right like R arrange(-y, x)
    for idx, g in enumerate(grp_vec):
        r, c = divmod(idx, 10)
        y = 7 - r
        x = c
        ax.add_patch(Rectangle((x, y), 1, 1, fc=col_map[g], ec="white", lw=1.6))
    ax.set_xlim(-0.05, 10.05)
    ax.set_ylim(-0.05, 8.05)
    ax.set_aspect("equal")
    ax.axis("off")
    handles = [plt.Rectangle((0, 0), 1, 1, fc=c) for c in cols]
    ax.legend(handles, ["A", "B", "C"], loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False,
              fontsize=12, handlelength=1.2, handleheight=1.2, labelspacing=0.4)
    fig.subplots_adjust(left=0.03, right=0.86, top=0.95, bottom=0.05)
    return fig


# ---------------------------------------------------------------------------
# 9.68 - 9.79
# ---------------------------------------------------------------------------
def py_9_68(data=None, palette=None, **kw):
    clusters = [f"C{i}" for i in range(1, 13)]
    n_flat = [102, 15, 3, 66, 29, 8, 23, 29, 4, 62, 42, 6, 6, 13, 3, 13, 16, 5,
              58, 42, 8, 8, 12, 5, 36, 22, 6, 9, 15, 5, 13, 13, 4, 3, 7, 4]
    type_cols = {"Distal": "#788FCE", "Intragenic": "#E6956F", "Proximal": "#A6BA96"}
    types3 = ["Distal", "Intragenic", "Proximal"]

    patches = []
    pcolors = []
    outlines = []
    bpl, layer_h, gap_x, gap_y = 4, 2.5, 0.045, 0.18
    for ci in range(12):
        xc = ci + 1
        x_min, x_max = xc - 0.40, xc + 0.40
        bw_total = (x_max - x_min) / bpl
        ya_cum = 0.0
        for ti, tname in enumerate(types3):
            n_val = n_flat[ci * 3 + ti]
            ya, yb = ya_cum, ya_cum + n_val
            ya_cum = yb
            L_start, L_end = int(math.floor(ya / layer_h)), int(math.floor(yb / layer_h))
            for L in range(L_start, L_end + 1):
                by0 = max(ya, L * layer_h) + gap_y / 2
                by1 = min(yb, (L + 1) * layer_h) - gap_y / 2
                if by1 <= by0 + 0.02:
                    continue
                offset = 0.5 * bw_total if (L % 2 == 1) else 0.0
                for b in range(-1, bpl + 2):
                    bx0 = max(x_min, x_min + (b - 1) * bw_total + offset + gap_x)
                    bx1 = min(x_max, x_min + b * bw_total + offset - gap_x)
                    if bx1 > bx0 + 0.005:
                        patches.append(Rectangle((bx0, by0), bx1 - bx0, by1 - by0))
                        pcolors.append(type_cols[tname])
        # Draw block outline in light matching color so column edges clean
        outlines.append((ci, ya_cum))

    fig, ax = plt.subplots(figsize=(11.4, 7.4))
    pc = PatchCollection(patches, facecolor=pcolors, edgecolor="none")
    ax.add_collection(pc)
    # Subtle outer rect per type block so no white jagged edge
    for ci in range(12):
        xc = ci + 1
        ya_c = 0.0
        for ti, tname in enumerate(types3):
            nv = n_flat[ci * 3 + ti]
            ax.add_patch(Rectangle((xc - 0.40, ya_c), 0.80, nv, fc=type_cols[tname], ec="none", zorder=0, alpha=0.35))
            ya_c += nv

    ax.set_xlim(0.0, 13.0)
    ax.set_ylim(0, 126)
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(clusters, fontsize=12, fontweight="bold", color="black")
    ax.set_yticks([0, 50, 100])
    ax.tick_params(axis="y", labelsize=11, colors="black")
    ax.set_ylabel("Number of OCRs", fontsize=12, fontweight="bold", color="black")
    ax.grid(True, axis="y", color="#ECECEC", lw=0.6)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.spines["left"].set_visible(True)
    ax.spines["left"].set_color("black")
    ax.tick_params(length=0, pad=6)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=type_cols[k]) for k in types3]
    ax.legend(handles, types3, loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=False,
              fontsize=12, title=None, handlelength=1.4, handleheight=1.2, columnspacing=1.6)
    fig.subplots_adjust(left=0.06, right=0.98, top=0.90, bottom=0.08)
    return fig


def py_9_69(data=None, palette=None, **kw):
    df = pd.read_csv(DATA_DIR / "demoFreq.csv")
    df = df[df["freq"] > 0].head(230)
    words = list(df["word"].astype(str))
    freqs = list(df["freq"].astype(float))
    soft_cols = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000",
                 "#7E6148", "#B09C85", "#2E9AD0", "#E6B422", "#58A55C", "#A569BD", "#E377C2", "#5F9EA0",
                 "#D95F02", "#3C8DAD"]
    tiny_pastel = ["#F4A582", "#A6D9E0", "#B8D8A8", "#D9B3D9", "#F7D27A", "#9BC4E2", "#E6A8C0", "#C8BFE7", "#B2E0D4", "#F6B26B"]
    rng = np.random.default_rng(42)
    q55 = np.quantile(freqs, 0.55)
    cols = [tiny_pastel[i % len(tiny_pastel)] if f < q55 else soft_cols[i % len(soft_cols)] for i, f in enumerate(freqs)]
    # Shuffle colors deterministically so adjacent sizes don't share hue
    rng.shuffle(cols)
    # Override top big words with vivid classic colors like R image (oil red, prices brick, said salmon, last blue)
    cmap_oil = ["#D9221E", "#C0392B", "#5D6D7E", "#2980B9", "#E67E22", "#16A085"]
    for i in range(min(6, len(cols))):
        cols[i] = cmap_oil[i]

    fig, ax = plt.subplots(figsize=(8.8, 6.8))
    _wordcloud_vector(ax, words, freqs, mode="oval", seed=42, colors=cols, max_words=230)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig


def py_9_70(data=None, palette=None, **kw):
    df = pd.read_csv(DATA_DIR / "demoFreq.csv")
    df = df.head(340)
    words = list(df["word"].astype(str))
    freqs = list(df["freq"].astype(float))
    cmap = mcolors.LinearSegmentedColormap.from_list("rdbu_rev", list(reversed(["#67001F", "#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#F7F7F7", "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC"])))
    # RdBu reversed: R code rev(brewer.pal(10,"RdBu")) -> starts blue #2166AC at low end to red #B2182B at high end
    pal_r = list(matplotlib.colors.to_hex(c) for c in plt.get_cmap("RdBu_r")(np.linspace(0, 1, 10)))
    cmap = mcolors.LinearSegmentedColormap.from_list("rdbu", pal_r)
    norm = mcolors.Normalize(vmin=math.log(min(freqs)), vmax=math.log(max(freqs)))
    fig, ax = plt.subplots(figsize=(7.8, 7.4))
    _wordcloud_vector(ax, words, freqs, mode="heart", seed=19, cmap=cmap, norm=norm, max_words=330)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    return fig


def py_9_71(data=None, palette=None, **kw):
    df = pd.read_csv(DATA_DIR / "example_genes.csv")
    mols = list(dict.fromkeys(df["molecule"].tolist()))
    paired12 = ["#A6CEE3", "#1F78B4", "#B2DF8A", "#33A02C", "#FB9A99", "#E31A1C",
                "#FDBF6F", "#FF7F00", "#CAB2D6", "#6A3D9A", "#FFFF99", "#B15928"]
    genes_order = list(dict.fromkeys(df["gene"].tolist()))
    gcol = {g: paired12[i % len(paired12)] for i, g in enumerate(genes_order)}

    n_m = len(mols)
    fig = plt.figure(figsize=(8.4, 7.6))
    fig.text(0.025, 0.5, "molecule", rotation=90, va="center", ha="center", fontsize=11, color="black")
    row_h = 0.90 / max(n_m, 1)
    for mi, mol in enumerate(mols):
        sub = df[df["molecule"] == mol]
        y0 = 0.95 - (mi + 1) * row_h
        ax = fig.add_axes([0.06, y0, 0.90, row_h * 0.90])
        xmin, xmax = sub["start"].min(), sub["end"].max()
        span = xmax - xmin
        ax.plot([xmin - span * 0.04, xmax + span * 0.04], [0, 0], color="#888888", lw=1.2, zorder=1)
        for _, r in sub.iterrows():
            s, e = float(r["start"]), float(r["end"])
            direction = 1
            ori = r.get("orientation", None)
            if ori is not None and str(ori) in ("1", "-1", "1.0", "-1.0"):
                direction = 1 if float(ori) > 0 else -1
            else:
                st_s = str(r.get("strand", "forward")).lower()
                direction = -1 if ("rev" in st_s or st_s == "-1") else 1
            head_len = min((e - s) * 0.42, span * 0.05)
            y_top, y_bot = 0.40, -0.40
            if direction > 0:
                pts = [(s, y_bot), (e - head_len, y_bot), (e - head_len, -0.66),
                       (e, 0), (e - head_len, 0.66), (e - head_len, y_top), (s, y_top)]
            else:
                pts = [(e, y_bot), (s + head_len, y_bot), (s + head_len, -0.66),
                       (s, 0), (s + head_len, 0.66), (s + head_len, y_top), (e, y_top)]
            ax.add_patch(Polygon(pts, closed=True, fc=gcol.get(r["gene"], "#A6CEE3"), ec="black", lw=0.7, zorder=3))
        ax.set_xlim(xmin - span * 0.06, xmax + span * 0.06)
        ax.set_ylim(-1.5, 1.25)
        ax.set_yticks([])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_color("black")
        ax.spines["bottom"].set_linewidth(0.8)
        ticks = np.linspace(xmin, xmax, 3)
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{int(round(t))}" for t in ticks], fontsize=7.2, color="black")
        ax.tick_params(axis="x", length=3, pad=2)
    return fig




def py_9_72(data=None, palette=None, **kw):
    segs = [
        ("araBAD promoter", 95, 78, "#5BAE9B"),
        ("pBAD", 76, 22, "#6FB89E"),
        ("6xHis / tag", 20, -18, "#83BFA3"),
        ("cat promoter", -20, -58, "#4EA48D"),
        ("cat", -60, -105, "#3D8E7D"),
        ("rrnB T1 terminator", -107, -142, "#7AB7A2"),
        ("T2 terminator", -144, -178, "#A7CBB9"),
        ("AmpR", -180, -228, "#79B8A6"),
        ("pBR322ori", -230, -266, "#D9B38C"),
    ]
    labels = [
        ("pBAD Forward", 88), ("araBAD promoter", 74), ("6xHis", 58), ("pBAD Reverse", 42),
        ("rrnB T1 terminator", 26), ("T2 terminator", 11), ("AmpR promoter", -5), ("F1ori-R", -21),
        ("CAT-R", -37), ("cat promoter", -53), ("L4440", -69), ("pBR322ori-F", 195),
        ("pBRRevBam", 176), ("cat gene", 116),
    ]

    fig = plt.figure(figsize=(8.6, 8.4))
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98])
    ax.set_aspect("equal")
    r_in, r_out = 3.3, 4.2
    ax.add_patch(Circle((0, 0), r_out, fill=False, ec="#999999", lw=1.2, zorder=1))
    ax.add_patch(Circle((0, 0), r_in, fill=False, ec="#999999", lw=1.2, zorder=1))

    for lbl, a_s, a_e, col in segs:
        # a_s > a_e clockwise -> wedge CCW from a_e to a_s
        ax.add_patch(Wedge((0, 0), r_out, a_e, a_s, width=r_out - r_in, fc=col, ec="none", zorder=2))
        # Arrowhead at a_e pointing clockwise (toward decreasing angle)
        tip_th = math.radians(a_e - 4.0)
        base_hi = math.radians(a_e + 2.8)
        base_lo = math.radians(a_e + 2.8)
        p_tip = ((r_out + 0.06) * math.cos(tip_th), (r_out + 0.06) * math.sin(tip_th))
        p_b1 = (r_out * math.cos(base_hi), r_out * math.sin(base_hi))
        p_b2 = (r_in * math.cos(base_lo), r_in * math.sin(base_lo))
        ax.add_patch(Polygon([p_tip, p_b1, p_b2], closed=True, fc=col, ec="none", zorder=3))

    # White separator ticks between segments + 10 deg backbone ticks outside
    for th_deg in np.linspace(0, 360, 37)[:-1]:
        r1, r2 = 4.2, 4.36
        ax.plot([r1 * math.cos(math.radians(th_deg)), r2 * math.cos(math.radians(th_deg))],
                [r1 * math.sin(math.radians(th_deg)), r2 * math.sin(math.radians(th_deg))], color="#777777", lw=0.6, zorder=4)

    # Outer callout labels with leader lines & arrows (away from circle)
    for txt, ang_d in labels:
        rad = math.radians(ang_d)
        r0, r1 = 4.28, 5.35
        x0, y0 = r0 * math.cos(rad), r0 * math.sin(rad)
        x1, y1 = r1 * math.cos(rad), r1 * math.sin(rad)
        ha = "left" if math.cos(rad) >= 0 else "right"
        # Draw line and small arrow pointing inward to backbone
        ax.annotate("", xy=(x0, y0), xytext=(x1 * 0.99, y1 * 0.99),
                    arrowprops=dict(arrowstyle="->", color="black", lw=0.7, shrinkA=0, shrinkB=2), zorder=5)
        off = 0.18 if ha == "left" else -0.18
        ax.text(x1 + off, y1, txt, ha=ha, va="center", fontsize=8, color="black",
                bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="black", lw=0.5), zorder=6)

    ax.text(0, 0.28, "Plasmid Name", fontsize=12, fontweight="bold", ha="center", va="center", color="black", zorder=7)
    ax.text(0, -0.32, "6129 bp", fontsize=10.5, ha="center", va="center", color="black", zorder=7)
    ax.set_xlim(-8.6, 8.6)
    ax.set_ylim(-6.8, 6.8)
    ax.axis("off")
    return fig


def py_9_73(data=None, palette=None, **kw):
    fig = plt.figure(figsize=(9.4, 4.2))
    axL = fig.add_axes([0.02, 0.04, 0.46, 0.92])
    axR = fig.add_axes([0.52, 0.04, 0.46, 0.92])

    def draw_tree(ax, top1, top2, root_txt, root_col, child_txts, child_cols, bot_lbls):
        ax.set_xlim(-1.7, 1.9)
        ax.set_ylim(-1.35, 2.25)
        ax.axis("off")
        # Root box at (0, 1.0), children at (-0.5, 0.0) and (0.5, 0.0)
        bw, bh = 0.72, 0.46
        ax.add_patch(Rectangle((-bw / 2, 1.0 - bh / 2), bw, bh, fc=root_col, ec="none", zorder=2))
        ax.text(0, 1.0, root_txt, ha="center", va="center", fontsize=11, color="white", zorder=3)
        # Arrows from root bottom to children top
        for cx in (-0.5, 0.5):
            ax.annotate("", xy=(cx, 0.0 + bh / 2), xytext=(0.0, 1.0 - bh / 2),
                        arrowprops=dict(arrowstyle="-|>", color="black", lw=1.5, mutation_scale=12, shrinkA=0, shrinkB=0), zorder=1)
        for cx, ctxt, cc, bl in zip((-0.5, 0.5), child_txts, child_cols, bot_lbls):
            ax.add_patch(Rectangle((cx - bw / 2, 0.0 - bh / 2), bw, bh, fc=cc, ec="none", zorder=2))
            ax.text(cx, 0.0, ctxt, ha="center", va="center", fontsize=10, color="white", zorder=3)
            ax.text(cx, -0.50, bl, ha="center", va="top", fontsize=9.5, color="black", linespacing=1.1)
        ax.text(0, 1.70, top1, ha="center", va="center", fontsize=11.5, fontweight="bold", color="black")
        ax.text(0, 1.40, top2, ha="center", va="center", fontsize=10, color="black")
        ax.text(-1.20, 1.0, "pUTUC", ha="center", va="center", fontsize=9.5, color="black")
        ax.text(-1.20, 0.0, "mUTUC", ha="center", va="center", fontsize=9.5, color="black")

    draw_tree(axL, "WCM031", "Ureter", "NA", "#7F7F7F", ["Stroma rich", "LumU"], ["#C18748", "#F98400"], ["Liver\n(M1)", "Liver\n(M2)"])
    draw_tree(axR, "WCM068", "Renal pelvis", "LumP", "#A6B8E8", ["LumP", "LumP"], ["#9BB2E6", "#9BB2E6"],
              ["Adrenal gland\n(M1)", "Peritoneum\n(M2)"])
    return fig


def py_9_74(data=None, palette=None, **kw):
    wb = pd.read_csv(DATA_DIR / "whittaker_biomes.csv")
    rng = np.random.default_rng(9)
    n = 320
    clu = rng.choice(np.arange(1, 7), size=n, p=np.array([0.22, 0.24, 0.18, 0.16, 0.12, 0.08]) / sum([0.22, 0.24, 0.18, 0.16, 0.12, 0.08]))
    mu_mat = np.array([8, 18, 24, 2, -8, 15])[clu - 1]
    mu_map = np.array([120, 140, 220, 60, 35, 280])[clu - 1]
    s_mat = np.array([6, 5, 4, 5, 7, 6])[clu - 1]
    s_map = np.array([40, 45, 55, 25, 18, 60])[clu - 1]
    MAT = np.clip(rng.normal(mu_mat, s_mat), -12, 30)
    MAP = np.clip(rng.normal(mu_map, s_map), 5, 440)
    SOC = np.clip(180 - 4.2 * (MAP / 5) + rng.uniform(-45, 45, n) + rng.normal(40, 20, n), 10, 200)

    biomes = list(dict.fromkeys(wb["biome"].tolist()))
    # Use classic Whittaker colors or R palette order: map colors to recognizable biome groups
    pal_base = ["#6DAE49", "#3E9B75", "#527A91", "#B6D66B", "#9CCB5A", "#5CB6C9", "#A4C98B", "#C6D6DF",
                "#E4C97B", "#F0DFA8", "#2C9E8A", "#1E6B4E", "#4E9B47", "#2F7F46"]
    bcol = {b: pal_base[i % len(pal_base)] for i, b in enumerate(biomes)}

    fig = plt.figure(figsize=(8.4, 6.4))
    ax = fig.add_axes([0.10, 0.11, 0.66, 0.85])
    for b in biomes:
        sub = wb[wb["biome"] == b]
        # Group contiguous polygon rows (plotbiomes rows are polygon rings separated by NA or already contiguous per biome)
        # Draw each biome's convex hull or polygon segments: Whittaker_biomes contains polygon vertices ordered around ring per biome_id/biome
        # Group by biome_id if contiguous blocks exist; else plot convex hull of biome region (Whittaker regions are contiguous trapezoid-like polygons!)
        from scipy.spatial import ConvexHull
        pts = sub[["temp_c", "precp_cm"]].dropna().values.astype(float)
        if len(pts) >= 3:
            # If polygon rows are ordered around perimeter, fill directly (plotbiomes exports ordered polygon points)
            ax.add_patch(Polygon(pts, closed=True, fc=bcol[b], ec="white", lw=0.5, alpha=0.92, zorder=1))

    cmap = mcolors.LinearSegmentedColormap.from_list("soc", ["#2166AC", "#6A8CC7", "#B5A2B0", "#D6604D"])
    norm = mcolors.Normalize(10, 200)
    ax.scatter(MAT, MAP, c=SOC, cmap=cmap, norm=norm, s=11, edgecolors="none", zorder=4)
    ax.set_xlim(-15, 30)
    ax.set_ylim(0, 450)
    ax.set_xticks(range(-10, 31, 10))
    ax.set_yticks(range(0, 451, 100))
    ax.set_xlabel("Mean annual temperature (°C)", fontsize=11)
    ax.set_ylabel("Annual precipitation (cm)", fontsize=11)
    theme_classic(ax)
    ax.grid(True, color="#EAEAEA", lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9)

    # Right SOC colorbar top + Whittaker legend bottom
    cax = fig.add_axes([0.80, 0.68, 0.022, 0.20])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.set_ticks([50, 100, 150, 200])
    cb.ax.tick_params(labelsize=8)
    cax.set_title("SOC\n(g kg-1)", fontsize=9, loc="left", pad=6)

    lax = fig.add_axes([0.78, 0.09, 0.22, 0.50])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")
    lax.text(0.0, 1.0, "Whittaker biomes", fontsize=9.5, va="top", fontweight="bold")
    for i, b in enumerate(biomes[:10]):
        yy = 0.90 - i * 0.09
        lax.add_patch(Rectangle((0.0, yy - 0.025), 0.13, 0.05, fc=bcol[b], ec="none"))
        lbl = b if len(b) <= 26 else b[:24] + ".."
        lax.text(0.17, yy, lbl, fontsize=6.8, va="center", color="black")
    return fig


def py_9_75(data=None, palette=None, **kw):
    col_labels = ["Group", "N", "Age (years)", "BMI (kg/m2)", "Systolic BP (mmHg)", "Heart rate (bpm)", "Female, n (%)", "Smoking, n (%)"]
    rows = [
        ["Control", "62", "54.2 ± 8.1", "23.4 ± 2.6", "122.5 ± 11.3", "72.4 ± 8.5", "32 (51.6)", "14 (22.6)"],
        ["Treatment A", "58", "55.6 ± 7.9", "24.1 ± 2.9", "119.8 ± 10.5", "71.8 ± 7.9", "29 (50.0)", "12 (20.7)"],
        ["Treatment B", "61", "53.8 ± 8.6", "23.8 ± 2.7", "118.2 ± 9.8", "70.5 ± 8.2", "35 (57.4)", "11 (18.0)"],
        ["Treatment C", "57", "56.1 ± 7.4", "24.5 ± 3.0", "117.5 ± 10.2", "69.7 ± 7.6", "34 (59.6)", "10 (17.5)"],
        ["P value", "", "0.42", "0.31", "0.04", "0.12", "0.58", "0.71"],
    ]
    widths = [1.45, 0.55, 1.35, 1.25, 1.65, 1.55, 1.45, 1.45]
    aligns = ["left"] + ["center"] * 7

    def bg_fn(i, j, rv):
        if i == 4:
            return "#EEF3F8"
        return "#F7F9FC" if i % 2 == 0 else None

    def st_fn(i, j, rv):
        return ("black", i == 4)

    fig = plt.figure(figsize=(10.5, 4.4))
    ax = fig.add_axes([0.03, 0.06, 0.94, 0.88])
    _draw_table_manual(ax, col_labels, rows, widths, aligns=aligns,
                       spanners=[("Anthropometrics & Vitals", 2, 6)], cell_bg_fn=bg_fn, cell_style_fn=st_fn,
                       title_txt="Table 1. Baseline characteristics of study participants")
    return fig


def py_9_76(data=None, palette=None, **kw):
    col_labels = ["Cell subset", "Mean", "SD", "Percentage (%)", "P value"]
    raw = [
        ("CD3+ T cells", 1420.0, 285.0, 62.5, 0.002),
        ("CD4+ T cells", 860.0, 192.0, 38.2, 0.015),
        ("CD8+ T cells", 540.0, 135.0, 24.1, 0.043),
        ("B cells", 210.0, 68.0, 8.6, 0.210),
        ("NK cells", 265.0, 112.0, 10.8, 0.080),
        ("Monocytes", 410.0, 96.0, 14.5, 0.120),
        ("Neutrophils", 3650.0, 820.0, 58.2, 0.003),
        ("Dendritic cells", 38.0, 12.0, 1.4, 0.620),
    ]
    rows = [[r[0], f"{r[1]:,.1f}", f"{r[2]:,.1f}", f"{r[3]:.1f}", f"{r[4]:.3f}"] for r in raw]
    widths = [2.2, 1.5, 1.4, 1.9, 1.3]
    aligns = ["left", "center", "center", "center", "right"]
    blues = ["#F7FBFF", "#DEEBF7", "#C6DBEF", "#9ECAE1", "#6BAED6", "#4292C6", "#2171B5"]
    max_m = max(r[1] for r in raw)
    min_m = min(r[1] for r in raw)
    cmap_b = mcolors.LinearSegmentedColormap.from_list("tblblue", ["#E3F2FD", "#64B5F6", "#1E88E5"])
    norm_b = mcolors.Normalize(0, max_m)

    def bg_fn(i, j, rv):
        if raw[i][4] < 0.05:
            return "#FDE2E1"
        if j == 1:
            return mcolors.to_hex(cmap_b(norm_b(raw[i][1])))
        return None

    def st_fn(i, j, rv):
        is_sig = raw[i][4] < 0.05
        txt_c = "white" if (j == 1 and raw[i][1] > 1800 and not is_sig) else ("#B22222" if (j == 4 and is_sig) else "black")
        if j == 1 and is_sig:
            txt_c = "black"
        return (txt_c, is_sig)

    fig = plt.figure(figsize=(10.5, 4.8))
    ax = fig.add_axes([0.05, 0.05, 0.90, 0.90])
    _draw_table_manual(ax, col_labels, rows, widths, aligns=aligns,
                       spanners=[("Cell abundance", 1, 4)], cell_bg_fn=bg_fn, cell_style_fn=st_fn,
                       row_h=0.44, title_txt="Table 2. Immune cell subset quantification and statistics")
    return fig


def py_9_77(data=None, palette=None, **kw):
    col_labels = ["Gene", "Cohort A", "Cohort B", "HR", "95% CI", "P value"]
    raw = [
        ("EGFR", 18.5, 21.0, 1.42, "1.08-1.87", "0.011"),
        ("KRAS", 24.2, 19.8, 1.65, "1.24-2.20", "<0.001"),
        ("TP53", 42.6, 38.4, 1.88, "1.45-2.44", "<0.001"),
        ("MYC", 9.8, 12.6, 1.29, "0.96-1.74", "0.092"),
        ("BRAF", 7.1, 8.5, 1.15, "0.84-1.58", "0.39"),
        ("PIK3CA", 12.4, 10.1, 1.31, "0.98-1.75", "0.068"),
        ("PTEN", 11.2, 14.7, 0.76, "0.56-1.03", "0.078"),
        ("ALK", 4.6, 6.2, 0.92, "0.67-1.26", "0.63"),
    ]
    rows = [[r[0], f"{r[1]:.2f}", f"{r[2]:.2f}", f"{r[3]:.2f}", r[4], r[5]] for r in raw]
    widths = [1.3, 1.5, 1.5, 1.2, 1.6, 1.2]
    aligns = ["left", "center", "center", "center", "center", "center"]
    cmap_b = mcolors.LinearSegmentedColormap.from_list("tblblue77", ["#FFFFFF", "#BDD7E7", "#3182BD"])
    norm_b = mcolors.Normalize(0, 45)

    def bg_fn(i, j, rv):
        if j == 1:
            return mcolors.to_hex(cmap_b(norm_b(raw[i][1])))
        if j == 2:
            return mcolors.to_hex(cmap_b(norm_b(raw[i][2])))
        return None

    def st_fn(i, j, rv):
        if j == 5 and raw[i][5] == "<0.001":
            return ("#B22222", True)
        if (j in (1, 2)) and raw[i][j] > 36:
            return ("white", False)
        return ("black", False)

    fig = plt.figure(figsize=(11.2, 5.2))
    ax = fig.add_axes([0.06, 0.06, 0.88, 0.88])
    _draw_table_manual(ax, col_labels, rows, widths, aligns=aligns,
                       spanners=[("Mutation rate (%)", 1, 3)], cell_bg_fn=bg_fn, cell_style_fn=st_fn,
                       row_h=0.44, title_txt="Table 3. Mutation prevalence and hazard ratios in two cohorts")
    return fig


def _radar_data():
    df = load_ds("mtcars").head(4).copy()
    num_cols = [c for c in df.columns if c not in ("carname", "model") and np.issubdtype(df[c].dtype, np.number)][:11]
    # Order variables like R mtcars order: mpg, cyl, disp, hp, drat, wt, qsec, vs, am, gear, carb
    want = ["mpg", "cyl", "disp", "hp", "drat", "wt", "qsec", "vs", "am", "gear", "carb"]
    num_cols = [c for c in want if c in df.columns] or num_cols
    raw_names = list(df.index.astype(str))
    # R renames row 1..4 to Mazda RX4, Mazda RX4 Wag, Datsun 710, Hornet 4 Drive
    assigned_groups = ["Mazda RX4", "Mazda RX4 Wag", "Datsun 710", "Hornet 4 Drive"]
    d_res = {}
    for c in num_cols:
        vals = df[c].values.astype(float)
        mn, mx = vals.min(), vals.max()
        d_res[c] = (vals - mn) / max(mx - mn, 1e-9)
    return num_cols, assigned_groups, d_res


def py_9_78(data=None, palette=None, **kw):
    vars_l, groups_raw, d_res = _radar_data()
    # ggradar sorts group alphabetically: Datsun 710, Hornet 4 Drive, Mazda RX4, Mazda RX4 Wag
    order_g = sorted(range(4), key=lambda i: groups_raw[i])
    ordered_groups = [groups_raw[i] for i in order_g]
    cols4 = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]

    n_v = len(vars_l)
    fig = plt.figure(figsize=(8.2, 7.4))
    ax = fig.add_axes([0.08, 0.06, 0.84, 0.80], projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    angles = np.linspace(0, 2 * np.pi, n_v, endpoint=False)
    angles_closed = np.concatenate([angles, [angles[0]]])

    # Grid circles at 0.25, 0.5, 0.75, 1.0
    for rv in [0.25, 0.5, 0.75, 1.0]:
        ax.plot(np.linspace(0, 2 * np.pi, 300), np.full(300, rv), color="#D0D0D0" if rv < 1 else "#888888",
                ls="--" if rv in (0.5, 1.0) else ":", lw=0.8, zorder=1)
    for a in angles:
        ax.plot([a, a], [0, 1.0], color="#D8D8D8", lw=0.6, zorder=1)

    # Draw series in group order
    for k, gi in enumerate(order_g):
        vals = np.array([d_res[v][gi] for v in vars_l])
        vc = np.concatenate([vals, [vals[0]]])
        c = cols4[k]
        ax.fill(angles_closed, vc, color=c, alpha=0.22, zorder=2 + k)
        ax.plot(angles_closed, vc, color=c, lw=1.6, marker="o", markersize=4.5, label=ordered_groups[k], zorder=5 + k)

    ax.set_ylim(0, 1.15)
    ax.set_xticks(angles)
    ax.set_xticklabels(vars_l, fontsize=9.5, color="black")
    ax.tick_params(axis="x", pad=12)
    ax.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["25%", "50%", "75%", "100%"], fontsize=7.5, color="#777777")
    ax.set_rlabel_position(92)
    ax.grid(False)
    ax.spines["polar"].set_visible(False)

    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.07), ncol=4, frameon=False, fontsize=10, handletextpad=0.5, columnspacing=1.4)
    return fig


def py_9_79(data=None, palette=None, **kw):
    vars_l, groups_raw, d_res = _radar_data()
    # R 9.79 named vector: names(cols4) <- unique(rad_all$group) -> Mazda RX4 #E64B35, Mazda RX4 Wag #4DBBD5, Datsun 710 #00A087, Hornet 4 Drive #3C5488
    named_cols = {
        "Mazda RX4": "#E64B35", "Mazda RX4 Wag": "#4DBBD5", "Datsun 710": "#00A087", "Hornet 4 Drive": "#3C5488",
    }
    n_v = len(vars_l)
    fig = plt.figure(figsize=(8.2, 7.4))
    ax = fig.add_axes([0.08, 0.05, 0.84, 0.76], projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    angles = np.linspace(0, 2 * np.pi, n_v, endpoint=False)
    angles_closed = np.concatenate([angles, [angles[0]]])

    # Background light polygon interior
    bg_x = np.concatenate([[0], [math.cos(a) for a in angles_closed]])
    for rv in [0.25, 0.5, 0.75, 1.0]:
        ax.plot(np.linspace(0, 2 * np.pi, 360), np.full(360, rv), color="#DDDDDD", lw=0.7, zorder=1)
    for a in angles:
        ax.plot([a, a], [0, 1.0], color="#E2E2E2", lw=0.6, zorder=1)

    # Plot order: iterate all 4
    for gname in groups_raw:
        gi = groups_raw.index(gname)
        vals = np.array([d_res[v][gi] for v in vars_l])
        vc = np.concatenate([vals, [vals[0]]])
        col = named_cols[gname]
        ax.fill(angles_closed, vc, color=col, alpha=0.16, zorder=2)
        ax.plot(angles_closed, vc, color=col, lw=1.5, marker="o", markersize=4.2, label=gname, zorder=4)

    ax.set_ylim(0, 1.22)
    ax.set_xticks(angles)
    ax.set_xticklabels(vars_l, fontsize=10, fontweight="bold", color="black")
    ax.tick_params(axis="x", pad=10)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["polar"].set_visible(False)

    # Legend 2 rows at top like R guides(nrow=2) — matplotlib legend ncol=2 gives 2 columns 2 rows (4 items -> 2 rows)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.04), ncol=2, frameon=False, fontsize=10, handlelength=1.6, columnspacing=1.8)
    fig.suptitle("Radar profile comparison across car models", fontsize=13, fontweight="bold", y=0.98)
    return fig


_OVERRIDES: Dict = {
    "9.51": py_9_51, "9.52": py_9_52, "9.53": py_9_53, "9.54": py_9_54, "9.55": py_9_55,
    "9.56": py_9_56, "9.57": py_9_57, "9.58": py_9_58, "9.59": py_9_59, "9.60": py_9_60,
    "9.61": py_9_61, "9.62": py_9_62, "9.63": py_9_63, "9.64": py_9_64, "9.65": py_9_65,
    "9.66": py_9_66, "9.67": py_9_67, "9.68": py_9_68, "9.69": py_9_69, "9.70": py_9_70,
    "9.71": py_9_71, "9.72": py_9_72, "9.73": py_9_73, "9.74": py_9_74, "9.75": py_9_75,
    "9.76": py_9_76, "9.77": py_9_77, "9.78": py_9_78, "9.79": py_9_79,
}
