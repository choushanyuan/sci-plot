# -*- coding: utf-8 -*-
"""Recipes for Book Chapters 4 (ggplot2 grammar), 5 (palettes), 6 (basics) and 8 (fine control).

Every public function follows the signature:
    recipe(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None,
           figsize=None, **params) -> matplotlib.figure.Figure
"""
from __future__ import annotations

import math
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, Polygon, FancyBboxPatch, Circle, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from scipy import stats as sps
from scipy.interpolate import UnivariateSpline

from . import common as C
from .demo_data import make_demo_data

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def get_demo(kind: str, data: Any) -> pd.DataFrame:
    if data is None:
        return make_demo_data(kind)
    return C.load_table(data)


def _resolve_cat_y_g(df: pd.DataFrame, x=None, y=None, group=None, prefer_x=None, prefer_group=None):
    ncols = C.numeric_cols(df)
    non_num = [c for c in df.columns if c not in ncols]
    y_col = y
    if y_col is None:
        for cand in ["y", "value", "val", "expression", "score"]:
            if cand in df.columns and pd.api.types.is_numeric_dtype(df[cand]):
                y_col = cand
                break
        if y_col is None:
            y_col = ncols[0] if ncols else df.columns[-1]
    if x is None:
        if prefer_x and prefer_x in df.columns:
            x_col = prefer_x
        elif "category" in df.columns:
            x_col = "category"
        elif "group" in df.columns and group != "group":
            x_col = "group"
        elif non_num:
            x_col = non_num[0]
        else:
            x_col = df.columns[0]
    else:
        x_col = x
    g_col = group
    if g_col is None:
        if prefer_group and prefer_group in df.columns and prefer_group != x_col:
            g_col = prefer_group
        else:
            # pick a discrete column different from x_col (only for grouped variants that request it)
            pass
    if g_col is not None and g_col not in df.columns:
        raise ValueError(f"group column '{g_col}' not in data")
    if x_col not in df.columns:
        raise ValueError(f"x column '{x_col}' not in data")
    return x_col, y_col, g_col


def draw_strip(ax, label: str, position: str = "top", color: str = "#E5E5E5", text_color: str = "#111111",
               fontsize: float = 8.0, height: float = 0.13, width: float = 0.075):
    """ggplot2-like facet strip rectangle attached to axes."""
    if position == "top":
        rect = Rectangle((0, 1.0), 1.0, height, transform=ax.transAxes, facecolor=color, edgecolor="white",
                         linewidth=0.8, zorder=8, clip_on=False)
        ax.add_patch(rect)
        ax.text(0.5, 1.0 + height / 2.0, str(label), transform=ax.transAxes, ha="center", va="center",
                fontsize=fontsize, color=text_color, zorder=9)
    else:  # right
        rect = Rectangle((1.0, 0), width, 1.0, transform=ax.transAxes, facecolor=color, edgecolor="white",
                         linewidth=0.8, zorder=8, clip_on=False)
        ax.add_patch(rect)
        ax.text(1.0 + width / 2.0, 0.5, str(label), transform=ax.transAxes, ha="center", va="center",
                rotation=-90, fontsize=fontsize, color=text_color, zorder=9)


