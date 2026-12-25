# -*- coding: utf-8 -*-
"""Color palettes & CNS journal color matching engine (Requirement 3).

Provides:
  - Official palettes exported directly from R packages (ggplot2 hue, RColorBrewer, wesanderson,
    MetBrewer, scico, ggsci) + colorblind-safe palettes (Okabe-Ito, colorblind-reordered) + custom hex lists.
  - 36 curated CNS color schemes (cns_01 .. cns_36) reconstructed from CNS journal figures featured on
    WeChat public account "CNS摸鱼办", each carrying journal citation, original article URL, field,
    style notes, pair colors, 8-color qualitative, diverging and sequential ramps.
  - Palette recommendation by group count & data type with colorblind safety simulation (Machado 2009)
    and WCAG white-background contrast metrics.
  - Vector palette card plots (with hex codes & colorblind simulated rows) and CNS 36-card gallery.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.lines import Line2D

from . import common as C

C.apply_style()

# Friendly aliases -> canonical palette keys in palettes.json (or special handling)
_ALIAS_MAP = {
    "npg": "ggsci_npg", "nature": "ggsci_npg", "npg_nrc": "ggsci_npg_nrc",
    "aaas": "ggsci_aaas", "science": "ggsci_aaas",
    "nejm": "ggsci_nejm", "lancet": "ggsci_lancet", "jama": "ggsci_jama", "bmj": "ggsci_bmj", "jco": "ggsci_jco",
    "okabe-ito": "okabe_ito", "okabeito": "okabe_ito", "okabe_ito": "okabe_ito",
    "colorblind": "colorblind", "色盲友好": "colorblind", "色盲安全": "colorblind",
    "metbrewer_hiroshige": "Hiroshige", "hiroshige": "Hiroshige",
    "batlow": "scico_batlow", "scico_batlow": "scico_batlow",
    "vik": "scico_vik", "scico_vik": "scico_vik",
    "morandi": "met_morandi_extra",
}

# Machado et al. (2009) 100% severity matrices (applied in linear sRGB)
_MACHADO = {
    "deuter": np.array([
        [0.367322, 0.860646, -0.227968],
        [0.280085, 0.672501, 0.047413],
        [-0.011820, 0.042940, 0.968881],
    ], dtype=float),
    "protan": np.array([
        [0.152286, 1.052583, -0.204868],
        [0.114503, 0.786281, 0.099216],
        [-0.003882, -0.048116, 1.051998],
    ], dtype=float),
    "tritan": np.array([
        [1.255528, -0.076749, -0.178779],
        [-0.078411, 0.930809, 0.147602],
        [0.004733, 0.691367, 0.303900],
    ], dtype=float),
}


def _srgb_to_linear(rgb: np.ndarray) -> np.ndarray:
    rgb = np.asarray(rgb, dtype=float)
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def _linear_to_srgb(lin: np.ndarray) -> np.ndarray:
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * (np.maximum(lin, 0.0) ** (1.0 / 2.4)) - 0.055)


def simulate_colorblind(colors: Sequence[str], kind: str = "deuter") -> List[str]:
    """Simulate dichromatic vision ('deuter', 'protan', 'tritan') for a list of hex colors."""
    if kind not in _MACHADO:
        raise ValueError(f"kind must be one of {list(_MACHADO.keys())}")
    M = _MACHADO[kind]
    out = []
    for hx in colors:
        rgb = np.clip(C.hex_to_rgb(hx), 0, 1)
        lin = _srgb_to_linear(rgb)
        sim_lin = M @ lin
        sim_srgb = _linear_to_srgb(sim_lin)
        out.append(C.rgb_to_hex(np.clip(sim_srgb, 0, 1)))
    return out


def normalize_palette_name(palette: Any) -> Any:
    """Normalize friendly palette names (e.g., 'Okabe-Ito', 'CNS01', 'nature', 'MetBrewer_Hiroshige') to canonical keys."""
    if not isinstance(palette, str):
        return palette
    s = palette.strip()
    low = s.lower()
    # CNS card shorthand: cns_01, cns1, cns01, CNS12, 配色1, 色卡3
    m_cns = re.match(r"^(?:cns|配色|色卡)[_\-\s]*(\d{1,2})$", low)
    if m_cns:
        idx = int(m_cns.group(1))
        if 1 <= idx <= 36:
            return f"cns_{idx:02d}"
    if low in _ALIAS_MAP:
        target = _ALIAS_MAP[low]
        # special morandi placeholder fallback
        if target == "met_morandi_extra":
            return ["#8FA8B8", "#C4B2A3", "#A3B899", "#B5989B", "#7D8C9E", "#D4C6B0"]
        return target
    # ggsci_ prefix already
    return s


def _cns_card_by_id(cid: str) -> Dict[str, Any]:
    db = C.palette_db()
    card = db.get("cns_guides", {}).get(cid)
    if card is None:
        raise KeyError(f"Unknown CNS card id '{cid}'. Valid IDs: cns_01 .. cns_36.")
    d = dict(card)
    d["id"] = cid
    d["palette"] = cid
    d["source"] = f"公众号「{d.get('wechat_account', 'CNS摸鱼办')}」CNS 顶刊配色指南"
    return d


def cns_cards(field_keyword: Optional[str] = None, journal_keyword: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return all 36 CNS curated color cards (or filtered by field/journal keyword)."""
    db = C.palette_db()
    guides = db.get("cns_guides", {})
    out = []
    for i in range(1, 37):
        cid = f"cns_{i:02d}"
        if cid not in guides:
            continue
        d = _cns_card_by_id(cid)
        if field_keyword and field_keyword.lower() not in (str(d.get("field", "")) + str(d.get("zh_name", "")) + str(d.get("style_note", ""))).lower():
            continue
        if journal_keyword and journal_keyword.lower() not in str(d.get("journal", "")).lower():
            continue
        out.append(d)
    return out


