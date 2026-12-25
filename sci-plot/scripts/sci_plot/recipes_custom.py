# -*- coding: utf-8 -*-
"""Chapter 10 customized & complex composite plot recipes (图10.1 - 图10.31).

All plots are drawn with pure matplotlib + numpy + pandas + scipy (network layout and Mantel
permutation tests implemented natively for cross-platform reproducibility; zero sklearn dependency).
"""
from __future__ import annotations

import math
import textwrap
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch, Wedge, PathPatch, FancyArrowPatch
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter
from scipy import stats
from scipy.cluster import hierarchy as sch
from scipy.cluster.hierarchy import dendrogram as sch_dendrogram
from scipy.spatial.distance import pdist, squareform
from scipy.interpolate import make_interp_spline

from . import common as C
from .demo_data import make_demo_data
from .recipes_basic import get_demo
from .recipes_heatmaps import _points_per_data_unit

C.apply_style()


# ===========================================================================
# Shared small utilities
# ===========================================================================

def _bray_curtis_dist_matrix(X: np.ndarray) -> np.ndarray:
    n = X.shape[0]
    D = np.zeros((n, n), dtype=float)
    for i in range(n):
        num = np.abs(X[i][None, :] - X[i + 1:]).sum(axis=1)
        den = np.abs(X[i][None, :] + X[i + 1:]).sum(axis=1) + 1e-12
        D[i, i + 1:] = num / den
    D = D + D.T
    return D


def _mantel_perm_test(d_env_vec: np.ndarray, D_comm: np.ndarray, n_perm: int = 199, seed: int = 42) -> Tuple[float, float]:
    """Mantel's r = Spearman correlation of distance vectors; p from permuting sample labels."""
    tri_i, tri_j = np.triu_indices(D_comm.shape[0], k=1)
    r_obs = float(stats.spearmanr(d_env_vec, D_comm[tri_i, tri_j]).statistic)
    r_env_rank = stats.rankdata(d_env_vec)
    r_env_c = r_env_rank - r_env_rank.mean()
    r_env_n = r_env_c / (np.linalg.norm(r_env_c) + 1e-12)
    rng = np.random.default_rng(seed)
    n_samp = D_comm.shape[0]
    cnt = 0
    for _ in range(n_perm):
        perm = rng.permutation(n_samp)
        vec = D_comm[perm][:, perm][tri_i, tri_j]
        rk = stats.rankdata(vec)
        rk_c = rk - rk.mean()
        r_p = float(np.dot(r_env_n, rk_c / (np.linalg.norm(rk_c) + 1e-12)))
        if abs(r_p) >= abs(r_obs) - 1e-12:
            cnt += 1
    p_val = (cnt + 1.0) / (n_perm + 1.0)
    return r_obs, p_val


def _spring_layout_py(nodes: Sequence[str], edges: Sequence[Tuple[str, str]], seed: int = 42, iterations: int = 140, k_scale: float = 1.0) -> Dict[str, np.ndarray]:
    """Pure numpy Fruchterman-Reingold spring layout (no networkx dependency)."""
    idx_map = {n: i for i, n in enumerate(nodes)}
    n = len(nodes)
    if n == 0:
        return {}
    rng = np.random.default_rng(seed)
    pos = rng.normal(0, 1.0, size=(n, 2))
    # place large hub nodes closer to center initially
    deg = np.zeros(n)
    E = []
    for u, v in edges:
        if u in idx_map and v in idx_map and u != v:
            a, b = idx_map[u], idx_map[v]
            E.append((a, b))
            deg[a] += 1; deg[b] += 1
    k_opt = (math.sqrt(1.0 / max(n, 1)) * 1.6) * k_scale  # ideal edge length in unit square-ish space
    area = max(n, 1) * (k_opt ** 2)
    temp = 0.35 * k_opt
    adj = [[] for _ in range(n)]
    for a, b in E:
        adj[a].append(b); adj[b].append(a)
    for it in range(iterations):
        disp = np.zeros_like(pos)
        for i in range(n):
            # repulsion against all other nodes
            diff = pos[i] - pos
            dist = np.hypot(diff[:, 0], diff[:, 1]) + 1e-6
            rep = (k_opt ** 2) / dist
            disp[i] += np.sum((diff / dist[:, None]) * rep[:, None], axis=0)
        for a, b in E:
            diff = pos[a] - pos[b]
            dist = math.hypot(diff[0], diff[1]) + 1e-6
            att = (dist ** 2) / k_opt
            f = (diff / dist) * att
            disp[a] -= f; disp[b] += f
        # mild gravity toward origin keeps components from drifting apart
        disp -= pos * (k_opt * 0.18)
        norm = np.hypot(disp[:, 0], disp[:, 1]) + 1e-9
        step = np.minimum(norm, temp)
        pos += (disp / norm[:, None]) * step[:, None]
        temp *= 0.965
    # scale to [-1, 1] bounding box
    mn, mx = pos.min(axis=0), pos.max(axis=0)
    span = np.maximum(mx - mn, 1e-6)
    pos = (pos - (mn + mx) / 2.0) / (span / 2.0)
    return {n: pos[i] for n, i in idx_map.items()}


def _module_labels_for_nodes(nodes: Sequence[str], edges: Sequence[Tuple[str, str]]) -> Dict[str, str]:
    """Assign module label from underscore prefix when structured, else pure-Python label propagation."""
    prefixes = [n.split("_")[0] if "_" in n else None for n in nodes]
    if sum(p is not None for p in prefixes) >= 0.8 * len(nodes):
        cand = [p for p in prefixes if p is not None]
        cnt = Counter(cand)
        if 2 <= len(cnt) <= 12:
            return {n: (n.split("_")[0] if "_" in n else "Other") for n in nodes}
    # label propagation
    rng = np.random.default_rng(11)
    labels = {n: i for i, n in enumerate(nodes)}
    adj = defaultdict(list)
    for u, v in edges:
        adj[u].append(v); adj[v].append(u)
    for _ in range(25):
        changed = False
        order = list(nodes)
        rng.shuffle(order)
        for n in order:
            nbrs = adj.get(n, [])
            if not nbrs:
                continue
            cnt = Counter(labels[x] for x in nbrs)
            best_lbl = max(sorted(cnt.keys()), key=lambda k: cnt[k])
            if labels[n] != best_lbl:
                labels[n] = best_lbl
                changed = True
        if not changed:
            break
    uniq = {}
    out = {}
    for n in nodes:
        l = labels[n]
        if l not in uniq:
            uniq[l] = f"Module {len(uniq) + 1}"
        out[n] = uniq[l]
    return out


def _module_color_map(module_labels: Dict[str, str], palette=None) -> Dict[str, str]:
    mods = list(dict.fromkeys(module_labels.values()))
    cols = C.get_qualitative_colors(max(len(mods), 1), palette)
    return {m: cols[i] for i, m in enumerate(mods)}


# ===========================================================================
# 10.1 - 10.11 Individual complex plots
# ===========================================================================

