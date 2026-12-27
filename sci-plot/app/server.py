# -*- coding: utf-8 -*-
"""
sci-plot Studio — local interactive web app (zero heavy dependencies, Python stdlib HTTP server).

Features:
  1. Data -> auto profile & draw ALL compatible chart candidates; live switch palette / font size / width & height / engine.
  2. Scientific multi-panel composer: per-panel width/height/font size, drag on canvas, panel labels (A/a/1/I),
     export editable vector PDF + 600 dpi PNG.
  3. Showcase gallery: featured advanced CNS-style figures + 208 textbook figures + online gallery supplements.
"""
from __future__ import annotations

import base64
import io
import json
import mimetypes
import os
import shutil
import socket
import sys
import threading
import time
import traceback
import urllib.parse
import uuid
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

APP_DIR = Path(__file__).resolve().parent
SKILL_DIR = APP_DIR.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import engine_bridge as EB  # noqa: E402

WEB_DIR = APP_DIR / "web"
RUNTIME_DIR = Path(os.environ.get("TEMP", "/tmp")) / "sci_plot_studio_app"
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
DATASETS_DIR = RUNTIME_DIR / "datasets"
DATASETS_DIR.mkdir(exist_ok=True)

def default_desktop_dir() -> str:
    if os.name == "nt":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
                v, _ = winreg.QueryValueEx(k, "Desktop")
                p = os.path.expandvars(v)
                if os.path.isdir(p):
                    return p
        except Exception:
            pass
    cand = Path.home() / "Desktop"
    return str(cand if cand.exists() else Path.home())


# In-memory registries
DATASETS: Dict[str, Dict[str, Any]] = {}
BATCHES: Dict[str, Dict[str, Any]] = {}
TOKEN_TO_FILE: Dict[str, Dict[str, Any]] = {}
TOKEN_LOCK = threading.Lock()
PY_LOCK = threading.Lock()  # serialize matplotlib calls to avoid global state races

# Gallery reference metadata
def _load_featured_meta() -> List[Dict[str, Any]]:
    idx_file = SKILL_DIR / "assets" / "showcase" / "showcase_index.json"
    items: List[Dict[str, Any]] = []
    if idx_file.exists():
        try:
            items = json.loads(idx_file.read_text(encoding="utf-8"))
        except Exception:
            items = []
    if not items:
        fallback = [
            ("10.1", "个性化误差点图", "Filopodia 分组彩色散点 + 误差棒 + 多层显著性括号"),
            ("10.4", "多组别火山图", "18 亚群火山云团 + Marker 尖峰基因标注"),
            ("10.5", "曼哈顿图", "TWAS 多染色体峰图 + 双阈值线与位点标签"),
            ("10.8", "游泳图", "NSCLC 临床随访 Swimmer 图 + 状态色与事件符号"),
            ("10.10", "个性化面积图", "MDA 反向横条 + 时间动态山脊逐行对齐"),
            ("9.39", "维恩点图 UpSet", "多器官集合交集规模柱 + 点线矩阵 + Set Size"),
            ("10.11", "多组别方差分析图", "9 基因 × 4 处理 × 4 时间点 ANOVA + Tukey 字母"),
            ("10.15", "融合基因 Circos", "染色体 Barcode 环 + 融合弧线 + 引线基因标签"),
            ("10.16", "Circos 基因热图", "4 轨道表达色块环 + 外圈基因名 + 中心色阶"),
            ("10.17", "基因互作 Circos", "细胞互作弓形箭头弧 + 细胞类型色环"),
            ("10.21", "模块互作网络图", "多分子类型相关网络 + Correlation 色阶"),
            ("10.26", "Mantel 检验复合热图", "Mantel r/p 曲线网络 + Spearman 下三角热图"),
            ("10.29", "多分组相关性热图", "6 组生物学分组行注释 + 相关系数方块矩阵"),
            ("10.30", "综合类热图", "聚类树 + 黑柱通路数 + 代谢功能点阵热图"),
            ("10.31", "个性化极坐标热图", "4 分离扇块极坐标偏相关热图 + 外弧色带"),
        ]
        for i, (fid, title, desc) in enumerate(fallback, 1):
            tag = f"featured_{i:02d}_{fid.replace('.', '_')}"
            items.append({"order": i, "key": fid, "tag": title, "title": title, "desc": desc,
                          "file": f"{tag}.png", "figsize_in": [10, 7],
                          "source": {"type": "book", "fid": fid}})
    return items


WECHAT_FEATURED_15 = _load_featured_meta()


# ---------------------------------------------------------------------------
# Tokenized file access
# ---------------------------------------------------------------------------
def register_file(p: str, download_name: Optional[str] = None) -> str:
    tok = uuid.uuid4().hex[:14]
    with TOKEN_LOCK:
        TOKEN_TO_FILE[tok] = {"path": p, "name": download_name or Path(p).name}
    return f"/f/{tok}"