def get_cns_card(query: Any = None) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
    """Query a CNS color card by id ('cns_01', 1), journal ('Nature'), field ('免疫', '肿瘤'), or style keyword.

    Returns single card dict when query resolves unambiguously by id, otherwise a ranked list of matching cards.
    """
    if isinstance(query, int):
        return _cns_card_by_id(f"cns_{query:02d}")
    if query is None:
        return cns_cards()
    q = str(query).strip()
    norm = normalize_palette_name(q)
    if isinstance(norm, str) and norm.startswith("cns_") and norm in C.palette_db().get("cns_guides", {}):
        return _cns_card_by_id(norm)
    ql = q.lower()
    cards = cns_cards()
    scored = []
    for d in cards:
        s = 0.0
        if ql in str(d.get("journal", "")).lower():
            s += 3.0
        if ql in str(d.get("field", "")).lower():
            s += 4.0
        if ql in str(d.get("zh_name", "")).lower() or ql in str(d.get("post_title", "")).lower():
            s += 4.0
        if ql in str(d.get("style_note", "")).lower() or ql in str(d.get("recommended_for", "")).lower():
            s += 2.0
        if s > 0:
            scored.append((s, d))
    scored.sort(key=lambda t: -t[0])
    return [d for _, d in scored]


def list_palettes(family: Optional[str] = None, colorblind_only: bool = False) -> List[Dict[str, Any]]:
    """List all registered palettes across official families and CNS guides.

    family: None (all), 'RColorBrewer', 'wesanderson', 'MetBrewer', 'scico', 'ggsci', 'extra', 'cns'.
    """
    db = C.palette_db()
    out: List[Dict[str, Any]] = []

    if family is None or family.lower() == "rcolorbrewer":
        for name, rec in sorted(db.get("RColorBrewer", {}).items()):
            t_label = {"qual": "qualitative", "seq": "sequential", "div": "diverging"}.get(rec.get("type"), rec.get("type", ""))
            cbf = bool(rec.get("colorblind_friendly", False))
            if colorblind_only and not cbf and t_label != "qualitative":
                continue
            if colorblind_only and not cbf:
                continue
            by_n = rec.get("by_n", {})
            mx = int(rec.get("max_colors") or (max(int(k) for k in by_n.keys()) if by_n else 8))
            out.append({"name": name, "family": "RColorBrewer", "type": t_label, "max_colors": mx, "colorblind_friendly": cbf})

    if family is None or family.lower() in ("wesanderson", "wes"):
        for name, rec in sorted(db.get("wesanderson", {}).items()):
            if not isinstance(rec, dict):
                continue
            cols = rec.get("colors") or rec.get("continuous_colors") or []
            mx = rec.get("max_colors") or (max(int(k) for k in (rec.get("by_n") or {}).keys()) if rec.get("by_n") else (len(cols) if cols else 5))
            out.append({"name": name, "family": "wesanderson", "type": "qualitative/cinematic", "max_colors": int(mx), "colorblind_friendly": False})

    if family is None or family.lower() in ("metbrewer", "met"):
        for name, rec in sorted(db.get("MetBrewer", {}).items()):
            if not isinstance(rec, dict):
                continue
            mx = rec.get("max_colors") or (max(int(k) for k in (rec.get("by_n") or {}).keys()) if rec.get("by_n") else len(rec.get("colors") or []))
            out.append({"name": name, "family": "MetBrewer", "type": "artistic", "max_colors": int(mx or 10), "colorblind_friendly": False})

    if family is None or family.lower() == "scico":
        for name, rec in sorted(db.get("scico", {}).items()):
            if not isinstance(rec, dict):
                continue
            is_cat = name.startswith("scico_cat_") or bool(rec.get("by_n"))
            out.append({"name": name, "family": "scico", "type": "categorical" if is_cat else "scientific_continuous",
                        "max_colors": max(int(k) for k in rec["by_n"].keys()) if rec.get("by_n") else 256,
                        "colorblind_friendly": True if not is_cat else False})

    if family is None or family.lower() == "ggsci":
        for name, rec in sorted(db.get("ggsci", {}).items()):
            if not isinstance(rec, dict):
                continue
            cols = rec.get("colors") or []
            by_n = rec.get("by_n") or {}
            mx = max(int(k) for k in by_n.keys()) if by_n else len(cols)
            cbf = bool(rec.get("colorblind_friendly", False))
            if colorblind_only and not cbf:
                continue
            out.append({"name": name, "family": "ggsci", "type": "journal_categorical", "max_colors": mx, "colorblind_friendly": cbf})

    if family is None or family.lower() == "extra":
        for name, rec in sorted(db.get("extra", {}).items()):
            cols = rec.get("colors", rec) if isinstance(rec, (dict, list)) else []
            n_c = len(cols) if isinstance(cols, list) else 8
            out.append({"name": name, "family": "extra", "type": "colorblind_safe", "max_colors": n_c, "colorblind_friendly": True})

    if family is None or family.lower() in ("cns", "cns_guides"):
        for d in cns_cards():
            out.append({"name": d["id"], "family": "CNS", "type": "journal_curated",
                        "max_colors": len(d.get("qualitative", [])), "colorblind_friendly": bool(d.get("colorblind_friendly", False)),
                        "zh_name": d.get("zh_name"), "journal": d.get("journal"), "field": d.get("field")})
    return out


