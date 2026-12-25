# -*- coding: utf-8 -*-
"""Registry of all public plotting recipe functions (168 functions) plus keyword routing.

Recipe IDs are the exact Python function names in the recipes_* modules.
"""
from __future__ import annotations

import importlib
import inspect
from typing import Any, Callable, Dict, List, Optional

from . import common as C

C.apply_style()

MODULE_NAMES = [
    "recipes_basic",
    "recipes_stats",
    "recipes_heatmaps",
    "recipes_advanced",
    "recipes_composite",
    "recipes_custom",
]

# Non-plotting helpers that live alongside recipes in the modules (never registered as recipes)
HELPER_NAMES = {
    "get_demo", "draw_strip", "loess_predict", "ols_stats", "format_equation", "ellipse_95",
    "format_p_short", "beeswarm_positions", "rgb_mix_white", "logrank_test", "params_get_value",
    "y_or_default", "compute_sankey_layout", "draw_sankey_on_ax", "palette_not_set", "alpha_dark",
}

_FAMILY_LABELS = {
    "recipes_basic": "基础几何与 ggplot2 系统 (Ch4–6, 8)",
    "recipes_stats": "统计检验、降维生存与集合图 (Ch7, 9)",
    "recipes_heatmaps": "热图与相关性热图系列 (Ch9)",
    "recipes_advanced": "进阶分布、面积、条形与云雨图 (Ch9)",
    "recipes_composite": "桑基、层级、词云、生信示意与表格雷达 (Ch3, 6, 9)",
    "recipes_custom": "第10章个性化与复杂组合图 (Ch10)",
}

_CACHE: Optional[Dict[str, Callable]] = None
_INFO_CACHE: Optional[Dict[str, Dict[str, Any]]] = None


def _build():
    global _CACHE, _INFO_CACHE
    if _CACHE is not None:
        return
    reg: Dict[str, Callable] = {}
    info: Dict[str, Dict[str, Any]] = {}
    for mname in MODULE_NAMES:
        mod = importlib.import_module(f"{__package__}.{mname}")
        for name, obj in vars(mod).items():
            if name.startswith("_") or name in HELPER_NAMES:
                continue
            if callable(obj) and inspect.isfunction(obj) and obj.__module__ == mod.__name__:
                reg[name] = obj
                doc = (inspect.getdoc(obj) or "").strip().split("\n")[0]
                params = []
                has_varkw = False
                for pn, p in inspect.signature(obj).parameters.items():
                    if p.kind == inspect.Parameter.VAR_KEYWORD:
                        has_varkw = True
                    elif pn != "self":
                        params.append(pn)
                info[name] = {
                    "recipe_id": name,
                    "module": mname,
                    "family": _FAMILY_LABELS.get(mname, mname),
                    "summary": doc,
                    "params": params,
                    "has_var_kw": has_varkw,
                }
    _CACHE = reg
    _INFO_CACHE = info