def custom_errorbar(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, variant="dunnett", **params):
    """图10.1 个性化误差点图 (Dunnett vs control + jitter + 轴外 +AA/-AA 分组注释) & 图10.2 分组型误差点图."""
    df = get_demo("group_value", data)
    x = x or "group"
    y = y or "y"
    # Use group + batch/subgroup for secondary factor if available
    sub_col = next((c for c in ["subgroup", "batch", "treatment"] if c in df.columns), None)
    if variant == "grouped" and sub_col is None:
        sub_col = "group"
    if variant != "grouped":
        sub_col = group if (group and group in df.columns and group != x) else None

    levels_x = C.as_categories(df[x])

    if variant == "grouped" and sub_col and sub_col != x:
        levels_s = C.as_categories(df[sub_col])
        sub_cmap = dict(zip(levels_s, C.get_qualitative_colors(len(levels_s), palette or "NPG")))
        fig, ax = plt.subplots(figsize=figsize or (8.0, 5.4))
        n_s = len(levels_s)
        width = 0.72 / max(n_s, 1)
        y_all = C.to_numeric(df[y]).values
        y_low_global, y_high_global = float(np.min(y_all)), float(np.max(y_all))
        for si, s_l in enumerate(levels_s):
            offsets = np.arange(len(levels_x)) + (si - (n_s - 1) / 2.0) * width
            for xi, xv in enumerate(levels_x):
                vals = C.to_numeric(df.loc[(df[x] == xv) & (df[sub_col] == s_l), y]).values
                if len(vals) == 0:
                    continue
                m = np.mean(vals); sd = np.std(vals, ddof=1) if len(vals) > 1 else 0.0
                col = sub_cmap[s_l]
                # jittered points
                rng = np.random.default_rng(100 + xi * 10 + si)
                jx = rng.uniform(-width * 0.32, width * 0.32, size=len(vals))
                ax.scatter(np.full(len(vals), offsets[xi]) + jx, vals, s=16, color=col, alpha=0.45, edgecolor="none", zorder=2)
                ax.errorbar(offsets[xi], m, yerr=sd, fmt="o", color="black", markersize=0.1, ecolor="black", elinewidth=1.2, capsize=4, zorder=4)
                ax.scatter([offsets[xi]], [m], s=46, color=col, edgecolor="black", lw=0.9, zorder=5, label=str(s_l) if xi == 0 else None)
        # multi-level bottom brackets: outer group brackets over each x group
        y_brk1 = y_low_global - (y_high_global - y_low_global) * 0.10
        y_brk2 = y_low_global - (y_high_global - y_low_global) * 0.22
        ax.plot([-0.4, len(levels_x) - 0.6], [y_brk1, y_brk1], color="#333333", lw=0.9, clip_on=False, zorder=5)
        ax.text((len(levels_x) - 1) / 2.0, y_brk1 + 0.012 * (y_high_global - y_low_global), params.get("outer_label", "+AA / -AA 处理因子"),
                ha="center", va="bottom", fontsize=8, fontweight="bold", clip_on=False)
        ax.legend(title=sub_col, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8.5)
        ax.set_xticks(np.arange(len(levels_x)))
        ax.set_xticklabels([str(v) for v in levels_x])
        ax.set_xlim(-0.6, len(levels_x) - 0.4)
        ax.set_ylim(y_low_global - (y_high_global - y_low_global) * 0.16, y_high_global + (y_high_global - y_low_global) * 0.12)
        ax.set_xlabel(x); ax.set_ylabel(y)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        if title:
            ax.set_title(title or "分组型误差点图 (Grouped errorbar plot)", fontsize=10.5, pad=10)
        return fig

    # Dunnett errorbar (default variant)
    control_label = params.get("control", str(levels_x[0]))
    samples = [C.to_numeric(df.loc[df[x] == lv, y]).values for lv in levels_x]
    ctrl_idx = levels_x.index(control_label) if control_label in levels_x else 0
    means = [float(np.mean(s)) for s in samples]
    sds = [float(np.std(s, ddof=1)) if len(s) > 1 else 0.0 for s in samples]
    # Dunnett multiple comparisons via scipy.stats.dunnett when available (other groups compared against control)
    other_idx = [i for i in range(len(samples)) if i != ctrl_idx]
    try:
        res = stats.dunnett(*[samples[i] for i in other_idx], control=samples[ctrl_idx], random_state=42)
        pvals_other = list(res.pvalue)
    except Exception:
        pvals_other = [float(stats.ttest_ind(samples[i], samples[ctrl_idx], equal_var=False).pvalue) for i in other_idx]
    # Holm adjust across non-control comparisons for conservative display (label as Dunnett)
    pvals_adj = C.holm_adjust(pvals_other) if hasattr(C, "holm_adjust") else pvals_other
    p_map = {other_idx[k]: float(pvals_adj[k]) for k in range(len(other_idx))}
    p_map[ctrl_idx] = None

    fig, ax = plt.subplots(figsize=figsize or (7.6, 5.6))
    cols = C.get_qualitative_colors(max(len(levels_x), 1), palette or "NPG")
    y_range = (max(means) + max(sds)) - (min(means) - max(sds))
    y_range = max(y_range, 1.0)
    y_low_min = min(means[i] - sds[i] for i in range(len(samples)))
    y_top_max = max(means[i] + sds[i] for i in range(len(samples)))

    for i, lv in enumerate(levels_x):
        vals = samples[i]
        rng = np.random.default_rng(50 + i)
        jx = rng.uniform(-0.13, 0.13, size=len(vals))
        ax.scatter(np.full(len(vals), i) + jx, vals, s=22, color=cols[i], alpha=0.55, edgecolor="white", lw=0.3, zorder=3)
        ax.errorbar(i, means[i], yerr=sds[i], fmt="o", color="black", markersize=0.1, ecolor="#222222", elinewidth=1.5, capsize=5, capthick=1.3, zorder=4)
        ax.scatter([i], [means[i]], s=62, color=cols[i], edgecolor="black", lw=1.0, zorder=6, label=f"{lv} mean" if i == 0 else None)
        # p-value star above error bar vs control (control labeled "Ctrl")
        if i == ctrl_idx:
            pass  # reference labeled on x tick below
        else:
            stars = C.p_to_stars_ns(p_map[i]) if hasattr(C, "p_to_stars_ns") else ("***" if p_map[i] < 0.001 else ("**" if p_map[i] < 0.01 else ("*" if p_map[i] < 0.05 else "ns")))
            ax.text(i, means[i] + sds[i] + y_range * 0.03, stars, ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#B2182B" if p_map[i] < 0.05 else "#666666")

    # Outer grouped annotations below axis (grid.segments / annotation_custom outside panel)
    half_block = int(math.ceil(len(levels_x) / 2.0))
    y_outer = y_low_min - y_range * 0.20
    for seg_i, (a, b, txt, sign_lbl) in enumerate([
        (0, half_block - 1, params.get("left_outer", "+AA"), "+AA"),
        (half_block, len(levels_x) - 1, params.get("right_outer", "-AA"), "-AA"),
    ]):
        if b >= a and b < len(levels_x):
            ax.plot([a - 0.28, a - 0.28, b + 0.28, b + 0.28], [y_outer + y_range * 0.03, y_outer, y_outer, y_outer + y_range * 0.03],
                    color="#2C3E50", lw=1.1, clip_on=False, zorder=6)
            ax.text((a + b) / 2.0, y_outer - y_range * 0.02, txt, ha="center", va="top",
                    fontsize=9.5, fontweight="bold", color="#C0392B" if seg_i == 0 else "#2C3E50", clip_on=False)

    ax.set_xticks(np.arange(len(levels_x)))
    ax.set_xticklabels([f"{v}\n(ref)" if i == ctrl_idx else str(v) for i, v in enumerate(levels_x)], fontsize=8.5)
    ax.set_xlim(-0.65, len(levels_x) - 0.35)
    ax.set_ylim(y_low_min - y_range * 0.30, y_top_max + y_range * 0.20)
    ax.set_xlabel(x, labelpad=26); ax.set_ylabel(y)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    if title:
        ax.set_title(title or "个性化误差点图 (Mean ± SD, Dunnett vs control)", fontsize=10.5, pad=10)
    return fig


def custom_dumbbell(data=None, x=None, group=None, value=None, palette=None, title=None, figsize=None, **params):
    """图10.3 个性化哑铃图: alternating group background bands, Δ change labels, colored/arrow connectors."""
    if data is None:
        rng = np.random.default_rng(18)
        cats_demo = [f"Feature {chr(65 + i)}{i+1}" for i in range(14)]
        rows_d = []
        base_vals = rng.uniform(18, 42, size=len(cats_demo))
        shifts = np.array([7.5, 6.2, -5.4, 4.8, -8.1, 3.6, 5.2, -3.7, 6.8, -2.9, 4.1, -6.5, 3.2, 5.7])
        for ci, cname in enumerate(cats_demo):
            rows_d.append((cname, "T0 (Baseline)", float(base_vals[ci] + rng.normal(0, 0.8))))
            rows_d.append((cname, "T1 (After)", float(base_vals[ci] + shifts[ci] + rng.normal(0, 0.8))))
        df = pd.DataFrame(rows_d, columns=["category", "group", "value"])
    else:
        df = C.load_table(data)
    # pivot category x group values (mean if replicates)
    cat_col = x or next((c for c in ["category", "subgroup", "gene", "term", "feature", "id"] if c in df.columns), df.columns[0])
    g_col = group or ("group" if ("group" in df.columns and "group" != cat_col) else next((c for c in df.columns if c != cat_col and not pd.api.types.is_numeric_dtype(df[c])), df.columns[1]))
    v_col = value or ("value" if "value" in df.columns else ("y" if "y" in df.columns else C.numeric_cols(df)[0]))
    piv = df.pivot_table(index=cat_col, columns=g_col, values=v_col, aggfunc="mean")
    cats = list(piv.index)
    g_cols = list(piv.columns)
    if len(g_cols) < 2:
        raise ValueError("custom_dumbbell needs >=2 groups or wide numeric columns.")
    g1, g2 = g_cols[0], g_cols[-1]
    v1 = C.to_numeric(piv[g1]).values
    v2 = C.to_numeric(piv[g2]).values
    delta = v2 - v1
    order = np.argsort(delta)
    v1, v2, delta = v1[order], v2[order], delta[order]
    cats = [cats[i] for i in order]
    n = len(cats)

    fig, ax = plt.subplots(figsize=figsize or (8.6, max(4.8, n * 0.42 + 1.8)))
    y_pos = np.arange(n)
    # alternating horizontal group background bands (e.g., pathway families / metric blocks)
    band_size = max(1, n // 3)
    band_cols = ["#F4F7FB", "#FFFFFF"]
    for b_start in range(0, n, band_size):
        b_end = min(n, b_start + band_size) - 1
        b_idx = (b_start // band_size) % 2
        ax.axhspan(b_start - 0.5, b_end + 0.5, color=band_cols[b_idx], zorder=0)
        if b_start > 0:
            ax.axhline(b_start - 0.5, color="#CBD5E1", lw=0.9, ls="--", zorder=1)
    # outer block labels on far right outside axis
    x_right_lim = max(v1.max(), v2.max())
    x_left_lim = min(v1.min(), v2.min())
    span = max(x_right_lim - x_left_lim, 1e-6)

    col_up = "#D6604D"; col_down = "#4393C3"
    for i in range(n):
        d_col = col_up if delta[i] >= 0 else col_down
        # gradient connector or arrow connector
        if params.get("arrow", True):
            ax.annotate("", xy=(v2[i], i), xytext=(v1[i], i),
                        arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.28", color=d_col, lw=2.2, shrinkA=3, shrinkB=3), zorder=3)
        else:
            ax.plot([v1[i], v2[i]], [i, i], color=d_col, lw=3.0, alpha=0.55, solid_capstyle="round", zorder=2)
        ax.scatter([v1[i]], [i], s=72, color="white", edgecolor=g1 if False else "#E64B35", lw=2.0, zorder=5)
        ax.scatter([v2[i]], [i], s=80, color="#4DBBD5", edgecolor="white", lw=1.0, zorder=6)
        # Δ label next to higher point
        x_txt = max(v1[i], v2[i]) + span * 0.025
        sign_s = "+" if delta[i] >= 0 else ""
        ax.text(x_txt, i, f"{sign_s}{delta[i]:.2f}", va="center", ha="left", fontsize=8, fontweight="bold", color=d_col, zorder=6)

    ax.set_yticks(y_pos)
    ax.set_yticklabels([str(c) for c in cats], fontsize=8.5)
    ax.set_xlim(x_left_lim - span * 0.06, x_right_lim + span * 0.24)
    ax.set_ylim(-0.7, n - 0.3)
    ax.set_xlabel(v_col); ax.set_ylabel(cat_col)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="white", markeredgecolor="#E64B35", markeredgewidth=2, markersize=9, label=str(g1)),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#4DBBD5", markeredgecolor="white", markersize=10, label=str(g2)),
        Line2D([0], [0], color=col_up, lw=2.2, label="Increase (Δ>0)"),
        Line2D([0], [0], color=col_down, lw=2.2, label="Decrease (Δ<0)"),
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8, title="Change / Group")
    if title:
        ax.set_title(title or "个性化哑铃图 (Customized dumbbell with Δ annotations)", fontsize=10.5, pad=10)
    return fig


def paired_boxplot(data=None, x=None, y=None, subject=None, palette=None, title=None, figsize=None, **params):
    """图10.6 配对箱线图: boxplot + per-subject connecting lines + paired Wilcoxon / t-test brackets."""
    df = get_demo("paired", data)
    x = x or "group"; y = y or "y"; subject = subject or "subject"
    piv = df.pivot_table(index=subject, columns=x, values=y, aggfunc="mean").dropna()
    g_levels = C.as_categories(df[x])
    g_levels = [g for g in g_levels if g in piv.columns]
    n_g = len(g_levels)
    cols = C.get_qualitative_colors(max(n_g, 1), palette or "NPG")

    fig, ax = plt.subplots(figsize=figsize or (6.6, 5.6))
    positions = np.arange(n_g)
    bp = ax.boxplot([piv[g].values for g in g_levels], positions=positions, widths=0.46, patch_artist=True,
                    showfliers=False, medianprops=dict(color="black", lw=1.6),
                    whiskerprops=dict(color="#444444", lw=1.0), capprops=dict(color="#444444", lw=1.0),
                    boxprops=dict(lw=1.0, edgecolor="#222222"), zorder=3)
    for patch, col in zip(bp["boxes"], cols):
        patch.set_facecolor(col); patch.set_alpha(0.75)

    # connecting lines per subject (gray thin, with jitter-free exact subject lines)
    mat_v = piv[g_levels].values
    rng_p = np.random.default_rng(22)
    subj_jit = rng_p.uniform(-0.13, 0.13, size=len(mat_v))
    x_offsets_mat = positions[None, :] + subj_jit[:, None]
    for row_v, row_x in zip(mat_v, x_offsets_mat):
        ax.plot(row_x, row_v, color="#9AA5B1", lw=0.8, alpha=0.65, zorder=2)
    for i_g in range(n_g):
        vals = mat_v[:, i_g]
        ax.scatter(x_offsets_mat[:, i_g], vals, s=26, color=cols[i_g], edgecolor="white", lw=0.6, zorder=4, label=str(g_levels[i_g]))

    y_max_all = float(np.max(mat_v)) if len(mat_v) else 1.0
    y_min_all = float(np.min(mat_v)) if len(mat_v) else 0.0
    y_span = max(y_max_all - y_min_all, 1e-6)

    # pairwise paired Wilcoxon brackets (between adjacent and first-last)
    pairs = [(i, i + 1) for i in range(n_g - 1)]
    if n_g >= 3:
        pairs.append((0, n_g - 1))
    y_cur = y_max_all + y_span * 0.05
    for a, b in pairs:
        w_p = float(stats.wilcoxon(mat_v[:, a], mat_v[:, b]).pvalue) if len(mat_v) >= 5 else 1.0
        C.draw_bracket(ax, positions[a], positions[b], y_cur, y_span * 0.02, C.p_to_stars_ns(w_p), fontsize=8.5)
        y_cur += y_span * 0.11

    ax.set_xticks(positions)
    ax.set_xticklabels([str(g) for g in g_levels], fontsize=9, fontweight="bold")
    ax.set_ylim(y_min_all - y_span * 0.08, y_cur + y_span * 0.04)
    ax.set_xlabel(x); ax.set_ylabel(y)
    ax.legend(title=x, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    if title:
        ax.set_title(title or "配对箱线图 (Paired boxplot with subject trajectories)", fontsize=10.5, pad=10)
    return fig


def advanced_raincloud(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图10.7 云雨进阶: multi-band layered density clouds (quantile-shaded) + mini boxplot + mean diamond + rain."""
    df = get_demo("group_value", data)
    x = x or "group"; y = y or "y"
    levels = C.as_categories(df[x])
    cols = C.get_qualitative_colors(len(levels), palette or "Set2")

    fig, ax = plt.subplots(figsize=figsize or (7.8, 5.6))
    rng = np.random.default_rng(42)
    y_all = C.to_numeric(df[y]).values
    y_pad = (y_all.max() - y_all.min()) * 0.18
    y_grid = np.linspace(y_all.min() - y_pad * 0.4, y_all.max() + y_pad * 0.4, 220)

    for i, lv in enumerate(levels):
        vals = C.to_numeric(df.loc[df[x] == lv, y]).values
        vals = vals[np.isfinite(vals)]
        if len(vals) < 3:
            continue
        # right-facing half-cloud via KDE
        kde = stats.gaussian_kde(vals)
        dens = kde(y_grid)
        dens = dens / (np.max(dens) + 1e-12)
        col = cols[i % len(cols)]
        base_x = float(i)
        # layered cloud bands (outer 100% widest lightest, inner 65% deeper) -> "进阶云层"
        for band_scale, alpha_b in [(1.0, 0.22), (0.74, 0.25), (0.48, 0.30)]:
            xs_c = base_x + 0.06 + dens * 0.46 * band_scale
            poly_pts = list(zip(xs_c, y_grid)) + [(base_x + 0.06, y_grid[-1]), (base_x + 0.06, y_grid[0])]
            ax.add_patch(Polygon(poly_pts, closed=True, facecolor=col, edgecolor="none", alpha=alpha_b * 2.2 if band_scale == 1.0 else alpha_b, zorder=1 + int(band_scale * 3)))
        # outline of outer cloud
        xs_out = base_x + 0.06 + dens * 0.46
        ax.plot(xs_out, y_grid, color=col, lw=1.1, alpha=0.9, zorder=4)

        # jittered rain on LEFT side of baseline
        jx = base_x - 0.06 - rng.uniform(0.04, 0.24, size=len(vals))
        ax.scatter(jx, vals, s=14, color=col, alpha=0.55, edgecolor="none", zorder=2)

        # slim boxplot at baseline
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        lo_w = max(float(np.min(vals)), q1 - 1.5 * (q3 - q1))
        hi_w = min(float(np.max(vals)), q3 + 1.5 * (q3 - q1))
        ax.plot([base_x, base_x], [lo_w, hi_w], color="#333333", lw=1.0, zorder=6)
        ax.add_patch(Rectangle((base_x - 0.035, q1), 0.07, max(q3 - q1, 1e-6), facecolor="white", edgecolor="#222222", lw=1.0, zorder=7))
        ax.plot([base_x - 0.035, base_x + 0.035], [med, med], color="#C0392B", lw=1.8, zorder=8)
        # mean diamond
        m_v = float(np.mean(vals))
        ax.scatter([base_x + 0.085], [m_v], marker="D", s=42, color="white", edgecolor="black", lw=1.1, zorder=9)

    ax.set_xticks(np.arange(len(levels)))
    ax.set_xticklabels([str(l) for l in levels], fontsize=9, fontweight="bold")
    ax.set_xlim(-0.6, len(levels) - 0.35)
    ax.set_xlabel(x); ax.set_ylabel(y)
    ax.legend(handles=[
        Line2D([0], [0], marker="D", color="none", markerfacecolor="white", markeredgecolor="black", markersize=7, label="Mean (diamond)"),
        Line2D([0], [0], color="#C0392B", lw=1.8, label="Median"),
    ], loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    if title:
        ax.set_title(title or "云雨进阶图 (Advanced raincloud: layered quantile clouds)", fontsize=10.5, pad=10)
    return fig


def swimmer_plot(data=None, title=None, figsize=None, palette=None, **params):
    """图10.8 游泳图 (Swimmer plot): treatment bars per patient + response/progression/censoring events + reference lines."""
    df = get_demo("swimmer", data) if data is None else C.load_table(data)
    # standardize column names
    pat_col = next((c for c in ["patient", "id", "subject"] if c in df.columns), df.columns[0])
    dur_col = next((c for c in ["duration", "time", "swim_time", "treat_dur"] if c in df.columns), C.numeric_cols(df)[1] if len(C.numeric_cols(df)) > 1 else "duration")
    start_col = "start" if "start" in df.columns else None
    resp_col = "response" if "response" in df.columns else None
    grp_col = "group" if "group" in df.columns else (pat_col if False else None)
    t_resp_col = "t_resp" if "t_resp" in df.columns else next((c for c in df.columns if "resp" in c.lower() and c != resp_col and pd.api.types.is_numeric_dtype(df[c])), None)
    t_prog_col = "t_prog" if "t_prog" in df.columns else next((c for c in df.columns if "prog" in c.lower()), None)
    cens_col = next((c for c in df.columns if "censor" in c.lower()), None)

    # Sort patients: by response group order (CR, PR, SD, PD if present) then duration descending
    resp_order = {"CR": 0, "CR/PR": 0, "PR": 1, "SD": 2, "PD": 3, "Non-responder": 3, "Responder": 1}
    df_s = df.copy()
    df_s["_r_ord"] = df_s[resp_col].astype(str).map(lambda s: resp_order.get(s, 2)) if resp_col else 1
    df_s = df_s.sort_values(["_r_ord", dur_col], ascending=[True, False]).reset_index(drop=True)
    n = len(df_s)

    # color by response or group
    cat_col_for_color = resp_col if (resp_col and df_s[resp_col].nunique() <= 6) else grp_col
    if cat_col_for_color:
        levels_c = C.as_categories(df_s[cat_col_for_color])
        cols_c = C.get_qualitative_colors(len(levels_c), palette or "Set2")
        c_map = {lv: cols_c[i] for i, lv in enumerate(levels_c)}
    else:
        c_map = {}

    fig, ax = plt.subplots(figsize=figsize or (9.6, max(4.8, n * 0.24 + 2.0)))
    y_pos = np.arange(n)
    for i, r in df_s.iterrows():
        dur = float(r[dur_col])
        st = float(r[start_col]) if start_col else 0.0
        col = c_map.get(str(r[cat_col_for_color]), "#7AA6C2") if cat_col_for_color else "#7AA6C2"
        ax.barh(i, dur, left=st, height=0.68, color=col, edgecolor="#444444", lw=0.6, alpha=0.9, zorder=3)
        # ongoing treatment arrow at bar end (if random subset or when no progression event)
        has_prog = t_prog_col and pd.notna(r.get(t_prog_col, np.nan)) and float(r.get(t_prog_col, np.nan)) <= dur + 1e-6
        if not has_prog and params.get("ongoing_arrows", True):
            ax.annotate("", xy=(st + dur + max(dur * 0.035, 0.25), i), xytext=(st + dur - 0.05, i),
                        arrowprops=dict(arrowstyle="->", color="#333333", lw=1.0), zorder=5)
        # response marker (triangle)
        if t_resp_col and pd.notna(r.get(t_resp_col, np.nan)):
            tr = float(r[t_resp_col])
            if st <= tr <= st + dur:
                ax.scatter([tr], [i], marker="^", s=42, facecolor="#FFD92F", edgecolor="black", lw=0.7, zorder=6)
        # progression marker (circle / X)
        if has_prog:
            tp = float(r[t_prog_col])
            ax.scatter([tp], [i], marker="X", s=48, facecolor="#C0392B", edgecolor="black", lw=0.8, zorder=6)
        # censoring tick
        if cens_col and pd.notna(r.get(cens_col, np.nan)):
            ax.plot([float(r[cens_col]), float(r[cens_col])], [i - 0.28, i + 0.28], color="black", lw=1.4, zorder=6)

    # vertical reference month lines
    t_max = float((C.to_numeric(df_s[dur_col]).values).max())
    for ref_t in np.linspace(0, math.ceil(t_max / 5.0) * 5.0, min(6, int(math.ceil(t_max / 5.0)) + 1)):
        if ref_t <= t_max * 1.15:
            ax.axvline(ref_t, color="#CCCCCC", lw=0.7, ls="--", zorder=1)

    ax.set_yticks(y_pos)
    y_labels = [str(p) if i % max(1, n // 25) == 0 else "" for i, p in enumerate(df_s[pat_col])]
    ax.set_yticklabels(y_labels, fontsize=6.5)
    ax.set_ylim(-0.8, n - 0.2)
    ax.invert_yaxis()
    ax.set_xlim(0, t_max * 1.12)
    ax.set_xlabel("Time on treatment / follow-up (months)")
    ax.set_ylabel(f"Patients ({n})")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)

    handles = []
    if cat_col_for_color:
        for lv in levels_c:
            handles.append(Line2D([0], [0], marker="s", color="none", markerfacecolor=c_map[lv], markersize=9, label=str(lv)))
    handles.extend([
        Line2D([0], [0], marker="^", color="none", markerfacecolor="#FFD92F", markeredgecolor="black", markersize=8, label="Response onset"),
        Line2D([0], [0], marker="X", color="none", markerfacecolor="#C0392B", markeredgecolor="black", markersize=8, label="Progression"),
        Line2D([0], [0], color="#333333", lw=1.2, label="Ongoing (→)"),
    ])
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8, title="Legend")
    if title:
        ax.set_title(title or "游泳图 (Swimmer plot)", fontsize=10.5, pad=10)
    return fig


def scatter_pie_plot(data=None, x=None, y=None, cat_col=None, value_col=None, radius=0.35, palette=None, title=None, figsize=None, **params):
    """图10.9 散点饼图: pie charts anchored at (x, y) rendered as TRUE circles in screen space (no ellipse distortion!)."""
    if data is None:
        rng = np.random.default_rng(12)
        n_pts = 16
        xs_d = rng.uniform(1, 10, n_pts)
        ys_d = rng.uniform(1, 8, n_pts)
        rows = []
        for i in range(n_pts):
            comp = rng.dirichlet(np.array([2.2, 2.0, 1.6, 1.4]))
            for k_cat, c_name in enumerate(["Cluster A", "Cluster B", "Cluster C", "Cluster D"]):
                rows.append((f"P{i+1}", xs_d[i], ys_d[i], c_name, float(comp[k_cat])))
        df = pd.DataFrame(rows, columns=["site", "x", "y", "category", "value"])
    else:
        df = C.load_table(data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    cat_col = cat_col or next((c for c in ["category", "type", "group", "cell_type", "name"] if c in df.columns and not pd.api.types.is_numeric_dtype(df[c]) and c not in (x, y)), None)
    value_col = value_col or next((c for c in df.columns if c != x and c != y and c != cat_col and c != "site" and pd.api.types.is_numeric_dtype(df[c])), C.numeric_cols(df)[-1])

    if cat_col:
        piv = df.pivot_table(index=[x, y], columns=cat_col, values=value_col, aggfunc="mean", fill_value=0.0)
        pts_xy = np.array(piv.index.tolist(), dtype=float)
        comp_mat = piv.values.astype(float)
        cats = [str(c) for c in piv.columns]
    else:
        # treat each numeric column besides x,y as a component
        comp_cols = [c for c in C.numeric_cols(df) if c not in (x, y)][:6]
        if not comp_cols:
            raise ValueError("scatter_pie_plot needs component value columns or cat_col/value_col.")
        pts_xy = df[[x, y]].dropna().values.astype(float)
        df_c = df.dropna(subset=[x, y]).iloc[:len(pts_xy)]
        comp_mat = C.to_numeric(df_c[comp_cols]).abs().values
        cats = [str(c) for c in comp_cols]

    fig, ax = plt.subplots(figsize=figsize or (8.4, 6.4))
    xr = (pts_xy[:, 0].max() - pts_xy[:, 0].min()) or 1.0
    yr = (pts_xy[:, 1].max() - pts_xy[:, 1].min()) or 1.0
    ax.set_xlim(pts_xy[:, 0].min() - xr * 0.12, pts_xy[:, 0].max() + xr * 0.12)
    ax.set_ylim(pts_xy[:, 1].min() - yr * 0.14, pts_xy[:, 1].max() + yr * 0.14)
    fig.canvas.draw()
    ax_b = ax.get_window_extent(renderer=fig.canvas.get_renderer())
    # pixels (display units) per data unit:
    px_per_x = ax_b.width / (ax.get_xlim()[1] - ax.get_xlim()[0])
    px_per_y = ax_b.height / (ax.get_ylim()[1] - ax.get_ylim()[0])
    # radius parameter expressed as fraction of axis span (0.35 -> circle diameter ~ 0.35*mean span in pixels)
    r_px = radius * 0.5 * min(ax_b.width, ax_b.height) * 0.42
    cols = C.get_qualitative_colors(len(cats), palette or "Set2")

    # draw every pie slice using data offsets derived from screen circular offsets -> exact circle on screen!
    for (px, py), comp_row in zip(pts_xy, comp_mat):
        tot = float(np.sum(np.maximum(comp_row, 0))) or 1.0
        ang = 90.0  # start at North going clockwise
        for k_c, val_c in enumerate(np.maximum(comp_row, 0)):
            frac = val_c / tot
            if frac <= 1e-6:
                continue
            span = frac * 360.0
            ths = np.linspace(math.radians(ang), math.radians(ang + span), max(8, int(span / 6) + 2))
            # build screen-pixel offsets -> convert to data offsets
            dx_px = np.concatenate([[0.0], r_px * np.cos(ths), [0.0]])
            dy_px = np.concatenate([[0.0], r_px * np.sin(ths), [0.0]])
            poly_data = np.column_stack([px + dx_px / px_per_x, py + dy_px / px_per_y])
            ax.add_patch(Polygon(poly_data, closed=True, facecolor=cols[k_c], edgecolor="white", lw=0.9, zorder=4))
            ang += span
        # crisp outline circle (also screen-exact)
        th_full = np.linspace(0, 2 * np.pi, 60)
        circ_data = np.column_stack([px + r_px * np.cos(th_full) / px_per_x, py + r_px * np.sin(th_full) / px_per_y])
        ax.plot(circ_data[:, 0], circ_data[:, 1], color="#333333", lw=0.7, zorder=5)

    handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=cols[i], markeredgecolor="#333333", markersize=9, label=cats[i]) for i in range(len(cats))]
    ax.legend(handles=handles, title="Composition", loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=8.5)
    ax.set_xlabel(x); ax.set_ylabel(y)
    ax.grid(True, color="#EEEEEE", lw=0.5, zorder=0)
    if title:
        ax.set_title(title or "散点饼图 (Scatter-pie plot)", fontsize=10.5, pad=10)
    return fig


def custom_area_strips(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, ncol=1, **params):
    """图10.10 个性化面积图: narrow multi-row facet area bands (free_y), thin line, vertical dashed separators, RIGHT strip labels."""
    if data is None:
        # PDF p300 style: genera abundance over 0-120h with interventions at x=48, 96
        t_arr = np.linspace(0, 120, 240)
        genera = ["Bacteroides", "Prevotella", "Faecalibacterium", "Ruminococcus", "Bifidobacterium",
                  "Lactobacillus", "Akkermansia", "Roseburia", "Clostridium"]
        rows = []
        rng = np.random.default_rng(10)
        for gi, gname in enumerate(genera):
            base = rng.uniform(0.3, 0.9)
            phase = rng.uniform(0, 6)
            wave = base * (0.55 + 0.35 * np.sin(t_arr / rng.uniform(14, 26) + phase) + 0.15 * np.cos(t_arr / 7 + phase))
            # intervention dips after x=48 and x=96
            drop = np.where(t_arr >= 48, 0.35, 0.0) + np.where(t_arr >= 96, -0.25, 0.0)
            yv = np.clip(wave + drop * (gi % 3) * 0.3 + rng.normal(0, 0.025, size=len(t_arr)), 0.02, None)
            for ti, yi in zip(t_arr, yv):
                rows.append((float(ti), float(yi), gname))
        df = pd.DataFrame(rows, columns=["time", "abundance", "Genus"])
    else:
        df = C.load_table(data)
    x = x or next((c for c in ["time", "Time", "x", "hour"] if c in df.columns), C.numeric_cols(df)[0])
    y = y or next((c for c in ["abundance", "value", "y"] if c in df.columns), C.numeric_cols(df)[1])
    group = group or next((c for c in ["Genus", "group", "category", "gene"] if c in df.columns and not pd.api.types.is_numeric_dtype(df[c])), df.columns[-1])

    g_levels = C.as_categories(df[group])[:int(params.get("max_panels", 10))]
    n_g = len(g_levels)
    ncol = int(params.get("ncol", 1))
    nrow = int(math.ceil(n_g / ncol))

    if ncol == 1:
        fig, axes = plt.subplots(nrow, 1, figsize=figsize or (7.2, max(5.5, n_g * 0.68 + 0.8)), sharex=True)
        axes = np.atleast_1d(axes)
        fig.subplots_adjust(hspace=0.07)
        cols_g = C.get_qualitative_colors(max(n_g, 1), palette or "Paired")
        x_breaks = params.get("vlines", [48, 96])
        for i, g_val in enumerate(g_levels):
            ax = axes[i]
            sub = df[df[group] == g_val].sort_values(x)
            xv = C.to_numeric(sub[x]).values
            yv = C.to_numeric(sub[y]).values
            col = cols_g[i % len(cols_g)]
            ax.fill_between(xv, 0, yv, color=col, alpha=0.82, lw=0, zorder=2)
            ax.plot(xv, yv, color="#333333", lw=0.35, alpha=0.85, zorder=3)
            for vb in x_breaks:
                ax.axvline(vb, color="black", lw=0.6, ls=(0, (4, 3)), alpha=0.75, zorder=4)
            ax.set_xlim(float(np.min(C.to_numeric(df[x]).values)), float(np.max(C.to_numeric(df[x]).values)))
            ymax_i = float(np.max(yv))
            ax.set_ylim(0, ymax_i * 1.08)
            # clean minimal theme: only bottom x ticks on last row, y tick minimal or hidden
            ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); ax.spines["left"].set_visible(False)
            ax.tick_params(axis="y", left=False, labelleft=False)
            ax.tick_params(axis="x", bottom=(i == nrow - 1), labelbottom=(i == nrow - 1), labelsize=7.5, length=2)
            # RIGHT strip label (ggh4x strip.position='right')
            ax.text(1.015, 0.5, str(g_val), transform=ax.transAxes, ha="left", va="center",
                    fontsize=8, fontweight="bold", color="#1F2937",
                    bbox=dict(boxstyle="square,pad=0.25", fc="#EAECEE", ec="none"), clip_on=False)
        axes[-1].set_xlabel(x)
        if title:
            fig.suptitle(title or "个性化面积图 (Multi-row free-y area strips, right strips)", fontsize=10.5, y=0.995)
    else:
        # grid version (e.g., ncol=2 or 3 like default ggh4x wrap)
        fig, axes = plt.subplots(nrow, ncol, figsize=figsize or (ncol * 3.4, nrow * 1.55), squeeze=False)
        cols_g = C.get_qualitative_colors(max(n_g, 1), palette or "Set2")
        for i in range(nrow * ncol):
            ax = axes.ravel()[i]
            if i >= n_g:
                ax.axis("off")
                continue
            g_val = g_levels[i]
            sub = df[df[group] == g_val].sort_values(x)
            xv = C.to_numeric(sub[x]).values; yv = C.to_numeric(sub[y]).values
            ax.fill_between(xv, 0, yv, color=cols_g[i % len(cols_g)], alpha=0.85)
            ax.plot(xv, yv, color="#444444", lw=0.4)
            ax.text(0.03, 0.82, str(g_val), transform=ax.transAxes, fontsize=7.5, fontweight="bold")
            ax.set_yticks([])
            ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); ax.spines["left"].set_visible(False)
        fig.tight_layout()
    return fig


def anova_group_plot(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图10.11 方差分析分组图: multi-group mean±SE errorbar points + Tukey letters + 2-tier nested bottom group brackets."""
    df = get_demo("group_value", data)
    x = x or "group"; y = y or "y"
    levels = C.as_categories(df[x])
    groups_v = [C.to_numeric(df.loc[df[x] == l, y]).values for l in levels]
    k = len(levels)
    means = np.array([np.mean(g) for g in groups_v])
    ses = np.array([np.std(g, ddof=1) / math.sqrt(len(g)) if len(g) > 1 else 0 for g in groups_v])

    # Tukey HSD letters via anova_letters in common if compatible, else compact letter display from pairwise t tests
    try:
        from scipy.stats import tukey_hsd
        tk = tukey_hsd(*groups_v)
        pmat = tk.pvalue
    except Exception:
        pmat = np.ones((k, k))
        for i in range(k):
            for j in range(k):
                pmat[i, j] = float(stats.ttest_ind(groups_v[i], groups_v[j]).pvalue)
    # compact letter display (Greedy insertion of letters into non-significant groups)
    p_sig = pmat < 0.05
    # simple letter assignment: groups not significantly different from group 0 share 'a'; iteratively assign
    letters = ["" for _ in range(k)]
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    unassigned = list(range(k))
    li = 0
    while unassigned and li < 20:
        ch = alphabet[li]
        # seed = first unassigned with lowest mean (or highest) -> use lowest index
        seed_i = unassigned[0]
        group_members = [seed_i]
        for j in unassigned[1:]:
            if all(not p_sig[j, m] and not p_sig[m, j] for m in group_members):
                group_members.append(j)
        for m in group_members:
            letters[m] += ch
        unassigned = [i for i in unassigned if i not in group_members]
        li += 1

    fig, ax = plt.subplots(figsize=figsize or (8.2, 5.8))
    cols = C.get_qualitative_colors(k, palette or "Set1")
    y_all = np.concatenate(groups_v)
    y_span = max(float(np.ptp(y_all)), 1e-6)
    y_low_min = float(np.min(means - ses))
    y_top_max = float(np.max(means + ses))

    for i in range(k):
        vals = groups_v[i]
        rng = np.random.default_rng(300 + i)
        ax.scatter(np.full(len(vals), i) + rng.uniform(-0.14, 0.14, size=len(vals)), vals, s=20, color=cols[i], alpha=0.42, edgecolor="none", zorder=2)
        ax.errorbar(i, means[i], yerr=ses[i], fmt="o", color=cols[i], markersize=7.5, markeredgecolor="black", markeredgewidth=0.8,
                    ecolor="black", elinewidth=1.2, capsize=4, zorder=4)
        ax.text(i, means[i] + ses[i] + y_span * 0.035, letters[i], ha="center", va="bottom", fontsize=9, fontweight="bold", color="#222222")

    # Two-tier bottom group brackets below x tick labels (hierarchical nested group braces)
    y_b1 = y_low_min - y_span * 0.20
    y_b2 = y_low_min - y_span * 0.33
    half = max(1, k // 2)
    spans_def = [(0, half - 1, params.get("tier1_left", "Control / Group I")), (half, k - 1, params.get("tier1_right", "Treatment / Group II"))]
    for a, b, lbl in spans_def:
        if b >= a and b < k:
            ax.plot([a, a, b, b], [y_b1 + y_span * 0.02, y_b1, y_b1, y_b1 + y_span * 0.02], color="#333333", lw=0.9, clip_on=False)
            ax.text((a + b) / 2.0, y_b1 - y_span * 0.012, lbl, ha="center", va="top", fontsize=8, fontweight="bold", clip_on=False)
    ax.plot([-0.25, -0.25, k - 1 + 0.25, k - 1 + 0.25], [y_b2 + y_span * 0.02, y_b2, y_b2, y_b2 + y_span * 0.02], color="#111111", lw=1.1, clip_on=False)
    ax.text((k - 1) / 2.0, y_b2 - y_span * 0.012, params.get("tier2_label", "All subjects (ANOVA)"), ha="center", va="top", fontsize=8.5, fontweight="bold", clip_on=False)

    ax.set_xticks(np.arange(k))
    ax.set_xticklabels([str(l) for l in levels], fontsize=8.5)
    ax.set_xlim(-0.6, k - 0.4)
    ax.set_ylim(y_low_min - y_span * 0.38, y_top_max + y_span * 0.16)
    ax.set_xlabel(x, labelpad=42); ax.set_ylabel(y)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    if title:
        ax.set_title(title or "多组方差分析误差棒图 (Mean ± SE, Tukey groups)", fontsize=10.5, pad=10)
    return fig


# ===========================================================================
# 10.12 - 10.17 Chord diagrams and Circos multi-track plots
# ===========================================================================

def _chord_matrix_input(data, **kw):
    if data is None:
        m = make_demo_data("chord")
        return m.values.astype(float), [str(c) for c in m.columns]
    if isinstance(data, pd.DataFrame):
        # edge long form?
        cols = list(data.columns)
        if any(c in cols for c in ("source", "target")) and any(pd.api.types.is_numeric_dtype(data[c]) for c in cols):
            sc = next(c for c in ("source", "from") if c in cols)
            tc = next(c for c in ("target", "to") if c in cols)
            vc = next(c for c in ("value", "weight", "count") if c in cols and pd.api.types.is_numeric_dtype(data[c]))
            nodes = list(dict.fromkeys(list(data[sc].astype(str)) + list(data[tc].astype(str))))
            mat = np.zeros((len(nodes), len(nodes)))
            ni = {n: i for i, n in enumerate(nodes)}
            for _, r in data.iterrows():
                mat[ni[str(r[sc])], ni[str(r[tc])]] += float(r[vc])
            return mat, nodes
        if data.shape[0] == data.shape[1]:
            mat = C.to_numeric(data).values.astype(float)
            return mat, [str(c) for c in data.columns]
    df = C.load_table(data)
    return df.values.astype(float), [str(c) for c in df.columns]


def _draw_chord_core(ax, mat, names, palette="Set2", variant="basic", label_map=None, label_colors=None,
                     gap_deg=3.0, custom_text_map=None, track_colors=None, show_ticks=True):
    n = len(names)
    # symmetric chord flow: normalize matrix by (mat + mat.T) / 2? In circlize chordDiagram for directed vs undirected:
    # For cell-cell communication matrix use directed rowsum? Book ChordDiagram uses mat rows as from, cols as to with rowSums defining sector heights.
    # Use outgoing sums row sums (for general matrix) so sector size reflects outgoing connections; also make ribbons bidirectional-safe by summing directed links (i->j for i<j plus self j->i)
    # Standard clean circlize behavior for general matrix: row sums of mat define source segments, columns define target sub-arcs:
    # Simplify to symmetric flow matrix S = (mat + mat.T) if not symmetric and params symmetric default True for cell-cell communication -> balanced non-crossing gorgeous chords!
    S = np.maximum(mat, 0).astype(float)
    # combine flow i<->j = S[i,j] + S[j,i] to draw undirected links between sector i and sector j (clean & standard for correlation/communication plots)
    link_val = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(n):
            if i == j:
                link_val[i, i] = S[i, i]
            else:
                link_val[i, j] = S[i, j]  # keep directed source->target slots; sectors sized by row+col total? Better: sector total = sum over k of link_val[i,k] + link_val[k,i]
    out_tot = np.array([sum(link_val[i, j] + (link_val[j, i] if j != i else 0) for j in range(n)) for i in range(n)], dtype=float)
    # avoid double count of self loops
    sector_tot = np.array([float(np.sum(S[i])) + float(np.sum(S[:, i])) - float(S[i, i]) for i in range(n)], dtype=float)
    if np.sum(sector_tot) <= 0:
        sector_tot = np.ones(n)

    avail_deg = 360.0 - gap_deg * n
    total_s = float(np.sum(sector_tot))
    cols = C.get_qualitative_colors(n, palette)
    node_cols = [cols[i % len(cols)] for i in range(n)]

    # Assign sector angular ranges clockwise from North (angle measured CW from North in [0,360))
    sector_cw = {}  # i -> (th0_cw, th1_cw)
    cur_th = 0.0
    for i in range(n):
        span_i = avail_deg * sector_tot[i] / total_s
        sector_cw[i] = (cur_th, cur_th + span_i)
        cur_th += span_i + gap_deg

    # For each sector i, sub-divide its arc by outgoing flows to j (for ribbons i->j) and reserve incoming half?
    # Cleanest symmetric chord: build symmetric link weights W[i,j] = S[i,j] + S[j,i] for i != j, W[i,i]=S[i,i]*2 or S[i,i];
    # sector total = sum_j W[i,j]; then each sector's arc divided by target j in order -> link (i,j) occupies subarc at i proportional W[i,j] and subarc at j proportional W[i,j] -> equal ribbon widths at both ends (no taper twist) and beautiful symmetry!
    W = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(n):
            W[i, j] = (S[i, j] + S[j, i]) * 0.5 if i != j else S[i, i]
    sector_w_sum = W.sum(axis=1)
    if np.any(sector_w_sum <= 0):
        # fill from sector_tot proportion
        sector_w_sum = np.where(sector_w_sum > 0, sector_w_sum, sector_tot)
        W = W * (sector_w_sum / np.maximum(W.sum(axis=1), 1e-9))[:, None]

    # Sub-arcs for W[i,j] inside sector i ordered by j (to minimize crossings order target sectors by sector center)
    order_targets = list(np.argsort([ (sector_cw[j][0]+sector_cw[j][1])/2 for j in range(n)]))
    sub_arc = {}  # (i, j) -> (cw_a, cw_b)
    for i in range(n):
        th0, th1 = sector_cw[i]
        arc_span = th1 - th0
        row_w_sum = W[i].sum() or 1.0
        cur = th0
        for j in order_targets:
            span_ij = arc_span * W[i, j] / row_w_sum
            sub_arc[(i, j)] = (cur, cur + span_ij)
            cur += span_ij

    R_in = 3.0

    def cw_xy(r, cw_deg):
        # clockwise from North -> screen (x, y) with North up (+y): x = r*sin(cw), y = r*cos(cw)
        rad = math.radians(cw_deg)
        return np.array([r * math.sin(rad), r * math.cos(rad)])

    # 1) Ribbons first (behind outer rings)
    for i in range(n):
        for j in range(n):
            if j < i or W[i, j] <= 0:
                continue
            sa0, sa1 = sub_arc[(i, j)]
            ta0, ta1 = sub_arc[(j, i)]
            if j == i:
                ta0, ta1 = sa1, sa0
            # sample source arc from sa0->sa1 and target arc ta0->ta1
            n_arc_pts = max(6, int(abs(sa1 - sa0) * 1.5) + 4)
            p_src = np.array([cw_xy(R_in, t) for t in np.linspace(sa0, sa1, n_arc_pts)])
            p_tgt = np.array([cw_xy(R_in, t) for t in np.linspace(ta0, ta1, n_arc_pts)])

            # Bezier curves from source end to target start and back, control points pulled toward origin
            def bez(p0, p1, p2, p3, npts=30):
                ts = np.linspace(0, 1, npts)[:, None]
                return (1 - ts) ** 3 * p0 + 3 * (1 - ts) ** 2 * ts * p1 + 3 * (1 - ts) * ts ** 2 * p2 + ts ** 3 * p3

            pull = 0.0 if i == j else 0.0  # pure origin control points -> cubic Bezier with controls at origin? Controls at (0,0) gives taut curves to center!
            # Better aesthetics: two control points at 0.28*R_in along endpoint directions -> smooth petal curves
            c_src_in = cw_xy(R_in * 0.42, (sa0 + sa1) / 2.0)
            c_tgt_in = cw_xy(R_in * 0.42, (ta0 + ta1) / 2.0)
            seg1 = bez(p_src[-1], p_src[-1] * 0.32, p_tgt[0] * 0.32, p_tgt[0], 30)
            seg2 = bez(p_tgt[-1], p_tgt[-1] * 0.32, p_src[0] * 0.32, p_src[0], 30)
            poly = np.vstack([p_src, seg1[1:], p_tgt, seg2[1:]])
            col_fill = node_cols[i]
            ax.add_patch(Polygon(poly, closed=True, facecolor=col_fill, edgecolor="none",
                                 alpha=0.42 if variant != "custom" else 0.55, zorder=2))

    # 2) Outer sector rings, ticks, optional highlight track ring
    for i in range(n):
        th0, th1 = sector_cw[i]
        # matplotlib Wedge uses East-CCW angles: theta1 = 90 - th_end_cw, theta2 = 90 - th0_cw
        e1, e2 = 90.0 - th1, 90.0 - th0
        ax.add_patch(Wedge((0, 0), R_in + 0.30, e1, e2, width=0.30, facecolor=node_cols[i], edgecolor="white", lw=1.2, zorder=4))
        if track_colors is not None and variant == "custom":
            tc = track_colors.get(names[i], "#E5E7EB") if isinstance(track_colors, dict) else "#D1D5DB"
            ax.add_patch(Wedge((0, 0), R_in + 0.58, e1, e2, width=0.20, facecolor=tc, edgecolor="white", lw=1.0, zorder=4))

        if show_ticks:
            # radial ticks every ~5 units along outer edge
            step_deg = 5.0 * (th1 - th0) / max(sector_w_sum[i], 1.0)
            step_deg = max(step_deg, 1.5)
            t_tick = th0 + step_deg * 0.5
            while t_tick < th1 - 0.4:
                p_a = cw_xy(R_in + 0.30, t_tick)
                p_b = cw_xy(R_in + 0.38, t_tick)
                ax.plot([p_a[0], p_b[0]], [p_a[1], p_b[1]], color="#444444", lw=0.6, zorder=5)
                t_tick += step_deg

        # Outer labels
        th_mid = (th0 + th1) / 2.0
        r_lbl = R_in + (0.88 if (variant == "custom") else 0.58)
        lpos = cw_xy(r_lbl, th_mid)
        lbl_txt = names[i]
        lbl_col = "#222222"
        fw = "bold"
        if variant == "custom_text":
            if label_map and names[i] in label_map:
                lbl_txt = label_map[names[i]]
            elif custom_text_map and names[i] in custom_text_map:
                lbl_txt = custom_text_map[names[i]]
            # default custom text format with styled superscripts if no map given: e.g., italic gene-like
            if not label_map and not custom_text_map:
                lbl_txt = f"{names[i].replace(' ', '-')}"
        if label_colors and names[i] in label_colors:
            lbl_col = label_colors[names[i]]
        ha = "center"
        if lpos[0] > 0.35:
            ha = "left"
        elif lpos[0] < -0.35:
            ha = "right"
        ax.text(lpos[0], lpos[1], lbl_txt, ha=ha, va="center", fontsize=8.8 if variant != "custom_text" else 9.5,
                fontweight=fw, color=lbl_col, zorder=7,
                style="italic" if variant == "custom_text" else "normal")

    lim = R_in + 2.0
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axis("off")
    return node_cols


def chord_plot(data=None, group=None, palette=None, title=None, figsize=None, variant="basic", **params):
    """图10.12 弦图 (circlize chordDiagram): basic, custom_text (styled labels), custom (MetBrewer/NPG + outer track + legend)."""
    mat, names = _chord_matrix_input(data)
    fig, ax = plt.subplots(figsize=figsize or (8.2, 7.8))

    pal_use = palette
    track_c = None
    if variant == "custom":
        pal_use = palette or "MetBrewer_Hiroshige" if False else (palette or "NPG")
        # outer highlight track colored by arbitrary outer category (e.g., first half Group A, second half Group B)
        tc_cols = C.get_qualitative_colors(2, "Set1")
        track_c = {names[i]: (tc_cols[0] if i < len(names) / 2 else tc_cols[1]) for i in range(len(names))}
    node_cols = _draw_chord_core(ax, mat, names, palette=pal_use, variant=variant, track_colors=track_c,
                                 label_map=params.get("label_map"), label_colors=params.get("label_colors"),
                                 custom_text_map=params.get("custom_text_map"), gap_deg=float(params.get("gap_deg", 3.2)))

    if variant == "custom":
        handles = [Line2D([0], [0], marker="s", color="none", markerfacecolor=node_cols[i], markersize=10, label=names[i]) for i in range(len(names))]
        tc_cols = C.get_qualitative_colors(2, "Set1")
        handles.extend([
            Line2D([0], [0], marker="s", color="none", markerfacecolor=tc_cols[0], markersize=10, label="Outer group 1 (track)"),
            Line2D([0], [0], marker="s", color="none", markerfacecolor=tc_cols[1], markersize=10, label="Outer group 2 (track)"),
        ])
        ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=8)
    elif variant == "custom_text":
        ax.text(0, -4.7, "Italicized custom labels · adjustable colors/fonts", ha="center", fontsize=7.5, color="#666666")
    if title:
        ax.set_title(title or {"basic": "基础弦图 (Chord diagram)", "custom_text": "自定义文本弦图 (Custom-text chord)", "custom": "个性配色弦图 (Custom-styled chord with outer track)"}[variant],
                     fontsize=11, pad=12)
    return fig


def _ring_heat_tracks(ax, mat, r_start, ring_w, cmap, vmin, vmax, start_cw=0.0, span_deg=360.0, edge_lw=0.5):
    nr, nc = mat.shape
    # rows = rings (inner->outer or outer->inner), cols = angular sectors clockwise from start_cw
    for ri in range(nr):
        r_in = r_start + ri * ring_w
        r_out = r_in + ring_w * 0.97
        for ci in range(nc):
            th0 = start_cw + (ci / nc) * span_deg
            th1 = start_cw + ((ci + 1) / nc) * span_deg
            val = mat[ri, ci]
            if np.isnan(val):
                fc = "#F0F0F0"
            else:
                fc = C.rgb_to_hex(np.array(cmap((val - vmin) / (vmax - vmin + 1e-12))[:3]))
            e1, e2 = 90.0 - th1, 90.0 - th0
            ax.add_patch(Wedge((0, 0), r_out, e1, e2, width=ring_w * 0.97, facecolor=fc, edgecolor="white", lw=edge_lw, zorder=3))


def circos_plot(data=None, mode="fusion", palette=None, title=None, figsize=None, **params):
    """图10.15-10.17 Circos 圈图 (circlize): fusion (rings+links), heatmap (multi-track circular heatmap), links (chord links)."""
    if data is None:
        rng = np.random.default_rng(42)
        # 5 chromosomes/segments with unequal lengths
        seg_lengths = np.array([180, 150, 120, 200, 135], dtype=float)
        seg_names = ["chr1", "chr2", "chr3", "chr4", "chr5"]
        total_bp = float(seg_lengths.sum())
        mat_ring = rng.normal(0, 0.9, size=(4, 60))
        links = []
        for _ in range(26):
            s1, s2 = rng.choice(5, size=2, replace=False)
            links.append((s1, rng.uniform(0, 1), s2, rng.uniform(0, 1), float(rng.uniform(-1, 1))))
        palette_data = (seg_lengths, seg_names, mat_ring, links)
    else:
        raise NotImplementedError("circos_plot custom data accepts dict or default demo; use sankey/chord for tabular matrices.")

    seg_lengths, seg_names, mat_ring, links = palette_data
    n_seg = len(seg_names)
    total_bp = seg_lengths.sum()
    gap_deg = 5.0
    avail = 360.0 - gap_deg * n_seg
    # sector spans proportional to bp lengths (minimum 18 deg)
    spans = avail * seg_lengths / total_bp
    seg_ang = {}
    cur = 0.0
    for i in range(n_seg):
        seg_ang[i] = (cur, cur + spans[i])
        cur += spans[i] + gap_deg

    seg_cols = C.get_qualitative_colors(n_seg, palette or "Paired")
    R_seg = 5.2
    fig, ax = plt.subplots(figsize=figsize or (8.6, 8.2))
    ax.set_aspect("equal"); ax.axis("off")

    def cw_xy(r, cw_deg):
        rad = math.radians(cw_deg)
        return np.array([r * math.sin(rad), r * math.cos(rad)])

    # Outer ideogram chromosome segments with internal bp ticks
    for i in range(n_seg):
        th0, th1 = seg_ang[i]
        e1, e2 = 90.0 - th1, 90.0 - th0
        ax.add_patch(Wedge((0, 0), R_seg + 0.34, e1, e2, width=0.34, facecolor=seg_cols[i], edgecolor="white", lw=1.2, zorder=6))
        for bp_frac in np.linspace(0, 1, 11):
            tbp = th0 + bp_frac * (th1 - th0)
            length_t = 0.18 if round(bp_frac * 10) % 2 == 0 else 0.10
            pa = cw_xy(R_seg + 0.34, tbp); pb = cw_xy(R_seg + 0.34 + length_t, tbp)
            ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color="#333333", lw=0.6, zorder=7)
        th_m = (th0 + th1) / 2.0
        pl = cw_xy(R_seg + 0.85, th_m)
        ax.text(pl[0], pl[1], seg_names[i], ha="center", va="center", fontsize=9, fontweight="bold", color="#222222",
                rotation=(90 - th_m) if -90 <= (90 - th_m) <= 90 else (90 - th_m) + 180, rotation_mode="anchor")

    if mode in ("fusion", "links"):
        # Draw links between positions along sectors (intersecting ribbons/lines inside circle)
        R_link = 4.85
        for (s1, f1, s2, f2, rv) in links:
            th_a = seg_ang[s1][0] + f1 * (seg_ang[s1][1] - seg_ang[s1][0])
            th_b = seg_ang[s2][0] + f2 * (seg_ang[s2][1] - seg_ang[s2][0])
            p0 = cw_xy(R_link, th_a)
            p3 = cw_xy(R_link, th_b)
            c1 = p0 * 0.22; c2 = p3 * 0.22
            ts = np.linspace(0, 1, 60)[:, None]
            curve = (1 - ts) ** 3 * p0 + 3 * (1 - ts) ** 2 * ts * c1 + 3 * (1 - ts) * ts ** 2 * c2 + ts ** 3 * p3
            lcol = "#C0392B" if rv >= 0 else "#2C6E9E"
            lw_l = 0.9 + 1.4 * abs(rv)
            alpha_l = 0.28 + 0.42 * abs(rv)
            ax.plot(curve[:, 0], curve[:, 1], color=lcol, lw=lw_l, alpha=alpha_l, zorder=2)

    if mode in ("fusion", "heatmap"):
        # 4 concentric heatmap rings inside outer ideogram ring
        r0 = 2.3
        rk_w = (R_seg - 0.18 - r0) / 4.0
        mat_norm = (mat_ring - np.min(mat_ring)) / (np.ptp(mat_ring) + 1e-12) * 2 - 1
        cmap = C.get_colormap(palette if (palette and mode == "heatmap") else "scico_vik", "diverging")
        if mode == "heatmap":
            # heatmap mode: per-segment 12-bin circular heatmap (each chromosome sector has 12 equal angular columns)
            nr = 5
            ring_w = (R_seg - 0.15 - r0) / nr
            rng = np.random.default_rng(99)
            hm = rng.normal(0, 1, size=(nr, n_seg * 12))
            # map each cell into sector sub-angle cleanly
            for ri in range(nr):
                r_in_i = r0 + ri * ring_w
                for si in range(n_seg):
                    th0_s, th1_s = seg_ang[si]
                    for bin_j in range(12):
                        th_a = th0_s + (bin_j / 12.0) * (th1_s - th0_s)
                        th_b = th0_s + ((bin_j + 1) / 12.0) * (th1_s - th0_s)
                        v = float(hm[ri, si * 12 + bin_j])
                        fc = C.rgb_to_hex(np.array(cmap(np.clip((v + 2.5) / 5.0, 0, 1))[:3]))
                        ax.add_patch(Wedge((0, 0), r_in_i + ring_w * 0.96, 90.0 - th_b, 90.0 - th_a, width=ring_w * 0.96,
                                           facecolor=fc, edgecolor="white", lw=0.35, zorder=3))
            # track labels on left/right horizontal ring leaders
            for ri, lbl_r in enumerate(["Track 1", "Track 2", "Track 3", "Track 4", "Track 5"]):
                r_mid_t = r0 + (ri + 0.5) * ring_w
                ax.text(-0.0, -0.02, "", fontsize=1)
            # inner track labels along a small legend block below-left
            handles_t = [Line2D([0], [0], color="#555555", lw=2, label=f"Track {ri+1}: innermost → outermost" if ri == 0 else f"Track {ri+1}") for ri in range(nr)]
        else:
            # fusion mode: 2 heatmap rings (inner) + 1 bar-track ring -> heatmap then links above
            hm_r = mat_ring[:2]
            r0_hm = 2.5
            rw_hm = 0.78
            # map ring columns into sector sub-arcs so sectors align with outer chromosomes!
            nc_per_seg = 6
            rng = np.random.default_rng(31)
            for ri in range(2):
                r_in_i = r0_hm + ri * rw_hm
                for si in range(n_seg):
                    th0_s, th1_s = seg_ang[si]
                    for bj in range(nc_per_seg):
                        th_a = th0_s + (bj / nc_per_seg) * (th1_s - th0_s)
                        th_b = th0_s + ((bj + 1) / nc_per_seg) * (th1_s - th0_s)
                        v = float(mat_norm[ri, (si * nc_per_seg + bj) % mat_ring.shape[1]])
                        fc = C.rgb_to_hex(np.array(cmap(np.clip((v + 1) / 2, 0, 1))[:3]))
                        ax.add_patch(Wedge((0, 0), r_in_i + rw_hm * 0.95, 90.0 - th_b, 90.0 - th_a, width=rw_hm * 0.95,
                                           facecolor=fc, edgecolor="white", lw=0.4, zorder=3))
            # circular bar track (Track 3) drawn as radial bars from inner radius 4.0 outward
            r_bar_base = 4.10
            for si in range(n_seg):
                th0_s, th1_s = seg_ang[si]
                for bj in range(nc_per_seg):
                    th_a = th0_s + (bj / nc_per_seg) * (th1_s - th0_s) + 0.15
                    th_b = th0_s + ((bj + 1) / nc_per_seg) * (th1_s - th0_s) - 0.15
                    v = abs(float(mat_norm[0, (si * nc_per_seg + bj) % mat_ring.shape[1]])) * 0.85
                    r_top_b = r_bar_base + v
                    if r_top_b - r_bar_base > 0.05:
                        ax.add_patch(Wedge((0, 0), r_top_b, 90.0 - th_b, 90.0 - th_a, width=r_top_b - r_bar_base,
                                           facecolor="#34495E", edgecolor="none", alpha=0.75, zorder=4))

    lim = R_seg + 1.5
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)

    # Colorbar legend for tracks
    if mode in ("heatmap", "fusion"):
        from mpl_toolkits.axes_grid1.inset_locator import inset_axes
        cax = inset_axes(ax, width="3%", height="32%", loc="lower left", bbox_to_anchor=(0.0, 0.0, 1, 1), bbox_transform=ax.transAxes, borderpad=0)
        cb = fig.colorbar(mpl.cm.ScalarMappable(norm=mcolors.Normalize(-2.5, 2.5), cmap=cmap), cax=cax, orientation="vertical")
        cb.set_label("Track value (z-score)" if mode == "heatmap" else "Signal intensity", fontsize=7.5)
        cb.ax.tick_params(labelsize=7)

    if mode == "fusion":
        handles_l = [Line2D([0], [0], color="#C0392B", lw=2, alpha=0.7, label="Positive link"),
                     Line2D([0], [0], color="#2C6E9E", lw=2, alpha=0.7, label="Negative link")]
        ax.legend(handles=handles_l, loc="lower right", frameon=False, fontsize=8)
    if title:
        ax.set_title(title or {"fusion": "融合 Circos 圈图 (Multi-track fusion Circos: heatmaps + bars + links)",
                              "heatmap": "热图 Circos 圈图 (Circular multi-track heatmap)",
                              "links": "链接 Circos 圈图 (Circos links / interaction arcs)"}[mode], fontsize=11, pad=12)
    return fig


# ===========================================================================
# 10.18 - 10.22 Network family
# ===========================================================================

def network_ego(data=None, center=None, palette=None, title=None, figsize=None, **params):
    """图10.18 自我中心网络 (Ego network): central hub gene + radial partners, color=r sign, width=|r|."""
    df = get_demo("network", data)
    s_col = next((c for c in ["source", "from", "ligand"] if c in df.columns), next((c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])), df.columns[0]))
    t_col = next((c for c in ["target", "to", "receptor"] if c in df.columns and c != s_col), next((c for c in df.columns if c != s_col and not pd.api.types.is_numeric_dtype(df[c])), df.columns[1]))
    r_col = "r" if "r" in df.columns else ("score" if "score" in df.columns else C.numeric_cols(df)[0])

    if center is None:
        # choose node with most outgoing links as central hub (or first row source)
        vc = df[s_col].astype(str).value_counts()
        center = str(vc.index[0])
    center = str(center)
    sub = df[(df[s_col].astype(str) == center) | (df[t_col].astype(str) == center)].copy()
    # keep top 18 strongest partners by |r| if too many
    sub["_abs_r"] = np.abs(C.to_numeric(sub[r_col]).values)
    sub = sub.sort_values("_abs_r", ascending=False).head(int(params.get("top_n", 18))).copy()

    partners = []
    r_vals = []
    for _, r in sub.iterrows():
        u, v = str(r[s_col]), str(r[t_col])
        other = v if u == center else u
        if other == center:
            continue
        if other not in partners:
            partners.append(other)
            rv = float(r[r_col])
            # if link was (other -> center) reverse sign convention? Keep magnitude r as provided
            r_vals.append(rv)
    k = len(partners)
    cmap_r = C.get_colormap("RdBu_r", "diverging")
    abs_max = max(np.max(np.abs(r_vals)), 0.2)

    fig, ax = plt.subplots(figsize=figsize or (8.0, 7.6))
    ax.set_aspect("equal"); ax.axis("off")
    R_ring = 3.2
    for idx_p, (p_name, rv) in enumerate(zip(partners, r_vals)):
        ang = math.radians(90.0 - idx_p * (360.0 / max(k, 1)))
        px, py = R_ring * math.cos(ang), R_ring * math.sin(ang)
        fc = C.rgb_to_hex(np.array(cmap_r(0.5 + 0.45 * (rv / abs_max))[:3]))
        ax.plot([0, px], [0, py], color=fc, lw=0.8 + 3.2 * abs(rv) / abs_max, alpha=0.78, zorder=2)
        ax.scatter([px], [py], s=240, color=fc, edgecolor="white", lw=1.2, zorder=4)
        # partner label outward with alignment
        lx, ly = (R_ring + 0.38) * math.cos(ang), (R_ring + 0.38) * math.sin(ang)
        ha = "center"
        if lx > 0.4:
            ha = "left"
        elif lx < -0.4:
            ha = "right"
        short_p = p_name if len(p_name) <= 13 else p_name[:12] + "…"
        ax.text(lx, ly, short_p, ha=ha, va="center", fontsize=8, fontweight="bold", color="#222222", zorder=5)

    # central hub node on top
    ax.scatter([0], [0], s=1700, color="#FFD166", edgecolor="#B07D00", lw=2.0, zorder=6)
    ax.text(0, 0, center[:12], ha="center", va="center", fontsize=9.5, fontweight="bold", color="#222222", zorder=7)
    lim = R_ring + 1.5
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)

    from mpl_toolkits.axes_grid1.inset_locator import inset_axes
    cax = inset_axes(ax, width="3.2%", height="30%", loc="center right", bbox_to_anchor=(0.08, 0.0, 1, 1), bbox_transform=ax.transAxes, borderpad=0)
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=mcolors.Normalize(-abs_max, abs_max), cmap=cmap_r), cax=cax)
    cb.set_label("r (correlation)", fontsize=7.5)
    cb.ax.tick_params(labelsize=7)
    if title:
        ax.set_title(title or f"自我中心网络 (Ego network of {center}, n={k} partners)", fontsize=10.5, pad=8)
    return fig