def get_colors(n: Optional[int] = None, palette: Any = "NPG", kind: str = "qualitative") -> List[str]:
    """Get hex color list from any palette, CNS card id, or explicit hex list.

    kind: 'qualitative' (discrete groups), 'pair' (2-color pair for CNS cards or first 2), 'sequential', 'diverging'.
    """
    # Explicit hex list
    if isinstance(palette, (list, tuple, np.ndarray)):
        cols = [str(c).upper() for c in palette]
        if kind == "qualitative":
            return C.extend_discrete_palette(cols, n) if n and n > len(cols) else (cols[:n] if n else cols)
        return C.color_ramp_palette(cols, n or 9, space="lab")

    norm = normalize_palette_name(palette)
    if isinstance(norm, list):
        return get_colors(n, norm, kind=kind)

    # CNS curated cards
    if isinstance(norm, str) and norm.startswith("cns_"):
        card = _cns_card_by_id(norm)
        kind_l = kind.lower()
        if kind_l == "pair":
            return list(card.get("pair") or card["qualitative"][:2])[:2]
        if kind_l == "qualitative":
            base = card.get("qualitative") or card.get("colors") or []
            if n is None:
                return list(base[:8])
            return C.extend_discrete_palette(base, n) if n > len(base) else list(base[:n])
        if kind_l == "sequential":
            ramp = card.get("sequential") or card.get("qualitative")
            return C.color_ramp_palette(ramp, n or 7, space="lab")
        if kind_l == "diverging":
            ramp = card.get("diverging") or card.get("qualitative")
            return C.color_ramp_palette(ramp, n or 7, space="lab")
        # sequential_cmap / diverging as colormap sampling
        cmap = C.get_colormap(norm)
        nn = n or 7
        return [C.rgb_to_hex(np.array(cmap(t)[:3])) for t in np.linspace(0.06, 0.94, nn)]

    # Other palettes via common
    kind_l = kind.lower()
    if kind_l == "pair":
        base = C.get_qualitative_colors(2, norm)
        return list(base[:2])
    if kind_l == "qualitative":
        return list(C.get_qualitative_colors(n, norm))

    # continuous / diverging ramps sampled from official colormaps
    cmap = C.get_colormap(palette, kind=kind_l if kind_l in ("diverging", "sequential") else None)
    nn = int(n or 9)
    return [C.rgb_to_hex(np.array(cmap(t)[:3])) for t in np.linspace(0.05, 0.95, nn)]