# Chinese & English keyword -> canonical recipe_id mapping (for natural-language recipe lookup)
KEYWORD_MAP = {
    # scatter & line
    "散点图": "scatter_base", "scatter": "scatter_base", "基础散点图": "scatter_base",
    "拟合散点图": "scatter_fit", "回归散点图": "scatter_model_eq", "带置信区间散点图": "scatter_ci",
    "边际分布图": "marginal_plot", "marginal": "marginal_plot", "边际图": "marginal_plot",
    "密度散点图": "density_scatter", "散点密度图": "density_scatter", "density_scatter": "density_scatter",
    "气泡图": "bubble_plot", "bubble": "bubble_plot", "堆砌气泡图": "packed_bubble", "圆堆积": "packed_bubble",
    "蜂群图": "beeswarm_plot", "蜂群点图": "beeswarm_plot", "beeswarm": "beeswarm_plot",
    "散点矩阵": "scatter_matrix", "矩阵散点图": "scatter_matrix", "pairs": "scatter_matrix",
    "极坐标散点图": "polar_scatter", "区域缩放散点图": "scatter_zoom",
    "折线图": "line_base", "line": "line_base", "平滑曲线": "line_smooth", "区间带折线": "line_ribbon",
    "时间序列": "area_plot", "轨迹图": "trajectory_plot", "轨迹点图": "trajectory_plot",
    # bars / bars complex
    "条形图": "bar_basic", "柱状图": "bar_basic", "bar": "bar_basic",
    "堆积条形图": "bar_stacked", "堆砌条形图": "bar_stacked", "百分比堆积条形图": "bar_percent",
    "簇状条形图": "bar_grouped", "分组条形图": "bar_grouped", "棒棒糖图": "lollipop_plot", "lollipop": "lollipop_plot",
    "哑铃图": "dumbbell_plot", "dumbbell": "dumbbell_plot", "个性化哑铃图": "custom_dumbbell",
    "凹凸图": "bump_plot", "排名变化图": "bump_plot", "bump": "bump_plot",
    "正负条形图": "diverging_bar", "发散条形图": "diverging_bar", "条形图截断": "bar_broken_axis",
    "南丁格尔图": "nightingale", "玫瑰图": "nightingale", "coxcomb": "nightingale",
    "径向条形图": "radial_bar", "环状柱状图": "ring_bar", "人口金字塔": "population_pyramid", "金字塔图": "population_pyramid",
    "圆角堆叠柱状图": "rounded_stacked_bar", "聚类堆叠柱状图": "clustered_stacked_bar",
    # distribution / box / violin / raincloud
    "箱线图": "box_basic", "boxplot": "box_basic", "box": "box_basic",
    "显著性箱线图": "box_signif", "配对箱线图": "paired_boxplot", "全能箱线图": "super_boxplot",
    "小提琴图": "violin_basic", "violin": "violin_basic", "分裂小提琴图": "split_violin",
    "分面小提琴图": "violin_facet", "云雨图": "raincloud_plot", "raincloud": "raincloud_plot",
    "配对云雨图": "paired_raincloud", "山脊图": "ridgeline_plot", "ridgeline": "ridgeline_plot", "joyplot": "ridgeline_plot",
    "直方图": "histogram_plot", "histogram": "histogram_plot", "密度图": "density_plot", "density": "density_plot",
    "饼图": "pie_basic", "pie": "pie_basic", "甜甜圈图": "pie_donut", "环形饼图": "pie_donut", "donut": "pie_donut",
    # stats / clinical / omics signatures
    "t检验": "ttest_plot", "ttest": "ttest_plot", "wilcoxon": "wilcoxon_plot", "秩和检验": "wilcoxon_plot",
    "方差分析": "anova_plot", "anova": "anova_plot", "PCA": "pca_plot", "pca": "pca_plot",
    "PCoA": "pcoa_plot", "pcoa": "pcoa_plot", "NMDS": "nmds_plot", "nmds": "nmds_plot",
    "生存曲线": "survival_km", "KM曲线": "survival_km", "kaplan": "survival_km", "survival": "survival_km",
    "森林图": "forest_plot", "forest": "forest_plot", "游泳图": "swimmer_plot", "swimmer": "swimmer_plot",
    "火山图": "volcano_plot", "volcano": "volcano_plot", "多组火山图": "multi_volcano",
    "曼哈顿图": "manhattan_plot", "manhattan": "manhattan_plot", "四象限图": "bivariate_quadrant",
    # venn / sets
    "维恩图": "venn_plot", "韦恩图": "venn_plot", "venn": "venn_plot",
    "比例维恩图": "venn_proportional", "upset图": "upset_plot", "Upset": "upset_plot", "upset": "upset_plot", "维恩点图": "upset_plot",
    # heatmaps & correlation
    "热图": "heatmap_basic", "heatmap": "heatmap_basic", "基础热图": "heatmap_basic",
    "聚类热图": "heatmap_cluster", "注释热图": "heatmap_annotated", "气泡热图": "bubble_heatmap",
    "环形热图": "ring_heatmap", "环状热图": "ring_heatmap", "3D热图": "heatmap_3d",
    "相关热图": "corr_pval_heatmap", "相关性热图": "corr_pval_heatmap", "饼状热图": "corr_pie_heatmap",
    "极坐标热图": "polar_heatmap", "离散热图": "discrete_heatmap", "Mantel": "mantel_plot", "mantel": "mantel_plot",
    "对角热图": "diagonal_heat_tri",
    # flows / hierarchy / networks
    "桑基图": "sankey_plot", "桑基": "sankey_plot", "sankey": "sankey_plot", "组合桑基图": "combo_sankey",
    "冲积图": "alluvial_plot", "alluvial": "alluvial_plot", "和弦图": "chord_plot", "弦图": "chord_plot", "chord": "chord_plot",
    "Circos": "circos_plot", "circos": "circos_plot", "圈图": "circos_plot",
    "矩形树图": "treemap_plot", "矩形树状图": "treemap_plot", "treemap": "treemap_plot",
    "旭日图": "sunburst_plot", "sunburst": "sunburst_plot",
    "树状热力组合图": "composite_tree_dot_bar", "网络图": "network_nodelink", "network": "network_nodelink",
    "相关网络": "network_corr", "模块网络": "network_module", "聚类网络": "network_clustered",
    # bio / misc
    "三元相图": "ternary_plot", "三元图": "ternary_plot", "ternary": "ternary_plot",
    "马赛克图": "mosaic_plot", "mosaic": "mosaic_plot", "Voronoi": "voronoi_plot", "voronoi": "voronoi_plot",
    "华夫图": "waffle_plot", "waffle": "waffle_plot", "词云": "wordcloud_plot", "词云图": "wordcloud_plot", "wordcloud": "wordcloud_plot",
    "基因结构": "gene_structure", "质粒": "plasmid_map", "质粒图谱": "plasmid_map", "流程图": "flowchart_plot", "flowchart": "flowchart_plot",
    "生物群系": "whittaker_plot", "Whittaker": "whittaker_plot", "雷达图": "radar_plot", "radar": "radar_plot",
    "表格图": "table_plot", "table": "table_plot", "面积图": "area_plot", "地平线图": "horizon_plot",
    "拼图": "combo_patchwork", "patchwork": "combo_patchwork", "双Y轴图": "dual_axis_plot",
}