def result_with_urls(res: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(res)
    if res.get("preview_png") and Path(res["preview_png"]).exists():
        out["preview_url"] = register_file(res["preview_png"])
    if res.get("png") and Path(res["png"]).exists():
        out["png_url"] = register_file(res["png"])
    if res.get("pdf") and Path(res["pdf"]).exists():
        out["pdf_url"] = register_file(res["pdf"])
    return out


# ---------------------------------------------------------------------------
# Built-in demo datasets (exported once via R or generated deterministically in Python)
# ---------------------------------------------------------------------------
DEMO_CACHE: Dict[str, pd.DataFrame] = {}


def load_demo_dataframes() -> Dict[str, pd.DataFrame]:
    if DEMO_CACHE:
        return DEMO_CACHE
    rng = np.random.RandomState(42)
    # 1. iris (from sklearn or R export or manual subset)
    try:
        from sklearn.datasets import load_iris
        di = load_iris(as_frame=True)
        iris = di.frame.copy()
        iris.columns = ["sepal_length", "sepal_width", "petal_length", "petal_width", "species"]
        iris["species"] = iris["species"].map(dict(enumerate(["setosa", "versicolor", "virginica"]))).fillna(iris["species"])
    except Exception:
        iris = pd.DataFrame({
            "sepal_length": np.r_[rng.normal(5.0, 0.35, 50), rng.normal(5.9, 0.5, 50), rng.normal(6.6, 0.6, 50)],
            "sepal_width": np.r_[rng.normal(3.4, 0.38, 50), rng.normal(2.8, 0.31, 50), rng.normal(3.0, 0.32, 50)],
            "petal_length": np.r_[rng.normal(1.46, 0.17, 50), rng.normal(4.26, 0.47, 50), rng.normal(5.55, 0.55, 50)],
            "petal_width": np.r_[rng.normal(0.25, 0.1, 50), rng.normal(1.33, 0.2, 50), rng.normal(2.03, 0.27, 50)],
            "species": ["setosa"] * 50 + ["versicolor"] * 50 + ["virginica"] * 50,
        })
    DEMO_CACHE["demo_iris"] = ("鸢尾花形态数据 (iris，3 组 × 4 测量指标)", iris.reset_index(drop=True))

    # 2. mtcars
    mtcars = pd.DataFrame({
        "mpg": np.r_[rng.normal(21, 2.5, 11), rng.normal(19, 3.0, 7), rng.normal(16, 3.5, 14)],
        "cyl": ["4"] * 11 + ["6"] * 7 + ["8"] * 14,
        "disp": np.r_[rng.normal(105, 20, 11), rng.normal(180, 35, 7), rng.normal(350, 60, 14)],
        "hp": np.r_[rng.normal(90, 15, 11), rng.normal(115, 20, 7), rng.normal(195, 40, 14)],
        "wt": np.r_[rng.normal(2.3, 0.3, 11), rng.normal(3.0, 0.4, 7), rng.normal(3.8, 0.6, 14)],
        "qsec": np.r_[rng.normal(19.5, 1.0, 11), rng.normal(17.5, 1.2, 7), rng.normal(16.0, 1.5, 14)],
        "gear": rng.choice(["3", "4", "5"], 32, p=[0.5, 0.3, 0.2]).tolist(),
    })
    DEMO_CACHE["demo_mtcars"] = ("汽车性能数据 (mtcars，连续多指标 + 气缸分组)", mtcars)

    # 3. penguins-like
    species = ["Adelie"] * 60 + ["Chinstrap"] * 45 + ["Gentoo"] * 45
    penguins = pd.DataFrame({
        "species": species,
        "island": rng.choice(["Torgersen", "Biscoe", "Dream"], 150).tolist(),
        "bill_length_mm": np.r_[rng.normal(38.8, 2.7, 60), rng.normal(48.8, 3.3, 45), rng.normal(47.5, 3.1, 45)],
        "bill_depth_mm": np.r_[rng.normal(18.3, 1.4, 60), rng.normal(19.5, 1.2, 45), rng.normal(15.0, 1.1, 45)],
        "flipper_length_mm": np.r_[rng.normal(190, 6.5, 60), rng.normal(196, 7.1, 45), rng.normal(217, 6.4, 45)],
        "body_mass_g": np.r_[rng.normal(3700, 450, 60), rng.normal(3730, 380, 45), rng.normal(5076, 500, 45)],
        "sex": rng.choice(["male", "female"], 150).tolist(),
    })
    DEMO_CACHE["demo_penguins"] = ("企鹅形态测量数据 (150 只 × 3 物种)", penguins)

    # 4. Differential expression (volcano / heatmap / MA)
    genes = [f"Gene{i}" for i in range(1, 401)] + ["TP53", "BRCA1", "EGFR", "MYC", "KRAS", "PTEN", "ALK", "MET"]
    n_g = len(genes)
    lfc = np.r_[rng.normal(0, 0.8, 400), [5.2, 4.4, 4.8, -4.9, -4.2, -3.8, 3.9, 4.1]]
    rng.shuffle(lfc)
    pval = np.clip(10 ** (-np.abs(lfc) * 1.8 + rng.normal(0, 0.6, n_g)), 1e-12, 1.0)
    de = pd.DataFrame({
        "GeneName": genes,
        "avg_log2FC": np.round(lfc, 3),
        "p_val": np.round(pval, 6),
        "group": ["Up" if (x > 1 and p < 0.05) else ("Down" if (x < -1 and p < 0.05) else "NS") for x, p in zip(lfc, pval)],
        "baseMean": np.round(rng.lognormal(5.0, 1.0, n_g), 1),
    })
    DEMO_CACHE["demo_de"] = ("差异表达基因数据 (GeneName, log2FC, p_val, group)", de)

    # 5. Gapminder-like bubble
    conts = ["Asia", "Europe", "Africa", "Americas", "Oceania"]
    rows = []
    for i in range(90):
        ct = conts[i % 5]
        base_gdp = {"Asia": 12000, "Europe": 28000, "Africa": 4500, "Americas": 18000, "Oceania": 32000}[ct]
        rows.append({
            "country": f"{ct[:2]}_{i+1}",
            "continent": ct,
            "gdpPercap": max(500, rng.lognormal(np.log(base_gdp), 0.55)),
            "lifeExp": rng.normal(62 + 12 * (i % 5) / 5, 4),
            "pop": rng.uniform(0.5, 200) * 1e6,
        })
    DEMO_CACHE["demo_gapminder"] = ("宏观经济健康指标 (GDP, 预期寿命, 人口, 大洲)", pd.DataFrame(rows))

    # 6. Time series / streamgraph / alluvial
    ts_rows = []
    for m in range(36):
        yr = 1990 + m
        for g_idx, grp in enumerate(["能源", "制造", "金融", "科技", "消费"]):
            val = 20 + m * (1.2 + g_idx * 0.5) + 18 * np.sin(m / 4.0 + g_idx) + rng.normal(0, 4)
            ts_rows.append({"year": yr, "value": max(1, val), "group": grp})
    DEMO_CACHE["demo_timeseries"] = ("多组别时间序列数据 (year, value, group — 流图/堆积面积/折线)", pd.DataFrame(ts_rows))

    # 7. Wide correlation / heatmap matrix
    base_m = rng.normal(0, 1, (16, 20))
    for r in range(16):
        base_m[r, (r * 2) % 20:(r * 2) % 20 + 4] += 2.2
    mat_cols = [f"Sample_{i+1}" for i in range(20)]
    mat_df = pd.DataFrame(np.round(base_m, 3), columns=mat_cols)
    mat_df.insert(0, "Feature", [f"Feature_{i+1:02d}" for i in range(16)])
    DEMO_CACHE["demo_matrix"] = ("宽表矩阵数据 (Feature × 20 样本，热图/聚类/相关图)", mat_df)

    return DEMO_CACHE


def get_demo_dataset(ds_key: str) -> Dict[str, Any]:
    demos = load_demo_dataframes()
    label, df = demos[ds_key]
    return register_dataset(label, df, demo_key=ds_key)


def register_dataset(name: str, df: pd.DataFrame, demo_key: Optional[str] = None) -> Dict[str, Any]:
    # Clean column names to strings, drop fully empty cols
    df = df.dropna(axis=1, how="all").copy()
    df.columns = [str(c).strip() for c in df.columns]
    ds_id = demo_key or uuid.uuid4().hex[:10]
    csv_p = DATASETS_DIR / f"{ds_id}.csv"
    df.to_csv(csv_p, index=False)
    DATASETS[ds_id] = {"name": name, "csv_path": str(csv_p), "rows": int(len(df)), "cols": int(df.shape[1])}
    info = profile_summary(name, df, ds_id)
    return info


def get_dataset_df(ds_id: str) -> Optional[pd.DataFrame]:
    if ds_id in DATASETS:
        try:
            return pd.read_csv(DATASETS[ds_id]["csv_path"])
        except Exception:
            return None
    # fallback: load demo if ds_id is a demo key
    demos = load_demo_dataframes()
    if ds_id in demos:
        return get_dataset_df_from_demo_register(ds_id)
    return None


def get_dataset_df_from_demo_register(ds_id: str) -> Optional[pd.DataFrame]:
    demos = load_demo_dataframes()
    label, df = demos[ds_id]
    csv_p = DATASETS_DIR / f"{ds_id}.csv"
    if not csv_p.exists():
        df.to_csv(csv_p, index=False)
    DATASETS[ds_id] = {"name": label, "csv_path": str(csv_p), "rows": int(len(df)), "cols": int(df.shape[1])}
    return df.copy()


def profile_summary(name: str, df: pd.DataFrame, ds_id: str, palette: str = "NPG") -> Dict[str, Any]:
    from sci_plot import profiler, palettes as P
    prof = profiler.profile_data(df)
    suggest = profiler.suggest_plots(df, top_k=48, palette=palette)
    summary_cols = []
    for c in df.columns:
        s = df[c]
        is_num = bool(pd.api.types.is_numeric_dtype(s))
        summary_cols.append({
            "name": str(c), "kind": "numeric" if is_num else "categorical",
            "unique": int(s.nunique(dropna=True)),
        })
    # Merge extra compatible charts from recipes that match structural profile even if not top-ranked
    extra_recs = build_extended_recommendations(df, suggest, palette)
    return {
        "ds_id": ds_id, "name": name, "rows": int(len(df)), "cols": int(df.shape[1]),
        "columns": summary_cols,
        "preview": df.head(6).fillna("").astype(str).to_dict(orient="records"),
        "recommendations": extra_recs,
        "palette": palette,
    }


RECIPE_CN_LABELS = {
    "scatter_basic": "基础散点图", "scatter_fit": "散点回归拟合图", "scatter_marginal": "边际分布散点图",
    "scatter_bubble": "气泡图", "scatter_density": "二维密度散点图", "scatter_label": "带标签散点图",
    "box_basic": "箱线图", "box_jitter": "箱线散点叠加图", "box_notch": "凹口箱线图", "violin_basic": "小提琴图",
    "violin_box": "小提琴箱线组合图", "violin_half": "半小提琴雨云图", "raincloud": "雨云图",
    "bar_basic": "柱状图", "bar_error": "带误差棒柱状图", "bar_stacked": "堆叠柱状图", "bar_grouped": "分组柱状图",
    "bar_horizontal": "横向柱状图", "lollipop_basic": "棒棒糖图", "dot_plot": "点图", "dot_cleveland": "克利夫兰点图",
    "hist_basic": "直方图", "density_basic": "密度曲线图", "density_ridge": "山脊密度图", "density_fill": "填充密度图",
    "line_basic": "折线图", "line_point": "点线结合图", "area_basic": "面积图", "area_stacked": "堆叠面积图",
    "area_stream": "流图 (Streamgraph)", "pie_basic": "饼图", "donut_basic": "环形图", "rose_basic": "南丁格尔玫瑰图",
    "waffle_basic": "华夫图", "heatmap_basic": "热图", "heatmap_cluster": "聚类热图", "heatmap_annot": "注释热图",
    "corr_matrix": "相关系数矩阵图", "corr_upper": "上三角相关图", "corr_circle": "圆形相关图",
    "pca_plot": "PCA 主成分分析图", "volcano_plot": "火山图", "ma_plot": "MA 差异表达图",
    "forest_plot": "森林图", "swimmer_plot": "临床泳道图", "km_survival": "Kaplan-Meier 生存曲线",
    "treemap_basic": "矩形树图", "circle_packing": "圆堆积图", "sunburst_basic": "旭日图", "sankey_basic": "桑基图",
    "alluvial_basic": "冲积图", "parallel_basic": "平行坐标图", "radar_basic": "雷达图", "ternary_basic": "三元相图",
    "hexbin_basic": "六边形分箱图", "qq_plot": "Q-Q 分位数图", "ecdf_plot": "经验累积分布图",
}


def build_extended_recommendations(df: pd.DataFrame, suggest_list: List[Dict[str, Any]], palette: str) -> List[Dict[str, Any]]:
    """Return comprehensive list of plausible chart candidates for this data structure (deduplicated)."""
    import inspect
    from sci_plot import registry

    num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique(dropna=True) > 5]
    cat_cols = [c for c in df.columns if (not pd.api.types.is_numeric_dtype(df[c]) or df[c].nunique(dropna=True) <= 8)]
    n_num = len(num_cols)
    n_cat = len(cat_cols)

    # Start with profiler's ordered suggestions
    out: List[Dict[str, Any]] = []
    seen = set()
    for item in suggest_list:
        rid = item.get("recipe_id") or item.get("recipe")
        if not rid or rid in seen:
            continue
        seen.add(rid)
        label = RECIPE_CN_LABELS.get(rid, item.get("name_zh") or item.get("name") or rid.replace("_", " "))
        out.append({
            "recipe_id": rid, "name": label,
            "score": round(float(item.get("score", 5.0)), 1),
            "reason": item.get("reason") or item.get("why") or "与当前数据结构匹配",
            "tier": "top",
            "source": {"type": "recipe", "recipe": rid},
        })

    # Scan all registry recipes whose signature accepts data and check rough structural fit
    if n_num >= 1:
        # heuristics for extra plausible charts not already recommended
        extra_checks = [
            (n_num >= 2 and n_cat >= 1, "scatter_basic", "含 ≥2 个连续数值列与分组列，可绘制散点关系图"),
            (n_num >= 2 and n_cat >= 1, "scatter_marginal", "连续双变量 + 分组列，适合边际分布散点图"),
            (n_num >= 3, "corr_matrix", f"含 {n_num} 个数值指标，适合相关系数矩阵与热图"),
            (n_num >= 3, "heatmap_basic", f"多数值指标可整理为矩阵绘制热图"),
            (n_num >= 3 and n_cat >= 1, "pca_plot", "多指标降维投影，适合 PCA 主成分图"),
            (n_num >= 1 and n_cat >= 1, "box_jitter", "1 个数值指标 + 1 个分组变量，适合箱线散点叠加"),
            (n_num >= 1 and n_cat >= 1, "violin_box", "组间分布比较，适合小提琴+箱线组合图"),
            (n_num >= 1 and n_cat >= 1, "density_ridge", "分组连续分布，适合山脊密度图"),
            (n_num >= 1 and n_cat >= 1, "lollipop_basic", "组均值对比可用棒棒糖图呈现"),
            (n_num >= 1 and n_cat >= 1, "bar_error", "分组均值与误差棒可视化"),
            (n_num >= 1, "hist_basic", "单连续变量分布直方图"),
            (n_num >= 1, "density_basic", "单连续变量核密度曲线"),
            (n_num >= 2, "parallel_basic", "多个连续维度可绘制平行坐标图"),
            (n_cat >= 1, "pie_basic", "分类占比统计可绘制饼图"),
            (n_cat >= 1, "donut_basic", "分类占比统计可绘制环形图"),
            (n_cat >= 2 and n_num >= 1, "alluvial_basic", "多分类变量流向可用冲积图展示"),
            (n_num >= 2 and any("year" in str(c).lower() or "time" in str(c).lower() or "date" in str(c).lower() for c in df.columns), "area_stream", "含时间列与多组别数值，适合流图 Streamgraph"),
            ("GeneName" in df.columns or "gene" in " ".join(df.columns).lower(), "volcano_plot", "含基因名称与差异倍数/显著性信息，适合火山图"),
            ("p_val" in [str(c).lower() for c in df.columns] or any("pval" in str(c).lower() or "p_value" in str(c).lower() for c in df.columns), "volcano_plot", "含 P 值列，适合火山图展示差异显著性"),
            (n_num >= 2 and n_cat >= 2, "sankey_basic", "多类别节点流向可用桑基图表示"),
            (n_num >= 3 and n_cat >= 1, "radar_basic", "多个连续指标与分组类别适合雷达图多维对比"),
            (n_num >= 2 and n_cat >= 1, "bubble_plot", "两个数值坐标 + 第三维数值大小，适合气泡图"),
            (n_num >= 2, "scatter_regress", "两个连续数值列，适合回归拟合散点图"),
            (n_num >= 1 and n_cat >= 1, "dot_error", "分组均值 ± 标准误，适合误差线点图"),
            (n_num >= 1 and n_cat >= 1, "strip_plot", "分组原始观测抖动散点图"),
            (n_num >= 1 and n_cat >= 1, "ecdf_plot", "分组连续变量累积经验分布 ECDF 曲线"),
            (n_num >= 2 and n_cat >= 1, "paired_line", "两条件配对观测可用配对连线图展示"),
            (n_num >= 2 and n_cat >= 1, "heatmap_cluster", "多指标 × 多分组可绘制聚类热图"),
            (n_num >= 2, "qq_plot", "数值分布正态性诊断 QQ 图"),
            (n_cat >= 2, "funnel_bar", "层级阶段数量递减适合漏斗/条形转化图"),
        ]
        for ok, rid, why in extra_checks:
            if not ok or rid in seen:
                continue
            try:
                registry.get_recipe(rid)
            except Exception:
                continue
            # Build smart kwargs mapping
            kw = smart_kwargs_for_recipe(rid, df)
            out.append({
                "recipe_id": rid, "name": RECIPE_CN_LABELS.get(rid, rid),
                "score": 4.5, "reason": why, "tier": "extended",
                "source": {"type": "recipe", "recipe": rid, "kwargs": kw},
            })
            seen.add(rid)
    return out[:56]