def palette_metrics(colors: Sequence[str], background: str = "#FFFFFF") -> Dict[str, Any]:
    """Compute perceptual pairwise ΔE, colorblind-simulated ΔE, and WCAG contrast metrics for a palette."""
    cols = [str(c).upper() for c in colors]
    n = len(cols)
    if n == 0:
        return {"n": 0}
    pair_de = []
    for i in range(n):
        for j in range(i + 1, n):
            pair_de.append(C.delta_e(cols[i], cols[j]))
    deuter_cols = simulate_colorblind(cols, "deuter")
    protan_cols = simulate_colorblind(cols, "protan")
    cb_de = []
    for sim in (deuter_cols, protan_cols):
        for i in range(n):
            for j in range(i + 1, n):
                cb_de.append(C.delta_e(sim[i], sim[j]))
    min_de = float(min(pair_de)) if pair_de else 100.0
    cb_min_de = float(min(cb_de)) if cb_de else 100.0
    contrasts = [float(C.contrast_ratio(c, background)) for c in cols]
    # CBLind friendly criterion: for >=3 colors, distinguishable under deuter/protan (min ΔE >= 12);
    # for 2 colors slightly looser (>= 10); sequential/diverging ramps exempt from pairwise group rule
    cb_ok = (cb_min_de >= 12.0) if n >= 3 else (cb_min_de >= 10.0)
    white_ok = min(contrasts) >= 1.6  # very pale fills like yellow need dark border or darkening for thin lines
    return {
        "n": n,
        "min_pairwise_deltaE": round(min_de, 2),
        "colorblind_min_deltaE": round(cb_min_de, 2),
        "colorblind_friendly": cb_ok,
        "white_bg_contrast_min": round(min(contrasts), 2),
        "thin_line_safe_on_white": white_ok,
        "deuteranopia_preview": deuter_cols,
        "protanopia_preview": protan_cols,
    }


# Curated discrete schemes for recommendation (all canonical names verified resolvable via C.get_qualitative_colors)
_QUAL_SCHEMES = [
    ("ggsci_npg", "NPG (Nature 期刊经典)", "高饱和期刊经典配色，白底对比好，适合大多数分组比较、散点与条形图"),
    ("ggsci_aaas", "AAAS (Science 期刊经典)", "Science 系深蓝/正红/深绿高对比色，正式沉稳，适合 2–6 组独立分组"),
    ("colorblind", "Okabe-Ito 色盲安全重排", "专为色觉障碍读者优化的蓝/橙/蓝绿/紫红顺序，白底避开了浅黄，色盲下也可清晰区分"),
    ("ggsci_nejm", "NEJM (新英格兰医学杂志)", "医学期刊柔和暖冷平衡色板，适合临床分组与生存/森林类配图"),
    ("ggsci_lancet", "Lancet (柳叶刀)", "医学顶刊蓝/红/金/青搭配，辨识度强且优雅"),
    ("Dark2", "ColorBrewer Dark2", "深暗饱和色，特别适合折线图、拟合线、边缘线等细线条元素，绝不含浅黄看不清的问题"),
    ("Set2", "ColorBrewer Set2", "柔和粉彩填充色，非常适合大面积填充（条形、堆叠、热图注释、小提琴/山脊图），点线建议加深描边"),
    ("Set3", "ColorBrewer Set3", "12 色丰富浅彩色系，适合分组较多的分类条形/注释条（>8 组时扩展）"),
    ("Paired", "ColorBrewer Paired", "成对深浅色设计，特别适合“同一大类下的亚组配对”或双亲本/治疗前后对照结构"),
    ("Hiroshige", "MetBrewer Hiroshige", "浮世绘暖橙-米黄-天青-深靛蓝艺术配色，兼具美感和辨识度，适合散点、密度与梯度填充"),
]