def _normalize_key(s: str) -> str:
    return "".join(ch.lower() for ch in str(s) if ch.isalnum() or '一' <= ch <= '鿿')


_NORM_KEYWORD_CACHE: Optional[Dict[str, str]] = None


def get_recipe(name: str) -> Callable:
    """Resolve a recipe function by exact recipe_id, case-insensitive name, or Chinese/English alias keyword."""
    _build()
    assert _CACHE is not None
    if not isinstance(name, str):
        raise TypeError("recipe name must be a string")
    if name in _CACHE:
        return _CACHE[name]
    low = name.strip().lower()
    for k, v in _CACHE.items():
        if k.lower() == low:
            return v
    # direct keyword map (exact or substring longest match)
    global _NORM_KEYWORD_CACHE
    if _NORM_KEYWORD_CACHE is None:
        _NORM_KEYWORD_CACHE = {_normalize_key(k): v for k, v in KEYWORD_MAP.items() if _normalize_key(k)}
    nk = _normalize_key(name)
    if nk in _NORM_KEYWORD_CACHE and _NORM_KEYWORD_CACHE[nk] in _CACHE:
        return _CACHE[_NORM_KEYWORD_CACHE[nk]]
    # substring match on keywords (longest normalized keyword wins)
    cands = [(len(nkk), v) for nkk, v in _NORM_KEYWORD_CACHE.items() if nkk and (nkk in nk or nk in nkk) and v in _CACHE]
    if cands:
        cands.sort(key=lambda x: -x[0])
        return _CACHE[cands[0][1]]
    raise KeyError(f"Unknown recipe '{name}'. Use list_recipes() to list all {len(_CACHE)} recipes.")


def resolve_recipe_id(name: str) -> str:
    fn = get_recipe(name)
    return fn.__name__


def list_recipes(family: Optional[str] = None) -> List[str]:
    _build()
    assert _INFO_CACHE is not None
    names = sorted(_INFO_CACHE.keys())
    if family:
        names = [n for n in names if family in _INFO_CACHE[n]["module"] or family in _INFO_CACHE[n]["family"]]
    return names


def recipe_info(name: str) -> Dict[str, Any]:
    _build()
    rid = resolve_recipe_id(name)
    assert _INFO_CACHE is not None
    return dict(_INFO_CACHE[rid])


def all_recipe_info() -> List[Dict[str, Any]]:
    _build()
    assert _INFO_CACHE is not None
    return [_INFO_CACHE[k] for k in sorted(_INFO_CACHE.keys())]


def keyword_route(query: str) -> List[Dict[str, Any]]:
    """Return candidate recipes whose Chinese keyword or name best matches query (for natural language requests)."""
    _build()
    assert _CACHE is not None and _INFO_CACHE is not None
    qn = _normalize_key(query)
    scored = []
    seen_rids = set()
    # score keyword matches
    kw_scores: Dict[str, int] = {}
    for k, rid in KEYWORD_MAP.items():
        kn = _normalize_key(k)
        if not kn or rid not in _CACHE:
            continue
        s = 0
        if kn == qn:
            s = 100
        elif kn in qn:
            s = 40 + len(kn)
        elif qn in kn:
            s = 20 + len(qn)
        if s > kw_scores.get(rid, 0):
            kw_scores[rid] = s
    for rid, s in kw_scores.items():
        scored.append((s, rid))
    # also name token match
    q_ascii = "".join(ch for ch in query.lower() if ch.isalnum() or ch in "_ -").strip()
    for rid in _CACHE:
        if q_ascii and len(q_ascii) >= 4 and q_ascii in rid.lower():
            scored.append((30 + len(q_ascii), rid))
    scored.sort(key=lambda t: (-t[0], t[1]))
    out = []
    for s, rid in scored:
        if rid not in seen_rids:
            seen_rids.add(rid)
            out.append(recipe_info(rid))
    return out