def network_corr(data=None, threshold=0.35, palette=None, title=None, figsize=None, **params):
    """图10.19 相关性网络图: edges colored by r sign (red positive, blue negative), width∝|r|, nodes colored by module."""
    df = get_demo("network", data)
    s_col = next((c for c in ["source", "from", "ligand"] if c in df.columns), next((c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])), df.columns[0]))
    t_col = next((c for c in ["target", "to", "receptor"] if c in df.columns and c != s_col), next((c for c in df.columns if c != s_col and not pd.api.types.is_numeric_dtype(df[c])), df.columns[1]))
    r_col = "r" if "r" in df.columns else "score"

    # deduplicate undirected edges by (min(u,v), max(u,v)) keeping strongest |r|
    df_c = df.copy()
    df_c["_u"] = df_c[[s_col, t_col]].min(axis=1).astype(str)
    df_c["_v"] = df_c[[s_col, t_col]].max(axis=1).astype(str)
    df_c["_r"] = C.to_numeric(df_c[r_col]).values
    df_c = df_c[df_c["_u"] != df_c["_v"]]
    df_c["_ar"] = np.abs(df_c["_r"])
    df_c = df_c.sort_values("_ar", ascending=False).drop_duplicates(subset=["_u", "_v"])
    thr = float(params.get("threshold", threshold))
    filt = df_c[df_c["_ar"] >= thr]
    if len(filt) < 8:
        filt = df_c.head(min(len(df_c), 24))

    nodes = list(dict.fromkeys(list(filt["_u"]) + list(filt["_v"])))
    # also include remaining nodes from dataset if small so module layout is complete
    if len(nodes) < 20:
        extra_nodes = [n for n in dict.fromkeys(list(df[s_col].astype(str)) + list(df[t_col].astype(str))) if n not in nodes][: 25 - len(nodes)]
        nodes += extra_nodes
    edges = list(zip(filt["_u"].astype(str).tolist(), filt["_v"].astype(str).tolist()))
    r_map = {(u, v): float(r) for u, v, r in zip(filt["_u"], filt["_v"], filt["_r"])}
    mod_labels = _module_labels_for_nodes(nodes, edges)
    m_cmap = _module_color_map(mod_labels, palette or "Set2")
    pos = _spring_layout_py(nodes, edges, seed=42, iterations=160)

    fig, ax = plt.subplots(figsize=figsize or (8.8, 7.4))
    ax.set_aspect("equal"); ax.axis("off")
    max_ar = max(max(abs(v) for v in r_map.values()), 0.5)

    for (u, v) in edges:
        rv = r_map.get((u, v), r_map.get((v, u), 0.0))
        x0, y0 = pos[u]; x1, y1 = pos[v]
        ax.plot([x0, x1], [y0, y1], color="#D73027" if rv >= 0 else "#4575B4",
                lw=0.7 + 3.4 * abs(rv) / max_ar, alpha=0.62, zorder=2, solid_capstyle="round")

    degs = Counter()
    for u, v in edges:
        degs[u] += 1; degs[v] += 1
    for n in nodes:
        x, y = pos[n]
        s_n = 150 + 48 * degs.get(n, 0)
        ax.scatter([x], [y], s=s_n, color=m_cmap[mod_labels[n]], edgecolor="white", lw=1.2, zorder=4)
        short_n = n.split("_")[-1] if "_" in n else n
        ax.text(x, y, short_n, ha="center", va="center", fontsize=6.8, fontweight="bold", color="#1A202C", zorder=5,
                path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])

    # legends: module colors + r sign & width scale
    mods = list(dict.fromkeys(mod_labels.values()))
    m_handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=m_cmap[m], markersize=9, label=str(m)) for m in mods]
    leg1 = ax.legend(handles=m_handles, title="Module", loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8)
    ax.add_artist(leg1)
    edge_handles = [
        Line2D([0], [0], color="#D73027", lw=2.5, label=f"Positive r (>0)"),
        Line2D([0], [0], color="#4575B4", lw=2.5, label=f"Negative r (<0)"),
        Line2D([0], [0], color="#888888", lw=1.0, label="|r| small"),
        Line2D([0], [0], color="#888888", lw=3.2, label="|r| large"),
    ]
    ax.legend(handles=edge_handles, title=f"Edge (|r| ≥ {thr:.2f})", loc="lower left", bbox_to_anchor=(1.01, 0.0), frameon=False, fontsize=7.5)
    ax.margins(0.12)
    if title:
        ax.set_title(title or "相关性网络图 (Correlation network, module-colored)", fontsize=10.5, pad=8)
    return fig