def recommend_palettes(n_groups: Optional[int] = None, data_type: str = "categorical",
                       colorblind_safe: bool = False, style: Optional[str] = None,
                       background: str = "#FFFFFF", top_k: int = 4) -> List[Dict[str, Any]]:
    """Recommend palette schemes tailored to group count, data type, and colorblind safety.

    data_type: 'categorical' (discrete groups), 'sequential' (monotone values, density, abundance),
               'diverging' (centered values like r, Z-score, log2FC), 'pair' (2-group comparison).
    Returns list of dicts with keys: name, colors, rationale, metrics, and optional citation/url for CNS schemes.
    """
    kind = data_type.lower()
    results: List[Dict[str, Any]] = []

    if kind in ("sequential", "diverging"):
        seq = (kind == "sequential")
        base_cands = []
        if seq:
            base_cands = [
                ("scico_batlow", "scico batlow (科学感知均匀)", "蓝-青-橄榄-暖粉感知均匀连续色阶，色盲与黑白打印下灰度单调可读，适合热图与连续映射"),
                ("Blues", "ColorBrewer Blues", "纯净蓝白顺序色阶，直观表示从低到高的非负量（丰度、表达量、密度）"),
                ("viridis", "matplotlib viridis", "感知均匀、色盲友好、灰度单调的标准连续色阶"),
                ("YlOrRd", "ColorBrewer YlOrRd", "浅黄→橙→深红暖色顺序阶，适合强调高值热点（表达量、显著性）"),
            ]
        else:
            base_cands = [
                ("RdBu_r", "ColorBrewer RdBu_r (蓝负红正)", "期刊通用发散色阶：蓝色对应负值、红色对应正值、白色居中，适合相关系数 r、Z-score 与 log2FC"),
                ("scico_vik", "scico vik (蓝白棕红)", "科学色板感知均衡发散阶，两端深蓝与棕红对比柔和不刺眼，适合热图与相关性矩阵"),
                ("BrBG", "ColorBrewer BrBG", "青绿—白—棕发散色阶，对红绿色盲更友好的正负双向色阶"),
                ("PuOr", "ColorBrewer PuOr", "紫—白—橙发散色阶，避开红绿冲突，色盲辨识度好"),
            ]
        # Also include top CNS sequential/diverging ramps
        cns_cands = cns_cards()[:4]
        for nm, lbl, why in base_cands:
            cols = get_colors(9, nm, kind=kind)
            if not seq:
                # for diverging show 9-point ramp
                pass
            results.append({
                "name": nm, "label": lbl, "kind": kind, "colors": cols,
                "rationale": why,
                "metrics": palette_metrics(cols[::2][:5]),
                "source": "官方 R / Python 科学色板库",
            })
        for c in cns_cands:
            key = "sequential" if seq else "diverging"
            ramp = c.get(key) or c.get("qualitative")
            if ramp:
                results.append({
                    "name": c["id"], "label": f"CNS 色卡 {c['id']} ({c.get('journal')}) {kind}", "kind": kind,
                    "colors": C.color_ramp_palette(ramp, 9, space="lab"),
                    "rationale": f"源自 {c.get('journal')} 文献配色的 CNS 风格{'顺序' if seq else '发散'}色阶；{c.get('style_note', '')}",
                    "metrics": palette_metrics(c.get("qualitative", [])[:5]),
                    "citation": c.get("citation"), "url": c.get("url"),
                    "source": f"公众号「{c.get('wechat_account', 'CNS摸鱼办')}」精选 CNS 配色",
                })
        # rerank if colorblind_safe: scico and RdBu/BrBG first
        if colorblind_safe:
            cb_pref = ["scico_batlow", "viridis", "BrBG", "RdBu_r", "Blues"]
            results.sort(key=lambda r: cb_pref.index(r["name"]) if r["name"] in cb_pref else 99)
        return results[:max(top_k, 4)][:max(top_k, 1)]

    # Discrete / pair / categorical
    n_g = int(n_groups) if n_groups else None
    pair_mode = (kind == "pair") or (n_g == 2 and kind == "pair")

    # Curated 2-color pairs (all contrasty on white)
    curated_pairs = [
        ("Blue–Pink (CNS 柔蓝粉)", ["#5393C6", "#E390B0"], "柔和蓝粉双色，源自 Nature 2025 配色卡 cns_01，适合两组对照填充与散点，温馨且清晰", "cns_01"),
        ("NPG 红青对照", ["#E64B35", "#4DBBD5"], "Nature 经典珊瑚红与青蓝对比，暖冷分明、视觉张力强", "ggsci_npg"),
        ("Okabe-Ito 蓝橙", ["#0072B2", "#D55E00"], "色盲安全金标准蓝橙对：红/绿/蓝色盲下均高度可区分，白底对比度极佳", "colorblind"),
        ("AAAS 靛蓝正红", ["#3B4992", "#EE0000"], "Science 系深靛蓝与正红强烈对照，适合显著差异强调（如对照 vs 处理）", "ggsci_aaas"),
        ("Dark2 翠绿赭橙", ["#1B9E77", "#D95F02"], "深翠绿与赭橙互补色，色盲下仍具明度差，特别适合两条折线/拟合线对比", "Dark2"),
    ]

    # CNS curated qualitative candidates
    cns_choices = cns_cards(field_keyword=style) if style else cns_cards()
    if not cns_choices:
        cns_choices = cns_cards()

    if n_g is not None and n_g <= 2 or pair_mode:
        for lbl, cols, why, src in curated_pairs:
            m = palette_metrics(cols, background)
            results.append({"name": src, "label": lbl, "kind": "pair", "colors": cols, "rationale": why, "metrics": m, "source": "精选两组对照配色"})
        # add CNS pair colors from first few cards
        for c in cns_choices[:3]:
            pr = list(c.get("pair") or c["qualitative"][:2])
            results.append({
                "name": c["id"], "label": f"{c.get('zh_name', c['id'])} 双色", "kind": "pair", "colors": pr,
                "rationale": f"{c.get('style_note', '')}（来源期刊：{c.get('journal')}）",
                "metrics": palette_metrics(pr, background), "citation": c.get("citation"), "url": c.get("url"),
                "source": f"公众号「{c.get('wechat_account', 'CNS摸鱼办')}」",
            })
    else:
        n_need = n_g or 4
        for pname, lbl, why in _QUAL_SCHEMES:
            if pname == "Set3" and n_need <= 8:
                continue  # Set3 has pale yellow, less ideal for small n on white
            try:
                cols = get_colors(min(n_need, 12), pname, kind="qualitative")
                if n_need > len(cols):
                    cols = C.extend_discrete_palette(cols, n_need)
            except Exception:
                continue
            m = palette_metrics(cols[:n_need], background)
            note = why
            if not m["thin_line_safe_on_white"] and "Paired" not in pname:
                note += "（注：含较浅填充色，用于细散点/细线时建议加深描边 edgecolor 或改用深色序列）"
            results.append({
                "name": pname, "label": lbl, "kind": "categorical", "colors": cols,
                "rationale": note, "metrics": m, "source": "期刊官方色板库",
            })
        # add CNS qualitative cards
        for c in cns_choices[:6]:
            base = c.get("qualitative") or []
            cols = C.extend_discrete_palette(base, n_need) if n_need > len(base) else list(base[:n_need])
            m = palette_metrics(cols, background)
            results.append({
                "name": c["id"], "label": f"{c.get('zh_name', c['id'])}", "kind": "categorical", "colors": cols,
                "rationale": f"{c.get('style_note', '')}；推荐用于 {c.get('recommended_for', '多组比较')}（期刊：{c.get('journal')}）",
                "metrics": m, "citation": c.get("citation"), "url": c.get("url"),
                "source": f"公众号「{c.get('wechat_account', 'CNS摸鱼办')}」",
            })

    # Filter / sort for colorblind safety
    if colorblind_safe:
        cb_results = [r for r in results if r["metrics"].get("colorblind_friendly")]
        non_cb = [r for r in results if not r["metrics"].get("colorblind_friendly")]
        # prioritize colorblind safe then highest colorblind_min_deltaE
        cb_pref_names = {"colorblind": 0, "Dark2": 1, "ggsci_npg": 2}
        cb_results.sort(key=lambda r: (cb_pref_names.get(r["name"], 3), -r["metrics"].get("colorblind_min_deltaE", 0)))
        results = cb_results + non_cb
    else:
        # Default sensible order: NPG / AAAS / Okabe-Ito / pair specific first, CNS after core
        results.sort(key=lambda r: (0 if r["metrics"].get("colorblind_friendly") else 1, -r["metrics"].get("min_pairwise_deltaE", 0) * 0.15))
    return results[:top_k]