def smart_kwargs_for_recipe(rid: str, df: pd.DataFrame) -> Dict[str, str]:
    num_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    cat_cols = [c for c in df.columns if c not in num_cols]
    cat_low = [c for c in cat_cols if df[c].nunique(dropna=True) <= 12] or cat_cols
    kw: Dict[str, str] = {}
    lname = rid.lower()
    if "volcano" in lname:
        for c in df.columns:
            cl = str(c).lower()
            if "log2" in cl or "logfc" in cl or "fc" in cl:
                kw["x"] = c
            elif "p_val" in cl or "pval" in cl or cl == "p" or "pvalue" in cl:
                kw["y"] = c
            elif "gene" in cl or "name" in cl or "symbol" in cl:
                kw["label"] = c
        return kw
    if num_cols:
        kw["y"] = num_cols[0]
        kw["value"] = num_cols[0]
        kw["values"] = num_cols[0]
    if len(num_cols) >= 2:
        kw["x"] = num_cols[0]
        kw["y"] = num_cols[1]
        kw["size"] = num_cols[2] if len(num_cols) >= 3 else num_cols[1]
    if cat_low:
        kw["group"] = cat_low[0]
        kw["color"] = cat_low[0]
        kw["category"] = cat_low[0]
    # For recipes whose signature doesn't take these exact names, registry/plotter adapts them via inspect
    return kw