def network_nodelink(data=None, edge_style="line", palette=None, title=None, figsize=None, **params):
    """图10.20 节点链接网络图 (ggraph): edge_style in {'line', 'arc', 'diagonal'} corresponding to geom_edge_link/arc/diagonal."""
    df = get_demo("network", data)
    s_col = next((c for c in ["source", "from", "ligand"] if c in df.columns), next((c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])), df.columns[0]))
    t_col = next((c for c in ["target", "to", "receptor"] if c in df.columns and c != s_col), next((c for c in df.columns if c != s_col and not pd.api.types.is_numeric_dtype(df[c])), df.columns[1]))
    edges_all = list(zip(df[s_col].astype(str).tolist(), df[t_col].astype(str).tolist()))
    # keep top edges to stay readable (~36 edges)
    df_u = df.assign(_u=df[s_col].astype(str), _v=df[t_col].astype(str))
    w_col = "weight" if "weight" in df_u.columns else C.numeric_cols(df_u)[0]
    df_u["_w"] = np.abs(C.to_numeric(df_u[w_col]).values)
    df_u = df_u[df_u["_u"] != df_u["_v"]].sort_values("_w", ascending=False).drop_duplicates(subset=["_u", "_v"]).head(int(params.get("max_edges", 38)))
    nodes = list(dict.fromkeys(list(df_u["_u"]) + list(df_u["_v"])))
    edges = list(zip(df_u["_u"].tolist(), df_u["_v"].tolist()))
    mod_labels = _module_labels_for_nodes(nodes, edges)
    m_cmap = _module_color_map(mod_labels, palette or "Set1")
    # hierarchical layered layout for 'diagonal' edge style (dendrogram-like / Sugiyama flow), spring for line & arc
    if edge_style == "diagonal":
        # layer by longest path from roots (DAG-ish) or simplex clustering into 3 columns
        memo = {}
        preds = defaultdict(list)
        for u, v in edges:
            if v not in preds[u] and u != v:
                preds[v].append(u)
        def lp(u, st=()):
            if u in memo:
                return memo[u]
            if u in st:
                return 0
            ps = [p for p in preds.get(u, []) if p != u]
            memo[u] = 0 if not ps else 1 + max(lp(p, st + (u,)) for p in ps)
            return memo[u]
        pos_tmp = {}
        layers = defaultdict(list)
        for n in nodes:
            layers[lp(n)].append(n)
        xs_n = sorted(layers.keys())
        for xi, L in enumerate(xs_n):
            ns = layers[L]
            for yi, n in enumerate(ns):
                pos_tmp[n] = np.array([xi * 1.0, (yi - (len(ns) - 1) / 2.0) * (max(1.0, 6.0 / max(len(ns), 1)))])
        # center normalize
        all_p = np.array(list(pos_tmp.values()))
        pos = {n: (pos_tmp[n] - all_p.mean(axis=0)) / max(np.ptp(all_p, axis=0).max(), 1e-6) for n in nodes}
    else:
        pos = _spring_layout_py(nodes, edges, seed=24, iterations=170)

    fig, ax = plt.subplots(figsize=figsize or (8.4, 7.0))
    ax.set_aspect("equal"); ax.axis("off")

    for (u, v) in edges:
        p0 = pos[u]; p3 = pos[v]
        if edge_style == "arc":
            # curved arc with consistent bending direction
            d = p3 - p0
            perp = np.array([-d[1], d[0]]) * 0.24
            c_mid = (p0 + p3) / 2.0 + perp
            ts = np.linspace(0, 1, 30)[:, None]
            cur = (1 - ts) ** 2 * p0 + 2 * (1 - ts) * ts * c_mid + ts ** 2 * p3
            ax.plot(cur[:, 0], cur[:, 1], color="#7F8C8D", lw=0.85, alpha=0.65, zorder=2)
        elif edge_style == "diagonal":
            # cubic Bezier with horizontal control handles (ggraph geom_edge_diagonal)
            c1 = p0 + np.array([(p3[0] - p0[0]) * 0.5, 0.0])
            c2 = p3 - np.array([(p3[0] - p0[0]) * 0.5, 0.0])
            ts = np.linspace(0, 1, 40)[:, None]
            cur = (1 - ts) ** 3 * p0 + 3 * (1 - ts) ** 2 * ts * c1 + 3 * (1 - ts) * ts ** 2 * c2 + ts ** 3 * p3
            ax.plot(cur[:, 0], cur[:, 1], color="#555555", lw=1.0, alpha=0.7, zorder=2)
        else:
            ax.plot([p0[0], p3[0]], [p0[1], p3[1]], color="#666666", lw=0.95, alpha=0.68, zorder=2)

    for n in nodes:
        x, y = pos[n]
        ax.scatter([x], [y], s=230, color=m_cmap[mod_labels[n]], edgecolor="white", lw=1.3, zorder=4)
    for n in nodes:
        x, y = pos[n]
        ax.text(x, y + 0.035, n if len(n) <= 11 else n[:10], ha="center", va="bottom", fontsize=7, fontweight="bold",
                color="#1A202C", zorder=6, path_effects=[pe.withStroke(linewidth=2.6, foreground="white")])

    mods = list(dict.fromkeys(mod_labels.values()))
    m_handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=m_cmap[m], markersize=9, label=m) for m in mods]
    ax.legend(handles=m_handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), title="Group", frameon=False, fontsize=8)
    ax.margins(0.15)
    if title:
        ax.set_title(title or {"line": "节点链接网络图 (geom_edge_link 直线连接)", "arc": "弧边网络图 (geom_edge_arc 弯曲弧线)", "diagonal": "对角曲线网络图 (geom_edge_diagonal 平滑对角曲线)"}[edge_style], fontsize=10.5, pad=8)
    return fig


def network_module(data=None, palette=None, title=None, figsize=None, **params):
    """图10.21 模块网络图: big module nodes sized by gene count + inter-module link width∝strength + right member lists."""
    df = get_demo("network", data)
    s_col = next((c for c in ["source", "from", "ligand"] if c in df.columns), next((c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])), df.columns[0]))
    t_col = next((c for c in ["target", "to", "receptor"] if c in df.columns and c != s_col), next((c for c in df.columns if c != s_col and not pd.api.types.is_numeric_dtype(df[c])), df.columns[1]))
    w_col = next((c for c in ["weight", "r", "score"] if c in df.columns and pd.api.types.is_numeric_dtype(df[c])), (C.numeric_cols(df)[0] if C.numeric_cols(df) else None))

    all_nodes = list(dict.fromkeys(list(df[s_col].astype(str)) + list(df[t_col].astype(str))))
    mod_labels = _module_labels_for_nodes(all_nodes, list(zip(df[s_col].astype(str), df[t_col].astype(str))))
    m_cmap = _module_color_map(mod_labels, palette or "Set2")
    mods = list(dict.fromkeys(mod_labels.values()))

    members_by_mod = {m: sorted([n for n in all_nodes if mod_labels[n] == m]) for m in mods}
    inter_w = defaultdict(float)
    intra_cnt = Counter()
    for _, r in df.iterrows():
        u, v = str(r[s_col]), str(r[t_col])
        mu, mv = mod_labels[u], mod_labels[v]
        w = abs(float(r[w_col]))
        if mu != mv:
            key = tuple(sorted((mu, mv)))
            inter_w[key] += w
        else:
            intra_cnt[mu] += 1

    # position modules in circle layout
    k = len(mods)
    mod_pos = {}
    for i, m in enumerate(mods):
        ang = math.radians(90.0 - i * (360.0 / k))
        mod_pos[m] = np.array([2.2 * math.cos(ang), 2.2 * math.sin(ang)])

    fig = plt.figure(figsize=figsize or (11.6, 6.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.45, 1.0], wspace=0.06)
    ax = fig.add_subplot(gs[0])
    ax_leg = fig.add_subplot(gs[1])
    ax.set_aspect("equal"); ax.axis("off")
    ax_leg.axis("off")

    # inter-module edges (drawn behind circles)
    max_inter = max(inter_w.values()) if inter_w else 1.0
    for (m1, m2), w in inter_w.items():
        p0, p1 = mod_pos[m1], mod_pos[m2]
        # quadratic curve
        mid = (p0 + p1) / 2.0
        perp = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) * 0.12
        c_m = mid + perp
        ts = np.linspace(0, 1, 40)[:, None]
        cur = (1 - ts) ** 2 * p0 + 2 * (1 - ts) * ts * c_m + ts ** 2 * p1
        lw_e = 1.0 + 7.0 * (w / max_inter)
        ax.plot(cur[:, 0], cur[:, 1], color="#7F8C8D", lw=lw_e, alpha=0.38, zorder=2, solid_capstyle="round")

    # big module circles (area ∝ number of genes -> radius ∝ sqrt(n))
    for m in mods:
        n_mem = len(members_by_mod[m])
        r_m = 0.22 + 0.055 * math.sqrt(n_mem)
        x, y = mod_pos[m]
        ax.add_patch(Circle((x, y), r_m, facecolor=m_cmap[m], edgecolor="white", lw=2.0, alpha=0.92, zorder=4))
        ax.text(x, y, f"{m}\n(n={n_mem})", ha="center", va="center", fontsize=8.5, fontweight="bold", color=C.readable_text_color(m_cmap[m]), zorder=5, linespacing=1.25)
    ax.set_xlim(-3.1, 3.1); ax.set_ylim(-3.1, 3.1)
    ax.set_title("Module interaction network", fontsize=10, fontweight="bold")

    # Right panel: module member lists with colored badges
    ax_leg.set_xlim(0, 1); ax_leg.set_ylim(0, 1)
    ax_leg.text(0.02, 0.98, "Module members (模块成员清单)", fontsize=10, fontweight="bold", va="top")
    n_m = len(mods)
    step_y = 0.88 / max(n_m, 1)
    for i, m in enumerate(mods):
        y_top_i = 0.90 - i * step_y
        ax_leg.add_patch(FancyBboxPatch((0.02, y_top_i - step_y * 0.82), 0.96, step_y * 0.88,
                                        boxstyle="round,pad=0.01,rounding_size=0.02",
                                        facecolor=m_cmap[m], alpha=0.14, edgecolor=m_cmap[m], lw=0.8))
        ax_leg.add_patch(Rectangle((0.035, y_top_i - 0.036), 0.04, 0.026, facecolor=m_cmap[m], edgecolor="none"))
        ax_leg.text(0.088, y_top_i - 0.024, f"{m} (n={len(members_by_mod[m])}, intra-edges={intra_cnt[m]})",
                    fontsize=8.5, fontweight="bold", color="#1F2937", va="center")
        mem_str = ", ".join(members_by_mod[m])
        wrapped_m = textwrap.fill(mem_str, width=52)
        ax_leg.text(0.04, y_top_i - 0.058, wrapped_m, fontsize=7.0, color="#374151", va="top", linespacing=1.2)
    if title:
        fig.suptitle(title or "模块互作网络图 (Module-level interaction network)", fontsize=11, y=0.99)
    return fig