def loess_predict(x: Sequence[float], y: Sequence[float], span: float = 0.75, degree: int = 1,
                  n_points: int = 100) -> Tuple[np.ndarray, np.ndarray]:
    """Local polynomial regression (LOESS) in pure numpy. Returns sorted (x_grid, y_pred)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x, y = x[mask], y[mask]
    if len(x) < 4:
        return np.array([]), np.array([])
    order = np.argsort(x)
    x, y = x[order], y[order]
    xg = np.linspace(np.min(x), np.max(x), n_points)
    span = float(np.clip(span, 0.2, 1.0))
    q = max(degree + 2, int(math.ceil(span * len(x))))
    q = min(q, len(x))
    out = np.zeros(n_points)
    for i, xi in enumerate(xg):
        d = np.abs(x - xi)
        h = np.max(np.partition(d, q - 1)[:q]) + 1e-12
        w = np.clip(1.0 - (d / h) ** 3, 0, 1) ** 3
        X = np.column_stack([(x - xi) ** p for p in range(degree + 1)])
        W = np.diag(w)
        A = X.T @ W @ X + np.eye(degree + 1) * 1e-10
        b = X.T @ W @ y
        beta = np.linalg.solve(A, b)
        out[i] = beta[0]
    return xg, out


def ols_stats(x: Sequence[float], y: Sequence[float], degree: int = 1) -> Dict[str, Any]:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    X = np.vander(x, N=degree + 1, increasing=True)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    yhat = X @ beta
    resid = y - yhat
    n, p = len(x), degree + 1
    ssr = float(np.sum(resid ** 2))
    sst = float(np.sum((y - np.mean(y)) ** 2)) + 1e-12
    r2 = 1.0 - ssr / sst
    df_resid = max(1, n - p)
    r2_adj = 1.0 - (1.0 - r2) * (n - 1) / df_resid
    mse = ssr / df_resid
    try:
        cov = mse * np.linalg.inv(X.T @ X)
        se_beta = np.sqrt(np.diag(cov))
        tstat = beta / se_beta
        pvals = 2.0 * sps.t.sf(np.abs(tstat), df_resid)
        f_stat = ((sst - ssr) / degree) / mse if degree > 0 and mse > 0 else 0.0
        p_overall = float(sps.f.sf(f_stat, degree, df_resid))
    except Exception:
        se_beta = np.full(len(beta), np.nan)
        pvals = np.full(len(beta), np.nan)
        p_overall = np.nan
    return {"beta": beta, "yhat": yhat, "r2": r2, "r2_adj": r2_adj, "p": p_overall, "n": n,
            "degree": degree, "x": x, "y": y, "mse": mse}


def format_equation(beta: np.ndarray, digits: int = 2) -> str:
    # beta[0] + beta[1] x + beta[2] x^2
    def s(v):
        return f"{abs(v):.{digits}f}"
    terms = [f"{s(beta[0])}"]
    for i in range(1, len(beta)):
        coef = s(beta[i])
        sign = "+" if beta[i] >= 0 else "-"
        xterm = "x" if i == 1 else f"x$^{{{i}}}$"
        terms.append(f" {sign} {coef}{xterm}")
    return "y = " + "".join(terms)


def ellipse_95(ax, x: Sequence[float], y: Sequence[float], color: str, alpha: float = 0.15,
               lw: float = 1.0, ls: str = "-", fill: bool = True, zorder: int = 1):
    from matplotlib.patches import Ellipse
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    if len(x) < 4:
        return None
    cov = np.cov(x, y)
    if not np.all(np.isfinite(cov)):
        return None
    vals, vecs = np.linalg.eigh(cov)
    vals = np.maximum(vals, 1e-12)
    order = np.argsort(vals)[::-1]
    vals, vecs = vals[order], vecs[:, order]
    angle = math.degrees(math.atan2(vecs[1, 0], vecs[0, 0]))
    # 95% chi-square quantile = 5.991
    width, height = 2.0 * math.sqrt(5.991 * vals[0]), 2.0 * math.sqrt(5.991 * vals[1])
    e = Ellipse((np.mean(x), np.mean(y)), width, height, angle=angle,
                facecolor=color if fill else "none", edgecolor=color, lw=lw, ls=ls,
                alpha=alpha, zorder=zorder)
    ax.add_patch(e)
    if fill:
        # border drawn with full opacity line via second ellipse
        e2 = Ellipse((np.mean(x), np.mean(y)), width, height, angle=angle,
                     facecolor="none", edgecolor=color, lw=lw, ls=ls, zorder=zorder + 1)
        ax.add_patch(e2)
    return e


def _cat_values_summary(df, x_col, y_col, g_col=None, agg="mean", err="se"):
    """Aggregate raw observations by x (and optional g) returning mean and error arrays."""
    sub = df[[x_col, y_col] + ([g_col] if g_col else [])].copy()
    sub[y_col] = C.to_numeric(sub[y_col])
    sub = sub.dropna(subset=[x_col, y_col])
    if g_col:
        g_levels = C.as_categories(sub[g_col])
        x_levels = C.as_categories(sub[x_col])
    else:
        g_levels = [None]
        x_levels = C.as_categories(sub[x_col])
    res = {}
    for g in g_levels:
        rows = []
        s2 = sub if g is None else sub[sub[g_col] == g]
        for xv in x_levels:
            v = s2.loc[s2[x_col] == xv, y_col].values.astype(float)
            if len(v) == 0:
                rows.append((np.nan, np.nan, np.nan, 0))
            else:
                mu = np.mean(v)
                sd = np.std(v, ddof=1) if len(v) > 1 else 0.0
                se = sd / math.sqrt(len(v)) if len(v) > 0 else 0.0
                e = se if err == "se" else sd if err == "sd" else 0.0
                rows.append((mu, e, v.min(), len(v)))
        res[g] = np.array(rows, dtype=float)
    return x_levels, g_levels, res


# ===========================================================================
# 6.1 Scatter series & Ch4 aesthetics
# ===========================================================================

def scatter_base(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group" if group else "xy", data)
    ncols = C.numeric_cols(df)
    if x is None:
        x = "x" if "x" in df.columns else ncols[0]
    if y is None:
        y = "y" if "y" in df.columns else next(c for c in ncols if c != x)
    if ax is None:
        fig, ax = plt.subplots(figsize=figsize or (5.0, 4.0))
    else:
        fig = ax.figure
    xv, yv = C.to_numeric(df[x]), C.to_numeric(df[y])
    if group and group in df.columns:
        gs, cmap = C.groups_and_colors(df, group, palette)
        for g, col in cmap.items():
            m = (df[group] == g).values
            ax.scatter(xv[m], yv[m], s=params.get("s", 22), color=col, alpha=params.get("alpha", 0.85),
                       edgecolors="white", linewidths=0.3, label=str(g), zorder=3)
        ax.legend(title=group, loc="best", frameon=True, framealpha=0.9, edgecolor="none")
    else:
        ax.scatter(xv, yv, s=params.get("s", 24), color=params.get("color_hex") or (C.get_qualitative_colors(1, palette)[0] if palette else "#2E6FBB"),
                   alpha=params.get("alpha", 0.85), edgecolors="white", linewidths=0.3, zorder=3)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def scatter_shapes(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None,
                   variant: str = "both", **params):
    if variant in ("markers", "shapes_gallery", "stars"):
        return point_shape_gallery(data=None, variant="stars" if variant == "stars" else "pch", figsize=figsize or (7, 4.5), title=title)
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    group = group or ("group" if "group" in df.columns else None)
    if ax is None:
        fig, ax = plt.subplots(figsize=figsize or (5.5, 4.2))
    else:
        fig = ax.figure
    markers = ["o", "s", "^", "D", "v", "P", "X", "p"]
    xv, yv = C.to_numeric(df[x]), C.to_numeric(df[y])
    gs, cmap = C.groups_and_colors(df, group, palette)
    for i, (g, col) in enumerate(cmap.items()):
        m = (df[group] == g).values if group else np.ones(len(df), bool)
        mk = markers[i % len(markers)] if variant in ("shape", "both") else "o"
        if variant == "shape":
            # pure shape mapping with uniform color (like aes(shape=group) + fixed color outside aes)
            ax.scatter(xv[m], yv[m], s=params.get("s", 36), marker=mk, facecolors="#3B6EA8",
                       edgecolors="white", linewidths=0.6, alpha=0.92, label=str(g), zorder=3)
        else:
            ax.scatter(xv[m], yv[m], s=params.get("s", 32), marker=mk, facecolors=col,
                       edgecolors="white", linewidths=0.6, alpha=0.92, label=str(g), zorder=3)
    ax.legend(title=group, loc="best")
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def point_shape_gallery(data=None, variant: str = "pch", title=None, figsize=None, palette=None, **params):
    """ggplot2 pch shape reference (circles, squares, triangles, stars, cross shapes)."""
    fig, ax = plt.subplots(figsize=figsize or (7.0, 4.2))
    # Matplotlib equivalents of R pch 0..25 plus filled star polygon
    specs = [
        ("0", "s", "white"), ("1", "o", "white"), ("2", "^", "white"), ("3", "+", "none"),
        ("4", "x", "none"), ("5", "D", "white"), ("6", "v", "white"), ("7", "s", "none"),
        ("8", "*", "none"), ("9", "D", "white"), ("10", "o", "white"), ("11", "p", "white"),
        ("12", "h", "white"), ("13", "o", "white"), ("14", "s", "white"), ("15", "s", "color"),
        ("16", "o", "color"), ("17", "^", "color"), ("18", "D", "color"), ("19", "o", "color"),
        ("20", ".", "color"), ("21", "o", "fill"), ("22", "s", "fill"), ("23", "D", "fill"),
        ("24", "^", "fill"), ("25", "v", "fill"),
    ]
    accent = C.get_qualitative_colors(1, palette)[0]
    cols = 9
    ax.set_xlim(-0.8, cols - 0.2)
    ax.set_ylim(-3.4, 3.4)
    ax.axis("off")
    for i, (pch, mk, mode) in enumerate(specs):
        r, c = divmod(i, cols)
        x = c
        y = 2.2 - r * 2.0
        if mk == "+":
            ax.plot([x], [y], marker="+", ms=13, color="#222222", mew=1.5)
        elif mk == "x":
            ax.plot([x], [y], marker="x", ms=11, color="#222222", mew=1.5)
        elif mode == "none":
            ax.plot([x], [y], marker=mk, ms=13, markerfacecolor="white", markeredgecolor="#222222", markeredgewidth=1.1)
        elif mode == "color":
            ax.plot([x], [y], marker=mk, ms=12, markerfacecolor=accent, markeredgecolor="#222222", markeredgewidth=0.8)
        elif mode == "fill":
            ax.plot([x], [y], marker=mk, ms=13, markerfacecolor="#8BC5D8", markeredgecolor="#222222", markeredgewidth=1.0)
        else:
            ax.plot([x], [y], marker=mk, ms=12, markerfacecolor="white", markeredgecolor="#222222", markeredgewidth=1.1)
        ax.text(x, y - 0.75, f"pch={pch}", ha="center", va="top", fontsize=8)
    # Star / ggstar extra row on right column if space
    star = C.star_marker(0.38, 0.17, 5)
    ax.add_patch(Polygon(star + np.array([cols - 1, -2.0]), closed=True, facecolor="#E284A6", edgecolor="#222222", lw=0.8))
    ax.text(cols - 1, -2.75, "geom_star", ha="center", va="top", fontsize=8)
    ax.set_title(title or "Point shapes (pch 0–25 equivalents & star marker)", fontsize=10, pad=10)
    return fig


def scatter_continuous_map(data=None, x=None, y=None, color=None, size=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    zcol = color if (color and color in df.columns) else ("z" if "z" in df.columns else ncols[2 % len(ncols)])
    col_is_cat = C.is_discrete_like(df[zcol], 10) and not params.get("force_continuous", False)
    fig, ax = (plt.subplots(figsize=figsize or (5.6, 4.4)) if ax is None else (ax.figure, ax))
    xv, yv = C.to_numeric(df[x]), C.to_numeric(df[y])
    if size and size in df.columns:
        sv = C.to_numeric(df[size]).values
        sv = (sv - np.nanmin(sv)) / (np.ptp(sv) + 1e-12) * 110 + 12
    else:
        sv = params.get("s", 32)
    if col_is_cat:
        gs, cmap = C.groups_and_colors(df, zcol, palette)
        for g, col in cmap.items():
            m = (df[zcol] == g).values
            ax.scatter(xv[m], yv[m], s=sv[m] if isinstance(sv, np.ndarray) else sv, color=col, alpha=0.85, label=str(g), edgecolors="white", linewidths=0.3)
        ax.legend(title=zcol, loc="best")
    else:
        zv = C.to_numeric(df[zcol]).values
        cmap_obj = C.get_colormap(palette or "scico_batlow", "sequential")
        sc = ax.scatter(xv, yv, c=zv, cmap=cmap_obj, s=sv, alpha=0.92, edgecolors="white", linewidths=0.3)
        cb = fig.colorbar(sc, ax=ax, pad=0.03, fraction=0.046)
        cb.set_label(zcol, fontsize=8)
        cb.outline.set_visible(False)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def scatter_labels(data=None, x=None, y=None, label=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    label = label or ("label" if "label" in df.columns else None)
    group = group or ("group" if "group" in df.columns and params.get("color_by_group", True) else None)
    fig, ax = (plt.subplots(figsize=figsize or (6.0, 4.8)) if ax is None else (ax.figure, ax))
    xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
    gs, cmap = C.groups_and_colors(df, group, palette)
    if group:
        for g, col in cmap.items():
            m = (df[group] == g).values
            ax.scatter(xv[m], yv[m], s=24, color=col, alpha=0.8, label=str(g), zorder=3)
        ax.legend(title=group, loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False)
    else:
        ax.scatter(xv, yv, s=24, color="#3360A7", alpha=0.8, zorder=3)
    if label and label in df.columns:
        texts_all = df[label].astype(str).values
        non_empty = [i for i in range(len(texts_all)) if texts_all[i] not in ("", "nan", "None")]
        pool = non_empty if non_empty else list(range(len(df)))
        max_lab = params.get("max_labels", 16)
        if len(pool) > max_lab:
            pts = np.column_stack([xv[pool], yv[pool]])
            chosen = [int(np.argmax(pts[:, 0]))]
            for _ in range(max_lab - 1):
                d = np.min(np.linalg.norm(pts[:, None, :] - pts[chosen][None, :, :], axis=2), axis=1)
                d[chosen] = -1
                chosen.append(int(np.argmax(d)))
            idx = np.array([pool[c] for c in chosen])
        else:
            idx = np.array(pool)
        C.repel_labels(ax, xv[idx], yv[idx], [str(df[label].iloc[i]) for i in idx], fontsize=params.get("label_size", 7.0))
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def scatter_repel(data=None, x=None, y=None, label=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_repel", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    label = label or ("label" if "label" in df.columns else df.columns[-1])
    fig, ax = (plt.subplots(figsize=figsize or (6.4, 5.2)) if ax is None else (ax.figure, ax))
    xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
    colmap = C.get_colormap(palette or "scico_batlow", "sequential")
    sc = ax.scatter(xv, yv, c=C.to_numeric(df["z"] if "z" in df.columns else df[y]).values,
                    cmap=colmap, s=30, edgecolors="white", linewidths=0.4, zorder=3)
    fig.colorbar(sc, ax=ax, fraction=0.04, pad=0.03).set_label("Score", fontsize=8)
    labels = [str(t) for t in df[label].values]
    # auto-label top 25 points by distance from center if most labels empty
    if sum(1 for t in labels if t and t != "nan") < 8:
        order = np.argsort(-np.hypot(xv - np.mean(xv), yv - np.mean(yv)))[:25]
        labels = [""] * len(df)
        for i in order:
            labels[i] = f"P{i+1}"
    idx = [i for i, t in enumerate(labels) if t and t.lower() != "nan"]
    C.repel_labels(ax, xv[idx], yv[idx], [labels[i] for i in idx], fontsize=params.get("label_size", 7.0))
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.margins(0.15)
    if title:
        ax.set_title(title)
    return fig


def scatter_highlight_label(data=None, x=None, y=None, label=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    fig, ax = (plt.subplots(figsize=figsize or (6.0, 4.8)) if ax is None else (ax.figure, ax))
    xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
    # highlight group = top group by mean y, or specified highlight_group / condition
    hl_group = params.get("highlight_group")
    gs, cmap = C.groups_and_colors(df, group or "group", palette)
    if group or "group" in df.columns:
        gcol = group or "group"
        if hl_group is None:
            # choose group with highest mean y
            hl_group = df.groupby(gcol)[y].apply(lambda s: C.to_numeric(s).mean()).idxmax()
        for g, col in cmap.items():
            m = (df[gcol] == g).values
            if g == hl_group:
                ax.scatter(xv[m], yv[m], s=45, color=col, edgecolor="black", linewidth=0.5, zorder=4, label=f"{g} (highlight)")
            else:
                ax.scatter(xv[m], yv[m], s=20, color="#CCCCCC", alpha=0.7, zorder=2, label="Other groups" if g == next(k for k in gs if k != hl_group) else None)
        hm = (df[gcol] == hl_group).values
        ellipse_95(ax, xv[hm], yv[hm], cmap.get(hl_group, "#E64B35"), alpha=0.18, lw=1.6, ls="--", zorder=2)
    else:
        ax.scatter(xv, yv, s=25, color="#BBBBBB", zorder=2)
        hm = yv >= np.percentile(yv, 80)
        ax.scatter(xv[hm], yv[hm], s=45, color="#E64B35", zorder=4)
    ax.legend(loc="lower left")
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def scatter_math_text(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    fig, ax = (plt.subplots(figsize=figsize or (6.0, 4.8)) if ax is None else (ax.figure, ax))
    xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
    ax.scatter(xv, yv, s=22, color="#4DBBD5", alpha=0.8, edgecolors="white", linewidths=0.3)
    ols = ols_stats(xv, yv, 1)
    xg = np.linspace(np.min(xv), np.max(xv), 100)
    ax.plot(xg, np.polyval(ols["beta"][::-1], xg), color="#E64B35", lw=1.6)
    eq = f"$y = {ols['beta'][1]:.2f}x + {ols['beta'][0]:.2f}$" if ols["beta"][0] >= 0 else f"$y = {ols['beta'][1]:.2f}x - {abs(ols['beta'][0]):.2f}$"
    ax.text(0.05, 0.92, eq, transform=ax.transAxes, fontsize=11, va="top")
    ax.text(0.05, 0.82, f"$R^2 = {ols['r2']:.3f}$,  $P$ {('< 0.001' if ols['p'] < 0.001 else '= ' + format_p_short(ols['p']))}",
            transform=ax.transAxes, fontsize=10)
    ax.text(0.65, 0.12, r"$\alpha + \beta = \sqrt{\gamma^2 + \mu^2}$", transform=ax.transAxes, fontsize=10)
    ax.set_xlabel(r"$x$ (Expression, $\log_2$)")
    ax.set_ylabel(r"$y$ ($\alpha$ level, $\mu$M)")
    if title:
        ax.set_title(title)
    return fig


def format_p_short(p):
    if p < 0.001:
        return "< 0.001"
    return f"{p:.3f}"


def scatter_fit(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    method = params.get("method", "loess")
    df = get_demo("xy_group" if group else "xy", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    group = group or (None if "group" not in df.columns else "group")
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.4)) if ax is None else (ax.figure, ax))
    gs, cmap = C.groups_and_colors(df, group, palette)
    subgroups = list(cmap.items()) if group else [(None, "#3B7EA1")]
    for g, col in subgroups:
        s2 = df if g is None else df[df[group] == g]
        xv = C.to_numeric(s2[x]).values
        yv = C.to_numeric(s2[y]).values
        m = np.isfinite(xv) & np.isfinite(yv)
        xv, yv = xv[m], yv[m]
        ax.scatter(xv, yv, s=params.get("s", 18), color=col, alpha=0.55, label=str(g) if g is not None else None, zorder=2)
        if method in ("lm", "linear"):
            ols = ols_stats(xv, yv, int(params.get("degree", 1)))
            xg = np.linspace(xv.min(), xv.max(), 120)
            X = np.vander(xg, N=ols["degree"] + 1, increasing=True)
            yg = X @ ols["beta"]
            ax.plot(xg, yg, color=col, lw=1.8, label=None, zorder=3)
            if params.get("se", True):
                Xo = np.vander(xv, N=ols["degree"] + 1, increasing=True)
                XtX_inv = np.linalg.pinv(Xo.T @ Xo)
                se_fit = np.sqrt(np.sum((X @ XtX_inv) * X, axis=1) * ols["mse"])
                tq = sps.t.ppf(0.975, max(1, ols["n"] - ols["degree"] - 1))
                ax.fill_between(xg, yg - tq * se_fit, yg + tq * se_fit, color=col, alpha=0.18, lw=0)
        else:
            xg, yg = loess_predict(xv, yv, span=params.get("span", 0.75))
            ax.plot(xg, yg, color=col, lw=1.8, ls=params.get("ls", "-"), label=None, zorder=3)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if group:
        ax.legend(title=group, loc="best")
    if title:
        ax.set_title(title)
    return fig


def scatter_model_eq(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    group = group if (group and group in df.columns) else (None if params.get("multi_group", True) is False else "group")
    fig, ax = (plt.subplots(figsize=figsize or (6.4, 4.8)) if ax is None else (ax.figure, ax))
    degree = int(params.get("degree", 2 if params.get("quad", False) else 1))
    if group and group in df.columns:
        gs, cmap = C.groups_and_colors(df, group, palette)
        y0 = 0.96
        for gi, (g, col) in enumerate(cmap.items()):
            s2 = df[df[group] == g]
            xv, yv = C.to_numeric(s2[x]).values, C.to_numeric(s2[y]).values
            ax.scatter(xv, yv, s=20, color=col, alpha=0.65, label=str(g), zorder=2)
            ols = ols_stats(xv, yv, degree)
            xg = np.linspace(xv.min(), xv.max(), 120)
            yg = np.vander(xg, N=degree + 1, increasing=True) @ ols["beta"]
            ax.plot(xg, yg, color=col, lw=1.8)
            eq = format_equation(ols["beta"])
            ax.text(0.03, y0 - gi * 0.16, f"{g}: {eq}\n$R^2$ = {ols['r2']:.3f}, P {('< 0.001' if ols['p'] < 0.001 else '=' + format_p_short(ols['p']))}",
                    transform=ax.transAxes, fontsize=7.2, color=col, va="top",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=col, lw=0.6, alpha=0.9))
        ax.legend(loc="lower right")
    else:
        xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
        ax.scatter(xv, yv, s=22, color="#3360A7", alpha=0.75, zorder=2)
        ols = ols_stats(xv, yv, degree)
        xg = np.linspace(xv.min(), xv.max(), 120)
        yg = np.vander(xg, N=degree + 1, increasing=True) @ ols["beta"]
        ax.plot(xg, yg, color="#E284A6", lw=2.0)
        ax.text(0.04, 0.95, f"{format_equation(ols['beta'])}\n$R^2$ = {ols['r2']:.3f},  $P$ {'< 0.001' if ols['p'] < 0.001 else '=' + format_p_short(ols['p'])}",
                transform=ax.transAxes, fontsize=9.5, va="top", bbox=dict(boxstyle="round", fc="#FFF8F0", ec="#E284A6", lw=0.8))
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def scatter_ci(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    fig, ax = (plt.subplots(figsize=figsize or (5.6, 4.4)) if ax is None else (ax.figure, ax))
    xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
    # Also show point-level CI error bars if ymin/ymax columns provided
    if "ymin" in df.columns and "ymax" in df.columns:
        ax.errorbar(xv, yv, yerr=[yv - C.to_numeric(df["ymin"]).values, C.to_numeric(df["ymax"]).values - yv],
                    fmt="o", color="#3360A7", ecolor="#7A9E7E", elinewidth=1.0, capsize=3, markersize=5, zorder=3)
    else:
        ax.scatter(xv, yv, s=18, color="#B0BEC5", alpha=0.7, label="Observations", zorder=2)
    ols = ols_stats(xv, yv, 1)
    xg = np.linspace(xv.min(), xv.max(), 150)
    Xg = np.vander(xg, 2, increasing=True)
    Xo = np.vander(xv, 2, increasing=True)
    XtX_inv = np.linalg.pinv(Xo.T @ Xo)
    yg = Xg @ ols["beta"]
    se_fit = np.sqrt(np.sum((Xg @ XtX_inv) * Xg, axis=1) * ols["mse"])
    se_pred = np.sqrt(ols["mse"] + se_fit ** 2)
    tq = sps.t.ppf(0.975, max(1, ols["n"] - 2))
    col = C.get_qualitative_colors(1, palette)[0]
    ax.fill_between(xg, yg - tq * se_pred, yg + tq * se_pred, color=col, alpha=0.08, label="95% prediction interval", zorder=1)
    ax.fill_between(xg, yg - tq * se_fit, yg + tq * se_fit, color=col, alpha=0.28, label="95% confidence interval", zorder=2)
    ax.plot(xg, yg, color=col, lw=2.0, label="Fitted line", zorder=3)
    ax.legend(loc="best")
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def scatter_zoom(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    fig, ax = (plt.subplots(figsize=figsize or (6.2, 4.8)) if ax is None else (ax.figure, ax))
    xv, yv = C.to_numeric(df[x]).values, C.to_numeric(df[y]).values
    gs, cmap = C.groups_and_colors(df, group or ("group" if "group" in df.columns else None), palette)
    if cmap:
        for g, col in cmap.items():
            m = (df[group or "group"] == g).values
            ax.scatter(xv[m], yv[m], s=26, color=col, alpha=0.85, label=str(g), zorder=3)
        ax.legend(loc="lower left")
    else:
        ax.scatter(xv, yv, s=26, color="#3B7EA1", alpha=0.85)
    # Define zoom window on dense region
    x0, x1 = np.percentile(xv, 40), np.percentile(xv, 68)
    y0, y1 = np.percentile(yv, 40), np.percentile(yv, 68)
    inset = ax.inset_axes([0.56, 0.12, 0.40, 0.36])
    inset.scatter(xv, yv, s=35, color=[cmap[df[group or "group"].iloc[i]] if cmap else "#3B7EA1" for i in range(len(df))], alpha=0.9)
    inset.set_xlim(x0, x1)
    inset.set_ylim(y0, y1)
    inset.tick_params(labelsize=6.5, length=2)
    for s in inset.spines.values():
        s.set_linewidth(0.7)
        s.set_edgecolor("#444444")
    # Rectangle and connectors
    from matplotlib.patches import ConnectionPatch
    ax.indicate_inset_zoom(inset, edgecolor="#333333", alpha=0.85, linewidth=0.9, linestyle="--")
    ax.text(0.58, 0.49, "Zoomed region", transform=ax.transAxes, fontsize=7.5, color="#333333")
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def polar_scatter(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group", data)
    fig = plt.figure(figsize=figsize or (5.4, 4.8))
    axp = ax if ax is not None and getattr(ax, "name", "") == "polar" else fig.add_subplot(111, projection="polar")
    theta_col = x if (x and x in df.columns) else None
    r_col = y if (y and y in df.columns) else ("y" if "y" in df.columns else C.numeric_cols(df)[1])
    if theta_col:
        # numeric angle or categorical mapped to angles
        if pd.api.types.is_numeric_dtype(df[theta_col]):
            th = np.deg2rad(C.to_numeric(df[theta_col]).values % 360)
        else:
            cats = C.as_categories(df[theta_col])
            pos = {c: i for i, c in enumerate(cats)}
            th = np.array([(pos[v] + rng_j) * 2 * np.pi / len(cats) for v, rng_j in zip(df[theta_col], np.random.default_rng(1).uniform(-0.2, 0.2, len(df)))])
    else:
        th = np.deg2rad(np.linspace(0, 360, len(df), endpoint=False) + np.random.default_rng(2).normal(0, 3, len(df)))
    r = np.clip(C.to_numeric(df[r_col]).values, 0, None)
    gs, cmap = C.groups_and_colors(df, group or ("group" if "group" in df.columns else None), palette)
    if cmap:
        for g, col in cmap.items():
            m = (df[group or "group"] == g).values
            axp.scatter(th[m], r[m], s=34, color=col, alpha=0.85, label=str(g), edgecolors="white", linewidths=0.4)
        axp.legend(title=group or "group", loc="upper left", bbox_to_anchor=(1.05, 1.0))
    else:
        axp.scatter(th, r, s=34, color="#3360A7", alpha=0.85)
    axp.set_theta_zero_location("N")
    axp.set_theta_direction(-1)
    axp.grid(color="#DDDDDD", lw=0.6)
    if title:
        axp.set_title(title, pad=16)
    return fig


def scatter_dodge(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("group_value", data)
    if x is None:
        x = "group" if "group" in df.columns else df.columns[0]
    if y is None:
        y = "y" if "y" in df.columns else C.numeric_cols(df)[0]
    # fill/dodge subgroups: if subgroup exists and no group passed, use subgroup to create clustered scatter
    dodge = group if (group and group in df.columns) else ("subgroup" if "subgroup" in df.columns and x != "subgroup" else None)
    fig, ax = (plt.subplots(figsize=figsize or (6.0, 4.4)) if ax is None else (ax.figure, ax))
    rng = np.random.default_rng(42)
    xlev = C.as_categories(df[x])
    xpos = {v: i for i, v in enumerate(xlev)}
    yv = C.to_numeric(df[y]).values
    if dodge:
        gs, cmap = C.groups_and_colors(df, dodge, palette)
        n_g = len(gs)
        width = 0.72 / max(n_g, 1)
        for gi, (g, col) in enumerate(cmap.items()):
            m = (df[dodge] == g).values
            base = df.loc[m, x].map(xpos).values.astype(float)
            jitter = rng.uniform(-0.35 * width, 0.35 * width, m.sum())
            px = base + (gi - (n_g - 1) / 2) * width + jitter
            ax.scatter(px, yv[m], s=22, color=col, alpha=0.85, label=str(g), edgecolors="white", linewidths=0.3, zorder=3)
        ax.legend(title=dodge, loc="best")
    else:
        pos = np.array([xpos[v] for v in df[x]])
        ax.scatter(pos + rng.uniform(-0.22, 0.22, len(pos)), yv, s=22, color="#4C78A8", alpha=0.8)
    ax.set_xticks(range(len(xlev)))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def beeswarm_positions(y: Sequence[float], bw: Optional[float] = None) -> np.ndarray:
    """1D beeswarm: place points along vertical axis y and pack horizontally without overlap."""
    y = np.asarray(y, dtype=float)
    n = len(y)
    if n == 0:
        return np.array([])
    if bw is None or bw <= 0:
        sd = float(np.std(y)) or 1.0
        bw = 1.06 * sd * (n ** (-0.2))
        if bw <= 0:
            bw = max(float(np.ptp(y)), 1.0) / 40.0
    order = np.argsort(y)
    offsets = np.full(n, np.nan)
    # grid step proportional to bw
    step = bw * 0.28
    for idx_pos in order:
        yi = y[idx_pos]
        found = None
        for k in range(0, 250):
            cands = [0.0] if k == 0 else [k * step, -k * step]
            for cand in cands:
                ok = True
                for j in range(n):
                    if j == idx_pos or np.isnan(offsets[j]):
                        continue
                    if abs(y[j] - yi) < bw and abs(offsets[j] - cand) < bw * 0.95:
                        ok = False
                        break
                if ok:
                    found = cand
                    break
            if found is not None:
                break
        offsets[idx_pos] = 0.0 if found is None else found
    # normalize symmetric around 0 and scale so typical swarm half-width ~ 0.22 category units
    offsets -= (offsets.min() + offsets.max()) / 2.0
    mx = float(np.max(np.abs(offsets))) if n else 1.0
    if mx > 1e-9:
        offsets = offsets / mx * 0.24
    return offsets


def beeswarm_plot(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("group_value", data)
    if x is None:
        x = "group" if "group" in df.columns else df.columns[0]
    if y is None:
        y = "y" if "y" in df.columns else C.numeric_cols(df)[0]
    dodge = group if (group and group in df.columns and group != x) else None
    fig, ax = (plt.subplots(figsize=figsize or (5.6, 4.4)) if ax is None else (ax.figure, ax))
    xlev = C.as_categories(df[x])
    xpos = {v: i for i, v in enumerate(xlev)}
    yv = C.to_numeric(df[y]).values
    if dodge:
        gs, cmap = C.groups_and_colors(df, dodge, palette)
        n_g = len(gs)
        for gi, (g, col) in enumerate(cmap.items()):
            sub = df[df[dodge] == g]
            xv = sub[x].map(xpos).values.astype(float)
            yv_s = C.to_numeric(sub[y]).values
            offsets = beeswarm_positions(yv_s, bw=np.ptp(yv_s) / 45.0 + 1e-9)
            base_x = xv + (gi - (n_g - 1) / 2.0) * 0.34
            ax.scatter(base_x + offsets, yv_s, s=params.get("s", 22), color=col, alpha=0.88, edgecolors="none", label=str(g))
        ax.legend(title=dodge, loc="best")
    else:
        xs_all, ys_all, cs = [], [], []
        cols = C.get_qualitative_colors(len(xlev), palette)
        for xi, lev in enumerate(xlev):
            vals = C.to_numeric(df.loc[df[x] == lev, y]).values
            off = beeswarm_positions(vals, bw=np.ptp(vals) / 50.0 + 1e-9)
            xs_all.extend((xi + off).tolist())
            ys_all.extend(vals.tolist())
            cs.extend([cols[xi]] * len(vals))
        ax.scatter(xs_all, ys_all, s=params.get("s", 22), c=cs, alpha=0.88, edgecolors="none")
    ax.set_xticks(range(len(xlev)))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def errorbar_point(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    """Mean +/- SE or SD point-range plot (with optional mean connecting lines & raw jitter)."""
    # Also accept pre-summarized data with mean & se/sd columns
    df = get_demo("group_value", data)
    if y is None:
        y = next((c for c in ["mean", "y", "value"] if c in df.columns), C.numeric_cols(df)[0])
    mean_col = y
    err_col = params.get("err_col") or next((c for c in ["se", "sd", "error"] if c in df.columns), None)
    err_type = params.get("err", "se")
    if err_col is not None:
        x_col = x or next((c for c in ["category", "group", "time"] if c in df.columns), df.columns[0])
        g_col = group if (group and group in df.columns) else None
        xlev = C.as_categories(df[x_col])
        xpos = {v: i for i, v in enumerate(xlev)}
        fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.4)) if ax is None else (ax.figure, ax))
        if g_col:
            gs, cmap = C.groups_and_colors(df, g_col, palette)
            n_g = len(gs)
            for gi, (g, col) in enumerate(cmap.items()):
                sub = df[df[g_col] == g]
                px = sub[x_col].map(xpos).values.astype(float) + (gi - (n_g - 1) / 2) * 0.22
                yv = C.to_numeric(sub[mean_col]).values
                ev = C.to_numeric(sub[err_col]).values
                ax.errorbar(px, yv, yerr=ev, fmt="o", color=col, ecolor=col, elinewidth=1.3, capsize=3, markersize=6, label=str(g), zorder=3)
                ax.plot(px, yv, color=col, lw=1.0, alpha=0.7)
            ax.legend(title=g_col)
        else:
            px = np.array([xpos[v] for v in df[x_col]], dtype=float)
            yv = C.to_numeric(df[mean_col]).values
            ev = C.to_numeric(sub[err_col]).values
            col = C.get_qualitative_colors(1, palette)[0]
            ax.errorbar(px, yv, yerr=ev, fmt="o", color=col, ecolor=col, elinewidth=1.4, capsize=4, markersize=6, zorder=3)
    else:
        x_col, y_col, g_col = _resolve_cat_y_g(df, x, y, group, prefer_x="group", prefer_group=None)
        xlev, glev, agg = _cat_values_summary(df, x_col, y_col, g_col, err=err_type)
        fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.4)) if ax is None else (ax.figure, ax))
        cols = C.get_qualitative_colors(max(len(glev), 1), palette)
        n_g = len(glev)
        for gi, g in enumerate(glev):
            arr = agg[g]
            px = np.arange(len(xlev)) + (gi - (n_g - 1) / 2.0) * (0.28 if n_g > 1 else 0.0)
            col = cols[gi % len(cols)]
            ax.errorbar(px, arr[:, 0], yerr=arr[:, 1], fmt="o", color=col, ecolor=col,
                        elinewidth=1.4, capsize=3.5, markersize=6.5, zorder=4,
                        label=str(g) if g is not None else ("Mean ± " + err_type.upper()))
            ax.plot(px, arr[:, 0], color=col, lw=1.2, alpha=0.75, zorder=3)
            if params.get("jitter", True) and g is not None:
                rng = np.random.default_rng(11 + gi)
                for xi_i, xv in enumerate(xlev):
                    vals = C.to_numeric(df.loc[(df[x_col] == xv) & (df[g_col] == g), y_col]).values
                    ax.scatter(px[xi_i] + rng.uniform(-0.05, 0.05, len(vals)), vals, s=9, color=col, alpha=0.3, zorder=2)
        ax.set_ylabel(f"{y_col} (mean ± {err_type.upper()})")
        if n_g == 1:
            ax.legend(loc="best")
        else:
            ax.legend(title=g_col, loc="best")
        xlev = xlev
        ax.set_xticks(range(len(xlev)))
        ax.set_xticklabels([str(v) for v in xlev])
        ax.set_xlabel(x_col)
        if title:
            ax.set_title(title)
        return fig
    ax.set_xticks(range(len(xlev)))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def scatter_matrix(data=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    """GGally::ggpairs equivalent: diagonal density, lower scatter, upper correlation."""
    df = get_demo("multi_num", data)
    cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])][:int(params.get("max_vars", 5))]
    if len(cols) < 2:
        cols = C.numeric_cols(df)[:5]
    gcol = group or ("group" if "group" in df.columns else None)
    k = len(cols)
    gs, cmap = C.groups_and_colors(df, gcol, palette)
    ensure = C.apply_style()
    fig, axes = plt.subplots(k, k, figsize=figsize or (max(7.5, k * 1.7), max(7.0, k * 1.6)))
    axes = np.atleast_2d(axes)
    for i in range(k):
        for j in range(k):
            a = axes[i, j]
            xi = C.to_numeric(df[cols[j]]).values
            yi = C.to_numeric(df[cols[i]]).values
            if i == j:
                for g, col in (cmap.items() if cmap else [(None, "#3360A7")]):
                    v = xi if g is None else C.to_numeric(df.loc[df[gcol] == g, cols[i]]).values
                    v = v[np.isfinite(v)]
                    if len(v) < 3:
                        continue
                    kde = sps.gaussian_kde(v)
                    grid = np.linspace(v.min(), v.max(), 120)
                    dens = kde(grid)
                    a.fill_between(grid, 0, dens, color=col, alpha=0.35)
                    a.plot(grid, dens, color=col, lw=1.2)
                a.set_yticks([])
            elif i > j:
                for g, col in (cmap.items() if cmap else [(None, "#4C78A8")]):
                    m = np.ones(len(df), bool) if g is None else (df[gcol] == g).values
                    a.scatter(xi[m], yi[m], s=9, color=col, alpha=0.7, edgecolors="none")
            else:
                m_all = np.isfinite(xi) & np.isfinite(yi)
                r = float(np.corrcoef(xi[m_all], yi[m_all])[0, 1]) if m_all.sum() > 2 else 0.0
                a.text(0.5, 0.5, f"{r:.2f}", transform=a.transAxes, ha="center", va="center",
                       fontsize=max(8, 13 - k), fontweight="bold", color="#C0392B" if r > 0.4 else ("#2E6FBB" if r < -0.3 else "#333333"))
                a.set_xlim(0, 1)
                a.set_ylim(0, 1)
                a.set_xticks([])
                a.set_yticks([])
                a.set_facecolor("#F5F5F5")
            if i < k - 1:
                a.set_xticklabels([])
            else:
                a.tick_params(labelsize=6.5)
                if j % 2 == 1:
                    a.tick_params(axis="x", rotation=30)
            if j != 0:
                a.set_yticklabels([])
            if i == k - 1:
                a.set_xlabel(cols[j], fontsize=8, labelpad=4)
            if j == 0 and i != j:
                a.set_ylabel(cols[i], fontsize=8)
    handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=c, markersize=6, label=str(g)) for g, c in cmap.items()]
    if handles:
        fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.0, 1.02), ncol=len(handles), fontsize=8)
    fig.subplots_adjust(wspace=0.08, hspace=0.08)
    if title:
        fig.suptitle(title, fontsize=11, y=1.02)
    return fig


# ===========================================================================
# 6.2 Line series
# ===========================================================================

def _agg_line_df(df, x_col, y_col, group_col=None, agg="mean"):
    df2 = df.copy()
    df2[y_col] = C.to_numeric(df2[y_col])
    df2 = df2.dropna(subset=[x_col, y_col])
    # Convert numeric strings on x to numeric for proper ordering
    x_num = pd.to_numeric(df2[x_col], errors="coerce")
    if x_num.notna().mean() > 0.8:
        df2[x_col] = x_num
        df2 = df2.sort_values(x_col)
    xlev = list(pd.unique(df2[x_col]))
    if group_col:
        glev = C.as_categories(df2[group_col])
        series = {}
        for g in glev:
            s2 = df2[df2[group_col] == g]
            agg_df = s2.groupby(x_col, sort=False)[y_col].agg([agg, "std", "count"]).reindex(xlev)
            series[g] = (np.array(xlev, dtype=float) if np.issubdtype(np.array(xlev).dtype, np.number) else np.arange(len(xlev)), agg_df[agg].values, agg_df["std"].values, agg_df["count"].values)
        return xlev, glev, series
    agg_df = df2.groupby(x_col, sort=False)[y_col].agg([agg, "std", "count"]).reindex(xlev)
    xp = np.array(xlev, dtype=float) if np.issubdtype(np.array(xlev).dtype, np.number) else np.arange(len(xlev))
    return xlev, [None], {None: (xp, agg_df[agg].values, agg_df["std"].values, agg_df["count"].values)}


def line_base(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("time" if not group else "time", data)
    if x is None:
        x = "time" if "time" in df.columns else ("x" if "x" in df.columns else df.columns[0])
    if y is None:
        y = "y" if "y" in df.columns else ("value" if "value" in df.columns else C.numeric_cols(df)[0])
    group = group if (group and group in df.columns) else ("group" if "group" in df.columns and params.get("by_group", True) else None)
    agg = params.get("aggregate", "mean")
    xlev, glev, series = _agg_line_df(df, x, y, group, agg=agg)
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.2)) if ax is None else (ax.figure, ax))
    gs, cmap = C.groups_and_colors(df, group, palette)
    for g in glev:
        xp, yp, sd, cnt = series[g]
        col = cmap.get(g, "#3360A7") if cmap else params.get("color_hex", "#3360A7")
        ax.plot(xp, yp, color=col, lw=params.get("lw", 1.5), ls=params.get("ls", "-"), marker=params.get("marker", None), markersize=3.5,
                label=str(g) if g is not None else None, zorder=3)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if group:
        ax.legend(title=group, loc="best")
    if title:
        ax.set_title(title)
    return fig


def linetype_gallery(data=None, title=None, figsize=None, palette=None, **params):
    fig, ax = plt.subplots(figsize=figsize or (5.5, 3.8))
    lts = [("blank", "blank"), ("solid", "-"), ("dashed", "--"), ("dotted", ":"),
           ("dotdash", "-."), ("longdash", (0, (10, 3))), ("twodash", (0, (6, 2, 2, 2)))]
    for i, (name, ls) in enumerate(lts):
        y = len(lts) - i
        if ls != "blank":
            ax.plot([1, 9], [y, y], color="#222222", lw=2.2, linestyle=ls)
        ax.text(0.6, y, name, ha="right", va="center", fontsize=9, family="monospace")
    ax.set_xlim(-1.5, 9.5)
    ax.set_ylim(0.3, len(lts) + 0.7)
    ax.axis("off")
    ax.set_title(title or "Line types in R / ggplot2", fontsize=10)
    return fig


def line_linetypes(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("time", data)
    x = x or ("time" if "time" in df.columns else df.columns[0])
    y = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    group = group or ("group" if "group" in df.columns else None)
    xlev, glev, series = _agg_line_df(df, x, y, group)
    fig, ax = (plt.subplots(figsize=figsize or (6.0, 4.4)) if ax is None else (ax.figure, ax))
    gs, cmap = C.groups_and_colors(df, group, palette)
    lts = ["-", "--", ":", "-.", (0, (6, 2)), (0, (3, 1, 1, 1))]
    for i, g in enumerate(glev):
        xp, yp, _, _ = series[g]
        col = cmap.get(g, "#3360A7") if cmap else "#3360A7"
        ax.plot(xp, yp, color=col, ls=lts[i % len(lts)], lw=1.8, marker=["o", "s", "^", "D", "v", "p"][i % 6], markersize=4,
                markerfacecolor="white", label=str(g) if g is not None else None)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if group:
        ax.legend(title=group, loc="best")
    if title:
        ax.set_title(title)
    return fig


def line_text(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, variant="point_text", **params):
    df = get_demo("time", data)
    x = x or ("time" if "time" in df.columns else df.columns[0])
    y = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    group = group or ("group" if "group" in df.columns else None)
    xlev, glev, series = _agg_line_df(df, x, y, group)
    fig, ax = (plt.subplots(figsize=figsize or (6.2, 4.4)) if ax is None else (ax.figure, ax))
    gs, cmap = C.groups_and_colors(df, group, palette)
    for i, g in enumerate(glev):
        xp, yp, _, _ = series[g]
        col = cmap.get(g, "#3360A7") if cmap else "#3360A7"
        ax.plot(xp, yp, color=col, lw=1.6, zorder=2)
        if variant == "textpath":
            lbl = params.get("label_text") or (f"{g} trend" if g is not None else y)
            C.text_on_curve(ax, xp, yp, str(lbl), color=col, fontsize=8.5)
            ax.scatter(xp[::3], yp[::3], s=14, color=col, zorder=3)
        else:
            # label every few points cleanly above/below alternating
            step = max(1, len(xp) // 8)
            for k in range(0, len(xp), step):
                off = 1 if (k // step) % 2 == 0 else -1
                ax.annotate(f"{yp[k]:.1f}", (xp[k], yp[k]), xytext=(0, 8 * off), textcoords="offset points",
                            ha="center", fontsize=7, color=col)
            ax.scatter(xp[::step], yp[::step], s=20, color=col, label=str(g) if g is not None else None, zorder=3)
    if group:
        ax.legend(title=group, loc="best")
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def line_smooth(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group", data)
    x = x or ("x" if "x" in df.columns else C.numeric_cols(df)[0])
    y = y or ("y" if "y" in df.columns else C.numeric_cols(df)[1])
    group = group if (group and group in df.columns) else None
    method = params.get("method", "loess")
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.4)) if ax is None else (ax.figure, ax))
    gs, cmap = C.groups_and_colors(df, group, palette)
    subgroups = list(cmap.items()) if group else [(None, "#3360A7")]
    for g, col in subgroups:
        s2 = df if g is None else df[df[group] == g]
        xv, yv = C.to_numeric(s2[x]).values, C.to_numeric(s2[y]).values
        ax.scatter(xv, yv, s=16, color=col, alpha=0.45, edgecolors="none", zorder=2)
        if method in ("lm", "linear"):
            ols = ols_stats(xv, yv, 1)
            xg = np.linspace(np.min(xv), np.max(xv), 120)
            yg = ols["beta"][0] + ols["beta"][1] * xg
        elif method == "spline":
            order = np.argsort(xv)
            xs, ys = xv[order], yv[order]
            # aggregate duplicates for spline
            udf = pd.DataFrame({"x": xs, "y": ys}).groupby("x")["y"].mean()
            k_s = min(3, len(udf) - 1)
            spl = UnivariateSpline(udf.index.values, udf.values, s=len(udf) * float(params.get("smooth_s", 1.5)), k=max(1, k_s))
            xg = np.linspace(udf.index.min(), udf.index.max(), 200)
            yg = spl(xg)
        else:
            xg, yg = loess_predict(xv, yv, span=params.get("span", 0.5), degree=1, n_points=150)
        if len(xg):
            ax.plot(xg, yg, color=col, lw=2.2, label=str(g) if g is not None else f"LOESS (span={params.get('span', 0.5)})" if method != "spline" else "Smooth spline", zorder=3)
    ax.legend(loc="best")
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


def line_ribbon(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("time", data)
    x = x or ("time" if "time" in df.columns else df.columns[0])
    y = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    group = group or ("group" if "group" in df.columns else None)
    xlev, glev, series = _agg_line_df(df, x, y, group)
    fig, ax = (plt.subplots(figsize=figsize or (6.2, 4.4)) if ax is None else (ax.figure, ax))
    gs, cmap = C.groups_and_colors(df, group, palette)
    z_mult = 1.96 if params.get("ci", "se") == "ci" else 1.0
    for g in glev:
        xp, yp, sd, cnt = series[g]
        err = z_mult * sd / np.sqrt(np.maximum(cnt, 1.0))
        col = cmap.get(g, "#3360A7") if cmap else "#3360A7"
        ax.fill_between(xp, yp - err, yp + err, color=col, alpha=0.2, lw=0, zorder=1)
        ax.plot(xp, yp, color=col, lw=1.8, label=str(g) if g is not None else None, zorder=3)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if group:
        ax.legend(title=group, loc="best")
    if title:
        ax.set_title(title)
    return fig


def line_highlight(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    """gghighlight-style: gray context lines with highlighted groups colored and end-labeled."""
    df = get_demo("time", data)
    x = x or ("time" if "time" in df.columns else df.columns[0])
    y = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    group = group or ("group" if "group" in df.columns else df.columns[-1])
    xlev, glev, series = _agg_line_df(df, x, y, group)
    hl = params.get("highlight")
    if hl is None:
        # highlight top half of groups by final/mean value
        mean_vals = {g: np.nanmean(series[g][1]) for g in glev}
        sorted_g = sorted(mean_vals, key=mean_vals.get, reverse=True)
        hl = sorted_g[:max(2, min(3, len(sorted_g)))]
    hl = [h for h in hl if h in glev] if hl else list(glev[:3])
    fig, ax = (plt.subplots(figsize=figsize or (6.4, 4.5)) if ax is None else (ax.figure, ax))
    for g in glev:
        if g not in hl:
            xp, yp, _, _ = series[g]
            ax.plot(xp, yp, color="#D6D8DB", lw=1.0, zorder=1)
    cols = C.get_qualitative_colors(len(hl), palette)
    x_max = max(series[g][0].max() for g in hl if len(series[g][0]))
    x_span = (x_max - min(series[g][0].min() for g in hl)) or 1.0
    end_targets = []
    for i, g in enumerate(hl):
        xp, yp, _, _ = series[g]
        col = cols[i]
        ax.plot(xp, yp, color=col, lw=2.3, zorder=4)
        ax.scatter([xp[-1]], [yp[-1]], color=col, s=26, zorder=5)
        end_targets.append([yp[-1], g, col])
    all_y = np.concatenate([series[g][1][np.isfinite(series[g][1])] for g in hl])
    y_span = (np.nanmax(all_y) - np.nanmin(all_y)) or 1.0
    min_gap = y_span * 0.07
    end_targets.sort(key=lambda z: z[0], reverse=True)
    placed_y = []
    for yy, g, col in end_targets:
        ny = yy
        for py in placed_y:
            if py - ny < min_gap:
                ny = py - min_gap
        placed_y.append(ny)
        ax.text(x_max + x_span * 0.03, ny, str(g), color=col, fontsize=8.5, va="center", fontweight="bold")
        if abs(ny - yy) > min_gap * 0.2:
            ax.plot([x_max + x_span * 0.005, x_max + x_span * 0.025], [yy, ny], color=col, lw=0.6, alpha=0.7)
    ax.set_xlim(right=x_max + x_span * 0.22)
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    if title:
        ax.set_title(title)
    return fig


# ===========================================================================
# 6.3 Bar series
# ===========================================================================

def bar_basic(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    variant = params.get("variant", "auto")  # 'count' for raw categorical column, 'col' for value
    raw_kind = "cat" if (data is None and (variant in ("count", "auto") and (variant == "count" or params.get("count_mode", False)))) else "cat_value"
    if data is None:
        # For 图6.26 基础条形图 use geom_bar count of categories from 'cat' dataset; for labels use cat_value
        df = make_demo_data("cat" if variant == "count" else "cat_value")
        is_count = (variant == "count" or variant == "auto_count")
        if variant == "auto" and data is None:
            # default bar_basic uses summary cat_value for flexible value-based bars unless count_mode
            df = make_demo_data("cat_value")
            is_count = False
    else:
        df = get_demo("cat_value", data)
        is_count = (variant == "count")
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.2)) if ax is None else (ax.figure, ax))
    if is_count:
        x_col = x or ("category" if "category" in df.columns else df.columns[0])
        counts = df[x_col].value_counts(sort=False)
        xlev = C.as_categories(df[x_col])
        counts = counts.reindex(xlev)
        vals = counts.values.astype(float)
        cats = [str(v) for v in xlev]
        ylabel = "Count"
        g_use = group if (group and group in df.columns) else None
        if g_use:
            ax.clear()
            return bar_stacked(df, x=x_col, y=None, group=g_use, palette=palette, ax=ax, title=title, **params)
    else:
        x_col, y_col, g_col = _resolve_cat_y_g(df, x, y, None, prefer_x="category")
        xlev = C.as_categories(df[x_col])
        vals = [C.to_numeric(df.loc[df[x_col] == v, y_col]).mean() for v in xlev]
        vals = np.array(vals, dtype=float)
        cats = [str(v) for v in xlev]
        ylabel = y_col
        g_use = group if (group and group in df.columns) else None
        if g_use:
            return bar_stacked(df, x=x_col, y=y_col, group=g_use, palette=palette, ax=ax, title=title, **params)
    cols = C.get_qualitative_colors(len(cats), palette) if params.get("color_by_category", False) else [C.get_qualitative_colors(1, palette)[0]] * len(cats)
    edge = params.get("edgecolor", "white")
    ax.bar(range(len(cats)), vals, width=params.get("width", 0.7), color=cols, edgecolor=edge, linewidth=0.8, zorder=3)
    if params.get("show_values", variant in ("label", "labels") or True):
        for i, v in enumerate(vals):
            va = "bottom" if v >= 0 else "top"
            off = 0.015 * (np.nanmax(np.abs(vals)) or 1.0) * (1 if v >= 0 else -1)
            txt = f"{v:.1f}" if params.get("label_fmt") is None else params.get("label_fmt").format(v)
            if params.get("percent_labels", False):
                pct = v / (np.sum(np.abs(vals)) + 1e-12) * 100
                txt = f"{v:.0f}\n({pct:.1f}%)"
            ax.text(i, v + off, txt, ha="center", va=va, fontsize=params.get("label_size", 7.5), zorder=4)
    ax.set_xticks(range(len(cats)))
    ax.set_xticklabels(cats, rotation=params.get("rotation", 30 if max(len(c) for c in cats) > 6 else 0),
                       ha="right" if params.get("rotation", 30 if max(len(c) for c in cats) > 6 else 0) else "center")
    ax.set_xlabel(x_col if not is_count else x_col)
    ax.set_ylabel(ylabel)
    lo = min(0, np.nanmin(vals))
    hi = max(0, np.nanmax(vals))
    ax.set_ylim(lo - (hi - lo) * 0.05, hi + (hi - lo) * 0.18)
    if title:
        ax.set_title(title)
    return fig


def bar_grouped(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    if data is None:
        df = make_demo_data("group_value")
        x = x or "group"
        y = y or "y"
        group = group or "subgroup"
        xlev, glev, agg = _cat_values_summary(df, x, y, group, err=params.get("err", "se"))
        fig, ax = (plt.subplots(figsize=figsize or (6.2, 4.3)) if ax is None else (ax.figure, ax))
        cols = C.get_qualitative_colors(len(glev), palette)
        n_g = len(glev)
        w = 0.8 / n_g
        for gi, g in enumerate(glev):
            arr = agg[g]
            px = np.arange(len(xlev)) + (gi - (n_g - 1) / 2.0) * w
            ax.bar(px, arr[:, 0], width=w * 0.92, color=cols[gi], edgecolor="white", lw=0.5, label=str(g), zorder=3)
            ax.errorbar(px, arr[:, 0], yerr=arr[:, 1], fmt="none", ecolor="#333333", elinewidth=1.0, capsize=2.5, zorder=4)
            if params.get("show_values", False):
                for p_x, v in zip(px, arr[:, 0]):
                    ax.text(p_x, v + 0.3, f"{v:.1f}", ha="center", va="bottom", fontsize=6.5)
        ax.set_xticks(range(len(xlev)))
        ax.set_xticklabels([str(v) for v in xlev])
        ax.set_xlabel(x)
        ax.set_ylabel(f"{y} (mean ± {params.get('err', 'SE').upper()})")
        ax.legend(title=group)
        if title:
            ax.set_title(title)
        return fig
    df = get_demo("cat_value", data)
    # Expect summary data with two group columns (category + group) or wide numeric columns
    x_col, y_col, g_col = _resolve_cat_y_g(df, x, y, group, prefer_x=None)
    if g_col is None:
        # wide numeric columns: treat each numeric column as a series
        ncols = [c for c in C.numeric_cols(df) if c != y_col][:3]
        if len(ncols) >= 2:
            xlev = C.as_categories(df[x_col])
            fig, ax = (plt.subplots(figsize=figsize or (6.4, 4.3)) if ax is None else (ax.figure, ax))
            cols = C.get_qualitative_colors(len(ncols), palette)
            w = 0.8 / len(ncols)
            for gi, nc in enumerate(ncols):
                vals = C.to_numeric(df[nc]).values
                px = np.arange(len(xlev)) + (gi - (len(ncols) - 1) / 2.0) * w
                ax.bar(px, vals, width=w * 0.92, color=cols[gi], label=str(nc), zorder=3)
            ax.set_xticks(range(len(xlev)))
            ax.set_xticklabels([str(v) for v in xlev], rotation=25, ha="right")
            ax.set_xlabel(x_col)
            ax.set_ylabel(y_col if y else "Value")
            ax.legend()
            if title:
                ax.set_title(title)
            return fig
        group = "group" if "group" in df.columns and x_col != "group" else None
        g_col = group
    if g_col is None:
        # generate 2 synthetic series from value and value2/se to demonstrate grouped bars meaningfully
        df = df.copy()
        v2 = "value2" if "value2" in df.columns else y_col
        m1 = df[[x_col, y_col]].rename(columns={y_col: "value"}); m1["series"] = "Series 1"
        m2 = df[[x_col, v2]].rename(columns={v2: "value"}); m2["series"] = "Series 2"
        df = pd.concat([m1, m2], ignore_index=True)
        x_col, y_col, g_col = x_col, "value", "series"
    xlev, glev, agg = _cat_values_summary(df, x_col, y_col, g_col)
    fig, ax = (plt.subplots(figsize=figsize or (6.4, 4.3)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(glev), palette)
    n_g = len(glev)
    w = 0.8 / n_g
    for gi, g in enumerate(glev):
        arr = agg[g]
        px = np.arange(len(xlev)) + (gi - (n_g - 1) / 2.0) * w
        ax.bar(px, arr[:, 0], width=w * 0.92, color=cols[gi], edgecolor="white", lw=0.5, label=str(g), zorder=3)
        if params.get("show_values", True):
            for p_x, v in zip(px, arr[:, 0]):
                ax.text(p_x, v + np.ptp([0, np.nanmax(arr[:, 0])]) * 0.015, f"{v:.1f}", ha="center", va="bottom", fontsize=6.5)
    ax.set_xticks(range(len(xlev)))
    ax.set_xticklabels([str(v) for v in xlev], rotation=25 if max(len(str(v)) for v in xlev) > 5 else 0, ha="right" if max(len(str(v)) for v in xlev) > 5 else "center")
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.legend(title=g_col, loc="best")
    if title:
        ax.set_title(title)
    return fig


def bar_stacked(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    if data is None:
        df = make_demo_data("alluvial")  # categorical long: compute counts by x & group
        df = df[["Baseline", "Outcome"]].rename(columns={"Baseline": "category", "Outcome": "group"})
        x = x or "category"
        group = group or "group"
        y = None
    else:
        df = get_demo("cat_value", data)
    x_col = x or next((c for c in ["category", "Baseline"] if c in df.columns), df.columns[0])
    g_col = group if (group and group in df.columns) else next((c for c in ["group", "Outcome"] if c in df.columns and c != x_col), None)
    ncols = C.numeric_cols(df)
    y_col = y if (y and y in df.columns) else None
    xlev = C.as_categories(df[x_col])
    glev = C.as_categories(df[g_col]) if g_col else [str(c) for c in ncols[:4]]
    fig, ax = (plt.subplots(figsize=figsize or (6.2, 4.4)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(max(len(glev), 1), palette)
    bottom = np.zeros(len(xlev))
    for gi, g in enumerate(glev):
        vals = []
        for xv in xlev:
            s2 = df[df[x_col] == xv]
            if y_col:
                if g_col:
                    vals.append(float(C.to_numeric(s2.loc[s2[g_col] == g, y_col]).sum()))
                else:
                    # wide numeric columns: sum of column g
                    vals.append(float(C.to_numeric(df.loc[df[x_col] == xv, str(g)]).sum()) if str(g) in df.columns else 0.0)
            else:
                vals.append(float((s2[g_col] == g).sum()))
        vals = np.array(vals, dtype=float)
        ax.bar(range(len(xlev)), vals, bottom=bottom, width=0.68, color=cols[gi], edgecolor="white", linewidth=0.6,
               label=str(g), zorder=3)
        if params.get("show_values", True):
            for xi_i in range(len(xlev)):
                if vals[xi_i] > (np.sum(vals) * 0.0008 if np.sum(vals) > 0 else 0.01) * max(1, len(xlev)):
                    # show label when slice big enough to read
                    tot_col_max = np.max(bottom + vals) if np.max(bottom + vals) > 0 else 1.0
                    if vals[xi_i] / tot_col_max >= params.get("min_label_frac", 0.06):
                        ax.text(xi_i, bottom[xi_i] + vals[xi_i] / 2.0, f"{vals[xi_i]:.0f}" if float(vals[xi_i]).is_integer() else f"{vals[xi_i]:.1f}",
                                ha="center", va="center", fontsize=7, color=C.readable_text_color(cols[gi]), fontweight="bold")
        bottom += vals
    for xi_i, tot in enumerate(bottom):
        ax.text(xi_i, tot * 1.015, f"{tot:.0f}" if float(tot).is_integer() else f"{tot:.1f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax.set_ylim(0, max(bottom.max(), 1.0) * 1.15)
    ax.set_xticks(range(len(xlev)))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col or "Count")
    ax.legend(title=g_col or "Group", bbox_to_anchor=(1.02, 1.0), loc="upper left")
    if title:
        ax.set_title(title)
    return fig


def bar_percent(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    if data is None:
        df = make_demo_data("alluvial")[["Baseline", "Outcome"]].rename(columns={"Baseline": "category", "Outcome": "group"})
        x = x or "category"
        group = group or "group"
        y = None
    else:
        df = get_demo("cat_value", data)
    x_col = x or next((c for c in ["category", "Baseline"] if c in df.columns), df.columns[0])
    g_col = group if (group and group in df.columns) else next((c for c in ["group", "Outcome"] if c in df.columns and c != x_col), None)
    ncols = C.numeric_cols(df)
    y_col = y if (y and y in df.columns) else None
    xlev = C.as_categories(df[x_col])
    glev = C.as_categories(df[g_col]) if g_col else [str(c) for c in ncols[:4]]
    mat = np.zeros((len(xlev), len(glev)))
    for i, xv in enumerate(xlev):
        s2 = df[df[x_col] == xv]
        for j, g in enumerate(glev):
            if y_col:
                mat[i, j] = C.to_numeric(s2.loc[s2[g_col] == g, y_col]).sum() if g_col else 0.0
            else:
                mat[i, j] = (s2[g_col] == g).sum()
    if not y_col and g_col is None:
        # wide columns
        for i, xv in enumerate(xlev):
            row_idx = df.index[df[x_col] == xv][0]
            for j, g in enumerate(glev):
                mat[i, j] = float(df.loc[row_idx, g])
    totals = mat.sum(axis=1, keepdims=True) + 1e-12
    pct = mat / totals * 100.0
    fig, ax = (plt.subplots(figsize=figsize or (6.2, 4.4)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(glev), palette)
    bottom = np.zeros(len(xlev))
    for j, g in enumerate(glev):
        ax.bar(range(len(xlev)), pct[:, j], bottom=bottom, width=0.68, color=cols[j], edgecolor="white", lw=0.6, label=str(g), zorder=3)
        for i in range(len(xlev)):
            if pct[i, j] >= params.get("min_label_pct", 6.0):
                ax.text(i, bottom[i] + pct[i, j] / 2.0, f"{pct[i, j]:.1f}%", ha="center", va="center",
                        fontsize=7.5, color=C.readable_text_color(cols[j]), fontweight="bold")
        bottom += pct[:, j]
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xticks(range(len(xlev)))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel("Percentage")
    ax.legend(title=g_col or "Group", bbox_to_anchor=(1.02, 1.0), loc="upper left")
    if title:
        ax.set_title(title)
    return fig


def bar_facet(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    """Faceted bar charts (facet_wrap) with top strips."""
    df = get_demo("group_value", data)
    x_col = x or ("subgroup" if "subgroup" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    facet_col = group or ("group" if "group" in df.columns else df.columns[-1])
    f_levels = C.as_categories(df[facet_col])
    n = len(f_levels)
    ncol = int(params.get("ncol", min(2, n)))
    nrow = int(math.ceil(n / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=figsize or (max(7.0, ncol * 3.2), max(4.2, nrow * 2.9)), squeeze=False)
    axes_flat = axes.ravel()
    cats_x = C.as_categories(df[x_col])
    cols = C.get_qualitative_colors(max(len(cats_x), 1), palette)
    ymax_global = C.to_numeric(df[y_col]).max() * 1.2
    for i, f in enumerate(f_levels):
        a = axes_flat[i]
        s2 = df[df[facet_col] == f]
        vals = [C.to_numeric(s2.loc[s2[x_col] == c, y_col]).mean() for c in cats_x]
        a.bar(range(len(cats_x)), vals, width=0.65, color=cols, edgecolor="white", zorder=3)
        draw_strip(a, str(f))
        a.set_ylim(0, ymax_global)
        a.set_xticks(range(len(cats_x)))
        a.set_xticklabels([str(c) for c in cats_x], fontsize=7)
        a.set_title("") if False else None
        a.text(0.5, 1.15, "", transform=a.transAxes)
    for j in range(n, nrow * ncol):
        axes_flat[j].axis("off")
    fig.supxlabel(x_col, fontsize=9, y=0.02)
    fig.supylabel(y_col, fontsize=9)
    fig.subplots_adjust(top=0.9, hspace=0.55, wspace=0.3)
    if title:
        fig.suptitle(title, fontsize=11, y=0.99)
    return fig


def bar_pattern(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    """ggpattern-style bars with hatch patterns mapped to groups."""
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    g_col = group or ("subgroup" if "subgroup" in df.columns and x_col != "subgroup" else ("batch" if "batch" in df.columns else None))
    xlev, glev, agg = _cat_values_summary(df, x_col, y_col, g_col)
    patterns = ["/", "\\\\", "xx", "..", "++", "oo", "--", "**"]
    fig, ax = (plt.subplots(figsize=figsize or (6.2, 4.4)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(max(len(glev), 1), palette)
    n_g = len(glev)
    w = 0.8 / n_g
    handles = []
    for gi, g in enumerate(glev):
        arr = agg[g]
        px = np.arange(len(xlev)) + (gi - (n_g - 1) / 2.0) * w
        ax.bar(px, arr[:, 0], width=w * 0.9, color=cols[gi], edgecolor="black", lw=0.6,
               hatch=patterns[gi % len(patterns)], zorder=3)
        handles.append(Rectangle((0, 0), 1, 1, facecolor=cols[gi], edgecolor="black", hatch=patterns[gi % len(patterns)], label=str(g) if g is not None else "Value"))
    ax.legend(handles=handles, title=g_col, loc="best")
    ax.set_xticks(range(len(xlev)))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    if title:
        ax.set_title(title)
    return fig


def bar_broken_axis(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, **params):
    """ggbreak-style truncated y-axis showing bars spanning an explicit break range.

    If user supplies break_range=(lo, hi), uses that; else finds largest gap in bar heights or
    splits top ~20% above bottom 50%.
    """
    df = get_demo("cat_value", data) if data is not None else make_demo_data("cat_value")
    # make dramatic outlier value if default so broken axis visually compelling
    if data is None:
        df.loc[df.index[3], "y"] = 88.0
        df.loc[df.index[7], "y"] = 74.0
    x_col, y_col, _ = _resolve_cat_y_g(df, x, y, None, prefer_x="category")
    cats = [str(v) for v in C.as_categories(df[x_col])]
    vals = np.array([C.to_numeric(df.loc[df[x_col] == c, y_col]).mean() for c in C.as_categories(df[x_col])])
    if params.get("break_range"):
        blo, bhi = params["break_range"]
    else:
        s_vals = np.sort(vals)
        gaps = np.diff(s_vals)
        gi = int(np.argmax(gaps))
        if gaps[gi] > 0.2 * np.ptp(vals):
            blo = s_vals[gi] + gaps[gi] * 0.15
            bhi = s_vals[gi + 1] - gaps[gi] * 0.15
        else:
            blo = np.percentile(vals, 45)
            bhi = np.percentile(vals, 80)
    fig = plt.figure(figsize=figsize or (6.4, 4.8))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 2.1], hspace=0.07, left=0.11, right=0.97, top=0.92, bottom=0.18)
    ax_top = fig.add_subplot(gs[0])
    ax_bot = fig.add_subplot(gs[1], sharex=ax_top)
    col = C.get_qualitative_colors(1, palette)[0]
    xpos = np.arange(len(cats))
    ax_top.bar(xpos, vals, width=0.62, color=col, edgecolor="white", zorder=3)
    ax_bot.bar(xpos, vals, width=0.62, color=col, edgecolor="white", zorder=3)
    ymax = max(vals.max() * 1.12, bhi + 1)
    ymin = min(0, vals.min())
    ax_top.set_ylim(bhi, ymax)
    ax_bot.set_ylim(ymin, blo)
    # spines & diagonal break marks (//)
    ax_top.spines["bottom"].set_visible(False)
    ax_bot.spines["top"].set_visible(False)
    ax_top.tick_params(bottom=False, labelbottom=False)
    d = 0.012
    kwargs = dict(transform=ax_top.transAxes, color="black", clip_on=False, lw=1.0)
    ax_top.plot((-d, d), (-d * 2.4, d * 2.4), **kwargs)
    ax_top.plot((1 - d, 1 + d), (-d * 2.4, d * 2.4), **kwargs)
    kwargs.update(transform=ax_bot.transAxes)
    ax_bot.plot((-d, d), (1 - d * 1.1, 1 + d * 1.1), **kwargs)
    ax_bot.plot((1 - d, 1 + d), (1 - d * 1.1, 1 + d * 1.1), **kwargs)
    ax_bot.set_xticks(xpos)
    ax_bot.set_xticklabels(cats, rotation=25, ha="right")
    ax_bot.set_xlabel(x_col)
    fig.text(0.015, 0.52, y_col, rotation=90, va="center", fontsize=9)
    ax_top.set_title(title or f"Broken y-axis ({y_col})", fontsize=9.5, loc="left")
    return fig


# ===========================================================================
# 6.4 Boxplots & violin
# ===========================================================================

def _box_colors(len_g, palette, default_col="#A6CEE3"):
    if palette is not None or len_g > 1:
        return C.get_qualitative_colors(max(1, len_g), palette or "Set2" if len_g > 1 else palette)
    return [default_col]


def box_basic(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, variant="color", **params):
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y if (y and y in df.columns) else ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    data_list = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]
    fig, ax = (plt.subplots(figsize=figsize or (5.6, 4.4)) if ax is None else (ax.figure, ax))
    col_map_single = variant == "plain"
    cols = _box_colors(len(xlev), palette if (not col_map_single and palette) else (None if col_map_single else "Set2"))
    bp = ax.boxplot(data_list, positions=np.arange(1, len(xlev) + 1), widths=0.55, patch_artist=True,
                    showfliers=params.get("showfliers", variant != "outlier_hidden"),
                    notch=False, zorder=3,
                    boxprops=dict(linewidth=0.9, edgecolor="black"),
                    medianprops=dict(linewidth=1.4, color="#B2182B" if variant == "mean_med_color" else "black"),
                    whiskerprops=dict(linewidth=0.9, color="black"),
                    capprops=dict(linewidth=0.9, color="black"),
                    flierprops=dict(marker="o", markersize=3, markerfacecolor="#666666", markeredgecolor="none", alpha=0.6))
    for patch, col in zip(bp["boxes"], cols):
        patch.set_facecolor(col)
        patch.set_alpha(0.85)
    ax.set_xticks(np.arange(1, len(xlev) + 1))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    if title:
        ax.set_title(title)
    return fig


def box_notch(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    data_list = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]
    fig, ax = (plt.subplots(figsize=figsize or (5.6, 4.4)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(xlev), palette)
    bp = ax.boxplot(data_list, positions=np.arange(1, len(xlev) + 1), widths=0.55, notch=True, patch_artist=True, zorder=3,
                    boxprops=dict(linewidth=0.9), medianprops=dict(linewidth=1.4, color="black"),
                    whiskerprops=dict(linewidth=0.9), capprops=dict(linewidth=0.9))
    for patch, col in zip(bp["boxes"], cols):
        patch.set_facecolor(col)
        patch.set_alpha(0.8)
    ax.set_xticks(np.arange(1, len(xlev) + 1))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    if title:
        ax.set_title(title)
    return fig


def box_grouped(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("group_value", data)
    # x = main category, group = dodge factor
    if x is None:
        x = "group" if "group" in df.columns else df.columns[0]
    dodge = group if (group and group in df.columns and group != x) else next(
        (c for c in ["subgroup", "batch", "group"] if c in df.columns and c != x), None)
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x])
    glev = C.as_categories(df[dodge]) if dodge else [None]
    fig, ax = (plt.subplots(figsize=figsize or (6.4, 4.4)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(glev), palette)
    n_g = len(glev)
    width = 0.72 / n_g
    for gi, g in enumerate(glev):
        data_list = []
        pos = []
        for xi, xv in enumerate(xlev):
            if g is None:
                vals = C.to_numeric(df.loc[df[x] == xv, y_col]).dropna().values
            else:
                vals = C.to_numeric(df.loc[(df[x] == xv) & (df[dodge] == g), y_col]).dropna().values
            data_list.append(vals)
            pos.append(xi + 1 + (gi - (n_g - 1) / 2.0) * width)
        bp = ax.boxplot(data_list, positions=pos, widths=width * 0.92, patch_artist=True, showfliers=params.get("showfliers", False),
                        boxprops=dict(linewidth=0.8), medianprops=dict(linewidth=1.2, color="black"),
                        whiskerprops=dict(linewidth=0.8), capprops=dict(linewidth=0.8), zorder=3)
        for p in bp["boxes"]:
            p.set_facecolor(cols[gi])
            p.set_alpha(0.88)
    handles = [Rectangle((0, 0), 1, 1, facecolor=cols[i], edgecolor="black", lw=0.6, alpha=0.88, label=str(g)) for i, g in enumerate(glev)]
    if dodge:
        ax.legend(handles=handles, title=dodge, loc="best")
    ax.set_xticks(np.arange(1, len(xlev) + 1))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x)
    ax.set_ylabel(y_col)
    if title:
        ax.set_title(title)
    return fig


def box_polar(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, **params):
    """coord_polar() boxplot equivalent: boxplots as quartile polygons on polar axes."""
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    n = len(xlev)
    vals_all = C.to_numeric(df[y_col]).values
    base = np.nanpercentile(vals_all, 1) - (np.ptp(vals_all) * 0.15)
    fig = plt.figure(figsize=figsize or (5.8, 5.2))
    axp = ax if ax is not None and getattr(ax, "name", "") == "polar" else fig.add_subplot(111, projection="polar")
    cols = C.get_qualitative_colors(n, palette)
    step = 2 * np.pi / n
    half_w = step * 0.36
    for i, lev in enumerate(xlev):
        vals = C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        lo = max(vals.min(), q1 - 1.5 * iqr)
        hi = min(vals.max(), q3 + 1.5 * iqr)
        th0 = i * step
        r0 = np.maximum([q1, med, q3] - base, 0.1)
        ths = np.linspace(th0 - half_w, th0 + half_w, 30)
        # filled box between q1 and q3 over theta arc
        th_poly = np.concatenate([ths, ths[::-1]])
        r_poly = np.concatenate([np.full_like(ths, q1 - base), np.full_like(ths, q3 - base)])
        axp.fill(th_poly, r_poly, color=cols[i], alpha=0.75, edgecolor="black", lw=0.8, zorder=3)
        axp.plot(ths, np.full_like(ths, med - base), color="black", lw=1.5, zorder=4)
        # whiskers
        axp.plot([th0, th0], [lo - base, q1 - base], color="black", lw=0.9, zorder=3)
        axp.plot([th0, th0], [q3 - base, hi - base], color="black", lw=0.9, zorder=3)
        axp.plot(np.linspace(th0 - half_w * 0.5, th0 + half_w * 0.5, 10), np.full(10, lo - base), color="black", lw=0.9)
        axp.plot(np.linspace(th0 - half_w * 0.5, th0 + half_w * 0.5, 10), np.full(10, hi - base), color="black", lw=0.9)
    axp.set_xticks(np.arange(n) * step)
    axp.set_xticklabels([str(v) for v in xlev])
    axp.set_ylim(0, np.ptp(vals_all) * 1.25)
    axp.set_yticklabels([])  # inner baseline shifted; radial axis labeled in caption
    axp.grid(color="#CCCCCC", lw=0.5)
    if title:
        axp.set_title(title, pad=14)
    return fig


def box_mean(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.4)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(xlev), palette)
    data_list = []
    means = []
    for i, lev in enumerate(xlev):
        vals = C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values
        data_list.append(vals)
        means.append(np.mean(vals) if len(vals) else np.nan)
    bp = ax.boxplot(data_list, positions=np.arange(1, len(xlev) + 1), widths=0.52, patch_artist=True, zorder=3,
                    boxprops=dict(linewidth=0.9), medianprops=dict(linewidth=1.3, color="#222222"),
                    whiskerprops=dict(linewidth=0.9), capprops=dict(linewidth=0.9))
    for p, col in zip(bp["boxes"], cols):
        p.set_facecolor(col)
        p.set_alpha(0.72)
    ax.plot(np.arange(1, len(xlev) + 1), means, color="#D55E00", lw=1.1, ls="--", alpha=0.8, zorder=4)
    ax.scatter(np.arange(1, len(xlev) + 1), means, marker="D", s=42, color="#D55E00", edgecolor="black", linewidth=0.6, zorder=5, label="Mean")
    for i, m in enumerate(means):
        ax.annotate(f"{m:.1f}", (i + 1, m), xytext=(7, 4), textcoords="offset points", fontsize=7.5, color="#B44400", fontweight="bold")
    ax.legend(loc="best")
    ax.set_xticks(np.arange(1, len(xlev) + 1))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    if title:
        ax.set_title(title)
    return fig


def violin_basic(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    data_list = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.4)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(xlev), palette)
    vp = ax.violinplot(data_list, positions=np.arange(1, len(xlev) + 1), widths=0.78, showmeans=False, showmedians=False, showextrema=False)
    for body, col in zip(vp["bodies"], cols):
        body.set_facecolor(col)
        body.set_edgecolor("black")
        body.set_linewidth(0.8)
        body.set_alpha(0.55)
    # inner boxplot (ggplot geom_boxplot width=0.12)
    bp = ax.boxplot(data_list, positions=np.arange(1, len(xlev) + 1), widths=0.11, patch_artist=True, showfliers=False, zorder=4,
                    boxprops=dict(facecolor="white", edgecolor="black", lw=0.8),
                    medianprops=dict(color="black", lw=1.6),
                    whiskerprops=dict(color="black", lw=0.8), capprops=dict(color="black", lw=0.8))
    if params.get("jitter", True):
        rng = np.random.default_rng(7)
        for i, vals in enumerate(data_list):
            ax.scatter(np.full(len(vals), i + 1) + rng.uniform(-0.12, 0.12, len(vals)), vals,
                       s=8, color=cols[i], alpha=0.5, edgecolors="none", zorder=5)
    ax.set_xticks(np.arange(1, len(xlev) + 1))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    if title:
        ax.set_title(title)
    return fig


def histogram_plot(data=None, x=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("xy_group" if group else "group_value", data)
    if x is None:
        x = "y" if ("y" in df.columns and params.get("y_dist", True)) else (C.numeric_cols(df)[0] if C.numeric_cols(df) else df.columns[0])
        if group and x == group:
            x = next(c for c in C.numeric_cols(df) if c != group)
    elif x not in df.columns:
        x = C.numeric_cols(df)[0]
    x = x if x in C.numeric_cols(df) else C.numeric_cols(df)[0]
    group = group or (None)
    vals_all = C.to_numeric(df[x]).values
    vals_all = vals_all[np.isfinite(vals_all)]
    bins = int(params.get("bins", 24))
    stat = params.get("stat", "density" if params.get("density", False) else "count")
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.2)) if ax is None else (ax.figure, ax))
    if group and group in df.columns:
        gs, cmap = C.groups_and_colors(df, group, palette)
        for g, col in cmap.items():
            v = C.to_numeric(df.loc[df[group] == g, x]).dropna().values
            ax.hist(v, bins=bins, density=(stat == "density"), alpha=0.45, color=col, label=str(g), edgecolor="white", lw=0.5)
            if stat == "density":
                kde = sps.gaussian_kde(v)
                gx = np.linspace(vals_all.min(), vals_all.max(), 200)
                ax.plot(gx, kde(gx), color=col, lw=1.6)
        ax.legend(title=group)
    else:
        col = C.get_qualitative_colors(1, palette)[0]
        ax.hist(vals_all, bins=bins, density=(stat == "density"), color=col, alpha=0.85, edgecolor="white", lw=0.6)
        if stat == "density":
            kde = sps.gaussian_kde(vals_all)
            gx = np.linspace(vals_all.min(), vals_all.max(), 200)
            ax.plot(gx, kde(gx), color="#C0392B", lw=1.8, label="Density curve")
            ax.legend()
    ax.set_xlabel(x)
    ax.set_ylabel("Density" if stat == "density" else "Count")
    if title:
        ax.set_title(title)
    return fig


def density_plot(data=None, x=None, y=None, group=None, palette=None, ax=None, title=None, figsize=None, **params):
    # If wide numeric columns and no group: melt multiple numeric columns as groups
    df = get_demo("group_value", data) if (data is None or (isinstance(data, pd.DataFrame) and "group" in data.columns)) else C.load_table(data)
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.2)) if ax is None else (ax.figure, ax))
    if group and group in df.columns:
        col_vals = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
        gs, cmap = C.groups_and_colors(df, group, palette)
        for g, col in cmap.items():
            v = C.to_numeric(df.loc[df[group] == g, col_vals]).dropna().values
            if len(v) < 3:
                continue
            kde = sps.gaussian_kde(v)
            gx = np.linspace(np.min(v) - 0.5 * np.std(v), np.max(v) + 0.5 * np.std(v), 250)
            dens = kde(gx)
            ax.fill_between(gx, 0, dens, color=col, alpha=0.32)
            ax.plot(gx, dens, color=col, lw=1.6, label=str(g))
        ax.legend(title=group)
        ax.set_xlabel(col_vals)
    else:
        ncols = C.numeric_cols(df)
        col_vals = x or ("y" if "y" in ncols else ncols[0])
        if len(ncols) >= 3 and not params.get("single", False):
            cols = C.get_qualitative_colors(min(len(ncols), 5), palette)
            for i, nc in enumerate(ncols[:5]):
                v = C.to_numeric(df[nc]).dropna().values
                if len(v) < 3:
                    continue
                kde = sps.gaussian_kde(v)
                gx = np.linspace(v.min() - 0.4 * v.std(), v.max() + 0.4 * v.std(), 250)
                d = kde(gx)
                ax.fill_between(gx, 0, d, color=cols[i], alpha=0.3)
                ax.plot(gx, d, color=cols[i], lw=1.5, label=str(nc))
            ax.legend(loc="best")
        else:
            v = C.to_numeric(df[col_vals]).dropna().values
            kde = sps.gaussian_kde(v)
            gx = np.linspace(v.min() - 0.5 * v.std(), v.max() + 0.5 * v.std(), 250)
            d = kde(gx)
            col = C.get_qualitative_colors(1, palette)[0]
            ax.fill_between(gx, 0, d, color=col, alpha=0.35)
            ax.plot(gx, d, color=col, lw=1.8)
        ax.set_xlabel(col_vals)
    ax.set_ylabel("Density")
    ax.set_ylim(bottom=0)
    if title:
        ax.set_title(title)
    return fig


# ===========================================================================
# 6.5 Pie / donut / 3D pie series
# ===========================================================================

def _pie_data(df, category=None, value=None):
    cats = category or ("category" if "category" in df.columns else df.columns[0])
    non_num = [c for c in df.columns if c not in C.numeric_cols(df)]
    if category is None and non_num:
        cats = non_num[0]
    if value and value in df.columns:
        vcol = value
    else:
        vcol = "value" if "value" in df.columns else ("y" if "y" in df.columns else (C.numeric_cols(df)[0] if C.numeric_cols(df) else None))
    if vcol is None:
        vc = df[cats].value_counts(sort=False)
        return [str(k) for k in C.as_categories(df[cats])], np.array([vc[k] for k in C.as_categories(df[cats])], dtype=float)
    sub = df[[cats, vcol]].dropna()
    sub[vcol] = C.to_numeric(sub[vcol])
    order = C.as_categories(sub[cats])
    vals = np.array([float(sub.loc[sub[cats] == k, vcol].sum()) for k in order], dtype=float)
    vals = np.clip(vals, 0, None)
    if vals.sum() <= 0:
        vals = np.ones_like(vals)
    return [str(k) for k in order], vals


def pie_basic(data=None, category=None, value=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("waffle" if data is None else "cat_value", data)
    if data is None:
        df = pd.DataFrame({"category": ["Naive T", "Memory T", "B cells", "NK cells", "Monocytes", "DC"],
                           "value": [32, 24, 17, 12, 10, 5]})
    cats, vals = _pie_data(df, category, value)
    cols = C.get_qualitative_colors(len(cats), palette or "Set2")
    fig, ax = (plt.subplots(figsize=figsize or (5.4, 4.6)) if ax is None else (ax.figure, ax))
    wedges, texts, autotexts = ax.pie(
        vals, labels=cats if params.get("direct_labels", False) else None, autopct="%1.1f%%",
        startangle=params.get("startangle", 90), counterclock=False, colors=cols,
        pctdistance=0.72, textprops=dict(fontsize=8, color="#222222"),
        wedgeprops=dict(edgecolor="white", linewidth=1.2),
    )
    for at in autotexts:
        at.set_fontsize(7.5)
    if not params.get("direct_labels", False):
        ax.legend(wedges, cats, title=category or "Category", loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False)
    ax.set_aspect("equal")
    if title:
        ax.set_title(title, pad=12)
    return fig


def pie_exploded(data=None, category=None, value=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = get_demo("cat_value", data) if data is not None else pd.DataFrame({"category": ["G1", "G2", "G3", "G4", "G5"], "value": [34, 26, 19, 13, 8]})
    if data is None:
        df = pd.DataFrame({"category": ["CD4 T", "CD8 T", "B cell", "NK cell", "Mono"], "value": [34, 26, 19, 13, 8]})
    cats, vals = _pie_data(df, category, value)
    cols = C.get_qualitative_colors(len(cats), palette or "Paired")
    explode = [params.get("explode_offset", 0.1) if i == int(np.argmax(vals)) else 0.0 for i in range(len(vals))]
    if params.get("explode_all", False):
        explode = [0.06] * len(vals)
    fig, ax = (plt.subplots(figsize=figsize or (5.6, 4.6)) if ax is None else (ax.figure, ax))
    wedges, texts, autotexts = ax.pie(vals, explode=explode, labels=cats, autopct="%1.1f%%",
                                      startangle=95, colors=cols, pctdistance=0.72,
                                      wedgeprops=dict(edgecolor="white", lw=1.0), textprops=dict(fontsize=8))
    for at in autotexts:
        at.set_fontsize(7.2)
    ax.set_aspect("equal")
    if title:
        ax.set_title(title, pad=12)
    return fig


def pie_donut(data=None, category=None, value=None, palette=None, ax=None, title=None, figsize=None, **params):
    df = data is not None and get_demo("cat_value", data) or pd.DataFrame(
        {"category": ["Tumor", "T cell", "Myeloid", "B cell", "Stroma"], "value": [36, 28, 18, 10, 8]})
    if data is None:
        df = pd.DataFrame({"category": ["Tumor", "T cell", "Myeloid", "B cell", "Stroma"], "value": [36, 28, 18, 10, 8]})
    cats, vals = _pie_data(df, category, value)
    cols = C.get_qualitative_colors(len(cats), palette)
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.8)) if ax is None else (ax.figure, ax))
    wedges, _, autotexts = ax.pie(vals, startangle=90, counterclock=False, colors=cols,
                                  autopct=lambda p: f"{p:.1f}%" if p >= 5 else "",
                                  pctdistance=0.79, wedgeprops=dict(width=0.38, edgecolor="white", lw=1.4))
    for at in autotexts:
        at.set_fontsize(8)
        at.set_color("white")
        at.set_fontweight("bold")
    # dark outer text labels with leader lines outside donut
    for w, cat, v in zip(wedges, cats, vals):
        ang = math.radians((w.theta1 + w.theta2) / 2.0)
        x, y = math.cos(ang), math.sin(ang)
        ha = "left" if x >= 0 else "right"
        ax.text(1.14 * x, 1.14 * y, cat, ha=ha, va="center", fontsize=8, fontweight="bold")
    center_txt = params.get("center_text", f"n = {int(vals.sum())}")
    ax.text(0, 0, center_txt, ha="center", va="center", fontsize=11, fontweight="bold", color="#333333")
    ax.set_aspect("equal")
    ax.set_xlim(-1.42, 1.42)
    ax.set_ylim(-1.22, 1.22)
    if title:
        ax.set_title(title, pad=8)
    return fig


def pie_3d(data=None, category=None, value=None, palette=None, ax=None, title=None, figsize=None, **params):
    """plotrix::pie3D-style 3D pie: smooth shaded side ribbon + crisp top faces (vector-clean)."""
    if data is None:
        df = pd.DataFrame({"category": ["Normal", "Stage I", "Stage II", "Stage III", "Stage IV"], "value": [28, 18, 24, 20, 10]})
    else:
        df = get_demo("cat_value", data)
    cats, vals = _pie_data(df, category, value)
    cols = C.get_qualitative_colors(len(cats), palette or "Set1")
    fig, ax = (plt.subplots(figsize=figsize or (6.4, 5.2)) if ax is None else (ax.figure, ax))
    ax.axis("off")
    ax.set_aspect("equal")
    total = vals.sum()
    frac = vals / total
    depth = params.get("depth", 0.26)
    ry = params.get("ellipticity", 0.66)
    start = np.deg2rad(params.get("startangle", 95))
    slices = []
    cur = start
    for i, f in enumerate(frac):
        span = f * 2 * np.pi
        slices.append((i, cur, cur + span))
        cur += span
    slices_sorted = sorted(slices, key=lambda s: -math.sin((s[1] + s[2]) / 2.0))
    for idx, t1, t2 in slices_sorted:
        base_rgb = C.hex_to_rgb(cols[idx])
        side_dark = C.rgb_to_hex(base_rgb * 0.68)
        n = max(24, int(abs(t2 - t1) * 60))
        ts = np.linspace(t1, t2, n)
        top_arc = np.column_stack([np.cos(ts), ry * np.sin(ts)])
        bot_arc = np.column_stack([np.cos(ts), ry * np.sin(ts) - depth])
        wall_poly = np.vstack([top_arc, bot_arc[::-1]])
        ax.add_patch(Polygon(wall_poly, closed=True, facecolor=side_dark, edgecolor=side_dark, lw=0.6, zorder=2))
        ax.plot(bot_arc[:, 0], bot_arc[:, 1], color=C.rgb_to_hex(base_rgb * 0.52), lw=0.8, zorder=3)
        for t_edge in [t1, t2]:
            ex, ey = math.cos(t_edge), ry * math.sin(t_edge)
            quad = np.array([[0, 0], [ex, ey], [ex, ey - depth], [0, -depth]])
            ax.add_patch(Polygon(quad, closed=True, facecolor=C.rgb_to_hex(base_rgb * 0.74), edgecolor="#555555", lw=0.4, zorder=2))
        top_poly = np.vstack([[[0, 0]], top_arc])
        ax.add_patch(Polygon(top_poly, closed=True, facecolor=cols[idx], edgecolor="white", lw=1.1, zorder=4))
    label_items = []
    for idx, t1, t2 in slices:
        mid = (t1 + t2) / 2.0
        lx, ly = 1.30 * math.cos(mid), 1.30 * ry * math.sin(mid)
        ha = "left" if lx >= 0 else "right"
        dx = 0.07 if lx >= 0 else -0.07
        label_items.append([ly, lx + dx, f"{cats[idx]}  ({frac[idx]*100:.1f}%)", ha, math.cos(mid), math.sin(mid)])
    for side_sign in (1, -1):
        group = [it for it in label_items if (it[1] >= 0) == (side_sign > 0)]
        group.sort(key=lambda it: it[0], reverse=True)
        min_sep = 0.23
        ys_adj = []
        last_y = 999.0
        for it in group:
            yy = min(it[0], last_y - min_sep)
            ys_adj.append(yy)
            last_y = yy
        for it, yy in zip(group, ys_adj):
            tx = it[1]
            ty = yy
            cx, cy = it[4], it[5]
            rim_x, rim_y = 1.01 * cx, 1.01 * ry * cy
            ax.plot([rim_x, tx - (0.04 if it[3] == "left" else -0.04)], [rim_y - depth * 0.2, ty], color="#888888", lw=0.6, zorder=5)
            ax.text(tx, ty, it[2], ha=it[3], va="center", fontsize=8.5, fontweight="bold", color="#222222", zorder=6)
    ax.set_xlim(-2.05, 2.05)
    ax.set_ylim(-ry - depth - 0.35, ry + 0.40)
    if title:
        ax.set_title(title, pad=10, fontsize=10.5)
    return fig


# ===========================================================================
# Chapter 4: Grammar of Graphics figures
# ===========================================================================

def geom_gallery(data=None, palette=None, title=None, figsize=None, **params):
    """图4.2 几何对象: panel overview of common ggplot2 geoms."""
    C.apply_style(theme="ggplot")
    try:
        fig, axes = plt.subplots(2, 4, figsize=figsize or (11.5, 6.0))
        titles = ["geom_point()", "geom_line()", "geom_smooth()", "geom_bar(stat='count')",
                  "geom_area()", "geom_boxplot()", "geom_violin()", "geom_density()"]
        rng = np.random.default_rng(5)
        x = np.linspace(0, 10, 40)
        for i, ax in enumerate(axes.ravel()):
            col1, col2, col3 = "#F8766D", "#00BA38", "#619CFF"
            if i == 0:
                ax.scatter(x, 2 + 0.5 * x + rng.normal(0, 1.2, 40), c=([col1, col2, col3] * 14)[:len(x)], s=22, alpha=0.85)
            elif i == 1:
                ax.plot(x, np.sin(x / 1.5) * 3 + x * 0.5, color="#3360A7", lw=1.8)
            elif i == 2:
                xv = rng.uniform(0, 10, 80)
                yv = np.sin(xv) + rng.normal(0, 0.5, 80)
                ax.scatter(xv, yv, s=12, color="#888888", alpha=0.6)
                xg = np.linspace(0, 10, 100)
                yg = np.sin(xg)
                ax.plot(xg, yg, color=col1, lw=2)
                ax.fill_between(xg, yg - 0.5, yg + 0.5, color=col1, alpha=0.25)
            elif i == 3:
                ax.bar(["A", "B", "C", "D"], [12, 19, 9, 15], color=[col1, col2, col3, "#B276B2"], width=0.7)
            elif i == 4:
                t = np.linspace(0, 10, 60)
                y1 = 3 + np.sin(t) * 1.4 + t * 0.2
                ax.fill_between(t, 0, y1, color=col1, alpha=0.4)
                ax.plot(t, y1, color=col1, lw=1.4)
            elif i == 5:
                bp = ax.boxplot([rng.normal(5 + j, 1.3, 40) for j in range(4)], patch_artist=True)
                for p, c in zip(bp["boxes"], [col1, col2, col3, "#F0C808"]):
                    p.set_facecolor(c); p.set_alpha(0.6)
            elif i == 6:
                vp = ax.violinplot([rng.normal(5 + j, 1.2, 40) for j in range(4)])
                for b, c in zip(vp["bodies"], [col1, col2, col3, "#F0C808"]):
                    b.set_facecolor(c); b.set_alpha(0.7)
            else:
                for j, c in enumerate([col1, col2, col3]):
                    v = rng.normal(4 + j * 2, 1.4, 120)
                    kde = sps.gaussian_kde(v)
                    gx = np.linspace(0, 12, 200)
                    ax.fill_between(gx, 0, kde(gx), color=c, alpha=0.3)
                    ax.plot(gx, kde(gx), color=c, lw=1.4)
            ax.set_title(titles[i], fontsize=9.5)
            ax.tick_params(labelsize=6.5)
        fig.tight_layout()
        return fig
    finally:
        C.apply_style()


def aes_mapping_demo(data=None, palette=None, title=None, figsize=None, variant="point_attrs", **params):
    C.ensure_style()
    if variant in ("multi_geom", "multi_map"):
        fig, ax = plt.subplots(figsize=figsize or (6.4, 4.6))
        df = make_demo_data("time")
        xlev, glev, series = _agg_line_df(df, "time", "y", "group")
        cols = C.get_qualitative_colors(len(glev), palette or "Set1")
        lts = ["-", "--", "-.", ":"]
        mks = ["o", "s", "^", "D"]
        for i, g in enumerate(glev):
            xp, yp, sd, cnt = series[g]
            ax.fill_between(xp, yp - sd / np.sqrt(cnt), yp + sd / np.sqrt(cnt), color=cols[i], alpha=0.14)
            ax.plot(xp, yp, color=cols[i], ls=lts[i], lw=1.8, marker=mks[i], markersize=4, label=f"{g}: shape + linetype + color")
        ax.set_xlabel("Time (x position)")
        ax.set_ylabel("Value (y position)")
        ax.legend(title="Aesthetics: color / linetype / shape", loc="upper left", fontsize=7.5)
        ax.set_title(title or "Multiple aesthetic mappings on point + line geoms", fontsize=10)
        return fig
    # point_attrs: 2x3 panels showing color, shape, size, alpha, fill, linetype mappings
    fig, axes = plt.subplots(2, 3, figsize=figsize or (10.0, 6.2))
    titles = ["color (color)", "shape (shape)", "size (size)", "alpha (alpha)", "fill (fill)", "linetype (linetype)"]
    cols = C.get_qualitative_colors(3, palette or "Set1")
    for i, ax in enumerate(axes.ravel()):
        if i == 0:
            for j, c in enumerate(cols):
                x = np.linspace(0, 5, 20)
                ax.scatter(x, np.sin(x + j) + j * 1.4, color=c, s=22)
        elif i == 1:
            for j, (mk, c) in enumerate(zip(["o", "s", "^"], cols)):
                x = np.linspace(0, 5, 18)
                ax.scatter(x, np.cos(x + j) + j * 1.4, marker=mk, s=36, facecolor="none", edgecolor=c, lw=1.2)
        elif i == 2:
            s = np.linspace(15, 150, 25)
            ax.scatter(np.linspace(0, 10, 25), np.sin(np.linspace(0, 6, 25)) * 2, s=s, color="#3360A7", alpha=0.85)
        elif i == 3:
            al = np.linspace(0.15, 1.0, 20)
            for k, a in enumerate(al):
                ax.scatter([k * 0.5], [0], s=180, color="#E64B35", alpha=a, edgecolor="none")
            ax.set_ylim(-1, 1)
        elif i == 4:
            ax.bar(["A", "B", "C", "D"], [4, 7, 5, 8], color=cols + [cols[0]], edgecolor="black", lw=0.7)
        else:
            for j, ls in enumerate(["-", "--", ":"]):
                x = np.linspace(0, 6, 100)
                ax.plot(x, np.sin(x + j * 0.8), ls=ls, color="#222222", lw=1.8)
        ax.set_title(titles[i], fontsize=9.5)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle(title or "Aesthetic mappings (美学映射)", fontsize=11, y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    return fig


def scale_demo(data=None, palette=None, title=None, figsize=None, variant="scales", **params):
    C.ensure_style()
    if variant == "coord":
        df = make_demo_data("cat_value")
        cats = df["category"].tolist()[:6]
        vals = df["y"].values[:6]
        cols = C.get_qualitative_colors(len(cats), palette or "Set2")
        fig = plt.figure(figsize=figsize or (11.0, 3.8))
        ax1 = fig.add_subplot(131)
        ax1.bar(cats, vals, color=cols, width=0.68)
        ax1.set_title("coord_cartesian() (笛卡尔)", fontsize=9)
        ax1.tick_params(axis="x", rotation=30, labelsize=7)
        ax2 = fig.add_subplot(132)
        ax2.barh(cats, vals, color=cols, height=0.68)
        ax2.set_title("coord_flip() (翻转)", fontsize=9)
        ax2.tick_params(axis="y", labelsize=7)
        ax3 = fig.add_subplot(133, projection="polar")
        th = np.linspace(0, 2 * np.pi, len(cats), endpoint=False)
        ax3.bar(th, vals, width=2 * np.pi / len(cats) * 0.85, color=cols, alpha=0.85)
        ax3.set_xticks(th)
        ax3.set_xticklabels(cats, fontsize=7)
        ax3.set_title("coord_polar() (极坐标)", fontsize=9, pad=12)
        fig.tight_layout()
        return fig
    fig, axes = plt.subplots(2, 2, figsize=figsize or (8.8, 6.8))
    rng = np.random.default_rng(12)
    xv = np.exp(rng.uniform(0, 5, 150))
    yv = np.log(xv) * 2 + rng.normal(0, 1.0, 150) + 2
    ax = axes[0, 0]
    ax.scatter(xv, yv, s=14, color="#3360A7", alpha=0.7)
    ax.set_title("scale_x_continuous() (linear)", fontsize=9)
    ax = axes[0, 1]
    ax.scatter(xv, yv, s=14, color="#E64B35", alpha=0.7)
    ax.set_xscale("log")
    ax.set_title("scale_x_log10() (log10 坐标变换)", fontsize=9)
    ax = axes[1, 0]
    sc = ax.scatter(xv, yv, c=xv, cmap=C.get_colormap("scico_batlow"), s=20, alpha=0.9)
    ax.invert_xaxis()
    fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.03)
    ax.set_title("scale_x_reverse() (反向比例尺) + 连续映射", fontsize=9)
    ax = axes[1, 1]
    cats = ["A", "B", "C", "D"]
    vals = [12, 18, 7, 22]
    cols = C.get_qualitative_colors(4, palette or "Set1")
    ax.bar(cats, vals, color=cols, width=0.6)
    ax.set_yticks([0, 5, 10, 15, 20, 25])
    ax.set_ylim(0, 27)
    ax.set_title("scale_y_continuous(breaks=..., limits=...)", fontsize=9)
    fig.tight_layout()
    if title:
        fig.suptitle(title, fontsize=11)
    return fig


def label_annotation_demo(data=None, palette=None, title=None, figsize=None, variant="inside", **params):
    C.ensure_style()
    df = make_demo_data("xy_group")
    fig, ax = plt.subplots(figsize=figsize or (6.4, 4.8))
    gs, cmap = C.groups_and_colors(df, "group", palette or "Set1")
    for g, c in cmap.items():
        m = (df["group"] == g).values
        ax.scatter(df.loc[m, "x"], df.loc[m, "y"], s=18, color=c, alpha=0.7)
    ax.axhline(y=18, color="#555555", ls="--", lw=0.9)
    ax.axvline(x=8, color="#555555", ls=":", lw=0.9)
    if variant == "inside":
        ax.text(0.03, 0.95, "Inside panel annotation: geom_text()", transform=ax.transAxes, fontsize=9, fontweight="bold", va="top",
                bbox=dict(boxstyle="round,pad=0.3", fc="#FFF9E6", ec="#E2AC48"))
        ax.annotate("Peak response\nannotate('text')", xy=(12.5, 19.5), xytext=(14.2, 22.5),
                    arrowprops=dict(arrowstyle="->", color="#C0392B", lw=1.2), fontsize=8.5, color="#C0392B", fontweight="bold")
        ax.text(0.97, 0.05, r"$R^2 = 0.82,\ P < 0.001$", transform=ax.transAxes, fontsize=9.5, ha="right",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#AAAAAA"))
    elif variant == "math":
        ax.text(0.05, 0.88, r"$y = \alpha + \beta_1 x_1 + \beta_2 x_2^2 + \varepsilon$", transform=ax.transAxes, fontsize=11,
                bbox=dict(boxstyle="round", fc="#F0F7FF", ec="#3360A7"))
        ax.text(0.05, 0.78, r"$\bar{x} \pm s = 9.8 \pm 2.4,\quad \sum_{i=1}^{n} x_i,\quad \chi^2_{0.05}$", transform=ax.transAxes, fontsize=10)
        ax.set_xlabel(r"Gene expression ($\log_2$ fold change)")
        ax.set_ylabel(r"Transcript count ($\times 10^3$)")
    else:  # outside: annotation outside panel via grid/annotation_custom
        ax.text(1.02, 0.82, "External annotation\n(grid.text + grid.segments)", transform=ax.transAxes,
                fontsize=8.5, va="top", color="#7E589E", fontweight="bold", clip_on=False,
                bbox=dict(boxstyle="round,pad=0.4", fc="#F7F0FA", ec="#7E589E"))
        ax.annotate("", xy=(1.0, 0.72), xytext=(1.02, 0.80), xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color="#7E589E", lw=1.6), annotation_clip=False)
        ax.text(0.5, 1.13, "annotation_custom() outside panel (clip = 'off')", transform=ax.transAxes,
                ha="center", fontsize=9, fontweight="bold", color="#C0392B")
        ax.annotate("", xy=(0.35, 1.02), xytext=(0.35, 1.12), xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color="#C0392B", lw=1.2), annotation_clip=False)
        fig.subplots_adjust(right=0.72, top=0.86)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    if title:
        ax.set_title(title)
    return fig


def facet_demo(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, variant="wrap", **params):
    C.ensure_style()
    if data is not None:
        df = get_demo("xy_group", data)
        ncols = C.numeric_cols(df)
        x_col = x or ("x" if "x" in df.columns else ncols[0])
        y_col = y or ("y" if "y" in df.columns else ncols[1])
        cat_cols = [c for c in df.columns if c not in (x_col, y_col) and (not pd.api.types.is_numeric_dtype(df[c]) or df[c].nunique() <= 12)]
        if variant == "grid" and len(cat_cols) >= 2:
            d1 = df.rename(columns={cat_cols[0]: "row_f", cat_cols[1]: "col_f"}).copy()
        else:
            g_use = group if (group and group in df.columns) else (cat_cols[0] if cat_cols else None)
            if g_use is None:
                g_use = "row_f"
                df["row_f"] = np.where(df[x_col] < df[x_col].median(), "Low subset", "High subset")
            d1 = df.rename(columns={g_use: "row_f"}).copy()
            d1["col_f"] = "All"
    else:
        base = make_demo_data("xy_group")
        d1 = base.rename(columns={"group": "row_f"}).copy()
        d1["col_f"] = np.where(d1["x"] < d1["x"].median(), "Low x subset", "High x subset")
    x_col = x if (x and x in d1.columns) else ("x" if "x" in d1.columns else C.numeric_cols(d1)[0])
    y_col = y if (y and y in d1.columns) else ("y" if "y" in d1.columns else C.numeric_cols(d1)[1])
    cols3 = C.get_qualitative_colors(8, palette or "Set1")
    rows_l = C.as_categories(d1["row_f"])

    if variant == "grid":
        cols_l = C.as_categories(d1["col_f"])
        if len(cols_l) <= 1:
            cols_l = ["Low x subset", "High x subset"]
            if "col_f" in d1.columns and set(d1["col_f"]) != set(cols_l):
                d1["col_f"] = np.where(d1[x_col] < d1[x_col].median(), "Low x subset", "High x subset")
        cols_l = C.as_categories(d1["col_f"])
        fig, axes = plt.subplots(len(rows_l), len(cols_l), figsize=figsize or (max(8.2, len(cols_l) * 3.2), max(6.5, len(rows_l) * 2.4)), squeeze=False)
        for r, rl in enumerate(rows_l):
            for c, cl in enumerate(cols_l):
                a = axes[r, c]
                s2 = d1[(d1["row_f"] == rl) & (d1["col_f"] == cl)]
                a.scatter(s2[x_col], s2[y_col], s=16, color=cols3[r % len(cols3)], alpha=0.85)
                if r == 0:
                    draw_strip(a, str(cl), position="top")
                a.text(1.06, 0.5, str(rl), transform=a.transAxes, rotation=-90, va="center", ha="center", fontsize=8,
                       bbox=dict(boxstyle="square,pad=0.35", fc="#E5E5E5", ec="white"), clip_on=False)
                if r < len(rows_l) - 1:
                    a.set_xticklabels([])
                else:
                    a.set_xlabel(x_col, fontsize=8)
                if c > 0:
                    a.set_yticklabels([])
                else:
                    a.set_ylabel(y_col, fontsize=8)
        fig.suptitle(title or "facet_grid() (行列双向分面)", fontsize=11)
        fig.subplots_adjust(hspace=0.18, wspace=0.26, right=0.86, top=0.92)
        return fig

    f_levels = list(rows_l)[:8]
    ncols_sub = min(3, max(2, int(math.ceil(math.sqrt(len(f_levels))))))
    nrows_sub = int(math.ceil(len(f_levels) / ncols_sub))
    fig, axes = plt.subplots(nrows_sub, ncols_sub, figsize=figsize or (max(8.4, ncols_sub * 3.0), max(4.2, nrows_sub * 2.8)), squeeze=False)
    for i in range(nrows_sub * ncols_sub):
        a = axes.ravel()[i]
        if i >= len(f_levels):
            a.axis("off")
            continue
        fl = f_levels[i]
        s2 = d1[d1["row_f"] == fl]
        a.scatter(s2[x_col], s2[y_col], s=16, color=cols3[i % len(cols3)], alpha=0.88, edgecolor="none")
        draw_strip(a, str(fl), position="top")
        a.set_xlabel(x_col if i // ncols_sub == nrows_sub - 1 else "", fontsize=8.5)
        a.set_ylabel(y_col if i % ncols_sub == 0 else "", fontsize=8.5)
        a.tick_params(labelsize=7.5)
    fig.suptitle(title or "facet_wrap() (单因子自动分面)", fontsize=11)
    fig.subplots_adjust(hspace=0.48, wspace=0.26, top=0.90)
    return fig


def legend_demo(data=None, palette=None, title=None, figsize=None, variant="position", **params):
    C.ensure_style()
    df = make_demo_data("xy_group")
    gs, cmap = C.groups_and_colors(df, "group", palette or "Set1")
    # SHAPE_LEGEND_PATCH
    if variant in ("shape_legend", "shape_marker"):
        df = get_demo("xy_group", data)
        gs, cmap = C.groups_and_colors(df, "group", palette)
        fig, ax = plt.subplots(figsize=figsize or (6.8, 4.6))
        markers = ["o", "s", "^", "D", "P", "v", "*", "X"]
        for i_g, g in enumerate(gs):
            sub = df[df["group"] == g]
            ax.scatter(sub["x"], sub["y"], s=44, color=cmap[g], marker=markers[i_g % len(markers)], edgecolor="white", lw=0.5, label=str(g), alpha=0.92)
        ax.set_xlabel("x"); ax.set_ylabel("y")
        ax.legend(title="group (shape)", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=9, title_fontsize=9)
        if title:
            ax.set_title(title, fontsize=10.5)
        return fig

    if variant == "position":
        fig, axes = plt.subplots(2, 2, figsize=figsize or (9.0, 6.8))
        positions = [("right", "right", (1.02, 1.0), "upper left", "Legend on right (默认)"),
                     ("bottom", "bottom", (0.5, -0.18), "upper center", "Legend at bottom (legend.position='bottom')"),
                     ("top", "top", (0.5, 1.18), "lower center", "Legend at top (legend.position='top')"),
                     ("inside", "inside", (0.03, 0.97), "upper left", "Legend inside plot (legend.position.inside)")]
        for i, ax in enumerate(axes.ravel()):
            for g, c in cmap.items():
                m = (df["group"] == g).values
                ax.scatter(df.loc[m, "x"], df.loc[m, "y"], s=14, color=c, label=str(g))
            _, pos_name, bbox, loc, ttl = positions[i]
            if pos_name == "inside":
                leg = ax.legend(title="Group", loc="upper left", bbox_to_anchor=(0.02, 0.98), frameon=True, framealpha=0.85, edgecolor="#CCCCCC")
            else:
                leg = ax.legend(title="Group", loc=loc, bbox_to_anchor=bbox, ncol=4 if pos_name in ("top", "bottom") else 1, frameon=False)
            ax.set_title(ttl, fontsize=8.8)
        fig.subplots_adjust(hspace=0.6, wspace=0.35, right=0.8)
        return fig
    if variant == "custom_attr" or variant == "spacing":
        fig, axes = plt.subplots(1, 2, figsize=figsize or (10.0, 4.4))
        for k, ax in enumerate(axes):
            for g, c in cmap.items():
                m = (df["group"] == g).values
                ax.scatter(df.loc[m, "x"], df.loc[m, "y"], s=14, color=c, alpha=0.85, label=str(g))
            if k == 0:
                leg = ax.legend(title="Group title", title_fontsize=10, fontsize=9, labelspacing=0.25, handlelength=1.0,
                                borderpad=0.3, loc="upper left", frameon=True, facecolor="#F8F9FA", edgecolor="#AAAAAA")
                leg.get_title().set_fontweight("bold")
                ax.set_title("Custom legend.title / spacing / box", fontsize=9.5)
            else:
                leg = ax.legend(title="Group title", title_fontsize=10, fontsize=9, labelspacing=1.2, handletextpad=1.2,
                                borderpad=1.0, ncol=2, columnspacing=1.8, loc="lower right", frameon=True, facecolor="#FFF8F0", edgecolor="#E284A6")
                ax.set_title("Expanded spacing (legend.spacing / margin)", fontsize=9.5)
        fig.tight_layout()
        return fig
    if variant == "multi_legend":
        fig = plt.figure(figsize=figsize or (8.5, 4.8))
        ax = fig.add_axes([0.08, 0.12, 0.56, 0.8])
        markers = ["o", "s", "^", "D"]
        for i, (g, c) in enumerate(cmap.items()):
            m = (df["group"] == g).values
            ax.scatter(df.loc[m, "x"], df.loc[m, "y"], s=18 + 25 * (i % 3), color=c, marker=markers[i % 4], alpha=0.85, label=str(g))
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_title("Independent multi-layer legends (color / shape / size)", fontsize=10)
        # Legend 1: color
        h1 = [Line2D([0], [0], marker="o", color="none", markerfacecolor=c, markersize=8, label=str(g)) for g, c in cmap.items()]
        l1 = fig.legend(handles=h1, title="color", loc="upper left", bbox_to_anchor=(0.68, 0.95), frameon=True, edgecolor="#DDDDDD")
        # Legend 2: shape
        h2 = [Line2D([0], [0], marker=m, color="none", markerfacecolor="#555555", markersize=7, label=f"Shape {i+1}") for i, m in enumerate(markers)]
        l2 = fig.legend(handles=h2, title="shape", loc="upper left", bbox_to_anchor=(0.84, 0.95), frameon=True, edgecolor="#DDDDDD")
        # Legend 3: size
        h3 = [Line2D([0], [0], marker="o", color="none", markerfacecolor="#888888", markersize=s, label=str(lbl)) for s, lbl in [(4, "10"), (8, "50"), (12, "100")]]
        fig.legend(handles=h3, title="size", loc="lower left", bbox_to_anchor=(0.68, 0.12), frameon=True, edgecolor="#DDDDDD")
        return fig
    if variant == "guide_colorbar":
        fig, axes = plt.subplots(1, 2, figsize=figsize or (9.8, 4.2))
        ax = axes[0]
        sc = ax.scatter(df["x"], df["y"], c=df["z"], cmap=C.get_colormap("scico_batlow"), s=24)
        cb = fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.03)
        cb.set_label("Continuous fill (guide_colorbar)", fontsize=8)
        ax.set_title("Continuous legend (guide_colorbar)", fontsize=9)
        ax = axes[1]
        for g, c in cmap.items():
            m = (df["group"] == g).values
            ax.scatter(df.loc[m, "x"], df.loc[m, "y"], s=12, color=c, alpha=0.4, label=str(g))
        handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=c, markersize=10, alpha=1.0, label=str(g)) for g, c in cmap.items()]
        ax.legend(handles=handles, title="override.aes (larger legend keys)", loc="best")
        ax.set_title("Discrete legend with override.aes", fontsize=9)
        fig.tight_layout()
        return fig
    # key_glyph / shape_legend
    fig, axes = plt.subplots(1, 2, figsize=figsize or (9.6, 4.2))
    for k, ax in enumerate(axes):
        for i, (g, c) in enumerate(cmap.items()):
            m = (df["group"] == g).values
            s2 = df[m].groupby("x")["y"].mean()
            if k == 0:
                ax.plot(s2.index, s2.values, color=c, lw=2, marker=["o", "s", "^", "D"][i], markersize=4, label=str(g))
            else:
                ax.plot(s2.index, s2.values, color=c, lw=2.4, ls=["-", "--", "-.", ":"][i], label=str(g))
        if k == 0:
            ax.legend(title="Default key glyph (line + point)", loc="best")
        else:
            handles = [Line2D([0], [0], color=c, lw=2.4, ls=["-", "--", "-.", ":"][i], label=str(g)) for i, (g, c) in enumerate(cmap.items())]
            ax.legend(handles=handles, title="Custom key glyph (line only)", loc="best")
        ax.set_title("Default legend key" if k == 0 else "Modified legend key (override.aes)", fontsize=9)
    fig.tight_layout()
    return fig


def theme_gallery(data=None, palette=None, title=None, figsize=None, **params):
    C.apply_style()
    try:
        df = make_demo_data("xy_group")
        fig, axes = plt.subplots(2, 3, figsize=figsize or (11.5, 6.8))
        themes = ["theme_gray() [ggplot2默认]", "theme_bw()", "theme_classic()", "theme_minimal()", "theme_void()", "theme_linedraw()"]
        cols = C.get_qualitative_colors(4, palette or "Set1")
        for i, (ax, name) in enumerate(zip(axes.ravel(), themes)):
            for j, (g, c) in enumerate(C.groups_and_colors(df, "group", palette or "Set1")[1].items()):
                m = (df["group"] == g).values
                ax.scatter(df.loc[m, "x"], df.loc[m, "y"], s=14, color=c, label=str(g))
            ax.set_title(name, fontsize=9.5)
            ax.set_xlabel("x")
            ax.set_ylabel("y")
            if i == 0:  # gray
                ax.set_facecolor("#EBEBEB")
                ax.grid(True, color="white", lw=0.8)
                for s in ax.spines.values():
                    s.set_visible(False)
            elif i == 1:  # bw
                ax.grid(True, color="#E5E5E5", lw=0.5)
                for s in ax.spines.values():
                    s.set_visible(True); s.set_color("black"); s.set_linewidth(0.9)
            elif i == 2:  # classic
                ax.grid(False)
                ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
            elif i == 3:  # minimal
                ax.grid(True, color="#EEEEEE", lw=0.7)
                for s in ax.spines.values():
                    s.set_visible(False)
            elif i == 4:  # void
                ax.axis("off")
            else:  # linedraw
                ax.grid(True, color="black", lw=0.5)
                for s in ax.spines.values():
                    s.set_visible(True); s.set_color("black"); s.set_linewidth(1.0)
            ax.legend(loc="best", fontsize=6.5, frameon=False)
        fig.tight_layout()
        return fig
    finally:
        C.apply_style()


def theme_elements_anatomy(data=None, palette=None, title=None, figsize=None, **params):
    """图4.16 主题设置项: labeled anatomy of ggplot2 theme() elements."""
    C.apply_style()
    fig = plt.figure(figsize=figsize or (10.5, 7.6))
    ax = fig.add_axes([0.19, 0.20, 0.52, 0.50])
    ax.set_facecolor("#F7F9FC")
    ax.grid(True, color="#D9E2EC", lw=0.8)
    rng = np.random.default_rng(3)
    ax.scatter(rng.normal(5, 1.5, 30), rng.normal(5, 1.4, 30), color="#3360A7", s=24, label="Group A")
    ax.scatter(rng.normal(7, 1.5, 30), rng.normal(7, 1.4, 30), color="#E284A6", s=24, label="Group B")
    rect = Rectangle((0, 1.0), 1.0, 0.08, transform=ax.transAxes, facecolor="#E5E5E5", edgecolor="white", clip_on=False, zorder=5)
    ax.add_patch(rect)
    ax.text(0.5, 1.04, "strip.text", transform=ax.transAxes, ha="center", va="center", fontsize=8, zorder=6)
    ax.set_title("plot.title", fontsize=11, fontweight="bold", color="#1B3A6B", pad=32)
    ax.set_xlabel("axis.title.x", fontsize=10)
    ax.set_ylabel("axis.title.y", fontsize=10)
    ax.tick_params(labelsize=8.5)
    leg = ax.legend(title="legend.title", loc="upper left", bbox_to_anchor=(1.04, 1.0), frameon=True, facecolor="#FAFAFA", edgecolor="#BBBBBB")
    leg.get_title().set_fontsize(8.5)

    anns = [
        ("plot.title (主标题)", (0.44, 0.775), (0.04, 0.865)),
        ("strip.background / strip.text", (0.38, 0.732), (0.36, 0.865)),
        ("panel.background / panel.grid", (0.50, 0.52), (0.78, 0.88)),
        ("legend.title", (0.76, 0.66), (0.79, 0.76)),
        ("legend.key", (0.755, 0.635), (0.79, 0.69)),
        ("legend.text", (0.775, 0.62), (0.79, 0.62)),
        ("legend.background", (0.85, 0.58), (0.79, 0.55)),
        ("axis.title.y", (0.155, 0.46), (0.015, 0.60)),
        ("axis.text.y", (0.172, 0.40), (0.015, 0.48)),
        ("panel.border / spines", (0.19, 0.55), (0.015, 0.70)),
        ("axis.text.x", (0.36, 0.19), (0.10, 0.095)),
        ("axis.title.x", (0.44, 0.155), (0.42, 0.075)),
        ("axis.ticks.x", (0.41, 0.198), (0.66, 0.095)),
    ]
    for txt, xy, xytext in anns:
        ax.annotate(txt, xy=xy, xycoords="figure fraction", xytext=xytext, textcoords="figure fraction",
                    fontsize=8, fontweight="bold", color="#2C3E50",
                    arrowprops=dict(arrowstyle="->", color="#7F8C8D", lw=0.8, connectionstyle="arc3,rad=0.05"),
                    bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#DDDDDD", lw=0.6))
    fig.text(0.5, 0.965, title or "ggplot2 theme() 主题设置项解剖图 (Theme element anatomy)", ha="center", va="center", fontsize=12, fontweight="bold")
    return fig


def theme_override_demo(data=None, palette=None, title=None, figsize=None, **params):
    C.apply_style(theme="ggplot")
    try:
        df = make_demo_data("group_value")
        fig, axes = plt.subplots(1, 2, figsize=figsize or (10.5, 4.8))
        xlev = C.as_categories(df["group"])
        dl = [df.loc[df["group"] == l, "y"].values for l in xlev]
        for k, ax in enumerate(axes):
            bp = ax.boxplot(dl, patch_artist=True)
            cols = ["#C8D6E5", "#FADBD8", "#D5F5E3", "#FCF3CF"] if k == 0 else ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
            for p, c in zip(bp["boxes"], cols):
                p.set_facecolor(c)
            ax.set_xticks(range(1, len(xlev) + 1))
            ax.set_xticklabels(xlev)
            ax.set_xlabel("Treatment group")
            ax.set_ylabel("Expression level")
            if k == 1:
                ax.set_facecolor("#FFFDF7")
                ax.grid(False)
                ax.spines["top"].set_visible(False)
                ax.spines["right"].set_visible(False)
                ax.spines["left"].set_color("#3360A7")
                ax.spines["bottom"].set_color("#3360A7")
                ax.spines["left"].set_linewidth(1.2)
                ax.spines["bottom"].set_linewidth(1.2)
                pass
                ax.tick_params(axis="x", colors="#3360A7", labelsize=9, rotation=15, length=5)
                ax.tick_params(axis="y", colors="#444444", labelsize=8)
                for lbl in ax.get_xticklabels():
                    lbl.set_fontweight("bold")
        axes[0].set_title("Default theme_gray()", fontsize=11, pad=10)
        axes[1].set_title("Custom theme() 实例", color="#B03A2E", fontsize=11, fontweight="bold", loc="center", pad=10)
        fig.suptitle(title or "theme() 函数实例 (Customizing ggplot2 theme elements)", fontsize=11.5, y=1.01)
        fig.tight_layout()
        return fig
    finally:
        C.apply_style()


def stat_transform_demo(data=None, palette=None, title=None, figsize=None, **params):
    C.ensure_style()
    v = np.concatenate([np.random.default_rng(4).normal(20, 4, 500), np.random.default_rng(5).normal(36, 3, 200)])
    fig, axes = plt.subplots(1, 3, figsize=figsize or (10.5, 3.6))
    for ax, stat, ttl in zip(axes, ["count", "density", "proportion"], ["stat='count' (默认频数)", "stat='density' (密度)", "stat='proportion' (比例)"]):
        weights = None
        if stat == "density":
            hist, edges = np.histogram(v, bins=24)
            widths = np.diff(edges)
            heights = hist / (len(v) * widths)
            ax.bar(edges[:-1], heights, width=widths, align="edge", color="#4DBBD5", edgecolor="white")
        elif stat == "proportion":
            hist, edges = np.histogram(v, bins=24)
            ax.bar(edges[:-1], hist / len(v), width=np.diff(edges), align="edge", color="#00A087", edgecolor="white")
        else:
            ax.hist(v, bins=24, color="#E64B35", edgecolor="white")
        ax.set_title(ttl, fontsize=9.5)
        ax.set_xlabel("Value")
    fig.tight_layout()
    return fig


def position_adjust_demo(data=None, palette=None, title=None, figsize=None, **params):
    C.ensure_style()
    rng = np.random.default_rng(8)
    xlev = ["A", "B", "C", "D"]
    glev = ["G1", "G2", "G3"]
    cols = C.get_qualitative_colors(3, palette or "Set1")
    fig, axes = plt.subplots(2, 2, figsize=figsize or (9.0, 7.0))
    # identity
    ax = axes[0, 0]
    for gi, g in enumerate(glev):
        ax.bar(np.arange(4), [4 + gi * 2, 6 + gi, 5 + gi * 3, 7 + gi], color=cols[gi], alpha=0.55, label=g)
    ax.set_title("position='identity' (重叠)", fontsize=9)
    # stack
    ax = axes[0, 1]
    bot = np.zeros(4)
    for gi, g in enumerate(glev):
        v = np.array([4 + gi, 6 - gi * 0.5, 5 + gi, 7 - gi])
        ax.bar(xlev, v, bottom=bot, color=cols[gi], label=g)
        bot += v
    ax.set_title("position='stack' (堆叠)", fontsize=9)
    # dodge
    ax = axes[1, 0]
    w = 0.25
    for gi, g in enumerate(glev):
        ax.bar(np.arange(4) + (gi - 1) * w, [4 + gi, 6 - gi * 0.5, 5 + gi, 7 - gi], width=w, color=cols[gi], label=g)
    ax.set_xticks(range(4)); ax.set_xticklabels(xlev)
    ax.set_title("position='dodge' (簇状并列)", fontsize=9)
    # jitter
    ax = axes[1, 1]
    for gi, g in enumerate(glev):
        for xi in range(4):
            vals = rng.normal(5 + xi + gi * 1.5, 0.8, 20)
            ax.scatter(np.full(20, xi) + rng.uniform(-0.22, 0.22, 20), vals, color=cols[gi], s=12, alpha=0.7)
    ax.set_xticks(range(4)); ax.set_xticklabels(xlev)
    ax.set_title("position='jitter' (抖动散点)", fontsize=9)
    handles = [Line2D([0], [0], marker="s", color="none", markerfacecolor=c, markersize=8, label=g) for c, g in zip(cols, glev)]
    fig.legend(handles=handles, loc="upper right", ncol=3, fontsize=8)
    fig.suptitle(title or "Position adjustment functions (位置调整函数)", fontsize=11)
    fig.tight_layout(rect=[0, 0, 0.96, 0.96])
    return fig


def combo_patchwork(data=None, palette=None, title=None, figsize=None, variant="horizontal", **params):
    """patchwork-style panel composition (horizontal, vertical, nested, tags, inset)."""
    C.ensure_style()
    tags = ["A", "B", "C", "D", "E", "F"]
    if variant == "vertical":
        fig, axes = plt.subplots(3, 1, figsize=figsize or (5.2, 9.5))
        for i, ax in enumerate(axes):
            _mini_demo_panel(ax, i, palette)
            C.add_panel_tag(ax, tags[i], x=-0.16, y=1.06)
        fig.tight_layout(h_pad=2.0)
        return fig
    if variant == "nested":
        fig = plt.figure(figsize=figsize or (9.5, 8.0))
        gs = fig.add_gridspec(2, 2, height_ratios=[1.1, 1.0], hspace=0.42, wspace=0.32)
        ax1 = fig.add_subplot(gs[0, 0])
        ax2 = fig.add_subplot(gs[0, 1])
        sub = gs[1, :].subgridspec(1, 3, wspace=0.35)
        ax3 = fig.add_subplot(sub[0, 0])
        ax4 = fig.add_subplot(sub[0, 1])
        ax5 = fig.add_subplot(sub[0, 2])
        for i, a in enumerate([ax1, ax2, ax3, ax4, ax5]):
            _mini_demo_panel(a, i, palette)
            C.add_panel_tag(a, tags[i], x=-0.22, y=1.08, fontsize=12)
        if title:
            fig.suptitle(title, fontsize=12)
        return fig
    if variant == "inset":
        fig, ax = plt.subplots(figsize=figsize or (6.8, 5.0))
        _mini_demo_panel(ax, 0, palette, dense=True)
        ax.set_title("Main plot with inset_element() inset", fontsize=10)
        inset = ax.inset_axes([0.58, 0.58, 0.38, 0.36])
        _mini_demo_panel(inset, 2, palette, dense=True)
        inset.set_title("Inset detail", fontsize=7.5)
        inset.tick_params(labelsize=5.5)
        for s in inset.spines.values():
            s.set_edgecolor("#333333"); s.set_linewidth(0.9)
        C.add_panel_tag(ax, "A", x=-0.13, y=1.05, fontsize=12)
        return fig
    if variant == "tags":
        fig, axes = plt.subplots(2, 2, figsize=figsize or (8.5, 6.5))
        for i, ax in enumerate(axes.ravel()):
            _mini_demo_panel(ax, i, palette)
            C.add_panel_tag(ax, tags[i], x=-0.16, y=1.06, fontsize=13)
        fig.suptitle(title or "plot_annotation(tag_levels = 'A') 添加注释标签", fontsize=11, y=1.0)
        fig.tight_layout()
        return fig
    # horizontal default
    fig, axes = plt.subplots(1, 2, figsize=figsize or (9.5, 4.4))
    for i, ax in enumerate(axes):
        _mini_demo_panel(ax, i, palette)
        C.add_panel_tag(ax, tags[i], x=-0.16, y=1.06, fontsize=12)
    fig.tight_layout(w_pad=2.5)
    return fig


def _mini_demo_panel(ax, idx: int, palette=None, dense=False):
    rng = np.random.default_rng(100 + idx)
    cols = C.get_qualitative_colors(4, palette or "Set2")
    if idx % 5 == 0:
        x = rng.normal(0, 1, 90)
        y = x * 0.8 + rng.normal(0, 0.6, 90)
        ax.scatter(x, y, c=[cols[i % 4] for i in range(90)], s=14, alpha=0.8)
        ax.set_xlabel("Feature A"); ax.set_ylabel("Feature B")
    elif idx % 5 == 1:
        x = np.linspace(0, 6, 40)
        for k in range(3):
            ax.plot(x, np.sin(x + k) + k * 0.8, color=cols[k], lw=1.6, label=f"L{k+1}")
        ax.legend(fontsize=6.5, loc="lower left")
        ax.set_xlabel("Time"); ax.set_ylabel("Signal")
    elif idx % 5 == 2:
        vals = rng.normal(5, 1.4, (45, 4))
        bp = ax.boxplot(vals, patch_artist=True)
        for p, c in zip(bp["boxes"], cols):
            p.set_facecolor(c); p.set_alpha(0.8)
        ax.set_xticklabels(["S1", "S2", "S3", "S4"])
        ax.set_ylabel("Score")
    elif idx % 5 == 3:
        ax.bar(["C1", "C2", "C3", "C4", "C5"], [8, 15, 11, 18, 13], color=cols + [cols[0]])
        ax.set_xlabel("Category"); ax.set_ylabel("Count")
    else:
        m = rng.normal(size=(8, 8))
        im = ax.imshow(m, cmap=C.get_colormap("RdBu", "diverging"), vmin=-3, vmax=3, aspect="auto")
        ax.set_title("Heatmap", fontsize=8)


# ===========================================================================
# Chapter 5 palette overview & case plots
# ===========================================================================

def palette_overview(data=None, family="RColorBrewer", palette=None, title=None, figsize=None, **params):
    """图5.1 RColorBrewer整体配色, 图5.3 scico, 图5.5 wesanderson, 图5.7 MetBrewer."""
    C.ensure_style()
    db = C.palette_db()
    fam_key = family
    aliases = {"rcolorbrewer": "RColorBrewer", "brewer": "RColorBrewer", "scico": "scico",
               "wesanderson": "wesanderson", "wes": "wesanderson", "metbrewer": "MetBrewer", "met": "MetBrewer",
               "ggsci": "ggsci", "cns": "cns_guides", "cns_guides": "cns_guides"}
    fam_key = aliases.get(family.lower(), family)
    d = db.get(fam_key, {})
    entries = []
    if fam_key == "RColorBrewer":
        for grp_t, lbl in [("qualitative", "Qualitative (定性色板)"), ("diverging", "Diverging (发散色板)"), ("sequential", "Sequential (顺序色板)")]:
            for k, v in d.items():
                if v.get("type") == grp_t:
                    entries.append((k, v.get("colors") or (list(v["by_n"].values())[0]), lbl))
        n_rows = len(entries) + 3
        h = max(6.0, n_rows * 0.25 + 1.2)
        fig, ax = plt.subplots(figsize=figsize or (8.2, h))
        ax.set_xlim(0, 26)
        ax.set_ylim(0, n_rows)
        ax.axis("off")
        y = n_rows - 1
        cur_grp = None
        for k, cols, lbl in entries:
            if lbl != cur_grp:
                ax.text(0, y - 0.35, lbl, fontsize=9.5, fontweight="bold", color="#1F3B57")
                cur_grp = lbl
                y -= 1.05
            ax.text(3.2, y, k, ha="right", va="center", fontsize=8, fontweight="bold")
            e = d[k]
            sub_cols = cols
            if "by_n" in e and e["by_n"]:
                max_k = max(int(kk) for kk in e["by_n"])
                sub_cols = e["by_n"][str(max_k)]
                if len(sub_cols) < 12:
                    sub_cols = C.color_ramp_palette(sub_cols, 12)
            for si, c in enumerate(sub_cols[:12]):
                ax.add_patch(Rectangle((4.0 + si * 1.1, y - 0.36), 1.06, 0.72, facecolor=c, edgecolor="none"))
            ax.text(17.6, y, f"{e.get('type','')}  max n={e.get('max_colors', len(cols))}", va="center", fontsize=7, color="#555555")
            y -= 1.0
        ax.set_title(title or f"{fam_key} 调色板整体配色效果", fontsize=11, pad=10)
        fig.tight_layout()
        return fig

    if fam_key == "scico" and params.get("kind", "continuous") != "categorical":
        items = [(k, v) for k, v in d.items() if v.get("type") != "categorical"]
    else:
        items = [(k, v) for k, v in d.items() if v.get("type") != "categorical" or params.get("kind") == "categorical"]
    if palette and isinstance(palette, (list, tuple)):
        items = [(k, v) for k, v in items if k in palette] or items
    max_show = int(params.get("max_palettes", 120))
    items = items[:max_show]
    n_cols_wrap = 2 if len(items) > 26 else 1
    per_col = int(math.ceil(len(items) / n_cols_wrap))
    h = max(4.5, per_col * 0.28 + 1.0)
    w = 13.0 if n_cols_wrap == 2 else 8.5
    fig, ax = plt.subplots(figsize=figsize or (w, h))
    ax.set_xlim(0, n_cols_wrap * 13.0)
    ax.set_ylim(-0.5, per_col + 0.6)
    ax.axis("off")
    for idx, (k, v) in enumerate(items):
        c_block = idx // per_col
        r = per_col - 1 - (idx % per_col)
        x_off = c_block * 13.0
        cols = v.get("colors") or v.get("qualitative") or []
        if (fam_key == "scico" and v.get("type") != "categorical") or (v.get("type") in ("sequential", "diverging") and fam_key == "RColorBrewer"):
            cm = C.get_colormap(k, v.get("type"))
            grad = np.linspace(0, 1, 256)[None, :]
            ax.imshow(grad, extent=[x_off + 4.4, x_off + 10.2, r + 0.14, r + 0.78], aspect="auto", cmap=cm)
        else:
            show_cols = cols[:12]
            sw = 5.8 / max(1, len(show_cols))
            for si, c in enumerate(show_cols):
                ax.add_patch(Rectangle((x_off + 4.4 + si * sw, r + 0.14), sw * 0.97, 0.64, facecolor=c, edgecolor="none"))
        lbl = k.replace("scico_", "")
        ax.text(x_off + 4.25, r + 0.46, lbl[:16], ha="right", va="center", fontsize=8)
    ax.set_title(title or f"{fam_key} 调色板配色总览 ({len(items)} 个色板)", fontsize=11, pad=10)
    fig.tight_layout()
    return fig


def palette_case(data=None, family="RColorBrewer", palette=None, title=None, figsize=None, **params):
    C.ensure_style()
    fam = family.lower()
    fig, axes = plt.subplots(1, 2, figsize=figsize or (10.2, 4.3))
    if fam in ("rcolorbrewer", "brewer"):
        p_bar = params.get("p1", "Set2")
        p_hm = params.get("p2", "YlOrRd")
        cats = ["C1", "C2", "C3", "C4", "C5", "C6"]
        cols = C.get_qualitative_colors(len(cats), p_bar)
        axes[0].bar(cats, [14, 19, 12, 23, 17, 21], color=cols, edgecolor="white")
        axes[0].set_title(f"scale_fill_brewer(palette='{p_bar}')", fontsize=9.5)
        m = np.abs(np.random.default_rng(2).normal(5, 3, (10, 12)))
        im = axes[1].imshow(m, cmap=C.get_colormap(p_hm), aspect="auto")
        fig.colorbar(im, ax=axes[1], fraction=0.046, pad=0.03).outline.set_visible(False)
        axes[1].set_title(f"scale_fill_distiller / '{p_hm}' sequential", fontsize=9.5)
    elif fam == "scico":
        p1 = palette if isinstance(palette, str) else params.get("p1", "scico_cork")
        p2 = params.get("p2", "scico_batlow")
        x = np.linspace(-3, 3, 80)
        xx, yy = np.meshgrid(x, x)
        z = np.exp(-(xx ** 2 + yy ** 2) / 4) * np.cos(xx * 2) * np.sin(yy * 1.5)
        cm1 = C.get_colormap(p1, "diverging")
        lim = np.max(np.abs(z))
        im1 = axes[0].imshow(z, cmap=cm1, vmin=-lim, vmax=lim, aspect="equal")
        fig.colorbar(im1, ax=axes[0], fraction=0.046, pad=0.03).outline.set_visible(False)
        axes[0].set_title(f"scale_fill_scico('{p1}') (diverging)", fontsize=9.5)
        z2 = np.exp(-((xx - 0.8) ** 2 + (yy + 0.5) ** 2) / 2)
        im2 = axes[1].imshow(z2, cmap=C.get_colormap(p2, "sequential"), aspect="equal")
        fig.colorbar(im2, ax=axes[1], fraction=0.046, pad=0.03).outline.set_visible(False)
        axes[1].set_title(f"scale_fill_scico('{p2}') (sequential)", fontsize=9.5)
    elif fam in ("wesanderson", "wes"):
        p1 = params.get("p1", "Zissou1")
        # (a) discrete Zissou1
        axes[0].bar(["A", "B", "C", "D", "E"], [18, 24, 15, 28, 21], color=C.get_qualitative_colors(5, p1), width=0.68)
        axes[0].set_title(f"wes_palette('{p1}') discrete (type='discrete')", fontsize=9.2)
        # (b) continuous Zissou1
        cm_c = C.get_colormap(p1, "sequential")
        m = np.random.default_rng(7).uniform(0, 1, (10, 12))
        im = axes[1].imshow(m, cmap=cm_c, aspect="auto")
        fig.colorbar(im, ax=axes[1], fraction=0.046, pad=0.03).outline.set_visible(False)
        axes[1].set_title(f"wes_palette('{p1}', type='continuous')", fontsize=9.2)
    else:  # MetBrewer
        pals = params.get("palettes", ["VanGogh1", "Renoir", "Cassatt1", "Hiroshige"])
        # combine 4 palettes in 2x2 grid instead
        plt.close(fig)
        fig, axes = plt.subplots(2, 2, figsize=figsize or (9.6, 7.0))
        for i, ax in enumerate(axes.ravel()):
            pn = pals[i % len(pals)]
            cols = C.get_qualitative_colors(4, pn)
            x = np.arange(1, 7)
            for k, c in enumerate(cols):
                ax.plot(x, np.cumsum(np.random.default_rng(20 + i * 4 + k).normal(1.2, 1, 6)) + k * 2, color=c, lw=2, marker="o", markersize=4, label=f"S{k+1}")
            ax.set_title(f"met.brewer('{pn}')", fontsize=9.5)
            ax.legend(fontsize=6.5, ncol=4, loc="upper left")
            ax.set_xticks([])
            ax.set_yticks([])
        fig.suptitle(title or "MetBrewer 调色板案例 (VanGogh1 / Renoir / Cassatt1 / Hiroshige)", fontsize=11)
        fig.tight_layout(rect=[0, 0, 1, 0.95])
        return fig
    axes[0].tick_params(labelsize=8)
    axes[1].tick_params(labelsize=8)
    fig.suptitle(title or f"{family} 调色板应用案例", fontsize=11, y=1.01)
    fig.tight_layout()
    return fig


# ===========================================================================
# Chapter 8 fine control recipes
# ===========================================================================

def text_font_demo(data=None, palette=None, title=None, figsize=None, variant="chinese", **params):
    C.ensure_style()
    fig, ax = plt.subplots(figsize=figsize or (7.0, 5.2))
    rng = np.random.default_rng(19)
    for i, (g, c) in enumerate(zip(["对照组", "实验组 A", "实验组 B"], C.get_qualitative_colors(3, palette or "Set1"))):
        x = rng.normal(3 + i * 1.5, 0.8, 35)
        y = rng.normal(4 + i * 1.3, 0.9, 35)
        ax.scatter(x, y, s=28, color=c, alpha=0.85, label=g)
    ax.legend(title="图例标题（分组）", loc="upper left", title_fontsize=9)
    if variant == "chinese":
        ax.set_title("图 8.2  中文字符与混合排版显示", fontsize=12, fontweight="bold", pad=14)
        ax.set_xlabel(r"基因表达量 (log$_{2}$ 转换值)", fontsize=10)
        ax.set_ylabel("细胞活性 (% of control)", fontsize=10)
        ax.text(0.97, 0.95, "注释：均值 ± 标准差\nP < 0.001, 差异显著", transform=ax.transAxes, ha="right", va="top",
                fontsize=9, color="#C0392B", bbox=dict(boxstyle="round", fc="#FFF5F5", ec="#E74C3C"))
        ax.tick_params(labelsize=9)
        ax.text(0.5, -0.22, "图注：基于 ggplot2 + showtext 的中文字体渲染示例（宋体/黑体/等宽可指定）", transform=ax.transAxes, ha="center", fontsize=8, color="#555555")
    else:
        ax.set_title("统一文本样式设置 (Unified text typography)", fontsize=11, fontweight="bold")
        ax.set_xlabel("Gene expression (统一坐标轴标题字号 10pt)", fontsize=10)
        ax.set_ylabel("Expression level (统一 10pt)", fontsize=10)
        ax.tick_params(labelsize=9)
        for lbl in ax.get_xticklabels() + ax.get_yticklabels():
            lbl.set_fontweight("bold")
            lbl.set_color("#1F3B57")
        ax.text(0.5, 0.92, "文本属性：family / size / colour / face (plain, bold, italic)", transform=ax.transAxes, ha="center", fontsize=8.5,
                bbox=dict(boxstyle="round", fc="#F4F6F8", ec="#CCCCCC"))
    return fig


def custom_legend_plot(data=None, palette=None, title=None, figsize=None, **params):
    """图8.3 自定义绘制图例 (ComplexHeatmap/grid Legend grob style custom legend blocks)."""
    C.ensure_style()
    fig = plt.figure(figsize=figsize or (9.2, 5.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[3.0, 1.45], wspace=0.1)
    ax = fig.add_subplot(gs[0])
    df = make_demo_data("xy_group")
    cols = C.get_qualitative_colors(4, palette or "Set1")
    for i, g in enumerate(["Tumor", "Normal", "Adjacent", "Metastasis"]):
        m = (df["group"] == f"Group {chr(65+i)}").values
        ax.scatter(df.loc[m, "x"], df.loc[m, "y"], s=18, color=cols[i], alpha=0.85)
    ax.set_xlabel("Log2 fold change")
    ax.set_ylabel("-log10(P value)")
    ax.set_title("Main plot panel + custom drawn legend grob on right", fontsize=9.5)

    # Custom legend canvas on the right
    lax = fig.add_subplot(gs[1])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")
    lax.text(0.02, 0.97, "自定义图例 (Custom legend)", fontsize=9.5, fontweight="bold", va="top")
    # Block 1: discrete colored squares with custom label spacing
    lax.text(0.02, 0.89, "Group category", fontsize=8.5, fontweight="bold", color="#3360A7")
    for i, (g, c) in enumerate(zip(["Tumor", "Normal", "Adjacent", "Metastasis"], cols)):
        lax.add_patch(Rectangle((0.04, 0.82 - i * 0.06), 0.065, 0.036, facecolor=c, edgecolor="black", lw=0.5))
        lax.text(0.135, 0.838 - i * 0.06, g, va="center", fontsize=8)
    # Block 2: continuous gradient bar drawn with imshow
    lax.text(0.02, 0.56, "Score gradient (custom)", fontsize=8.5, fontweight="bold", color="#B03A2E")
    grad = np.linspace(0, 1, 256)[None, :]
    cm = C.get_colormap("scico_vik" if palette is None else palette, "diverging")
    lax.imshow(grad, extent=[0.04, 0.42, 0.47, 0.51], aspect="auto", cmap=cm)
    lax.add_patch(Rectangle((0.04, 0.47), 0.38, 0.04, fill=False, edgecolor="#555555", lw=0.6))
    for xv, lbl in [(0.04, "-1.0"), (0.23, "0.0"), (0.42, "1.0")]:
        lax.plot([xv, xv], [0.465, 0.47], color="#333333", lw=0.8)
        lax.text(xv, 0.445, lbl, ha="center", va="top", fontsize=7.5)
    # Block 3: size & shape composite keys (like Legend(graphics=...))
    lax.text(0.02, 0.37, "Size & symbol graphics", fontsize=8.5, fontweight="bold", color="#2E8B57")
    for i, (sz, lbl, mk) in enumerate([(60, "Low (n<20)", "o"), (110, "Medium (20–50)", "s"), (170, "High (n>50)", "^")]):
        lax.scatter([0.08], [0.30 - i * 0.075], s=sz, marker=mk, facecolor="#B8D8E8", edgecolor="#222222", lw=0.8)
        lax.text(0.17, 0.30 - i * 0.075, lbl, va="center", fontsize=8)
    return fig


def dual_axis_plot(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, variant="line", **params):
    """图8.4 双Y轴图 / 图9.21 双Y轴柱状图 (sec.axis)."""
    C.ensure_style()
    if data is None:
        df = make_demo_data("cat_value").iloc[:8].copy()
        df["y2"] = df["y"] * 0.6 + np.array([1, 2, -1, 3, 0, 2, 4, 1]) * 1.8 + 2.5
    else:
        df = get_demo("cat_value", data)
    x_col = x or ("category" if "category" in df.columns else df.columns[0])
    ncols = C.numeric_cols(df)
    y1 = y or ("y" if "y" in ncols else ncols[0])
    y2 = params.get("y2") or next((c for c in ["y2", "value2", "y"] if c in ncols and c != y1), ncols[1] if len(ncols) > 1 else ncols[0])
    xlev = C.as_categories(df[x_col])
    v1 = np.array([C.to_numeric(df.loc[df[x_col] == c, y1]).mean() for c in xlev])
    v2 = np.array([C.to_numeric(df.loc[df[x_col] == c, y2]).mean() for c in xlev])
    fig, ax1 = (plt.subplots(figsize=figsize or (6.6, 4.4)) if ax is None else (ax.figure, ax))
    c1, c2 = C.get_qualitative_colors(2, palette or "Set1")
    if variant in ("bar_line", "bar"):
        ax1.bar(np.arange(len(xlev)), v1, width=0.58, color=c1, alpha=0.82, label=y1, zorder=2)
    else:
        ax1.plot(np.arange(len(xlev)), v1, color=c1, lw=2.0, marker="o", markersize=5, label=y1, zorder=3)
    ax1.set_ylabel(y1, color=c1, fontweight="bold")
    ax1.tick_params(axis="y", colors=c1)
    ax1.set_xticks(np.arange(len(xlev)))
    ax1.set_xticklabels([str(v) for v in xlev], rotation=25 if max(len(str(v)) for v in xlev) > 5 else 0, ha="right" if max(len(str(v)) for v in xlev) > 5 else "center")
    ax1.set_xlabel(x_col)
    ax2 = ax1.twinx()
    ax2.plot(np.arange(len(xlev)), v2, color=c2, lw=2.0, ls="-" if variant in ("bar_line", "bar") else "--", marker="s", markersize=4.5, label=y2, zorder=4)
    ax2.set_ylabel(y2, color=c2, fontweight="bold")
    ax2.tick_params(axis="y", colors=c2)
    for s in ("top",):
        ax1.spines[s].set_visible(False)
        ax2.spines[s].set_visible(False)
    ax1.spines["right"].set_visible(True)
    ax1.spines["right"].set_color(c2)
    # Combined legend
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    if variant in ("bar_line", "bar"):
        h1 = [Rectangle((0, 0), 1, 1, facecolor=c1, alpha=0.82)]
        l1 = [y1]
    ax1.legend(h1 + h2, l1 + l2, loc="upper left", frameon=True, framealpha=0.9, edgecolor="#EEEEEE", fontsize=8)
    if title:
        ax1.set_title(title, fontsize=10)
    else:
        ax1.set_title("双 Y 轴图 (scale_y_continuous(sec.axis = ...)) — 注意独立量纲", fontsize=9.5)
    return fig


def facet_enhance(data=None, palette=None, title=None, figsize=None, variant="strip_bg", **params):
    C.ensure_style()
    df = make_demo_data("pca")
    f_levels = ["Treatment A", "Treatment B", "Control"]
    if variant == "panel_size":
        # unequal panel widths proportional to group sizes
        counts = [int((df["group"] == f).sum()) for f in f_levels]
        fig, axes = plt.subplots(1, 3, figsize=figsize or (10.0, 3.8), sharey=True, gridspec_kw={"width_ratios": [max(1, c) for c in counts]})
        for i, (ax, f) in enumerate(zip(axes, f_levels)):
            s2 = df[df["group"] == f]
            col = C.get_qualitative_colors(3, palette or "Set2")[i]
            ax.scatter(s2["Metabolite_01"], s2["Metabolite_02"], s=18, color=col, alpha=0.85)
            draw_strip(ax, f"{f} (n={counts[i]})")
            ax.set_xlabel("Feature 1")
        axes[0].set_ylabel("Feature 2")
        fig.suptitle(title or "分面面板尺寸自定义 (Panel sizes proportional to group size)", fontsize=10.5)
        fig.tight_layout()
        return fig

    if variant in ("nested_strip", "multi_strip"):
        # 3 super groups x 2 sub groups = 6 panels
        fig, axes = plt.subplots(1, 6, figsize=figsize or (13.5, 4.0), sharey=True)
        sup_names = ["Group A", "Group B", "Group C"]
        sup_cols = C.get_qualitative_colors(3, palette or "Set2")
        sub_names = ["Sub-1", "Sub-2"]
        rng = np.random.default_rng(31)
        for i, ax in enumerate(axes):
            sup_i = i // 2
            sub_i = i % 2
            x = rng.normal(0, 1, 25)
            y = x * (1.0 if sub_i == 0 else -1.0) + sup_i * 2 + rng.normal(0, 0.6, 25)
            ax.scatter(x, y, s=14, color=sup_cols[sup_i], alpha=0.8)
            # level 2 strip (top)
            draw_strip(ax, sub_names[sub_i], position="top", color="#ECECEC", height=0.09, fontsize=7.5)
            if sub_i == 0:
                ax.set_ylabel("Expression" if i == 0 else "")
            ax.set_xticks([])
            # draw level 1 spanning strip via figure-level rectangle after draw
        fig.subplots_adjust(top=0.80, bottom=0.12, left=0.06, right=0.99, wspace=0.12)
        fig.canvas.draw()
        for sup_i, sname in enumerate(sup_names):
            ax_left = axes[2 * sup_i]
            ax_right = axes[2 * sup_i + 1]
            b1 = ax_left.get_position()
            b2 = ax_right.get_position()
            x0 = b1.x0
            x1 = b2.x1
            h_fig = 0.065
            rect = Rectangle((x0, b1.y1 + 0.052), x1 - x0, h_fig, transform=fig.transFigure,
                             facecolor=sup_cols[sup_i], alpha=0.75, edgecolor="white", lw=1.0)
            fig.patches.append(rect)
            fig.text((x0 + x1) / 2.0, b1.y1 + 0.052 + h_fig / 2.0, sname, ha="center", va="center", fontsize=8.5, fontweight="bold")
        if variant == "multi_strip":
            # add multi-row annotation track below panels (Sex / Batch tracks)
            fig.subplots_adjust(bottom=0.25)
            fig.canvas.draw()
            for i, ax in enumerate(axes):
                b = ax.get_position()
                for r_idx, (vals, rcol, rname) in enumerate([
                    (["M", "F"] * 6, "#E284A6", "Sex"),
                    (["B1", "B2", "B3"] * 2, "#4DBBD5", "Batch"),
                ]):
                    y_top = b.y0 - 0.035 - r_idx * 0.055
                    rect2 = Rectangle((b.x0, y_top), b.width, 0.04, transform=fig.transFigure,
                                      facecolor=rcol if vals[i] == "M" or vals[i] == "B1" else "#F4F6F8",
                                      alpha=0.75 if vals[i] in ("M", "B1") else 1.0, edgecolor="white")
                    fig.patches.append(rect2)
                    fig.text(b.x0 + b.width / 2, y_top + 0.02, vals[i], ha="center", va="center", fontsize=6.5)
                if i == 0:
                    fig.text(b.x0 - 0.01, b.y0 - 0.035, "Sex", ha="right", va="center", fontsize=7)
                    fig.text(b.x0 - 0.01, b.y0 - 0.09, "Batch", ha="right", va="center", fontsize=7)
        fig.suptitle(title or ("分面多层注释 (Multi-level facet annotation strips)" if variant == "multi_strip" else "分面嵌套注释 (Nested facet strips)"), fontsize=11, y=0.98)
        return fig

    # default strip_bg: colored facet strips
    fig, axes = plt.subplots(1, 3, figsize=figsize or (10.5, 3.8), sharey=True)
    strip_cols = C.get_qualitative_colors(3, palette or "Set3")
    pt_cols = C.get_qualitative_colors(3, palette or "Set1")
    for i, (ax, f) in enumerate(zip(axes, f_levels)):
        s2 = df[df["group"] == f]
        ax.scatter(s2["Metabolite_01"], s2["Metabolite_02"], s=18, color=pt_cols[i], alpha=0.85)
        draw_strip(ax, f, color=strip_cols[i], height=0.13)
        ax.set_xlabel("Metabolite_01")
    axes[0].set_ylabel("Metabolite_02")
    fig.suptitle(title or "分面背景颜色自定义 (Colored facet strip backgrounds)", fontsize=11, y=1.0)
    fig.tight_layout()
    return fig


def _demo_icon_images(n: int, palette=None):
    """Generate n small colorful synthetic RGBA icon images (geometric / heatmap badges) for ggimage demos."""
    cols = C.get_qualitative_colors(max(n, 1), palette or "Set2")
    imgs = []
    for i in range(n):
        arr = np.ones((40, 40, 4), dtype=float)
        yy, xx = np.mgrid[0:40, 0:40]
        c = C.hex_to_rgb(cols[i])
        cx, cy = 20, 20
        r = np.hypot(xx - cx, yy - cy)
        if i % 3 == 0:
            mask = r < 17
            edge = (r >= 15.5) & (r <= 17.5)
        elif i % 3 == 1:
            mask = np.abs(xx - cx) + np.abs(yy - cy) < 24
            edge = (np.abs(xx - cx) + np.abs(yy - cy) >= 22) & (np.abs(xx - cx) + np.abs(yy - cy) <= 24)
        else:
            mask = np.maximum(np.abs(xx - cx), np.abs(yy - cy)) < 16
            edge = (np.maximum(np.abs(xx - cx), np.abs(yy - cy)) >= 14.5) & (np.maximum(np.abs(xx - cx), np.abs(yy - cy)) <= 16)
        arr[mask, :3] = c
        arr[edge, :3] = np.array([0.15, 0.15, 0.15])
        arr[~mask, 3] = 0.0
        imgs.append(arr)
    return imgs


def image_embed_plot(data=None, x=None, y=None, image=None, palette=None, title=None, figsize=None, **params):
    """ggimage-style bars/points with embedded images."""
    C.ensure_style()
    df = get_demo("cat_value", data) if data is not None else pd.DataFrame(
        {"category": ["Spp 1", "Spp 2", "Spp 3", "Spp 4", "Spp 5", "Spp 6"], "y": [42, 63, 38, 71, 55, 49]})
    x_col, y_col, _ = _resolve_cat_y_g(df, x, y, None, prefer_x="category")
    cats = [str(c) for c in C.as_categories(df[x_col])]
    vals = np.array([C.to_numeric(df.loc[df[x_col] == c, y_col]).mean() for c in C.as_categories(df[x_col])])
    n = len(cats)
    imgs = []
    if image and image in df.columns:
        try:
            for p in df[image]:
                imgs.append(plt.imread(p))
        except Exception:
            imgs = []
    if not imgs:
        imgs = _demo_icon_images(n, palette)
    fig, ax = plt.subplots(figsize=figsize or (7.2, 4.6))
    cols = C.get_qualitative_colors(n, palette or "Set3")
    ax.bar(range(n), vals, width=0.58, color=cols, alpha=0.85, edgecolor="white", zorder=2)
    for i in range(n):
        # draw icon image above each bar
        icon = imgs[i % len(imgs)]
        im = OffsetImage(icon, zoom=params.get("icon_zoom", 0.85))
        ab = AnnotationBbox(im, (i, vals[i] + max(vals) * 0.09), frameon=False, xycoords="data", box_alignment=(0.5, 0.5))
        ax.add_artist(ab)
        ax.text(i, vals[i] - max(vals) * 0.06, f"{vals[i]:.0f}", ha="center", va="top", color="white", fontweight="bold", fontsize=8)
    ax.set_xticks(range(n))
    ax.set_xticklabels(cats)
    ax.set_ylim(0, max(vals) * 1.32)
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.set_title(title or "条形图叠加外部图像元素 (ggimage / AnnotationBbox)", fontsize=10)
    return fig


def gradient_box(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图8.10 渐变色箱线图: gradient-filled boxes clipped to IQR rectangles."""
    C.ensure_style()
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    fig, ax = plt.subplots(figsize=figsize or (6.4, 4.8))
    base_cols = C.get_qualitative_colors(len(xlev), palette or "Set1")
    cm_pool = palette or "viridis"
    rng = np.random.default_rng(15)
    for i, lev in enumerate(xlev):
        vals = C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        lo = max(lo, vals.min()); hi = min(hi, vals.max())
        x0 = i + 1
        w = 0.46
        # gradient image clipped to box rectangle
        clip_patch = Rectangle((x0 - w / 2, q1), w, q3 - q1, transform=ax.transData, facecolor="none", edgecolor="black", lw=1.1, zorder=4)
        ax.add_patch(clip_patch)
        # build gradient from light tint of group color to saturated group color
        c = C.hex_to_rgb(base_cols[i])
        light = rgb_mix_white(base_cols[i], 0.82)
        cm = C.LinearSegmentedColormapSpec(f"gb_{i}_{c[0]:.2f}", [light, base_cols[i]]).cmap
        grad = np.linspace(0, 1, 256).reshape(-1, 1)
        im = ax.imshow(grad, extent=[x0 - w / 2, x0 + w / 2, q1, q3], origin="lower", aspect="auto", cmap=cm, zorder=3)
        im.set_clip_path(clip_patch)
        # whiskers & median & caps
        ax.plot([x0, x0], [lo, q1], color="#333333", lw=1.0, zorder=3)
        ax.plot([x0, x0], [q3, hi], color="#333333", lw=1.0, zorder=3)
        ax.plot([x0 - w * 0.3, x0 + w * 0.3], [lo, lo], color="#333333", lw=1.0)
        ax.plot([x0 - w * 0.3, x0 + w * 0.3], [hi, hi], color="#333333", lw=1.0)
        ax.plot([x0 - w / 2, x0 + w / 2], [med, med], color="#222222", lw=1.6, zorder=5)
        ax.scatter(x0 + rng.uniform(-0.12, 0.12, len(vals)), vals, s=12, color=base_cols[i], alpha=0.55, edgecolor="none", zorder=6)
    ax.set_xticks(range(1, len(xlev) + 1))
    ax.set_xticklabels([str(v) for v in xlev])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.set_title(title or "渐变色填充箱线图 (Gradient-filled boxplot)", fontsize=10)
    return fig