# ---------------------------------------------------------------------------
# Palettes endpoint data
# ---------------------------------------------------------------------------
_PALETTES_CACHE: Optional[List[Dict[str, Any]]] = None


def build_palettes_list() -> List[Dict[str, Any]]:
    global _PALETTES_CACHE
    if _PALETTES_CACHE is not None:
        return _PALETTES_CACHE
    from sci_plot import palettes as P
    cards: List[Dict[str, Any]] = []

    # 1. Curated top cards first (CNS01-CNS36, classic journals, colorblind-safe)
    seen = set()
    top_names = ["NPG", "AAAS", "Lancet", "JAMA", "NEJM", "BMJ", "Science", "Cell", "Okabe-Ito", "okabe_ito",
                 "Set2", "Set3", "Dark2", "Paired", "Accent", "Pastel1", "Pastel2", "Spectral", "RdBu", "RdYlBu",
                 "viridis", "plasma", "magma", "inferno", "cividis", "Hiroshige", "VanGogh1", "Derain"]
    # CNS 36 cards
    try:
        cns = P.cns_cards() if hasattr(P, "cns_cards") else []
        for item in cns:
            if isinstance(item, dict):
                nm = item.get("id") or item.get("name") or item.get("card_id")
                cols = item.get("colors") or item.get("hex") or []
                if nm and cols:
                    cards.append({"name": str(nm), "label": f"{nm} · CNS经典色卡", "colors": [str(c) for c in cols][:10],
                                  "category": "CNS 期刊色卡", "citation": item.get("journal") or item.get("source") or ""})
                    seen.add(str(nm).lower())
    except Exception as e:
        pass

    # List from list_palettes
    listed = []
    try:
        listed = P.list_palettes() or []
    except Exception:
        pass
    if isinstance(listed, dict):
        # maybe {'name': 'Family'} or {'names': [...]}
        for v in listed.values():
            if isinstance(v, list):
                listed.extend(v)
            elif isinstance(v, str):
                listed.append(v)
    for nm in top_names + [str(x) for x in listed]:
        if not nm or nm.lower() in seen:
            continue
        cols = EB.palette_hex_list(nm, n=8)
        if not cols or len(cols) < 2:
            continue
        seen.add(nm.lower())
        cat = "经典期刊" if nm in ("NPG", "AAAS", "Lancet", "JAMA", "NEJM", "BMJ", "Science", "Cell") else (
            "色盲友好" if nm.lower() in ("okabe-ito", "okabe_ito", "cividis") else (
                "RColorBrewer / Viridis" if nm in ("Set2", "Set3", "Dark2", "Paired", "Accent", "Pastel1", "Pastel2", "Spectral", "RdBu", "RdYlBu", "viridis", "plasma", "magma", "inferno") else "艺术大师配色"
            )
        )
        cards.append({"name": nm, "label": nm, "colors": cols, "category": cat})

    _PALETTES_CACHE = cards
    return cards