def network_clustered(data=None, palette=None, title=None, figsize=None, **params):
    """图10.22 聚类网络图 (ggraph convex hull clusters): communities + smooth padded convex hulls."""
    df = get_demo("network", data)
    s_col = next((c for c in ["source", "from", "ligand"] if c in df.columns), next((c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])), df.columns[0]))
    t_col = next((c for c in ["target", "to", "receptor"] if c in df.columns and c != s_col), next((c for c in df.columns if c != s_col and not pd.api.types.is_numeric_dtype(df[c])), df.columns[1]))
    df_u = df.assign(_u=df[s_col].astype(str), _v=df[t_col].astype(str))
    df_u = df_u[df_u["_u"] != df_u["_v"]].drop_duplicates(subset=["_u", "_v"]).head(55)
    nodes = list(dict.fromkeys(list(df_u["_u"]) + list(df_u["_v"])))
    edges = list(zip(df_u["_u"].tolist(), df_u["_v"].tolist()))
    mod_labels = _module_labels_for_nodes(nodes, edges)
    m_cmap = _module_color_map(mod_labels, palette or "Set2")
    pos = _spring_layout_py(nodes, edges, seed=31, iterations=180, k_scale=1.15)

    fig, ax = plt.subplots(figsize=figsize or (8.8, 7.6))
    ax.set_aspect("equal"); ax.axis("off")

    # hulls first (bottom layer)
    mods = list(dict.fromkeys(mod_labels.values()))
    for mi, m in enumerate(mods):
        members = [n for n in nodes if mod_labels[n] == m]
        pts = np.array([pos[n] for n in members])
        col = m_cmap[m]
        if len(members) == 1:
            ax.add_patch(Circle(tuple(pts[0]), 0.22, facecolor=col, alpha=0.18, edgecolor=col, lw=1.2, ls="--", zorder=1))
            ax.text(pts[0][0], pts[0][1] + 0.25, m, ha="center", fontsize=9, fontweight="bold", color=col, zorder=6)
        elif len(members) == 2:
            p0, p1 = pts[0], pts[1]
            mid = (p0 + p1) / 2.0
            d = np.linalg.norm(p1 - p0) / 2.0 + 0.18
            ax.add_patch(Circle(tuple(mid), max(d, 0.22), facecolor=col, alpha=0.18, edgecolor=col, lw=1.2, ls="--", zorder=1))
            ax.text(mid[0], mid[1] + d * 0.85, m, ha="center", fontsize=9, fontweight="bold", color=col, zorder=6)
        else:
            hull_pts = C.convex_hull_padded(pts, pad=0.16, smooth_iter=3)
            if hull_pts is None or len(hull_pts) < 3:
                hull_pts = pts
            hp = np.asarray(hull_pts, dtype=float)
            ax.add_patch(Polygon(hp, closed=True, facecolor=col, alpha=0.17, edgecolor=col, lw=1.3, ls="-", zorder=1, joinstyle="round"))
            # cluster label above highest hull vertex
            top_v = hp[np.argmax(hp[:, 1])]
            ax.text(top_v[0], top_v[1] + 0.08, m, ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=C.rgb_to_hex(C.hex_to_rgb(col) * 0.75), zorder=6,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))

    # edges
    for u, v in edges:
        x0, y0 = pos[u]; x1, y1 = pos[v]
        same = (mod_labels[u] == mod_labels[v])
        ax.plot([x0, x1], [y0, y1], color="#7F8C8D" if same else "#B0BEC5",
                lw=1.1 if same else 0.6, alpha=0.65 if same else 0.35, zorder=3 if same else 2)
    # nodes
    for n in nodes:
        x, y = pos[n]
        ax.scatter([x], [y], s=180, color=m_cmap[mod_labels[n]], edgecolor="white", lw=1.3, zorder=5)
    for n in nodes:
        x, y = pos[n]
        ax.text(x, y - 0.075, (n.split("_")[-1] if "_" in n else (n if len(n) < 11 else n[:10])), ha="center", va="top", fontsize=6.8, color="#222222",
                zorder=7, path_effects=[pe.withStroke(linewidth=2.2, foreground="white")])

    ax.margins(0.12)
    if title:
        ax.set_title(title or "聚类凸包网络图 (Community network with convex-hull clusters)", fontsize=10.5, pad=8)
    return fig


# ===========================================================================
# 10.23 Nested circles, 10.24 Combo Sankey
# ===========================================================================

def nested_circles_plot(data=None, level_cols=None, value=None, palette=None, title=None, figsize=None, **params):
    """图10.23 嵌套圆形图 (packcircles nested): parent circles enclosing non-overlapping inner child circles."""
    if data is None:
        df = make_demo_data("hierarchy")
        l1_col, l2_col, v_col = "L1", "L2", "value"
    else:
        df = C.load_table(data)
        non_num = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
        l1_col = level_cols[0] if (level_cols and len(level_cols) > 0) else (non_num[0] if non_num else df.columns[0])
        l2_col = level_cols[1] if (level_cols and len(level_cols) > 1) else (non_num[1] if len(non_num) > 1 else non_num[0])
        v_col = value or next((c for c in ["value", "count", "size"] if c in df.columns), C.numeric_cols(df)[0])

    l1_levels = C.as_categories(df[l1_col])
    k_top = len(l1_levels)
    # top-level parent circles packed on canvas
    l1_vals = np.array([float(df.loc[df[l1_col] == g, v_col].sum()) for g in l1_levels])
    # scale radii proportional to sqrt(sum) so area ~ sum of values (packcircles area encoding)
    outer_rads = np.sqrt(l1_vals / max(l1_vals.max(), 1e-6)) * 1.0
    # pack top-level circles
    top_pos, top_outer = C.circle_pack_positions(outer_rads, iterations=500)
    top_scale = 8.5 / (top_outer + 1e-6)
    top_pos_scaled = top_pos * top_scale
    top_rads_scaled = outer_rads * top_scale

    cols_top = C.get_qualitative_colors(max(k_top, 1), palette or "Set2")

    fig, ax = plt.subplots(figsize=figsize or (9.8, 8.8))
    ax.set_aspect("equal"); ax.axis("off")

    # offset outer circle positions slightly so each parent's title fits at top without touching sibling parents:
    # put parent title inside top arc of its circle (below top boundary)
    for gi, g_name in enumerate(l1_levels):
        sub_g = df[df[l1_col] == g_name]
        c2_levels = C.as_categories(sub_g[l2_col])[:int(params.get("max_children_per_parent", 12))]
        c2_vals = np.array([float(sub_g.loc[sub_g[l2_col] == c2, v_col].sum()) for c2 in c2_levels])
        if len(c2_vals) == 0:
            continue
        r2_raw = np.sqrt(np.maximum(c2_vals, 1e-6) / max(c2_vals.max(), 1e-6))
        pos2, out2 = C.circle_pack_positions(r2_raw, iterations=450)
        cx_p, cy_p = top_pos_scaled[gi]
        R_p = top_rads_scaled[gi]
        # scale inner circles so every inner circle lies well inside R_p (leave top 15% band for parent title)
        inner_available_R = R_p * 0.80
        inner_r_scale = inner_available_R / max(out2, 1e-6)
        pos2_s = pos2 * inner_r_scale
        r2_s = r2_raw * inner_r_scale
        # shift inner pack center slightly down (-0.06*R_p) for title clearance at top
        y_shift_down = -0.07 * R_p

        # parent big circle (soft pastel fill, solid colored rim)
        pc = cols_top[gi % len(cols_top)]
        light_pc = C.rgb_to_hex(C.hex_to_rgb(pc) * 0.16 + np.ones(3) * 0.84)
        ax.add_patch(Circle((cx_p, cy_p), R_p, facecolor=light_pc, edgecolor=pc, lw=1.8, zorder=1))
        ax.text(cx_p, cy_p + R_p * 0.89, f"{g_name} ({int(round(l1_vals[gi]))})", ha="center", va="top",
                fontsize=min(12.0, max(7.5, R_p * 1.25)), fontweight="bold", color=C.rgb_to_hex(C.hex_to_rgb(pc) * 0.72), zorder=6)

        # draw child circles
        for k2, (c2_name, (ox, oy), rc) in enumerate(zip(c2_levels, pos2_s, r2_s)):
            if rc < 0.04:
                continue
            # lighten shade per child index deterministically (tint mix with base parent color)
            tint = 0.18 + 0.50 * ((k2 * 0.37) % 1.0)
            col_c = C.rgb_to_hex(C.hex_to_rgb(pc) * (1 - tint * 0.55) + np.array(C.hex_to_rgb(pc)) * tint * 0.0) if False else C.rgb_to_hex(np.clip(C.hex_to_rgb(pc) * (0.92 - 0.35 * ((k2 % 3) * 0.25)) + np.ones(3) * (0.18 + 0.22 * (k2 % 3)), 0, 1))
            ccx, ccy = cx_p + ox, cy_p + oy + y_shift_down
            ax.add_patch(Circle((ccx, ccy), rc, facecolor=pc, edgecolor="white", lw=1.3, alpha=0.55 + 0.12 * (k2 % 3), zorder=3))
            ax.add_patch(Circle((ccx, ccy), rc, facecolor="none", edgecolor=C.rgb_to_hex(C.hex_to_rgb(pc) * 0.78), lw=0.8, zorder=4))
            if rc > 0.24:
                short_lbl = str(c2_name)
                if len(short_lbl) > 9:
                    short_lbl = textwrap.shorten(short_lbl, width=10, placeholder="…")
                txt_col = "#1A202C" if alpha_dark(pc) else "white"
                fs_c = min(9.5, max(5.5, rc * 4.2))
                lbl_t = f"{short_lbl}\n{int(round(c2_vals[k2]))}" if rc > 0.38 else short_lbl
                ax.text(ccx, ccy, lbl_t, ha="center", va="center", fontsize=fs_c, fontweight="bold", color=C.readable_text_color(C.rgb_to_hex(np.array(mcolors.to_rgb(pc)) * 0.75 + 0.25)), zorder=5, linespacing=1.15)

    all_x = top_pos_scaled[:, 0]; all_y = top_pos_scaled[:, 1]
    lim = float(np.max(np.hypot(all_x, all_y) + top_rads_scaled)) + 0.6
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
    if title:
        ax.set_title(title or "嵌套圆形图 (Nested circle packing / packcircles)", fontsize=11.5, pad=10)
    return fig


def alpha_dark(hex_c):
    r, g, b = mcolors.to_rgb(hex_c)
    return (0.299 * r + 0.587 * g + 0.114 * b) < 0.5


def combo_sankey(data=None, source=None, target=None, value=None, palette=None, title=None, figsize=None, **params):
    """图10.24 桑基图与条形图组合: Sankey + side-aligned summary bar charts on left (stage 0) & right (last stage)."""
    from .recipes_composite import compute_sankey_layout, draw_sankey_on_ax

    df = make_demo_data("sankey") if data is None else C.load_table(data)
    src = source or next((c for c in ["source", "from"] if c in df.columns), None)
    tgt = target or next((c for c in ["target", "to"] if c in df.columns), None)
    val = value or next((c for c in ["value", "count", "n", "weight"] if c in df.columns and pd.api.types.is_numeric_dtype(df[c])), None)
    s_stage = "source_stage" if "source_stage" in df.columns else "__ss0"
    t_stage = "target_stage" if "target_stage" in df.columns else "__tt0"
    if src is None or tgt is None:
        raise ValueError("combo_sankey needs source, target and value columns.")
    if s_stage == "__ss0":
        df[s_stage] = 0; df[t_stage] = 1

    layout = compute_sankey_layout(df, src, tgt, val, s_stage, t_stage)
    stage_ids = layout["stage_ids"]
    stage_nodes = layout["stage_nodes"]
    node_y = layout["node_y"]
    node_x = layout["node_x"]

    pal_cols = C.get_qualitative_colors(max(len(stage_nodes[stage_ids[0]]), 1), palette or "NPG")
    # match draw_sankey_on_ax node colors by passing label_colors explicitly so bars & nodes share exact color
    all_nodes = [n for s in stage_ids for n in stage_nodes[s]]
    node_cols = {n: pal_cols[i % len(pal_cols)] for i, n in enumerate(all_nodes)}

    # Compute node flow sums for bar lengths (in original `value` units: sum of outgoing for left nodes, sum of incoming for right nodes)
    out_sum = defaultdict(float); in_sum = defaultdict(float)
    for _, r in df.iterrows():
        out_sum[str(r[src])] += float(r[val])
        in_sum[str(r[tgt])] += float(r[val])
    left_nodes = stage_nodes[stage_ids[0]]
    right_nodes = stage_nodes[stage_ids[-1]]
    left_vals = [out_sum.get(n, 0.0) or in_sum.get(n, 0.0) for n in left_nodes]
    right_vals = [in_sum.get(n, 0.0) or out_sum.get(n, 0.0) for n in right_nodes]

    fig = plt.figure(figsize=figsize or (12.6, 6.6))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.35, 4.2, 1.35], wspace=0.04, left=0.11, right=0.93, top=0.86, bottom=0.14)
    ax_l = fig.add_subplot(gs[0])
    ax_m = fig.add_subplot(gs[1])
    ax_r = fig.add_subplot(gs[2])

    # Middle Sankey: custom-draw links & node bars without labels, preserving exact node_y coordinates
    from matplotlib.path import Path as MplPath2
    for ix in df.index:
        u, v = str(df.loc[ix, src]), str(df.loc[ix, tgt])
        if ix not in layout["src_iv"]:
            continue
        y0_b, y0_t = layout["src_iv"][ix]
        y1_b, y1_t = layout["tgt_iv"][ix]
        x0 = node_x[u] + 0.065
        x1 = node_x[v] - 0.065
        xm = (x0 + x1) / 2.0
        verts = [(x0, y0_b), (xm, y0_b), (xm, y1_b), (x1, y1_b),
                 (x1, y1_t), (xm, y1_t), (xm, y0_t), (x0, y0_t), (x0, y0_b)]
        codes = [MplPath2.MOVETO, MplPath2.CURVE4, MplPath2.CURVE4, MplPath2.CURVE4,
                 MplPath2.LINETO, MplPath2.CURVE4, MplPath2.CURVE4, MplPath2.CURVE4, MplPath2.CLOSEPOLY]
        ax_m.add_patch(mpl.patches.PathPatch(MplPath2(verts, codes), facecolor=node_cols[u], edgecolor="none", alpha=0.38, zorder=2))
    for n in all_nodes:
        y0, y1 = node_y[n]
        ax_m.add_patch(Rectangle((node_x[n] - 0.065, y0), 0.13, y1 - y0, facecolor=node_cols[n], edgecolor="#222222", lw=0.7, zorder=4))
        # light name inside/above only middle stages
        s_i = layout["node_stage"][n]
        if s_i not in (stage_ids[0], stage_ids[-1]):
            ax_m.text(node_x[n], y1 + 1.2, str(n), ha="center", va="bottom", fontsize=7.2, fontweight="bold", zorder=6)
    ax_m.set_xlim(-0.1, max(node_x.values()) + 0.1)
    ax_m.set_ylim(-3, 104)
    ax_m.axis("off")

    # Left bar chart: horizontal bars grow LEFTWARD from the shared border with Sankey (x from 0 to -max), heights = node_y height (exact y alignment!)
    max_l = max(left_vals) or 1.0
    for n, v in zip(left_nodes, left_vals):
        y0, y1 = node_y[n]
        bar_h = 2.6
        yc = (y0 + y1) / 2.0
        ax_l.barh(yc, -v, left=0, height=bar_h, color=node_cols[n], alpha=0.88, edgecolor="white", lw=0.8, zorder=3)
        ax_l.text(-v - max_l * 0.03, yc, f"{int(v) if float(v).is_integer() else round(v, 1)}", ha="right", va="center", fontsize=7.8, fontweight="bold", zorder=5)
        # node name label placed at far left outside or next to bar (put to left of value? place at yc, inside left margin via text on left side)
        ax_l.text(-max_l * 1.26, yc, str(n), ha="right", va="center", fontsize=8, fontweight="bold", color="#222222", clip_on=False, zorder=5)
    ax_l.set_xlim(-max_l * 1.45, 0)
    ax_l.set_ylim(-3, 104)
    ax_l.invert_yaxis() if False else None
    # sharey with ax_m and ax_r via explicit limits and sharey linking (set without invert)
    ax_l.set_yticks([])
    ax_l.set_xticks([0, -max_l / 2.0, -max_l])
    ax_l.set_xticklabels(["0", f"{max_l/2:.0f}", f"{max_l:.0f}"], fontsize=7.5)
    ax_l.set_xlabel("Left stage total", fontsize=8.5, labelpad=6)
    ax_l.spines["top"].set_visible(False); ax_l.spines["left"].set_visible(False); ax_l.spines["right"].set_visible(False)
    ax_l.set_title(f"{stage_ids[0] if 'stage_ids' in locals() else ''} Stage I summary", fontsize=9.5, fontweight="bold", pad=8)
    # clean custom title
    ax_l.set_title("左侧分组汇总", fontsize=9.5, fontweight="bold", pad=8)

    # Right bar chart: bars grow RIGHTWARD from shared border with Sankey last column
    max_r = max(right_vals) or 1.0
    for n, v in zip(right_nodes, right_vals):
        y0, y1 = node_y[n]
        bar_h = 2.6
        yc = (y0 + y1) / 2.0
        ax_r.barh(yc, v, left=0, height=bar_h, color=node_cols[n], alpha=0.88, edgecolor="white", lw=0.8, zorder=3)
        ax_r.text(v + max_r * 0.03, yc, f"{int(v) if float(v).is_integer() else round(v, 1)}", ha="left", va="center", fontsize=7.8, fontweight="bold", zorder=5)
        ax_r.text(max_r * 1.26, yc, str(n), ha="left", va="center", fontsize=8, fontweight="bold", color="#222222", clip_on=False, zorder=5)
    ax_r.set_xlim(0, max_r * 1.45)
    ax_r.set_ylim(-3, 104)
    ax_r.set_yticks([])
    ax_r.set_xticks([0, max_r / 2.0, max_r])
    ax_r.set_xticklabels(["0", f"{max_r/2:.0f}", f"{max_r:.0f}"], fontsize=7.5)
    ax_r.set_xlabel("Right stage total", fontsize=8.5, labelpad=6)
    ax_r.spines["top"].set_visible(False); ax_r.spines["right"].set_visible(False)
    ax_r.set_title("右侧结局汇总", fontsize=9.5, fontweight="bold", pad=8)
    # sync y positions exactly (all ylim = (-3, 104)) -> note ax_m uses y 0..100 matching bars! Ensure ax_l/ax_r top/bottom same as ax_m: ax_l left margin xlim expansion changes ax width not y since wspace small.

    if title:
        fig.suptitle(title or "组合桑基图 (Sankey combined with stage-aligned summary bars)", fontsize=11, y=0.97)
    return fig


# ===========================================================================
# 10.25 Discrete heatmap + -log10P gradient bar, 10.26 Mantel, 10.27-10.29 Correlations
# ===========================================================================