def rgb_mix_white(hex_c: str, w: float) -> str:
    rgb = C.hex_to_rgb(hex_c)
    return C.rgb_to_hex(rgb * (1 - w) + np.ones(3) * w)


def external_gradient_plot(data=None, palette=None, title=None, figsize=None, **params):
    """图8.11 图形外部添加渐变色: external gradient band outside panel with scale labels."""
    C.ensure_style()
    fig = plt.figure(figsize=figsize or (8.4, 5.2))
    ax = fig.add_axes([0.11, 0.25, 0.72, 0.64])
    cats = ["Low", "Mid-Low", "Mid", "Mid-High", "High"]
    vals = [24, 38, 52, 61, 78]
    # bars filled with neutral color while external gradient band below axis encodes gradient scale
    cols = [rgb_mix_white("#2B6CB0", 0.35 + 0.1 * i) for i in range(len(cats))]
    ax.bar(cats, vals, color="#BFD7EA", edgecolor="#4A7EBB", lw=0.9, width=0.62)
    ax.set_ylim(0, 95)
    ax.set_ylabel("Response intensity")
    ax.set_title(title or "图形外部添加渐变色 (External gradient band outside panel)", fontsize=10.5)
    # External gradient band placed below axes in figure coordinates
    lax = fig.add_axes([0.11, 0.10, 0.72, 0.045])
    grad = np.linspace(0, 1, 256)[None, :]
    cm = C.get_colormap(palette or "scico_batlow", "sequential")
    lax.imshow(grad, extent=[0, 4.5, 0, 1], aspect="auto", cmap=cm)
    lax.set_xlim(-0.5, 4.5)
    lax.set_xticks([i - 0.25 for i in range(5)])
    lax.set_xticklabels(["0", "25", "50", "75", "100"], fontsize=8)
    lax.set_yticks([])
    lax.set_xlabel("External continuous gradient legend (ColorRampPalette gradient)", fontsize=8, labelpad=4)
    for s in lax.spines.values():
        s.set_linewidth(0.6)
    return fig