def draw_palette_card(palette: Any = "NPG", n: Optional[int] = 6, kind: str = "qualitative",
                      title: Optional[str] = None, figsize: Optional[Tuple[float, float]] = None,
                      show_colorblind: bool = True) -> mpl.figure.Figure:
    """Draw a clean vector color card: main swatch strip with hex codes + colorblind simulated strips + metrics.

    When palette is a CNS card id, also displays its pair colors and citation text at bottom.
    """
    norm = normalize_palette_name(palette) if isinstance(palette, str) else palette
    is_cns = isinstance(norm, str) and norm.startswith("cns_") and norm in C.palette_db().get("cns_guides", {})
    card = _cns_card_by_id(norm) if is_cns else None

    if kind in ("sequential", "diverging"):
        n_show = n or 9
    else:
        n_show = n or (len(card["pair"]) if (card and kind == "pair") else 6)

    colors = get_colors(n_show, palette, kind=kind)
    m = palette_metrics(colors)
    ncols = len(colors)

    h = 3.4 if show_colorblind else 2.3
    if card:
        h += 0.8
    fig, ax = plt.subplots(figsize=figsize or (max(8.2, ncols * 1.18 + 2.0), h))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, h)
    ax.axis("off")

    # Header title
    lbl_title = title or (f"CNS 色卡 {card['id']} · {card.get('zh_name')}" if card else f"调色板：{palette} ({kind})")
    ax.text(0.25, h - 0.28, lbl_title, fontsize=11.5, fontweight="bold", color="#1F2937", va="center")

    # Swatch strip geometry (rect width units)
    strip_w = 9.5
    left_x = 0.25
    sw = strip_w / ncols
    main_y = h - 1.25
    bar_h = 0.62

    def draw_strip(c_list, y0, h_row, label_left, with_hex=True, font_s=7.5):
        w_i = strip_w / len(c_list)
        for i, c_hex in enumerate(c_list):
            ax.add_patch(Rectangle((left_x + i * w_i, y0), w_i - 0.015, h_row, facecolor=c_hex, edgecolor="white", lw=0.5, zorder=3))
            if with_hex:
                tc = C.readable_text_color(c_hex)
                ax.text(left_x + (i + 0.5) * w_i, y0 + h_row / 2.0, c_hex, ha="center", va="center",
                        fontsize=font_s, fontweight="bold", color=tc, zorder=4, family="monospace")
        ax.text(left_x - 0.08, y0 + h_row / 2.0, label_left, ha="right", va="center", fontsize=8, fontweight="bold", color="#374151")

    draw_strip(colors, main_y, bar_h, "颜色", with_hex=True, font_s=7.5 if ncols <= 10 else 6)

    y_cur = main_y - 0.55
    if show_colorblind:
        draw_strip(simulate_colorblind(colors, "deuter"), y_cur, 0.40, "绿色盲模拟", with_hex=False)
        y_cur -= 0.55
        draw_strip(simulate_colorblind(colors, "protan"), y_cur, 0.40, "红色盲模拟", with_hex=False)

    # Metrics line
    met_txt = (f"两两最小 ΔE = {m['min_pairwise_deltaE']}   |   色盲模拟最小 ΔE = {m['colorblind_min_deltaE']}   |   "
               f"色盲友好: {'是 ✓' if m['colorblind_friendly'] else '部分颜色接近'}   |   白底最浅对比度 = {m['white_bg_contrast_min']}:1")
    ax.text(0.25, 0.52 if card else 0.25, met_txt, fontsize=8, color="#374151", va="center")

    if card:
        cite = card.get("citation") or ""
        src_line = f"来源期刊：{card.get('journal')}  |  领域：{card.get('field')}  |  风格：{card.get('style_note', '')}"
        ax.text(0.25, 0.78, src_line, fontsize=7.5, color="#4B5563", va="center")
        ax.text(0.25, 0.22, f"文献：{cite[:125]}" + ("…" if len(cite) > 125 else "") + f"   原文链接: {card.get('url')}",
                fontsize=6.6, color="#6B7280", va="center")

    ax.set_ylim(0, h + 0.05)
    ax.set_xlim(-1.05, 10.0)
    return fig