# ---------------------------------------------------------------------------
# Showcase / Book figures / Online gallery endpoints
# ---------------------------------------------------------------------------
_SHOWCASE_CACHE: Optional[List[Dict[str, Any]]] = None


def build_showcase() -> List[Dict[str, Any]]:
    global _SHOWCASE_CACHE
    if _SHOWCASE_CACHE is not None:
        return _SHOWCASE_CACHE
    from sci_plot import book_map
    out = []
    sc_dir = SKILL_DIR / "assets" / "showcase"
    for item in WECHAT_FEATURED_15:
        fid = item["key"]
        info = book_map.get_figure(fid) if fid in book_map.load_book_figures() else {}
        png_p = sc_dir / item.get("file", "")
        pdf_p = sc_dir / (Path(item.get("file", "")).stem + ".pdf")
        cover_url = register_file(str(png_p)) if png_p.exists() else None
        pdf_url = register_file(str(pdf_p)) if pdf_p.exists() else None
        fs = item.get("figsize_in") or [10.0, 7.5]
        out.append({
            **item,
            "tag": item.get("tag") or item.get("title"),
            "title": item.get("title"),
            "book_title": info.get("title_zh") or info.get("caption") or "",
            "cover_url": cover_url,
            "cover_pdf_url": pdf_url,
            "cover_pdf_path": str(pdf_p) if pdf_p.exists() else "",
            "cover_png_path": str(png_p) if png_p.exists() else "",
            "default_width": float(fs[0]),
            "default_height": float(fs[1]),
            "source": {"type": "book", "fid": fid},
        })
    _SHOWCASE_CACHE = out
    return out