def nested_heatmap(data=None, row=None, col=None, value=None, palette=None, title=None, figsize=None, variant="line", **params):
    """图8.12 嵌套线段注释热图, 图8.13 嵌套色块注释热图, 图8.14 图例分组热图."""
    C.ensure_style()
    if data is None:
        mat_df = make_demo_data("matrix").iloc[:16, :12].copy()
        mat_df.columns = [f"S{i+1:02d}" for i in range(mat_df.shape[1])]
    else:
        mat_df = C.to_matrix(data, row=row, col=col, value=value)
    M = mat_df.values.astype(float)
    nr, nc = M.shape
    sup_n = int(params.get("sup_groups", 3))
    col_super = np.zeros(nc, dtype=int)
    col_sub = np.zeros(nc, dtype=int)
    per_sub = max(1, nc // (sup_n * 2))
    cursor = 0
    for s in range(sup_n):
        for k in range(2):
            end = nc if (s == sup_n - 1 and k == 1) else min(nc, cursor + per_sub)
            for ci in range(cursor, end):
                col_super[ci] = s
                col_sub[ci] = s * 2 + k
            cursor = end
            if cursor >= nc:
                break
    n_sub = int(col_sub.max() + 1)

    fig = plt.figure(figsize=figsize or (10.4, max(5.8, nr * 0.28 + 2.8)))
    gs = fig.add_gridspec(3, 3, width_ratios=[1.0, 0.032, 0.23], height_ratios=[0.85, 0.85, 8.0],
                          wspace=0.035, hspace=0.06, left=0.10, right=0.97, top=0.90, bottom=0.11)
    ax_sup = fig.add_subplot(gs[0, 0])
    ax_sub = fig.add_subplot(gs[1, 0], sharex=ax_sup)
    ax_hm = fig.add_subplot(gs[2, 0], sharex=ax_sub)
    ax_cb_slot = fig.add_subplot(gs[2, 1])
    ax_lg_slot = fig.add_subplot(gs[0:2, 2])

    diverging = params.get("diverging", True)
    cm = C.get_colormap(palette or ("RdBu" if diverging else "scico_batlow"), "diverging" if diverging else "sequential")
    vmax = np.max(np.abs(M)) if diverging else np.max(M)
    vmin = np.min(M)
    norm = mcolors.TwoSlopeNorm(0, vmin=-vmax, vmax=vmax) if diverging else mcolors.Normalize(vmin, vmax)
    ax_hm.imshow(M, aspect="auto", cmap=cm, norm=norm, interpolation="nearest")
    ax_hm.set_yticks(range(nr))
    ax_hm.set_yticklabels([str(i) for i in mat_df.index], fontsize=7)
    ax_hm.set_xticks(range(nc))
    ax_hm.set_xticklabels([str(c) for c in mat_df.columns], rotation=90, fontsize=7.5)
    for sp in ax_hm.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.7)

    sup_palette = C.get_qualitative_colors(sup_n, palette or "Set2")
    sub_palette = C.get_qualitative_colors(max(n_sub, 1), "Pastel1")

    for ax_x in (ax_sup, ax_sub):
        ax_x.set_xlim(-0.5, nc - 0.5)
        ax_x.set_xticks([]); ax_x.set_yticks([])
        for sp in ax_x.spines.values():
            sp.set_visible(False)

    for s in range(sup_n):
        idxs = np.where(col_super == s)[0]
        if len(idxs) == 0:
            continue
        a, b = int(idxs.min()), int(idxs.max()) + 1
        col = sup_palette[s % len(sup_palette)]
        if variant == "block":
            ax_sup.add_patch(Rectangle((a - 0.5, 0.1), b - a, 0.8, facecolor=col, edgecolor="white", lw=1.5))
            ax_sup.text((a + b - 1) / 2.0, 0.5, f"Super {chr(65+s)}", ha="center", va="center", fontsize=8, fontweight="bold",
                        color=C.readable_text_color(col))
        else:
            ax_sup.plot([a - 0.45, b - 0.55], [0.42, 0.42], color=col, lw=2.0)
            ax_sup.plot([a - 0.45, a - 0.45], [0.2, 0.42], color=col, lw=1.2)
            ax_sup.plot([b - 0.55, b - 0.55], [0.2, 0.42], color=col, lw=1.2)
            ax_sup.text((a + b - 1) / 2.0, 0.50, f"Super {chr(65+s)}", ha="center", va="bottom", fontsize=8, fontweight="bold", color=col)
        ax_sup.set_ylim(0, 1)

    for sb in range(n_sub):
        idxs = np.where(col_sub == sb)[0]
        if len(idxs) == 0:
            continue
        a0, b0 = int(idxs.min()), int(idxs.max()) + 1
        ax_sub.add_patch(Rectangle((a0 - 0.5, 0), b0 - a0, 1, facecolor=sub_palette[sb % len(sub_palette)], edgecolor="white", lw=1.0))
        ax_sub.text((a0 + b0 - 1) / 2.0, 0.5, f"G{sb+1}", ha="center", va="center", fontsize=7, fontweight="bold")
        ax_hm.axvline(a0 - 0.5, color="white", lw=1.6, zorder=4)
    ax_sub.set_ylim(0, 1)

    # Position colorbar and legend in distinct non-overlapping figure boxes
    fig.subplots_adjust()  # no-op
    ax_cb_pos = ax_cb_slot.get_position()
    ax_lg_pos = ax_lg_slot.get_position()
    for slot in (ax_cb_slot, ax_lg_slot):
        slot.remove()
    # colorbar occupies bottom 35% of heatmap vertical span
    hm_box = ax_hm.get_position()
    cb_h = hm_box.height * 0.35
    cax = fig.add_axes([ax_cb_pos.x0, hm_box.y0, ax_cb_pos.width * 0.65, cb_h])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = fig.colorbar(sm, cax=cax)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=7)
    cax.set_title("Value", fontsize=7.5, pad=4)

    lg_y0 = hm_box.y0 + cb_h + 0.04
    lg_y1 = ax_sup.get_position().y1
    lax = fig.add_axes([ax_lg_pos.x0, lg_y0, ax_lg_pos.width, max(0.08, lg_y1 - lg_y0)])
    lax.set_xlim(0, 1); lax.set_ylim(0, 1); lax.axis("off")
    if variant == "legend":
        lax.text(0.0, 0.98, "Grouped legend", fontsize=8, fontweight="bold", va="top")
        avail = 0.86
        step_y = min(0.13, avail / max(1, sup_n * 3))
        yy = 0.86
        for g in range(sup_n):
            lax.text(0.0, yy, f"- Super {chr(65+g)}", fontsize=7.5, fontweight="bold", color=sup_palette[g], va="top")
            yy -= step_y
            for k in range(2):
                sb = g * 2 + k
                if sb >= n_sub:
                    continue
                lax.add_patch(Rectangle((0.06, yy - step_y * 0.4), 0.15, step_y * 0.7, facecolor=sub_palette[sb % len(sub_palette)], edgecolor="#666666", lw=0.4))
                lax.text(0.28, yy, f"G{sb+1}", fontsize=7, va="center")
                yy -= step_y
    else:
        lax.text(0.0, 0.98, "Nested groups", fontsize=8, fontweight="bold", va="top")
        step_y = min(0.18, 0.75 / max(1, sup_n))
        for s in range(sup_n):
            yy = 0.84 - s * step_y
            lax.add_patch(Rectangle((0.0, yy - 0.02), 0.14, 0.07, facecolor=sup_palette[s], edgecolor="none"))
            lax.text(0.19, yy + 0.01, f"Super {chr(65+s)}", fontsize=7.5, fontweight="bold", va="center")
            for k in range(2):
                sb = s * 2 + k
                if sb >= n_sub:
                    continue
                lax.plot([0.05, 0.12], [yy - step_y * 0.26 * (k + 1)] * 2, color=sub_palette[sb % len(sub_palette)], lw=3)
                lax.text(0.19, yy - step_y * 0.26 * (k + 1), f"G{sb+1}", fontsize=7, va="center")

    ttl = title or {"line": "嵌套线段注释热图", "block": "嵌套色块注释热图", "legend": "图例分组热图"}[variant]
    fig.suptitle(ttl, fontsize=11.5, y=0.98)
    return fig

    """图8.12 嵌套线段注释热图, 图8.13 嵌套色块注释热图, 图8.14 图例分组热图."""
    C.ensure_style()
    if data is None:
        mat_df = make_demo_data("matrix").iloc[:16, :12].copy()
        mat_df.columns = [f"S{i+1:02d}" for i in range(mat_df.shape[1])]
    else:
        mat_df = C.to_matrix(data, row=row, col=col, value=value)
    M = mat_df.values.astype(float)
    nr, nc = M.shape
    # groups along columns: super groups of 2 subgroups each
    sup_n = params.get("sup_groups", 3)
    sub_per = max(1, nc // (sup_n * 2))
    sub_labels = []
    for s in range(sup_n):
        for k in range(2):
            sub_labels.append(f"Sub {chr(65+s)}-{k+1}")
    # Build column -> (super_idx, sub_idx) assignment in contiguous blocks
    col_super = np.zeros(nc, dtype=int)
    col_sub = np.zeros(nc, dtype=int)
    sub_sizes = []
    per_sub = max(1, nc // (sup_n * 2))
    cursor = 0
    for s in range(sup_n):
        for k in range(2):
            end = nc if (s == sup_n - 1 and k == 1) else min(nc, cursor + per_sub)
            for ci in range(cursor, end):
                col_super[ci] = s
                col_sub[ci] = s * 2 + k
            sub_sizes.append(end - cursor)
            cursor = end
            if cursor >= nc:
                break
    n_sub = max(col_sub.max() + 1, 1)

    fig = plt.figure(figsize=figsize or (9.5, max(5.4, nr * 0.28 + 2.5)))
    gs = fig.add_gridspec(4, 2, width_ratios=[1.0, 0.07], height_ratios=[0.42, 0.42, 0.8, 7.5],
                          wspace=0.04, hspace=0.08, left=0.12, right=0.93, top=0.93, bottom=0.12)
    ax_sup = fig.add_subplot(gs[0, 0])
    ax_sub = fig.add_subplot(gs[1, 0])
    ax_rowann = fig.add_subplot(gs[3, 1]) if False else fig.add_subplot(gs[2, 0])
    ax_hm = fig.add_subplot(gs[3, 0], sharex=ax_sub)
    ax_cb = fig.add_subplot(gs[3, 1])

    diverging = params.get("diverging", True)
    cm = C.get_colormap(palette or ("RdBu" if diverging else "scico_batlow"), "diverging" if diverging else "sequential")
    vmax = np.max(np.abs(M)) if diverging else np.max(M)
    norm = mcolors.TwoSlopeNorm(0, vmin=-vmax, vmax=vmax) if diverging else mcolors.Normalize(np.min(M), np.max(M))
    ax_hm.imshow(M, aspect="auto", cmap=cm, norm=norm, interpolation="nearest")
    ax_hm.set_yticks(range(nr))
    ax_hm.set_yticklabels([str(i) for i in mat_df.index], fontsize=7)
    ax_hm.set_xticks(range(nc))
    ax_hm.set_xticklabels([str(c) for c in mat_df.columns], rotation=90, fontsize=7.5)
    ax_hm.xaxis.tick_top() if params.get("col_labels_top", False) else None
    for s in ax_hm.spines.values():
        s.set_visible(True); s.set_linewidth(0.6)

    sup_palette = C.get_qualitative_colors(sup_n, palette or "Set2")
    sub_palette = C.get_qualitative_colors(max(n_sub, 1), "Pastel1")

    # Sup-group spans
    spans = []
    for s in range(sup_n):
        idxs = np.where(col_super == s)[0]
        if len(idxs):
            spans.append((int(idxs.min()), int(idxs.max()) + 1, s))
    for a, b, s in spans:
        ax_sup.set_xlim(-0.5, nc - 0.5)
        ax_sub.set_xlim(-0.5, nc - 0.5)
        ax_rowann.set_xlim(-0.5, nc - 0.5)
        if variant == "block":
            ax_sup.add_patch(Rectangle((a - 0.5, 0), b - a, 1, facecolor=sup_palette[s % len(sup_palette)], edgecolor="white", lw=1.5))
            ax_sup.text((a + b - 1) / 2.0, 0.5, f"Super {chr(65+s)}", ha="center", va="center", fontsize=8, fontweight="bold",
                        color=C.readable_text_color(sup_palette[s % len(sup_palette)]))
        else:
            ax_sup.plot([a - 0.4, b - 0.6], [0.5, 0.5], color=sup_palette[s % len(sup_palette)], lw=2.0)
            ax_sup.plot([a - 0.4, a - 0.4], [0.3, 0.5], color=sup_palette[s % len(sup_palette)], lw=1.2)
            ax_sup.plot([b - 0.6, b - 0.6], [0.3, 0.5], color=sup_palette[s % len(sup_palette)], lw=1.2)
            ax_sup.text((a + b - 1) / 2.0, 0.6, f"Super {chr(65+s)}", ha="center", va="bottom", fontsize=8, fontweight="bold",
                        color=sup_palette[s % len(sup_palette)])
    for ax_x in (ax_sup, ax_sub, ax_rowann):
        ax_x.set_xticks([]); ax_x.set_yticks([])
        for s in ax_x.spines.values():
            s.set_visible(False)

    # Sub-group blocks in ax_sub (color swatches) & subgroup separator lines above heatmap
    for s in range(sup_n):
        for k in range(2):
            sb = s * 2 + k
            idxs = np.where(col_sub == sb)[0]
            if len(idxs) == 0:
                continue
            a0, b0 = int(idxs.min()), int(idxs.max()) + 1
            ax_sub.add_patch(Rectangle((a0 - 0.5, 0), b0 - a0, 1, facecolor=sub_palette[sb % len(sub_palette)], edgecolor="white", lw=1.0))
            ax_sub.text((a0 + b0 - 1) / 2.0, 0.5, f"G{sb+1}", ha="center", va="center", fontsize=7)
            # vertical separator from sub bar down through heatmap
            ax_hm.axvline(a0 - 0.5, color="white", lw=1.2, zorder=4)
    # row annotation small colorbar strip in ax_rowann as nested row track demo (or group label banner)
    row_group = np.repeat(np.arange(3), int(math.ceil(nr / 3)))[:nr]
    ax_rowann.clear()
    ax_rowann.axis("off")
    ax_rowann.set_title("Group tracks" if variant != "legend" else "Grouped legend", fontsize=8, loc="left")
    # Put row-group colored tag strip on left of heatmap instead via additional thin axes
    # Colorbar
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cm)
    cb = fig.colorbar(sm, cax=ax_cb)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=7.5)
    cb.set_label("Correlation / Value", fontsize=8)

    # Right-side custom legend grob (grouped legend swatches)
    lax = fig.add_axes([0.85, 0.45, 0.14, 0.42])
    lax.set_xlim(0, 1); lax.set_ylim(0, 1); lax.axis("off")
    if variant == "legend":
        lax.text(0.0, 1.0, "Grouped legend", fontsize=8, fontweight="bold", va="top")
        yy = 0.90
        for g in range(sup_n):
            lax.text(0.0, yy, f"▸ Super {chr(65+g)}", fontsize=7.5, fontweight="bold", color=sup_palette[g], va="top")
            yy -= 0.065
            for k in range(2):
                sb = g * 2 + k
                lax.add_patch(Rectangle((0.08, yy - 0.015), 0.12, 0.045, facecolor=sub_palette[sb % len(sub_palette)], edgecolor="#666666", lw=0.4))
                lax.text(0.26, yy + 0.005, f"  Subgroup G{sb+1}", fontsize=7, va="center")
                yy -= 0.065
            yy -= 0.04
    else:
        lax.text(0.0, 1.0, "Nested groups", fontsize=8, fontweight="bold", va="top")
        for s in range(sup_n):
            yy = 0.90 - s * 0.22
            lax.add_patch(Rectangle((0.0, yy - 0.02), 0.16, 0.09, facecolor=sup_palette[s], edgecolor="none"))
            lax.text(0.22, yy + 0.02, f"Super {chr(65+s)}", fontsize=7.5, fontweight="bold", va="center")
            for k in range(2):
                sb = s * 2 + k
                lax.plot([0.08, 0.14], [yy - 0.065 - k * 0.055] * 2, color=sub_palette[sb % len(sub_palette)], lw=3)
                lax.text(0.22, yy - 0.065 - k * 0.055, f"Sub {chr(65+s)}-{k+1}", fontsize=7, va="center")

    ttl = title or {"line": "嵌套线段注释热图", "block": "嵌套色块注释热图", "legend": "图例分组热图"}[variant]
    fig.suptitle(ttl, fontsize=11, y=0.99)
    return fig