def draw_cns_gallery(query: Optional[str] = None, n_cols: int = 3, title: Optional[str] = None,
                     figsize: Optional[Tuple[float, float]] = None) -> mpl.figure.Figure:
    """Draw grid gallery of CNS color cards (all 36 by default, or filtered by field/journal keyword)."""
    if query is None or query == "" or query == "all":
        cards = cns_cards()
    else:
        cards = get_cns_card(query)
        if isinstance(cards, dict):
            cards = [cards]
    if not cards:
        cards = cns_cards()

    n = len(cards)
    n_rows = int(math.ceil(n / n_cols))
    card_w, card_h = 4.6, 1.35
    W = n_cols * card_w + 0.8
    H = n_rows * card_h + 1.3
    fig, ax = plt.subplots(figsize=figsize or (W * 1.45, H * 1.25))
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    ax.text(0.35, H - 0.38, title or f"CNS 顶刊配色色卡库（共 {n} 套，编号 cns_01 – cns_36）",
            fontsize=14, fontweight="bold", color="#1F2937", va="center")
    ax.text(0.35, H - 0.78, "配色来源：公众号「CNS摸鱼办」精选 CNS 文献配色解析；每卡附 8 色离散色板与双色搭配，调用时可用 cns_01 等编号。",
            fontsize=9, color="#4B5563", va="center")

    for idx, card in enumerate(cards):
        r, c = divmod(idx, n_cols)
        x0 = 0.35 + c * card_w
        y_top = H - 1.2 - r * card_h
        # card background box
        ax.add_patch(FancyBboxPatch((x0, y_top - card_h + 0.16), card_w - 0.26, card_h - 0.2,
                                    boxstyle="round,pad=0.04,rounding_size=0.1",
                                    facecolor="#FCFCFD", edgecolor="#E5E7EB", lw=0.8, zorder=1))
        cid = card["id"]
        zh_short = str(card.get("zh_name", ""))
        if "｜" in zh_short:
            zh_short = zh_short.split("｜", 1)[1]
        elif "|" in zh_short:
            zh_short = zh_short.split("|", 1)[1]
        # header row: bold ID badge + short title & journal
        ax.add_patch(Rectangle((x0 + 0.12, y_top - 0.44), 0.82, 0.26, facecolor="#2C3E50", edgecolor="none", zorder=3))
        ax.text(x0 + 0.53, y_top - 0.31, cid, ha="center", va="center", fontsize=8, fontweight="bold", color="white", zorder=4)
        ax.text(x0 + 1.02, y_top - 0.31, f"{zh_short[:14]}", fontsize=8.8, fontweight="bold", color="#1F2937", va="center", zorder=4)
        ax.text(x0 + card_w - 0.42, y_top - 0.31, str(card.get("journal", ""))[:22], fontsize=7.2, color="#6B7280", ha="right", va="center", zorder=4)

        # 8-color qualitative strip
        cols8 = (card.get("qualitative") or [])[:8]
        sw_w = (card_w - 0.54) / max(len(cols8), 1)
        y_bar = y_top - 0.82
        for k_i, hx in enumerate(cols8):
            bx = x0 + 0.14 + k_i * sw_w
            ax.add_patch(Rectangle((bx, y_bar), sw_w - 0.01, 0.26, facecolor=hx, edgecolor="none", zorder=3))
            ax.text(bx + sw_w / 2.0, y_bar - 0.10, hx.replace("#", ""), ha="center", va="top", fontsize=5.3, family="monospace", color="#374151")

        # pair indicator & field on bottom line
        pr = card.get("pair") or []
        if len(pr) >= 2:
            ax.text(x0 + 0.14, y_top - card_h + 0.24, "双色:", fontsize=6.5, color="#6B7280", va="center")
            ax.add_patch(Rectangle((x0 + 0.58, y_top - card_h + 0.18), 0.20, 0.14, facecolor=pr[0], edgecolor="none", zorder=3))
            ax.add_patch(Rectangle((x0 + 0.78, y_top - card_h + 0.18), 0.20, 0.14, facecolor=pr[1], edgecolor="none", zorder=3))
        ax.text(x0 + 1.12, y_top - card_h + 0.24, str(card.get("field", ""))[:22], fontsize=6.6, color="#6B7280", va="center")

    return fig
