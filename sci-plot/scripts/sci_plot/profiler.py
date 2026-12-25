# -*- coding: utf-8 -*-
"""Data profiler & smart plotting recommender (Requirement 2).

Given an arbitrary table (CSV/TSV/Excel/JSON/DataFrame/dict):
  1. Profiles every column (dtype, cardinality, missingness, range, skewness, name semantics).
  2. Detects structural data patterns (volcano, GWAS Manhattan, forest/HR, survival KM, network edges,
     Sankey flows, set membership, hierarchical, ternary composition, grouped distribution, paired,
     time series, wide multi-measurement matrix, categorical contingency, continuous XY, etc.).
  3. Suggests ranked plot types with concrete column mappings, human-readable reasons, book figure
     references (图X.Y), color palette recommendations (hex + rationale + colorblind info), and notes.
  4. `suggest_and_plot()` actually renders the top-K suggested plots (PDF editable text + PNG 300dpi)
     and writes a Markdown + JSON report. Any failing candidate is automatically replaced by a fallback.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from collections import Counter

import numpy as np
import pandas as pd

from . import common as C
from . import book_map, palettes as P, plotter

C.apply_style()


# ---------------------------------------------------------------------------
# Column semantics & profiling
# ---------------------------------------------------------------------------

_P_NAME_RE = re.compile(r"^(p|pval|p_val|pvalue|p_value|padj|p_adj|fdr|qvalue|q_value|q_val|p\.adj|p\.val|p值|显著性)$", re.I)
_FC_NAME_RE = re.compile(r"(log2fc|log2_fc|logfc|log2foldchange|log2_fold_change|lfc|fold_change|^fc$|倍数变化|对数倍数)", re.I)
_TIME_NAME_RE = re.compile(r"(^time$|^date$|day|month|year|hour|week|月数|随访|生存时间|时间|日期|天数|月份|年份|os_time|^os$|pfs|dfs|follow)", re.I)
_HR_NAME_RE = re.compile(r"(^hr$|^or$|hazard|odds_ratio|^rr$|^estimate$|^beta$|^effect$|^coef)", re.I)


def _find_col(cols: Sequence[str], names: Sequence[str]) -> Optional[str]:
    """Find column by candidate names: exact match first; substring match ONLY for keywords >=4 chars."""
    low_map = {str(c).lower(): c for c in cols}
    for nm in names:
        if nm.lower() in low_map:
            return low_map[nm.lower()]
    for nm in names:
        has_cjk = any('\u4e00' <= ch <= '\u9fff' for ch in nm)
        allow_sub = len(nm) >= 4 or (has_cjk and len(nm) >= 2)
        if allow_sub:
            for c in cols:
                if nm.lower() in str(c).lower():
                    return c
    return None


def _is_p_series(s: pd.Series) -> bool:
    if not pd.api.types.is_numeric_dtype(s):
        return False
    v = C.to_numeric(s).dropna().values
    if len(v) < 5:
        return False
    return bool(np.all((v >= 0) & (v <= 1.0))) and float(np.max(v)) > 0.05 and s.nunique() > 8


def profile_data(data, sample_rows: int = 10000) -> Dict[str, Any]:
    """Profile a tabular dataset and return structured column roles, summary stats and detected patterns."""
    df = C.load_table(data)
    if len(df) > sample_rows:
        df_s = df.sample(sample_rows, random_state=42)
    else:
        df_s = df.copy()
    n_rows, n_cols = df.shape
    cols = list(df.columns)

    col_profiles: List[Dict[str, Any]] = []
    numeric_cols: List[str] = []
    discrete_cols: List[str] = []   # low-cardinality grouping/categorical columns (2..30 levels)
    string_label_cols: List[str] = []  # high-cardinality identifier/label strings
    time_cols: List[str] = []
    binary_cols: List[str] = []
    p_cols: List[str] = []
    fc_cols: List[str] = []
    nonneg_numeric_cols: List[str] = []

    for c in cols:
        s = df[c]
        cname = str(c)
        c_low = cname.lower()
        miss = int(s.isna().sum())
        n_unique = int(s.nunique(dropna=True))
        cinfo: Dict[str, Any] = {
            "name": c,
            "dtype": str(s.dtype),
            "n_missing": miss,
            "missing_frac": round(miss / max(n_rows, 1), 4),
            "n_unique": n_unique,
        }

        # datetime detection
        is_dt = pd.api.types.is_datetime64_any_dtype(s)
        if not is_dt and s.dtype == object and _TIME_NAME_RE.search(cname):
            try:
                parsed = pd.to_datetime(s.dropna().iloc[:50], errors="coerce")
                if parsed.notna().mean() > 0.85:
                    is_dt = True
            except Exception:
                pass

        if is_dt:
            cinfo["role"] = "datetime"
            time_cols.append(c)
            discrete_cols.append(c) if n_unique <= 12 else None
        elif pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
            v = C.to_numeric(s).dropna().values.astype(float)
            numeric_cols.append(c)
            if len(v) > 0:
                vmin, vmax = float(np.min(v)), float(np.max(v))
                vmean, vstd = float(np.mean(v)), float(np.std(v))
                cinfo.update({
                    "min": round(vmin, 5), "max": round(vmax, 5),
                    "median": round(float(np.median(v)), 5),
                    "mean": round(vmean, 5),
                    "std": round(vstd, 5),
                    "skew": round(float(pd.Series(v).skew()), 3) if len(v) > 2 else 0.0,
                    "is_nonneg": bool(vmin >= 0),
                })
                if vmin >= 0:
                    nonneg_numeric_cols.append(c)
                uniq_v = set(np.round(v, 8).tolist())
                is_bin = uniq_v.issubset({0.0, 1.0}) or (len(uniq_v) == 2 and 0.0 in uniq_v)
                if is_bin:
                    cinfo["role"] = "binary"
                    binary_cols.append(c)
                    if n_unique <= 12:
                        discrete_cols.append(c)
                else:
                    if (_TIME_NAME_RE.search(cname) and vmin >= 0 and n_unique > 10):
                        cinfo["role"] = "time_numeric"
                        time_cols.append(c)
                    elif _is_p_series(s) or (_P_NAME_RE.match(c_low) and np.all((v >= 0) & (v <= 1))):
                        cinfo["role"] = "pvalue"
                        p_cols.append(c)
                    elif _FC_NAME_RE.search(cname):
                        cinfo["role"] = "fold_change"
                        fc_cols.append(c)
                    elif n_unique <= 6 and n_rows >= 20:
                        cinfo["role"] = "categorical_numeric"
                        discrete_cols.append(c)
                    else:
                        cinfo["role"] = "numeric_continuous"
            else:
                cinfo["role"] = "numeric_empty"
        else:
            vals = s.dropna()
            # check numeric strings like "12.3" or "1e-4"
            if len(vals) > 0:
                num_conv = pd.to_numeric(vals.astype(str).str.replace(",", ""), errors="coerce")
                if num_conv.notna().mean() > 0.95:
                    # numeric stored as string
                    numeric_cols.append(c)
                    v = num_conv.values
                    cinfo.update({"min": round(float(np.min(v)), 5), "max": round(float(np.max(v)), 5),
                                  "mean": round(float(np.mean(v)), 5), "std": round(float(np.std(v)), 5)})
                    uniq_v = set(np.round(v, 8).tolist())
                    if uniq_v.issubset({0.0, 1.0}):
                        cinfo["role"] = "binary"
                        binary_cols.append(c)
                        discrete_cols.append(c)
                    elif _P_NAME_RE.match(c_low) and np.all((v >= 0) & (v <= 1)):
                        cinfo["role"] = "pvalue"
                        p_cols.append(c)
                    elif _FC_NAME_RE.search(cname):
                        cinfo["role"] = "fold_change"
                        fc_cols.append(c)
                    else:
                        cinfo["role"] = "numeric_string"
                else:
                    cinfo["role"] = "categorical" if n_unique <= max(20, int(n_rows * 0.2)) else "label"
                    if cinfo["role"] == "categorical" and n_unique >= 2 and n_unique <= 40:
                        discrete_cols.append(c)
                    else:
                        string_label_cols.append(c)
            else:
                cinfo["role"] = "empty"
        col_profiles.append(cinfo)

    # label column candidates (for scatter annotation, forest labels)
    label_candidates = []
    for c in cols:
        c_low = str(c).lower()
        if any(k in c_low for k in ("gene", "symbol", "label", "term", "name", "snp", "rsid", "variable", "pathway", "protein", "feature", "name", "名称", "基因", "通路")):
            if c not in numeric_cols or c in string_label_cols:
                label_candidates.append(c)
    if not label_candidates:
        label_candidates = list(string_label_cols)
    if not label_candidates:
        # any non-binary low-cardinality string or first object col
        obj_cands = [c for c in cols if c not in binary_cols and not pd.api.types.is_numeric_dtype(df[c])]
        label_candidates = obj_cands[:1]

    # grouping columns: discrete columns with 2..16 levels (excluding ID-like)
    group_candidates = []
    for c in discrete_cols:
        nu = int(df[c].nunique(dropna=True))
        if 2 <= nu <= 20:
            group_candidates.append(c)
    # prefer non-binary object group columns first, then numeric low-card groups
    group_candidates.sort(key=lambda c: (0 if c in string_label_cols or df[c].dtype == object else 1,
                                         0 if 2 <= df[c].nunique() <= 10 else 1))

    # contiguous time order column: numeric monotonic or datetime or named time
    time_sort_col = time_cols[0] if time_cols else None

    # Detect structural patterns
    patterns: List[Dict[str, str]] = []

    # 1. volcano differential table
    fc_col = fc_cols[0] if fc_cols else next((c for c in numeric_cols if _FC_NAME_RE.search(str(c))), None)
    p_col = p_cols[0] if p_cols else None
    has_volcano = (fc_col is not None and p_col is not None)
    if has_volcano:
        patterns.append({"type": "volcano", "desc": f"差异分析结果表（倍数变化列 '{fc_col}' + 显著性 P/FDR 列 '{p_col}'）"})

    # 2. GWAS Manhattan table
    chr_col = _find_col(cols, ["chr", "chrom", "chromosome", "chr_id"])
    pos_col = _find_col(cols, ["pos", "position", "bp", "coordinate", "physical_pos"])
    if pos_col in (fc_col, p_col):
        pos_col = None
    has_manhattan = (chr_col is not None and pos_col is not None and p_col is not None and pos_col in numeric_cols)
    if has_manhattan:
        patterns.append({"type": "manhattan", "desc": f"基因组关联分析表（染色体 '{chr_col}' + 位置 '{pos_col}' + P 值 '{p_col}'）"})

    # 3. Forest / Cox / meta-analysis table
    hr_col = _find_col(cols, ["hr", "hazard_ratio", "or", "odds_ratio", "rr", "estimate", "effect_size", "风险比", "比值比", "效应值", "效应量"])
    lower_col = _find_col(cols, ["lower", "lcl", "conf.low", "ci_lower", "lower95", "lower_ci", "下限", "下界", "置信下限"])
    upper_col = _find_col(cols, ["upper", "ucl", "conf.high", "ci_upper", "upper95", "upper_ci", "上限", "上界", "置信上限"])
    has_forest = (hr_col is not None and lower_col is not None and upper_col is not None and hr_col in numeric_cols)
    if has_forest:
        patterns.append({"type": "forest", "desc": f"效应量与置信区间表（HR/OR '{hr_col}' + 上下限 '{lower_col}'–'{upper_col}'）"})

    # 4. Survival table
    event_col = None
    for bc in binary_cols:
        if re.search(r"(status|event|death|dead|^os$|mortality|censor|生存|死亡|结局|状态)", str(bc), re.I):
            event_col = bc
            break
    if event_col is None and time_cols and binary_cols:
        # fallback: a binary col that is not a grouping column
        event_col = binary_cols[0]
    surv_time_col = next((t for t in time_cols if t != event_col), None)
    has_survival = (surv_time_col is not None and event_col is not None and df[surv_time_col].nunique() > 8 and len(time_cols) >= 1)
    if has_survival and event_col in group_candidates:
        # event status is an outcome indicator, never a normal explanatory grouping for t-test on survival time
        group_candidates = [g for g in group_candidates if g != event_col]
    if has_survival:
        patterns.append({"type": "survival", "desc": f"生存随访表（时间 '{surv_time_col}' + 结局指示 '{event_col}' + 分组）"})

    # 5. Network edges
    src_c = _find_col(cols, ["source", "from", "ligand", "u", "node1"])
    tgt_c = _find_col(cols, ["target", "to", "receptor", "v", "node2"])
    has_network = (src_c is not None and tgt_c is not None and src_c != tgt_c and not pd.api.types.is_numeric_dtype(df[src_c]) and src_c not in p_cols)
    if has_network:
        has_val = len(nonneg_numeric_cols) > 0
        patterns.append({"type": "network_edges", "desc": f"网络边列表（源节点 '{src_c}' → 目标节点 '{tgt_c}'{'，含权重/强度列' if has_val else ''}）"})

    # 6. Flow / Sankey explicit edge-weight table (distinct from generic network by stage or value column + source/target names)
    has_sankey_edges = (src_c is not None and tgt_c is not None and src_c != tgt_c and len(nonneg_numeric_cols) >= 1
                        and ("source" in str(src_c).lower() or "stage" in str(src_c).lower()))

    # 7. Set membership (>=2 binary indicator columns and few other numeric columns)
    if len(binary_cols) >= 2 and len(numeric_cols) - len(binary_cols) <= 2:
        patterns.append({"type": "sets_membership", "desc": f"集合成员归属表（{len(binary_cols)} 个 0/1 指示列：{', '.join(map(str, binary_cols[:4]))}）"})

    # 8. Hierarchical columns (L1,L2,... or >=3 nested categorical columns with clear cardinality ladder)
    l_cols = [c for c in cols if re.match(r"^L[1-4]$", str(c), re.I)]
    hier_levels = []
    if len(l_cols) >= 2:
        hier_levels = l_cols
    else:
        # find string categorical columns with increasing distinct counts across appearance order
        obj_cat_seq = []
        for c in cols:
            if df[c].dtype == object and c not in group_candidates[:1]:
                nu = df[c].nunique()
                if 2 <= nu <= min(100, n_rows):
                    obj_cat_seq.append(c)
        # keep columns where distinct counts are strictly increasing (L1 smaller -> L2 larger)
        cand = []
        last_nu = 0
        for c in sorted(obj_cat_seq, key=lambda x: cols.index(x)):
            nu = df[c].nunique()
            if not cand and 2 <= nu <= 20:
                cand.append(c); last_nu = nu
            elif nu > last_nu * 1.2:
                cand.append(c); last_nu = nu
        if len(cand) >= 3:
            hier_levels = cand[:3]
    has_hierarchy = len(hier_levels) >= 2
    if has_hierarchy:
        patterns.append({"type": "hierarchy", "desc": f"多层级分类字段（{' → '.join(map(str, hier_levels))}）"})

    # 9. Ternary composition: 3 nonnegative numeric cols whose row sums are nearly constant
    ternary_cols = None
    if len(nonneg_numeric_cols) >= 3:
        # choose 3 nonneg cols with similar mean scale (composition parts)
        for i in range(len(nonneg_numeric_cols) - 2):
            trip = nonneg_numeric_cols[i:i+3]
            sums = df[trip].apply(lambda col: C.to_numeric(col)).sum(axis=1)
            sm = float(sums.mean())
            if sm > 0 and float(sums.std()) < 0.06 * sm:
                # also each part is meaningful (>1% on average)
                means_p = [float(df[t].mean()) for t in trip]
                if all(m_p > 0.01 * sm for m_p in means_p):
                    ternary_cols = trip
                    break
    if ternary_cols:
        patterns.append({"type": "ternary", "desc": f"三组分构成比例数据（{', '.join(map(str, ternary_cols))}，行和近似恒定）"})

    # 10. Rank long table (time/point column + rank/value + item/category)
    rank_col = _find_col(cols, ["rank", "排名", "名次"])
    has_bump = (rank_col is not None and rank_col in numeric_cols and time_sort_col is not None and len(string_label_cols) >= 1)

    # 11. Swim lane / clinical timeline table (patient, start, duration / end + response events)
    pat_col = _find_col(cols, ["patient", "subject", "病例", "患者"])
    dur_col = _find_col(cols, ["duration", "treat_dur", "swim_time", "therapy_months"])
    has_swimmer = (pat_col is not None and dur_col is not None and len(nonneg_numeric_cols) >= 2)
    if has_swimmer:
        patterns.append({"type": "swimmer", "desc": f"个体治疗随访时间轴表（个体 '{pat_col}' + 时长 '{dur_col}'）"})

    # Paired measurements: subject ID repeated across exactly 2 group levels
    subj_col = None
    paired_groups_col = None
    if pat_col is not None and group_candidates:
        for gc in group_candidates:
            nu_g = df[gc].nunique()
            if nu_g == 2:
                cnt_per_subj = df.groupby(pat_col)[gc].nunique()
                if (cnt_per_subj == 2).mean() > 0.8:
                    subj_col, paired_groups_col = pat_col, gc
                    break
    # Also check generic 'id' or 'sample' columns repeated 2x with binary group
    if subj_col is None:
        for c in cols:
            if re.search(r"(^id$|_id$|subject|mouse|donor|sample)", str(c), re.I) and not pd.api.types.is_numeric_dtype(df[c]):
                if group_candidates and df[c].nunique() < n_rows * 0.7:
                    for gc in group_candidates:
                        if gc != c and df[gc].nunique() == 2 and (df.groupby(c)[gc].nunique() == 2).mean() > 0.8:
                            subj_col, paired_groups_col = c, gc
                            break
            if subj_col:
                break
    has_paired = subj_col is not None
    if has_paired:
        patterns.append({"type": "paired", "desc": f"配对/重复测量数据（个体 '{subj_col}'，组间条件 '{paired_groups_col}' 两个水平）"})

    summary = {
        "n_rows": n_rows,
        "n_cols": n_cols,
        "numeric_columns": numeric_cols,
        "nonneg_numeric_columns": nonneg_numeric_cols,
        "discrete_columns": discrete_cols,
        "group_candidates": group_candidates,
        "string_label_columns": string_label_cols,
        "label_candidates": label_candidates,
        "time_columns": time_cols,
        "binary_columns": binary_cols,
        "p_columns": p_cols,
        "fc_columns": fc_cols,
        "column_profiles": col_profiles,
        "patterns": patterns,
        # specific column handles for suggest_plots
        "handles": {
            "fc_col": fc_col, "p_col": p_col, "label_col": label_candidates[0] if label_candidates else None,
            "chr_col": chr_col, "pos_col": pos_col, "snp_col": _find_col(cols, ["snp", "rsid", "marker", "variant"]),
            "hr_col": hr_col, "lower_col": lower_col, "upper_col": upper_col,
            "surv_time_col": surv_time_col, "event_col": event_col, "has_survival_flag": has_survival,
            "src_col": src_c, "tgt_col": tgt_c, "has_sankey_edges": has_sankey_edges,
            "hier_levels": hier_levels, "ternary_cols": ternary_cols,
            "rank_col": rank_col, "has_bump": has_bump,
            "pat_col": pat_col, "dur_col": dur_col, "has_swimmer": has_swimmer,
            "subj_col": subj_col, "paired_groups_col": paired_groups_col,
        },
    }
    # attach a light reference to the dataframe for internal suggest_plots (not JSON serialized)
    summary["_df"] = df
    return summary


# ---------------------------------------------------------------------------
# Palette helper for recommendations
# ---------------------------------------------------------------------------

def _palette_suggestion_for_plot(recipe_id: str, n_groups: Optional[int], data_df: pd.DataFrame,
                                 role_kind: str = "categorical", user_palette=None, force_cb_safe: bool = False) -> Dict[str, Any]:
    if user_palette is not None:
        try:
            pal_cols = P.get_colors(n_groups or 6, user_palette, kind="qualitative")
        except Exception:
            pal_cols = P.get_colors(6, user_palette)
        return {
            "name": str(user_palette), "kind": role_kind, "colors": pal_cols[:max(n_groups or 6, len(pal_cols[:8]))],
            "rationale": f"用户指定色板 '{user_palette}'，按当前分组/数据需求取色。",
            "citation": None, "url": None, "alternatives": [],
        }

    r_low = recipe_id.lower()
    # Line-like plots prefer saturated dark lines (Dark2/NPG)
    is_line_like = any(k in r_low for k in ("line_", "bump", "trajectory", "bump"))
    is_volcano = "volcano" in r_low

    if role_kind in ("sequential", "diverging"):
        recs = P.recommend_palettes(data_type=role_kind, colorblind_safe=True, top_k=3)
        chosen = recs[0]
        pal_name = chosen["name"]
        cols = chosen["colors"]
        return {
            "name": pal_name, "kind": role_kind, "colors": cols[:7], "rationale": chosen["rationale"],
            "citation": chosen.get("citation"), "url": chosen.get("url"),
            "alternatives": [{"name": r["name"], "colors": r["colors"][:5], "label": r["label"]} for r in recs[1:]],
        }

    # discrete groups
    n_g = max(1, int(n_groups or 2))
    recs = P.recommend_palettes(n_groups=n_g, data_type=("pair" if n_g == 2 else "categorical"), colorblind_safe=force_cb_safe, top_k=4)
    chosen = recs[0]
    if is_line_like:
        # prefer Dark2 for line legibility unless colorblind_strict fails
        dark2_cols = P.get_colors(min(n_g, 8), "Dark2", kind="qualitative")
        return {
            "name": "Dark2", "kind": "categorical", "colors": dark2_cols,
            "rationale": f"当前为折线/连线类图型且含 {n_g} 个分组，推荐 Dark2 深暗饱和色（不含白底看不清的浅黄），细线条也清晰醒目。",
            "citation": None, "url": None,
            "alternatives": [{"name": r["name"], "colors": r["colors"][:n_g], "label": r["label"]} for r in recs[:3]],
        }
    # Build CNS curated card pool matching group count & optionally field hints
    try:
        all_cns = P.cns_cards()
        cns_pool = [c for c in all_cns if isinstance(c, dict) and "id" in c]
    except Exception:
        cns_pool = []
    # Deterministic pick of a CNS card based on recipe_id + n_groups for tasteful variety
    cns_pick = None
    if cns_pool and 1 <= n_g <= 8:
        idx_c = (sum(ord(ch) for ch in recipe_id) + n_g * 7) % len(cns_pool)
        cns_pick = cns_pool[idx_c]

    # Use CNS card as primary for ~1/3 of non-line categorical plots (especially scatter/PCA/dimensionality reduction/volcano-category)
    use_cns_primary = False
    if cns_pick is not None and not force_cb_safe:
        r_l2 = recipe_id.lower()
        if any(k in r_l2 for k in ("scatter", "pca", "pcoa", "nmds", "umap", "bubble", "violin", "tangle", "ternary", "quadrant")):
            use_cns_primary = ((sum(ord(ch) for ch in recipe_id)) % 3 == 0)

    if use_cns_primary:
        pal_name = cns_pick["id"]
        cols = P.get_colors(n_g, pal_name, kind="qualitative")[:n_g] if n_g <= 8 else P.get_colors(n_g, "NPG")
        cite_info = {"citation": cns_pick.get("citation"), "url": cns_pick.get("url")}
        # diversity metrics for CNS pick
        try:
            m_c = P.palette_metrics(cols)
            m_str = f"最小色盲模拟色差 ΔE={m_c.get('colorblind_min_deltaE')}，白底对比度合格"
        except Exception:
            m_str = "经顶刊配色文献验证的高辨识度离散色"
        return {
            "name": pal_name, "kind": "categorical", "colors": cols,
            "rationale": f"{n_g} 个分组：推荐顶刊文献同款色卡 {pal_name.upper()}（{cns_pick.get('zh_name', '')}｜领域：{cns_pick.get('field', '')}，{m_str}）。",
            "citation": cite_info.get("citation"), "url": cite_info.get("url"),
            "alternatives": ([{"name": r["name"], "colors": r["colors"][:max(n_g, 2)], "label": r["label"]} for r in recs[:2]] +
                             [{"name": cns_pool[(idx_c + 5) % len(cns_pool)]["id"],
                               "colors": P.get_colors(n_g, cns_pool[(idx_c + 5) % len(cns_pool)]["id"], kind="qualitative")[:n_g],
                               "label": f"CNS同款·{cns_pool[(idx_c + 5) % len(cns_pool)].get('zh_name', '')}"}]) if cns_pool else [],
        }

    pal_name = chosen["name"]
    if len(chosen["colors"]) < n_g:
        cols = C.extend_discrete_palette(chosen["colors"], n_g)
    else:
        cols = chosen["colors"][:n_g]
    alts = [{"name": r["name"], "colors": r["colors"][:max(n_g, 2)], "label": r["label"]} for r in recs[1:]]
    if cns_pool and n_g <= 8:
        # always include a CNS card alternative with hex preview
        cc_alt = cns_pool[(sum(ord(ch) for ch in recipe_id) + 3) % len(cns_pool)]
        cols_alt = P.get_colors(n_g, cc_alt["id"], kind="qualitative")[:n_g]
        alts.append({"name": cc_alt["id"], "colors": cols_alt,
                     "label": f"CNS顶刊同款·{cc_alt.get('zh_name', '')}（{cc_alt.get('journal', '')}）",
                     "url": cc_alt.get("url")})
    cite_info = {}
    if str(pal_name).startswith("cns_"):
        card = P.get_cns_card(pal_name)
        cite_info = {"citation": card.get("citation"), "url": card.get("url")}
    return {
        "name": pal_name, "kind": "categorical", "colors": cols,
        "rationale": f"{n_g} 个分组：{chosen['rationale']}（色盲模拟最小 ΔE={chosen['metrics'].get('colorblind_min_deltaE')}）。",
        "citation": cite_info.get("citation"), "url": cite_info.get("url"),
        "alternatives": alts,
    }


def _book_refs_for_recipe(recipe_id: str, max_n: int = 3) -> List[str]:
    figs = book_map.load_book_figures()
    refs = []
    for fid in sorted(figs.keys(), key=lambda x: (int(x.split(".")[0]), int(x.split(".")[1]))):
        if figs[fid]["recipe_id"] == recipe_id:
            refs.append(f"图{fid} {figs[fid]['caption']}")
            if len(refs) >= max_n:
                break
    return refs


# ---------------------------------------------------------------------------
# Main suggestion engine
# ---------------------------------------------------------------------------

def suggest_plots(data, top_k: int = 10, palette=None, colorblind_safe: bool = False,
                  prefer: Optional[str] = None) -> List[Dict[str, Any]]:
    """Analyze data and return ranked plot recommendations with reasons, column mappings, palettes & book refs.

    Does not render; call `suggest_and_plot` to render top recommendations.
    `prefer` optional natural-language hint (e.g. '比较两组差异', '看分布', '聚类热图', '相关性') to boost matching types.
    """
    prof = profile_data(data)
    df = prof["_df"]
    cols = list(df.columns)
    H = prof["handles"]
    n_rows = len(df)
    numeric_cols = prof["numeric_columns"]
    nonneg_cols = prof["nonneg_numeric_columns"]
    groups_all = prof["group_candidates"]  # ordered best-first
    label_col = H["label_col"]
    p_col = H["p_col"]
    pattern_types = {pt["type"] for pt in prof["patterns"]}
    has_volcano = "volcano" in pattern_types
    has_hierarchy = "hierarchy" in pattern_types
    time_cols_list = prof["time_columns"]
    has_sankey_edges = bool(H.get('has_sankey_edges'))
    has_survival = bool(H.get("has_survival_flag") or ("survival" in pattern_types))
    has_forest = (H["hr_col"] is not None and H["lower_col"] is not None and H["upper_col"] is not None)
    has_manhattan = bool(H["chr_col"] and H["pos_col"] and p_col)
    # Columns reserved for specific structural models (not generic response/predictor columns for naive ANOVA/PCA/OLS)
    special_structural = has_volcano or has_forest or has_manhattan or has_survival
    reserved_cols = set(x for x in [H["hr_col"], H["lower_col"], H["upper_col"], H["surv_time_col"], H["event_col"], H["pos_col"]] if x)

    # Melted cache for wide-to-long conversions: key = tuple(melt_cols)
    melt_cache: Dict[Any, Tuple[pd.DataFrame, str, str]] = {}

    def get_melted(value_cols: Sequence[str], id_col: Optional[str] = None) -> Tuple[pd.DataFrame, str, str, str]:
        key = (tuple(value_cols), id_col)
        if key in melt_cache:
            return melt_cache[key]
        use_cols = list(value_cols)
        id_vars = [id_col] if (id_col and id_col in df.columns) else []
        sub = df[use_cols + id_vars].copy()
        mdf = sub.melt(id_vars=id_vars if id_vars else None, value_vars=use_cols, var_name="__group", value_name="__value")
        # rename to clean ASCII names avoiding collisions
        c_g = "Group_melted" if "Group_melted" not in df.columns else "__grp_m"
        c_v = "Value_melted" if "Value_melted" not in df.columns else "__val_m"
        mdf = mdf.rename(columns={"__group": c_g, "__value": c_v})
        info = (mdf, c_g, c_v, f"已将宽表中的 {len(use_cols)} 个数值列（{', '.join(map(str, use_cols[:5]))}...）转成长表分组列 '{c_g}' 和数值列 '{c_v}'")
        melt_cache[key] = info
        return info

    candidates: List[Dict[str, Any]] = []

    def add_rec(recipe_id, score, title_zh, category, reason, kwargs_map, role_mapping,
                n_groups=None, palette_kind="categorical", notes="", df_override=None, data_note=None):
        # validate recipe exists and basic column mapping sanity
        from . import registry
        try:
            registry.get_recipe(recipe_id)
        except Exception:
            return
        # Reject degenerate mappings where x and y are the exact same column for scatter/test/box plots
        kx = kwargs_map.get("x")
        ky = kwargs_map.get("y")
        if kx is not None and ky is not None and isinstance(kx, str) and kx == ky:
            return
        # Reject using binary 0/1 columns as continuous response y in t-test/box/anova/scatter_fit unless recipe handles proportions
        if isinstance(ky, str) and ky in prof["binary_columns"] and recipe_id in ("ttest_plot", "anova_plot", "box_basic", "box_signif", "violin_basic", "scatter_fit", "volcano_plot"):
            return
        ps = _palette_suggestion_for_plot(recipe_id, n_groups, df if df_override is None else df_override,
                                          role_kind=palette_kind, user_palette=palette, force_cb_safe=colorblind_safe)
        candidates.append({
            "recipe_id": recipe_id,
            "title_zh": title_zh,
            "category": category,
            "score": float(score),
            "reason": reason,
            "column_mapping": dict(role_mapping),
            "recipe_kwargs": dict(kwargs_map),
            "uses_transformed_data": df_override is not None,
            "data_note": data_note or "",
            "_df_override": df_override,
            "palette_suggestion": ps,
            "palette_colors": ps["colors"],
            "book_reference": _book_refs_for_recipe(recipe_id, max_n=3),
            "notes": notes,
        })

    # -------------------------------------------------------------------
    # High-specificity structured data patterns (top scores 90-100)
    # -------------------------------------------------------------------

    if H["fc_col"] and p_col and n_rows >= 10:
        fc_c = H["fc_col"]
        pv = df[p_col]
        # Check whether y column in user data is already -log10(p) or raw p in (0,1]
        is_raw_p = bool(prof["column_profiles"][[p["name"] for p in prof["column_profiles"]].index(p_col)].get("min", 0) >= 0) and float(C.to_numeric(pv).max()) <= 1.0
        lbl_kw = {"label": label_col} if (label_col and label_col != fc_c and label_col != p_col) else {}
        lbl_map = {"x": fc_c, "y": p_col, "label": label_col} if lbl_kw else {"x": fc_c, "y": p_col}
        reason = f"检测到倍数变化列 '{fc_c}' 和显著性列 '{p_col}'（共 {n_rows} 个条目），是差异分析/表达谱筛选的典型输入，火山图可同时呈现效应大小与统计显著性。"
        add_rec("volcano_plot", 99, "差异分析火山图", "组学差异分析", reason,
                {"x": fc_c, "y": p_col, **lbl_kw}, lbl_map, n_groups=3, palette_kind="categorical",
                notes=f"默认阈值 |log2FC| ≥ 1.0 且 P < 0.05；可通过 fc_cut / p_cut 调整阈值。" + ("p 值在 (0,1] 区间内，自动进行 -log10 变换。" if is_raw_p else ""))
        # bivariate quadrant if 2 FC columns exist
        if len(fc_cols_all := [c for c in numeric_cols if _FC_NAME_RE.search(str(c))]) >= 2:
            f1, f2 = fc_cols_all[0], fc_cols_all[1]
            add_rec("bivariate_quadrant", 82, "双条件 fold-change 四象限火山图", "组学差异分析",
                    f"检测到两个倍数变化列 '{f1}' 和 '{f2}'，适合绘制双条件 log2FC 四象限对比图，展示两种条件下的共上调/共下调与方向反转基因。",
                    {"x": f1, "y": f2, **lbl_kw}, {"x": f1, "y": f2}, n_groups=3,
                    notes="默认象限阈值为 ±0.585 log2FC，可用 fc_cut 修改。")
        # Category-colored multi-group volcano if category/group column exists (different from Up/Down NS ternary)
        g_vol_c = next((g for g in groups_all if g not in (fc_c, p_col, label_col) and df[g].nunique() <= 8), None)
        if g_vol_c:
            df_mv_ov = df.copy()
            if "padj" not in df_mv_ov.columns and "pvalue" not in df_mv_ov.columns:
                df_mv_ov["padj"] = df[p_col]
            add_rec("multi_volcano", 91, "多类别火山图（按功能/通路分类着色）", "组学差异分析",
                    f"除传统上调/下调着色外，还检测到分组注释列 '{g_vol_c}'，多类别火山图可按功能类别/通路给显著差异点着色并添加底色象限分区，便于一眼定位功能富集方向。",
                    {"x": fc_c, "group": g_vol_c, **lbl_kw}, {"x": fc_c, "group": g_vol_c, **lbl_kw},
                    n_groups=int(df[g_vol_c].nunique()),
                    df_override=df_mv_ov,
                    data_note=(f"内部按列 '{p_col}' 计算 -log10 显著性，按 '{g_vol_c}' 分类着色。"),
                    notes="显著象限背景色带与图例数量统计均自动计算。")
        # Companion category-level up/down DE gene count bar (top-journal classic companion to volcano)
        g_cat_de = next((g for g in groups_all if g not in (fc_c, p_col, label_col) and 2 <= df[g].nunique() <= 12), None)
        if g_cat_de is not None:
            fc_arr = C.to_numeric(df[fc_c]).values
            p_arr_raw = C.to_numeric(df[p_col]).values
            # if p_col values are raw p (<=1), threshold 0.05; else treat as already -log10 if > 1
            p_cut_v = 0.05 if np.nanmax(p_arr_raw) <= 1.0 else (10 ** (-1.3))
            p_sig = (p_arr_raw < p_cut_v) if np.nanmax(p_arr_raw) <= 1.0 else (p_arr_raw >= 1.3)
            up_m = (fc_arr >= 1.0) & p_sig
            dn_m = (fc_arr <= -1.0) & p_sig
            g_vals = df[g_cat_de].values
            cats_order = list(pd.Series(g_vals).value_counts().index[:10])
            rows_cde = []
            for cat_v in cats_order:
                cm = (g_vals == cat_v)
                rows_cde.append({"类别": str(cat_v), "方向": "上调 (log2FC≥1)", "差异基因数": int((up_m & cm).sum())})
                rows_cde.append({"类别": str(cat_v), "方向": "下调 (log2FC≤-1)", "差异基因数": int((dn_m & cm).sum())})
            de_cnt_df = pd.DataFrame(rows_cde)
            add_rec("bar_grouped", 88, "各功能类别上/下调差异基因计数对比图（火山图经典伴侣）", "组学差异分析",
                    f"以 '{g_cat_de}' 为功能分类汇总显著上调（log2FC ≥ 1 且 P < 0.05）与显著下调（log2FC ≤ -1 且 P < 0.05）的基因数量并绘制簇状条形图，揭示哪些功能通路以正向激活为主、哪些以下调抑制为主。",
                    {"x": "类别", "group": "方向", "y": "差异基因数"},
                    {"x": g_cat_de, "group": "上下调方向", "y": "差异基因计数（由FC和P阈值统计）"},
                    n_groups=2, df_override=de_cnt_df,
                    data_note=f"按 |log2FC|≥1、P<0.05 阈值对 '{g_cat_de}' 各类别统计上/下调基因计数（取条目最多的前 10 个类别）。",
                    notes="红蓝双色分别代表上调与下调方向，与火山图同色呼应。")
        # Top N differential diverging bar
        # Select Top 15 up-regulated + Top 15 down-regulated by |log2FC| for clean readable diverging bar
        fc_ser = C.to_numeric(df[fc_c])
        n_half = 15
        top_up_idx = fc_ser.sort_values(ascending=False).head(n_half).index
        top_dn_idx = fc_ser.sort_values(ascending=True).head(n_half).index
        top_idx = list(dict.fromkeys(list(top_dn_idx) + list(top_up_idx)))
        df_top_de = df.loc[top_idx].copy()
        if label_col is None or label_col in (fc_c, p_col):
            df_top_de["__item_id"] = [str(i) for i in df_top_de.index]
            x_item = "__item_id"
        else:
            x_item = label_col
        add_rec("diverging_bar", 86, f"Top 差异基因正负双向条形图（上/下调各 {n_half}）",
                "差异条目排行",
                f"从 {n_rows} 个条目中选取 log2FC 正向最大的 {n_half} 个与负向最小的 {n_half} 个极端差异代表（共 {len(top_idx)} 条），绘制正负水平条形图展示效应幅度最大的代表条目。",
                {"x": x_item, "y": fc_c},
                {"x": label_col or "行标识", "y": fc_c, "筛选范围": "上调Top15 + 下调Top15"},
                n_groups=2, palette_kind="pair",
                df_override=df_top_de,
                data_note=f"已从全表自动筛选 |log2FC| 最极端的上调 Top {n_half} 与下调 Top {n_half} 条目子集绘图（避免全量 {n_rows} 标签重叠）。",
                notes="默认红蓝双色：红柱为正向高 fold-change，蓝柱为负向低 fold-change。")

    if H["chr_col"] and H["pos_col"] and p_col:
        add_rec("manhattan_plot", 98, "GWAS 曼哈顿图", "遗传关联分析",
                f"同时检测到染色体列 '{H['chr_col']}'、位置列 '{H['pos_col']}' 和 P 值列 '{p_col}'，可直接绘制全基因组关联分析曼哈顿图并标注 Bonferroni 阈值线。",
                {"chr_col": H["chr_col"], "pos_col": H["pos_col"], "p_col": p_col, **({"label": H["snp_col"]} if H["snp_col"] else {})},
                {"chr_col": H["chr_col"], "pos_col": H["pos_col"], "p_col": p_col}, n_groups=2,
                notes="染色体将按编号排序并按累积物理位置展开，蓝深蓝交替着色。")

    if H["hr_col"] and H["lower_col"] and H["upper_col"]:
        lab_c = label_col or next((c for c in cols if c not in numeric_cols and c not in (H["lower_col"], H["upper_col"])), cols[0])
        kw_f = {"label": lab_c, "hr": H["hr_col"], "lower": H["lower_col"], "upper": H["upper_col"]}
        if p_col:
            kw_f["pvalue"] = p_col
        add_rec("forest_plot", 98, "Cox / Meta 森林图", "效应量与置信区间",
                f"检测到效应量列 '{H['hr_col']}' 及置信区间上下限 '{H['lower_col']}'、'{H['upper_col']}'，适合森林图展示点估计、95% CI 及参考线位置。",
                kw_f, {"label": lab_c, "hr": H["hr_col"], "lower": H["lower_col"], "upper": H["upper_col"], "pvalue": p_col},
                n_groups=1, notes="效应量全为正时自动使用 log 横轴（HR/OR 标准画法）。")
        add_rec("forest_plot", 91, "显著性高亮森林图（P < 0.05 彩色强调）", "效应量与置信区间",
                f"森林图的显著性着色版本：将 P < 0.05 的显著关联以醒目红色突出显示，非显著项用灰色弱化，让读者第一眼锁定主要阳性/阴性发现（契合循证审稿习惯）。",
                {**kw_f, "color_sig": True}, {**kw_f}, n_groups=2,
                notes="显式区分统计学显著项与置信区间跨无效线（HR=1）的非显著项。")
        # log(HR) diverging lollipop for directional effect view
        df_lhr = df.copy()
        df_lhr["log_HR_effect"] = np.log(np.clip(C.to_numeric(df[H["hr_col"]]).values, 1e-6, 1e6))
        add_rec("lollipop_plot", 84, "对数效应量方向棒棒糖图（log HR）", "效应量与置信区间",
                f"在 log(HR) 尺度上正值代表风险增加、负值代表风险降低，围绕 0 参考线绘制棒棒糖图比原始 HR 尺度更对称地展示风险/保护效应方向与幅度。",
                {"x": lab_c, "y": "log_HR_effect"}, {"x": lab_c, "y": f"log({H['hr_col']})"},
                n_groups=2, df_override=df_lhr, data_note=f"新增派生列 log_HR_effect = ln({H['hr_col']})。",
                notes="仅作效应方向与大小的补充视图，精确置信区间仍以森林图为准。")
        if H.get("p_col") or p_col:
            pc_use = H.get("p_col") or p_col
            df_p = df.copy()
            pv_arr = C.to_numeric(df[pc_use]).values
            pv_pos_arr = pv_arr[np.isfinite(pv_arr) & (pv_arr > 0)]
            floor_p = (float(np.min(pv_pos_arr)) * 0.5) if len(pv_pos_arr) else 1e-6
            df_p["neglog10_p"] = -np.log10(np.clip(pv_arr, max(floor_p, 1e-12), 1.0))
            add_rec("bar_basic", 72, "显著性强度（-log10 P）排序条形图", "效应量与置信区间",
                    f"将 P 值列 '{pc_use}' 转换为 -log10(P) 绘制水平/垂直条形图，参考线 1.301 对应 P=0.05，直观展示各变量统计学证据强弱排序。",
                    {"x": lab_c, "y": "neglog10_p"}, {"x": lab_c, "y": f"-log10({pc_use})"},
                    n_groups=2, df_override=df_p, data_note=f"新增派生列 -log10({pc_use})。",
                    notes="可搭配效应量森林图联合解读，避免只看 P 值忽略效应大小。")

    if H["surv_time_col"] and H["event_col"]:
        gc = groups_all[0] if groups_all else None
        kw_s = {"time_col": H["surv_time_col"], "event_col": H["event_col"]}
        rm_s = {"time_col": H["surv_time_col"], "event_col": H["event_col"]}
        if gc:
            kw_s["group"] = gc; rm_s["group"] = gc
        ng_s = int(df[gc].nunique()) if gc else 1
        add_rec("survival_km", 96, "Kaplan-Meier 生存曲线（含风险表）", "生存与随访",
                f"检测到非负时间列 '{H['surv_time_col']}'、二值结局事件列 '{H['event_col']}'" + (f" 和分组列 '{gc}'（{ng_s} 组）" if gc else "") + "，适合绘制 KM 阶梯生存曲线、log-rank 检验 P 值与各时点风险人数表。",
                kw_s, rm_s, n_groups=ng_s, notes="事件编码按数值 >0 判定为发生事件、0 为删失。")
        # Event rate composition bar per group (clinical endpoint status summary)
        gc_surv = groups_all[0] if groups_all else None
        tcol_s = H["surv_time_col"]
        df_ev = pd.DataFrame({"结局状态": np.where(C.to_numeric(df[H["event_col"]]) > 0, "发生事件", "删失/未发生"),
                              "观察时长": C.to_numeric(df[tcol_s])})
        grp_s_col = "全部样本"
        if gc_surv:
            df_ev["分组"] = df[gc_surv].astype(str).values
            grp_s_col = "分组"
        df_ev["计数"] = 1.0
        add_rec("bar_percent", 84, "各组结局事件与删失构成比堆积图", "生存与随访",
                f"以 '{grp_s_col}' 汇总各组中 '发生事件' 与 '删失/未发生' 的比例构成，展示各组结局发生频数与删失情况的差异（如某组早期事件率偏高）。",
                {"x": grp_s_col, "group": "结局状态", "y": "计数"},
                {"x": grp_s_col if gc_surv else "全部样本", "group": "结局状态", "value": "计数(=1)"},
                n_groups=2, df_override=df_ev, data_note="将二值事件列转换为 '发生事件 / 删失' 文字标签并统计百分比。",
                notes="构成比反映样本事件频数，不等同于考虑随访时间差异后的累积风险率（后者以 KM 曲线为准）。")
        # Descriptive follow-up observation duration distribution
        if gc_surv:
            add_rec("violin_basic", 75, "各组观察随访时长分布（描述性）", "生存与随访",
                    f"展示 '{gc_surv}' 各分组中观察时长 '{tcol_s}' 的分布与随访充分性（帮助判断各组随访是否均衡、是否存在明显早期失访差异）。",
                    {"x": gc_surv, "y": tcol_s}, {"x": gc_surv, "y": tcol_s}, n_groups=ng_s,
                    notes="【统计说明】此处仅为观察时间的描述性分布展示，不用于检验预后差异；组间预后差异检验请依据 Kaplan-Meier log-rank 检验结果。")
        # Overall single KM curve (unstratified) if we had group -> also nice baseline view
        if gc_surv:
            add_rec("survival_km", 72, "全队列整体 Kaplan-Meier 生存曲线", "生存与随访",
                    "不分组绘制全研究队列的整体 Kaplan-Meier 生存概率曲线与 95% 置信区间，给出队列整体中位生存时间基准线。",
                    {"time_col": tcol_s, "event_col": H["event_col"]},
                    {"time_col": tcol_s, "event_col": H["event_col"]}, n_groups=1,
                    notes="全队列基线参考生存曲线，与分组 KM 曲线配合使用。")

    is_flow_edge_table = False
    if H["src_col"] and H["tgt_col"]:
        sc, tc = H["src_col"], H["tgt_col"]
        w_c = nonneg_cols[0] if nonneg_cols else None
        n_uniq_nodes = len(set(df[sc].dropna().astype(str)) | set(df[tc].dropna().astype(str)))
        is_flow_edge_table = (w_c is not None and (n_uniq_nodes <= 30 or H["has_sankey_edges"] or "stage" in str(sc).lower() or "stage" in str(tc).lower()))
        if is_flow_edge_table:
            # Build clean flow df with source/target/value + stage columns preserved!
            ren_flow0 = df.rename(columns={sc: "source", tc: "target", w_c: "value"}).copy()
            add_rec("sankey_plot", 95, "桑基流向图（多阶段流量分配）", "流向与转化",
                    f"检测到 '{sc}' → '{tc}' 流向边表与流量权重列 '{w_c}'（共 {n_uniq_nodes} 个状态节点），且节点规模较小、带有明确流量数值，最适合用桑基图展示流量在各状态间的分配与去向。",
                    {"source": "source", "target": "target", "value": "value", "gradient": False},
                    {"source": sc, "target": tc, "value": w_c}, n_groups=3,
                    df_override=ren_flow0, data_note=f"已将 '{sc}→{tc}' 映射为 source/target、'{w_c}' 映射为 value。",
                    notes="可切换 gradient=True 绘制渐变流带，或用 max_stages 控制展示层级。")
            add_rec("sankey_plot", 90, "渐变色桑基图", "流向与转化",
                    "采用源-目标连续渐变色彩填充流带的多级桑基图，视觉追踪各来源分支去向更加清晰。",
                    {"source": "source", "target": "target", "value": "value", "gradient": True},
                    {"source": sc, "target": tc, "value": w_c}, n_groups=3,
                    df_override=ren_flow0, data_note="桑基渐变流带变体。")
            add_rec("chord_plot", 86, "弦图（节点间流量强度）", "流向与互作",
                    f"将 '{sc}' 与 '{tc}' 间流量 '{w_c}' 汇总为邻接矩阵后绘制弦图，适合展示多个状态节点间的双向/多向交换强度对比。",
                    {}, {"flow_from": sc, "flow_to": tc, "value": w_c}, n_groups=min(n_uniq_nodes, 10),
                    df_override=ren_flow0, notes="弦图矩阵会自动由 source-target-value 聚合生成。")
            # chord_plot expects matrix or edge df with source/target/value; _chord_matrix_input handles source/target/value -> good!

        net_score = 70 if is_flow_edge_table else 91
        add_rec("network_nodelink", net_score, "节点链接网络图", "网络与互作",
                f"数据包含源节点列 '{sc}' 和目标节点列 '{tc}' 构成的边列表（{n_rows} 条边），可直接绘制节点链接网络并自动按社区/前缀模块着色。",
                {}, {"source": sc, "target": tc}, n_groups=3,
                notes="network_* 系列默认读取 source/target（或 ligand/receptor）列；若您的列名不同，可通过自定义列重命名后绘制。")
        # for network functions that don't take source/target kwargs, create renamed DataFrame with standard names!
        ren_net = df.rename(columns={sc: "source", tc: "target"}).copy()
        # ensure 'r' column exists for network_corr
        if "r" not in ren_net.columns:
            if w_c:
                ren_net["r"] = df[w_c]
            else:
                ren_net["r"] = 0.6
        candidates[-1]["_df_override"] = ren_net
        candidates[-1]["uses_transformed_data"] = True
        candidates[-1]["data_note"] = f"已将源/目标列 '{sc}'、'{tc}' 映射为标准边表列 source/target。"

        add_rec("network_corr", 84, "相关性 / 强度网络图", "网络与互作",
                f"基于 '{sc}' 与 '{tc}' 的连边关系，按边权/相关系数正负与强弱着色加粗连线，并按模块给节点上色。",
                {}, {"source": sc, "target": tc}, n_groups=4,
                df_override=ren_net, data_note="已将源/目标列映射为 source/target，并自动匹配 r 权重列。",
                notes="默认过滤 |r| ≥ 0.35 的连边以保持可读性，可通过 threshold 参数调节。")

        if w_c is not None:
            ren_flow = df.rename(columns={sc: "source", tc: "target", w_c: "value"}).copy()
            if "value" not in df.columns or w_c != "value":
                pass
            # ensure value numeric positive
            add_rec("sankey_plot", (65 if is_flow_edge_table else 86), "桑基流向图（边表模式）", "流向与转化",
                    f"检测到 '{sc}' → '{tc}' 流向关系以及非负权重列 '{w_c}'，适合用桑基图展示流量在源与目标之间的分配去向。",
                    {"source": "source", "target": "target", "value": "value", "gradient": True},
                    {"source": sc, "target": tc, "value": w_c}, n_groups=3,
                    df_override=ren_flow, data_note=f"已将 '{sc}→{tc}' 映射为 source/target、'{w_c}' 映射为 value。",
                    notes="宽表多阶段分类数据同样支持直接传入而不指定 source/target（自动统计相邻阶段计数）。")
            add_rec("chord_plot", (60 if is_flow_edge_table else 80), "弦图（互作强度关系）", "流向与互作",
                    f"将 '{sc}' 与 '{tc}' 间的 '{w_c}' 汇总为邻接矩阵后绘制弦图，外圈弧长表示节点总联系强度，弦带宽度表示两两互作大小。",
                    {}, {"matrix_from": f"{sc} × {tc} ({w_c})"}, n_groups=4,
                    df_override=None, notes="自定义非方阵边表将自动聚合为方阵。")

    # Set membership tables (0/1 indicator cols or 2-3 ID columns)
    if any(p["type"] == "sets_membership" for p in prof["patterns"]):
        nsets = len(prof["binary_columns"])
        if nsets >= 4:
            add_rec("upset_plot", 95, "UpSet 集合交集图", "集合关系",
                    f"检测到 {nsets} 个 0/1 集合指示列，集合数较多（>3）时 UpSet 图比维恩图更清晰，能精确展示各交集大小与集合规模。",
                    {}, {"sets": list(prof["binary_columns"][:6])}, n_groups=min(nsets, 4),
                    notes="上方柱高为各交集元素数，左侧横条为各集合总大小，底部点阵表示集合归属组合。")
            bcols = prof["binary_columns"][:6]
            # 1) set size bar
            ss_df = pd.DataFrame({"集合名称": [str(c) for c in bcols], "元素数量": [int(df[c].sum()) for c in bcols]})
            add_rec("bar_basic", 86, "各集合规模对比条形图", "集合关系",
                    "直接汇总每个 0/1 指示列包含的元素总数（求和）绘制条形图，快速比较各集合大小差异。",
                    {"x": "集合名称", "y": "元素数量"}, {"x": "集合名称", "y": "元素数量"}, n_groups=nsets,
                    df_override=ss_df, data_note="由 0/1 指示列求和汇总得到的集合规模表。")
            # 2) pairwise intersection overlap matrix heatmap
            ov_mat = np.zeros((len(bcols), len(bcols)))
            for ii in range(len(bcols)):
                for jj in range(len(bcols)):
                    ov_mat[ii, jj] = int(((df[bcols[ii]] == 1) & (df[bcols[jj]] == 1)).sum())
            ov_df = pd.DataFrame(ov_mat, index=[str(c) for c in bcols], columns=[str(c) for c in bcols])
            add_rec("heatmap_annotated", 84, "两两集合交集矩阵热图", "集合关系",
                    f"计算 {len(bcols)} 个集合两两之间的交集元素数量并绘制数值注释矩阵热图，一眼看出哪两个集合重叠最多。",
                    {"z_score": None}, {"row": "集合", "col": "集合", "value": "交集元素数"}, n_groups=1, palette_kind="sequential",
                    df_override=ov_df, data_note="已计算 n×n 两两交集大小矩阵（对称方阵）。")
            # 3) element membership degree bar (how many sets each element belongs to)
            b_arr = df[bcols].apply(lambda col: C.to_numeric(col)).fillna(0).values
            deg = (b_arr > 0.5).sum(axis=1)
            deg_counts = Counter(int(d) for d in deg if d > 0)
            deg_df = pd.DataFrame({"所属集合个数": [f"{k} 个集合" for k in sorted(deg_counts.keys())],
                                   "元素个数": [deg_counts[k] for k in sorted(deg_counts.keys())]})
            add_rec("bar_basic", 79, "元素归属广度分布图（属于几个集合）", "集合关系",
                    "统计每个至少属于 1 个集合的元素总共出现在几个集合中，展示共享核心元素与特有元素的分布结构。",
                    {"x": "所属集合个数", "y": "元素个数"}, {"x": "所属集合个数", "y": "元素个数"}, n_groups=len(deg_counts),
                    df_override=deg_df, data_note="按每个元素所属集合个数（1..k）统计频次生成。")
        elif nsets in (2, 3):
            add_rec("venn_plot", 93, "维恩图（集合交集）", "集合关系",
                    f"检测到 {nsets} 个 0/1 指示列（{', '.join(map(str, prof['binary_columns'][:nsets]))}），适合绘制维恩图展示各集合独有与共有元素数量。",
                    {}, {"sets": list(prof["binary_columns"][:nsets])}, n_groups=nsets,
                    notes="2–3 个集合适合经典维恩图，面积按示意绘制。")
            add_rec("venn_hub", 85, "Hub 基因维恩图（标注成员名）", "集合关系",
                    f"不仅展示 {nsets} 个集合各区域的元素个数，还可在各交集区域内列出代表性成员名称，适合标记差异基因交集。",
                    {}, {"sets": list(prof["binary_columns"][:nsets])}, n_groups=nsets)
    # Also handle 2-column (item, set_name) long membership tables
    if len(cols) == 2 and all(df[c].dtype == object or prof["column_profiles"][i]["role"] in ("label", "categorical") for i, c in enumerate(cols)):
        s_col2 = next((c for c in cols if df[c].nunique() <= 8), None)
        if s_col2 is not None:
            nu_sets = df[s_col2].nunique()
            if 2 <= nu_sets <= 5:
                r_venn = "venn_plot" if nu_sets <= 3 else "upset_plot"
                add_rec(r_venn, 89, "集合成员维恩/UpSet 图" if nu_sets <= 3 else "多集合 UpSet 图", "集合关系",
                        f"检测到两列长表（成员列 '{[c for c in cols if c != s_col2][0]}' 与 集合名 列 '{s_col2}'，共 {nu_sets} 个集合），可直接转换为集合并绘制集合交集图。",
                        {}, {"item": [c for c in cols if c != s_col2][0], "set": s_col2}, n_groups=nu_sets,
                        df_override=None, notes="两列长表含 item + set 格式时维恩图函数自动按集合列拆分成员集合。")

    # Hierarchy -> treemap / sunburst
    if H["hier_levels"]:
        lvls = H["hier_levels"]
        val_c = H["dur_col"] if H["dur_col"] else (nonneg_cols[0] if nonneg_cols else None)
        kw_tr = {"group": lvls[0]}
        if val_c:
            kw_tr["value"] = val_c
        add_rec("treemap_plot", 88, "矩形树状图（层级面积占比）", "层级与构成",
                f"检测到层级分类字段（{' → '.join(map(str, lvls[:3]))}），适合用矩形树状图按{'数值列 ' + str(val_c) if val_c else '频次'}映射面积、按一级类别分区展示占比结构。",
                kw_tr, {"group": lvls[0], "value": val_c}, n_groups=min(df[lvls[0]].nunique(), 8),
                notes="面积与数值成正比，支持多层级分组色带标题。")
        if len(lvls) >= 3:
            add_rec("sunburst_plot", 85, "多层旭日图", "层级与构成",
                    f"检测到 {len(lvls)} 个嵌套层级字段（{', '.join(map(str, lvls[:3]))}），适合多层旭日图由内向外的同心圆环展示层级嵌套与份额。",
                    {"level_cols": lvls[:3], **({"value": val_c} if val_c else {})},
                    {"levels": lvls[:3], "value": val_c}, n_groups=min(df[lvls[0]].nunique(), 8),
                    notes="每一环代表一个层级，扇区角度与数值总和成正比。")

    # Ternary composition
    if H["ternary_cols"]:
        tc = H["ternary_cols"]
        gc = next((g for g in groups_all if g not in tc), None)
        kw_t = {"x": tc[0], "y": tc[1], "z": tc[2], **({"group": gc} if gc else {})}
        add_rec("ternary_plot", 91, "三元相图（三组分构成）", "构成与比例",
                f"检测到三列非负比例数据（{', '.join(map(str, tc))}）且各行之和近似恒定，是三元相图的标准数据形式，可同时展示三个组分的相对比例。",
                kw_t, {"x": tc[0], "y": tc[1], "z": tc[2], **({"group": gc} if gc else {})},
                n_groups=int(df[gc].nunique()) if gc else 1, notes="三元相图要求每行三个分量非负且总和接近常数（如 1 或 100%）。")

    if H["has_bump"]:
        rc = H["rank_col"]
        item_c = string_label_cols[0]
        tc = time_cols_list[0] if time_cols_list else next((c for c in cols if c != rc and c != item_c), None)
        # create value col from rank if bump_plot expects value: bump_plot signature is (x, group, value)
        ren_b = df.rename(columns={tc: "time_b", item_c: "item_b", rc: "rank_b"}).copy()
        # bump_plot(x=time_b, group=item_b, value=rank_b) -> check bump_plot params ['x', 'group', 'value'] (verified earlier!)
        add_rec("bump_plot", 88, "排名凹凸图（Bumpt chart）", "排名与时间变化",
                f"检测到时间/轮次列 '{tc}'、对象列 '{item_c}' 与排名列 '{rc}'，凹凸图是展示多个对象在不同时间点上排名升降变化的最佳图型。",
                {"x": "time_b", "group": "item_b", "value": "rank_b"}, {"x": tc, "group": item_c, "value": rc},
                n_groups=min(df[item_c].nunique(), 8), df_override=ren_b, data_note="内部映射时间/对象/排名列到凹凸图参数。",
                notes="默认将数值视为排序指标连线；若值越小排名越靠前会自动呈现为上方第1名（可用 invert_y 调整）。")

    if H["has_swimmer"]:
        # rename patient/duration/group columns to swimmer demo standard names
        ren_sw = df.copy()
        pat_c = H["pat_col"]
        dur_c = H["dur_col"]
        if pat_c != "patient":
            ren_sw["patient"] = df[pat_c]
        if dur_c != "duration":
            ren_sw["duration"] = df[dur_c]
        resp_c = _find_col(cols, ["response", "best_response", "疗效", "反应"])
        if resp_c and resp_c != "response":
            ren_sw["response"] = df[resp_c]
        add_rec("swimmer_plot", 90, "临床随访游泳图", "生存与临床",
                f"检测到患者/个体标识列 '{pat_c}' 与治疗持续时间列 '{dur_c}'，游泳图按个体绘制横条展示随访/治疗时长，并标记缓解与进展事件。",
                {}, {"patient": pat_c, "duration": dur_c}, n_groups=4,
                df_override=ren_sw, data_note="已为患者与时长列匹配标准列名。", notes="个体按疗效分组与时长自动排序，带事件三角/叉号标记与持续箭头。")

    # Paired designs (two conditions, repeated subjects)
    if H["subj_col"] and H["paired_groups_col"]:
        gc_p, y_p = H["paired_groups_col"], (nonneg_cols[0] if nonneg_cols else numeric_cols[0])
        y_cands = [c for c in numeric_cols if c not in (H["subj_col"],)]
        y_p = y_cands[0] if y_cands else numeric_cols[0]
        # only select y that is not a binary indicator or time if possible
        y_p = next((c for c in numeric_cols if c not in prof["binary_columns"] and c != H["surv_time_col"]), y_p)
        ren_pair = df.rename(columns={H["subj_col"]: "subject", gc_p: "group", y_p: "y"}).copy()
        add_rec("paired_boxplot", 91, "配对箱线图（含受试者连线）", "配对比较",
                f"检测到同一个体标识 '{H['subj_col']}' 在两个条件 '{gc_p}' 下重复测量，配对箱线图既展示组间分布又通过灰线连接同一个体的前后变化，并使用配对 Wilcoxon 检验。",
                {"x": "group", "y": "y"}, {"x": gc_p, "y": y_p, "subject": H["subj_col"]},
                n_groups=2, df_override=ren_pair, data_note=f"内部将个体列 '{H['subj_col']}'、分组列 '{gc_p}' 映射为标准配对列。")

    # -------------------------------------------------------------------
    # Generic long-table patterns: groups + numeric values / continuous XY
    # -------------------------------------------------------------------
    group_cols = [g for g in groups_all if g in df.columns]

    # Separate numeric columns that are p-values or pure IDs from measurement values
    measure_cols = [c for c in numeric_cols if c not in prof["binary_columns"] and c not in prof["p_columns"] and c not in reserved_cols]
    # For flow edge tables, flow value is an aggregated link weight (not per-sample continuous measurement)
    if is_flow_edge_table:
        measure_cols = []
    if has_volcano and H["fc_col"]:
        measure_cols = [c for c in measure_cols if c != H["fc_col"]]
    # Note: 0/1 binary columns are treated as grouping/membership indicators, NOT continuous measurements

    # Case A: At least one grouping variable and numeric measurement(s)
    if group_cols and measure_cols:
        g1 = group_cols[0]
        k1 = int(df[g1].nunique(dropna=True))
        y1 = next((m for m in measure_cols if m != g1 and m not in group_cols), None)
        if y1 is None:
            y1 = next((m for m in measure_cols if m != g1), None)
        g2 = group_cols[1] if len(group_cols) > 1 else None
        k2 = int(df[g2].nunique(dropna=True)) if g2 else 0

        # Only add group-comparison recommendations when y1 is a distinct non-group numeric variable
        y1_valid = (y1 is not None and y1 != g1 and y1 not in prof["binary_columns"])
        counts_g1 = df[g1].value_counts() if y1_valid else pd.Series([1])
        min_n_per_g = int(counts_g1.min()) if len(counts_g1) else 0

        # Distribution comparisons (score 80-92 depending on group count)
        if y1_valid and k1 == 2:
            add_rec("ttest_plot", 90 if not has_volcano else 75, "两组独立样本 t 检验箱线图（Welch + 显著性）", "组间比较",
                    f"分类列 '{g1}' 恰有 2 个水平（各组样本量约 {counts_g1.to_dict()}），数值列 '{y1}' 适合用箱线图叠加散点比较分布，并进行双侧 Welch t 检验（Holm 校正）与显著性括号标注。",
                    {"x": g1, "y": y1}, {"x": g1, "y": y1}, n_groups=2,
                    notes="若样本来自配对设计，建议改用 paired_boxplot 或 wilcoxon_plot(paired=True)。")
            add_rec("box_signif", 88, "箱线图叠加显著性检验", "组间比较",
                    f"'{g1}' 分为 2 组，箱线图展示 '{y1}' 的中位数、四分位距与离群点，显著性标记直接标出组间差异。",
                    {"x": g1, "y": y1}, {"x": g1, "y": y1}, n_groups=2)
        elif y1_valid and 3 <= k1 <= 12:
            add_rec("anova_plot", 89, "单因素方差分析箱线图（Tukey HSD 字母标记）", "组间比较",
                    f"分类变量 '{g1}' 有 {k1} 个水平，数值变量 '{y1}' 适合进行单因素方差分析（ANOVA）并以 Tukey HSD 事后检验紧凑字母标记（CLD）展示组间两两差异。",
                    {"x": g1, "y": y1}, {"x": g1, "y": y1}, n_groups=k1,
                    notes="字母相同表示组间无显著差异（α=0.05），不同字母表示存在显著差异。")

        # Violin, raincloud, box-signif, super_boxplot
        add_rec("violin_basic" if k1 >= 2 else "violin_basic", 86 if min_n_per_g >= 5 else 72, "小提琴图（核密度分布对比）", "分布与形态",
                f"'{g1}' 的 {k1} 个分组中 '{y1}' 分布形状可通过小提琴图直观比较（偏态、双峰、拖尾一目了然）" + (f"，每组样本量最小为 {min_n_per_g}，核密度估计较可靠。" if min_n_per_g >= 5 else f"，但部分组样本量较少（最少 {min_n_per_g}），建议结合散点观察原始值。"),
                {"x": g1, "y": y1}, {"x": g1, "y": y1}, n_groups=k1,
                notes="小提琴图对极小样本（n<5）的核密度形状仅供参考。")

        add_rec("raincloud_plot", 84 if min_n_per_g >= 5 else 70, "云雨图（半小提琴 + 箱线 + 雨点）", "分布与形态",
                f"云雨图同时呈现 '{y1}' 在 {k1} 个 '{g1}' 组下的密度云、箱线五数概括与全部原始数据雨点，信息密度高且避免箱线图掩盖分布形态。",
                {"x": g1, "y": y1}, {"x": g1, "y": y1}, n_groups=k1)

        # Grouped bar / stacked if two discrete columns
        if g2 and k2 >= 2 and k2 <= 12:
            add_rec("bar_grouped", 83, "簇状分组条形图（均值 ± SE）", "均值与误差",
                    f"存在两个离散维度：'{g1}'（{k1} 水平）和 '{g2}'（{k2} 水平），适合绘制簇状条形图比较 '{y1}' 的均值及标准误（SE）。",
                    {"x": g1, "group": g2, "y": y1}, {"x": g1, "group": g2, "y": y1}, n_groups=k2)
            add_rec("box_grouped", 81, "簇状分组箱线图", "组间比较",
                    f"两个分类因子 '{g1}' 与 '{g2}' 交叉分组下，簇状箱线图可比较 '{y1}' 在不同亚组中的分布与离散程度。",
                    {"x": g1, "group": g2, "y": y1}, {"x": g1, "group": g2, "y": y1}, n_groups=k2)
            if all(float(C.to_numeric(df[y1]).min()) >= 0 for _ in [0]):
                add_rec("bar_percent", 76, "百分比堆积条形图（组内构成比）", "构成与比例",
                        f"以 '{g1}' 为横轴、'{g2}' 为填充分组展示 '{y1}' 在各组内部的相对构成百分比（100% 归一化）。",
                        {"x": g1, "group": g2, "y": y1}, {"x": g1, "group": g2, "y": y1}, n_groups=k2)

        # Categorical pair -> mosaic / alluvial (count-based) when values look like states
        if g2 and k1 <= 12 and k2 <= 12:
            add_rec("alluvial_plot", 82 if has_hierarchy or k1 <= 6 else 75, "分类冲积图（状态流向）", "流向与构成",
                    f"数据含多个分类字段（如 '{g1}' 与 '{g2}'），冲积图以流带连接不同观测在各分类层级上的状态归属，比计数表更直观展示类别流转与交叉关系。",
                    {"cat_cols": [g1, g2]}, {"categories": [g1, g2]}, n_groups=min(k1, 6))
            add_rec("mosaic_plot", 78, "马赛克列联图", "分类关联",
                    f"'{g1}' 与 '{g2}' 均为分类变量，马赛克图以面积块大小表示列联频数、高度表示条件比例，适合展示两个分类变量的联合分布。",
                    {"x": g1, "group": g2}, {"x": g1, "group": g2}, n_groups=k2)
        # Wide categorical -> Sankey automatic counting (2 or 3 categorical cols)
        obj_cats = [c for c in group_cols if not pd.api.types.is_numeric_dtype(df[c]) and 2 <= df[c].nunique() <= 10]
        if len(obj_cats) >= 2 and not has_sankey_edges:
            n_stage_s = min(len(obj_cats), 3)
            add_rec("sankey_plot", 80, "多阶段分类桑基图（自动统计频次）", "流向与转化",
                    f"数据有 {len(obj_cats)} 个低基数分类列（如 {', '.join(map(str, obj_cats[:3]))}），无需预先汇总边表，系统会自动按相邻阶段交叉频次生成流向并绘制桑基图。",
                    {"max_stages": n_stage_s, "gradient": False}, {"stages": obj_cats[:n_stage_s]}, n_groups=n_stage_s,
                    notes="自动将宽表分类状态计数转化为 Sankey 边表绘制。")

    # Continuous X-Y relationships (>= 2 numeric measurement columns)
    if len(measure_cols) >= 2:
        # choose two numeric cols (avoid p-value cols for y unless intended; pick non-FC or first two)
        clean_num = [c for c in measure_cols if c not in prof["p_columns"]]
        if len(clean_num) < 2:
            clean_num = measure_cols
        # if time column exists and not already selected, prefer it as x for line charts
        nx1, ny1 = clean_num[0], clean_num[1]
        is_wide_like = (len(measure_cols) >= 5)
        t_cand = time_cols_list[0] if time_cols_list else None
        if t_cand in numeric_cols and t_cand not in (H["fc_col"], p_col):
            tx, ty = t_cand, next((c for c in measure_cols if c != t_cand), clean_num[1])
        else:
            tx, ty = nx1, ny1

        gc_xy = next((g for g in groups_all if g not in (tx, ty)), None)
        k_xy = int(df[gc_xy].nunique()) if gc_xy else None

        # scatter base / fit / marginal / bubble
        kw_sc = {"x": nx1, "y": ny1, **({"group": gc_xy} if gc_xy else {})}
        rm_sc = {"x": nx1, "y": ny1, **({"group": gc_xy} if gc_xy else {})}
        if not has_volcano and t_cand is None and not is_wide_like:
            add_rec("scatter_base", 91, "基础分组散点图", "连续变量关系",
                    f"两个连续变量 '{nx1}' 与 '{ny1}' 的基础散点关系" + (f"（按 '{gc_xy}' 着色区分组）" if gc_xy else "") + "，不预设线性关系假设，最直观地呈现数据点分布、离群点与潜在非线性模式。",
                    kw_sc, rm_sc, n_groups=k_xy or 1)
        add_rec("scatter_fit", (65 if is_wide_like else (93 if t_cand is None else 86)) if not has_volcano else 55, "线性拟合散点图（OLS 回归线 + 方程 R²）", "连续变量关系",
                f"包含两个连续数值变量 '{nx1}' 和 '{ny1}'，适合绘制散点图并叠加最小二乘拟合线、95% 置信带与回归方程/R²，探索变量间的线性相关趋势。",
                kw_sc, rm_sc, n_groups=k_xy or 1, palette_kind="categorical",
                notes="若关系非线性，可将 method 设为 'loess' 查看局部加权平滑曲线。")
        add_rec("marginal_plot", 83, "边际分布组合散点图", "连续变量关系",
                f"两个连续变量 '{nx1}' 与 '{ny1}' 除了散点关系外，各自边缘分布也值得关注：边际图在主散点上方和右侧分别拼接密度曲线，一图三看。",
                {"x": nx1, "y": ny1, **({"group": gc_xy} if gc_xy else {})},
                {"x": nx1, "y": ny1, **({"group": gc_xy} if gc_xy else {})}, n_groups=k_xy or 1)

        # Bubble plot if >=3 numeric measurement columns
        if len(clean_num) >= 3:
            sz_c = clean_num[2]
            add_rec("bubble_plot", 82, "三变量气泡图", "连续变量关系",
                    f"存在第 3 个连续数值列 '{sz_c}'，可在 '{nx1}'–'{ny1}' 散点图上额外用气泡大小编码 '{sz_c}'，同时表达三维信息。",
                    {"x": nx1, "y": ny1, "size": sz_c, **({"group": gc_xy} if gc_xy else {})},
                    {"x": nx1, "y": ny1, "size": sz_c, **({"group": gc_xy} if gc_xy else {})}, n_groups=k_xy or 1,
                    palette_kind="categorical")

        # Labeled scatter if label col available
        if label_col and label_col not in (nx1, ny1) and label_col != gc_xy:
            add_rec("scatter_repel", 78, "带防重叠标签的散点图（ggrepel 风格）", "连续变量关系",
                    f"检测到标签/名称列 '{label_col}'，可在 '{nx1}'–'{ny1}' 散点图上为重点观测点添加自动避让引线的文字标注。",
                    {"x": nx1, "y": ny1, "label": label_col}, {"x": nx1, "y": ny1, "label": label_col}, n_groups=k_xy or 1)

        # Time / sequence line charts (when time column or monotonic x present)
        if tx is not None:
            kw_l = {"x": tx, "y": ty, **({"group": gc_xy} if gc_xy and tx != gc_xy else {})}
            add_rec("line_smooth", 84 if t_cand else 72, "趋势平滑折线图（LOESS 局部回归）", "趋势与时间序列",
                    f"检测到排序/时间型横轴 '{tx}' 与响应变量 '{ty}'" + (f"，按 '{gc_xy}' 分组" if gc_xy else "") + "，平滑曲线或分组折线能清晰展示随时间的趋势演变与波动。",
                    kw_l, {"x": tx, "y": ty, **({"group": gc_xy} if gc_xy else {})}, n_groups=k_xy or 1)
            add_rec("area_plot", 76, "时间序列渐变面积图", "趋势与时间序列",
                    f"以 '{tx}' 为时间/序列轴、'{ty}' 为数值轴绘制渐变填充面积图，突出数值累积与起伏幅度。",
                    {"x": tx, "y": ty, "mode": "timeseries"}, {"x": tx, "y": ty}, n_groups=1,
                    palette_kind="sequential")

    # Single numeric variable distributions (histogram & density always useful)
    if measure_cols:
        m1 = measure_cols[0]
        g_dist = group_cols[0] if group_cols and int(df[group_cols[0]].nunique()) <= 8 else None
        kw_h = {"x": m1, **({"group": g_dist} if g_dist else {})}
        add_rec("histogram_plot", 79 if n_rows >= 30 else 68, "直方图（频数分布）", "单变量分布",
                f"数值列 '{m1}'（范围 {prof['column_profiles'][[p['name'] for p in prof['column_profiles']].index(m1)].get('min', 'NA')}–{prof['column_profiles'][[p['name'] for p in prof['column_profiles']].index(m1)].get('max', 'NA')}）可通过直方图观察整体集中趋势、离散范围与偏态。",
                kw_h, {"x": m1, **({"group": g_dist} if g_dist else {})}, n_groups=(int(df[g_dist].nunique()) if g_dist else 1),
                notes="默认 24 个箱宽，可通过 bins 参数调整分组精细度。")
        kw_d = ({"group": g_dist, "y": m1} if g_dist else {"x": m1})
        add_rec("density_plot", 78 if n_rows >= 30 else 66, "核密度估计曲线图（KDE）", "单变量分布",
                f"相比直方图，平滑核密度曲线消除了分箱边界主观性，适合对比 '{m1}' 的分布峰值位置" + (f"及各 '{g_dist}' 组间分布差异。" if g_dist else "。"),
                kw_d, {"x": m1, "group": g_dist}, n_groups=(int(df[g_dist].nunique()) if g_dist else 1))

        # Positive/negative diverging distribution if values span zero and labels exist
        v_m = C.to_numeric(df[m1]).values
        if np.nanmin(v_m) < 0 < np.nanmax(v_m) and (label_col or group_cols):
            x_cat = label_col or group_cols[0]
            add_rec("lollipop_plot", 81 if abs(np.nanmin(v_m)) > 0 and abs(np.nanmax(v_m)) > 0 else 70, "正负分布棒棒糖图", "正负双向指标",
                    f"数值列 '{m1}' 同时包含正负值（跨越 0 参考线），棒棒糖图以细杆+端点圆清晰展示各条目相对 0 的偏离方向与幅度，比柱状图更轻盈。",
                    {"x": x_cat, "y": m1}, {"x": x_cat, "y": m1}, n_groups=2,
                    notes="可按数值降序排序（默认 sort=True）快速定位极值条目。")

    # -------------------------------------------------------------------
    # Multi-numeric matrix patterns: correlation, clustered heatmap, PCA, ordination
    # -------------------------------------------------------------------
    # treat wide numeric measurement columns (excluding fc/p cols when clearly special table) for correlation/PCA/heatmap
    feat_cols = [c for c in numeric_cols if c not in prof["binary_columns"] and c not in reserved_cols and c not in prof["p_columns"]]
    if len(feat_cols) >= 3 and n_rows >= 4:
        g_pca = next((g for g in groups_all if g not in feat_cols and df[g].nunique() >= 2), None)
        ng_pca = int(df[g_pca].nunique()) if g_pca else None

        add_rec("corr_pval_heatmap", (40 if special_structural else (95 if len(measure_cols) >= 5 else (85 if len(feat_cols) <= 25 else 78))), "相关性矩阵热图（含显著性星号）", "相关与多变量",
                f"数据包含 {len(feat_cols)} 个数值变量列，计算列间 Spearman/Pearson 相关系数矩阵并用发散色阶热图展示，标注显著性星号，可快速识别共线性或模块关联。",
                {}, {"variables": feat_cols[:12]}, n_groups=1, palette_kind="diverging",
                notes="对相关系数矩阵自动进行红蓝发散配色（蓝负红正）。")
        # Pass raw numeric observation submatrix so _compute_corr computes exact Spearman r and exact p-values
        raw_sub = df[feat_cols[:14]].apply(lambda col: C.to_numeric(col)).copy()
        raw_sub.columns = [str(c) for c in raw_sub.columns]
        candidates[-1]["_df_override"] = raw_sub
        candidates[-1]["uses_transformed_data"] = True
        candidates[-1]["data_note"] = f"已选取前 {min(len(feat_cols), 14)} 个连续数值列的原始观测数据用于计算 Spearman 相关系数与精确 P 值。"
        # For corr_pval_heatmap, provide P matrix if needed via params or leave default handling; test at render time!

        # Clustered heatmap: if feature matrix is moderate size (not huge volcano/mantel special case) or transpose for sample profiles
        if not (has_volcano and n_rows > 100):
            # limit rows to top variable 30 rows for readability if huge
            use_df = df[feat_cols[:20]].apply(lambda col: C.to_numeric(col)).copy()
            if len(use_df) > 40:
                v_top = use_df.var(axis=1).sort_values(ascending=False).head(30).index
                use_df = use_df.loc[v_top]
            use_df.index = [str(x)[:14] for x in use_df.index]
            add_rec("heatmap_cluster", (42 if special_structural else (83 if len(feat_cols) >= 4 else 72)), "双向层次聚类热图", "相关与多变量",
                    f"含 {len(feat_cols)} 个数值特征列和 {n_rows} 行观测，聚类热图对行和列同时进行层次聚类并添加分组色条，能直观呈现样本/特征分块模式。",
                    {"z_score": "row"}, {"rows": f"{use_df.shape[0]} 个观测行", "cols": list(use_df.columns)[:10]},
                    n_groups=1, palette_kind="diverging", df_override=use_df,
                    data_note="自动选取代表性数值子矩阵（高方差前30行 × 前20数值列）绘制聚类热图。" if n_rows > 40 or len(feat_cols) > 20 else "",
                    notes="默认按行做 Z-score 标准化使不同量纲的特征在热图上可比。")

        # PCA / PCoA / NMDS ordination for >=3 numeric features and >=8 observations
        if n_rows >= 8 and not has_volcano:
            add_rec("pca_plot", (40 if special_structural or is_flow_edge_table else (90 if len(measure_cols) >= 5 else (86 if (g_pca and ng_pca and ng_pca <= 6) else 79))), "主成分分析 PCA 降维散点图", "降维与聚类",
                    f"数据含 {len(feat_cols)} 个数值特征维度和 {n_rows} 个观测样本，PCA 通过 SVD 提取最大方差方向投影到 PC1–PC2 平面，展示样本间整体相似性及分组分离趋势。",
                    {"group": g_pca, "feature_cols": feat_cols} if g_pca else {"feature_cols": feat_cols},
                    {"group": g_pca, "features": feat_cols[:8]}, n_groups=ng_pca or 1,
                    notes="自动对每个特征做均值中心化和标准差标准化（scale=True），图中标注 PC1/PC2 方差解释率与 95% 置信椭圆。")

    # Scatter matrix when 3..7 numeric columns (nice pairwise overview)
    if 3 <= len(measure_cols) <= 8:
        add_rec("scatter_matrix", 76, "散点矩阵图（SPLOM）", "连续变量关系",
                f"数据有 {len(measure_cols)} 个主要数值列，散点矩阵图一次性展示所有两两变量组合散点、对角线密度分布及相关系数，是多变量探索的起点。",
                {}, {"numeric_columns": measure_cols}, n_groups=len(groups_all) if groups_all else 1)

    # -------------------------------------------------------------------
    # Wide multi-numeric columns (same scale measurements across columns) -> melt to long box/bar!
    if len(measure_cols) >= 3 and not has_volcano:
        mm = [float(np.abs(df[m]).mean()) for m in measure_cols[:10]]
        if min(mm) > 0 and (max(mm) / min(mm)) < 4.0:
            use_m = measure_cols[:10]
            mdf, cg, cv, dnote = get_melted(use_m)
            base_s_w = 96 if len(measure_cols) >= 5 else 84
            add_rec("box_basic", base_s_w, "多测量列宽表分组箱线图（自动宽转长）", "宽表多指标比较",
                    f"检测到 {len(use_m)} 个数值测量列（{', '.join(map(str, use_m[:4]))}...）均值尺度相近，推断为同一指标在不同组/样本/重复下的测量列，自动宽表转长表（pivot_longer）后绘制分组箱线图比较各列分布。",
                    {"x": cg, "y": cv}, {"分组列（来自列名）": cg, "数值（各列取值）": cv}, n_groups=len(use_m),
                    df_override=mdf, data_note=dnote)
            add_rec("violin_basic", base_s_w - 2, "多测量列小提琴图（宽表转长）", "宽表多指标比较",
                    f"将 {len(use_m)} 个数值测量列融合为长表后，用小提琴图直观比较 {len(use_m)} 个样本/条件的概率密度分布形态、偏态与峰宽差异。",
                    {"x": cg, "y": cv}, {"分组": cg, "数值": cv}, n_groups=len(use_m),
                    df_override=mdf, data_note=dnote)
            add_rec("box_signif", base_s_w - 5, "多测量列带显著性箱线图（宽转长）", "宽表多指标比较",
                    f"宽表转长表后对各测量列间做两两显著性比较并以紧凑字母/括号标注，适合比较不同批次或处理下的指标水平差异。",
                    {"x": cg, "y": cv}, {"分组": cg, "数值": cv}, n_groups=len(use_m),
                    df_override=mdf, data_note=dnote)

    # -------------------------------------------------------------------
    # Fallback universal suggestions for simple tables (so any table gets >= 3 strong options)
    # -------------------------------------------------------------------
    # Composition bar from a single non-negative categorical+count/value pair
    clean_nonneg_for_bar = [c for c in nonneg_cols if c not in reserved_cols and c not in prof["p_columns"] and c not in prof["binary_columns"]]
    if group_cols and clean_nonneg_for_bar and not is_flow_edge_table:
        gc_n = group_cols[0]
        vc_n = next((c for c in clean_nonneg_for_bar if c != gc_n), clean_nonneg_for_bar[0])
        add_rec("bar_basic", 74, "分类汇总条形图", "基础图形",
                f"以 '{gc_n}' 为横轴分类、非负数值 '{vc_n}' 为高度绘制基础条形图，直观对比各分类的数值大小。",
                {"x": gc_n, "y": vc_n}, {"x": gc_n, "y": vc_n}, n_groups=int(df[gc_n].nunique()))

    # Apply user preference boost if `prefer` string given
    if prefer:
        qp = str(prefer).lower()
        boost_kw_map = {
            "热图": ("heatmap", "corr_", "heat"), "聚类": ("heatmap_cluster", "pca", "nmds", "pcoa", "network_clustered"),
            "火山": ("volcano",), "维恩": ("venn", "upset"), "upset": ("upset",), "生存": ("survival", "swimmer"),
            "森林": ("forest",), "相关": ("corr", "network_corr", "scatter_matrix", "scatter_fit"),
            "分布": ("violin", "box", "density", "histogram", "raincloud", "ridgeline"), "箱线": ("box",),
            "小提琴": ("violin",), "云雨": ("raincloud",), "条形": ("bar", "lollipop", "diverging"), "柱状": ("bar",),
            "折线": ("line_", "area"), "趋势": ("line_", "area", "trajectory"), "散点": ("scatter", "bubble"),
            "桑基": ("sankey",), "冲积": ("alluvial",), "弦": ("chord",), "网络": ("network",), "雷达": ("radar",),
            "树": ("treemap", "sunburst"), "旭日": ("sunburst",), "饼": ("pie",), "词云": ("wordcloud",),
        }
        matched_rids = set()
        for zh_k, prefixes in boost_kw_map.items():
            if zh_k in qp or zh_k.lower() in qp:
                matched_rids.update(prefixes)
        for c in candidates:
            if any(c["recipe_id"].startswith(pfx) or c["recipe_id"] == pfx for pfx in matched_rids):
                c["score"] += 15.0
                c["reason"] = f"（匹配您偏好的图型方向）" + c["reason"]

    # Sort candidates by score desc, deduplicate identical (recipe_id, str(column_mapping)) pairs keeping highest
    candidates.sort(key=lambda c: -c["score"])
    deduped = []
    seen_keys = set()
    for c in candidates:
        k = (c["recipe_id"], str(sorted(c["recipe_kwargs"].items())))
        if k not in seen_keys:
            seen_keys.add(k)
            c["score"] = round(c["score"], 1)
            deduped.append(c)
    for i, c in enumerate(deduped, 1):
        c["rank"] = i
    return deduped[:max(top_k, 1)]


# ---------------------------------------------------------------------------
# Render suggestions to actual figures + reports
# ---------------------------------------------------------------------------

def _select_diverse(recs: List[Dict[str, Any]], top_k: int, max_per_category: int = 2) -> List[Dict[str, Any]]:
    """Select up to top_k recommendations balancing distinct recipe types and plot categories."""
    chosen: List[Dict[str, Any]] = []
    used_recipes = set()
    cat_counts: Dict[str, int] = {}
    # Pass 1: strict diversity (unique recipe, category cap)
    for c in recs:
        if len(chosen) >= top_k:
            break
        rid = c["recipe_id"]
        cat = c["category"]
        if rid in used_recipes or cat_counts.get(cat, 0) >= max_per_category:
            continue
        chosen.append(c)
        used_recipes.add(rid)
        cat_counts[cat] = cat_counts.get(cat, 0) + 1
    # Pass 2: fill remaining slots if unique recipes ran out (allow new recipes regardless of category cap, then any)
    if len(chosen) < top_k:
        for c in recs:
            if len(chosen) >= top_k:
                break
            if c["recipe_id"] in used_recipes:
                continue
            chosen.append(c)
            used_recipes.add(c["recipe_id"])
    return chosen


def suggest_and_plot(data, out_dir, top_k: int = 6, palette=None, colorblind_safe: bool = False,
                     prefer: Optional[str] = None, formats: Sequence[str] = ("pdf", "png"),
                     dpi: int = 300) -> Dict[str, Any]:
    """Profile data, recommend plots with palettes, and ACTUALLY draw them + write reports.

    Automatically substitutes fallback candidates if any candidate fails on the user's specific values,
    guaranteeing up to `top_k` rendered figures (as long as data can support that many plot types).
    """
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    df = C.load_table(data)

    prof = profile_data(df)
    # Drop non-serializable DataFrame from profile dict when returning
    prof_public = {k: v for k, v in prof.items() if not k.startswith("_")}

    # Pull a large pool of candidates so fallback substitutions are available
    pool = suggest_plots(df, top_k=40, palette=palette, colorblind_safe=colorblind_safe, prefer=prefer)
    # Preserve score-descending order while giving a soft preference to category diversity:
    # Pass 1 walks pool in score order keeping categories with < 2 picks; Pass 2 walks ALL remaining pool in original score order.
    chosen_pass1: List[Dict[str, Any]] = []
    _pcats: Dict[str, int] = {}
    _pidx = set()
    for _i, _c in enumerate(pool):
        if len(chosen_pass1) >= top_k:
            break
        _cat = _c["category"]
        if _pcats.get(_cat, 0) >= 2:
            continue
        chosen_pass1.append(_c)
        _pcats[_cat] = _pcats.get(_cat, 0) + 1
        _pidx.add(_i)
    ordered_plan = chosen_pass1 + [_c for _i, _c in enumerate(pool) if _i not in _pidx]

    rendered: List[Dict[str, Any]] = []
    attempts_log: List[Dict[str, str]] = []
    used_recipe_counts: Dict[str, int] = {}
    used_variant_keys = set()

    for cand in ordered_plan:
        if len(rendered) >= top_k:
            break
        rid = cand["recipe_id"]
        vkey = (rid, repr(sorted(cand["recipe_kwargs"].items())))
        if vkey in used_variant_keys:
            continue
        if used_recipe_counts.get(rid, 0) >= 2:
            continue
        idx_n = len(rendered) + 1
        safe_name = f"rec_{idx_n:02d}_{rid}"
        stem = out_root / safe_name
        plot_df = cand["_df_override"] if cand["uses_transformed_data"] else df
        # Choose palette argument appropriate for plot type:
        ps = cand["palette_suggestion"]
        pal_arg = P.normalize_palette_name(ps["name"]) if not ps["name"].startswith("scico_") else ps["name"]
        # For heatmaps (diverging) 'RdBu_r' / 'scico_vik' work directly via get_colormap
        rkw = dict(cand["recipe_kwargs"])
        # Handle diverging_bar explicitly with semantic Up/Down colors (pos_color/neg_color) rather than generic palette
        if rid == "diverging_bar":
            rkw.setdefault("pos_color", "#E64B35")
            rkw.setdefault("neg_color", "#3C5488")
            pal_arg_override = None
        else:
            pal_arg_override = None
        try:
            res = plotter.plot_recipe(
                rid, data=plot_df, out=str(stem), formats=formats, dpi=dpi,
                palette=("RdBu_r" if (rid in ("corr_pval_heatmap", "heatmap_cluster") and palette is None) else (None if rid == "diverging_bar" else pal_arg)), title=None, close=True, return_fig=False,
                fill_defaults=False, **rkw,
            )
            # Verify output files exist
            files_ok = {k: v for k, v in (res.get("files") or {}).items() if Path(v).exists()}
            if not files_ok:
                raise RuntimeError("No output image files were written.")

            item_out = {
                "render_index": idx_n,
                "recipe_id": rid,
                "title_zh": cand["title_zh"],
                "category": cand["category"],
                "match_score": cand["score"],
                "reason": cand["reason"],
                "column_mapping": cand["column_mapping"],
                "recipe_kwargs_used": rkw,
                "data_preprocessing_note": cand.get("data_note", ""),
                "uses_transformed_data": cand.get("uses_transformed_data", False),
                "palette": {
                    "name": ps["name"], "kind": ps["kind"], "colors_hex": ps["colors"],
                    "rationale": ps["rationale"], "citation": ps.get("citation"), "url": ps.get("url"),
                    "alternatives": ps.get("alternatives", []),
                },
                "book_reference": cand.get("book_reference", []),
                "statistical_notes": cand.get("notes", ""),
                "files": files_ok,
                "status": "rendered",
            }
            if rid in ("corr_pval_heatmap", "heatmap_cluster") and palette is None:
                cm_obj = C.get_colormap("RdBu_r", "diverging")
                div_hex = [C.rgb_to_hex(np.array(cm_obj(float(x))[:3])) for x in np.linspace(0.0, 1.0, 7)]
                item_out["palette"] = {
                    "name": "RdBu_r", "kind": "diverging", "colors_hex": div_hex,
                    "rationale": "红-白-蓝经典双向发散色阶（RdBu_r 反转版：深蓝代表负向/下调，纯白代表中性 0，深红代表正向/上调），色盲友好且与期刊相关热图惯例一致。",
                    "citation": "ColorBrewer 2.0 (Harrower & Brewer, 2003)", "url": None,
                    "alternatives": [{"name": "scico_vik", "colors": P.get_colors(7, "scico_vik", kind="diverging"), "label": "scico 科学色盲安全发散 vik"},
                                     {"name": "RdBu", "colors": div_hex[::-1], "label": "RdBu 正向红蓝发散（不反转）"}],
                }
            rendered.append(item_out)
            used_variant_keys.add(vkey)
            used_recipe_counts[rid] = used_recipe_counts.get(rid, 0) + 1
        except Exception as e:
            attempts_log.append({"recipe_id": rid, "status": "skipped_fallback", "error": f"{type(e).__name__}: {str(e)[:220]}"})
            continue

    # Build Markdown report (human-readable, clean, complete)
    md_lines: List[str] = []
    md_lines.append("# sci-plot 数据画像、图型推荐与配色报告\n")
    md_lines.append(f"- **数据规模**：{prof['n_rows']} 行 × {prof['n_cols']} 列")
    md_lines.append(f"- **数值列（{len(prof['numeric_columns'])}）**：{', '.join(map(str, prof['numeric_columns'][:20])) or '无'}")
    md_lines.append(f"- **分类/分组候选列（{len(prof['group_candidates'])}）**：{', '.join(f'{c} ({df[c].nunique()} 水平)' for c in prof['group_candidates'][:12]) or '无'}")
    if prof["string_label_columns"]:
        md_lines.append(f"- **标签/标识列**：{', '.join(map(str, prof['string_label_columns'][:8]))}")
    md_lines.append("\n## 一、自动识别的数据结构特征\n")
    if prof["patterns"]:
        for p in prof["patterns"]:
            md_lines.append(f"- **{p['type']}**：{p['desc']}")
    else:
        md_lines.append("- 常规通用表格结构（数值变量 + 分类变量/标识列），已按变量类型组合推荐适用图型。")

    md_lines.append(f"\n## 二、实画出图结果（共成功绘制 {len(rendered)} 幅）\n")
    md_lines.append("> 所有 PDF 均采用 `pdf.fonttype=42` 导出，文字为 Adobe Illustrator 可编辑文本对象（非轮廓路径）；PNG 为 300 dpi 高清位图。\n")

    for it in rendered:
        md_lines.append(f"### 推荐 {it['render_index']}：{it['title_zh']}（`{it['recipe_id']}`）\n")
        md_lines.append(f"- **推荐理由**：{it['reason']}")
        if it["data_preprocessing_note"]:
            md_lines.append(f"- **数据预处理**：{it['data_preprocessing_note']}")
        # Column mapping list
        cmap_str = "；".join(f"`{k}` → `{v}`" for k, v in it["column_mapping"].items() if v is not None)
        md_lines.append(f"- **列映射**：{cmap_str}")
        pal = it["palette"]
        hex_str = " ".join(pal["colors_hex"][:10])
        md_lines.append(f"- **配色方案**：**{pal['name']}**（{pal['kind']}） → `{hex_str}`")
        md_lines.append(f"  - 配色理由：{pal['rationale']}")
        if len(pal["colors_hex"]) <= 10:
            # show simple hex color codes clearly
            pass
        if pal.get("citation"):
            md_lines.append(f"  - 文献出处：{pal['citation']}" + (f"（[公众号配色解析]({pal['url']})）" if pal.get("url") else ""))
        if pal.get("alternatives"):
            alts = "；".join(f"`{a['name']}` ({', '.join(a['colors'][:4])})" for a in pal["alternatives"][:2])
            md_lines.append(f"  - 备选色板：{alts}")
        if it["book_reference"]:
            md_lines.append(f"- **书中对应图参考**：{'、'.join(it['book_reference'])}")
        if it["statistical_notes"]:
            md_lines.append(f"- **注意与前提**：{it['statistical_notes']}")
        fl = it["files"]
        md_lines.append(f"- **输出文件**：" + "，".join(f"{k.upper()}: `{Path(v).name}`" for k, v in fl.items()))
        if "png" in fl:
            # relative link for Markdown preview
            rel_png = Path(fl["png"]).name
            md_lines.append(f"\n![{it['title_zh']}]({rel_png})\n")

    if attempts_log:
        md_lines.append("\n## 附：已自动跳过的候选（回退到其它更合适图型）\n")
        for al in attempts_log:
            md_lines.append(f"- `{al['recipe_id']}`：{al['error']}")

    report_md_path = out_root / "recommendation_report.md"
    report_md_path.write_text("\n".join(md_lines), encoding="utf-8")

    # Build compact catalog of all suggested chart types (deduplicated by recipe_id for user browsing)
    all_cat: List[Dict[str, Any]] = []
    _seen_r = set()
    for c in pool:
        if c["recipe_id"] in _seen_r:
            continue
        _seen_r.add(c["recipe_id"])
        all_cat.append({
            "recipe_id": c["recipe_id"], "title_zh": c["title_zh"], "category": c["category"],
            "score": c["score"], "reason": c["reason"], "column_mapping": c["column_mapping"],
            "recipe_kwargs": c["recipe_kwargs"], "palette_name": c["palette_suggestion"]["name"],
            "palette_hex": c["palette_suggestion"]["colors"],
        })
    other_options = [c for c in all_cat if c["recipe_id"] not in {r["recipe_id"] for r in rendered}]
    if other_options:
        md_lines.append("\n## 三、该数据其它可选图型清单（可指定图型或 recipe_id 直接绘制）\n")
        md_lines.append("以下图型同样适配这份数据的结构，已在 `recommendation_report.json` 中附上精确的调用参数 `recipe_kwargs`：\n")
        md_lines.append("| 序号 | 图型 | recipe_id | 推荐理由摘要 | 推荐配色 |")
        md_lines.append("|---|---|---|---|---|")
        for oi, oc in enumerate(other_options, 1):
            md_lines.append(f"| {oi} | {oc['title_zh']} | `{oc['recipe_id']}` | {oc['reason'][:58]}… | `{oc['palette_name']}` |")
    md_lines.insert(13, f"> **图数说明**：系统按数据特征、统计适用性与类别多样性排序推荐，最多展示 {top_k} 幅实画结果；若候选不足 {top_k} 个统计上合适的图型，已自动剔除不合适的外行候选而绝不强行凑数。")

    report_json = {
        "profile": prof_public,
        "n_requested": top_k,
        "n_rendered": len(rendered),
        "rendered_plots": rendered,
        "all_suggested_types": all_cat,
        "other_options": other_options,
        "fallback_skipped": attempts_log,
        "report_markdown": str(report_md_path),
    }
    report_json_path = out_root / "recommendation_report.json"
    import json as _json
    report_json_path.write_text(_json.dumps(report_json, ensure_ascii=False, indent=2), encoding="utf-8")
    report_json["report_json"] = str(report_json_path)
    return report_json