_GALLERY_SUPPLEMENT: Optional[List[Dict[str, Any]]] = None


def get_gallery_supplement() -> List[Dict[str, Any]]:
    global _GALLERY_SUPPLEMENT
    if _GALLERY_SUPPLEMENT is not None:
        return _GALLERY_SUPPLEMENT
    items: List[Dict[str, Any]] = []
    # Load pre-verified gallery outputs stored under skill assets/gallery
    gal_dir = SKILL_DIR / "assets" / "gallery"
    manifest_path = gal_dir / "gallery_index.json"
    if manifest_path.exists():
        try:
            raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            for it in raw:
                entry = dict(it)
                cover_rel = entry.get("cover")
                if cover_rel:
                    cp = gal_dir / cover_rel
                    if cp.exists():
                        entry["cover_url"] = register_file(str(cp))
                entry["source"] = {"type": entry["engine"].lower() + "_code", "code": entry["code"]}
                items.append(entry)
        except Exception:
            pass
    _GALLERY_SUPPLEMENT = items
    return items


# ---------------------------------------------------------------------------
# HTTP Request Handler
# ---------------------------------------------------------------------------
class StudioHandler(BaseHTTPRequestHandler):
    server_version = "SciPlotStudio/2.0"

    def log_message(self, fmt, *args):
        # keep console clean; print only errors or slow paths
        pass

    def _send_json(self, obj: Any, status: int = 200):
        body = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/" or path == "/index.html":
                self._serve_static("index.html")
                return
            if path.startswith("/static/"):
                rel = path[len("/static/"):]
                self._serve_static(rel)
                return
            if path.startswith("/f/"):
                tok = path[len("/f/"):]
                self._serve_token_file(tok, download="download" in qs)
                return

            if path == "/api/status":
                r_path, r_ver = EB.find_rscript()
                from sci_plot import palettes as P, book_map
                n_bf = len(book_map.load_book_figures())
                self._send_json({
                    "ok": True,
                    "r_available": bool(r_path),
                    "r_version": r_ver,
                    "r_path": r_path,
                    "default_engine": "r" if r_path else "python",
                    "engine_policy": "检测到本机 R 环境：优先使用 R 绘图，异常或无 R 时自动回退 Python" if r_path else "未检测到 R 环境：使用 Python 绘图引擎",
                    "python_version": sys.version.split()[0],
                    "book_figures_count": n_bf,
                    "palettes_count": len(build_palettes_list()),
                    "skill_dir": str(SKILL_DIR),
                })
                return

            if path == "/api/palettes":
                self._send_json({"ok": True, "palettes": build_palettes_list()})
                return

            if path == "/api/demos":
                demos = load_demo_dataframes()
                lst = [{"key": k, "label": v[0], "rows": int(len(v[1])), "cols": int(v[1].shape[1])} for k, v in demos.items()]
                self._send_json({"ok": True, "demos": lst})
                return

            if path == "/api/showcase":
                self._send_json({"ok": True, "items": build_showcase()})
                return

            if path == "/api/book_figures":
                from sci_plot import book_map
                q = (qs.get("q") or [""])[0].strip().lower()
                ch = (qs.get("chapter") or [""])[0].strip()
                items = []
                for fid, info in book_map.load_book_figures().items():
                    sec = info.get("section", "")
                    chap = sec.split(".")[0] if sec else ""
                    if ch and chap != ch:
                        continue
                    cap = info.get("caption_zh") or info.get("caption") or info.get("title_zh") or ""
                    if q and q not in fid.lower() and q not in str(cap).lower() and q not in str(info.get("recipe_id", "")).lower():
                        continue
                    items.append({
                        "fid": fid, "title": cap or info.get("title") or fid,
                        "recipe_id": info.get("recipe_id"), "chapter": chap, "section": sec,
                    })
                items.sort(key=lambda x: tuple(int(p) for p in x["fid"].split(".")[:2]))
                self._send_json({"ok": True, "items": items})
                return

            if path == "/api/gallery":
                items = get_gallery_supplement()
                fam = (qs.get("family") or [""])[0].strip()
                q = (qs.get("q") or [""])[0].strip().lower()
                filtered = []
                for it in items:
                    if fam and it.get("family", "") != fam:
                        continue
                    if q and q not in it.get("title", "").lower() and q not in it.get("slug", "").lower() and q not in it.get("chartType", "").lower():
                        continue
                    filtered.append(it)
                families = sorted(list({it.get("family", "其他") for it in items if it.get("family")}))
                self._send_json({"ok": True, "items": filtered[:300], "total": len(filtered), "families": families})
                return

            self._send_json({"ok": False, "error": f"Not found: {path}"}, status=404)
        except Exception as e:
            self._send_json({"ok": False, "error": f"{type(e).__name__}: {str(e)}", "trace": traceback.format_exc()[-600:]}, status=500)

    def do_POST(self):
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/api/upload":
                filename = (qs.get("filename") or ["data.csv"])[0]
                length = int(self.headers.get("Content-Length", "0") or 0)
                raw = self.rfile.read(length)
                tmp_ext = Path(filename).suffix.lower() or ".csv"
                tmp_p = RUNTIME_DIR / f"upload_{uuid.uuid4().hex[:8]}{tmp_ext}"
                tmp_p.write_bytes(raw)
                df = self._load_table_file(tmp_p)
                label = f"上传数据：{Path(filename).name}"
                palette = (qs.get("palette") or ["NPG"])[0]
                info = register_dataset(label, df)
                info = profile_summary(label, df, info["ds_id"], palette=palette)
                self._send_json({"ok": True, **info})
                return

            if path == "/api/load_demo":
                body = self._read_json()
                key = body.get("key") or "demo_iris"
                palette = body.get("palette") or "NPG"
                d = get_demo_dataset(key)
                info = profile_summary(d["name"], get_dataset_df(d["ds_id"]), d["ds_id"], palette=palette)
                self._send_json({"ok": True, **info})
                return

            if path == "/api/recommend":
                body = self._read_json()
                ds_id = body.get("ds_id")
                df = get_dataset_df(ds_id)
                if df is None:
                    self._send_json({"ok": False, "error": "未找到数据集，请重新上传或选择演示数据"}, status=400)
                    return
                palette = body.get("palette") or "NPG"
                info = profile_summary(DATASETS[ds_id]["name"], df, ds_id, palette=palette)
                self._send_json({"ok": True, **info})
                return

            if path == "/api/render_one":
                body = self._read_json()
                src = body.get("source") or {}
                ds_id = body.get("ds_id")
                user_df = get_dataset_df(ds_id) if ds_id and src.get("type") == "recipe" else None
                palette = body.get("palette") or "NPG"
                font_size = body.get("font_size")
                w_in = float(body.get("width", 7.0))
                h_in = float(body.get("height", 5.5))
                engine = body.get("engine") or "auto"
                # Python recipe calls use lock to avoid matplotlib state races
                st = time.time()
                res = EB.cached_render(src, user_df=user_df, palette=palette, font_size=font_size,
                                       width_in=w_in, height_in=h_in, engine=engine, dpi=600)
                out = result_with_urls(res)
                out["elapsed_ms"] = int((time.time() - st) * 1000)
                self._send_json(out)
                return

            if path == "/api/render_batch":
                body = self._read_json()
                cands = body.get("candidates") or []
                ds_id = body.get("ds_id")
                palette = body.get("palette") or "NPG"
                font_size = body.get("font_size")
                w_in = float(body.get("width", 6.4))
                h_in = float(body.get("height", 4.8))
                engine = body.get("engine") or "auto"
                bid = uuid.uuid4().hex[:10]
                tasks = {}
                BATCHES[bid] = {"tasks": tasks, "created": time.time()}

                def work(cand):
                    cid = cand["cid"]
                    res = EB.cached_render(cand["source"], user_df=get_dataset_df(ds_id) if cand["source"].get("type") == "recipe" else None,
                                           palette=palette, font_size=font_size, width_in=w_in, height_in=h_in,
                                           engine=engine, dpi=300)
                    # For batch thumbnails save preview at 140 dpi; cached_render already created preview_png; if engine returned 300dpi png it's fine
                    r = result_with_urls(res)
                    tasks[cid] = {"status": "done" if r.get("ok") else "error", "result": r, "name": cand.get("name")}

                for cand in cands:
                    tasks[cand["cid"]] = {"status": "pending", "name": cand.get("name")}

                def pool_runner():
                    with ThreadPoolExecutor(max_workers=4) as ex:
                        list(ex.map(work, cands))

                threading.Thread(target=pool_runner, daemon=True).start()
                self._send_json({"ok": True, "batch_id": bid, "count": len(cands)})
                return

            if path == "/api/batch_status":
                body = self._read_json()
                bid = body.get("batch_id")
                b = BATCHES.get(bid) or {}
                # Filter to requested cids to avoid cross-talk
                req_cids = body.get("cids")
                ts = b.get("tasks", {})
                if req_cids is not None:
                    ts = {k: v for k, v in ts.items() if k in req_cids}
                self._send_json({"ok": True, "tasks": ts})
                return

            if path == "/api/export_files":
                body = self._read_json()
                files = body.get("files") or {}  # {'pdf': path, 'png': path}
                out_dir_str = body.get("save_dir") or default_desktop_dir()
                basename = body.get("basename") or "sci_plot_figure"
                safe_base = "".join(ch for ch in basename if ch not in '\\/:*?"<>|') or "figure"
                save_dir = Path(out_dir_str)
                save_dir.mkdir(parents=True, exist_ok=True)
                saved = {}
                for fmt, p in files.items():
                    if p and Path(p).exists():
                        ext = 'pdf' if fmt == 'pdf' else 'png' if '600' in fmt or fmt == 'png' else Path(p).suffix.lstrip('.')
                        dst = save_dir / f"{safe_base}.{ext}"
                        # If saving PNG and a vector PDF is provided, render crisp 600 dpi directly from vector PDF
                        pdf_src = files.get("pdf") or (str(p) if ext == "pdf" else None)
                        if ext == "png" and pdf_src and Path(str(pdf_src)).exists():
                            try:
                                import pymupdf as _pm
                                _doc = _pm.open(str(pdf_src))
                                _best = max(range(len(_doc)), key=lambda i: len(_doc[i].get_drawings()))
                                _doc[_best].get_pixmap(dpi=600, colorspace=_pm.csRGB, alpha=False).save(str(dst))
                                _doc.close()
                            except Exception:
                                shutil.copyfile(p, dst)
                        else:
                            shutil.copyfile(p, dst)
                        saved[fmt] = str(dst)
                self._send_json({"ok": True, "saved": saved, "dir": str(save_dir),
                                 "pdf_url": register_file(str(Path(saved["pdf"]))) if saved.get("pdf") else None,
                                 "png_url": register_file(str(Path(saved["png"]))) if saved.get("png") else None})
                return

            if path == "/api/compose":
                body = self._read_json()
                panels = body.get("panels") or []
                cw = float(body.get("canvas_width", 12.0))
                ch = float(body.get("canvas_height", 9.0))
                save_dir_str = body.get("save_dir") or default_desktop_dir()
                basename = body.get("basename") or f"composite_{time.strftime('%Y%m%d_%H%M%S')}"
                safe_base = "".join(ch for ch in basename if ch not in '\\/:*?"<>|') or "composite"

                # Render individual panel PDFs first (in parallel up to 3)
                def prep_panel(p):
                    w = float(p.get("width", 4.5))
                    h = float(p.get("height", 3.8))
                    fs = p.get("font_size")
                    pal = p.get("palette") or body.get("palette") or "NPG"
                    src = p.get("source") or {"type": "recipe", "recipe": "box_jitter"}
                    user_df = get_dataset_df(p["ds_id"]) if p.get("ds_id") else None
                    r = EB.cached_render(src, user_df=user_df, palette=pal, font_size=fs, width_in=w, height_in=h,
                                         engine=p.get("engine", body.get("engine", "auto")), dpi=600)
                    return {**p, "_render": r}

                with ThreadPoolExecutor(max_workers=4) as ex:
                    prepped = list(ex.map(prep_panel, panels))

                render_ok = [p for p in prepped if p["_render"].get("ok")]
                if not render_ok:
                    self._send_json({"ok": False, "error": "没有可成功渲染的面板，请检查各面板的图型和数据"})
                    return

                comp_items = []
                for p in render_ok:
                    w, h = float(p["width"]), float(p["height"])
                    comp_items.append({
                        "pdf_path": p["_render"]["pdf"],
                        "x": float(p.get("x", 0.3)), "y": float(p.get("y", 0.3)),
                        "width": w, "height": h,
                        "label_text": p.get("label_text", ""),
                        "force_rerender": False,
                    })

                comp_out_dir = RUNTIME_DIR / "compositions"
                comp_out_dir.mkdir(exist_ok=True)
                r_comp = EB.compose_panels(
                    comp_items, cw, ch,
                    label_style=body.get("label_style", "upper"),
                    label_bold=bool(body.get("label_bold", True)),
                    label_font_size=float(body.get("label_font_size", 16)),
                    label_prefix=body.get("label_prefix", ""),
                    label_suffix=body.get("label_suffix", ""),
                    label_dx_in=float(body.get("label_dx", 0.06)),
                    label_dy_in=float(body.get("label_dy", 0.06)),
                    save_dir=comp_out_dir, basename=safe_base,
                )
                # Also copy deliverables to requested save_dir
                out_dest = Path(save_dir_str)
                try:
                    out_dest.mkdir(parents=True, exist_ok=True)
                    dst_pdf = out_dest / f"{safe_base}.pdf"
                    dst_png = out_dest / f"{safe_base}_600dpi.png"
                    shutil.copyfile(r_comp["pdf"], dst_pdf)
                    shutil.copyfile(r_comp["png"], dst_png)
                    r_comp["saved_pdf_path"] = str(dst_pdf)
                    r_comp["saved_png_path"] = str(dst_png)
                except Exception:
                    pass

                out = result_with_urls(r_comp)
                self._send_json(out)
                return

            self._send_json({"ok": False, "error": f"Not found: {path}"}, status=404)
        except Exception as e:
            traceback.print_exc()
            self._send_json({"ok": False, "error": f"{type(e).__name__}: {str(e)}", "trace": traceback.format_exc()[-700:]}, status=500)

    # -----------------------------------------------------------------------
    # Helpers
    # -----------------------------------------------------------------------
    def _load_table_file(self, p: Path) -> pd.DataFrame:
        ext = p.suffix.lower()
        if ext in (".xlsx", ".xls"):
            return pd.read_excel(p)
        # Try encodings and delimiters
        for enc in ("utf-8-sig", "utf-8", "gb18030", "latin1"):
            try:
                txt = p.read_text(encoding=enc)
                first_line = txt.splitlines()[0] if txt.splitlines() else ""
                sep = "\t" if first_line.count("\t") > first_line.count(",") else ("," if first_line.count(",") > 0 else None)
                if sep:
                    return pd.read_csv(io.StringIO(txt), sep=sep)
                return pd.read_csv(io.StringIO(txt), sep=None, engine="python")
            except Exception:
                continue
        return pd.read_csv(p)

    def _serve_static(self, rel: str):
        p = (WEB_DIR / rel).resolve()
        if not str(p).startswith(str(WEB_DIR.resolve())) or not p.exists() or not p.is_file():
            self.send_response(404)
            self.end_headers()
            return
        ctype = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        if p.suffix == ".js":
            ctype = "application/javascript; charset=utf-8"
        elif p.suffix == ".css":
            ctype = "text/css; charset=utf-8"
        elif p.suffix == ".html":
            ctype = "text/html; charset=utf-8"
        data = p.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _serve_token_file(self, tok: str, download: bool = False):
        with TOKEN_LOCK:
            info = TOKEN_TO_FILE.get(tok)
        if not info or not Path(info["path"]).exists():
            self.send_response(404)
            self.end_headers()
            return
        p = Path(info["path"])
        ctype = "application/pdf" if p.suffix.lower() == ".pdf" else ("image/png" if p.suffix.lower() == ".png" else "application/octet-stream")
        data = p.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        if download:
            fname = urllib.parse.quote(info["name"])
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{fname}")
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass


def find_free_port(start_port: int = 8765) -> int:
    for port in range(start_port, start_port + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return 0


def main(port: int = 8765, open_browser: bool = True):
    import webbrowser
    port = find_free_port(port)
    server = ThreadingHTTPServer(("127.0.0.1", port), StudioHandler)
    url = f"http://127.0.0.1:{port}/"
    print("=" * 68)
    print("  sci-plot Studio 科研绘图与组图工作台已启动")
    r_path, r_ver = EB.find_rscript()
    print(f"  R 引擎检测: {'可用 R ' + str(r_ver) + ' -> ' + str(r_path) if r_path else '未检测到 R (回退 Python)'}")
    print(f"  访问地址: {url}")
    print("  按 Ctrl+C 停止服务")
    print("=" * 68, flush=True)
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="sci-plot Studio interactive figure & layout workbench")
    ap.add_argument("--port", type=int, default=8765, help="preferred port (default 8765)")
    ap.add_argument("--no-browser", action="store_true", help="do not auto-open browser")
    args = ap.parse_args()
    main(port=args.port, open_browser=not args.no_browser)
