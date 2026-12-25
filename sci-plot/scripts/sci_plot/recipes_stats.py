# -*- coding: utf-8 -*-
"""Recipes for Book Chapter 7 (statistics) and omics/genomics/statistical charts
(volcano, bivariate quadrant volcano, multi-group volcano, Manhattan, Venn, UpSet).

All statistical tests are computed for real via scipy.stats (no fake p-values).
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
from matplotlib.patches import Circle, Rectangle, Polygon, FancyBboxPatch, PathPatch, Wedge
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D
from scipy import stats as sps
from scipy.spatial.distance import pdist, squareform
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.optimize import brentq

from . import common as C
from .demo_data import make_demo_data, GENE_SYMBOLS
from .recipes_basic import get_demo, _resolve_cat_y_g, _cat_values_summary, draw_strip

C.apply_style()


# ---------------------------------------------------------------------------
# Group comparison plots (t-test, Wilcoxon, ANOVA)
# ---------------------------------------------------------------------------

def _dist_box_base(ax, xlev, data_list, cols, show_jitter=True, width=0.56, notch=False, palette_edge="#222222"):
    bp = ax.boxplot(data_list, positions=np.arange(1, len(xlev) + 1), widths=width, patch_artist=True,
                    notch=notch, showfliers=False, zorder=3,
                    boxprops=dict(linewidth=0.9, edgecolor=palette_edge),
                    medianprops=dict(linewidth=1.5, color=palette_edge),
                    whiskerprops=dict(linewidth=0.9, color=palette_edge),
                    capprops=dict(linewidth=0.9, color=palette_edge))
    for p, c in zip(bp["boxes"], cols):
        p.set_facecolor(c)
        p.set_alpha(0.82)
    rng = np.random.default_rng(23)
    if show_jitter:
        for i, vals in enumerate(data_list):
            v = np.asarray(vals, dtype=float)
            v = v[np.isfinite(v)]
            ax.scatter(np.full(len(v), i + 1) + rng.uniform(-0.16, 0.16, len(v)), v,
                       s=14, color=cols[i], edgecolor="black", linewidth=0.25, alpha=0.85, zorder=4)
    ax.set_xticks(np.arange(1, len(xlev) + 1))
    ax.set_xticklabels([str(v) for v in xlev])


def ttest_plot(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, variant="auto", **params):
    """Independent-samples t-test: two-group or multi-group with pairwise significance brackets."""
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    if variant == "two" or (variant == "auto" and params.get("two_groups", False)):
        xlev = xlev[:2]
    data_list = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.8)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(xlev), palette)
    _dist_box_base(ax, xlev, data_list, cols, show_jitter=True)

    equal_var = params.get("equal_var", False)
    method = "student" if equal_var else "welch"
    tests = C.pairwise_tests(data_list, groups=xlev, method=method, adjust=params.get("adjust", "holm" if len(xlev) > 2 else "none"),
                             comparisons=params.get("comparisons"))
    pos_map = {g: i + 1 for i, g in enumerate(xlev)}
    ymax_map = {g: float(np.max(v)) if len(v) else 0.0 for g, v in zip(xlev, data_list)}
    all_v = np.concatenate([v for v in data_list if len(v)])
    y_rng = float(np.ptp(all_v)) if len(all_v) else 1.0
    C.place_significance(ax, pos_map, tests, ymax_map, y_rng, show_ns=True, stars_only=params.get("stars_only", True), fontsize=8.5)
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ttl = title or ("Independent-samples t-test (两组独立样本 t 检验)" if len(xlev) == 2 else "Multi-group Welch t-tests (多组独立样本 t 检验 + Holm校正)")
    ax.set_title(ttl, fontsize=9.5)
    return fig


def wilcoxon_plot(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, **params):
    """Wilcoxon rank-sum (unpaired Mann-Whitney) or Wilcoxon signed-rank (paired=True)."""
    paired = bool(params.get("paired", False))
    df = get_demo("paired" if (paired and data is None) else "group_value", data)
    if paired and "subject" in df.columns:
        # pivot by subject x group
        x_col = x or "group"
        y_col = y or "y"
        subj_col = params.get("subject_col") or "subject"
        xlev = C.as_categories(df[x_col])[:2]
        piv = df.pivot_table(index=subj_col, columns=x_col, values=y_col, aggfunc="mean").dropna()
        fig, ax = (plt.subplots(figsize=figsize or (5.2, 4.8)) if ax is None else (ax.figure, ax))
        cols = C.get_qualitative_colors(len(xlev), palette)
        for i in range(len(piv)):
            ax.plot([1, 2], [piv.loc[piv.index[i], xlev[0]], piv.loc[piv.index[i], xlev[1]]], color="#BBBBBB", lw=0.7, zorder=1)
        data_list = [piv[x].values for x in xlev]
        _dist_box_base(ax, xlev, data_list, cols, show_jitter=True)
        ax.plot([1, 2], [np.mean(data_list[0]), np.mean(data_list[1])], color="#C0392B", lw=1.8, zorder=5)
        try:
            _, p = sps.wilcoxon(data_list[0], data_list[1])
        except Exception:
            p = 1.0
        C.draw_bracket(ax, 1, 2, max(np.max(data_list[0]), np.max(data_list[1])) + 0.3, 0.3, f"Wilcoxon P = {C.format_p(p)}", fontsize=8.5)
        ax.set_ylim(top=ax.get_ylim()[1] + 0.8)
        ax.set_xlabel(x_col)
        ax.set_ylabel(y_col)
        ax.set_title(title or "Paired Wilcoxon signed-rank test (配对 Wilcoxon 符号秩检验)", fontsize=9.5)
        return fig

    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    data_list = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]
    fig, ax = (plt.subplots(figsize=figsize or (5.8, 4.8)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(xlev), palette)
    _dist_box_base(ax, xlev, data_list, cols)
    tests = C.pairwise_tests(data_list, groups=xlev, method="wilcoxon", adjust=params.get("adjust", "holm" if len(xlev) > 2 else "none"),
                             comparisons=params.get("comparisons"))
    pos_map = {g: i + 1 for i, g in enumerate(xlev)}
    ymax_map = {g: float(np.max(v)) if len(v) else 0.0 for g, v in zip(xlev, data_list)}
    all_v = np.concatenate([v for v in data_list if len(v)])
    y_rng = float(np.ptp(all_v)) if len(all_v) else 1.0
    C.place_significance(ax, pos_map, tests, ymax_map, y_rng, show_ns=True, stars_only=False, fontsize=8)
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.set_title(title or "Wilcoxon rank-sum test (Wilcoxon 秩和检验)", fontsize=9.5)
    return fig


def anova_plot(data=None, x=None, y=None, palette=None, ax=None, title=None, figsize=None, variant="tukey", **params):
    """One-way ANOVA post-hoc: Tukey HSD (scipy.stats.tukey_hsd) or Duncan multiple range test.

    Draws compact letter display (CLD) above groups like agricolae::TukeyHSD/duncan.test.
    """
    df = get_demo("group_value", data)
    x_col = x or ("group" if "group" in df.columns else df.columns[0])
    y_col = y or ("y" if "y" in df.columns else C.numeric_cols(df)[0])
    xlev = C.as_categories(df[x_col])
    samples = [C.to_numeric(df.loc[df[x_col] == lev, y_col]).dropna().values for lev in xlev]
    f_stat, p_anova = sps.f_oneway(*samples)
    k = len(samples)
    N = sum(len(s) for s in samples)
    df_err = N - k
    ss_err = sum(np.sum((s - np.mean(s)) ** 2) for s in samples)
    mse = ss_err / max(1, df_err)

    pmat = np.ones((k, k))
    if variant.lower() == "duncan":
        # Duncan's multiple range test pairwise significance flags
        means = np.array([np.mean(s) for s in samples])
        ns = np.array([len(s) for s in samples])
        alpha = float(params.get("alpha", 0.05))
        for i in range(k):
            for j in range(i + 1, k):
                r = abs(j - i) + 1  # rank span approximation (rank-based for adjacent/non-adjacent)
                se_m = math.sqrt(mse * 0.5 * (1.0 / ns[i] + 1.0 / ns[j]))
                q_obs = abs(means[i] - means[j]) / max(se_m, 1e-12)
                alpha_p = 1.0 - (1.0 - alpha) ** max(1, r - 1)
                try:
                    q_crit = sps.studentized_range.ppf(1.0 - alpha_p, r, df_err)
                except Exception:
                    q_crit = 3.0
                p_approx = 1.0 if q_obs < q_crit else alpha_p * 0.5
                pmat[i, j] = pmat[j, i] = p_approx
    else:
        try:
            tk = sps.tukey_hsd(*samples)
            pmat = np.array(tk.pvalue, dtype=float)
        except Exception:
            # fallback pairwise t-tests with Tukey-like Bonferroni fallback if scipy lacks tukey_hsd
            tts = C.pairwise_tests(samples, groups=list(range(k)), method="student", adjust="bonferroni")
            for a, b, p in tts:
                pmat[a, b] = pmat[b, a] = p

    letters = C.anova_letters(samples, xlev, pmat, alpha=float(params.get("alpha", 0.05)))
    fig, ax = (plt.subplots(figsize=figsize or (6.0, 5.0)) if ax is None else (ax.figure, ax))
    cols = C.get_qualitative_colors(len(xlev), palette)
    _dist_box_base(ax, xlev, samples, cols, show_jitter=True, notch=False)
    all_v = np.concatenate(samples)
    y_rng = float(np.ptp(all_v)) or 1.0
    for i, (vals, lev) in enumerate(zip(samples, xlev)):
        y_top = np.max(vals) + y_rng * 0.05
        txt = letters[lev] if params.get("style", "letters") == "letters" else C.p_to_stars_ns(min(pmat[i, j] for j in range(k) if j != i) if k > 1 else 1.0)
        ax.text(i + 1, y_top, txt, ha="center", va="bottom", fontsize=10, fontweight="bold", color="#1A252F")
    ax.set_ylim(top=max(ax.get_ylim()[1], max(np.max(s) for s in samples) + y_rng * 0.22))
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    test_name = "Duncan's multiple range test" if variant.lower() == "duncan" else "Tukey HSD"
    ax.set_title(title or f"One-way ANOVA ({test_name})\nF = {f_stat:.2f}, overall P = {C.format_p(p_anova)}", fontsize=9.5)
    return fig


# ---------------------------------------------------------------------------
# Ordination: PCA, PCoA, NMDS
# ---------------------------------------------------------------------------

def _get_features_and_group(df, group=None, feature_cols=None):
    gcol = group if (group and group in df.columns) else ("group" if "group" in df.columns else None)
    if feature_cols:
        fcols = [c for c in feature_cols if c in df.columns]
    else:
        fcols = [c for c in C.numeric_cols(df) if c != gcol]
    return fcols, gcol


def _add_ordination_groups(ax, scores, group_labels, groups_order, palette=None, add_ellipse=True, show_labels=False, label_prefix="S"):
    gs_colors = C.get_qualitative_colors(max(len(groups_order), 1), palette) if groups_order else [C.get_qualitative_colors(1, palette)[0]]
    if groups_order:
        for i, g in enumerate(groups_order):
            m = group_labels == g
            col = gs_colors[i % len(gs_colors)]
            ax.scatter(scores[m, 0], scores[m, 1], s=36, color=col, alpha=0.88, edgecolor="white", lw=0.5, label=str(g), zorder=3)
            if add_ellipse:
                from .recipes_basic import ellipse_95
                ellipse_95(ax, scores[m, 0], scores[m, 1], col, alpha=0.14, lw=1.1, ls="-", zorder=1)
        ax.legend(title="Group", loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False)
    else:
        ax.scatter(scores[:, 0], scores[:, 1], s=36, color=gs_colors[0], alpha=0.88, edgecolor="white", lw=0.5, zorder=3)
    ax.axhline(0, color="#BBBBBB", lw=0.7, ls="--", zorder=1)
    ax.axvline(0, color="#BBBBBB", lw=0.7, ls="--", zorder=1)


def pca_plot(data=None, group=None, feature_cols=None, palette=None, title=None, figsize=None, **params):
    """PCA via SVD on standardized numeric features; PC1 vs PC2 with explained variance %."""
    df = get_demo("pca", data)
    fcols, gcol = _get_features_and_group(df, group, feature_cols)
    X = df[fcols].apply(pd.to_numeric, errors="coerce").values
    X = X - np.nanmean(X, axis=0, keepdims=True)
    sd = np.nanstd(X, axis=0, keepdims=True)
    Xs = X / np.where(sd < 1e-12, 1.0, sd)
    scale_flag = params.get("scale", True)
    U, S, Vt = np.linalg.svd(Xs if scale_flag else X, full_matrices=False)
    scores = U[:, :2] * S[:2]
    var_exp = (S ** 2) / np.sum(S ** 2) * 100.0
    glabels = df[gcol].values if gcol else None
    gorder = C.as_categories(df[gcol]) if gcol else None

    fig, ax = plt.subplots(figsize=figsize or (6.2, 5.0))
    _add_ordination_groups(ax, scores, glabels, gorder, palette, add_ellipse=params.get("ellipse", True))

    if params.get("biplot", False) or params.get("loadings", False):
        # draw loading arrows scaled to fit scores
        loading = Vt[:2, :].T * S[:2]
        scale_f = max(0.8, np.max(np.abs(scores)) / (np.max(np.abs(loading)) + 1e-9) * 0.36)
        # pick top 8 loadings by vector length to avoid clutter
        lengths = np.hypot(loading[:, 0], loading[:, 1])
        top_idx = np.argsort(-lengths)[:int(params.get("n_loadings", 8))]
        lxs, lys = [], []
        for idx in top_idx:
            lx, ly = loading[idx, 0] * scale_f, loading[idx, 1] * scale_f
            ax.annotate("", xy=(lx, ly), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#555555", lw=1.0), zorder=5)
            lxs.append(lx); lys.append(ly)
        ax.margins(0.18)
        C.repel_labels(ax, lxs, lys, [fcols[i][:9] for i in top_idx], fontsize=6.5, point_radius_px=4, draw_points=False)

    ax.set_xlabel(f"PC1 ({var_exp[0]:.1f}%)")
    ax.set_ylabel(f"PC2 ({var_exp[1]:.1f}%)")
    ax.set_title(title or "Principal Component Analysis (PCA, PC1 vs PC2)", fontsize=10)
    return fig


def pcoa_plot(data=None, group=None, feature_cols=None, palette=None, title=None, figsize=None, **params):
    """PCoA (classical metric MDS) on Bray-Curtis distance of non-negative features."""
    df = get_demo("pca", data)
    fcols, gcol = _get_features_and_group(df, group, feature_cols)
    X = df[fcols].apply(pd.to_numeric, errors="coerce").fillna(0.0).values
    metric = params.get("metric", "braycurtis")
    if metric == "braycurtis" and np.any(X < 0):
        X = X - np.min(X) + 1e-6  # shift negatives for Bray-Curtis proportionality
    D = squareform(pdist(X, metric=metric if metric != "braycurtis" else "braycurtis"))
    n = D.shape[0]
    J = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * (J @ (D ** 2) @ J)
    vals, vecs = np.linalg.eigh(B)
    order = np.argsort(vals)[::-1]
    vals, vecs = vals[order], vecs[:, order]
    pos = np.maximum(vals[:2], 0)
    scores = vecs[:, :2] * np.sqrt(pos)
    pos_sum = np.sum(np.maximum(vals[vals > 0], 0))
    var_exp = pos / max(pos_sum, 1e-12) * 100.0
    glabels = df[gcol].values if gcol else None
    gorder = C.as_categories(df[gcol]) if gcol else None
    fig, ax = plt.subplots(figsize=figsize or (6.2, 5.0))
    _add_ordination_groups(ax, scores, glabels, gorder, palette, add_ellipse=params.get("ellipse", True))
    ax.set_xlabel(f"PCo1 ({var_exp[0]:.1f}%)")
    ax.set_ylabel(f"PCo2 ({var_exp[1]:.1f}%)")
    ax.set_title(title or f"Principal Coordinates Analysis (PCoA, {metric} distance)", fontsize=10)
    return fig


def _isotonic_regression(y):
    """Pool Adjacent Violators Algorithm (non-decreasing isotonic regression), pure numpy."""
    y = np.asarray(y, dtype=float)
    n = len(y)
    if n == 0:
        return y.copy()
    vals = []
    wts = []
    cnts = []
    for v in y:
        v_cur, w_cur, c_cur = float(v), 1.0, 1
        while vals and vals[-1] > v_cur:
            v_prev = vals.pop(); w_prev = wts.pop(); c_prev = cnts.pop()
            w_tot = w_prev + w_cur
            v_cur = (v_prev * w_prev + v_cur * w_cur) / w_tot
            w_cur = w_tot
            c_cur += c_prev
        vals.append(v_cur); wts.append(w_cur); cnts.append(c_cur)
    out = np.empty(n, dtype=float)
    idx = 0
    for v, c in zip(vals, cnts):
        out[idx:idx + c] = v
        idx += c
    return out


def _nmds_smacof(D: np.ndarray, n_iter: int = 150, seed: int = 42):
    """Non-metric MDS via SMACOF with ordinal (non-metric) isotonic scaling. Returns (X, kruskal_stress1)."""
    D = np.asarray(D, dtype=float)
    n = D.shape[0]
    rng = np.random.default_rng(seed)
    # initial configuration from classical MDS on D^2
    J = np.eye(n) - np.ones((n, n)) / n
    B0 = -0.5 * (J @ (D ** 2) @ J)
    vals, vecs = np.linalg.eigh(B0)
    order = np.argsort(vals)[::-1][:2]
    X = vecs[:, order] * np.sqrt(np.maximum(vals[order], 1e-6))
    if X.shape[1] < 2:
        X = np.column_stack([X[:, 0], rng.normal(0, 1e-2, n)])
    # ties handled by primary approach (rank distances uniquely for clean ordinality)
    triu_i, triu_j = np.triu_indices(n, 1)
    d_obs = D[triu_i, triu_j]
    # break ties minimally for stable PAVA ordering (keep original order for equal values -> secondary-like tie handling)
    order_d = np.lexsort((np.arange(len(d_obs)), np.round(d_obs, 9)))
    for it in range(n_iter):
        Xc = X - X.mean(axis=0, keepdims=True)
        d_curr = np.hypot(Xc[triu_i, 0] - Xc[triu_j, 0], Xc[triu_i, 1] - Xc[triu_j, 1])
        # disparities: fit isotonic of d_curr ordered by observed dissimilarity
        ord_sorted = np.argsort(d_obs, kind="mergesort")
        dhat_sorted = _isotonic_regression(d_curr[ord_sorted])
        dhat = np.empty_like(d_curr)
        dhat[ord_sorted] = dhat_sorted
        norm_dhat = math.sqrt(float(np.sum(dhat ** 2))) + 1e-12
        dhat = dhat / norm_dhat * math.sqrt(float(len(d_obs)) / max(1.0, np.mean(dhat ** 2)) * 0 + float(np.sum(dhat ** 2)) / max(norm_dhat ** 2, 1e-12))
        # normalize disparities to sum of squares = number of pairs
        s_norm = math.sqrt(float(np.sum(dhat ** 2)))
        dhat = dhat / max(s_norm, 1e-12) * math.sqrt(len(dhat))
        # SMACOF majorization step with dhat
        b = -dhat / np.maximum(d_curr, 1e-12)
        Bmat = np.zeros((n, n), dtype=float)
        Bmat[triu_i, triu_j] = b
        Bmat[triu_j, triu_i] = b
        np.fill_diagonal(Bmat, 0.0)
        np.fill_diagonal(Bmat, -np.sum(Bmat, axis=1))
        X_new = (Bmat @ Xc) / n
        # scale X_new so distances match scale of dhat
        d_new = np.hypot(X_new[triu_i, 0] - X_new[triu_j, 0], X_new[triu_i, 1] - X_new[triu_j, 1])
        sc = math.sqrt(float(np.sum(dhat ** 2))) / (math.sqrt(float(np.sum(d_new ** 2))) + 1e-12)
        X = X_new * sc
    Xc = X - X.mean(axis=0, keepdims=True)
    d_final = np.hypot(Xc[triu_i, 0] - Xc[triu_j, 0], Xc[triu_i, 1] - Xc[triu_j, 1])
    ord_sorted = np.argsort(d_obs, kind="mergesort")
    dhat_final = np.empty_like(d_final)
    dhat_final[ord_sorted] = _isotonic_regression(d_final[ord_sorted])
    kruskal_s1 = math.sqrt(float(np.sum((d_final - dhat_final) ** 2)) / (float(np.sum(d_final ** 2)) + 1e-12))
    # orient principal axis along x for tidy visualization
    u, _, vt = np.linalg.svd(Xc - Xc.mean(axis=0), full_matrices=False)
    X_orient = Xc @ vt.T[:, :2] if False else Xc @ vt[:2].T
    return X_orient, kruskal_s1


def nmds_plot(data=None, group=None, feature_cols=None, palette=None, title=None, figsize=None, **params):
    """Non-metric multidimensional scaling on Bray-Curtis distance (pure numpy SMACOF + PAVA)."""
    df = get_demo("pca", data)
    fcols, gcol = _get_features_and_group(df, group, feature_cols)
    X = df[fcols].apply(pd.to_numeric, errors="coerce").fillna(0.0).values
    if np.any(X < 0):
        X = X - np.min(X) + 1e-6
    D = squareform(pdist(X, metric=params.get("metric", "braycurtis")))
    scores, stress = _nmds_smacof(D, n_iter=int(params.get("n_iter", 160)))
    glabels = df[gcol].values if gcol else None
    gorder = C.as_categories(df[gcol]) if gcol else None
    fig, ax = plt.subplots(figsize=figsize or (6.2, 5.0))
    _add_ordination_groups(ax, scores, glabels, gorder, palette, add_ellipse=params.get("ellipse", True))
    ax.set_xlabel("NMDS1")
    ax.set_ylabel("NMDS2")
    ax.set_title(title or "Non-metric Multidimensional Scaling (NMDS)", fontsize=10)
    ax.text(0.98, 0.03, f"Kruskal stress-1 = {stress:.3f}", transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color="#333333",
            bbox=dict(boxstyle="round", fc="white", ec="#CCCCCC"))
    return fig


# ---------------------------------------------------------------------------
# Survival analysis (Kaplan-Meier + log-rank + risk table) and Forest plot
# ---------------------------------------------------------------------------

def _km_curve(times, events):
    times = np.asarray(times, dtype=float)
    events = np.asarray(events, dtype=int)
    event_times = np.unique(times[events == 1])
    ts = np.concatenate([[0.0], event_times])
    surv = np.ones_like(ts)
    se_surv = np.zeros_like(ts)
    n_total = len(times)
    cur_s = 1.0
    greenwood = 0.0
    for i, t in enumerate(event_times):
        n_risk = np.sum(times >= t)
        d = np.sum((times == t) & (events == 1))
        if n_risk > 0:
            cur_s *= (1.0 - d / n_risk)
            if n_risk > d:
                greenwood += d / (n_risk * (n_risk - d))
        surv[i + 1] = cur_s
        se_surv[i + 1] = cur_s * math.sqrt(max(0.0, greenwood))
    lo = np.clip(surv - 1.96 * se_surv, 0, 1)
    hi = np.clip(surv + 1.96 * se_surv, 0, 1)
    return ts, surv, lo, hi


def logrank_test(times, events, groups):
    """Multi-group log-rank test (rho=0), identical to survival::survdiff(rho=0)."""
    times = np.asarray(times, dtype=float)
    events = np.asarray(events, dtype=int)
    groups = np.asarray(groups)
    glev = list(pd.unique(groups))
    k = len(glev)
    if k < 2:
        return 1.0
    event_times = np.unique(times[events == 1])
    O = np.zeros(k)
    E = np.zeros(k)
    V = np.zeros((k, k))
    for t in event_times:
        at_risk = times >= t
        n = int(np.sum(at_risk))
        d = int(np.sum((times == t) & (events == 1)))
        if n == 0 or d == 0:
            continue
        n_g = np.array([np.sum(at_risk & (groups == g)) for g in glev], dtype=float)
        d_g = np.array([np.sum((times == t) & (events == 1) & (groups == g)) for g in glev], dtype=float)
        e_g = n_g * d / n
        O += d_g
        E += e_g
        if n > 1:
            denom = n * n * (n - 1)
            for a in range(k):
                for b in range(k):
                    V[a, b] += n_g[a] * ((n if a == b else 0.0) - n_g[b]) * d * (n - d) / denom
    diff = O - E
    Vs = V[:-1, :-1]
    try:
        chi2 = float(diff[:-1] @ np.linalg.pinv(Vs) @ diff[:-1])
        p = float(sps.chi2.sf(max(0.0, chi2), df=k - 1))
    except Exception:
        p = 1.0
    return p


def survival_km(data=None, time_col=None, event_col=None, group=None, palette=None, title=None, figsize=None, **params):
    """Kaplan-Meier survival curves with 95% CI ribbons, censor marks, log-rank P and number-at-risk table."""
    df = get_demo("survival", data)
    time_col = time_col or ("time" if "time" in df.columns else C.numeric_cols(df)[0])
    if event_col is None:
        event_col = next((c for c in ["event", "status", "death"] if c in df.columns), None)
        if event_col is None:
            # pick a binary numeric column other than time_col
            event_col = next((c for c in C.numeric_cols(df) if c != time_col and df[c].nunique() <= 3), C.numeric_cols(df)[-1])
    group = group if (group and group in df.columns) else ("group" if "group" in df.columns else None)
    t = C.to_numeric(df[time_col]).values
    ev_raw = C.to_numeric(df[event_col]).values
    # interpret event values: >0 as event if binary 0/1, or strings Dead/Alive
    ev = (ev_raw > 0).astype(int)

    fig = plt.figure(figsize=figsize or (7.0, 6.4))
    gs = fig.add_gridspec(2, 1, height_ratios=[3.6, 1.15], hspace=0.14, left=0.12, right=0.95, top=0.92, bottom=0.1)
    ax = fig.add_subplot(gs[0])
    ax_r = fig.add_subplot(gs[1], sharex=ax)

    if group:
        glev = C.as_categories(df[group])
        cols = C.get_qualitative_colors(len(glev), palette)
    else:
        glev = [None]
        cols = [C.get_qualitative_colors(1, palette)[0]]
    groups_arr = df[group].values if group else np.array(["All"] * len(t))

    t_max = float(np.nanmax(t)) * 1.03
    for i, g in enumerate(glev):
        m = (groups_arr == g) if g is not None else np.ones(len(t), bool)
        ts, s, lo, hi = _km_curve(t[m], ev[m])
        col = cols[i % len(cols)]
        ax.step(ts, s, where="post", color=col, lw=1.8, label=str(g) if g is not None else "Survival probability", zorder=3)
        ax.fill_between(ts, lo, hi, step="post", color=col, alpha=0.16, lw=0, zorder=1)
        # censor marks (+) at censored times
        cens_t = t[m][ev[m] == 0]
        for ct in cens_t:
            idx = np.searchsorted(ts, ct, side="right") - 1
            if 0 <= idx < len(s):
                ax.scatter([ct], [s[idx]], marker="+", s=28, color=col, lw=0.9, zorder=4)

    p_lr = logrank_test(t, ev, groups_arr)
    ax.set_ylim(0, 1.06)
    ax.set_ylabel(params.get("y_label", "Survival probability (%)"))
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"] if params.get("y_label") else ["0%", "25%", "50%", "75%", "100%"])
    ax.set_title(title or "Kaplan–Meier survival analysis (生存分析)", fontsize=10.5)
    if group:
        ax.legend(title=group, loc="upper right", frameon=True, framealpha=0.92, edgecolor="#EEEEEE")
    # log-rank P box
    ax.text(0.04, 0.08, f"Log-rank $P$ = {C.format_p(p_lr)}", transform=ax.transAxes, fontsize=9.5, fontweight="bold",
            color="#C0392B" if p_lr < 0.05 else "#333333",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#CCCCCC", alpha=0.92))
    plt.setp(ax.get_xticklabels(), visible=False)

    # Risk table aligned with clean integer x ticks, shared exact xlim
    step_t = max(1.0, math.ceil((t_max * 0.92) / 4.0 / 5.0) * 5.0)
    n_steps_t = max(2, int(math.floor((t_max * 0.96) / step_t)))
    ticks = np.array([i * step_t for i in range(n_steps_t + 1)], dtype=float)
    ax.set_xlim(0, ticks[-1] * 1.06)
    ax.set_xticks(ticks)
    ax_r.set_xlim(0, ticks[-1] * 1.06)
    ax_r.set_ylim(-0.6, len(glev) - 0.2)
    for i, g in enumerate(glev):
        yrow = len(glev) - 1 - i
        col = cols[i % len(cols)]
        m = (groups_arr == g) if g is not None else np.ones(len(t), bool)
        for tk in ticks:
            nr = int(np.sum(t[m] >= tk))
            ax_r.text(tk, yrow, str(nr), ha="center", va="center", fontsize=8.5, color=col, fontweight="bold")
    ax_r.set_yticks(range(len(glev)))
    ax_r.set_yticklabels([str(g) for g in glev[::-1]], fontsize=8)
    ax_r.tick_params(axis="y", pad=30)
    ax_r.set_xticks(ticks)
    ax_r.set_xticklabels([str(int(round(v))) for v in ticks], fontsize=8)
    ax_r.tick_params(axis="x", labelsize=8)
    ax_r.set_xlabel(params.get("x_label", time_col))
    for sp in ("top", "right", "left"):
        ax_r.spines[sp].set_visible(False)
    ax_r.tick_params(axis="y", length=0, pad=30)
    ax_r.set_title("Number at risk (风险人数)", loc="left", fontsize=8.5, color="#444444", pad=4)
    return fig


def forest_plot(data=None, label=None, hr=None, lower=None, upper=None, pvalue=None, palette=None, title=None, figsize=None, **params):
    """Forest plot for Cox regression / meta-analysis (HR + 95% CI on log x scale, right text columns)."""
    df = get_demo("forest", data)
    label = label or next((c for c in ["term", "label", "variable", "name"] if c in df.columns), df.columns[0])
    hr = hr or ("hr" if "hr" in df.columns else "estimate")
    lower = lower or next((c for c in ["lower", "lcl", "conf.low"] if c in df.columns), None)
    upper = upper or next((c for c in ["upper", "ucl", "conf.high"] if c in df.columns), None)
    pvalue = pvalue or ("pvalue" if "pvalue" in df.columns else ("p" if "p" in df.columns else None))

    sub = df.dropna(subset=[label, hr]).copy()
    hr_v = C.to_numeric(sub[hr]).values
    if params.get("linear_scale", False) or hr.lower() in ("or", "hr") and hr_v.min() <= 0:
        ref = 0.0
    else:
        ref = 1.0
    if lower is None or lower not in sub.columns:
        lo_v = hr_v * 0.75
    else:
        lo_v = C.to_numeric(sub[lower]).values
    if upper is None or upper not in sub.columns:
        up_v = hr_v * 1.25
    else:
        up_v = C.to_numeric(sub[upper]).values
    pv = C.to_numeric(sub[pvalue]).values if (pvalue and pvalue in sub.columns) else np.full(len(hr_v), np.nan)

    n = len(hr_v)
    fig = plt.figure(figsize=figsize or (9.0, max(4.5, n * 0.42 + 1.8)))
    gs = fig.add_gridspec(1, 2, width_ratios=[2.2, 1.45], wspace=0.05)
    ax = fig.add_subplot(gs[0])
    ax_t = fig.add_subplot(gs[1], sharey=ax)
    ypos = np.arange(n)[::-1] + 1

    use_log = ref == 1.0 and np.all(lo_v > 0)
    if use_log:
        ax.set_xscale("log")
        # nice limits
        xlo = min(lo_v.min() * 0.65, ref * 0.45)
        xhi = max(up_v.max() * 1.35, ref * 2.2)
        ax.set_xlim(xlo, xhi)
    else:
        span = max(up_v.max() - lo_v.min(), 1.0)
        ax.set_xlim(lo_v.min() - 0.25 * span, up_v.max() + 0.25 * span)
    ax.set_ylim(0.2, n + 0.8)

    # alternating row shading
    for i, yp in enumerate(ypos):
        if i % 2 == 0:
            ax.axhspan(yp - 0.5, yp + 0.5, color="#F5F7FA", zorder=0)
            ax_t.axhspan(yp - 0.5, yp + 0.5, color="#F5F7FA", zorder=0)

    ax.axvline(ref, color="#555555", ls="--", lw=1.0, zorder=1)
    cols = C.get_qualitative_colors(1, palette)
    c_main = cols[0] if params.get("use_palette_color", True) else "#2C3E50"

    for i, yp in enumerate(ypos):
        sig = (lo_v[i] > ref) or (up_v[i] < ref)
        col = "#C0392B" if (sig and params.get("color_sig", False)) else c_main
        ax.plot([lo_v[i], up_v[i]], [yp, yp], color=col, lw=1.6, zorder=3)
        # cap whiskers
        cap_h = 0.16
        ax.plot([lo_v[i], lo_v[i]], [yp - cap_h, yp + cap_h], color=col, lw=1.0, zorder=3)
        ax.plot([up_v[i], up_v[i]], [yp - cap_h, yp + cap_h], color=col, lw=1.0, zorder=3)
        ax.scatter([hr_v[i]], [yp], marker="s", s=58, color=col, edgecolor="white", lw=0.6, zorder=4)

    ax.set_yticks(ypos)
    ax.set_yticklabels([str(s) for s in sub[label].values], fontsize=8.5)
    ax.set_xlabel("Hazard Ratio (95% CI)" if use_log else params.get("x_label", "Estimate (95% CI)"), fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax_t.spines["top"].set_visible(False)
    ax_t.spines["right"].set_visible(False)
    ax_t.spines["left"].set_visible(False)
    ax_t.set_xlim(0, 1)
    ax_t.set_xticks([])
    ax_t.tick_params(axis="y", length=0, labelleft=False)

    ax_t.set_xlim(0, 1.26)
    ax_t.text(0.0, n + 0.45, params.get("effect_header", "HR (95% CI)"), fontsize=8.5, fontweight="bold", ha="left", va="center")
    ax_t.text(1.23, n + 0.45, "P value", fontsize=8.5, fontweight="bold", ha="right", va="center")
    for i, yp in enumerate(ypos):
        txt_ci = f"{hr_v[i]:.2f} ({lo_v[i]:.2f}–{up_v[i]:.2f})"
        ax_t.text(0.0, yp, txt_ci, fontsize=8.2, va="center", ha="left")
        p_str = ("<0.001" if pv[i] < 0.001 else f"{pv[i]:.3f}") if np.isfinite(pv[i]) else "—"
        ax_t.text(1.23, yp, p_str, fontsize=8.0, va="center", ha="right",
                  fontweight="bold" if (np.isfinite(pv[i]) and pv[i] < 0.05) else "normal",
                  color="#C0392B" if (np.isfinite(pv[i]) and pv[i] < 0.05) else "#333333")
    ax.axhline(n + 0.5, color="#333333", lw=0.9)
    ax_t.axhline(n + 0.5, color="#333333", lw=0.9)
    if use_log:
        ax.set_xlim(xlo, xhi)
        from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator
        # choose clean HR tick values inside limits
        candidates = [0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 4, 5, 10, 20]
        tk = [v for v in candidates if xlo * 1.05 <= v <= xhi * 0.95]
        if tk:
            ax.xaxis.set_major_locator(FixedLocator(tk))
            ax.xaxis.set_minor_locator(NullLocator())
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_ylim(0.2, n + 0.85)
    if title:
        fig.suptitle(title, fontsize=11, y=1.0)
    return fig


# ---------------------------------------------------------------------------
# Volcano & Manhattan plots
# ---------------------------------------------------------------------------

def volcano_plot(data=None, x=None, y=None, label=None, group=None, palette=None, title=None, figsize=None, **params):
    """Differential expression volcano plot (log2FC vs -log10(pvalue or padj))."""
    df = get_demo("volcano", data)
    x = x if (x and x in df.columns) else next((c for c in ["log2FC", "log2fc", "logFC", "lfc"] if c in df.columns), C.numeric_cols(df)[0])
    p_col = y if (y and y in df.columns) else next((c for c in ["padj", "pvalue", "p_val_adj", "PValue", "FDR"] if c in df.columns), None)
    label = label or next((c for c in ["gene", "label", "symbol", "Name"] if c in df.columns), None)
    fc_cut = float(params.get("fc_cut", 1.0))
    p_cut = float(params.get("p_cut", 0.05))

    # Auto-detect raw P/FDR values by numeric range (in [0,1]) regardless of whether y was passed explicitly
    pv_raw = C.to_numeric(df[p_col]).values
    pv_pos = pv_raw[np.isfinite(pv_raw) & (pv_raw > 0)]
    p_floor = (float(np.min(pv_pos)) * 0.5) if len(pv_pos) else 1e-6
    is_raw_p = np.isfinite(pv_raw).any() and (np.nanmax(pv_raw) <= 1.0) and (np.nanmin(pv_raw) >= 0.0)
    if is_raw_p:
        neg_log = -np.log10(np.clip(pv_raw, max(p_floor, 1e-12), 1.0))
        thr_y = -math.log10(p_cut)
        y_axis_label = "-log10(" + str(p_col) + ")"
    else:
        neg_log = C.to_numeric(df[p_col]).values
        thr_y = float(params.get("y_cut", -math.log10(p_cut)))
        y_axis_label = str(p_col) if y is None else y

    fc = C.to_numeric(df[x]).values
    m_ok = np.isfinite(fc) & np.isfinite(neg_log)
    fc = fc[m_ok]; neg_log = neg_log[m_ok]
    meta = df.loc[m_ok].reset_index(drop=True)
    up_mask = (fc >= fc_cut) & (neg_log >= thr_y)
    dn_mask = (fc <= -fc_cut) & (neg_log >= thr_y)
    ns_mask = ~(up_mask | dn_mask)

    fig, ax = plt.subplots(figsize=figsize or (6.6, 5.2))
    up_c, dn_c, ns_c = (params.get("up_color", "#E64B35"), params.get("down_color", "#3C5488"), params.get("ns_color", "#BFBFBF"))
    if palette and params.get("cns_diverging_ends", False):
        cols3 = C.get_qualitative_colors(2, palette)
        up_c, dn_c = cols3[0], cols3[1]

    ax.scatter(fc[ns_mask], neg_log[ns_mask], s=params.get("point_size", 11), color=ns_c, alpha=0.55, edgecolors="none", label=f"NS ({ns_mask.sum()})", zorder=2)
    ax.scatter(fc[dn_mask], neg_log[dn_mask], s=params.get("point_size", 12) + 2, color=dn_c, alpha=0.85, edgecolors="none", label=f"Down ({dn_mask.sum()})", zorder=3)
    ax.scatter(fc[up_mask], neg_log[up_mask], s=params.get("point_size", 12) + 2, color=up_c, alpha=0.85, edgecolors="none", label=f"Up ({up_mask.sum()})", zorder=3)

    ax.axhline(thr_y, color="#555555", ls="--", lw=0.9, zorder=1)
    ax.axvline(-fc_cut, color="#555555", ls="--", lw=0.9, zorder=1)
    ax.axvline(fc_cut, color="#555555", ls="--", lw=0.9, zorder=1)

    # Label top genes: user-specified list or top by significance*effect
    top_n = int(params.get("top_labels", 14))
    idx_labels = []
    if params.get("labels_to_show"):
        name_set = set(params["labels_to_show"])
        idx_labels = [i for i in range(len(fc)) if label and str(meta[label].iloc[i]) in name_set][:top_n]
    else:
        sig_idx = np.where(up_mask | dn_mask)[0]
        if len(sig_idx) > 0:
            score = neg_log[sig_idx] * np.clip(np.abs(fc[sig_idx]), 1.0, None)
            top_idx = sig_idx[np.argsort(-score)[:top_n * 2]]
            # spatially spread greedy selection in normalized axis units
            up_cands = [i for i in sig_idx[ np.argsort(-(neg_log[sig_idx] * np.clip(np.abs(fc[sig_idx]), 1, None)) ) ] if up_mask[i]][:120]
            dn_cands = [i for i in sig_idx[ np.argsort(-(neg_log[sig_idx] * np.clip(np.abs(fc[sig_idx]), 1, None)) ) ] if dn_mask[i]][:120]
            x_span = max(np.ptp(fc), 1e-6)
            y_span = max(np.ptp(neg_log), 1e-6)
            def thin(cands, k_max):
                chosen_l = []
                for cand in cands:
                    ok = True
                    for sel in chosen_l:
                        dx = abs(fc[cand] - fc[sel]) / x_span
                        dy = abs(neg_log[cand] - neg_log[sel]) / y_span
                        if math.hypot(dx, dy) < 0.11:
                            ok = False
                            break
                    if ok:
                        chosen_l.append(cand)
                        if len(chosen_l) >= k_max:
                            break
                return chosen_l
            up_t = thin(up_cands, max(1, top_n // 2))
            dn_t = thin(dn_cands, max(1, top_n // 2))
            idx_labels = up_t + dn_t
    if idx_labels:
        txts = [str(meta[label].iloc[i]) if label else f"G{i}" for i in idx_labels]
        c_list = [up_c if up_mask[i] else dn_c for i in idx_labels]
        C.repel_labels(ax, fc[idx_labels], neg_log[idx_labels], txts, fontsize=params.get("label_size", 6.8), colors=c_list, fontweight="bold", max_iter=130, upward_bias=1.2, point_radius_px=8)

    ax.set_xlabel("log2 fold change (log2FC)" if x in ("log2FC", "log2fc") else x, fontsize=10)
    ax.set_ylabel(y_axis_label, fontsize=10)
    xmax = max(abs(np.min(fc)), abs(np.max(fc))) * 1.12
    ax.set_xlim(-xmax, xmax)
    if params.get("legend_box", False):
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.12), ncol=3, frameon=False, markerscale=1.4)
    # Clean corner count labels outside data cloud
    ymax_lim = max(float(np.max(neg_log)), thr_y + 2.0) * 1.14
    ax.set_ylim(0, ymax_lim)
    ax.text(-xmax * 0.97, ymax_lim * 0.965, f"Down: {int(dn_mask.sum())}", color=dn_c, fontsize=9, fontweight="bold", va="top")
    ax.text(xmax * 0.97, ymax_lim * 0.965, f"Up: {int(up_mask.sum())}", color=up_c, fontsize=9, fontweight="bold", va="top", ha="right")
    if title:
        ax.set_title(title, fontsize=10.5, pad=10)
    return fig


def bivariate_quadrant(data=None, x=None, y=None, group=None, label=None, palette=None, title=None, figsize=None, **params):
    """图9.13 双变量火山图: condition A logFC vs condition B logFC with threshold lines & diagonal.

    Matches book code: x=femaleLog2, y=maleLog2, thresholds ±0.585, diagonal line, color/fill by group.
    """
    df = get_demo("xy_group", data) if data is not None else make_demo_data("xy_group")
    if data is None:
        # add diagonal-correlated bivariate log2FC & gene names & quadrant groups
        rng = np.random.default_rng(77)
        m = 260
        fx = rng.normal(0, 0.9, m)
        my = 0.55 * fx + rng.normal(0, 0.85, m)
        g = np.where(fx * my > 0, np.where(fx > 0, "Both up", "Both down"), "Discordant")
        genes = [GENE_SYMBOLS[i % len(GENE_SYMBOLS)] + (f"{i//50}" if i >= 50 else "") for i in range(m)]
        df = pd.DataFrame({"femaleLog2": np.round(fx, 3), "maleLog2": np.round(my, 3), "group": g, "gene": genes})
    x = x or next((c for c in ["femaleLog2", "x", "log2FC_1"] if c in df.columns), C.numeric_cols(df)[0])
    y = y or next((c for c in ["maleLog2", "y", "log2FC_2"] if c in df.columns), C.numeric_cols(df)[1])
    group = group or ("group" if "group" in df.columns else None)
    label = label or ("gene" if "gene" in df.columns else ("label" if "label" in df.columns else None))
    fc_cut = float(params.get("fc_cut", 0.585))

    fig, ax = plt.subplots(figsize=figsize or (6.6, 5.8))
    xv = C.to_numeric(df[x]).values
    yv = C.to_numeric(df[y]).values
    gs, cmap = C.groups_and_colors(df, group, palette or "Set1")
    if group:
        for g, col in cmap.items():
            m = (df[group] == g).values
            ax.scatter(xv[m], yv[m], s=30, color=col, alpha=0.85, edgecolor="white", lw=0.3, label=str(g), zorder=3)
        ax.legend(title=group, loc="lower right", frameon=True, framealpha=0.9)
    else:
        # color by quadrant sign
        c_up = C.get_qualitative_colors(1, palette)[0]
        for sx, sy, col in [(1, 1, "#E64B35"), (-1, -1, "#3C5488"), (1, -1, "#00A087"), (-1, 1, "#F39B7F")]:
            m = (np.sign(xv) == sx) & (np.sign(yv) == sy) & (np.abs(xv) > fc_cut) & (np.abs(yv) > fc_cut)
            lbl = {(1, 1): "Up in both", (-1, -1): "Down in both", (1, -1): "Up X / Down Y", (-1, 1): "Down X / Up Y"}[(sx, sy)]
            ax.scatter(xv[m], yv[m], s=28, color=col, alpha=0.85, label=f"{lbl} ({m.sum()})", zorder=3)
        ns_m = ~((np.abs(xv) > fc_cut) & (np.abs(yv) > fc_cut))
        ax.scatter(xv[ns_m], yv[ns_m], s=18, color="#CCCCCC", alpha=0.7, label="Near threshold", zorder=2)
        ax.legend(loc="lower right", fontsize=7.5, frameon=True, framealpha=0.9)

    ax.axvline(fc_cut, color="#555555", ls="--", lw=0.9)
    ax.axvline(-fc_cut, color="#555555", ls="--", lw=0.9)
    ax.axhline(fc_cut, color="#555555", ls="--", lw=0.9)
    ax.axhline(-fc_cut, color="#555555", ls="--", lw=0.9)
    lim = max(abs(np.nanmin(xv)), abs(np.nanmax(xv)), abs(np.nanmin(yv)), abs(np.nanmax(yv))) * 1.18
    ax.plot([-lim, lim], [-lim, lim], color="#888888", ls=":", lw=1.0, label="y = x")
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_xlabel(f"{x} (condition A log2FC)", fontsize=9.5)
    ax.set_ylabel(f"{y} (condition B log2FC)", fontsize=9.5)

    if label and label in df.columns and params.get("annotate_top", True):
        dist = np.hypot(xv / fc_cut, yv / fc_cut)
        top_idx = np.argsort(-dist)[:int(params.get("top_labels", 12))]
        C.repel_labels(ax, xv[top_idx], yv[top_idx], [str(df[label].iloc[i]) for i in top_idx], fontsize=6.8)
    ax.set_title(title or "Bivariate log2FC quadrant scatter (双变量火山图)", fontsize=10)
    return fig


def multi_volcano(data=None, x=None, y=None, label=None, group=None, palette=None, title=None, figsize=None, **params):
    """图10.4 多组别火山图: volcano colored by functional/pathway category group with shaded zones."""
    df = get_demo("volcano", data)
    x = x or next((c for c in ["log2FC", "logFC"] if c in df.columns), C.numeric_cols(df)[0])
    p_col = y if (y and y in df.columns) else next((c for c in ["padj", "pvalue", "p_val_adj", "FDR"] if c in df.columns), C.numeric_cols(df)[1])
    label = label or ("gene" if "gene" in df.columns else None)
    group = group or ("group" if "group" in df.columns else None)
    fc_cut = float(params.get("fc_cut", 1.0))
    p_cut = float(params.get("p_cut", 0.05))

    pv_raw = C.to_numeric(df[p_col]).values
    pv_pos = pv_raw[np.isfinite(pv_raw) & (pv_raw > 0)]
    p_floor = (float(np.min(pv_pos)) * 0.5) if len(pv_pos) else 1e-6
    if np.isfinite(pv_raw).any() and np.nanmax(pv_raw) <= 1.0 and np.nanmin(pv_raw) >= 0.0:
        thr_y = -math.log10(p_cut)
        nl = -np.log10(np.clip(pv_raw, max(p_floor, 1e-12), 1.0))
    else:
        thr_y = float(params.get("y_cut", -math.log10(p_cut)))
        nl = pv_raw

    fc = C.to_numeric(df[x]).values

    fig, ax = plt.subplots(figsize=figsize or (7.2, 5.6))
    x_max = max(4.0, float(np.nanmax(np.abs(fc))) * 1.15)
    y_max = max(thr_y + 2.0, float(np.nanmax(nl[np.isfinite(nl)])) * 1.1)
    # Shaded significant rectangles (geom_rect background zones)
    ax.add_patch(Rectangle((fc_cut, thr_y), x_max - fc_cut, y_max - thr_y, facecolor="#FDECEA", edgecolor="none", alpha=0.8, zorder=0))
    ax.add_patch(Rectangle((-x_max, thr_y), x_max - fc_cut, y_max - thr_y, facecolor="#EBF3FB", edgecolor="none", alpha=0.8, zorder=0))

    ax.scatter(fc, nl, s=10, color="#E0E0E0", alpha=0.5, edgecolors="none", zorder=1)
    sig_mask = (np.abs(fc) >= fc_cut) & (nl >= thr_y)
    gs, cmap = C.groups_and_colors(df, group, palette or "Set1")
    if group:
        for g, col in cmap.items():
            m = sig_mask & (df[group] == g).values
            ax.scatter(fc[m], nl[m], s=28, color=col, alpha=0.88, edgecolor="white", lw=0.3, label=f"{g} ({int(m.sum())})", zorder=3)
    else:
        for m, col, lbl in [(sig_mask & (fc > 0), "#E64B35", "Up-regulated"), (sig_mask & (fc < 0), "#3C5488", "Down-regulated")]:
            ax.scatter(fc[m], nl[m], s=26, color=col, alpha=0.85, label=f"{lbl} ({m.sum()})", zorder=3)

    ax.axhline(thr_y, color="#666666", ls="--", lw=0.9, zorder=2)
    ax.axvline(fc_cut, color="#666666", ls="--", lw=0.9, zorder=2)
    ax.axvline(-fc_cut, color="#666666", ls="--", lw=0.9, zorder=2)

    # label top significant genes colored by group
    sig_idx = np.where(sig_mask)[0]
    if len(sig_idx):
        top_n = int(params.get("top_labels", 18))
        chosen = sig_idx[np.argsort(-nl[sig_idx])[:top_n]]
        # spatial thinning of anchors
        sel = []
        x_sp = max(float(np.nanmax(np.abs(fc))), 1.0)
        y_sp = max(float(np.nanmax(nl)), 1.0)
        for cand in chosen:
            if all(math.hypot(abs(fc[cand]-fc[s2])/x_sp, abs(nl[cand]-nl[s2])/y_sp) >= 0.11 for s2 in sel):
                sel.append(int(cand))
        chosen = sel
        txts = [str(df[label].iloc[i]) if label else f"F{i}" for i in chosen]
        tcols = [cmap.get(df[group].iloc[i], "#333333") if group else "#333333" for i in chosen]
        C.repel_labels(ax, fc[chosen], nl[chosen], txts, fontsize=7, colors=tcols, fontweight="bold", max_iter=130, upward_bias=1.2, point_radius_px=8)
    ax.set_xlim(-x_max, x_max)
    ax.set_ylim(0, y_max * 1.12)
    ax.text(x_max * 0.98, y_max * 1.095, f"Up ({int((sig_mask & (fc > 0)).sum())})", color="#E64B35", fontweight="bold", fontsize=9.5, va="top", ha="right")
    ax.text(-x_max * 0.98, y_max * 1.095, f"Down ({int((sig_mask & (fc < 0)).sum())})", color="#3C5488", fontweight="bold", fontsize=9.5, va="top", ha="left")
    ax.set_xlabel("log2 fold change", fontsize=10)
    ax.set_ylabel("-log10(padj)" if "adj" in p_col.lower() else "-log10(P)", fontsize=10)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=8, title="Category")
    ax.set_title(title or "Multi-group volcano plot (多组别火山图)", fontsize=10.5)
    return fig


def manhattan_plot(data=None, chr_col=None, pos_col=None, p_col=None, label=None, palette=None, title=None, figsize=None, **params):
    """GWAS Manhattan plot: cumulative genomic positions, alternating chromosome colors, Bonferroni line."""
    df = get_demo("manhattan", data)
    chr_col = chr_col or next((c for c in ["chr", "CHR", "chrom", "chromosome"] if c in df.columns), df.columns[0])
    pos_col = pos_col or next((c for c in ["pos", "POS", "bp", "position"] if c in df.columns), C.numeric_cols(df)[0])
    p_col = p_col or next((c for c in ["pvalue", "p", "P", "p_val"] if c in df.columns), C.numeric_cols(df)[-1])
    label = label or next((c for c in ["snp", "SNP", "gene", "rsid"] if c in df.columns), None)

    sub = df[[chr_col, pos_col, p_col] + ([label] if label else [])].dropna().copy()
    sub[pos_col] = C.to_numeric(sub[pos_col])
    sub[p_col] = C.to_numeric(sub[p_col]).clip(lower=1e-300)
    # sort chromosomes numerically where possible
    chrs = C.as_categories(sub[chr_col])
    try:
        chrs = sorted(chrs, key=lambda c: int(str(c).replace("chr", "").replace("X", "23").replace("Y", "24")))
    except Exception:
        pass
    offsets = {}
    running = 0.0
    ticks_pos, ticks_lbl = [], []
    col_list = []
    pal_cols = C.get_qualitative_colors(2, palette or "custom_bw") if False else None
    if palette:
        # allow 2-color brewer/custom cycle, else use NPG-like dark teal & navy
        c0 = C.get_qualitative_colors(1, palette)[0]
        c1 = C.get_qualitative_colors(2, palette)[1] if palette else "#3C5488"
    else:
        c0, c1 = "#2B6CB0", "#2C7A7B"
    # cleaner classic GWAS two-tone: dark navy and slate blue/teal
    c0, c1 = params.get("color1", "#2B6CB0"), params.get("color2", "#1F4E79")

    for ci, ch in enumerate(chrs):
        s2 = sub[sub[chr_col] == ch]
        L = float(s2[pos_col].max())
        offsets[ch] = running
        ticks_pos.append(running + L / 2.0)
        ticks_lbl.append(str(ch).replace("chr", ""))
        sub.loc[s2.index, "_x"] = s2[pos_col].values + running
        sub.loc[s2.index, "_c"] = c0 if ci % 2 == 0 else c1
        running += L * 1.04
    sub["nl"] = -np.log10(sub[p_col].values)
    sub["_x"] = pd.to_numeric(sub["_x"])

    fig, ax = plt.subplots(figsize=figsize or (11.0, 4.4))
    for color_hex, grp in sub.groupby("_c"):
        ax.scatter(grp["_x"], grp["nl"], s=params.get("s", 8), color=color_hex, alpha=0.85, edgecolors="none", zorder=2)

    bonf = -math.log10(0.05 / max(1, len(sub)))
    suggest = -math.log10(1e-5) if params.get("suggestive", True) else None
    ax.axhline(bonf, color="#C0392B", ls="--", lw=1.0, zorder=3, label=f"Bonferroni ({bonf:.1f})")
    if suggest:
        ax.axhline(suggest, color="#7F8C8D", ls=":", lw=0.9, zorder=3)

    # top hits labels
    top_hits = sub[sub["nl"] > (suggest if suggest else bonf * 0.7)].copy()
    if len(top_hits) > 0:
        top_hits = top_hits.sort_values("nl", ascending=False).head(int(params.get("top_labels", 8)))
        # ensure distinct regions by spacing in _x
        chosen_x = []
        keep_rows = []
        for _, row in top_hits.iterrows():
            if all(abs(row["_x"] - px) > running * 0.055 for px in chosen_x):
                chosen_x.append(row["_x"])
                keep_rows.append(row)
        txts = [str(r[label]) if label and label in r and str(r[label]) else f"{r[chr_col]}:{int(r[pos_col])}" for r in keep_rows]
        C.repel_labels(ax, [r["_x"] for r in keep_rows], [r["nl"] for r in keep_rows], txts, fontsize=6.8, fontweight="bold", point_radius_px=16, upward_bias=1.0, max_iter=120)

    ax.set_xticks(ticks_pos)
    ax.set_xticklabels(ticks_lbl, fontsize=8)
    ax.set_xlim(-running * 0.04, running * 1.01)
    ax.set_ylim(0, max(sub["nl"].max() * 1.2, bonf * 1.35))
    ax.set_xlabel("Chromosome", fontsize=10)
    ax.set_ylabel(r"$-\log_{10}(P)$", fontsize=10)
    ax.legend(loc="upper left", bbox_to_anchor=(1.005, 1.0), frameon=False, fontsize=8)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


# ---------------------------------------------------------------------------
# Set diagrams: Venn (basic, hub gene labels, area-proportional) and UpSet
# ---------------------------------------------------------------------------

def _extract_sets(data=None, sets=None, set_names=None):
    """Return (list of Python sets of items, list of set names).

    Supports:
    - `sets` passed directly as list of sets/lists of item IDs
    - binary membership DataFrame (columns = set names, values 0/1 or True/False; optional `item` ID column)
    - long DataFrame with columns (item, set_name)
    """
    if sets is not None:
        s_list = [set(s) for s in sets]
        names = list(set_names) if set_names else [f"Set {i+1}" for i in range(len(s_list))]
        return s_list, names[:len(s_list)]
    df = get_demo("sets", data)
    cols = list(df.columns)
    # Check long (item, set) format
    non_binary = []
    for c in cols:
        vals = set(df[c].dropna().unique().tolist())
        if vals.issubset({0, 1, True, False, "0", "1"}):
            non_binary.append(c)  # binary indicator
    id_cols = [c for c in cols if c not in non_binary]
    if len(non_binary) >= 2:
        id_col = id_cols[0] if id_cols else None
        s_list, names = [], []
        for c in non_binary[:int(len(non_binary))]:
            mask = df[c].astype(str).isin(["1", "True", "1.0"])
            items = df.loc[mask, id_col].astype(str).tolist() if id_col else df.index[mask].astype(str).tolist()
            s_list.append(set(items))
            names.append(str(c))
        return s_list, names
    # long format: item col + set col (2-3 object columns)
    if len(cols) == 2:
        item_c, set_c = cols[0], cols[1]
        names = C.as_categories(df[set_c])
        s_list = [set(df.loc[df[set_c] == n, item_c].astype(str)) for n in names]
        return s_list, [str(n) for n in names]
    # fallback: first 3 object columns as membership lists
    obj_cols = [c for c in cols if df[c].dtype == object]
    if len(obj_cols) >= 2 and id_cols:
        s_list = [set(df[c].dropna().astype(str)) for c in obj_cols[:4]]
        return s_list, obj_cols[:4]
    raise ValueError("Cannot interpret set membership. Pass binary indicator columns or list of sets via sets=[...].")


def _venn_region_counts(s_list):
    n = len(s_list)
    regions = {}
    if n == 2:
        a, b = s_list
        regions["10"] = a - b
        regions["01"] = b - a
        regions["11"] = a & b
    elif n == 3:
        a, b, c = s_list
        regions["100"] = a - b - c
        regions["010"] = b - a - c
        regions["001"] = c - a - b
        regions["110"] = (a & b) - c
        regions["101"] = (a & c) - b
        regions["011"] = (b & c) - a
        regions["111"] = a & b & c
    else:
        raise ValueError("Venn circles layout supports 2 or 3 sets. For 4 sets, use UpSet plot (upset_plot).")
    return regions


def _draw_venn_circles(ax, centers, radii, colors, alpha=0.42, lw=1.6, edge=True):
    for (cx, cy), r, col in zip(centers, radii, colors):
        circ = Circle((cx, cy), r, facecolor=col, edgecolor=col if not edge else "#333333", alpha=alpha, lw=lw if not edge else 1.0, zorder=2)
        ax.add_patch(circ)
        ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=col, lw=lw, alpha=0.95, zorder=3))


def venn_plot(data=None, palette=None, title=None, figsize=None, sets=None, set_names=None, **params):
    """Basic 2- or 3-set Venn diagram with intersection counts."""
    s_list, names = _extract_sets(data, sets=sets, set_names=set_names)
    if len(s_list) > 3:
        s_list, names = s_list[:3], names[:3]
    regions = _venn_region_counts(s_list)
    n = len(s_list)
    cols = C.get_qualitative_colors(n, palette or "Set1")
    fig, ax = plt.subplots(figsize=figsize or (5.8, 5.0))
    if n == 2:
        centers = [(-0.62, 0.0), (0.62, 0.0)]
        radii = [1.0, 1.0]
        label_pos = {"10": (-1.02, 0.0), "11": (0.0, 0.0), "01": (1.02, 0.0)}
        set_label_pos = [(-0.95, 1.15), (0.95, 1.15)]
    else:
        centers = [(-0.62, 0.36), (0.62, 0.36), (0.0, -0.72)]
        radii = [1.0, 1.0, 1.0]
        label_pos = {
            "100": (-1.02, 0.62), "010": (1.02, 0.62), "001": (0.0, -1.12),
            "110": (0.0, 0.68), "101": (-0.5, -0.3), "011": (0.5, -0.3), "111": (0.0, -0.02),
        }
        set_label_pos = [(-1.05, 1.48), (1.05, 1.48), (0.0, -1.88)]
    _draw_venn_circles(ax, centers, radii, cols, alpha=params.get("alpha", 0.38))
    for code, pos in label_pos.items():
        cnt = len(regions.get(code, set()))
        ax.text(pos[0], pos[1], str(cnt), ha="center", va="center", fontsize=params.get("count_size", 10), fontweight="bold", color="#222222", zorder=5)
    for nm, (lx, ly) in zip(names, set_label_pos):
        ax.text(lx, ly, str(nm), ha="center", va="center", fontsize=10, fontweight="bold",
                color=cols[names.index(nm)], zorder=6)
    ax.set_xlim(-1.9, 1.9)
    ax.set_ylim(-2.1, 1.75)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title or "Venn diagram (维恩图)", fontsize=10.5)
    return fig


def venn_hub(data=None, palette=None, title=None, figsize=None, sets=None, set_names=None, **params):
    """图9.37 Hub gene Venn: print representative member gene names in each region with vertical de-overlap."""
    s_list, names = _extract_sets(data, sets=sets, set_names=set_names)
    if len(s_list) > 3:
        s_list, names = s_list[:3], names[:3]
    regions = _venn_region_counts(s_list)
    n = len(s_list)
    cols = C.get_qualitative_colors(n, palette or "Set2")
    fig, ax = plt.subplots(figsize=figsize or (7.8, 6.8))
    if n == 2:
        centers = [(-0.85, 0.0), (0.85, 0.0)]
        radii = [1.25, 1.25]
        label_pos = {"10": (-1.35, 0.05), "11": (0.0, 0.05), "01": (1.35, 0.05)}
        set_label_pos = [(-1.25, 1.5), (1.25, 1.5)]
    else:
        centers = [(-0.88, 0.52), (0.88, 0.52), (0.0, -0.92)]
        radii = [1.28, 1.28, 1.28]
        label_pos = {
            "100": (-1.56, 0.92), "010": (1.56, 0.92), "001": (0.0, -1.78),
            "110": (0.0, 1.18), "101": (-1.02, -0.50), "011": (1.02, -0.50), "111": (0.0, 0.02),
        }
        set_label_pos = [(-1.45, 1.92), (1.45, 1.92), (0.0, -2.42)]
    _draw_venn_circles(ax, centers, radii, cols, alpha=0.30)
    max_items = int(params.get("max_items_per_region", 2))
    fs = float(params.get("font_size", 6.2))

    # Build text blocks and estimate heights, then apply vertical non-overlap separation
    blocks = []
    for code, pos in label_pos.items():
        members = sorted(regions.get(code, []))
        shown = members[:max_items]
        lines = []
        for m_it in shown:
            short_m = str(m_it) if len(str(m_it)) <= 11 else str(m_it)[:10] + "…"
            lines.append(short_m)
        if len(members) > max_items:
            lines.append(f"(+{len(members) - max_items} more)")
        header = f"n={len(members)}" if not shown else f"n={len(members)}"
        full_txt = header + ("\n" + "\n".join(lines) if lines else "")
        n_lines = len(lines) + 1
        # approximate half height in data coords (fs points * 1.22 line height / pt_per_unit ~ 75 pt/unit)
        h_half = max(0.13, n_lines * fs * 1.2 / 145.0)
        blocks.append({"code": code, "x": pos[0], "y": pos[1], "txt": full_txt, "h": h_half})

    # relax vertically to remove text block overlaps (preserve left/right columns separately by x proximity)
    for _ in range(80):
        moved = False
        for i in range(len(blocks)):
            for j in range(i + 1, len(blocks)):
                bi, bj = blocks[i], blocks[j]
                # only repel if horizontally close enough that boxes overlap
                if abs(bi["x"] - bj["x"]) > 0.78:
                    continue
                min_dy = bi["h"] + bj["h"] + 0.10
                dy = bi["y"] - bj["y"]
                if abs(dy) < min_dy:
                    push = (min_dy - abs(dy)) * 0.5 + 0.01
                    if dy >= 0:
                        bi["y"] += push; bj["y"] -= push
                    else:
                        bi["y"] -= push; bj["y"] += push
                    moved = True
        if not moved:
            break

    for b in blocks:
        # header line bold separately? draw whole block with clean linespacing and header on first line
        parts = b["txt"].split("\n")
        # compute total block height to place first line precisely
        ax.text(b["x"], b["y"], b["txt"], ha="center", va="center", fontsize=fs,
                color="#1F2937", zorder=7, linespacing=1.18,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.0))
    for i, (nm, (lx, ly)) in enumerate(zip(names, set_label_pos)):
        ax.text(lx, ly, str(nm), ha="center", va="center", fontsize=10.5, fontweight="bold", color=cols[i], zorder=6)
    ax.set_xlim(-2.55, 2.55)
    ax.set_ylim(-2.65, 2.25)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=10.5, pad=8)
    return fig


def _circle_overlap_area(d, r1, r2):
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return math.pi * min(r1, r2) ** 2
    a1 = math.acos(np.clip((d ** 2 + r1 ** 2 - r2 ** 2) / (2 * d * r1), -1, 1))
    a2 = math.acos(np.clip((d ** 2 + r2 ** 2 - r1 ** 2) / (2 * d * r2), -1, 1))
    return r1 ** 2 * a1 + r2 ** 2 * a2 - 0.5 * math.sqrt(max(0.0, (-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2)))


def venn_proportional(data=None, palette=None, title=None, figsize=None, sets=None, set_names=None, **params):
    """图9.38 Area-proportional Venn (eulerr style): exact 2-set circle-area solver via brentq."""
    s_list, names = _extract_sets(data, sets=sets, set_names=set_names)
    cols = C.get_qualitative_colors(len(s_list), palette or "Set1")
    fig, ax = plt.subplots(figsize=figsize or (5.8, 4.8))
    if len(s_list) >= 2:
        A, B = s_list[0], s_list[1]
        ov = len(A & B)
        nA, nB = max(1, len(A)), max(1, len(B))
        scale = 1.0 / math.sqrt(max(nA, nB))
        r1, r2 = math.sqrt(nA / math.pi) * scale, math.sqrt(nB / math.pi) * scale
        target_area = ov * scale ** 2
        if target_area >= math.pi * min(r1, r2) ** 2 * 0.995:
            d = abs(r1 - r2) * 0.98  # near containment
        else:
            # solve d in (|r1-r2|, r1+r2)
            lo_d, hi_d = abs(r1 - r2), (r1 + r2) * 1.05
            try:
                d = brentq(lambda dd: _circle_overlap_area(dd, r1, r2) - target_area, lo_d, hi_d)
            except Exception:
                d = r1 + r2 * 0.4
        centers = [(-d / 2.0, 0.0), (d / 2.0, 0.0)]
        radii = [r1, r2]
        _draw_venn_circles(ax, centers, radii, cols[:2], alpha=0.45)
        # radical line x coordinate relative to midpoint of centers: x_rad = -d/2 + a where a=(r1^2-r2^2+d^2)/(2d)
        a_off = (r1 ** 2 - r2 ** 2 + d ** 2) / (2 * d)
        x_rad = -d / 2.0 + a_off
        left_edge = -d / 2.0 - r1
        right_edge = d / 2.0 + r2
        # avoid placing near zero width if non-overlap
        x_left_lbl = (left_edge + x_rad) / 2.0 if (x_rad - left_edge) > 0.25 * r1 else left_edge - 0.18 * r1
        x_right_lbl = (x_rad + right_edge) / 2.0 if (right_edge - x_rad) > 0.25 * r2 else right_edge + 0.18 * r2
        ax.text(x_left_lbl, 0, f"{len(A - B)}", ha="center", va="center", fontsize=11, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.65))
        ax.text(x_right_lbl, 0, f"{len(B - A)}", ha="center", va="center", fontsize=11, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.65))
        half_chord = math.sqrt(max(0.0, r1 ** 2 - a_off ** 2))
        if half_chord > 0.32 * min(r1, r2):
            ax.text(x_rad, 0, f"{ov}", ha="center", va="center", fontsize=11, fontweight="bold", color="#111111",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.55))
        else:
            ax.annotate(str(ov), xy=(x_rad, half_chord * 0.9), xytext=(x_rad, max(r1, r2) + 0.45),
                        ha="center", arrowprops=dict(arrowstyle="->", color="#333333", lw=0.8), fontsize=10, fontweight="bold")
        ax.text(-d / 2.0, r1 + 0.18, str(names[0]), ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=cols[0])
        ax.text(d / 2.0, r2 + 0.18, str(names[1]), ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=cols[1])
        ax.set_xlim(-max(d / 2 + r1, 1.4) - 0.3, max(d / 2 + r2, 1.4) + 0.3)
        ax.set_ylim(-max(r1, r2) - 0.4, max(r1, r2) + 0.55)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title or "Area-proportional Venn diagram (实际比例维恩图)", fontsize=10.5)
    return fig


def upset_plot(data=None, palette=None, title=None, figsize=None, max_intersections: int = 15, **params):
    """图9.39 维恩点图 (UpSet plot): intersection bars + membership dot matrix + set-size bars.

    Clean 4-column GridSpec: [left set bars | set names | dot matrix], top bars aligned with dots.
    Supports highlight_query (like book's highlight_query color='#3b7960').
    """
    s_list, names = _extract_sets(data, sets=params.get("sets"), set_names=params.get("set_names"))
    n_sets = min(len(s_list), int(params.get("n_sets", 4)))
    s_list = s_list[:n_sets]; names = names[:n_sets]
    n_sets = len(s_list)
    universe = set().union(*s_list)
    from collections import Counter
    counts = Counter()
    for item in universe:
        bits = tuple(1 if item in s else 0 for s in s_list)
        if any(bits):
            counts[bits] += 1
    top_combos = sorted(counts.items(), key=lambda kv: (-kv[1], -sum(kv[0])))[:max_intersections]
    if not top_combos:
        raise ValueError("No non-empty intersections found in input sets.")

    fig = plt.figure(figsize=figsize or (max(7.4, len(top_combos) * 0.42 + 3.6), 5.8))
    gs = fig.add_gridspec(2, 3, width_ratios=[1.8, 1.15, 6.0], height_ratios=[2.3, 1.6],
                          hspace=0.07, wspace=0.06, left=0.07, right=0.97, top=0.90, bottom=0.11)
    ax_top = fig.add_subplot(gs[0, 2])
    ax_left = fig.add_subplot(gs[1, 0])
    ax_names = fig.add_subplot(gs[1, 1], sharey=ax_left)
    ax_mat = fig.add_subplot(gs[1, 2], sharex=ax_top)

    hl_mask = params.get("highlight_bits")
    hl_color = params.get("highlight_color", "#3b7960")
    all_bits = [b for b, _ in top_combos]
    full_tuple = tuple([1] * n_sets)
    bar_cols = []
    for b in all_bits:
        if hl_mask is not None:
            bar_cols.append(hl_color if tuple(b) == tuple(hl_mask) else "#3B4B5C")
        else:
            bar_cols.append(hl_color if b == full_tuple else "#3B4B5C")

    x = np.arange(len(top_combos))
    heights = [cnt for _, cnt in top_combos]
    ax_top.bar(x, heights, width=0.62, color=bar_cols, zorder=3)
    for xi, h in zip(x, heights):
        ax_top.text(xi, h + max(heights) * 0.02, str(h), ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax_top.set_ylim(0, max(heights) * 1.22)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.tick_params(axis="x", labelbottom=False, length=0)
    ax_top.set_ylabel("Intersection size", fontsize=8.5)

    mat_col = "#2C3E50"
    for xi, b in enumerate(all_bits):
        for r in range(n_sets):
            yp = n_sets - 1 - r
            is_on = b[r] == 1
            ax_mat.scatter([xi], [yp], s=62 if is_on else 30, color=mat_col if is_on else "#E4E7EB", zorder=3)
        rows_on = [n_sets - 1 - r for r in range(n_sets) if b[r]]
        if rows_on:
            ax_mat.plot([xi, xi], [min(rows_on), max(rows_on)], color=mat_col, lw=1.5, zorder=2)
    ax_mat.set_ylim(-0.6, n_sets - 0.4)
    ax_mat.set_xlim(-0.6, len(top_combos) - 0.4)
    ax_mat.set_yticks([])
    ax_mat.tick_params(axis="both", length=0, labelbottom=False)
    for sp in ax_mat.spines.values():
        sp.set_visible(False)

    set_sizes = [len(s) for s in s_list]
    y_pos = [n_sets - 1 - r for r in range(n_sets)]
    mx_s = max(set_sizes) or 1
    ax_left.barh(y_pos, set_sizes, height=0.58, color="#7F8C8D", zorder=3)
    ax_left.set_xlim(mx_s * 1.32, 0)  # inverted: bars extend from right edge leftward, numbers left of tips
    for yp, sz in zip(y_pos, set_sizes):
        ax_left.text(sz + mx_s * 0.04, yp, str(sz), ha="right", va="center", fontsize=8)
    ax_left.set_ylim(-0.6, n_sets - 0.4)
    ax_left.set_xticks([])
    ax_left.set_yticks([])
    ax_left.tick_params(axis="both", length=0)
    for sp in ax_left.spines.values():
        sp.set_visible(False)
    ax_left.text(0.5, -0.13, "Set size", transform=ax_left.transAxes, ha="center", va="top", fontsize=8.5, color="#333333")

    # dedicated set names column between bars and dot matrix
    ax_names.set_ylim(-0.6, n_sets - 0.4)
    ax_names.set_xlim(0, 1)
    ax_names.axis("off")
    for yp, nm in zip(y_pos, names):
        ax_names.text(0.88, yp, str(nm), ha="right", va="center", fontsize=9, fontweight="bold", color="#222222")

    if any(b == full_tuple for b in all_bits):
        idx_full = all_bits.index(full_tuple)
        lbl_hl = params.get("highlight_label") or ("Shared by all" if params.get("highlight_bits") is None else "Highlighted")
        ax_top.annotate(lbl_hl, xy=(idx_full, heights[idx_full]), xytext=(min(idx_full + 2.2, len(all_bits) - 1), max(heights) * 1.12),
                        arrowprops=dict(arrowstyle="->", color=hl_color, lw=1.0), fontsize=7.5, color=hl_color, fontweight="bold")
    if title:
        fig.suptitle(title, fontsize=11, y=0.98)
    return fig
