# -*- coding: utf-8 -*-
"""Composite, bio-domain, diagram & table recipes (Ch 9.31-9.42, Ch 3 & Ch 4 schematics, Ch 6.3 star, Ch 7.4 ANOVA panel).

Self-contained: uses matplotlib + numpy + pandas + scipy only (no squarify/wordcloud/UpSetR needed).
"""
from __future__ import annotations

import math
import textwrap
from collections import defaultdict, Counter
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch, PathPatch, Wedge, FancyArrowPatch, RegularPolygon
from matplotlib.path import Path as MplPath
from matplotlib.lines import Line2D

from . import common as C
from .demo_data import make_demo_data
from .recipes_basic import get_demo, _resolve_cat_y_g

C.apply_style()


# ===========================================================================
# Sankey (reusable core for Ch9 Sankey & Ch10 combo Sankey)
# ===========================================================================

def compute_sankey_layout(df: pd.DataFrame, source="source", target="target", value="value",
                          source_stage="source_stage", target_stage="target_stage", H_total=100.0):
    """Compute exact conserved-flow Sankey node boxes and link port intervals on normalized canvas.

    Returns dict with:
      stage_ids (sorted int stages 0..K-1), stage_nodes {s: [node,...]}, node_stage {node: s},
      node_y {node: (y0, y1)}, node_stage_x {node: float x position in [0, K-1]},
      src_iv {link_row_idx: (y0, y1)}, tgt_iv {link_row_idx: (y0, y1)}, scale (data units -> y units).
    """
    df_e = df.copy()
    src_s = df_e[source].astype(str)
    tgt_s = df_e[target].astype(str)
    vals = C.to_numeric(df_e[value]).values.astype(float)
    vals = np.where(np.isfinite(vals) & (vals > 0), vals, 0.0)
    # Keep positive-flow links only
    pos_mask = vals > 0
    df_e = df_e[pos_mask].copy()
    src_s = src_s[pos_mask]; tgt_s = tgt_s[pos_mask]; vals = vals[pos_mask]

    if source_stage in df_e.columns and target_stage in df_e.columns:
        ss_vals = df_e[source_stage].tolist()
        ts_vals = df_e[target_stage].tolist()
        # determine stage order by natural numeric if possible else appearance in links
        stage_order = []
        for a, b in zip(ss_vals, ts_vals):
            for v in (a, b):
                if v not in stage_order:
                    stage_order.append(v)
        try:
            # sort numeric-looking stage values numerically
            if all(isinstance(v, (int, float, np.integer, np.floating)) for v in stage_order):
                stage_order = sorted(set(stage_order), key=lambda v: float(v))
        except Exception:
            pass
        stage_map = {v: i for i, v in enumerate(stage_order)}
        node_stage = {}
        for sv, tv in zip(ss_vals, ts_vals):
            u = sv  # placeholder
        for u_v, v_v, s_uv, s_tv in zip(src_s.tolist(), tgt_s.tolist(), ss_vals, ts_vals):
            node_stage[u_v] = stage_map[s_uv]
            node_stage[v_v] = stage_map[s_tv]
        # ensure target stage >= source stage (intra-stage link prevented by clamping to s+1 if needed? keep given)
        stages_present = sorted(set(node_stage.values()))
    else:
        # topological depth via predecessors (longest path from roots)
        preds = defaultdict(list)
        adj = defaultdict(set)
        for u, v in zip(src_s.tolist(), tgt_s.tolist()):
            if u != v and v not in adj[u]:
                adj[u].add(v)
                preds[v].append(u)
        all_n = list(dict.fromkeys(list(src_s) + list(tgt_s)))
        memo = {}
        def lp(u, stack=()):
            if u in memo:
                return memo[u]
            if u in stack:
                return 0
            ps = preds.get(u, [])
            memo[u] = 0 if not ps else 1 + max(lp(p, stack + (u,)) for p in ps)
            return memo[u]
        node_stage = {n: lp(n) for n in all_n}
        stages_present = sorted(set(node_stage.values()))

    # remap non-contiguous stages to consecutive 0..K-1
    remap = {st: i for i, st in enumerate(stages_present)}
    for n in list(node_stage.keys()):
        node_stage[n] = remap[node_stage[n]]
    stage_ids = list(range(len(stages_present)))
    K = len(stage_ids)

    # order nodes within each stage by first appearance in df_e
    all_nodes_order = list(dict.fromkeys(list(src_s) + list(tgt_s)))
    stage_nodes = {s: [n for n in all_nodes_order if node_stage.get(n, 0) == s] for s in stage_ids}

    in_sum = Counter(); out_sum = Counter()
    for u, v, val in zip(src_s.tolist(), tgt_s.tolist(), vals.tolist()):
        out_sum[u] += val
        in_sum[v] += val
    val_map = {n: max(float(in_sum[n]), float(out_sum[n]), 1e-6) for n in all_nodes_order}

    # Global scale S so tallest stage's total node value fits H_total with breathing room for gaps
    stage_sums = {s: sum(val_map[n] for n in stage_nodes[s]) for s in stage_ids}
    max_s_sum = max(stage_sums.values()) or 1.0
    # reserve at least 3% gap per inter-node boundary when possible
    n_gaps_min = max((max(len(stage_nodes[s]) - 1, 1) for s in stage_ids), default=1)
    S = (H_total * 0.86) / max_s_sum
    node_y = {}
    gap_h_map = {}
    for s in stage_ids:
        ns = stage_nodes[s]
        s_val_sum = sum(val_map[n] for n in ns)
        content_h = s_val_sum * S
        n_gaps = max(len(ns) - 1, 1)
        leftover = max(0.0, H_total - content_h)
        gap_h = leftover / (n_gaps + 1) if ns else 0.0
        # ensure minimum inter-node gap of 2.2 units by slightly shrinking S for very crowded stages
        if len(ns) > 1 and gap_h < 2.2:
            S_loc = (H_total - 2.2 * (len(ns) - 1) - 2.0) / max(s_val_sum, 1e-6)
        else:
            S_loc = S
        content_h = s_val_sum * S_loc
        gap_h = max(1.4, (H_total - content_h) / (n_gaps + 1)) if ns else 0.0
        gap_h_map[s] = (gap_h, S_loc)
        # center column vertically within [0, H_total]
        total_block = content_h + (len(ns) - 1) * (gap_h if ns else 0.0)
        yc = max(0.0, (H_total - total_block) / 2.0)
        for n in ns:
            h = val_map[n] * S_loc
            node_y[n] = (yc, yc + h)
            yc += h + (gap_h if ns else 0.0)

    # Per-node link scale = node_height / node_flow_sum so link ports fill node exactly with no overflow
    scale_node = {n: (node_y[n][1] - node_y[n][0]) / max(val_map[n], 1e-9) for n in all_nodes_order}
    src_iv = {}; tgt_iv = {}
    cur_s = {n: node_y[n][0] for n in all_nodes_order}
    for u in all_nodes_order:
        sub_idx = df_e.index[(src_s == u).values].tolist()
        sub_sorted = sorted(sub_idx, key=lambda ix: (node_y[tgt_s.loc[ix]][0], ix))
        for ix in sub_sorted:
            v = str(tgt_s.loc[ix])
            h_l = float(pd.to_numeric(df_e.loc[ix, value])) * scale_node[u]
            src_iv[ix] = (cur_s[u], cur_s[u] + h_l)
            cur_s[u] += h_l
    cur_t = {n: node_y[n][0] for n in all_nodes_order}
    for v in all_nodes_order:
        sub_idx = df_e.index[(tgt_s == v).values].tolist()
        sub_sorted = sorted(sub_idx, key=lambda ix: (node_y[src_s.loc[ix]][0], ix))
        for ix in sub_sorted:
            u = str(src_s.loc[ix])
            h_l = float(pd.to_numeric(df_e.loc[ix, value])) * scale_node[v]
            tgt_iv[ix] = (cur_t[v], cur_t[v] + h_l)
            cur_t[v] += h_l

    node_x = {n: float(node_stage.get(n, 0)) for n in all_nodes_order}
    return {
        "stage_ids": stage_ids, "stage_nodes": stage_nodes, "node_stage": node_stage,
        "node_y": node_y, "node_x": node_x, "src_iv": src_iv, "tgt_iv": tgt_iv, "K": K,
    }


def draw_sankey_on_ax(ax, df, source="source", target="target", value="value",
                      source_stage="source_stage", target_stage="target_stage",
                      palette=None, gradient=False, node_width=0.13, label_colors=None,
                      draw_labels=True, title=None):
    """Draw Sankey ribbons, node bars and clean non-overlapping labels on an existing Axes."""
    layout = compute_sankey_layout(df, source, target, value, source_stage, target_stage)
    node_y, node_x = layout["node_y"], layout["node_x"]
    stage_nodes, stage_ids = layout["stage_nodes"], layout["stage_ids"]
    K = layout["K"]

    all_nodes = [n for s in stage_ids for n in stage_nodes[s]]
    # Per-node vivid categorical colors (default NPG journal palette for white-background contrast; gradient blends source -> target node color)
    palette_eff = palette or "NPG"
    pal_cols = C.get_qualitative_colors(max(len(all_nodes), 1), palette_eff)
    node_col = {n: (label_colors.get(n) if (label_colors and n in label_colors) else pal_cols[i % len(pal_cols)])
                for i, n in enumerate(all_nodes)}

    for ix in df.index:
        u, v = str(df.loc[ix, source]), str(df.loc[ix, target])
        if ix not in layout["src_iv"] or ix not in layout["tgt_iv"]:
            continue
        y0_b, y0_t = layout["src_iv"][ix]
        y1_b, y1_t = layout["tgt_iv"][ix]
        x0 = node_x[u] + node_width / 2.0
        x1 = node_x[v] - node_width / 2.0
        xm = (x0 + x1) / 2.0
        verts = [(x0, y0_b), (xm, y0_b), (xm, y1_b), (x1, y1_b),
                 (x1, y1_t), (xm, y1_t), (xm, y0_t), (x0, y0_t), (x0, y0_b)]
        codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
                 MplPath.LINETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4, MplPath.CLOSEPOLY]
        path = MplPath(verts, codes)
        c_src, c_tgt = node_col[u], node_col[v]
        if gradient:
            patch = PathPatch(path, facecolor="none", edgecolor="none", zorder=2)
            ax.add_patch(patch)
            n_g = 64
            cols_rgb = np.outer(1 - np.linspace(0, 1, n_g), C.hex_to_rgb(c_src)) + np.outer(np.linspace(0, 1, n_g), C.hex_to_rgb(c_tgt))
            rgba = np.ones((2, n_g, 4), dtype=float)
            rgba[:, :, :3] = cols_rgb[None, :, :]
            rgba[:, :, 3] = 0.62
            ymin_r, ymax_r = min(y0_b, y1_b), max(y0_t, y1_t)
            im = ax.imshow(rgba, extent=[x0, x1, ymin_r, max(ymax_r, ymin_r + 1e-3)],
                           origin="lower", aspect="auto", interpolation="bilinear", zorder=2)
            im.set_clip_path(patch)
        else:
            ax.add_patch(PathPatch(path, facecolor=c_src, edgecolor="none", alpha=0.48, zorder=2))

    for s in stage_ids:
        for n in stage_nodes[s]:
            y0, y1 = node_y[n]
            x_c = node_x[n]
            ax.add_patch(Rectangle((x_c - node_width / 2.0, y0), node_width, max(y1 - y0, 1e-3),
                                   facecolor=node_col[n], edgecolor="#2C3E50", lw=0.7, zorder=4))
            if draw_labels:
                lbl = str(n)
                if s == stage_ids[0]:
                    ax.text(x_c - node_width / 2.0 - 0.04, (y0 + y1) / 2.0, lbl, ha="right", va="center",
                            fontsize=8.3, fontweight="bold", color="#1F2937", zorder=6)
                elif s == stage_ids[-1]:
                    ax.text(x_c + node_width / 2.0 + 0.04, (y0 + y1) / 2.0, lbl, ha="left", va="center",
                            fontsize=8.3, fontweight="bold", color="#1F2937", zorder=6)
                else:
                    ax.text(x_c, y1 + 1.1, lbl, ha="center", va="bottom",
                            fontsize=7.4, fontweight="bold", color="#1F2937", zorder=6)

    ax.set_xlim(-0.08, (K - 1) + 0.08)
    ax.set_ylim(-3.5, 106.0)
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=10.5, pad=8)
    return layout, node_col


