# -*- coding: utf-8 -*-
"""Book figure map: 208 numbered figures (图3.1 – 图10.31) of 《R语言学术图表绘制》.

Maps every book figure to a concrete Python recipe function, preset kwargs, original R packages/geoms,
section number & page numbers (printed page and PDF page = printed + 10).
"""
from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional

from . import common as C

_CACHE: Optional[Dict[str, Dict[str, Any]]] = None


def load_book_figures() -> Dict[str, Dict[str, Any]]:
    global _CACHE
    if _CACHE is None:
        p = C.DATA_DIR / "book_figures.json"
        _CACHE = json.loads(p.read_text(encoding="utf-8"))
    return _CACHE


def normalize_fig_id(key: Any) -> Optional[str]:
    """Normalize '3.1', '图3.1', '图 3.1', 'Fig. 3.1', 'Figure3.1', 3.1 (float only when unambiguous - not used) to '3.1'."""
    if key is None:
        return None
    s = str(key).strip()
    s = re.sub(r"^(图|fig(?:ure)?\.?)\s*", "", s, flags=re.IGNORECASE).strip()
    m = re.match(r"^(\d{1,2})\s*[.\-–_]\s*(\d{1,2})$", s)
    if m:
        return f"{int(m.group(1))}.{int(m.group(2))}"
    return None


def get_figure(key: Any) -> Dict[str, Any]:
    """Get a book figure record by figure number ('9.39', '图9.39'), recipe id, or exact/substring caption.

    Returns a dict copy with an added 'key' field. Raises KeyError if nothing matches; for ambiguous text
    use search_figures(query) which returns all ranked candidates.
    """
    figs = load_book_figures()
    fid = normalize_fig_id(key)
    if fid and fid in figs:
        d = dict(figs[fid])
        d["key"] = fid
        return d
    s = str(key).strip()
    # exact full_caption or caption
    for k, v in figs.items():
        if s in (v["full_caption"], v["label"], v["caption"]):
            d = dict(v)
            d["key"] = k
            return d
    # unique substring of caption (e.g., '火山图' if unique, else raise suggesting search_figures)
    cands = search_figures(s)
    if len(cands) == 1:
        cands[0]["key"] = cands[0]["fig_id"]
        return cands[0]
    if cands:
        # prefer highest similarity > 0.85 to exact query
        qn = re.sub(r"\s+", "", s)
        top = [c for c in cands if re.sub(r"\s+", "", c["caption"]) == qn]
        if len(top) == 1:
            top[0]["key"] = top[0]["fig_id"]
            return top[0]
        raise KeyError(f"'{key}' matches {len(cands)} figures; use search_figures('{key}') or specify figure number like '图{cands[0]['fig_id']}'.")
    raise KeyError(f"No book figure matched '{key}'. Expected e.g. '6.11', '图9.12', or a caption keyword.")


def search_figures(query: str = "", chapter: Optional[int] = None, limit: int = 20) -> List[Dict[str, Any]]:
    """Search book figures by figure number, caption keyword, R package name, geom_*, or section title."""
    figs = load_book_figures()
    q = str(query or "").strip().lower()
    fid_q = normalize_fig_id(query) if q else None
    out = []
    for k, v in figs.items():
        if chapter is not None and int(v["chapter"]) != int(chapter):
            continue
        if fid_q:
            if v["fig_id"] == fid_q:
                d = dict(v)
                d["score"] = 1.0
                out.append(d)
            continue
        if not q:
            d = dict(v)
            d["score"] = 0.5
            out.append(d)
            continue
        cap_l = v["caption"].lower()
        pkgs_l = " ".join(v["packages"]).lower()
        geoms_l = " ".join(v["geoms"]).lower()
        sec_t = (v["section"] + " " + v["section_title"]).lower()
        score = 0.0
        if q in cap_l:
            score = 0.90 + min(len(q) / max(len(cap_l), 1), 1.0) * 0.09
        elif q in pkgs_l or q in geoms_l:
            score = 0.78
        elif q in sec_t:
            score = 0.65
        else:
            ratio = SequenceMatcher(None, q, cap_l).ratio()
            if ratio >= 0.45:
                score = ratio * 0.8
        if score > 0:
            d = dict(v)
            d["score"] = round(score, 4)
            out.append(d)
    out.sort(key=lambda x: (-x.get("score", 0), x["chapter"], x["fig_num"]))
    return out[:limit] if limit else out


def list_chapters() -> List[Dict[str, Any]]:
    """Return chapter summary: chapter number, figure count, min/max figure labels."""
    figs = load_book_figures()
    chs = {}
    for v in figs.values():
        chs.setdefault(v["chapter"], []).append(v["fig_id"])
    out = []
    names = {
        3: "ggplot2 与 tidyverse 快速入门", 4: "ggplot2 图形语法与主题拼图", 5: "学术配色与调色板",
        6: "基础图形系列（散点/折线/条形/箱线/饼图）", 7: "统计检验、降维、生存与森林图",
        8: "文本字体、自定义图例、双Y轴、分面与嵌套热图", 9: "期刊进阶图（火山/热图/云雨/桑基/层级/生信/表格等）",
        10: "个性化与复杂组合图（Mantel/网络/Circos/组合热图等）",
    }
    for ch in sorted(chs.keys()):
        ids = sorted(chs[ch], key=lambda x: int(x.split(".")[1]))
        out.append({"chapter": ch, "title": names.get(ch, f"第{ch}章"), "count": len(ids), "first": f"图{ids[0]}", "last": f"图{ids[-1]}"})
    return out


def coverage_summary() -> Dict[str, Any]:
    figs = load_book_figures()
    return {
        "total_figures": len(figs),
        "by_chapter": {c["chapter"]: c["count"] for c in list_chapters()},
        "unique_recipe_functions_used": len({v["recipe_id"] for v in figs.values()}),
    }