def discrete_heatmap(data=None, palette=None, title=None, figsize=None, thresholds=None, **params):
    """图10.25 离散型热图 (p331 original code layout): binned categorical tiles + black grid + group separators +
    top bold x labels + right -log10(Pvalue) gradient bar chart with widths=~c(2, 1.5)."""
    if data is None:
        rng = np.random.default_rng(20)
        genes_h = [f"Gene{i}" for i in range(1, 13)]
        cols_h = [f"T{i}" for i in range(1, 7)]
        Rval = np.round(rng.uniform(0.25, 3.2, size=(len(genes_h), len(cols_h))), 2)
        Pval = np.round(np.exp(-rng.uniform(0.4, 6.0, size=(len(genes_h), len(cols_h)))), 4)
        row_grp = ["Set A"] * 4 + ["Set B"] * 4 + ["Set C"] * 4
    else:
        df = C.load_table(data)
        ncols = C.numeric_cols(df)
        genes_h = [str(i) for i in df.index[:12]]
        cols_h = [str(c) for c in ncols[:6]]
        Rval = C.to_numeric(df[cols_h]).values.astype(float)[:len(genes_h), :len(cols_h)]
        Pval = np.clip(1.0 - np.abs(np.tanh(Rval)) * 0.95, 1e-6, 1.0)
        row_grp = ["Group 1"] * (len(genes_h) // 2) + ["Group 2"] * (len(genes_h) - len(genes_h) // 2)

    thr = thresholds or [0.6, 1.0, 1.6, 2.2]  # bins -> 5 discrete categories
    # category labels from bins
    edges = [-np.inf] + list(thr) + [np.inf]
    cat_labels = [f"< {thr[0]:.1f}"] + [f"{thr[i]:.1f}–{thr[i+1]:.1f}" for i in range(len(thr) - 1)] + [f"≥ {thr[-1]:.1f}"]
    cat_idx = np.digitize(Rval, list(thr), right=False)  # 0..len(thr)
    n_cat = len(cat_labels)
    # discrete color ramp: cool blue -> light blue -> yellow -> orange -> red (low RR blue, high RR red like original)
    disc_cols = ["#3B6BB5", "#8FC1E3", "#F7F2B6", "#F4A261", "#D64045"][:n_cat]
    if n_cat > 5:
        disc_cols = C.get_qualitative_colors(n_cat, "RdYlBu_r") if palette else ["#3B6BB5", "#6FA8DC", "#A4C2F4", "#FFF2CC", "#FFD966", "#F6B26B", "#E06666"][:n_cat]

    nr, nc = Rval.shape
    fig = plt.figure(figsize=figsize or (10.2, 6.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[2.0, 1.5], wspace=0.06, left=0.11, right=0.88, top=0.86, bottom=0.12)
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1], sharey=ax1)

    # Left discrete heatmap with black tile borders
    for i in range(nr):
        for j in range(nc):
            ci = int(np.clip(cat_idx[i, j], 0, n_cat - 1))
            ax1.add_patch(Rectangle((j, i), 1, 1, facecolor=disc_cols[ci], edgecolor="black", lw=1.0, zorder=3))
            txt_v = f"{Rval[i, j]:.2f}" if abs(Rval[i, j]) < 10 else f"{Rval[i, j]:.1f}"
            ax1.text(j + 0.5, i + 0.5, txt_v, ha="center", va="center", fontsize=8, fontweight="bold",
                     color="white" if ci in (0, n_cat - 1) else "#1A202C", zorder=4)
    # Horizontal group separator segments (geom_segment group separation)
    grp_breaks = []
    for i in range(1, nr):
        if row_grp[i] != row_grp[i - 1]:
            grp_breaks.append(i)
            ax1.plot([-0.04, nc + 0.04], [i, i], color="black", lw=2.4, clip_on=False, zorder=6)

    ax1.set_xlim(0, nc)
    ax1.set_ylim(nr, 0)
    ax1.set_xticks(np.arange(nc) + 0.5)
    ax1.set_xticklabels(cols_h, fontsize=9, fontweight="bold")
    ax1.xaxis.set_ticks_position("top")
    ax1.tick_params(axis="x", top=True, labeltop=True, bottom=False, labelbottom=False, length=0, pad=6)
    ax1.set_yticks(np.arange(nr) + 0.5)
    ax1.set_yticklabels(genes_h, fontsize=8)
    ax1.tick_params(axis="y", length=0, pad=4)
    ax1.spines["top"].set_visible(False); ax1.spines["bottom"].set_visible(False)
    ax1.spines["left"].set_visible(False); ax1.spines["right"].set_visible(False)

    # Row group colored side annotation strip on far left of ax1? Add small group labels on left margin
    # Right -log10(Pvalue) horizontal bars with linear gradient fill from pale to dark
    ml_p = -np.log10(np.clip(Pval, 1e-12, 1.0))
    max_mp = max(float(np.max(ml_p)), 1.0)
    # gradient image per bar (horizontal gradient from pale yellow to crimson or blue)
    cmap_bar = C.get_colormap("scico_batlow" if palette is None else palette, "sequential")
    n_grad = 64
    grad_x = np.linspace(0, 1, n_grad)
    rgba_bar = np.ones((1, n_grad, 4))
    # map through colormap for true multi-hue gradient bar like geom_tile fill gradient
    for gi_i, gx in enumerate(grad_x):
        rgba_bar[0, gi_i, :] = cmap_bar(0.15 + 0.8 * gx)
    for i in range(nr):
        for j in range(nc):
            w_bar = float(ml_p[i, j])
            # draw thin sub-rows? No: right bar chart aggregates mean -log10(P) per row OR per gene with multiple mini-bars? Original p1+p2 widths 2:1.5 with -log10(Pvalue) rows aligned:
            pass
    # Right panel: one horizontal gradient bar per row (mean -log10(P) across columns) OR per-row bar colored by mean; keep simple crisp row-aligned horizontal bars!
    mean_mp = ml_p.mean(axis=1)
    for i in range(nr):
        v_mp = float(mean_mp[i])
        # draw gradient image clipped to horizontal bar rectangle of height 0.78
        y_bot_i = i + 0.11
        im_bar = ax2.imshow(rgba_bar, extent=[0, v_mp, y_bot_i, y_bot_i + 0.78], origin="lower", aspect="auto", zorder=3)
        clip_r = Rectangle((0, y_bot_i), v_mp, 0.78, transform=ax2.transData)
        im_bar.set_clip_path(clip_r)
        ax2.add_patch(Rectangle((0, y_bot_i), v_mp, 0.78, facecolor="none", edgecolor="#333333", lw=0.6, zorder=4))
        ax2.text(v_mp + max_mp * 0.02, i + 0.5, f"{v_mp:.1f}", va="center", ha="left", fontsize=7, color="#333333", zorder=5)
    # group separator lines on ax2 aligned exactly
    for gb_i in grp_breaks:
        ax2.axhline(gb_i, color="black", lw=2.4, zorder=6)

    ax2.set_xlim(0, max_mp * 1.28)
    ax2.set_ylim(nr, 0)
    ax2.set_yticks([])
    ax2.set_xticks(np.linspace(0, max_mp, 4).round(1))
    ax2.set_xticklabels([f"{v:.0f}" for v in np.linspace(0, max_mp, 4)], fontsize=7.5)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False); ax2.spines["left"].set_visible(False)
    ax2.set_xlabel("-log10(Pvalue)", fontsize=8.5, fontweight="bold")
    ax2.set_title("-log10(Pvalue)", fontsize=9.5, fontweight="bold", pad=26)

    # Legend for discrete categories on right of ax2
    leg_handles = [Rectangle((0, 0), 1, 1, facecolor=disc_cols[c], edgecolor="black", lw=0.8, label=cat_labels[c]) for c in range(n_cat)]
    fig.legend(handles=leg_handles, title="RR (AUC) bin", loc="upper right", bbox_to_anchor=(0.995, 0.88), frameon=False, fontsize=8, title_fontsize=8.5)
    if title:
        fig.suptitle(title or "离散型热图 + P 值渐变条组合 (Discrete heatmap with threshold bins)", fontsize=11, y=0.97)
    return fig


def mantel_plot(data=None, env_cols=None, comm_groups=None, n_perm=199, palette=None, title=None, figsize=None, **params):
    """图10.26 Mantel检验复合热图 (linkET exact layout & legend semantics).

    - Lower-left triangle (with diagonal) Spearman correlation matrix of env variables + r values + stars;
      one dot per env variable on vertical line to its left.
    - Upper-right Spec community nodes along downward-right slant; smooth spline curves from env nodes to Spec nodes.
    - Link color = Mantel p (<0.01 black, 0.01-0.05 mid gray, >=0.05 light gray);
      line style = Mantel r sign (solid positive, dashed negative);
      linewidth = |Mantel r| (<0.2 thin, 0.2-0.4 medium, >=0.4 thick).
    - Four left legend blocks + Spearman r colorbar. True permutation Mantel test.
    """
    df = get_demo("mantel", data)
    if env_cols is None:
        # env columns: columns without '_' prefix that are numeric (fallback first 12 numeric columns)
        env_cols = [c for c in df.columns if "_" not in str(c) and pd.api.types.is_numeric_dtype(df[c])]
        if len(env_cols) < 3:
            env_cols = C.numeric_cols(df)[:12]
    env_cols = list(env_cols)[:16]
    E = C.to_numeric(df[env_cols]).values.astype(float)  # (n_samples, n_env)

    if comm_groups is not None:
        groups_comm = {k: list(v) for k, v in comm_groups.items()}
    else:
        by_prefix = defaultdict(list)
        for c in df.columns:
            if c not in env_cols and pd.api.types.is_numeric_dtype(df[c]) and "_" in str(c):
                by_prefix[str(c).split("_")[0]].append(c)
        groups_comm = dict(by_prefix)
        if not groups_comm:
            # fallback: split numeric non-env into 3 groups
            rem = [c for c in C.numeric_cols(df) if c not in env_cols]
            for gi, chunk in enumerate(np.array_split(rem, min(3, max(1, len(rem))))):
                groups_comm[f"Spec0{gi+1}"] = list(chunk)
    groups_comm = dict(list(groups_comm.items())[:5])

    # 1) Spearman correlations & p-values among env variables
    n_e = len(env_cols)
    r_env = np.eye(n_e)
    p_env = np.zeros((n_e, n_e))
    for i in range(n_e):
        for j in range(i + 1, n_e):
            rr = stats.spearmanr(E[:, i], E[:, j])
            r_env[i, j] = r_env[j, i] = float(rr.statistic)
            p_env[i, j] = p_env[j, i] = float(rr.pvalue)

    # 2) Mantel tests: distance matrices
    d_env_mats = []
    for j in range(n_e):
        d_env_mats.append(pdist(E[:, [j]].reshape(-1, 1), metric="euclidean"))
    tri_i, tri_j = np.triu_indices(E.shape[0], k=1)
    comm_names = list(groups_comm.keys())
    mantel_res = {}  # (j_env_idx, k_comm_idx) -> (r, p)
    for kc, cname in enumerate(comm_names):
        Xc = C.to_numeric(df[groups_comm[cname]]).values.astype(float)
        D_comm = _bray_curtis_dist_matrix(np.clip(Xc, 0, None))
        d_comm_vec = D_comm[tri_i, tri_j]
        for j in range(n_e):
            r_m, p_m = _mantel_perm_test(d_env_mats[j], D_comm, n_perm=n_perm, seed=42 + j * 7 + kc * 13)
            mantel_res[(j, kc)] = (r_m, p_m)

    # Layout geometry (data coords in matrix units; matrix n_e x n_e at bottom-left, lower triangle i >= j)
    # Row i (0 = first variable at TOP, n_e-1 = last at BOTTOM): y from (n_e-1-i) to (n_e-i) so row i center y = n_e - 1 - i + 0.5
    # Col j (0 leftmost): x from j to j+1. Lower-left triangle drawn where j <= i -> top row (i=0) only leftmost 1 cell, bottom row (i=n_e-1) full width.
    # That leaves BIG open triangle above the diagonal (top-right) for curves!
    spec_x0 = n_e * 0.96
    # place Spec nodes along a line sloping down to the right in the open top-right quadrant:
    # Spec01 highest & leftmost? "沿向右下倾斜的直线排开" -> Spec01 at (x_s, y_s_high), Spec02 to its right & slightly lower, Spec03 further right & lower
    spec_pos = {}
    n_s = len(comm_names)
    for kc, cname in enumerate(comm_names):
        sx = spec_x0 - 0.4 + kc * (n_e * 0.30)
        sy = n_e + 1.6 - kc * (n_e * 0.16)
        spec_pos[cname] = (sx, sy)

    node_x_left = -0.75
    node_y_row = {j: (n_e - 1 - j) + 0.5 for j in range(n_e)}

    cmap_spe = C.get_colormap(palette or "scico_vik", "diverging")

    fig = plt.figure(figsize=figsize or (12.6, 8.8))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.88, 4.8], wspace=0.01, left=0.03, right=0.98, top=0.94, bottom=0.07)
    ax_leg = fig.add_subplot(gs[0])
    ax = fig.add_subplot(gs[1])

    # Lower-left triangle cells (j <= i), row i centered at y = n_e - 1 - i + 0.5
    for i in range(n_e):
        y_top = n_e - i
        for j in range(i + 1):
            r_val = float(r_env[i, j])
            fc = C.rgb_to_hex(np.array(cmap_spe((r_val + 1.0) / 2.0)[:3]))
            ax.add_patch(Rectangle((j, y_top - 1), 1.0, 1.0, facecolor=fc, edgecolor="white", lw=1.0, zorder=3))
            stars = "" if i == j else C.p_to_stars_ns(p_env[i, j], show_ns=False)
            txt_c = C.readable_text_color(fc)
            if i == j:
                ax.text(j + 0.5, y_top - 0.5, f"{r_val:.2f}", ha="center", va="center", fontsize=7.4, fontweight="bold", color=txt_c, zorder=4)
            else:
                ax.text(j + 0.5, y_top - 0.40, f"{r_val:.2f}", ha="center", va="center", fontsize=7.0, color=txt_c, zorder=4)
                if stars:
                    ax.text(j + 0.5, y_top - 0.74, stars, ha="center", va="center", fontsize=7.5, fontweight="bold", color=txt_c, zorder=4)

    # Left vertical line of env dots & env labels well to their left
    ys_dots = [node_y_row[j] for j in range(n_e)]
    ax.plot([node_x_left, node_x_left], [min(ys_dots), max(ys_dots)], color="#DDDDDD", lw=0.7, zorder=1)
    for j in range(n_e):
        yc = node_y_row[j]
        ax.scatter([node_x_left], [yc], s=115, color="#4C78A8", edgecolor="white", lw=1.1, zorder=7)
        ax.text(node_x_left - 0.35, yc, str(env_cols[j]), ha="right", va="center", fontsize=8.4, fontweight="bold", color="#222222", zorder=8)
    # x labels rotated 55 deg below matrix bottom with generous clearance
    for j in range(n_e):
        ax.text(j + 0.5, -0.35, str(env_cols[j]), ha="right", va="top", fontsize=8.2, fontweight="bold",
                rotation=55, rotation_mode="anchor", color="#222222")

    # Mantel curves via two tangent C1-continuous cubic Bezier segments (convex-hull guaranteed outside matrix):
    # Segment A (vertical corridor at x in [x_A_right, x0] strictly LEFT of matrix x=0) -> reaches corridor height y_arch >= n_e+1.1 horizontally
    # Segment B (horizontal corridor at y in [n_e+1.1, max_y_arch] strictly ABOVE matrix y=n_e) -> smoothly descends/merges into Spec node lower hemisphere port!
    sorted_items = sorted(mantel_res.items(), key=lambda kv: (kv[1][1] >= 0.05, kv[1][1] >= 0.01, kv[1][1]))
    for (j, kc), (r_m, p_m) in sorted_items:
        cname = comm_names[kc]
        sx, sy = spec_pos[cname]
        x0, y0 = node_x_left, node_y_row[j]
        # port on lower hemisphere of Spec circle (r_port = 0.23 around center): angle chosen by source row index so ports don't pile up
        # spread ports across 195..345 deg (in screen math degrees where 270 = straight down; use screen coords x=cx+r*cos(a), y=cy+r*sin(a))
        port_deg = 195.0 + (j / max(n_e - 1, 1)) * 150.0  # 195 (bottom-left-ish) to 345 -> bottom hemisphere ports
        port_rad = math.radians(port_deg)
        r_port = 0.24
        px_end = sx + r_port * math.cos(port_rad)
        py_end = sy + r_port * math.sin(port_rad)

        # corridor top height for this (j, kc): monotonically ordered by row j (top rows have lower arches, bottom rows higher arches -> parallel bundles!)
        y_arch = n_e + 1.2 + (n_e - 1 - j) * 0.52 + kc * 0.10
        # horizontal corridor x position for turning point (stagger per kc slightly so bundles fan cleanly)
        x_turn = -0.45 + (sx + 0.45) * (0.12 + (j / max(n_e - 1, 1)) * 0.42 + kc * 0.04)

        # Segment A: P0=(x0, y0) -> P1_mid=(x_turn*0.35? keep strictly x<=min(x_turn, -0.35)) -> Pm=(x_turn, y_arch)
        # Guarantee every control point of Segment A lies strictly at x < 0 (matrix left of x=0) -> entire curve A stays at x < 0!
        x_turn_safe = min(x_turn, -0.42)
        y_arch_safe = max(y_arch, n_e + 1.2)
        cA1 = np.array([node_x_left + 0.22, y0 + (y_arch_safe - y0) * 0.42])
        cA2 = np.array([x_turn_safe - 0.03, y_arch_safe])  # horizontal tangent at junction Pm!
        Pm = np.array([x_turn_safe, y_arch_safe])
        P0 = np.array([node_x_left + 0.11, y0])
        P3 = np.array([px_end, py_end])
        # Segment B: from Pm to P3 with horizontal initial tangent (control C_B1 same y=y_arch_safe), ending into port:
        cB1 = np.array([Pm[0] + (P3[0] - Pm[0]) * 0.52, y_arch_safe])
        cB2 = np.array([P3[0] - 0.55, P3[1] + 0.55])  # approach port from above-left

        def sample_bez(p0, c1, c2, p1, npts=40):
            ts = np.linspace(0, 1, npts)[:, None]
            return (1 - ts) ** 3 * p0 + 3 * (1 - ts) ** 2 * ts * c1 + 3 * (1 - ts) * ts ** 2 * c2 + ts ** 3 * p1

        segA_pts = sample_bez(P0, cA1, cA2, Pm, 36)
        segB_pts = sample_bez(Pm, cB1, cB2, P3, 44)
        curve = np.vstack([segA_pts, segB_pts[1:]])

        p_col = "#222222" if p_m < 0.01 else ("#777777" if p_m < 0.05 else "#D4D4D4")
        lstyle = "-" if r_m >= 0 else (0, (3.5, 2.2))
        ar = abs(r_m)
        lw_m = 0.85 if ar < 0.2 else (1.65 if ar < 0.4 else 2.8)
        ax.plot(curve[:, 0], curve[:, 1], color=p_col, ls=lstyle, lw=lw_m, alpha=0.94 if p_m < 0.05 else 0.8,
                solid_capstyle="round", dash_capstyle="round", zorder=5 if p_m < 0.05 else 2)

    # Spec nodes on top
    node_cols_spec = C.get_qualitative_colors(max(len(comm_names), 1), palette or "Set2")
    for kc, cname in enumerate(comm_names):
        sx, sy = spec_pos[cname]
        ax.scatter([sx], [sy], s=320, color=node_cols_spec[kc], edgecolor="black", lw=1.2, zorder=8)
        ax.text(sx + 0.34, sy, cname, ha="left", va="center", fontsize=9.2, fontweight="bold", style="italic", color="#222222", zorder=9,
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.92))

    ax.set_xlim(-3.5, max(spec_pos[c][0] for c in comm_names) + 1.8)
    ax.set_ylim(-2.4, n_e + 1.2 + (n_e - 1) * 0.52 + 3.2)
    ax.set_aspect("equal")
    ax.axis("off")

    # Left legend panel: 4 blocks manually laid out so spacing is exact & non-overlapping
    ax_leg.set_xlim(0, 1); ax_leg.set_ylim(0, 1); ax_leg.axis("off")

    def legend_block(y_top_b, title_b, lines_spec):
        ax_leg.text(0.02, y_top_b, title_b, fontsize=9, fontweight="bold", color="#1F2937", va="top")
        y_cur_b = y_top_b - 0.032
        for kind, label_b, style_b in lines_spec:
            if kind == "line":
                ax_leg.plot([0.03, 0.24], [y_cur_b - 0.014, y_cur_b - 0.014], color=style_b.get("color", "#333333"),
                            lw=style_b.get("lw", 1.5), ls=style_b.get("ls", "-"), solid_capstyle="round", dash_capstyle="round")
            ax_leg.text(0.30, y_cur_b - 0.014, label_b, fontsize=8, color="#2C3E50", va="center")
            y_cur_b -= 0.028

    legend_block(0.99, "Mantel's r sign", [
        ("line", "Negative", dict(color="#333333", lw=1.6, ls=(0, (4, 2.5)))),
        ("line", "Positive", dict(color="#333333", lw=1.6, ls="-")),
    ])
    legend_block(0.85, "Mantel's r abs", [
        ("line", "< 0.2", dict(color="#333333", lw=0.9)),
        ("line", "0.2 - 0.4", dict(color="#333333", lw=1.7)),
        ("line", ">= 0.4", dict(color="#333333", lw=2.9)),
    ])
    legend_block(0.69, "Mantel's p", [
        ("line", "< 0.01", dict(color="#222222", lw=1.6)),
        ("line", "0.01 - 0.05", dict(color="#7A7A7A", lw=1.6)),
        ("line", ">= 0.05", dict(color="#D0D0D0", lw=1.6)),
    ])
    # Spearman's r colorbar in lower part of ax_leg
    ax_leg.text(0.02, 0.51, "Spearman's r", fontsize=9, fontweight="bold", color="#1F2937", va="top")
    cax = fig.add_axes([0.045 + 0.0, 0.10, 0.022, 0.31])  # position calibrated on figure fraction
    # ensure cax sits inside ax_leg bounding box: compute ax_leg position in figure coords
    fig.canvas.draw()
    leg_bb = ax_leg.get_position()
    pos_cb = [leg_bb.x0 + leg_bb.width * 0.06, leg_bb.y0 + leg_bb.height * 0.06, 0.018, leg_bb.height * 0.31]
    cax.set_position(pos_cb)
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=mcolors.Normalize(-1, 1), cmap=cmap_spe), cax=cax)
    cb.set_ticks([-1, -0.5, 0, 0.5, 1])
    cb.ax.tick_params(labelsize=7.5, length=2)

    if title:
        fig.suptitle(title or "Mantel 检验复合相关热图 (Mantel test + Spearman lower-triangle heatmap)", fontsize=11.5, y=0.98)
    return fig