def sankey_plot(data=None, source=None, target=None, value=None, group=None, palette=None, title=None, figsize=None,
                gradient=False, max_stages: Optional[int] = None, **params):
    """Chapter 9.60-9.62 Sankey diagrams.

    Variants:
      - gradient=False, max_stages=2 -> basic 2-stage Sankey
      - gradient=True                -> gradient-colored ribbons across 2-3 stages
      - max_stages>=4 (or None)      -> full multi-level Sankey
    Accepts edge tables (source, target, value) OR wide categorical tables (each row = entity state across stages).
    """
    df = make_demo_data("sankey") if data is None else C.load_table(data)
    src = source or next((c for c in ["source", "from"] if c in df.columns), None)
    tgt = target or next((c for c in ["target", "to"] if c in df.columns), None)
    val = value or next((c for c in ["value", "count", "weight", "n"] if c in df.columns and pd.api.types.is_numeric_dtype(df[c])), None)
    s_stage = "source_stage" if "source_stage" in df.columns else None
    t_stage = "target_stage" if "target_stage" in df.columns else None

    if src is None or tgt is None:
        cat_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
        cat_cols = cat_cols[:(max_stages or len(cat_cols))]
        if len(cat_cols) < 2:
            raise ValueError("Sankey needs source/target columns or >=2 wide categorical stage columns.")
        edges = []
        for k in range(len(cat_cols) - 1):
            sub = df[[cat_cols[k], cat_cols[k + 1]]].dropna().copy()
            sub["_one"] = 1
            g = sub.groupby([cat_cols[k], cat_cols[k + 1]], sort=False).size().reset_index(name="value")
            for _, r in g.iterrows():
                edges.append((f"__S{k}__{r[cat_cols[k]]}", f"__S{k+1}__{r[cat_cols[k+1]]}", int(r["value"]), k, k + 1))
        df = pd.DataFrame(edges, columns=["__src", "__tgt", "__val", "__ss", "__ts"])
        src, tgt, val, s_stage, t_stage = "__src", "__tgt", "__val", "__ss", "__ts"
    else:
        val = val or value or C.numeric_cols(df)[0]
        if s_stage is None or t_stage is None:
            s_stage = "__ss_auto"; t_stage = "__ts_auto"
            df[s_stage] = 0; df[t_stage] = 1

    # Apply max_stages limit on explicit integer stage indices
    if max_stages is not None:
        # order uniq_s by numeric or appearance along links
        uniq_s_app = []
        for a, b in zip(df[s_stage].tolist(), df[t_stage].tolist()):
            for v in (a, b):
                if v not in uniq_s_app:
                    uniq_s_app.append(v)
        stage_order_keep = uniq_s_app[:max_stages]
        keep_src_set = set(stage_order_keep[:-1]) if len(stage_order_keep) > 1 else set(stage_order_keep[:1])
        df = df[df[s_stage].isin(keep_src_set)].copy()
        m_idx = {st: i for i, st in enumerate(stage_order_keep)}
        df[s_stage] = df[s_stage].map(m_idx)
        df[t_stage] = df[t_stage].map(lambda v: m_idx.get(v, min(1, len(stage_order_keep) - 1)))

    # Auto default for basic book variant: book 9.60 is simple 2-3 stage Sankey; if gradient=False & max_stages None, show first 3 stages
    if max_stages is None and not gradient and data is None:
        max_stages = 3
        uniq_s_app = []
        for a, b in zip(df[s_stage].tolist(), df[t_stage].tolist()):
            for v in (a, b):
                if v not in uniq_s_app:
                    uniq_s_app.append(v)
        stage_order_keep = uniq_s_app[:3]
        df = df[df[s_stage].isin(set(stage_order_keep[:-1]))].copy()
        m_idx = {st: i for i, st in enumerate(stage_order_keep)}
        df[s_stage] = df[s_stage].map(m_idx)
        df[t_stage] = df[t_stage].map(lambda v: m_idx.get(v, 1))

    # Build clean display labels (strip __S{k}__ prefix or pure-label nodes)
    lbl_map = {}
    for n in list(df[src].astype(str)) + list(df[tgt].astype(str)):
        if n.startswith("__S") and "__" in n[4:]:
            lbl_map[n] = n.split("__", 3)[-1] if False else n[n.index("__", 3) + 2:]
        else:
            lbl_map[n] = n
    # label_colors keys are node names in df -> remap after drawing via manual labels: simpler draw with draw_labels=True on temporary label col values!
    # Instead temporarily use clean labels in a copied column if they are unique per node across stages:
    clean_src = [lbl_map[str(v)] for v in df[src]]
    clean_tgt = [lbl_map[str(v)] for v in df[tgt]]
    # check uniqueness (if same clean name appears in two different stages, keep stage-tagged name)
    clean_stage_pairs = list(zip(clean_src, df[s_stage].tolist())) + list(zip(clean_tgt, df[t_stage].tolist()))
    names_set = set(c for c, _ in clean_stage_pairs)
    if len(names_set) < len(set(str(v) for v in list(df[src]) + list(df[tgt]))):
        # duplicate short labels across stages -> prefix stage name or keep stage label concise
        short_src = [f"{lbl_map[str(v)]}" for v in df[src]]
        clean_src = [f"{lbl}" for lbl in short_src]
        # Draw clean labels via draw_labels=False then custom side labels to avoid mid-stage duplicate confusion
        fig, ax = plt.subplots(figsize=figsize or (max(7.8, 7.5), 5.8))
        layout, node_col = draw_sankey_on_ax(ax, df, source=src, target=tgt, value=val,
                                             source_stage=s_stage, target_stage=t_stage, palette=palette,
                                             gradient=gradient, draw_labels=False)
        for n, (y0, y1) in layout["node_y"].items():
            x_c = layout["node_x"][n]
            s_idx = layout["node_stage"][n]
            short_n = lbl_map.get(str(n), str(n))
            if s_idx == 0:
                ax.text(x_c - 0.08, (y0 + y1) / 2.0, short_n, ha="right", va="center", fontsize=8.2, fontweight="bold", zorder=6)
            elif s_idx == layout["K"] - 1:
                ax.text(x_c + 0.08, (y0 + y1) / 2.0, short_n, ha="left", va="center", fontsize=8.2, fontweight="bold", zorder=6)
            else:
                ax.text(x_c, y1 + 1.1, short_n, ha="center", va="bottom", fontsize=7.3, fontweight="bold", zorder=6)
    else:
        fig, ax = plt.subplots(figsize=figsize or (max(7.8, 7.5), 5.8))
        # temporarily create display label columns unique per stage-node for clean labels
        df_plot = df.copy()
        df_plot["__lbl_s"] = clean_src; df_plot["__lbl_t"] = clean_tgt
        draw_sankey_on_ax(ax, df_plot, source="__lbl_s", target="__lbl_t", value=val,
                          source_stage=s_stage, target_stage=t_stage, palette=palette,
                          gradient=gradient, draw_labels=True)

    if title:
        ax.set_title(title, fontsize=10.5, pad=10)
    else:
        ax.set_title("Sankey 桑基图" + (" (渐变色带)" if gradient else ""), fontsize=10.5, pad=10)
    return fig


# ===========================================================================
# Treemap, Voronoi, Mosaic, Sunburst, Waffle, Word cloud
# ===========================================================================

def treemap_plot(data=None, label=None, value=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.32 矩形树状图: squarified treemap with optional parent-group boxes and labels."""
    if data is None:
        df = make_demo_data("treemap")
    else:
        df = C.load_table(data)
    label = label or next((c for c in ["label", "name", "item", "term"] if c in df.columns), df.columns[0])
    value = value or next((c for c in ["value", "size", "count", "area"] if c in df.columns and pd.api.types.is_numeric_dtype(df[c])), C.numeric_cols(df)[0])
    g_col = group if (group and group in df.columns) else (None if params.get("flat", False) else ("group" if "group" in df.columns else None))

    sub = df[[label, value] + ([g_col] if g_col else [])].dropna().copy()
    sub[value] = C.to_numeric(sub[value]).clip(lower=0)
    labels = sub[label].astype(str).tolist()
    vals = sub[value].values.astype(float)

    fig, ax = plt.subplots(figsize=figsize or (9.2, 6.2))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.set_aspect("equal"); ax.axis("off")

    if g_col:
        g_levels = C.as_categories(sub[g_col])
        g_sums = [float(sub.loc[sub[g_col] == g, value].sum()) for g in g_levels]
        # order groups by sum desc for tidy squarify
        g_order = np.argsort(-np.array(g_sums))
        g_levels = [g_levels[i] for i in g_order]; g_sums = [g_sums[i] for i in g_order]
        g_rects = C.squarify(g_sums, 0, 0, 100, 100)
        g_cols = C.get_qualitative_colors(len(g_levels), palette or "Set2")
        for gi, (g, (gx, gy, gw, gh)) in enumerate(zip(g_levels, g_rects)):
            # inner padding around group border box
            pad_out = 0.45
            header_h = min(3.6, gh * 0.12)
            ix, iy, iw, ih = gx + pad_out, gy + pad_out, max(0.5, gw - 2 * pad_out), max(0.5, gh - 2 * pad_out - header_h)
            # draw group header band
            ax.add_patch(Rectangle((gx + pad_out, gy + gh - header_h - pad_out), iw, header_h,
                                   facecolor=g_cols[gi % len(g_cols)], edgecolor="none", zorder=2))
            hdr_lbl = textwrap.shorten(str(g), width=max(4, min(24, int(iw * 0.85))), placeholder="…")
            if iw > 5:
                ax.text(gx + pad_out + 0.8, gy + gh - header_h / 2.0 - pad_out, hdr_lbl, va="center", ha="left",
                        fontsize=min(8.5, max(6.0, iw * 0.5)), fontweight="bold", color="white", zorder=5)
            mask = (sub[g_col] == g).values
            sub_vals = vals[mask]; sub_labels = [labels[k] for k in np.where(mask)[0]]
            item_rects = C.squarify(sub_vals, ix, iy, iw, ih)
            max_v = float(np.max(sub_vals)) or 1.0
            for v, lbl, (x, y, w, h) in zip(sub_vals, sub_labels, item_rects):
                if w <= 0 or h <= 0:
                    continue
                tint = C.hex_to_rgb(g_cols[gi % len(g_cols)])
                # shade value within group (0.55 light to 0.05 deep)
                shade = 0.62 - 0.55 * (v / max_v)
                col_hex = C.rgb_to_hex(np.clip(tint * (1 - shade * 0.4) + np.array([1, 1, 1]) * shade * 0.5, 0, 1))
                ax.add_patch(Rectangle((x, y), w, h, facecolor=g_cols[gi % len(g_cols)], alpha=0.55 + 0.4 * (v / max_v),
                                       edgecolor="white", lw=1.2, zorder=3))
                area = w * h
                if area > 26:
                    fs = min(10.5, max(5.5, math.sqrt(area) * 0.28))
                    max_ch = max(4, min(22, int(w * 0.95)))
                    short = textwrap.shorten(lbl, width=max_ch, placeholder="…")
                    txt_c = "white" if v / max_v > 0.62 else "#1F2937"
                    ax.text(x + w / 2.0, y + h / 2.0, (f"{short}\n{v:.0f}" if (h > 8 and w > 8) else short),
                            ha="center", va="center", fontsize=fs, fontweight="bold", color=txt_c, zorder=4, linespacing=1.15)
    else:
        rects = C.squarify(vals, 0, 0, 100, 100)
        cols = C.get_qualitative_colors(len(vals), palette or "Set2")
        for v, lbl, col, (x, y, w, h) in zip(vals, labels, cols, rects):
            if w <= 0 or h <= 0:
                continue
            ax.add_patch(Rectangle((x, y), w, h, facecolor=col, edgecolor="white", lw=1.2, zorder=3))
            area = w * h
            if area > 16:
                fs = min(12.0, max(5.5, math.sqrt(area) * 0.26))
                short = textwrap.shorten(lbl, width=max(4, min(22, int(w * 0.95))), placeholder="…")
                ax.text(x + w / 2.0, y + h / 2.0, (f"{short}\n{v:.1f}" if (h > 8 and w > 8) else short),
                        ha="center", va="center", fontsize=fs, fontweight="bold", color=C.readable_text_color(col), zorder=4)
    if title:
        ax.set_title(title, fontsize=11, pad=10)
    return fig


def voronoi_plot(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.33 Voronoi图: Voronoi tessellation around group mean (x,y) centroids with raw points overlaid."""
    df = get_demo("xy_group", data)
    ncols = C.numeric_cols(df)
    x = x or ("x" if "x" in df.columns else ncols[0])
    y = y or ("y" if "y" in df.columns else ncols[1])
    group = group or ("group" if "group" in df.columns else None)

    fig, ax = plt.subplots(figsize=figsize or (7.2, 5.8))
    xv = C.to_numeric(df[x]).values
    yv = C.to_numeric(df[y]).values
    pad_x, pad_y = np.ptp(xv) * 0.22, np.ptp(yv) * 0.22
    bounds = (xv.min() - pad_x, xv.max() + pad_x, yv.min() - pad_y, yv.max() + pad_y)

    gs, cmap = C.groups_and_colors(df, group, palette or "Set2")
    if group and len(gs) >= 2:
        # compute group mean centers (book code: group_by(group) %>% summarize(x=mean(x), y=mean(y)))
        cents = np.array([[np.mean(xv[(df[group] == g).values]), np.mean(yv[(df[group] == g).values])] for g in gs])
        cells = C.voronoi_bounded(cents, bounds)
        for i, (g, poly) in enumerate(zip(gs, cells)):
            col = cmap[g]
            if len(poly) >= 3:
                ax.add_patch(Polygon(poly, closed=True, facecolor=col, edgecolor="black", lw=1.4, alpha=0.35, zorder=2))
        # raw data points scatter by group
        for g, col in cmap.items():
            m = (df[group] == g).values
            ax.scatter(xv[m], yv[m], s=18, color=col, alpha=0.85, edgecolor="white", lw=0.3, label=str(g), zorder=4)
        # centroid stars & group labels
        for i, (g, c) in enumerate(zip(gs, cents)):
            ax.scatter([c[0]], [c[1]], marker="X", s=110, color=cmap[g], edgecolor="black", lw=0.9, zorder=6)
            ax.text(c[0], c[1] + pad_y * 0.09, str(g), ha="center", va="bottom", fontsize=8.5, fontweight="bold",
                    color="#1A1A1A", zorder=7, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.82))
        ax.legend(title=group, loc="upper right", frameon=True, framealpha=0.9)
    else:
        # individual points Voronoi (cap at 60 points)
        idx = np.linspace(0, len(xv) - 1, min(60, len(xv))).astype(int)
        pts = np.column_stack([xv[idx], yv[idx]])
        cells = C.voronoi_bounded(pts, bounds)
        cols = C.get_qualitative_colors(len(idx), palette or "Set3")
        for i, poly in enumerate(cells):
            if len(poly) >= 3:
                ax.add_patch(Polygon(poly, closed=True, facecolor=cols[i], edgecolor="black", lw=0.9, alpha=0.7, zorder=2))
        ax.scatter(xv[idx], yv[idx], s=24, color="#222222", zorder=5)
    ax.set_xlim(bounds[0], bounds[1]); ax.set_ylim(bounds[2], bounds[3])
    ax.set_xlabel(x); ax.set_ylabel(y)
    if title:
        ax.set_title(title, fontsize=10.5)
    return fig