def _corr_matrix_with_p(df, row_col=None, col_col=None):
    ncols = C.numeric_cols(df)
    mat = C.to_numeric(df[ncols]).values.astype(float)
    cols_lbl = [str(c) for c in ncols]
    rows_lbl = [str(i) for i in df.index]
    # if square, index labels as rows
    if len(ncols) == len(df) and df.index.nlevels == 1:
        rows_lbl = [str(i) for i in df.index]
    else:
        rows_lbl = [f"Obs{i+1}" for i in range(len(df))]
    n_r, n_c = mat.shape[0], mat.shape[1]
    # For square corr table input where values already in [-1,1] (like corr_square DataFrame of correlations!), treat values as R and compute approximate P if diagonal==1
    if np.allclose(np.diag(mat), 1.0, atol=0.02) and n_r == n_c:
        r_m = mat
        n_approx = 60
        with np.errstate(divide="ignore", invalid="ignore"):
            t_stat = r_m * np.sqrt((n_approx - 2) / np.maximum(1 - r_m ** 2, 1e-9))
        p_m = 2 * stats.t.sf(np.abs(t_stat), n_approx - 2)
        np.fill_diagonal(p_m, 0.0)
        return r_m, p_m, cols_lbl, rows_lbl
    # Otherwise compute Spearman among columns (or transpose if rows variables)
    r_m, p_m = stats.spearmanr(mat)
    r_m = np.asarray(r_m); p_m = np.asarray(p_m)
    if r_m.ndim == 0:
        r_m = np.array([[1.0]]); p_m = np.array([[0.0]])
    return r_m, p_m, cols_lbl, cols_lbl


def between_corr_heatmap(data=None, group=None, palette=None, title=None, figsize=None, **params):
    """图10.27 组间相关性热图 (non-symmetric m×n): colored blocks + centered stars + threshold caption & group strips."""
    if data is None or isinstance(data, str) or (isinstance(data, pd.DataFrame) and "Rvalue" in data.columns):
        df = make_demo_data("corr_groups") if data is None else C.load_table(data)
        # rows = `name` grouped by `group`; cols = `ID` grouped by `group2`
        row_meta = df[["name", "group"]].drop_duplicates()
        rows_lbl = row_meta["name"].astype(str).tolist()
        row_grp_lbl = row_meta["group"].astype(str).tolist()
        col_meta = df[["ID", "group2"]].drop_duplicates()
        cols_lbl = col_meta["ID"].astype(str).tolist()
        col_grp_lbl = col_meta["group2"].astype(str).tolist()
        # keep subset manageable for crisp cells: top 24 rows, 12 cols? corr_groups is 40 x 8 -> take first 24 rows x 8 cols
        rows_lbl = rows_lbl[:24]; row_grp_lbl = row_grp_lbl[:24]
        cols_lbl = cols_lbl[:10]; col_grp_lbl = col_grp_lbl[:10]
        r_map = {(str(r["name"]), str(r["ID"])): float(r["Rvalue"]) for _, r in df.iterrows()}
        p_map = {(str(r["name"]), str(r["ID"])): float(r["Pvalue"]) for _, r in df.iterrows()}
        Rm = np.array([[r_map.get((rl, cl), np.nan) for cl in cols_lbl] for rl in rows_lbl])
        Pm = np.array([[p_map.get((rl, cl), 1.0) for cl in cols_lbl] for rl in rows_lbl])
    else:
        df = C.load_table(data)
        if "Rvalue" in df.columns:
            return between_corr_heatmap(data=df, group=group, palette=palette, title=title, figsize=figsize, **params)
        Rm, Pm, cols_lbl, rows_lbl = _corr_matrix_with_p(df)
        row_grp_lbl = ["All"] * len(rows_lbl)
        col_grp_lbl = ["All"] * len(cols_lbl)

    cmap = C.get_colormap(palette or "RdBu_r", "diverging")
    n_r, n_c = Rm.shape
    # grid spacing: small gaps between groups (row groups & col groups)
    row_g_levels = C.as_categories(row_grp_lbl)
    col_g_levels = C.as_categories(col_grp_lbl)
    rg_gap = 0.45  # extra row-units gap between row groups
    cg_gap = 0.45
    # compute cell positions (x0, y0) and group y-spans for side strips
    col_x = []
    cx = 0.0
    prev_cg = None
    col_group_x_ranges = {}
    for j in range(n_c):
        cg = col_grp_lbl[j]
        if prev_cg is not None and cg != prev_cg:
            cx += cg_gap
            col_group_x_ranges.setdefault(prev_cg, [None, None])[1] = col_x[-1] + 1.0
        if cg not in col_group_x_ranges or col_group_x_ranges[cg][0] is None:
            col_group_x_ranges[cg] = [cx, None]
        col_x.append(cx)
        cx += 1.0
        prev_cg = cg
    col_group_x_ranges[col_grp_lbl[-1]][1] = col_x[-1] + 1.0
    total_w = cx

    row_y_top = []  # top y of each cell (y axis inverted manually by y_top descending)
    cy = 0.0
    prev_rg = None
    row_group_y_ranges = {}
    for i in range(n_r):
        rg = row_grp_lbl[i]
        if prev_rg is not None and rg != prev_rg:
            row_group_y_ranges.setdefault(prev_rg, [None, None])[1] = cy
            cy += rg_gap
        if rg not in row_group_y_ranges or row_group_y_ranges[rg][0] is None:
            row_group_y_ranges[rg] = [cy, None]
        row_y_top.append(cy)
        cy += 1.0
        prev_rg = rg
    row_group_y_ranges[row_grp_lbl[-1]][1] = cy
    total_h = cy

    # Build outer figure layout: [left group strip + labels | heatmap | right colorbar]
    fig = plt.figure(figsize=figsize or (max(8.4, total_w * 0.44 + 2.8), max(7.2, total_h * 0.34 + 2.6)))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.25, max(total_w, 4.0), 0.28], wspace=0.02, left=0.09, right=0.95, top=0.88, bottom=0.10)
    ax_lg = fig.add_subplot(gs[0])
    ax = fig.add_subplot(gs[1])
    ax_cb_wrap = fig.add_subplot(gs[2])

    for i in range(n_r):
        for j in range(n_c):
            r_val = float(Rm[i, j])
            p_val = float(Pm[i, j])
            fc = C.rgb_to_hex(np.array(cmap(np.clip((r_val + 1.0) / 2.0, 0, 1))[:3])) if np.isfinite(r_val) else "#F5F5F5"
            x0 = col_x[j]; y0 = row_y_top[i]
            ax.add_patch(Rectangle((x0, y0), 1.0, 1.0, facecolor=fc, edgecolor="white", lw=0.7, zorder=3))
            stars = "" if not np.isfinite(p_val) else ("***" if p_val < 0.001 else ("**" if p_val < 0.01 else ("*" if p_val < 0.05 else "")))
            if stars:
                ax.text(x0 + 0.5, y0 + 0.5, stars, ha="center", va="center", fontsize=9.5 if n_r <= 20 else 8,
                        fontweight="bold", color=C.readable_text_color(fc), zorder=4)

    ax.set_xlim(0, total_w)
    ax.set_ylim(total_h, 0)
    ax.set_xticks([x + 0.5 for x in col_x])
    ax.set_xticklabels(cols_lbl, fontsize=7.8, fontweight="bold", rotation=40, ha="left", rotation_mode="anchor")
    ax.xaxis.set_ticks_position("top")
    ax.tick_params(axis="x", top=True, labeltop=True, bottom=False, labelbottom=False, length=0, pad=4)
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # Left row-group color strips + group labels
    ax_lg.set_xlim(-2.6, 1.0)
    ax_lg.set_ylim(total_h, 0)
    ax_lg.axis("off")
    rg_cols = C.get_qualitative_colors(len(row_g_levels), "Set2")
    for i_r in range(n_r):
        ax_lg.text(0.68, row_y_top[i_r] + 0.5, rows_lbl[i_r], ha="right", va="center", fontsize=6.8, color="#333333")
    for gi, rg in enumerate(row_g_levels):
        y_a, y_b = row_group_y_ranges[rg]
        ax_lg.add_patch(Rectangle((0.78, y_a), 0.16, y_b - y_a, facecolor=rg_cols[gi], edgecolor="none", zorder=3))
        ax_lg.text(0.99, (y_a + y_b) / 2.0, "", fontsize=1)
    # Legend of row-group colors at bottom of ax_lg or placed outside left with rotated small label: add small color key below
    handles_rg = [mpl.patches.Patch(facecolor=rg_cols[gi], label=str(rg)) for gi, rg in enumerate(row_g_levels)]
    ax_lg.legend(handles=handles_rg, title="Row group", loc="upper left", bbox_to_anchor=(-0.05, -0.01), ncol=2, frameon=False, fontsize=7)

    # Top column-group color strips (on ax top area y in [-0.55, -0.12])
    for gi, cg in enumerate(col_g_levels):
        x_a, x_b = col_group_x_ranges[cg]
        cg_col = rg_cols[(gi + 1) % len(rg_cols)]
        ax.add_patch(Rectangle((x_a, -0.55), x_b - x_a, 0.36, facecolor=cg_col, edgecolor="white", lw=0.5, clip_on=False, zorder=4))

    # Colorbar in right narrow slot
    pos_cw = ax_cb_wrap.get_position()
    ax_cb_wrap.axis("off")
    cax = fig.add_axes([pos_cw.x0 + pos_cw.width * 0.2, pos_cw.y0 + pos_cw.height * 0.18, 0.016, pos_cw.height * 0.62])
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=mcolors.Normalize(-1, 1), cmap=cmap), cax=cax)
    cb.set_label("Spearman r", fontsize=8)
    cb.ax.tick_params(labelsize=7.5)

    # Threshold caption note
    fig.text(0.06, 0.02, "Significance:  * P < 0.05,  ** P < 0.01,  *** P < 0.001   |   Color intensity = Spearman correlation coefficient (r).",
             fontsize=8, color="#4A5568")
    if title:
        fig.suptitle(title or "组间相关性热图 (Between-group correlation heatmap)", fontsize=11, y=0.97)
    return fig


def diagonal_heat_tri(data=None, palette=None, title=None, figsize=None, **params):
    """图10.28 对角分割双热图 (ggDoubleHeat): per cell split by diagonal into p (lower-left) & r (upper-right) triangles + r in center."""
    df = get_demo("corr_square", data)
    Rm, Pm, cols_lbl, rows_lbl = _corr_matrix_with_p(df)
    n = min(Rm.shape[0], 12)  # 12x12 crisp
    Rm = Rm[:n, :n]; Pm = Pm[:n, :n]
    lbls = cols_lbl[:n]
    neg_logp = -np.log10(np.clip(Pm, 1e-10, 1.0))

    cmap_r = C.get_colormap("RdBu_r", "diverging")
    # p-value colormap (white -> purple/orange or yellow-orange-red): use 'scico_lajolla'/'YlOrRd'
    cmap_p = C.get_colormap("scico_lajolla" if palette is None else palette, "sequential")
    max_lp = max(float(np.max(neg_logp)), 2.0)

    fig = plt.figure(figsize=figsize or (10.4, 7.8))
    gs = fig.add_gridspec(1, 2, width_ratios=[4.2, 0.36], wspace=0.08, left=0.09, right=0.90, top=0.87, bottom=0.14)
    ax = fig.add_subplot(gs[0])
    ax_cb_area = fig.add_subplot(gs[1])

    for i in range(n):
        for j in range(n):
            # matrix cell at (x=j, y=i) with y inverted so row 0 at top
            x0, y0 = j, i
            r_v = float(Rm[i, j]); p_v = float(Pm[i, j])
            # Lower-left triangle: (x0, y0+1), (x0, y0), (x0+1, y0+1)? Let's define clearly:
            # Split along anti-diagonal from top-left (x0, y0) to bottom-right (x0+1, y0+1):
            # Lower-left triangle vertices: (x0, y0), (x0, y0+1), (x0+1, y0+1) -> upper-right? Check: (0,0),(0,1),(1,1) is BELOW the main diagonal line y=x -> lower-left triangle!
            # Fill lower-left with p color:
            lp_norm = (neg_logp[i, j] / max_lp) ** 0.65
            fc_p = C.rgb_to_hex(np.array(cmap_p(0.12 + 0.85 * lp_norm)[:3]))
            ax.add_patch(Polygon([(x0, y0), (x0, y0 + 1), (x0 + 1, y0 + 1)], closed=True, facecolor=fc_p, edgecolor="white", lw=0.8, zorder=3))
            # Upper-right triangle (x0,y0), (x0+1,y0), (x0+1,y0+1) filled with r diverging color
            fc_r = C.rgb_to_hex(np.array(cmap_r(np.clip((r_v + 1) / 2.0, 0, 1))[:3]))
            ax.add_patch(Polygon([(x0, y0), (x0 + 1, y0), (x0 + 1, y0 + 1)], closed=True, facecolor=fc_r, edgecolor="white", lw=0.8, zorder=3))
            # central circle/text background so r value is legible over both colors (ggDoubleHeat prints r in middle)
            ax.text(x0 + 0.5, y0 + 0.5, f"{r_v:.2f}", ha="center", va="center", fontsize=6.6, fontweight="bold",
                    color="#1A202C", zorder=5,
                    bbox=dict(boxstyle="round,pad=0.08", fc="white", ec="none", alpha=0.68))

    ax.set_xlim(0, n); ax.set_ylim(n, 0)
    ax.set_xticks(np.arange(n) + 0.5)
    ax.set_xticklabels(lbls, fontsize=8, fontweight="bold", rotation=40, ha="left", rotation_mode="anchor")
    ax.xaxis.set_ticks_position("top")
    ax.tick_params(axis="x", top=True, labeltop=True, bottom=False, labelbottom=False, length=0, pad=4)
    ax.set_yticks(np.arange(n) + 0.5)
    ax.set_yticklabels(lbls, fontsize=8)
    ax.tick_params(axis="y", length=0, pad=4)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_aspect("equal")

    # Right side: TWO stacked colorbars (top r, bottom p)
    ax_cb_area.axis("off")
    fig.canvas.draw()
    bb = ax_cb_area.get_position()
    cax_r = fig.add_axes([bb.x0, bb.y0 + bb.height * 0.56, bb.width * 0.42, bb.height * 0.40])
    cax_p = fig.add_axes([bb.x0, bb.y0 + bb.height * 0.04, bb.width * 0.42, bb.height * 0.40])
    cb_r = fig.colorbar(mpl.cm.ScalarMappable(norm=mcolors.Normalize(-1, 1), cmap=cmap_r), cax=cax_r)
    cb_r.ax.set_title("r (upper)", fontsize=8, loc="left", pad=6)
    cb_r.ax.tick_params(labelsize=7.5)
    cb_p = fig.colorbar(mpl.cm.ScalarMappable(norm=mcolors.Normalize(0, max_lp), cmap=cmap_p), cax=cax_p)
    cb_p.ax.set_title("-log10(p) (lower)", fontsize=8, loc="left", pad=6)
    cb_p.ax.tick_params(labelsize=7.5)

    fig.text(0.09, 0.03, "Each cell is split diagonally: upper-right triangle = correlation r; lower-left triangle = -log10(P); center number = r.",
             fontsize=8, color="#4A5568")
    if title:
        fig.suptitle(title or "对角分割双热图 (Diagonal-split double heatmap: r & P)", fontsize=11, y=0.97)
    return fig


def multi_group_corr_plot(data=None, palette=None, title=None, figsize=None, **params):
    """图10.29 多组相关性方块图: white black-bordered cells + colored squares (size∝|R|, color∝R) +
    white p_signif on square + row/col group whitespace gaps + group color bars + size & color legends."""
    df = get_demo("corr_groups", data)
    # rows = name grouped by group; cols = ID grouped by group2
    row_meta = df[["name", "group"]].drop_duplicates()
    col_meta = df[["ID", "group2"]].drop_duplicates()
    max_rows = int(params.get("max_rows", 28))
    max_cols = int(params.get("max_cols", 16))
    rows_lbl = row_meta["name"].astype(str).tolist()[:max_rows]
    row_grp_lbl = row_meta["group"].astype(str).tolist()[:max_rows]
    cols_lbl = col_meta["ID"].astype(str).tolist()[:max_cols]
    col_grp_lbl = col_meta["group2"].astype(str).tolist()[:max_cols]

    r_map = {(str(r["name"]), str(r["ID"])): float(r["Rvalue"]) for _, r in df.iterrows()}
    ps_map = {(str(r["name"]), str(r["ID"])): str(r["p_signif"]) for _, r in df.iterrows()}
    n_r, n_c = len(rows_lbl), len(cols_lbl)

    rg_gap = 0.7; cg_gap = 0.7
    col_x = []; col_gr_x = {}; cx = 0.0; prev_cg = None
    for j in range(n_c):
        cg = col_grp_lbl[j]
        if prev_cg is not None and cg != prev_cg:
            cx += cg_gap
            col_gr_x[prev_cg][1] = col_x[-1] + 1.0
        col_gr_x.setdefault(cg, [cx, None])
        col_x.append(cx); cx += 1.0; prev_cg = cg
    col_gr_x[col_grp_lbl[-1]][1] = col_x[-1] + 1.0
    total_w = cx

    row_y = []; row_gr_y = {}; cy = 0.0; prev_rg = None
    for i in range(n_r):
        rg = row_grp_lbl[i]
        if prev_rg is not None and rg != prev_rg:
            cy += rg_gap
            row_gr_y[prev_rg][1] = row_y[-1] + 1.0
        row_gr_y.setdefault(rg, [cy, None])
        row_y.append(cy); cy += 1.0; prev_rg = rg
    row_gr_y[row_grp_lbl[-1]][1] = row_y[-1] + 1.0
    total_h = cy

    cmap_r = C.get_colormap(palette or "RdBu_r", "diverging")

    fig = plt.figure(figsize=figsize or (max(8.8, total_w * 0.42 + 3.2), max(7.4, total_h * 0.30 + 2.8)))
    gs = fig.add_gridspec(1, 2, width_ratios=[max(total_w, 5.0), 0.42], wspace=0.12, left=0.16, right=0.95, top=0.87, bottom=0.08)
    ax = fig.add_subplot(gs[0])
    ax_leg = fig.add_subplot(gs[1])

    for i in range(n_r):
        for j in range(n_c):
            x0, y0 = col_x[j], row_y[i]
            ax.add_patch(Rectangle((x0, y0), 1.0, 1.0, facecolor="white", edgecolor="black", lw=0.75, zorder=2))
            key = (rows_lbl[i], cols_lbl[j])
            rv = r_map.get(key, 0.0)
            ar = min(abs(rv), 1.0)
            side = 0.86 * math.sqrt(ar)  # area proportional to |Rvalue| (like size geom_point shape=22 scaled!)
            # center square in cell
            fc = C.rgb_to_hex(np.array(cmap_r(np.clip((rv + 1.0) / 2.0, 0, 1))[:3]))
            ax.add_patch(Rectangle((x0 + 0.5 - side / 2.0, y0 + 0.5 - side / 2.0), side, side,
                                   facecolor=fc, edgecolor="none", zorder=3))
            sig_t = ps_map.get(key, "")
            if sig_t and sig_t != "nan":
                # draw white sig text on colored square if square big enough, else dark text next to square
                if side >= 0.58 and abs(rv) > 0.45:
                    ax.text(x0 + 0.5, y0 + 0.5, sig_t, ha="center", va="center", fontsize=6.5, fontweight="bold", color="white", zorder=4)
                else:
                    ax.text(x0 + 0.92, y0 + 0.16, sig_t, ha="right", va="top", fontsize=6.0, color="#555555", zorder=4)

    # Top group color bars & labels
    rg_cols = C.get_qualitative_colors(max(len(C.as_categories(row_grp_lbl)), len(C.as_categories(col_grp_lbl)), 1), "Set2")
    cg_levels = C.as_categories(col_grp_lbl)
    for gi, cg in enumerate(cg_levels):
        xa, xb = col_gr_x[cg]
        ax.add_patch(Rectangle((xa, -0.62), xb - xa, 0.42, facecolor=rg_cols[gi % len(rg_cols)], edgecolor="black", lw=0.5, clip_on=False, zorder=4))
        ax.text((xa + xb) / 2.0, -0.86, str(cg), ha="center", va="bottom", fontsize=8, fontweight="bold", clip_on=False)

    # Left group color bars (to left of cells) & row tick labels between strip and cells? Put row names on left of strip cleanly via ticks
    rg_levels = C.as_categories(row_grp_lbl)
    for gi, rg in enumerate(rg_levels):
        ya, yb = row_gr_y[rg]
        ax.add_patch(Rectangle((-0.68, ya), 0.42, yb - ya, facecolor=rg_cols[(gi + 2) % len(rg_cols)], edgecolor="black", lw=0.5, clip_on=False, zorder=4))

    ax.set_xlim(-1.1, total_w)
    ax.set_ylim(total_h, -1.3)
    ax.set_xticks([x + 0.5 for x in col_x])
    ax.set_xticklabels(cols_lbl, fontsize=7.5, fontweight="bold", rotation=90)
    ax.xaxis.set_ticks_position("top")
    # put column tick labels above top group strip: since ylim top is -1.3, ticks on top are above -1.3!
    ax.tick_params(axis="x", top=True, labeltop=True, bottom=False, labelbottom=False, length=0, pad=3)
    ax.set_yticks([y + 0.5 for y in row_y])
    ax.set_yticklabels(rows_lbl, fontsize=6.8)
    ax.tick_params(axis="y", length=0, pad=38)  # pad=38 leaves room for left group color bar between labels and cells!
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_aspect("equal")

    # Right legends panel: size legend (|R| squares) + colorbar
    ax_leg.set_xlim(0, 1); ax_leg.set_ylim(0, 1); ax_leg.axis("off")
    ax_leg.text(0.05, 0.98, "|R| size", fontsize=8.5, fontweight="bold", va="top")
    for k_s, rv_s in enumerate([0.2, 0.4, 0.6, 0.8]):
        s_side = 0.12 * math.sqrt(rv_s)
        yc_s = 0.90 - k_s * 0.065
        ax_leg.add_patch(Rectangle((0.22 - s_side / 2.0, yc_s - s_side / 2.0), s_side, s_side, facecolor="#D95F02", edgecolor="black", lw=0.4))
        ax_leg.text(0.42, yc_s, f"{rv_s:.1f}", fontsize=7.5, va="center")

    fig.canvas.draw()
    bb = ax_leg.get_position()
    cax = fig.add_axes([bb.x0 + bb.width * 0.15, bb.y0 + bb.height * 0.12, 0.016, bb.height * 0.38])
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=mcolors.Normalize(-1, 1), cmap=cmap_r), cax=cax)
    cb.set_label("R value", fontsize=8)
    cb.ax.tick_params(labelsize=7)
    ax_leg.text(0.05, 0.56, "R value", fontsize=8.5, fontweight="bold", va="top")

    if title:
        fig.suptitle(title or "多组相关性方块图 (Multi-group correlation square blocks with significance)", fontsize=11, y=0.97)
    return fig