def mosaic_plot(data=None, x=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.34 马赛克图 (ggmosaic / vcd style): widths ∝ marginal count, heights ∝ conditional proportions."""
    if data is None:
        rng = np.random.default_rng(14)
        df = make_demo_data("alluvial")[["Baseline", "Response"]].rename(columns={"Baseline": "Condition", "Response": "Status"})
    else:
        df = C.load_table(data)
    non_num = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    if x and x in df.columns:
        x_col = x
        y_col = group if (group and group in df.columns) else next((c for c in non_num if c != x_col), None)
    else:
        x_col = non_num[0] if non_num else df.columns[0]
        y_col = group if (group and group in df.columns) else (non_num[1] if len(non_num) > 1 else None)
    # Also support contingency matrix input (numeric matrix + row/col labels)
    if y_col is None:
        ncols = C.numeric_cols(df)
        if len(ncols) >= 2:
            xlev = [str(i) for i in df.index]
            glev = [str(c) for c in ncols[:4]]
            ct = np.zeros((len(xlev), len(glev)))
            for i in range(len(xlev)):
                for j, gc in enumerate(glev):
                    ct[i, j] = float(df.loc[df.index[i], gc])
            rows_cats = xlev; col_cats = glev
        else:
            raise ValueError("Mosaic plot needs two categorical columns or a contingency matrix.")
    else:
        sub = df[[x_col, y_col]].dropna()
        xlev = C.as_categories(sub[x_col])
        glev = C.as_categories(sub[y_col])
        ct = np.zeros((len(xlev), len(glev)))
        for i, xv in enumerate(xlev):
            for j, gv in enumerate(glev):
                ct[i, j] = float(((sub[x_col] == xv) & (sub[y_col] == gv)).sum())
        rows_cats = [str(v) for v in xlev]; col_cats = [str(v) for v in glev]

    x_totals = ct.sum(axis=1)
    grand_total = x_totals.sum() or 1.0
    # gaps between mosaic tiles proportional to spacing
    gap_x = 0.018
    total_gap = gap_x * max(0, len(xlev) - 1)
    usable_w = 1.0 - total_gap
    x_cur = 0.0
    cols = C.get_qualitative_colors(len(glev), palette or "Set2")
    # Expected counts for Pearson residuals (vcd default shading)
    expected = np.outer(x_totals, ct.sum(axis=0)) / grand_total

    fig, ax = plt.subplots(figsize=figsize or (8.2, 6.0))
    for i in range(len(xlev)):
        w_i = (x_totals[i] / grand_total) * usable_w
        y_cur = 1.0  # stack from top down (category 0 at top like ggmosaic default)
        for j in range(len(glev)):
            frac_ij = ct[i, j] / (x_totals[i] or 1.0)
            h_ij = frac_ij * 1.0
            y0 = y_cur - h_ij
            y_cur = y0
            # residual shading option: tint color lightness by positive/negative Pearson residual
            resid = (ct[i, j] - expected[i, j]) / math.sqrt(max(expected[i, j], 1e-9)) if grand_total > 0 else 0.0
            base_c = C.hex_to_rgb(cols[j])
            if params.get("shade_residual", False):
                # red positive residual (more than expected), blue negative (less than expected), intensity by |resid|
                inten = min(1.0, abs(resid) / 3.5)
                r_target = np.array([0.85, 0.2, 0.2]) if resid > 0 else np.array([0.2, 0.45, 0.85])
                mix = inten * 0.75
                col_hex = C.rgb_to_hex(base_c * (1 - mix) + r_target * mix)
            else:
                col_hex = cols[j]
            ax.add_patch(Rectangle((x_cur, y0), w_i, max(0.0, h_ij), facecolor=col_hex, edgecolor="white", lw=1.6, zorder=3))
            if w_i > 0.06 and h_ij > 0.06:
                cnt_str = f"{int(round(ct[i, j]))}\n({frac_ij*100:.0f}%)"
                ax.text(x_cur + w_i / 2.0, y0 + h_ij / 2.0, cnt_str, ha="center", va="center",
                        fontsize=8, fontweight="bold", color=C.readable_text_color(col_hex), zorder=5, linespacing=1.25)
        # x group label below axis with sample size
        lbl_y = -0.045
        ax.text(x_cur + w_i / 2.0, lbl_y, f"{rows_cats[i]}\n(n={int(round(x_totals[i]))})",
                ha="center", va="top", fontsize=8.5, fontweight="bold")
        x_cur += w_i + gap_x

    # Legend on right for y_col categories
    handles = [Rectangle((0, 0), 1, 1, facecolor=cols[j], label=str(g)) for j, g in enumerate(glev)]
    ax.legend(handles=handles, title=y_col or "Group", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=8.5)
    ax.set_xlim(-0.01, 1.01)
    ax.set_ylim(-0.16, 1.02)
    ax.set_xticks([])
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8)
    ax.set_ylabel(y_col or "Proportion")
    ax.set_xlabel(x_col or "Category", labelpad=34)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_position(("data", 0))
    if title:
        ax.set_title(title, fontsize=10.5, pad=10)
    return fig


def sunburst_plot(data=None, level_cols=None, value=None, palette=None, title=None, figsize=None, **params):
    """图9.35 旭日图: multi-level sunburst via exact concentric Wedge rings."""
    if data is None:
        df = make_demo_data("hierarchy")
    else:
        df = C.load_table(data)
    if level_cols:
        lcols = [c for c in level_cols if c in df.columns]
    else:
        # pick non-numeric columns (excluding group label) sorted or in appearance order
        lcols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    lcols = lcols[:4]
    val = value if (value and value in df.columns) else next((c for c in ["value", "count", "size", "n"] if c in df.columns and pd.api.types.is_numeric_dtype(df[c])), None)

    df_s = df[lcols + ([val] if val else [])].dropna(subset=lcols).copy()
    for c in lcols:
        df_s[c] = df_s[c].astype(str)
    if val:
        df_s[val] = C.to_numeric(df_s[val])
    else:
        df_s["_w"] = 1.0
        val = "_w"

    # aggregate values at each level prefix
    K = len(lcols)
    fig, ax = plt.subplots(figsize=figsize or (8.4, 8.0))
    ax.set_aspect("equal"); ax.axis("off")

    # Build hierarchical tree nodes recursively in appearance order of child within parent
    root_total = float(df_s[val].sum()) or 1.0
    r_inner0 = 0.9
    ring_thickness = 1.05
    top_base_colors = C.get_qualitative_colors(max(df_s[lcols[0]].nunique(), 1), palette or "Set2")

    # Map l1 value -> base color
    l1_levels = C.as_categories(df_s[lcols[0]])
    l1_col_map = {lv: top_base_colors[i % len(top_base_colors)] for i, lv in enumerate(l1_levels)}

    label_items = []

    def draw_level(nodes: Dict[str, float], depth: int, start_ang_east: float, parent_path: Tuple[str, ...], base_col_hex: str):
        # nodes ordered by key appearance order (dict insertion order)
        sub_sum = sum(nodes.values()) or 1.0
        ang_cursor = start_ang_east
        for lbl, val_n in nodes.items():
            frac = val_n / sub_sum
            span_deg = frac * 360.0 * 0  # placeholder replaced below
        # Better: allocate full circle proportionally from 90 deg going clockwise (start at top going clockwise!)
        pass

    # Cleaner recursive allocation of clockwise angular spans (measured clockwise from North)
    def assign(node_key_path: Tuple[str, ...], depth: int, th_start: float, th_end: float):
        # query all rows matching prefix up to depth-1
        mask = np.ones(len(df_s), dtype=bool)
        for d in range(depth):
            mask &= (df_s[lcols[d]].values == node_key_path[d])
        sub = df_s[mask]
        if len(sub) == 0:
            return
        val_sum = float(sub[val].sum()) or 1.0
        r_in = r_inner0 + depth * ring_thickness
        r_out = r_in + ring_thickness
        # children at next depth
        if depth < K - 1:
            child_series = sub[lcols[depth]]
            child_levels = C.as_categories(child_series)
        else:
            child_levels = []

        # Draw wedge for this node's prefix span [th_start, th_end]
        # Use clockwise from North: convert to East CCW: e1 = 90 - th_end, e2 = 90 - th_start
        e1 = 90.0 - th_end
        e2 = 90.0 - th_start
        span_deg = abs(e2 - e1)

        # get label text for this node
        node_lbl = node_key_path[depth - 1] if depth > 0 else ""
        # base color from level 0 ancestor
        l1_anc = node_key_path[0] if len(node_key_path) >= 1 else l1_levels[0]
        base_c = l1_col_map.get(l1_anc, "#88BDBC")
        # progressive lighten for deeper levels
        tint_f = {1: 0.0, 2: 0.24, 3: 0.44, 4: 0.60}.get(depth, 0.0)
        fill_col = C.rgb_to_hex(C.hex_to_rgb(base_c) * (1 - tint_f) + np.ones(3) * tint_f)

        ax.add_patch(Wedge((0, 0), r_out, e1, e2, width=ring_thickness * 0.97,
                           facecolor=fill_col, edgecolor="white", lw=1.4, zorder=3))

        # label placement for this wedge
        th_mid = (th_start + th_end) / 2.0
        r_mid = (r_in + r_out) / 2.0
        rad = math.radians(th_mid)
        lx, ly = r_mid * math.sin(rad), r_mid * math.cos(rad)
        if depth == 0:
            # inner ring label inside inner circle hole if short
            pass
        elif span_deg >= 11.0:
            # radial label along mid-angle
            out_deg = ((90.0 - th_mid + 180.0) % 360.0) - 180.0
            if -90.0 <= out_deg <= 90.0:
                rot_l, ha_l = out_deg, "left"
                # place text radially inside ring centered at r_mid -> ha='center' works nicely for short labels
            else:
                rot_l = out_deg + 180.0 if out_deg < 0 else out_deg - 180.0
                ha_l = "right"
            short_txt = textwrap.shorten(node_lbl, width=13, placeholder="…")
            ax.text(lx, ly, short_txt, rotation=rot_l, rotation_mode="anchor", ha="center", va="center",
                    fontsize=7.2, fontweight="bold", color=C.readable_text_color(fill_col), zorder=6)
        elif span_deg >= 4.5:
            short_txt = textwrap.shorten(node_lbl, width=8, placeholder="…")
            ax.text(lx, ly, short_txt, ha="center", va="center", fontsize=5.8, color="#333333", zorder=6)

        # recurse children with proportional spans
        child_mask_full = sub
        if child_levels:
            cum_th = th_start
            total_span = th_end - th_start
            for cv in child_levels:
                c_sum = float(sub.loc[sub[lcols[depth]] == cv, val].sum())
                frac = c_sum / val_sum
                c_end = cum_th + frac * total_span
                new_path = node_key_path + (str(cv),)
                assign(new_path, depth + 1, cum_th, c_end)
                cum_th = c_end

    # Top-level nodes at depth=1? Let's handle level 0 as inner ring (depth=1 in rings):
    # Inner hole for root title
    total_all = root_total
    cum_th0 = 0.0
    for l1 in l1_levels:
        v1 = float(df_s.loc[df_s[lcols[0]] == l1, val].sum())
        frac1 = v1 / total_all
        th0, th1 = cum_th0, cum_th0 + frac1 * 360.0
        # draw inner ring wedge (ring index 0) manually then recurse deeper levels
        r_in0 = 1.15
        r_out0 = r_in0 + ring_thickness
        e1, e2 = 90.0 - th1, 90.0 - th0
        fill_c0 = l1_col_map[l1]
        ax.add_patch(Wedge((0, 0), r_out0, e1, e2, width=ring_thickness * 0.97, facecolor=fill_c0, edgecolor="white", lw=1.6, zorder=3))
        th_m = (th0 + th1) / 2.0
        rm = (r_in0 + r_out0) / 2.0
        lx, ly = rm * math.sin(math.radians(th_m)), rm * math.cos(math.radians(th_m))
        if (th1 - th0) >= 14:
            out_deg = ((90.0 - th_m + 180.0) % 360.0) - 180.0
            rot_l = out_deg if -90.0 <= out_deg <= 90.0 else (out_deg + 180.0 if out_deg < 0 else out_deg - 180.0)
            ax.text(lx, ly, textwrap.shorten(str(l1), width=10, placeholder="…"), rotation=rot_l, rotation_mode="anchor",
                    ha="center", va="center", fontsize=7.8, fontweight="bold", color=C.readable_text_color(fill_c0), zorder=6)
        # recurse depth=1 (children l2 -> ring index 1 at r_in = r_in0 + ring_thickness)
        for c2 in C.as_categories(df_s.loc[df_s[lcols[0]] == l1, lcols[1]]) if K > 1 else []:
            v2 = float(df_s.loc[(df_s[lcols[0]] == l1) & (df_s[lcols[1]] == c2), val].sum())
            f2 = v2 / v1
            th_a = th0 + (th0 - th0)  # compute exact offset within parent from cumulative below
            pass
        # clean recursion starting at depth=2 (lcols[1]) given parent th0, th1
        def draw_children(prefix_vals: Tuple[str, ...], start_d: int, th_a: float, th_b: float):
            # start_d is index into lcols for the children to draw
            if start_d >= K:
                return
            sub_m = np.ones(len(df_s), dtype=bool)
            for d in range(len(prefix_vals)):
                sub_m &= (df_s[lcols[d]].values == prefix_vals[d])
            sub = df_s[sub_m]
            v_parent = float(sub[val].sum()) or 1.0
            cur_t = th_a
            span_tot = th_b - th_a
            child_levels_d = C.as_categories(sub[lcols[start_d]])
            for cv in child_levels_d:
                v_cv = float(sub.loc[sub[lcols[start_d]] == cv, val].sum())
                frac_cv = v_cv / v_parent
                th_c = cur_t + frac_cv * span_tot
                r_in_d = r_in0 + start_d * ring_thickness
                r_out_d = r_in_d + ring_thickness
                e1d, e2d = 90.0 - th_c, 90.0 - cur_t
                base_anc = l1_col_map.get(prefix_vals[0], "#88BDBC") if prefix_vals else "#88BDBC"
                tint_f = {0: 0.22, 1: 0.42, 2: 0.62}.get(start_d - 1, 0.55)
                fc = C.rgb_to_hex(C.hex_to_rgb(base_anc) * (1 - tint_f) + np.ones(3) * tint_f)
                ax.add_patch(Wedge((0, 0), r_out_d, e1d, e2d, width=ring_thickness * 0.97, facecolor=fc, edgecolor="white", lw=1.2, zorder=3))
                sp_d = th_c - cur_t
                th_md = (cur_t + th_c) / 2.0
                r_md = (r_in_d + r_out_d) / 2.0
                lxd, lyd = r_md * math.sin(math.radians(th_md)), r_md * math.cos(math.radians(th_md))
                if sp_d >= 9.0:
                    out_d = ((90.0 - th_md + 180.0) % 360.0) - 180.0
                    rot_d = out_d if -90.0 <= out_d <= 90.0 else (out_d + 180.0 if out_d < 0 else out_d - 180.0)
                    ax.text(lxd, lyd, textwrap.shorten(str(cv), width=11, placeholder="…"), rotation=rot_d, rotation_mode="anchor",
                            ha="center", va="center", fontsize=6.8, fontweight="bold", color=C.readable_text_color(fc), zorder=6)
                elif sp_d >= 3.5:
                    ax.text(lxd, lyd, str(cv)[:5], ha="center", va="center", fontsize=5.4, color="#222222", zorder=6)
                draw_children(prefix_vals + (str(cv),), start_d + 1, cur_t, th_c)
                cur_t = th_c

        if K > 1:
            draw_children((str(l1),), 1, th0, th1)
        cum_th0 = th1

    r_max = r_inner0 + K * ring_thickness
    ax.add_patch(Circle((0, 0), 1.10, facecolor="white", edgecolor="none", zorder=5))
    ax.text(0, 0, "Hierarchy\nSunburst", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#444444", zorder=6)
    ax.set_xlim(-r_max * 1.05, r_max * 1.05)
    ax.set_ylim(-r_max * 1.05, r_max * 1.05)
    if title:
        ax.set_title(title, fontsize=11.5, pad=10)
    return fig


def waffle_plot(data=None, category=None, value=None, palette=None, title=None, figsize=None, brick=False, **params):
    """图9.67 基础华夫图 & 图9.68 砖块风格华夫图 (ggbrick staggered rows)."""
    if data is None:
        df = pd.DataFrame({"category": ["Lymphocytes", "Monocytes", "Neutrophils", "Eosinophils", "Basophils"],
                           "value": [34, 22, 28, 11, 5]})
    else:
        df = C.load_table(data)
    from .recipes_basic import _pie_data
    cats, vals = _pie_data(df, category, value)
    total_v = sum(vals)
    n_total = int(params.get("total", 100))
    # compute integer counts summing to n_total via largest remainder
    raw_counts = np.array(vals, dtype=float) / total_v * n_total
    base_counts = np.floor(raw_counts).astype(int)
    rem = n_total - base_counts.sum()
    order_rem = np.argsort(-(raw_counts - base_counts))
    for i in range(int(rem)):
        base_counts[order_rem[i % len(order_rem)]] += 1

    cols = C.get_qualitative_colors(len(cats), palette or "Set2")
    ncols_grid = int(params.get("ncols", 10))
    nrows_grid = int(math.ceil(n_total / ncols_grid))

    # expand block color list in order
    block_colors = []
    for c_idx, cnt in enumerate(base_counts):
        block_colors.extend([cols[c_idx % len(cols)]] * int(cnt))

    fig, ax = plt.subplots(figsize=figsize or (8.4, max(4.6, nrows_grid * 0.42 + 2.6)))
    ax.set_aspect("equal"); ax.axis("off")
    idx = 0
    if brick:
        # brick wall: odd rows shifted right by half brick width (staggered bricks like ggbrick::geom_brick)
        brick_w = 1.25
        brick_h = 0.72
        gap = 0.09
        for r in range(nrows_grid):
            is_odd = (r % 2 == 1)
            row_offset = brick_w / 2.0 if is_odd else 0.0
            # number of bricks in this row: ncols_grid for even, ncols_grid-1 (or shifted partial) for odd
            n_in_row = ncols_grid - 1 if is_odd else ncols_grid
            # start x position so staggered row centers under even row
            x_start = -brick_w * 0.25 if is_odd else 0.0
            for c_i in range(n_in_row):
                if idx >= len(block_colors):
                    break
                x = x_start + c_i * brick_w
                y = (nrows_grid - 1 - r) * (brick_h + gap)
                ax.add_patch(FancyBboxPatch((x, y), brick_w - gap * 1.4, brick_h,
                                            boxstyle="round,pad=0,rounding_size=0.06",
                                            facecolor=block_colors[idx], edgecolor="white", lw=0.7, zorder=3))
                idx += 1
        total_w = ncols_grid * brick_w
        ax.set_xlim(-brick_w * 0.8, total_w + brick_w * 0.2)
        ax.set_ylim(-1.5, nrows_grid * (brick_h + gap) + 1.5)
    else:
        sq = 1.0; gap_s = 0.14
        for r in range(nrows_grid):
            for c_i in range(ncols_grid):
                if idx >= len(block_colors):
                    break
                x = c_i * (sq + gap_s)
                y = (nrows_grid - 1 - r) * (sq + gap_s)
                ax.add_patch(FancyBboxPatch((x, y), sq, sq, boxstyle="round,pad=0,rounding_size=0.12",
                                            facecolor=block_colors[idx], edgecolor="white", lw=0.5, zorder=3))
                idx += 1
        ax.set_xlim(-0.8, ncols_grid * (sq + gap_s) + 0.8)
        ax.set_ylim(-1.2, nrows_grid * (sq + gap_s) + 1.2)

    handles = [Line2D([0], [0], marker="s", color="none", markerfacecolor=cols[i], markersize=10,
                      label=f"{cats[i]} ({vals[i] / total_v * 100:.1f}%)") for i in range(len(cats))]
    ax.legend(handles=handles, title="Category (share)", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=9)
    ax.set_title(title or ("砖块风格华夫图 (Brick-style waffle)" if brick else "基础华夫图 (Waffle chart, 100 blocks)"), fontsize=11, pad=10)
    return fig


def _shape_path(shape: str) -> MplPath:
    t = np.linspace(0, 2 * np.pi, 400)
    if shape == "heart":
        x = 16 * np.sin(t) ** 3
        y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
        pts = np.column_stack([x / 17.0, (y + 2.0) / 17.0])
        return MplPath(pts)
    if shape == "star":
        pts = C.star_marker(1.0, 0.48, 5)
        return MplPath(pts)
    # circle default
    return MplPath(np.column_stack([np.cos(t), np.sin(t)]))


def wordcloud_plot(data=None, word=None, freq=None, palette=None, title=None, figsize=None, mask_shape=None, **params):
    """图9.69 基础词云图 & 图9.70 特殊形状词云图 (heart/star/circle mask).

    Self-contained spiral placement with exact renderer text bounding boxes -> PDF text stays editable!
    """
    df = get_demo("wordcloud", data) if data is not None else make_demo_data("wordcloud")
    word = word or next((c for c in ["word", "text", "term", "label"] if c in df.columns), df.columns[0])
    freq = freq or next((c for c in ["freq", "value", "count", "n"] if c in df.columns and pd.api.types.is_numeric_dtype(df[c])), C.numeric_cols(df)[0])
    sub = df[[word, freq]].dropna().copy()
    sub[freq] = C.to_numeric(sub[freq])
    sub = sub.sort_values(freq, ascending=False).head(int(params.get("max_words", 42)))
    words = sub[word].astype(str).tolist()
    weights = sub[freq].values.astype(float)
    w_min, w_max = float(np.min(weights)), float(np.max(weights))

    fig, ax = plt.subplots(figsize=figsize or (8.6, 6.8))
    ax.set_xlim(-1.35, 1.35); ax.set_ylim(-1.25, 1.35)
    ax.set_aspect("equal"); ax.axis("off")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    cols = C.get_qualitative_colors(len(words), palette or "Set1")
    min_fs = float(params.get("min_font", 8))
    max_fs = float(params.get("max_font", 34))
    if w_max - w_min < 1e-6:
        fs_vals = np.full(len(words), (min_fs + max_fs) / 2)
    else:
        fs_vals = min_fs + (max_fs - min_fs) * np.sqrt((weights - w_min) / (w_max - w_min))

    # Mask polygon test points (word bounding box corners + center must lie inside mask)
    m_path = _shape_path(mask_shape) if mask_shape else None

    def inside_mask(cx, cy, hw, hh):
        if m_path is None:
            return (abs(cx) + hw <= 1.25) and (abs(cy) + hh <= 1.18)
        pts = np.array([[cx, cy], [cx - hw * 0.92, cy - hh * 0.85], [cx + hw * 0.92, cy - hh * 0.85],
                        [cx - hw * 0.92, cy + hh * 0.85], [cx + hw * 0.92, cy + hh * 0.85]])
        return bool(np.all(m_path.contains_points(pts)))

    placed_boxes = []  # in data coords (cx, cy, hw, hh)
    rng = np.random.default_rng(7)

    # map data units <-> display pixels to convert bounding boxes from renderer accurately
    ax_b = ax.get_window_extent(renderer=renderer)
    span_x = ax.get_xlim()[1] - ax.get_xlim()[0]
    span_y = ax.get_ylim()[1] - ax.get_ylim()[0]
    px_per_dx = ax_b.width / span_x
    px_per_dy = ax_b.height / span_y

    for i, (w_txt, fs_base) in enumerate(zip(words, fs_vals)):
        rot = 90 if (i % 8 == 5 and params.get("rotate", True) and not mask_shape) else 0
        col = cols[i % len(cols)]
        for shrink_f in ((1.0, 0.88, 0.76, 0.64, 0.54, 0.46) if mask_shape else (1.0, 0.9, 0.8)):
            fs = fs_base * shrink_f
            placed_ok = False
            theta_step = 0.20
            n_steps_max = 2600
            scale_r = 0.012
            for st in range(n_steps_max):
                ang = st * theta_step
                rad_r = scale_r * ang
                cx = rad_r * math.cos(ang)
                cy = rad_r * math.sin(ang) * (0.90 if not mask_shape else 1.0)
                t_tmp = ax.text(0, 0, w_txt, fontsize=fs, fontweight="bold", rotation=rot)
                bb = t_tmp.get_window_extent(renderer=renderer)
                t_tmp.remove()
                hw_data = (bb.width / px_per_dx) / 2.0 * 0.90
                hh_data = (bb.height / px_per_dy) / 2.0 * 0.86
                if not inside_mask(cx, cy, hw_data, hh_data):
                    continue
                coll = False
                for bx, by, bhw, bhh in placed_boxes:
                    if abs(cx - bx) < (hw_data + bhw) * 1.03 and abs(cy - by) < (hh_data + bhh) * 1.03:
                        coll = True
                        break
                if not coll:
                    ax.text(cx, cy, w_txt, fontsize=fs, color=col, fontweight="bold", ha="center", va="center",
                            rotation=rot, rotation_mode="anchor", zorder=3)
                    placed_boxes.append((cx, cy, hw_data, hh_data))
                    placed_ok = True
                    break
            if placed_ok:
                break
    if m_path is not None and params.get("show_outline", True):
        poly = m_path.vertices
        out_col = "#F5A3B7" if mask_shape == "heart" else "#DDDDDD"
        ax.plot(poly[:, 0], poly[:, 1], color=out_col, lw=1.3, ls=(0, (4, 3)), alpha=0.85, zorder=1)
    lim = 1.3
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim * 0.92, lim * 0.92)
    if title:
        ax.set_title(title or ("特殊形状词云图" if mask_shape else "基础词云图"), fontsize=11, pad=8)
    return fig


# ===========================================================================
# Bio-domain plots: gene structure, plasmid map, flowchart, Whittaker biome
# ===========================================================================

def _gene_arrow_poly(x0, x1, yc, height, direction=1):
    """Directional chevron-arrow polygon for gene feature from x0 to x1."""
    half_h = height / 2.0
    L = abs(x1 - x0)
    head = min(L * 0.35, height * 1.4)
    if direction >= 0:  # pointing right (+ strand)
        pts = [
            (x0, yc - half_h), (x1 - head, yc - half_h), (x1, yc),
            (x1 - head, yc + half_h), (x0, yc + half_h), (x0 + head * 0.7, yc),
        ]
    else:  # pointing left (- strand)
        pts = [
            (x1, yc - half_h), (x0 + head, yc - half_h), (x0, yc),
            (x0 + head, yc + half_h), (x1, yc + half_h), (x1 - head * 0.7, yc),
        ]
    return pts


def gene_structure(data=None, molecule=None, gene=None, palette=None, title=None, figsize=None, **params):
    """图9.38 基因结构图 (gggenes geom_gene_arrow): directional gene arrows per genomic molecule/locus."""
    df = get_demo("genes", data)
    mol_col = molecule or ("molecule" if "molecule" in df.columns else df.columns[0])
    gene_col = gene or ("gene" if "gene" in df.columns else "feature")
    if gene_col not in df.columns:
        gene_col = df.columns[1]
    sub_col = next((c for c in ["subgroup", "group", "type", "feature"] if c in df.columns), None)
    if sub_col is None:
        sub_col = gene_col

    mols = C.as_categories(df[mol_col])
    g_levels = C.as_categories(df[sub_col])
    cols = C.get_qualitative_colors(max(len(g_levels), 1), palette or "Set2")
    g_cmap = {g: cols[i] for i, g in enumerate(g_levels)}

    fig, ax = plt.subplots(figsize=figsize or (10.0, max(3.6, len(mols) * 1.05 + 1.8)))
    all_start = C.to_numeric(df["start"]).values
    all_end = C.to_numeric(df["end"]).values
    x_min_all, x_max_all = float(np.min(all_start)), float(np.max(all_end))
    span_all = x_max_all - x_min_all

    for ri, mol in enumerate(mols):
        yc = (len(mols) - 1 - ri) * 1.0
        sub = df[df[mol_col] == mol].sort_values("start")
        # backbone line across molecule span
        x_a = float(C.to_numeric(sub["start"]).min())
        x_b = float(C.to_numeric(sub["end"]).max())
        ax.plot([x_a, x_b], [yc, yc], color="#BBBBBB", lw=1.6, zorder=1)
        for _, r in sub.iterrows():
            x0, x1 = float(r["start"]), float(r["end"])
            strand = str(r.get("strand", "+"))
            direction = 1 if strand in ("+", "1", "1.0") else -1
            gname = str(r[gene_col])
            sg = r[sub_col]
            col = g_cmap.get(sg, cols[hash(gname) % len(cols)])
            poly = _gene_arrow_poly(x0, x1, yc, height=0.52, direction=direction)
            ax.add_patch(Polygon(poly, closed=True, facecolor=col, edgecolor="#333333", lw=0.8, zorder=3))
            # gene label above arrow centered
            ax.text((x0 + x1) / 2.0, yc + 0.33, gname, ha="center", va="bottom", fontsize=7.5, fontweight="bold", style="italic", zorder=5)
        ax.text(x_min_all - span_all * 0.02, yc, str(mol), ha="right", va="center", fontsize=8.5, fontweight="bold")

    ax.set_xlim(x_min_all - span_all * 0.14, x_max_all + span_all * 0.03)
    ax.set_ylim(-0.7, len(mols) - 1 + 0.85)
    ax.set_yticks([])
    ax.set_xlabel("Genomic coordinate (bp)")
    # format x ticks in kb if large
    if span_all > 5000:
        from matplotlib.ticker import FuncFormatter
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1000:.0f}k"))
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); ax.spines["left"].set_visible(False)
    handles = [Line2D([0], [0], marker=">", color="none", markerfacecolor=g_cmap[g], markeredgecolor="#333333", markersize=9, label=str(g)) for g in g_levels[:8]]
    ax.legend(handles=handles, title=sub_col if sub_col != gene_col else "Family", loc="upper left", bbox_to_anchor=(1.01, 1.0), frameon=False, fontsize=8)
    if title:
        ax.set_title(title or "Gene structure arrows (gggenes geom_gene_arrow)", fontsize=11, pad=10)
    return fig


def plasmid_map(data=None, title=None, figsize=None, palette=None, **params):
    """图9.72 质粒图谱 (plasmapR): circular plasmid map with directional CDS wedges, bp scale & center label."""
    if data is None:
        df = make_demo_data("plasmid")
        total_len = int(df["total_length"].iloc[0]) if "total_length" in df.columns else 10240
    else:
        df = C.load_table(data)
        total_len = int(df["total_length"].iloc[0]) if "total_length" in df.columns else int(C.to_numeric(df["end"]).max())

    t_col = "type" if "type" in df.columns else None
    types = C.as_categories(df[t_col]) if t_col else list(pd.unique(df["feature"]))[:8]
    cols = C.get_qualitative_colors(max(len(types), 1), palette or "Set2")
    type_cmap = {t: cols[i] for i, t in enumerate(types)}

    fig, ax = plt.subplots(figsize=figsize or (8.8, 8.4))
    ax.set_aspect("equal"); ax.axis("off")

    # radii (bp fraction maps to angle 0..360 clockwise from North)
    r_back_in, r_back_out = 3.6, 3.85   # outer backbone ring
    r_gene_in, r_gene_out = 3.0, 3.52   # feature arrows ring
    r_scale = 2.82                       # inner bp tick circle

    # outer gray plasmid backbone circle
    ax.add_patch(Wedge((0, 0), r_back_out, 0, 360, width=r_back_out - r_back_in, facecolor="#E5E7EB", edgecolor="#999999", lw=0.8, zorder=2))

    # bp tick marks along inner circle every 500 bp with labels every 1000 bp
    step_bp = 500 if total_len <= 20000 else 1000
    for bp in range(0, total_len, step_bp):
        frac = bp / total_len
        th_deg = frac * 360.0  # clockwise from North
        rad = math.radians(th_deg)
        # position (clockwise from North): x = r*sin(rad), y = r*cos(rad)
        r1 = r_scale - 0.06
        r2 = r_scale + (0.12 if bp % 1000 == 0 else 0.06)
        ax.plot([r1 * math.sin(rad), r2 * math.sin(rad)], [r1 * math.cos(rad), r2 * math.cos(rad)], color="#666666", lw=0.7, zorder=3)
        if bp % 1000 == 0:
            rl = r_scale - 0.25
            lx, ly = rl * math.sin(rad), rl * math.cos(rad)
            ax.text(lx, ly, f"{bp}", ha="center", va="center", fontsize=6, color="#555555",
                    rotation=-th_deg if -90 <= -th_deg <= 90 else -th_deg + 180 if -th_deg > 90 else -th_deg - 180)

    # directional curved feature arrows (arc body + triangular arrowhead at strand end)
    for _, r in df.iterrows():
        start_bp = float(r["start"]) % total_len
        end_bp = float(r["end"])
        span_bp = end_bp - start_bp
        if span_bp <= 0:
            span_bp += total_len
        strand = str(r.get("strand", "+"))
        t_val = r[t_col] if t_col else str(r["feature"])
        col = type_cmap.get(t_val, cols[hash(str(r["feature"])) % len(cols)])
        name = str(r["feature"])

        # compute start & end clockwise-from-north angles
        th_start = start_bp / total_len * 360.0
        th_end = ((start_bp + span_bp) / total_len) * 360.0
        # direction arrow tip:
        # Convert CW-from-North to matplotlib East-CCW angle: east_deg = 90 - th_clock
        # For '+' strand moving clockwise (th increases, east_deg decreases), arrow tip at th_end (larger th)
        tip_deg_half = min(3.2, (th_end - th_start) * 0.35)  # half-angle width in degrees for arrow tip length
        # Build curved arrow polygon in Cartesian (CW from North helper)
        def cw_pt(radius, th_cw_deg):
            rr = math.radians(th_cw_deg)
            return (radius * math.sin(rr), radius * math.cos(rr))

        r_mid = (r_gene_in + r_gene_out) / 2.0
        if strand in ("+", "1", "1.0"):
            # body from th_start to th_end - tip_ang, head from th_end - tip_ang to th_end
            body_end = th_end - tip_deg_half * 2.0
            n_arc = max(8, int((body_end - th_start) * 1.5))
            ths = np.linspace(th_start, body_end, n_arc)
            outer_arc = [cw_pt(r_gene_out, t) for t in ths]
            inner_arc = [cw_pt(r_gene_in, t) for t in ths]
            tip_pt = cw_pt(r_mid, th_end)
            poly_pts = outer_arc + [tip_pt] + inner_arc[::-1]
        else:
            body_start = th_start + tip_deg_half * 2.0
            n_arc = max(8, int((th_end - body_start) * 1.5))
            ths = np.linspace(body_start, th_end, n_arc)
            outer_arc = [cw_pt(r_gene_out, t) for t in ths]
            inner_arc = [cw_pt(r_gene_in, t) for t in ths]
            tip_pt = cw_pt(r_mid, th_start)
            poly_pts = [tip_pt] + outer_arc + inner_arc[::-1]
        ax.add_patch(Polygon(poly_pts, closed=True, facecolor=col, edgecolor="#333333", lw=0.7, alpha=0.92, zorder=4))

        # external feature label with radial leader line
        th_mid = (th_start + th_end) / 2.0
        rr_leader1 = r_back_out + 0.08
        rr_leader2 = r_back_out + 0.42
        lx1, ly1 = cw_pt(rr_leader1, th_mid)
        lx2, ly2 = cw_pt(rr_leader2, th_mid)
        ha = "left" if lx2 >= 0 else "right"
        x_txt = lx2 + (0.12 if ha == "left" else -0.12)
        ax.plot([lx1, lx2, x_txt], [ly1, ly2, ly2], color="#888888", lw=0.7, zorder=3)
        ax.text(x_txt + (0.06 if ha == "left" else -0.06), ly2, name, ha=ha, va="center", fontsize=7.8, fontweight="bold", zorder=5)

    # Center label: plasmid name and size
    ax.text(0, 0.22, params.get("plasmid_name", "pCas-Report-v2"), ha="center", va="center", fontsize=12, fontweight="bold", color="#1F3B57")
    ax.text(0, -0.22, f"{total_len:,} bp", ha="center", va="center", fontsize=11, fontweight="bold", color="#C0392B")

    handles = [Line2D([0], [0], marker="s", color="none", markerfacecolor=type_cmap[t], markersize=9, label=str(t)) for t in types[:10]]
    ax.legend(handles=handles, title="Feature type", loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=False, fontsize=8)
    lim = 5.5
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
    if title:
        ax.set_title(title or "Circular plasmid map (质粒图谱)", fontsize=12, pad=10)
    return fig


def _box_dims_for(text: str):
    lines = textwrap.fill(text, width=22).split("\n")
    max_ch = max(len(l) for l in lines)
    bw = min(3.3, max(1.9, max_ch * 0.085 + 0.45))
    bh = max(0.62, len(lines) * 0.24 + 0.34)
    return bw, bh


def flowchart_plot(data=None, source=None, target=None, label=None, palette=None, title=None, figsize=None, **params):
    """图9.39 / 9.73 流程图 (ggflowchart / CONSORT): layered flowchart with outer-lane exclusion branches.

    Main flow nodes sit in vertical layers (x=0 for single chain, side-by-side columns for parallel arms).
    Exclusion/lost nodes are placed in dedicated OUTER lanes (left branch -> far left lane, right branch -> far
    right lane), so horizontal branch arrows travel ONLY through empty outer space and never cross boxes.
    """
    df = get_demo("flowchart", data)
    source = source or ("source" if "source" in df.columns else df.columns[0])
    target = target or ("target" if "target" in df.columns else df.columns[1])
    label_col = label if (label and label in df.columns) else ("label" if "label" in df.columns else None)
    g_col = "group" if "group" in df.columns else None

    edges = list(zip(df[source].astype(str), df[target].astype(str)))
    nodes = list(dict.fromkeys([u for u, _ in edges] + [v for _, v in edges]))
    preds = defaultdict(list); children = defaultdict(list)
    for u, v in edges:
        if u != v and u not in preds[v]:
            preds[v].append(u); children[u].append(v)

    def is_side(name):
        low = name.lower()
        return any(k in low for k in ("excluded", "lost", "exclusion", "排除", "剔除", "失访")) or (len(children[name]) == 0 and len(preds[name]) == 1 and layer_is_leaf_branch(name))

    memo_l = {}
    def layer(n):
        if n in memo_l:
            return memo_l[n]
        memo_l[n] = 0
        if preds.get(n):
            memo_l[n] = 1 + max(layer(p) for p in preds[n])
        return memo_l[n]
    layer_is_leaf_cache = {}
    def layer_is_leaf_branch(n):
        # a leaf node is an exclusion side branch if it has Excluded/Lost or its label has (n=...) and parent continues downward
        if n in layer_is_leaf_cache:
            return layer_is_leaf_cache[n]
        low = n.lower()
        if "excluded" in low or "lost" in low or "排除" in low or "失访" in low:
            layer_is_leaf_cache[n] = True
            return True
        # parent has another child that is NOT a leaf -> this leaf is a side exclusion
        p_list = preds.get(n, [])
        if len(p_list) == 1 and children.get(p_list[0]):
            siblings = children[p_list[0]]
            has_nonleaf_sib = any(len(children.get(sib, [])) > 0 for sib in siblings)
            layer_is_leaf_cache[n] = has_nonleaf_sib
            return has_nonleaf_sib
        layer_is_leaf_cache[n] = False
        return False

    for n in nodes:
        layer(n)

    main_nodes = [n for n in nodes if not is_side(n)]
    side_nodes = [n for n in nodes if is_side(n)]
    layer_to_main = defaultdict(list)
    for n in nodes:
        if not is_side(n):
            L = layer(n)
            if n not in layer_to_main[L]:
                layer_to_main[L].append(n)
    max_L = max(layer_to_main.keys()) if layer_to_main else 0
    y_unit = 1.65
    pos_map = {}
    for L in range(max_L + 1):
        ns = layer_to_main.get(L, [])
        n_in = len(ns)
        for idx_n, n in enumerate(ns):
            x_n = 0.0 if n_in == 1 else (idx_n - (n_in - 1) / 2.0) * 3.2
            y_n = -L * y_unit
            pos_map[n] = (x_n, y_n)

    # Place side exclusions on outer lanes:
    # For a layer with multiple parallel branches, leftmost branches go to left outer lane, rightmost to right outer lane;
    # group side exclusions of the SAME parent together and stagger them vertically near parent y.
    xs_main = [pos_map[n][0] for n in main_nodes if n in pos_map]
    hw_main_max = max((_box_dims_for(n)[0] / 2.0 for n in main_nodes if n in pos_map), default=1.3)
    x_left_lane = (min(xs_main) if xs_main else 0.0) - hw_main_max - 2.9
    x_right_lane = (max(xs_main) if xs_main else 0.0) + hw_main_max + 2.9

    # group side nodes by (parent, side_tag)
    groups_side = defaultdict(list)
    for s_n in side_nodes:
        p_n = preds[s_n][0] if preds.get(s_n) else None
        px_p, py_p = pos_map.get(p_n, (0.0, -layer(s_n) * y_unit))
        n_same_layer = sum(1 for mm in main_nodes if mm in pos_map and abs(pos_map[mm][1] - py_p) < 0.2)
        if n_same_layer > 1:
            tag = "L" if px_p < 0.0 else ("M" if abs(px_p) < 1e-6 else "R")
        else:
            tag = "R"  # single-chain parent -> right outer lane (classic CONSORT)
        groups_side[(p_n, tag)].append(s_n)

    for (p_n, tag), s_list in groups_side.items():
        px_p, py_p = pos_map.get(p_n, (0.0, 0.0))
        if tag == "L":
            tx = x_left_lane
        else:
            tx = x_right_lane
        for k_s, s_n in enumerate(s_list):
            # keep first exclusion at parent y (horizontal straight arrow), stack subsequent above/below without crossing parent box
            y_off = k_s * 1.18 if tag == "R" else -k_s * 1.18
            pos_map[s_n] = (tx, py_p + y_off if k_s == 0 else py_p - k_s * 1.22)

    # Verify no box overlaps at all; if any unexpected collision in side lane, nudge vertically inside outer lane
    dims_half = {n: tuple(v / 2.0 for v in _box_dims_for(n)) for n in nodes}
    side_only = [n for n in nodes if n in side_nodes]
    for _ in range(80):
        moved = False
        for i_a in range(len(nodes)):
            for i_b in range(i_a + 1, len(nodes)):
                ka, kb = nodes[i_a], nodes[i_b]
                xa, ya = pos_map[ka]; xb, yb = pos_map[kb]
                ox = (dims_half[ka][0] + dims_half[kb][0] + 0.3) - abs(xa - xb)
                oy = (dims_half[ka][1] + dims_half[kb][1] + 0.25) - abs(ya - yb)
                if ox > 0 and oy > 0:
                    # nudge only side nodes (main layout is clean lattice)
                    if ka in side_only and kb in main_nodes:
                        dir_y = 1.0 if ya >= yb else -1.0
                        pos_map[ka] = (xa, ya + dir_y * oy)
                        moved = True
                    elif kb in side_only and ka in main_nodes:
                        dir_y = 1.0 if yb >= ya else -1.0
                        pos_map[kb] = (xb, yb + dir_y * oy)
                        moved = True
                    elif ka in side_only and kb in side_only:
                        dir_y = 1.0 if ya >= yb else -1.0
                        pos_map[ka] = (xa, ya + dir_y * oy * 0.5)
                        pos_map[kb] = (xb, yb - dir_y * oy * 0.5)
                        moved = True
        if not moved:
            break

    fig, ax = plt.subplots(figsize=figsize or (max(8.2, (max(xs_main) - min(xs_main) + 12) * 0.95), max(5.6, (max_L + 1) * 1.55 + 1.6)))

    # Draw arrows behind boxes
    for _, r in df.iterrows():
        u, v = str(r[source]), str(r[target])
        if u not in pos_map or v not in pos_map:
            continue
        x0, y0 = pos_map[u]; x1, y1 = pos_map[v]
        wu, hu = 2 * dims_half[u][0], 2 * dims_half[u][1]
        wv, hv = 2 * dims_half[v][0], 2 * dims_half[v][1]
        if abs(x1 - x0) < 0.35:
            start = (x0, y0 - hu / 2.0)
            end = (x1, y1 + hv / 2.0)
            cstyle = "arc3,rad=0.0"
        elif abs(y1 - y0) < 0.35:
            sgn = 1.0 if x1 > x0 else -1.0
            start = (x0 + sgn * wu / 2.0, y0)
            end = (x1 - sgn * wv / 2.0, y1)
            cstyle = "arc3,rad=0.0"
        else:
            # orthogonal L-shaped / smooth curved connector avoiding intermediate boxes:
            # go from bottom of parent down to just above target, then into target top -> since target x differs (parallel branches),
            # draw straight diagonal arrow into target TOP edge which travels through gap between columns
            sgn = 1.0 if x1 > x0 else -1.0
            start = (x0 + sgn * wu * 0.28, y0 - hu / 2.0)
            end = (x1, y1 + hv / 2.0)
            cstyle = "arc3,rad=" + ("-0.06" if sgn > 0 else "0.06")
        arr = FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=13,
                              connectionstyle=cstyle, color="#2C3E50", lw=1.2, zorder=2, shrinkA=1, shrinkB=2)
        ax.add_patch(arr)
        lbl_t = str(r[label_col]) if label_col and label_col in r and pd.notna(r[label_col]) else ""
        if lbl_t:
            mx, my = (start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0 + 0.14
            ax.text(mx, my, lbl_t, fontsize=7, color="#555555", ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.88), zorder=5)

    # Node boxes on top
    g_levels = C.as_categories(df[g_col]) if g_col else []
    g_pal = C.get_qualitative_colors(max(len(g_levels), 1), palette or "Set2")
    for n in nodes:
        cx, cy = pos_map[n]
        grp_vals = df.loc[(df[source].astype(str) == n) | (df[target].astype(str) == n), g_col] if g_col else pd.Series([])
        gv = str(grp_vals.iloc[0]) if len(grp_vals) else None
        if is_side(n):
            face_c = "#FADBD8"
        elif gv and gv in g_levels:
            face_c = g_pal[g_levels.index(gv)]
        else:
            face_c = "#EBF5FB"
        bw, bh = _box_dims_for(n)
        ax.add_patch(FancyBboxPatch((cx - bw / 2, cy - bh / 2), bw, bh,
                                    boxstyle="round,pad=0.03,rounding_size=0.12",
                                    facecolor=face_c, edgecolor="#34495E", lw=1.1, zorder=4))
        ax.text(cx, cy, textwrap.fill(n, width=22), ha="center", va="center", fontsize=8, color="#1B2631", zorder=6, linespacing=1.25)

    xs_all = [p[0] for p in pos_map.values()]
    ys_all = [p[1] for p in pos_map.values()]
    ax.set_xlim(min(xs_all) - 2.25, max(xs_all) + 2.25)
    ax.set_ylim(min(ys_all) - 1.2, max(ys_all) + 1.2)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title or "Flowchart (流程图 / STROBE 研究对象筛选流程)", fontsize=11, pad=8)
    return fig


def whittaker_plot(data=None, x=None, y=None, group=None, palette=None, title=None, figsize=None, **params):
    """图9.40 / 9.74 Whittaker 生物群系图 (plotbiomes): exact Ricklefs biome polygons + optional sample points."""
    import json as _json
    wb_path = C.DATA_DIR / "whittaker_biomes.json"
    wb = _json.loads(wb_path.read_text(encoding="utf-8"))
    polys = wb["polygons"]
    biome_colors = wb["colors"]

    fig, ax = plt.subplots(figsize=figsize or (8.8, 6.6))
    all_x, all_y = [], []
    for seg in polys:
        bname = seg["biome"]
        coords = seg["coords"]
        arr = np.array(coords, dtype=float)
        all_x.extend(arr[:, 0]); all_y.extend(arr[:, 1])
        col = biome_colors.get(bname, "#CCCCCC")
        ax.add_patch(Polygon(arr, closed=True, facecolor=col, edgecolor="#F9F9F9", lw=1.0, alpha=0.95, zorder=2))

    min_x, max_x = min(all_x), max(all_x)
    min_y, max_y = min(all_y), max(all_y)
    # Representative biome labels at centroids (light-weight, readable)
    if params.get("show_labels", True):
        for seg in polys:
            bname = seg["biome"]
            arr = np.array(seg["coords"], dtype=float)
            cx, cy = float(np.median(arr[:, 0])), float(np.median(arr[:, 1]))
            # place small dark label at median position
            lbl_short = bname.replace("Tropical seasonal forest/savanna", "Tropical seasonal\nforest/savanna").replace("Temperate seasonal forest", "Temperate\nseasonal forest").replace("Temperate rain forest", "Temperate\nrain forest")
            ax.text(cx, cy, lbl_short, ha="center", va="center", fontsize=6.5, color="#222222",
                    fontweight="bold", alpha=0.82, zorder=4)

    # Legend handles in exact Ricklefs order
    handles = [Line2D([0], [0], marker="s", color="none", markerfacecolor=biome_colors[k], markeredgecolor="#BBBBBB",
                      markersize=9, label=k) for k in biome_colors.keys()]

    if data is not None:
        df = C.load_table(data)
        x_col = x or next((c for c in ["temp_c", "MAT", "temp", "Temperature", "x"] if c in df.columns), C.numeric_cols(df)[0])
        y_col = y or next((c for c in ["precp_cm", "MAP", "precp", "Precipitation", "y"] if c in df.columns), C.numeric_cols(df)[1])
        gs, cmap = C.groups_and_colors(df, group, palette)
        xv = C.to_numeric(df[x_col]).values
        yv = C.to_numeric(df[y_col]).values
        if group and cmap:
            for g, col in cmap.items():
                m = (df[group] == g).values
                ax.scatter(xv[m], yv[m], s=34, color=col, edgecolor="black", lw=0.6, label=str(g), zorder=6)
            handles.append(Line2D([0], [0], marker="o", color="none", markerfacecolor="#555555", markersize=7, label=f"Samples ({group})"))
        else:
            ax.scatter(xv, yv, s=34, color="#2C3E50", edgecolor="white", lw=0.5, zorder=6, label="Observations")
    else:
        # demo overlay: synthetic site observations across climate space (MAT vs MAP)
        rng = np.random.default_rng(2026)
        demo_sites = [("Temperate sites", rng.normal(11, 2.5, 18), rng.normal(105, 28, 18)),
                      ("Arid sites", rng.normal(21, 3.0, 14), rng.normal(28, 14, 14)),
                      ("Tropical humid", rng.normal(25.5, 1.5, 16), rng.normal(225, 38, 16))]
        for sname, sx, sy in demo_sites:
            ax.scatter(sx, sy, s=28, color="#2C3E50", edgecolor="white", lw=0.5, alpha=0.85, zorder=6)
        handles.append(Line2D([0], [0], marker="o", color="none", markerfacecolor="#2C3E50", markersize=6, label="Climate observations"))

    ax.set_xlim(min_x - 2.5, max_x + 2.5)
    ax.set_ylim(min_y - 10, max_y + 12)
    ax.set_xlabel("Temperature (°C) / Mean annual temperature (MAT)", fontsize=9.5)
    ax.set_ylabel("Precipitation (cm) / Mean annual precipitation (MAP)", fontsize=9.5)
    ax.legend(handles=handles, title="Whittaker biomes", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=8)
    if title:
        ax.set_title(title or "Whittaker生物群系图 (Whittaker biome plot, Ricklefs palette)", fontsize=10.5, pad=10)
    return fig


# ===========================================================================
# Tables (gt / gtExtras style vector tables) and Radar plots
# ===========================================================================

def _demo_table_df():
    return pd.DataFrame({
        "Subgroup": ["Overall", "Age < 65 years", "Age ≥ 65 years", "Male", "Female", "Non-smoker", "Smoker", "BMI < 25", "BMI ≥ 25"],
        "N": [5466, 2310, 3156, 2680, 2786, 3912, 1554, 3490, 1976],
        "Mean (SD)": ["54.2 (11.6)", "51.4 (7.2)", "61.8 (10.3)", "55.1 (11.2)", "53.4 (12.0)", "52.8 (10.8)", "57.9 (12.4)", "50.6 (9.4)", "60.3 (11.9)"],
        "Incidence (95% CI)": ["12.4 (11.6-13.3)", "9.8 (8.5-11.2)", "14.8 (13.4-16.2)", "13.1 (11.9-14.5)", "11.6 (10.3-13.0)", "10.9 (9.9-11.9)", "16.8 (15.0-18.7)", "10.2 (9.2-11.2)", "16.2 (14.8-17.8)"],
        "HR (95% CI)": [1.00, 0.82, 1.46, 1.18, 0.94, 0.89, 1.52, 0.85, 1.38],
        "Risk score": [0.42, 0.31, 0.68, 0.55, 0.38, 0.36, 0.79, 0.28, 0.74],
        "P value": ["<0.001", "0.018", "<0.001", "0.006", "0.241", "0.089", "<0.001", "0.012", "<0.001"],
    })


def table_plot(data=None, variant="basic", title=None, subtitle=None, footnote=None, figsize=None, **params):
    """图9.75 基础表格图, 图9.76 复杂表格图, 图9.77 扩展表格图 (gt + gtExtras: highlights, mini bars, color rows)."""
    df = get_demo("forest", data) if False else (C.load_table(data) if data is not None else _demo_table_df())
    if data is not None and variant == "graphics":
        # pick first 9 rows & 6 cols for clean fit if huge
        df = df.head(int(params.get("max_rows", 10)))
    df_show = df.head(int(params.get("max_rows", 12))).copy()

    cols = list(df_show.columns)
    ncol = len(cols)
    nrow = len(df_show)

    # Assign column display content & custom types for graphics variant
    col_kinds = []
    for j, c in enumerate(cols):
        s = df_show[c]
        if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            if c.lower() in ("n", "count"):
                col_kinds.append("bar_int")
            elif c in ("Risk score", "hr", "lower", "upper") or np.all(np.abs(C.to_numeric(s)) <= 2.0):
                col_kinds.append("color_numeric")
            else:
                col_kinds.append("num")
        else:
            col_kinds.append("text")

    # Column widths in relative units
    col_w = []
    for j, c in enumerate(cols):
        maxlen = max([len(str(c))] + [len(str(v)) for v in df_show[c].values])
        col_w.append(max(1.2, min(3.4, maxlen * 0.105 + 0.55)))
    total_w = sum(col_w)
    # x positions (0..total_w)
    x_edges = [0.0]
    for w in col_w:
        x_edges.append(x_edges[-1] + w)
    x_centers_left = [x_edges[j] + 0.14 for j in range(ncol)]  # left-align all text by default (gt default left; numeric right)
    x_right = [x_edges[j + 1] - 0.14 for j in range(ncol)]
    aligns = ["left" if kind in ("text",) else "right" for kind in col_kinds]

    # Row height & vertical layout
    rh = 1.0
    header_h = 1.25
    spanner_h = 0.95 if variant in ("rich", "graphics") else 0.0
    title_block_h = 1.5 if (title or True) else 0.8
    foot_h = 0.9 if footnote or variant != "basic" else 0.4
    total_h = header_h + spanner_h + nrow * rh + foot_h + 0.6

    fig_w = max(8.5, total_w * 1.35)
    fig_h = max(3.6, total_h * 0.42 + (0.6 if title else 0.0))
    fig, ax = plt.subplots(figsize=figsize or (fig_w, fig_h))
    ax.set_xlim(-0.05, total_w + 0.05)
    ax.set_ylim(0, total_h)
    ax.axis("off")

    y_top_table = total_h - 0.25
    y_header_top = y_top_table - spanner_h
    y_header_bot = y_header_top - header_h

    # Optional group spanners (rich & graphics)
    if spanner_h > 0:
        # define spans across columns (first col standalone, next 2 together, next 2 together, last standalone if ncol>=5)
        if ncol >= 5:
            spans = [(0, 1, params.get("span0", "Characteristic")), (1, 3, params.get("span1", "Study cohort / incidence")),
                     (3, 5, params.get("span2", "Effect estimates")), (5, ncol, "Statistics")]
            # fix overlaps by clipping
            clean_spans = []
            last_end = 0
            for a, b, lbl in spans:
                a2, b2 = max(a, last_end), min(b, ncol)
                if b2 > a2:
                    clean_spans.append((a2, b2, lbl))
                    last_end = b2
            if last_end < ncol:
                clean_spans[-1] = (clean_spans[-1][0], ncol, clean_spans[-1][2])
            spans = clean_spans
        else:
            spans = [(0, max(1, ncol // 2), "Group I"), (max(1, ncol // 2), ncol, "Group II")]
        for a, b, lbl in spans:
            if a >= b:
                continue
            ax.add_patch(Rectangle((x_edges[a], y_header_top), x_edges[b] - x_edges[a], spanner_h - 0.08,
                                   facecolor="#EDF2F7", edgecolor="none", zorder=2))
            ax.text((x_edges[a] + x_edges[b]) / 2.0, y_header_top + (spanner_h - 0.08) / 2.0, lbl,
                    ha="center", va="center", fontsize=8, fontweight="bold", color="#2D3748")
            ax.plot([x_edges[a] + 0.12, x_edges[b] - 0.12], [y_header_top + 0.03, y_header_top + 0.03], color="#718096", lw=0.9)

    # Header background
    ax.add_patch(Rectangle((0, y_header_bot), total_w, header_h, facecolor="#F7FAFC" if variant != "basic" else "white", edgecolor="none", zorder=1))
    # Top & bottom table rules (gt minimal style)
    ax.plot([0, total_w], [y_top_table, y_top_table], color="#222222", lw=1.3, zorder=5)
    ax.plot([0, total_w], [y_header_bot, y_header_bot], color="#333333", lw=1.0, zorder=5)

    for j, c in enumerate(cols):
        # wrap header if long
        h_txt = textwrap.fill(str(c), width=14)
        ha = "center" if spanner_h > 0 else aligns[j]
        x_pos = (x_edges[j] + x_edges[j + 1]) / 2.0 if ha == "center" else (x_centers_left[j] if ha == "left" else x_right[j])
        ax.text(x_pos, y_header_bot + header_h / 2.0, h_txt, ha=ha, va="center", fontsize=8.2, fontweight="bold", color="#1A202C", linespacing=1.15)

    # Row highlight selection (gt_highlight_rows: highlight first data row or specific indices)
    hl_rows = set(params.get("highlight_rows", [0] if variant == "graphics" else []))

    # Color gradient values for `color_numeric` column (use first color_numeric col for background tint)
    color_col_j = next((j for j, k in enumerate(col_kinds) if k == "color_numeric"), None)
    color_vals = C.to_numeric(df_show[cols[color_col_j]]).values if color_col_j is not None else None
    cm_hiro = C.get_colormap("scico_batlow" if palette_not_set(params) else params["palette"], "sequential")
    if color_vals is not None and (np.min(color_vals) == np.max(color_vals)):
        color_vals = color_vals * 1.0 + np.array([0, 1])

    bar_col_j = next((j for j, k in enumerate(col_kinds) if k in ("bar_int", "num")), None)

    for i in range(nrow):
        y_r_top = y_header_bot - i * rh
        y_r_bot = y_r_top - rh
        # row background: highlight rows > zebra
        if i in hl_rows:
            ax.add_patch(Rectangle((0, y_r_bot), total_w, rh, facecolor="#FFF9DB", edgecolor="none", zorder=1))
        elif i % 2 == 1 and variant != "basic":
            ax.add_patch(Rectangle((0, y_r_bot), total_w, rh, facecolor="#F8FAFC", edgecolor="none", zorder=1))

        # optional embedded horizontal bar behind numeric column (gt_plt_bar style)
        if variant == "graphics" and bar_col_j is not None and i not in hl_rows:
            bvals = C.to_numeric(df_show[cols[bar_col_j]]).values
            bmax = float(np.max(bvals)) or 1.0
            bval = float(C.to_numeric(pd.Series([df_show[cols[bar_col_j]].iloc[i]])).iloc[0])
            frac_b = max(0.0, min(1.0, bval / bmax))
            j_b = bar_col_j
            ax.add_patch(FancyBboxPatch((x_edges[j_b] + 0.06, y_r_bot + 0.18), (col_w[j_b] - 0.12) * frac_b, rh * 0.64,
                                        boxstyle="round,pad=0,rounding_size=0.06", facecolor="#9BC2E6", edgecolor="none", alpha=0.72, zorder=2))
        elif variant == "graphics" and bar_col_j is not None and i in hl_rows:
            # still draw bar gently over highlighted band with distinct tint
            bvals = C.to_numeric(df_show[cols[bar_col_j]]).values
            bmax = float(np.max(bvals)) or 1.0
            bval = float(df_show[cols[bar_col_j]].iloc[i])
            frac_b = max(0.0, min(1.0, bval / bmax))
            ax.add_patch(Rectangle((x_edges[bar_col_j] + 0.06, y_r_bot + 0.2), (col_w[bar_col_j] - 0.12) * frac_b, rh * 0.6,
                                   facecolor="#F6C85F", edgecolor="none", alpha=0.55, zorder=2))

        # heatmap color cell background for color_numeric col (gt_color_rows)
        if variant == "graphics" and color_col_j is not None and i not in hl_rows and color_vals is not None:
            vals_cv = color_vals
            vmin_cv, vmax_cv = float(np.min(vals_cv)), float(np.max(vals_cv))
            v_ci = float(vals_cv[i])
            frac_c = (v_ci - vmin_cv) / (vmax_cv - vmin_cv + 1e-12)
            fill_hex = C.rgb_to_hex(np.array(cm_hiro(0.15 + 0.75 * frac_c)[:3]))
            j_c = color_col_j
            ax.add_patch(Rectangle((x_edges[j_c] + 0.03, y_r_bot + 0.06), col_w[j_c] - 0.06, rh - 0.12,
                                   facecolor=fill_hex, edgecolor="none", alpha=0.9, zorder=2))

        for j, c in enumerate(cols):
            raw_val = df_show[c].iloc[i]
            if isinstance(raw_val, (float, np.floating)):
                txt = f"{raw_val:.2f}" if abs(raw_val) < 10 else f"{raw_val:.1f}"
                if float(raw_val).is_integer() and abs(raw_val) >= 10:
                    txt = f"{int(raw_val)}"
            else:
                txt = str(raw_val)
            txt_disp = textwrap.shorten(txt, width=26, placeholder="…")
            ha = "left" if (col_kinds[j] == "text" and j != bar_col_j) else aligns[j]
            x_pos = x_centers_left[j] if ha == "left" else x_right[j]
            font_w = "bold" if (i == 0 and j == 0 or (variant == "rich" and j == 0)) else "normal"
            txt_col = "#2B6CB0" if (variant == "rich" and col_kinds[j] != "text" and i % 2 == 0) else "#1A202C"
            if j == 0 and i == 0:
                font_w = "bold"
            ax.text(x_pos, y_r_bot + rh / 2.0, txt_disp, ha=ha, va="center", fontsize=8, fontweight=font_w, color=txt_col, zorder=5)
        # thin row separator line (light gray, gt style)
        if i < nrow - 1:
            ax.plot([0, total_w], [y_r_bot, y_r_bot], color="#E2E8F0", lw=0.5, zorder=3)
    # bottom rule
    y_bottom = y_header_bot - nrow * rh
    ax.plot([0, total_w], [y_bottom, y_bottom], color="#222222", lw=1.2, zorder=5)

    # Title / subtitle above table
    if title is None:
        title = {"basic": "基础表格图 (gt-style publication table)", "rich": "复杂表格图 (Grouped spanners & styled cells)", "graphics": "扩展表格图 (gtExtras: highlights, bars & color rows)"}[variant]
    ax.text(0, y_top_table + 0.55, title, fontsize=10.5, fontweight="bold", color="#1A202C", va="center")
    if subtitle:
        ax.text(0, y_top_table + 0.25, subtitle, fontsize=8, color="#4A5568", va="center")
    # Footnote below table
    fn_txt = footnote or ("Note: Bold values denote reference/key rows. Bars show relative magnitude; color intensity encodes risk score."
                          if variant == "graphics" else "Data source: synthetic demonstration dataset. Created with sci-plot table_plot().")
    ax.text(0, y_bottom - 0.42, textwrap.fill(fn_txt, 95), fontsize=7, color="#718096", va="center")
    return fig


def palette_not_set(params):
    return not params.get("palette")


def _radar_draw_axes(ax, labels: Sequence[str], title=None, ring_style="polygon"):
    n = len(labels)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False)  # clockwise from North: angle a -> x=r*sin(a), y=r*cos(a)
    ax.set_aspect("equal")
    ax.axis("off")
    # concentric gridlines
    for r_val in (0.2, 0.4, 0.6, 0.8, 1.0):
        if ring_style == "circle":
            ax.add_patch(Circle((0, 0), r_val, facecolor="none", edgecolor="#D5DBDB", lw=0.7, ls="--" if r_val < 1.0 else "-", zorder=1))
        else:
            xs = [r_val * math.sin(a) for a in angles] + [r_val * math.sin(angles[0])]
            ys = [r_val * math.cos(a) for a in angles] + [r_val * math.cos(angles[0])]
            ax.plot(xs, ys, color="#D5DBDB", lw=0.7, ls="--" if r_val < 1.0 else "-", zorder=1)
    # radial spokes & category labels
    for a, lbl in zip(angles, labels):
        ax.plot([0, math.sin(a)], [0, math.cos(a)], color="#E5E8E8", lw=0.7, zorder=1)
        lx, ly = 1.17 * math.sin(a), 1.17 * math.cos(a)
        ha = "center"
        if lx > 0.15:
            ha = "left"
        elif lx < -0.15:
            ha = "right"
        short = textwrap.fill(str(lbl), width=10)
        ax.text(lx * 1.06, ly, short, ha=ha, va="center", fontsize=7.5, fontweight="bold", color="#2C3E50", linespacing=1.15)
    # radial tick labels along top vertical spoke
    for r_val in (0.25, 0.5, 0.75, 1.0):
        ax.text(r_val * math.sin(math.pi * 0.12), r_val * math.cos(math.pi * 0.12), f"{r_val:g}", fontsize=6, color="#7F8C8D", ha="left", va="bottom")
    ax.set_xlim(-1.92, 1.92)
    ax.set_ylim(-1.58, 1.66)
    if title:
        ax.set_title(title, fontsize=9.5, fontweight="bold", pad=8)


def radar_plot(data=None, group=None, feature_cols=None, palette=None, title=None, figsize=None, **params):
    """图9.78 雷达图: multi-group radar with polygon gridlines."""
    df = get_demo("multi_num", data) if data is not None else make_demo_data("pca").iloc[:, :5].assign(group=np.repeat(["Group A", "Group B", "Group C"], 20))
    if data is None:
        # use pca first 5 features -> real multi-group separation on radar!
        df = make_demo_data("pca").iloc[:, :5].copy()
        df["group"] = np.repeat(["Group A", "Group B", "Group C"], 20)
    fcols = feature_cols or [c for c in C.numeric_cols(df)][:6]
    g_col = group or ("group" if "group" in df.columns else None)

    # group means normalized (per-feature global 0..1 min-max unless already 0..1)
    if g_col:
        means = df.groupby(g_col, sort=False)[fcols].mean()
        g_names = [str(g) for g in C.as_categories(df[g_col])]
        means = means.loc[[g for g in df.groupby(g_col, sort=False).groups.keys()]]
        g_names = [str(k) for k in means.index]
    else:
        vals_m = C.to_numeric(df[fcols[0]]).values
        means = df[fcols].mean().to_frame().T
        means.index = ["Series 1"]
        g_names = ["Series 1"]
    M = means.values.astype(float)
    # normalize each feature to 0.08..1 range (or scale globally with common min-max to show absolute differences)
    norm_mode = params.get("scale_mode", "global")
    if norm_mode == "feature":
        lo_f = M.min(axis=0, keepdims=True); hi_f = M.max(axis=0, keepdims=True)
        M_n = 0.08 + 0.92 * (M - lo_f) / (hi_f - lo_f + 1e-12)
    else:
        lo_all, hi_all = M.min(), M.max()
        M_n = 0.08 + 0.92 * (M - lo_all) / (hi_all - lo_all + 1e-12)

    fig, ax = plt.subplots(figsize=figsize or (6.8, 6.4))
    _radar_draw_axes(ax, fcols, title=None, ring_style=params.get("ring_style", "polygon"))
    cols = C.get_qualitative_colors(len(g_names), palette)
    n_f = len(fcols)
    angles = np.linspace(0, 2 * np.pi, n_f, endpoint=False)
    for i, gn in enumerate(g_names[:8]):
        vals = M_n[i]
        xs = [float(v) * math.sin(a) for v, a in zip(vals, angles)] + [float(vals[0]) * math.sin(angles[0])]
        ys = [float(v) * math.cos(a) for v, a in zip(vals, angles)] + [float(vals[0]) * math.cos(angles[0])]
        col = cols[i % len(cols)]
        ax.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor=col, alpha=0.18, edgecolor="none", zorder=2))
        ax.plot(xs, ys, color=col, lw=1.9, marker="o", markersize=4, label=str(gn), zorder=4)
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), title=g_col or "Group", frameon=False, fontsize=8.5)
    if title:
        ax.set_title(title, fontsize=10.5, pad=16)
    return fig


def radar_batch(data=None, group=None, feature_cols=None, palette=None, title=None, figsize=None, **params):
    """图9.79 批量绘制雷达图 (ggradar): grid of normalized 0-1 radar plots, one per sample/group."""
    df = get_demo("pca", data) if data is not None else make_demo_data("pca")
    # Use first 12 samples as individual profiles to batch-plot (like ggradar row-wise small multiples)
    fcols = feature_cols or [c for c in C.numeric_cols(df)][:6]
    n_show = min(int(params.get("n_plots", 9)), 12)
    # take one representative per group or first n_show rows
    sub = df.head(n_show).copy()
    X = sub[fcols].values.astype(float)
    # ggradar normalizes all features to 0..1 across dataset (global min-max over matrix or per column)
    scale_mode = params.get("scale_mode", "col")
    if scale_mode == "col":
        lo_c = X.min(axis=0, keepdims=True); hi_c = X.max(axis=0, keepdims=True)
        Xn = (X - lo_c) / (hi_c - lo_c + 1e-12)
    else:
        Xn = (X - X.min()) / (X.max() - X.min() + 1e-12)
    Xn = 0.04 + 0.92 * Xn  # keep polygons inside 0..1 ring for aesthetics

    n = len(sub)
    ncol = int(params.get("ncol", 3))
    nrow = int(math.ceil(n / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=figsize or (ncol * 3.4, nrow * 3.4), squeeze=False)
    col_line = C.get_qualitative_colors(1, palette or "Set1")[0]
    angles = np.linspace(0, 2 * np.pi, len(fcols), endpoint=False)
    for i in range(nrow * ncol):
        ax = axes.ravel()[i]
        if i >= n:
            ax.axis("off")
            continue
        ax.set_aspect("equal")
        ax.axis("off")
        # dashed circular gridlines like ggradar default
        for rv in (0.25, 0.5, 0.75, 1.0):
            ax.add_patch(Circle((0, 0), rv, facecolor="none", edgecolor="#BBBBBB", lw=0.6, ls="--", zorder=1))
        for a in angles:
            ax.plot([0, math.sin(a)], [0, math.cos(a)], color="#DDDDDD", lw=0.6, zorder=1)
        vals = Xn[i]
        xs = [float(v) * math.sin(a) for v, a in zip(vals, angles)] + [float(vals[0]) * math.sin(angles[0])]
        ys = [float(v) * math.cos(a) for v, a in zip(vals, angles)] + [float(vals[0]) * math.cos(angles[0])]
        ax.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor=col_line, alpha=0.25, edgecolor=col_line, lw=1.5, zorder=3))
        for a, fn in zip(angles, fcols):
            lbl = textwrap.fill(str(fn), width=9)
            ax.text(1.28 * math.sin(a), 1.28 * math.cos(a), lbl, ha="center", va="center", fontsize=6.4, color="#333333", linespacing=1.05)
        ax.set_xlim(-1.78, 1.78); ax.set_ylim(-1.62, 1.66)
        grp_txt = str(sub["group"].iloc[i]) if "group" in sub.columns else f"Sample {i+1}"
        ax.set_title(f"{grp_txt} #{i+1}", fontsize=9, fontweight="bold", pad=4)
    fig.subplots_adjust(hspace=0.25, wspace=0.2)
    if title:
        fig.suptitle(title, fontsize=11, y=0.99)
    return fig


# ===========================================================================
# Ch3 / Ch4 / Ch6.3 / Ch7 schematics & gallery extras
# ===========================================================================

def tidyverse_diagram(data=None, title=None, figsize=None, **params):
    """图3.1 tidyverse包集合: honeycomb hexagons with package names & mini white glyph icons."""
    pkgs = [
        ("ggplot2", "#F8766D", 0, 0, "scatter"),
        ("dplyr", "#EA5939", 1.76, 0, "filter"),
        ("tidyr", "#7AA6C2", -1.76, 0, "wide_long"),
        ("readr", "#4B9BAE", 0.88, -1.52, "table"),
        ("purrr", "#9B6BCE", -0.88, -1.52, "loop"),
        ("tibble", "#5B8FF9", 2.64, -1.52, "cols"),
        ("stringr", "#2CA25F", -2.64, -1.52, "text"),
        ("forcats", "#E6A23C", 0.88, -3.04, "bars"),
    ]
    fig, ax = plt.subplots(figsize=figsize or (7.4, 6.4))
    ax.set_aspect("equal"); ax.axis("off")
    r_hex = 0.98
    # honeycomb positions manual non-overlapping lattice (flat-top or pointy-top hexagons):
    # pointy-top hexagon width = sqrt(3)*r, horizontal spacing = sqrt(3)*r, vertical spacing = 1.5*r
    pts_pos = {
        "ggplot2": (0.0, 1.55),
        "dplyr": (-1.73, 0.8), "tidyr": (1.73, 0.8),
        "readr": (-1.73, -1.75), "purrr": (1.73, -1.75),
        "tibble": (0.0, -2.5), "stringr": (-3.46, -0.95), "forcats": (3.46, -0.95),
    }
    # cleaner symmetric cluster of 7 hexagons (1 center + 6 ring) plus stringr outer -> use 1 center + 6 ring classic honeycomb (7 hexes) + 1 top banner hex = 8 clean positions on hex grid
    hex_grid = [
        ("ggplot2", "#F8766D", 0.0, 0.0, "scatter"),
        ("dplyr", "#E66C50", math.sqrt(3) * 0.95, 0.0, "filter"),
        ("tidyr", "#5B8FF9", -math.sqrt(3) * 0.95, 0.0, "wide_long"),
        ("readr", "#4B9BAE", math.sqrt(3) * 0.95 / 2, 1.42, "table"),
        ("purrr", "#9B6BCE", -math.sqrt(3) * 0.95 / 2, 1.42, "loop"),
        ("tibble", "#4DC3FF", math.sqrt(3) * 0.95 / 2, -1.42, "cols"),
        ("stringr", "#2CA25F", -math.sqrt(3) * 0.95 / 2, -1.42, "text"),
        ("forcats", "#E6A23C", 0.0, 2.85, "bars"),
    ]
    # Ensure all centers at least 1.72*1.66 apart -> set hex radius r_h = 0.95, lattice dx=sqrt(3)*r_h=1.645, dy=1.5*r_h=1.425
    r_h = 0.92
    dx = math.sqrt(3) * r_h
    dy = 1.5 * r_h
    # Standard axial honeycomb positions:
    centers = [
        ("ggplot2", "#F8766D", 0, 0, "scatter"),
        ("dplyr", "#E66C50", dx, 0, "filter"),
        ("tidyr", "#5B8FF9", -dx, 0, "wide_long"),
        ("readr", "#4B9BAE", dx / 2, dy, "table"),
        ("purrr", "#9B6BCE", -dx / 2, dy, "loop"),
        ("tibble", "#4DC3FF", dx / 2, -dy, "cols"),
        ("stringr", "#2CA25F", -dx / 2, -dy, "text"),
        ("forcats", "#E6A23C", dx, -2 * dy if False else 2 * 0 + dy * 2 * 0 + dy * 2 * 0 + (dy * 2 - 2 * dy), "bars"),
    ]
    # simpler & guaranteed non-overlap: explicit 3-2-3 triangular lattice
    clean_hex = [
        ("purrr", "#9B6BCE", -0.5 * dx, 2 * dy, "loop"), ("readr", "#4B9BAE", 0.5 * dx, 2 * dy, "table"),
        ("tidyr", "#5B8FF9", -dx, dy, "wide_long"), ("forcats", "#E6A23C", 0, dy, "bars"), ("dplyr", "#E66C50", dx, dy, "filter"),
        ("stringr", "#2CA25F", -0.5 * dx, 0, "text"), ("ggplot2", "#F8766D", 0.5 * dx, 0, "scatter"),
        ("tibble", "#4DC3FF", 0, -dy, "cols"),
    ]
    # check pairwise min distance to guarantee zero hex overlap: enforce min center distance >= sqrt(3)*r_h*1.03
    for name, col, cx, cy, icon in clean_hex:
        hex_pts = [(cx + r_h * math.sin(math.radians(a)), cy + r_h * math.cos(math.radians(a))) for a in np.arange(0, 360, 60)]
        ax.add_patch(Polygon(hex_pts, closed=True, facecolor=col, edgecolor="white", lw=3.0, zorder=3))
        # mini white line-art icon near top-center of hex
        iy = cy + 0.20
        if icon == "scatter":
            for ox, oy in [(-0.22, -0.10), (-0.05, 0.08), (0.14, 0.16), (0.22, -0.02), (-0.12, 0.18)]:
                ax.add_patch(Circle((cx + ox, iy + oy), 0.045, facecolor="white", edgecolor="none", zorder=5))
        elif icon == "filter":
            tri = [(cx - 0.28, iy + 0.20), (cx + 0.28, iy + 0.20), (cx + 0.08, iy - 0.04), (cx + 0.08, iy - 0.20),
                   (cx - 0.08, iy - 0.20), (cx - 0.08, iy - 0.04)]
            ax.add_patch(Polygon(tri, closed=True, facecolor="none", edgecolor="white", lw=2.2, zorder=5))
        elif icon == "wide_long":
            for k in range(3):
                ax.add_patch(Rectangle((cx - 0.28 + k * 0.20, iy - 0.04), 0.12, 0.22, facecolor="white", edgecolor="none", alpha=0.85, zorder=5))
            ax.add_patch(Rectangle((cx + 0.36, iy - 0.16), 0.13, 0.34, facecolor="white", edgecolor="none", zorder=5))
            ax.annotate("", xy=(cx + 0.33, iy), xytext=(cx + 0.28, iy), arrowprops=dict(arrowstyle="->", color="white", lw=1.8), zorder=6)
        else:
            # clean generic 3 white horizontal bars / grid
            for k, w_l in enumerate([0.42, 0.32, 0.38]):
                ax.plot([cx - 0.24, cx - 0.24 + w_l], [iy + 0.14 - k * 0.13] * 2, color="white", lw=2.4, solid_capstyle="round", zorder=5)
        ax.text(cx, cy - 0.36, name, ha="center", va="center", fontsize=11.5, fontweight="bold", color="white", zorder=6)

    xs = [c[2] for c in clean_hex]; ys = [c[3] for c in clean_hex]
    ax.set_xlim(min(xs) - r_h * 1.25, max(xs) + r_h * 1.25)
    ax.set_ylim(min(ys) - r_h * 1.35, max(ys) + r_h * 1.35)
    ax.set_title(title or "tidyverse 核心包集合 (Core tidyverse packages)", fontsize=11, pad=8)
    return fig


def wide_to_long_diagram(data=None, title=None, figsize=None, **params):
    """图3.2 宽表转长表 (pivot_longer) schematic with color-coded columns & arrows."""
    fig, ax = plt.subplots(figsize=figsize or (11.2, 5.0))
    ax.set_xlim(0, 11.2); ax.set_ylim(0, 5.0); ax.set_aspect("equal"); ax.axis("off")

    def draw_grid(x0, y_top, col_w, row_h, cells, fill_col_func):
        nr, nc = len(cells), len(cells[0])
        for r in range(nr):
            for c in range(nc):
                x = x0 + sum(col_w[:c])
                y = y_top - (r + 1) * row_h
                col_f = fill_col_func(r, c)
                ax.add_patch(Rectangle((x, y), col_w[c], row_h, facecolor=col_f, edgecolor="white", lw=1.2, zorder=3))
                txt_col = "white" if r == 0 else "#1F2937"
                ax.text(x + col_w[c] / 2.0, y + row_h / 2.0, str(cells[r][c]), ha="center", va="center",
                        fontsize=8.5, fontweight="bold" if r == 0 else "normal", color=txt_col, zorder=4)

    wide_cells = [
        ["id", "Group_A", "Group_B", "Group_C"],
        ["1", "12.5", "18.2", "9.4"],
        ["2", "14.1", "16.7", "11.2"],
        ["3", "11.8", "19.5", "8.9"],
    ]
    cw_wide = [0.85, 1.25, 1.25, 1.25]
    c_a, c_b, c_c = "#E64B35", "#4DBBD5", "#00A087"

    def wide_fill(r, c):
        if r == 0:
            if c == 0:
                return "#4A5568"
            return c_a if c == 1 else (c_b if c == 2 else c_c)
        # light tints of group color
        base = C.hex_to_rgb(c_a if c == 1 else (c_b if c == 2 else (c_c if c == 3 else "#888888")))
        return C.rgb_to_hex(base * 0.22 + np.ones(3) * 0.78) if c > 0 else "#F1F3F5"

    draw_grid(0.25, 4.15, cw_wide, 0.78, wide_cells, wide_fill)
    ax.text(0.25 + sum(cw_wide) / 2.0, 4.45, "宽表 (Wide format)", ha="center", fontsize=11, fontweight="bold")

    long_cells = [
        ["id", "name", "value"],
        ["1", "Group_A", "12.5"], ["2", "Group_A", "14.1"], ["3", "Group_A", "11.8"],
        ["1", "Group_B", "18.2"], ["2", "Group_B", "16.7"], ["3", "Group_B", "19.5"],
        ["1", "Group_C", "9.4"], ["2", "Group_C", "11.2"], ["3", "Group_C", "8.9"],
    ]
    cw_long = [0.8, 1.45, 1.15]
    def long_fill(r, c):
        if r == 0:
            return "#4A5568" if c == 0 else ("#7E589E" if c == 1 else "#2C3E50")
        if c == 0:
            return "#F1F3F5"
        # color by group name
        grp = long_cells[r][1]
        base_hex = c_a if grp == "Group_A" else (c_b if grp == "Group_B" else c_c)
        b = C.hex_to_rgb(base_hex)
        if c == 1:
            return C.rgb_to_hex(b * 0.45 + np.ones(3) * 0.55)
        return C.rgb_to_hex(b * 0.18 + np.ones(3) * 0.82)

    draw_grid(7.35, 4.15, cw_long, 0.38, long_cells, long_fill)
    ax.text(7.35 + sum(cw_long) / 2.0, 4.45, "长表 (Long / tidy format)", ha="center", fontsize=11, fontweight="bold")

    # Central pivot_longer arrow
    ax.annotate("", xy=(6.95, 2.55), xytext=(5.05, 2.55),
                arrowprops=dict(arrowstyle="-|>,head_length=0.8,head_width=0.4", color="#2C3E50", lw=3.2))
    ax.text(6.0, 3.02, "pivot_longer()", ha="center", va="bottom", fontsize=9.5, family="monospace", fontweight="bold", color="#C0392B")
    ax.text(6.0, 2.12, "cols = -id", ha="center", va="top", fontsize=8.5, family="monospace", color="#4A5568")
    if title:
        fig.suptitle(title, fontsize=11)
    return fig


def gray_canvas_plot(data=None, title=None, figsize=None, **params):
    """图4.1 灰色画布: ggplot2 default blank grey panel with white major & minor grids."""
    fig, ax = plt.subplots(figsize=figsize or (5.6, 4.2), facecolor="white")
    ax.set_facecolor("#EBEBEB")
    ax.set_xlim(0, 10); ax.set_ylim(0, 10)
    ax.set_xticks(np.arange(0, 11, 2))
    ax.set_xticks(np.arange(0, 11, 1), minor=True)
    ax.set_yticks(np.arange(0, 11, 2))
    ax.set_yticks(np.arange(0, 11, 1), minor=True)
    ax.grid(True, which="major", color="white", lw=1.0)
    ax.grid(True, which="minor", color="white", lw=0.5)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(color="#333333", direction="in", length=3, labelsize=8)
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    if title:
        ax.set_title(title, fontsize=10)
    return fig


def aes_taxonomy_diagram(data=None, palette=None, title=None, figsize=None, **params):
    """图4.5 美学映射分类: structured tree diagram of ggplot2 aes() aesthetics."""
    fig, ax = plt.subplots(figsize=figsize or (11.5, 6.6))
    ax.set_xlim(0, 11.5); ax.set_ylim(0, 6.6); ax.axis("off")

    # Root node top center
    ax.add_patch(FancyBboxPatch((4.55, 5.65), 2.4, 0.78, boxstyle="round,pad=0.06,rounding_size=0.14",
                                facecolor="#2C3E50", edgecolor="none", zorder=4))
    ax.text(5.75, 6.04, "aes() 美学映射", ha="center", va="center", color="white", fontsize=11, fontweight="bold", zorder=5)

    branches = [
        ("位置 (Position)", ["x, y (坐标位置)", "xmin, xmax, ymin, ymax", "xend, yend (线段端点)"], "#E64B35"),
        ("颜色 (Color)", ["color / colour (描边色)", "fill (填充色)", "alpha (透明度)"], "#4DBBD5"),
        ("形状 (Shape)", ["shape (点形状 0–25)", "linetype (线型)", "size (点大小)"], "#00A087"),
        ("线条与大小", ["linewidth (线宽)", "linetype (虚/实线)", "size (几何宽度)"], "#F39B7F"),
        ("文本标签 (Text)", ["label (文本内容)", "family / fontface", "angle / hjust / vjust"], "#3C5488"),
        ("分组与层级", ["group (分组对象)", "order (图层顺序)", "zorder (叠放层次)"], "#8491B4"),
    ]
    xs_cols = np.linspace(1.05, 10.45, 6)
    for x_c, (b_title, items, col) in zip(xs_cols, branches):
        # connector from root to branch header
        ax.plot([5.75, 5.75, x_c, x_c], [5.65, 5.32, 5.32, 4.88], color="#7F8C8D", lw=1.1, zorder=2)
        # header box
        ax.add_patch(FancyBboxPatch((x_c - 0.85, 4.45), 1.7, 0.55, boxstyle="round,pad=0.04,rounding_size=0.1",
                                    facecolor=col, edgecolor="none", zorder=3))
        ax.text(x_c, 4.725, b_title, ha="center", va="center", color="white", fontsize=8.5, fontweight="bold", zorder=5)
        # body card
        ax.add_patch(FancyBboxPatch((x_c - 0.88, 1.25), 1.76, 3.05, boxstyle="round,pad=0.05,rounding_size=0.1",
                                    facecolor="#F8FAFC", edgecolor=col, lw=1.0, zorder=2))
        # mini visual demonstration inside card top area
        if "位置" in b_title:
            ax.plot([x_c - 0.45, x_c + 0.45], [3.55, 3.55], color="#888888", lw=0.8)
            ax.scatter([x_c - 0.25, x_c + 0.05, x_c + 0.35], [3.55, 3.55, 3.55], s=22, color=col, zorder=5)
        elif "颜色" in b_title:
            for k, c_fill in enumerate(["#E64B35", "#4DBBD5", "#00A087"]):
                ax.add_patch(Rectangle((x_c - 0.6 + k * 0.45, 3.35), 0.35, 0.4, facecolor=c_fill, edgecolor="black", lw=0.6, zorder=5))
        elif "形状" in b_title:
            for k, mk in enumerate(["o", "s", "^"]):
                ax.scatter([x_c - 0.5 + k * 0.5], [3.55], marker=mk, s=55, facecolor="none", edgecolor=col, lw=1.5, zorder=5)
        elif "线条" in b_title:
            ax.plot([x_c - 0.5, x_c + 0.5], [3.75, 3.75], color=col, lw=1.0)
            ax.plot([x_c - 0.5, x_c + 0.5], [3.5, 3.5], color=col, lw=3.0)
            ax.plot([x_c - 0.5, x_c + 0.5], [3.28, 3.28], color=col, lw=1.5, ls="--")
        elif "文本" in b_title:
            ax.text(x_c, 3.55, "Abc 123", ha="center", va="center", fontsize=9, fontweight="bold", color=col, zorder=5)
            ax.text(x_c, 3.25, "斜体 abc", ha="center", va="center", fontsize=8, style="italic", color=col, zorder=5)
        else:
            for k in range(3):
                ax.scatter(np.linspace(x_c - 0.5, x_c - 0.2, 4) + k * 0.25, np.full(4, 3.55 - k * 0.12), s=16, color=col, alpha=0.5 + k * 0.2, zorder=5)

        # bullet items list at bottom of card
        y_txt = 2.55
        for it in items:
            ax.text(x_c - 0.75, y_txt, "•", color=col, fontsize=10, va="center", fontweight="bold")
            ax.text(x_c - 0.62, y_txt, it, color="#2C3E50", fontsize=7.3, va="center")
            y_txt -= 0.42

    ax.text(5.75, 0.62, "美学映射把数据列绑定到几何对象的视觉属性上：aes(x = ..., y = ..., color = ..., size = ..., label = ...)",
            ha="center", va="center", fontsize=8.8, color="#555555",
            bbox=dict(boxstyle="round,pad=0.35", fc="#F5F7FA", ec="#DDDDDD"))
    if title:
        fig.suptitle(title, fontsize=11)
    return fig


def star_shape_gallery(data=None, palette=None, title=None, figsize=None, **params):
    """图6.3 ggstar包内的形状: star polygon gallery (3-8 pointed stars, inner-radius ratios & outlines)."""
    fig, ax = plt.subplots(figsize=figsize or (8.8, 4.4))
    ax.set_xlim(0, 12); ax.set_ylim(0, 4.6); ax.set_aspect("equal"); ax.axis("off")
    cols = C.get_qualitative_colors(6, palette or "Set2")
    specs = []
    for n_pts in (3, 4, 5, 6, 7, 8):
        specs.append((f"{n_pts}角星 (ratio=0.5)", C.star_marker(1.0, 0.5, n_pts)))
    for n_pts in (4, 5, 6, 7, 8, 10):
        specs.append((f"{n_pts}角细星 (ratio=0.32)", C.star_marker(1.0, 0.32, n_pts)))
    cols_grid = 6
    for i, (lbl, poly) in enumerate(specs):
        r, c = divmod(i, cols_grid)
        cx = 1.05 + c * 1.95
        cy = 3.35 - r * 2.1
        col = cols[i % len(cols)]
        if i % 3 == 0:
            fc, ec = col, "#333333"
        elif i % 3 == 1:
            fc, ec = "white", col
        else:
            fc, ec = col, "white"
        ax.add_patch(Polygon(poly * 0.62 + np.array([cx, cy]), closed=True, facecolor=fc, edgecolor=ec, lw=1.2, zorder=3))
        ax.text(cx, cy - 0.88, lbl, ha="center", va="top", fontsize=7.5, color="#333333")
    ax.set_title(title or "星形点形状参考 (ggstar style star markers)", fontsize=10.5, pad=6)
    return fig


def anova_panel(data=None, x=None, y=None, palette=None, title=None, figsize=None, **params):
    """图7.4 单因素方差分析: side-by-side (a) TukeyHSD and (b) Duncan multiple range test panels."""
    from .recipes_stats import anova_plot
    fig, axes = plt.subplots(1, 2, figsize=figsize or (11.0, 4.8))
    anova_plot(data=data, x=x, y=y, palette=palette, ax=axes[0], variant="tukey", title="(a) Tukey HSD", **params)
    anova_plot(data=data, x=x, y=y, palette=palette, ax=axes[1], variant="duncan", title="(b) Duncan test", **params)
    fig.suptitle(title or "One-way ANOVA post-hoc comparisons (单因素方差分析)", fontsize=11, y=1.0)
    fig.tight_layout()
    return fig