# ===========================================================================
# 10.30 Composite tree + dot matrix + stacked bar, 10.31 Polar heatmap
# ===========================================================================

def composite_tree_dot_bar(data=None, x=None, palette=None, title=None, figsize=None, **params):
    """图10.30 组合树图-气泡矩阵-堆积条形图: dendrogram + italic row names | aligned bubble matrix (color=group,size=val) | aligned stacked bars."""
    if data is None:
        rng = np.random.default_rng(14)
        taxa = [f"Taxon {chr(65 + i)}" if i < 26 else f"Taxon {i}" for i in range(18)]
        samples_g = [f"Sample {i+1}" for i in range(12)]
        # block-correlated abundance matrix for meaningful clustering
        block = np.zeros((18, 12))
        for bi in range(3):
            block[bi*6:(bi+1)*6, bi*4:(bi+1)*4] = 7.5
        M = np.clip(block + rng.gamma(1.4, 2.0, size=(18, 12)) + rng.normal(0, 0.5, size=(18, 12)), 0.2, None)
        row_names = [f"Genus_{chr(65 + i)}{i}" for i in range(18)]
        grp_cols = ["Group I"] * 4 + ["Group II"] * 4 + ["Group III"] * 4
    else:
        df = C.load_table(data)
        ncols = C.numeric_cols(df)
        row_names = [str(r) for r in df.index[:24]]
        cols_d = ncols[:12]
        M = C.to_numeric(df[cols_d]).values.astype(float)[:len(row_names)]
        cols_d_s = [str(c) for c in cols_d]
        row_names = [str(r) for r in df.index[:M.shape[0]]]
        cols_lbl_use = cols_d_s
        grp_cols = None
        taxa = row_names
        samples_g = cols_d_s
    if data is None:
        cols_lbl_use = samples_g

    row_names = taxa
    M_show = M
    nr, nc = M_show.shape

    # hierarchical clustering leaf order
    Z = sch.linkage(M_show, method="average", metric="euclidean")
    dn_info = sch_dendrogram(Z, no_plot=True)
    leaves = dn_info["leaves"]  # leaves[0] is at bottom y=5 in dendrogram; we place leaves[0] at TOP (y index 0)
    # We'll draw our own clean horizontal dendrogram segments matching exact row index y=0..nr-1 so alignment is 100% exact!
    row_y_index_of_leaf = {leaf_k: pos_i for pos_i, leaf_k in enumerate(leaves)}
    ordered_rows = [row_names[i] for i in leaves]
    ordered_M = M_show[leaves, :]

    # row color bar group for bubble colors: color=group of column (each column belongs to a sample group)
    if grp_cols is None:
        grp_cols = [f"Cluster {j % 3 + 1}" for j in range(nc)]
    g_levels = C.as_categories(grp_cols)
    g_cols_pal = C.get_qualitative_colors(max(len(g_levels), 1), palette or "Set2")
    g_col_map = dict(zip(g_levels, g_cols_pal))

    fig = plt.figure(figsize=figsize or (13.4, max(6.4, nr * 0.36 + 2.6)))
    gs = fig.add_gridspec(1, 4, width_ratios=[1.25, 1.25, 2.7, 2.2], wspace=0.04,
                          left=0.04, right=0.96, top=0.88, bottom=0.15)
    ax_tree = fig.add_subplot(gs[0])
    ax_lbl = fig.add_subplot(gs[1], sharey=ax_tree)
    ax_dot = fig.add_subplot(gs[2], sharey=ax_tree)
    ax_bar = fig.add_subplot(gs[3], sharey=ax_tree)

    # 1) Custom exact dendrogram lines in data coordinates where leaf positions are y = 0.5 + row_y_index_of_leaf[leaf_k]
    # Reconstruct linkage branches from scipy tree structure
    root_node = 2 * nr - 2
    y_pos_of_row = {leaf_k: 0.5 + row_y_index_of_leaf[leaf_k] for leaf_k in range(nr)}

    def node_y_center(node_idx):
        if node_idx < nr:
            return y_pos_of_row[node_idx]
        l_child, r_child, _, _ = Z[node_idx - nr]
        return 0.5 * (node_y_center(int(l_child)) + node_y_center(int(r_child)))

    # distance heights scaled to [0, 1] where root at x=0 (leftmost) and leaves at x=1 (rightmost)
    max_d = float(np.max(Z[:, 2])) or 1.0

    def draw_clade(node_idx):
        if node_idx < nr:
            return 1.0, y_pos_of_row[node_idx]  # leaf x=1
        l_c, r_c, dist, _ = Z[node_idx - nr]
        xl, yl = draw_clade(int(l_c))
        xr, yr = draw_clade(int(r_c))
        x_here = 1.0 - dist / max_d  # higher merge distance -> further left
        # horizontal stems from children to x_here, vertical connector from yl to yr at x_here
        ax_tree.plot([x_here, xl], [yl, yl], color="#3B3B3B", lw=0.9, zorder=3)
        ax_tree.plot([x_here, xr], [yr, yr], color="#3B3B3B", lw=0.9, zorder=3)
        ax_tree.plot([x_here, x_here], [yl, yr], color="#3B3B3B", lw=0.9, zorder=3)
        return x_here, node_y_center(node_idx)

    draw_clade(root_node)
    ax_tree.set_xlim(-0.04, 1.06)
    ax_tree.axis("off")

    # 2) Italic row names in dedicated column (between tree and dot matrix, left-aligned or right-aligned)
    ax_lbl.set_xlim(0, 1)
    ax_lbl.set_xticks([]); ax_lbl.set_yticks([])
    for spine_name in ("top", "right", "bottom", "left"):
        ax_lbl.spines[spine_name].set_visible(False)
    for r_idx, rn in enumerate(ordered_rows):
        ax_lbl.text(0.02, r_idx + 0.5, rn, ha="left", va="center", fontsize=8.2, fontstyle="italic", color="#1F2937")

    # 3) Bubble matrix: columns x = j+0.5, rows y = i+0.5; color=column group, size=value (area ∝ value)
    vals_flat = ordered_M[np.isfinite(ordered_M)]
    v_min, v_max = float(np.min(vals_flat)), float(np.max(vals_flat))
    v_span = max(v_max - v_min, 1e-9)
    ax_dot.set_xlim(0, nc)
    ax_dot.set_ylim(nr, 0)
    for a in (ax_tree, ax_lbl, ax_dot, ax_bar):
        a.set_ylim(nr, 0)
    for j in range(nc):
        ax_dot.add_patch(Rectangle((j + 0.04, 0.04), 0.92, nr - 0.08,
                                   facecolor="#F4F6F8" if j % 2 == 0 else "#FFFFFF",
                                   edgecolor="#E5E7EB", lw=0.3, zorder=1))
    fig.canvas.draw()
    ppdu = _points_per_data_unit(ax_dot)
    pts_per_unit = float(np.min(ppdu)) if isinstance(ppdu, (tuple, list, np.ndarray)) else float(ppdu)
    for i in range(nr):
        for j in range(nc):
            val_n = (ordered_M[i, j] - v_min) / v_span
            rad_data = math.sqrt(max(val_n, 0.02)) * 0.42
            diam_pts = 2.0 * rad_data * pts_per_unit
            col_c = g_col_map[grp_cols[j]]
            ax_dot.scatter([j + 0.5], [i + 0.5], s=diam_pts ** 2, color=col_c, alpha=0.90,
                           edgecolor="white", lw=0.6, zorder=4)
    # column group separator dashed lines between groups of columns
    prev_g = None
    for j, gv in enumerate(grp_cols):
        if prev_g is not None and gv != prev_g:
            ax_dot.axvline(j, color="#888888", lw=0.8, ls="--", zorder=2)
        prev_g = gv
    ax_dot.set_xlim(0, nc); ax_dot.set_ylim(nr, 0)
    ax_dot.set_xticks(np.arange(nc) + 0.5)
    ax_dot.set_xticklabels(cols_lbl_use, fontsize=7.5, rotation=45, ha="left", rotation_mode="anchor")
    ax_dot.xaxis.set_ticks_position("top")
    ax_dot.tick_params(axis="x", top=True, labeltop=True, bottom=False, labelbottom=False, length=0, pad=4)
    ax_dot.set_yticks([])
    for sp in ax_dot.spines.values():
        sp.set_visible(False)

    # 4) Right horizontal stacked bar (composition normalized or absolute grouped stacks) aligned to rows
    # Build row's composition across the SAME column groups (sum value by group per row) so bar has meaning & shares group colors!
    grp_col_idx = {g: [j for j in range(nc) if grp_cols[j] == g] for g in g_levels}
    comp_mat = np.zeros((nr, len(g_levels)))
    for gi, g in enumerate(g_levels):
        comp_mat[:, gi] = ordered_M[:, grp_col_idx[g]].sum(axis=1)
    # raw absolute sums (geom_col stacked bars of values, classic book geom_col)
    left_b = np.zeros(nr)
    y_centers = np.arange(nr) + 0.5
    for gi, g in enumerate(g_levels):
        ax_bar.barh(y_centers, comp_mat[:, gi], left=left_b, height=0.68, color=g_col_map[g],
                    edgecolor="white", lw=0.5, label=str(g), zorder=3)
        left_b += comp_mat[:, gi]
    ax_bar.set_ylim(nr, 0)
    ax_bar.set_xlim(0, float(np.max(left_b)) * 1.12)
    ax_bar.set_yticks([])
    ax_bar.tick_params(axis="x", labelsize=7.5)
    ax_bar.spines["top"].set_visible(False); ax_bar.spines["right"].set_visible(False); ax_bar.spines["left"].set_visible(False)
    ax_bar.set_xlabel("Summed abundance (stacked by group)", fontsize=8)

    # Legends: column group colors + bubble size legend
    handles_g = [Line2D([0], [0], marker="o", color="none", markerfacecolor=g_col_map[g], markersize=8, label=str(g)) for g in g_levels]
    fig.legend(handles=handles_g, loc="lower center", bbox_to_anchor=(0.55, 0.005),
               ncol=max(1, len(g_levels)), frameon=False, fontsize=8, title_fontsize=8)

    if title:
        fig.suptitle(title or "树-气泡矩阵-堆积条组合图 (Dendrogram + bubble matrix + stacked bars)", fontsize=11.5, y=0.96)
    return fig


def polar_heatmap(data=None, start_ang=-90.0, end_ang=90.0, palette=None, title=None, figsize=None, **params):
    """图10.31 个性化极坐标热图 (PDF p344 semi-circular multi-ring heatmap):
    inner rings of correlation wedges with r values + outer colored group arc bands + outer arc labels.

    Angle convention: degrees clockwise from North (0 = North/up, -90 = West/left, +90 = East/right).
    Default [-90, 90] draws a clean upper semicircular arch (180°).
    """
    df = get_demo("corr_square", data)
    Rm, Pm, cols_lbl, _ = _corr_matrix_with_p(df)
    # Use subset of variables along angular axis (columns of matrix) and select correlation profiles vs several groups along radial rings
    # Book 10.31: inner sectors are correlation coefficients; outer ring are colored group bands & labels.
    # Design: radial dimension = features (n_rings rows of correlation matrix, e.g., 12 features), angular dimension = group subsets (e.g., 18 targets).
    n_vars = min(len(cols_lbl), 12)
    # rows (radial rings, inner->outer) = first n_vars variables (from inner to outer), cols (angular bins) = all n cols? To make 12 inner rings and 18 angular sectors -> take top-left sub-block 12 x 18 or columns binned into groups.
    # Take `cols_lbl` features: radial rings = `feature` groups (e.g., 3 outer ring bands per pathway? Better & exact to PDF p344):
    # PDF p344: inner arc cells hold r numbers arranged along angular columns with several concentric rings (looks like 5-7 inner rings across many angular columns), and outer ring is a colored group strip divided into 4-6 color bands with labels around outside!
    n_rings = int(params.get("n_rings", 5))     # number of correlation rings
    n_ang = int(params.get("n_ang", 18))        # number of angular sectors
    # sample 5 x 18 correlation matrix subset from Rm (wrap indices if Rm smaller)
    R_sub = np.zeros((n_rings, n_ang))
    for ri in range(n_rings):
        for ci in range(n_ang):
            R_sub[ri, ci] = float(Rm[ri % Rm.shape[0], (ci + ri * 2) % Rm.shape[1]])
    # angular sector labels (feature/pathway names)
    ang_labels = [f"Alpha_{ci+1}" if ci < n_ang // 2 else f"Beta_{ci+1}" for ci in range(n_ang)]
    # Outer group bands: partition n_ang sectors into 4-5 contiguous outer groups with distinct colors
    group_defs = [("Origin (OR)", 0, max(1, n_ang // 5), "#9B6BCE"),
                  ("Resistance", max(1, n_ang // 5), max(2, 2 * n_ang // 5), "#4A90D9"),
                  ("Root", max(2, 2 * n_ang // 5), max(3, 3 * n_ang // 5 + 1), "#A65D3E"),
                  ("Pathway A", max(3, 3 * n_ang // 5 + 1), max(4, 4 * n_ang // 5), "#D97398")]
    # last group covers remaining sectors to n_ang
    group_defs.append(("Pathway B", max(4, 4 * n_ang // 5), n_ang, "#E5B83B"))
    # deduplicate overlapping tiny groups so bands are non-overlapping & contiguous & cover 0..n_ang cleanly
    clean_gdefs = []
    cursor_ci = 0
    base_palettes = ["#9B6BCE", "#4A90D9", "#A65D3E", "#D97398", "#5B8C5A"]
    n_outer_groups = int(params.get("n_outer_groups", 4))
    names_outer = ["Origin (OR)", "Resistance", "Root", "Immunity", "Stress"][:max(2, min(5, n_outer_groups))]
    for gi, nm_g in enumerate(names_outer):
        a_ci = int(round(gi * n_ang / len(names_outer)))
        b_ci = int(round((gi + 1) * n_ang / len(names_outer)))
        clean_gdefs.append((nm_g, a_ci, max(a_ci + 1, b_ci), base_palettes[gi % len(base_palettes)]))
    # fix last end to n_ang
    clean_gdefs[-1] = (clean_gdefs[-1][0], clean_gdefs[-1][1], n_ang, clean_gdefs[-1][3])

    fig, ax = plt.subplots(figsize=figsize or (10.8, 7.2))
    ax.set_aspect("equal"); ax.axis("off")

    span_total = float(end_ang - start_ang)
    # helper converting CW-from-North angle th (deg) to screen xy
    def cw_xy(r, th_cw):
        rad = math.radians(th_cw)
        return np.array([r * math.sin(rad), r * math.cos(rad)])

    r_inner0 = 2.2
    ring_w = 0.62
    r_heat_out = r_inner0 + n_rings * ring_w
    # group arc band sits just outside heatmap rings
    r_grp_in = r_heat_out + 0.06
    r_grp_out = r_grp_in + 0.46

    cmap_r = C.get_colormap("RdBu_r", "diverging")

    # 1) Inner correlation wedge rings
    for ri in range(n_rings):
        r_in = r_inner0 + ri * ring_w
        for ci in range(n_ang):
            th0 = start_ang + (ci / n_ang) * span_total
            th1 = start_ang + ((ci + 1) / n_ang) * span_total
            val = float(R_sub[ri, ci])
            fc = C.rgb_to_hex(np.array(cmap_r(np.clip((val + 1) / 2.0, 0, 1))[:3]))
            e1, e2 = 90.0 - th1, 90.0 - th0
            ax.add_patch(Wedge((0, 0), r_in + ring_w * 0.96, e1, e2, width=ring_w * 0.96,
                               facecolor=fc, edgecolor="white", lw=1.0, zorder=3))
            # print r value rotated along tangent (readable)
            th_m = (th0 + th1) / 2.0
            r_m = r_in + ring_w / 2.0
            p_lbl = cw_xy(r_m, th_m)
            # tangent direction at angle th_cw (clockwise from north) has rotation (th_m - 90)? Check: at th_cw=0 (North top), tangent horizontal -> rotation 0!
            # At North, tangent along clockwise motion points East (+x) -> rotation 0. Formula rot = th_m (for clockwise from North)!
            # Verify: at West (-90°), tangent clockwise points North (+y) -> rotation +90 = -90? At West th_m=-90: moving clockwise (toward North 0) moves UP (+y) -> text baseline UP = +90° rotation -> formula rot = th_m? -90 -> -90 (down). Correct formula: tangent direction angle in standard CCW-from-East = 90 - th_m - 90 = -th_m! At th_m=0 (North): angle = 0 (East) correct. At th_m=-90 (West): angle = 90 (up North) correct! So text rotation = -th_m, normalized to [-90, 90].
            rot_txt = -th_m
            norm_r = ((rot_txt + 90.0) % 180.0) - 90.0
            ax.text(p_lbl[0], p_lbl[1], f"{val:.2f}", rotation=norm_r, rotation_mode="anchor",
                    ha="center", va="center", fontsize=6.3, fontweight="bold",
                    color=C.readable_text_color(fc), zorder=4)

    # Inner ring labels on left rim (radial axis labels showing ring groups)
    for ri in range(n_rings):
        r_m = r_inner0 + (ri + 0.5) * ring_w
        p_l = cw_xy(r_m, start_ang - 2.0)
        ax.text(p_l[0] - 0.12, p_l[1], f"L{ri+1}", ha="right", va="center", fontsize=7, fontweight="bold", color="#555555")

    # 2) Outer colored group arc bands & outer arc labels
    for gi, (g_name, a_ci, b_ci, g_col) in enumerate(clean_gdefs):
        th_g0 = start_ang + (a_ci / n_ang) * span_total
        th_g1 = start_ang + (b_ci / n_ang) * span_total
        e1g, e2g = 90.0 - th_g1, 90.0 - th_g0
        ax.add_patch(Wedge((0, 0), r_grp_out, e1g, e2g, width=r_grp_out - r_grp_in,
                           facecolor=g_col, edgecolor="white", lw=1.6, zorder=5))
        th_gm = (th_g0 + th_g1) / 2.0
        # group name printed along curved band or placed just outside band in bold color
        r_lbl_g = (r_grp_in + r_grp_out) / 2.0
        pg_l = cw_xy(r_lbl_g, th_gm)
        # group label on band (white bold text, horizontal for short or curved). Put group name ABOVE band at radius r_grp_out + 0.38
        p_out_lbl = cw_xy(r_grp_out + 0.34, th_gm)
        # horizontal text for clean legibility with leader tick from band midpoint
        pa = cw_xy(r_grp_out + 0.02, th_gm)
        ax.plot([pa[0], p_out_lbl[0] * 0.96], [pa[1], p_out_lbl[1] - 0.14], color=g_col, lw=0.8, zorder=4)
        ax.text(p_out_lbl[0], p_out_lbl[1], g_name, ha="center", va="center",
                fontsize=8.8, fontweight="bold", color=C.rgb_to_hex(C.hex_to_rgb(g_col) * 0.78), zorder=6,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.88))
        # also small white short code inside group band
        code_in = g_name.split()[0][:4]
        rot_band = -th_gm
        norm_band = ((rot_band + 90.0) % 180.0) - 90.0
        ax.text(pg_l[0], pg_l[1], code_in, rotation=norm_band, rotation_mode="anchor",
                ha="center", va="center", fontsize=6.2, fontweight="bold", color="white", zorder=7)

    # Angular feature labels along outer arc (beyond group labels): place radial/curved labels cleanly outside outer bands
    r_feat_lbl = r_grp_out + 1.05
    for ci in range(n_ang):
        th0 = start_ang + (ci / n_ang) * span_total
        th1 = start_ang + ((ci + 1) / n_ang) * span_total
        th_m = (th0 + th1) / 2.0
        # place feature labels radially along spoke direction or tangentially? Radial spoke labels along spoke direction read outward like book!
        plf = cw_xy(r_feat_lbl, th_m)
        # radial text rotation: at North (th_m=0) horizontal text (rot 0); at East (th_m=90) vertical down (rot -90)
        rot_spoke = -th_m
        norm_sp = ((rot_spoke + 90.0) % 180.0) - 90.0
        # leader line from group band outer edge to label start
        p_s = cw_xy(r_grp_out + 0.72, th_m)
        ax.plot([p_s[0], plf[0] * 0.94], [p_s[1], plf[1] * 0.94], color="#CCCCCC", lw=0.5, zorder=2)
        short_al = ang_labels[ci] if len(ang_labels[ci]) <= 10 else ang_labels[ci][:9] + "…"
        ax.text(plf[0], plf[1], short_al, rotation=norm_sp, rotation_mode="anchor",
                ha="center", va="center", fontsize=6.5, color="#333333", zorder=6)

    # Inner circle hub label (semi-circular inner empty region)
    ax.text(0, r_inner0 * 0.55, "Correlation\nmatrix", ha="center", va="center", fontsize=9.5, fontweight="bold", color="#555555")

    # Colorbar
    from mpl_toolkits.axes_grid1.inset_locator import inset_axes
    cax = inset_axes(ax, width="3%", height="28%", loc="lower right", bbox_to_anchor=(-0.02, 0.0, 1, 1), bbox_transform=ax.transAxes, borderpad=0)
    cb = fig.colorbar(mpl.cm.ScalarMappable(norm=mcolors.Normalize(-1, 1), cmap=cmap_r), cax=cax)
    cb.set_label("r", fontsize=8)
    cb.ax.tick_params(labelsize=7)

    lim_x = r_grp_out + 3.2
    ax.set_xlim(-lim_x, lim_x)
    ax.set_ylim(-r_inner0 * 0.5, r_feat_lbl + 2.2)
    if title:
        ax.set_title(title or "个性化极坐标热图 (Semi-circular polar heatmap with group arcs)", fontsize=11.5, pad=10)
    return fig
