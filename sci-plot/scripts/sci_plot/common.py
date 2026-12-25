# -*- coding: utf-8 -*-
"""Core utilities for sci-plot: fonts, style, palettes, statistics, geometry, label repel, I/O.

All functions are cross-platform (Windows / macOS / Linux) and self-contained
(matplotlib + numpy + pandas + scipy + networkx only; scipy.stats for tests).
"""
from __future__ import annotations

import json
import math
import os
import warnings
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle, Circle, FancyArrowPatch, PathPatch
from matplotlib.path import Path as MplPath
from scipy import stats as sps

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPTS_DIR = Path(__file__).resolve().parent.parent          # .../scripts
SKILL_ROOT = SCRIPTS_DIR.parent                                # .../sci-plot
DATA_DIR = SKILL_ROOT / "assets" / "data"
EXAMPLES_DIR = SKILL_ROOT / "assets" / "examples"

# ---------------------------------------------------------------------------
# Color math (sRGB <-> linear <-> XYZ <-> CIELAB) -- pure numpy, dependency-free
# ---------------------------------------------------------------------------
_RGB2XYZ = np.array([
    [0.4124564, 0.3575761, 0.1804375],
    [0.2126729, 0.7151522, 0.0721750],
    [0.0193339, 0.1191920, 0.9503041],
], dtype=float)
_XYZ2RGB = np.linalg.inv(_RGB2XYZ)
_D65 = np.array([0.95047, 1.0, 1.08883], dtype=float)


def hex_to_rgb(hex_str: str) -> np.ndarray:
    """'#RRGGBB' or 'RRGGBB' -> float RGB in [0, 1]."""
    h = str(hex_str).strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) >= 6:
        h = h[:6]
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def rgb_to_hex(rgb: Sequence[float]) -> str:
    arr = np.clip(np.asarray(rgb, dtype=float), 0.0, 1.0)
    ints = np.clip(np.round(arr * 255.0), 0, 255).astype(int)
    return "#{:02X}{:02X}{:02X}".format(int(ints[0]), int(ints[1]), int(ints[2]))


def is_hex_color(obj: Any) -> bool:
    if not isinstance(obj, str):
        return False
    s = obj.strip().lstrip("#")
    return len(s) in (3, 6, 8) and all(ch in "0123456789abcdefABCDEF" for ch in s)


def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _linear_to_srgb(c: np.ndarray) -> np.ndarray:
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * (c ** (1.0 / 2.4)) - 0.055)


def rgb_to_lab(rgb: Sequence[float]) -> np.ndarray:
    xyz = _srgb_to_linear(np.asarray(rgb, dtype=float)) @ _RGB2XYZ.T
    t = xyz / _D65
    f = np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    return np.array([116.0 * f[1] - 16.0, 500.0 * (f[0] - f[1]), 200.0 * (f[1] - f[2])])


def lab_to_rgb(lab: Sequence[float]) -> np.ndarray:
    lab = np.asarray(lab, dtype=float)
    fy = (lab[0] + 16.0) / 116.0
    fx = fy + lab[1] / 500.0
    fz = fy - lab[2] / 200.0

    def inv(u):
        u3 = u ** 3
        return np.where(u3 > 0.008856, u3, (u - 16.0 / 116.0) / 7.787)

    xyz = np.array([inv(fx), inv(fy), inv(fz)]) * _D65
    return np.clip(_linear_to_srgb(xyz @ _XYZ2RGB.T), 0.0, 1.0)


def hex_to_lab(hex_str: str) -> np.ndarray:
    return rgb_to_lab(hex_to_rgb(hex_str))


def delta_e(c1: str, c2: str) -> float:
    """CIE76 DeltaE in CIELAB."""
    return float(np.linalg.norm(hex_to_lab(c1) - hex_to_lab(c2)))


def relative_luminance(hex_str: str) -> float:
    """WCAG relative luminance (0=black, 1=white)."""
    lin = _srgb_to_linear(hex_to_rgb(hex_str))
    return float(0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2])


def contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = sorted([relative_luminance(c1), relative_luminance(c2)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def readable_text_color(bg_hex: str) -> str:
    return "#111111" if contrast_ratio(bg_hex, "#FFFFFF") < 3.4 else "#FFFFFF"


def lab_interp(c1: str, c2: str, t: float) -> str:
    """In-gamut CIELAB interpolation between two hex colors."""
    return color_ramp_palette([c1, c2], 101)[int(round(np.clip(t, 0, 1) * 100))]


def color_ramp_palette(colors: Sequence[str], n: int, space: str = "lab") -> List[str]:
    """Equivalent of R's colorRampPalette(colors)(n)."""
    cols = [c for c in colors if c is not None]
    if not cols:
        return ["#1F77B4"] * max(1, n)
    n = int(max(1, n))
    if len(cols) == 1:
        return [cols[0]] * n
    xs = np.linspace(0.0, len(cols) - 1, n)
    if space.lower() == "rgb":
        rgb = np.array([hex_to_rgb(c) for c in cols])
        return [rgb_to_hex(np.array([np.interp(x, np.arange(len(cols)), rgb[:, k]) for k in range(3)])) for x in xs]
    labs = np.array([hex_to_lab(c) for c in cols])
    out = []
    for x in xs:
        lab = np.array([np.interp(x, np.arange(len(cols)), labs[:, k]) for k in range(3)])
        # binary search chroma scale into sRGB gamut
        lo, hi = 0.0, 1.0
        for _ in range(20):
            mid = (lo + hi) / 2
            cand = lab.copy()
            cand[1] *= mid
            cand[2] *= mid
            fy = (cand[0] + 16) / 116.0
            fx = fy + cand[1] / 500.0
            fz = fy - cand[2] / 200.0
            iv = lambda u: u ** 3 if u ** 3 > 0.008856 else (u - 16 / 116) / 7.787
            raw_lin = np.array([iv(fx), iv(fy), iv(fz)]) * _D65 @ _XYZ2RGB.T
            if np.all(raw_lin >= -0.003) and np.all(raw_lin <= 1.003):
                lo = mid
            else:
                hi = mid
        cand = lab.copy()
        cand[1] *= lo
        cand[2] *= lo
        out.append(rgb_to_hex(lab_to_rgb(cand)))
    return out


def extend_discrete_palette(base_colors: Sequence[str], n: int) -> List[str]:
    """Extend an ordered qualitative list to n colors while keeping the first len(base) intact.

    Insert Lab midpoints into the largest remaining color gap so all added colors are distinct.
    """
    base = [str(c) for c in base_colors]
    n = int(max(1, n))
    if len(base) == 0:
        return ggplot_hue_colors(n)
    if len(base) == 1:
        return base * n if n == 1 else color_ramp_palette(base + ["#FFFFFF"], n)
    if n <= len(base):
        return base[:n]
    out = list(base)
    guard = 0
    while len(out) < n and guard < 400:
        guard += 1
        best = (-1.0, 0, 1)
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                d = delta_e(out[i], out[j])
                if d > best[0]:
                    best = (d, i, j)
        _, i, j = best
        added = False
        for t in (0.5, 0.35, 0.65, 0.25, 0.75):
            for dl in (0.0, -10.0, 10.0, -18.0):
                la = hex_to_lab(out[i]) * (1 - t) + hex_to_lab(out[j]) * t
                la[0] = float(np.clip(la[0] + dl, 20, 88))
                hx = rgb_to_hex(lab_to_rgb(la))
                if all(delta_e(hx, e) >= 12.0 for e in out):
                    out.append(hx)
                    added = True
                    break
            if added:
                break
        if not added:
            out.extend(ggplot_hue_colors(5))
    return out[:n]


# ---------------------------------------------------------------------------
# ggplot2 HCL default hue palette (exact CIELUV formula)
# ---------------------------------------------------------------------------
def _hcl_to_hex(h: float, c: float, l: float) -> str:
    """Polar CIELUV (h in degrees, chroma c, lightness L*) -> sRGB hex (R grDevices::hcl)."""
    hr = math.radians(h)
    u = c * math.cos(hr)
    v = c * math.sin(hr)
    if l <= 0:
        return "#000000"
    # D65 reference white from XYZ [95.047, 100, 108.883]
    xn, yn, zn = 0.950456, 1.0, 1.088754
    denom_w = xn + 15.0 * yn + 3.0 * zn
    un = 4.0 * xn / denom_w
    vn = 9.0 * yn / denom_w
    up = u / (13.0 * l) + un
    vp = v / (13.0 * l) + vn
    Y = ((l + 16.0) / 116.0) ** 3 if l > 8.0 else l / 903.3
    X = Y * (9.0 * up) / (4.0 * vp)
    Z = Y * (12.0 - 3.0 * up - 20.0 * vp) / (4.0 * vp)
    # XYZ scaled 0..100 -> sRGB matrix expects 0..1
    xyz = np.array([X, Y, Z])
    rgb_lin = xyz @ _XYZ2RGB.T
    srgb = np.where(rgb_lin <= 0.0031308, 12.92 * rgb_lin, 1.055 * np.power(np.maximum(rgb_lin, 1e-12), 1 / 2.4) - 0.055)
    return rgb_to_hex(srgb)


def ggplot_hue_colors(n: int) -> List[str]:
    n = int(max(1, n))
    # R scales::hue_pal: h = c(0, 360) + 15 for n<=8; rotate start so n=2 gives #F8766D,#00BFC4
    # ggplot2 hue_pal()(n) actually uses h = seq(15, 375, length.out=n+1)[1:n] with rotate=0
    return ggplot_hue_exact(n)


# Fix ggplot_hue default offsets per R scales::hue_pal: h=c(0,360)+15 for small n
def ggplot_hue_exact(n: int, h_start: float = 15.0, h_end: float = None, c: float = 100.0, l: float = 65.0) -> List[str]:
    n = int(max(1, n))
    if h_end is None:
        h_end = h_start + 360.0 if n == 1 else h_start + 360 * (n - 1) / n
    hs = np.linspace(h_start, h_end, n)
    return [_hcl_to_hex(float(h), c, l) for h in hs]


# ---------------------------------------------------------------------------
# Font & style configuration (cross-platform, Chinese + math safe)
# ---------------------------------------------------------------------------
_STYLE_INITIALIZED = False
_CJK_FONT_CACHE: Optional[str] = None


def _register_extra_fonts() -> None:
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/arphic/uming.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
    ]
    known_files = {str(Path(f.fname).resolve()).lower() for f in font_manager.fontManager.ttflist if getattr(f, "fname", None)}
    for f in candidates:
        if os.path.exists(f) and f.lower() not in known_files:
            try:
                font_manager.fontManager.addfont(f)
            except Exception:
                pass


def get_cjk_font_name() -> Optional[str]:
    """Return an exact family name present in fontManager.ttflist that covers Chinese."""
    global _CJK_FONT_CACHE
    if _CJK_FONT_CACHE is not None:
        return _CJK_FONT_CACHE or None
    _register_extra_fonts()
    known_names = {f.name for f in font_manager.fontManager.ttflist}
    for name in [
        "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "Noto Sans CJK JP",
        "Hiragino Sans GB", "SimHei", "Heiti SC", "WenQuanYi Zen Hei",
        "Droid Sans Fallback", "Arial Unicode MS", "AR PL UMing CN", "DengXian",
    ]:
        if name in known_names:
            _CJK_FONT_CACHE = name
            return name
    # Verify glyph support of first registered font with CJK in name
    for f in font_manager.fontManager.ttflist:
        if "CJK" in f.name or "YaHei" in f.name or "Hei" in f.name or "PingFang" in f.name:
            try:
                ft = font_manager.get_font(f.fname)
                cm = ft.get_charmap()
                if 0x4E2D in cm:
                    _CJK_FONT_CACHE = f.name
                    return f.name
            except Exception:
                continue
    _CJK_FONT_CACHE = ""
    return None


def available_font_name(preferred: Sequence[str]) -> str:
    known = {f.name for f in font_manager.fontManager.ttflist}
    for p in preferred:
        if p in known:
            return p
    return preferred[0] if preferred else "sans-serif"


def apply_style(
    base_font_size: float = 8.0,
    font: Optional[str] = None,
    theme: str = "sci",
    grid: bool = False,
    spine_top_right: bool = False,
) -> Dict[str, Any]:
    """Apply publication-grade rcParams.

    Default theme 'sci': clean white background, outward ticks, top/right spines off,
    PDF editable TrueType text (fonttype=42), Chinese font auto-selection.
    'ggplot' / 'classic_grey': book ggplot2 default grey panel background with white grid.
    """
    global _STYLE_INITIALIZED
    cjk = get_cjk_font_name()
    latin = available_font_name(["Arial", "Liberation Sans", "Helvetica", "DejaVu Sans"])
    if font:
        fam = font
    elif cjk:
        # Putting a CJK-capable family first ensures Chinese labels never become tofu boxes;
        # CJK sans fonts include clean Latin glyphs as well.
        fam = cjk
    else:
        fam = latin

    grey = theme in ("ggplot", "grey", "gray", "classic_grey", "ggplot_grey")
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [fam, latin, "DejaVu Sans"],
        "font.size": base_font_size,
        "axes.titlesize": base_font_size * 1.15,
        "axes.labelsize": base_font_size,
        "xtick.labelsize": base_font_size * 0.92,
        "ytick.labelsize": base_font_size * 0.92,
        "legend.fontsize": base_font_size * 0.88,
        "legend.title_fontsize": base_font_size * 0.92,
        "axes.unicode_minus": False,
        "axes.linewidth": 0.8,
        "axes.labelcolor": "#111111",
        "text.color": "#111111",
        "xtick.color": "#222222",
        "ytick.color": "#222222",
        "xtick.direction": "out" if not grey else "in",
        "ytick.direction": "out" if not grey else "in",
        "xtick.major.width": 0.7,
        "ytick.major.width": 0.7,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "axes.spines.top": spine_top_right,
        "axes.spines.right": spine_top_right,
        "axes.facecolor": "#EBEBEB" if grey else "white",
        "figure.facecolor": "white",
        "axes.grid": bool(grid or grey),
        "grid.color": "white" if grey else "#E6E8EB",
        "grid.linewidth": 0.6 if grey else 0.5,
        "grid.alpha": 1.0 if grey else 0.8,
        "legend.frameon": False,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
        "mathtext.fontset": "dejavusans",
        "figure.dpi": 120,
    })
    _STYLE_INITIALIZED = True
    return {"font": fam, "latin": latin, "cjk": cjk, "theme": theme}


def ensure_style() -> None:
    global _STYLE_INITIALIZED
    if not _STYLE_INITIALIZED:
        apply_style()


def new_figure(width: float = 6.4, height: float = 4.8, nrows: int = 1, ncols: int = 1, **kwargs):
    ensure_style()
    if nrows == 1 and ncols == 1:
        fig, ax = plt.subplots(figsize=(width, height), **kwargs)
        return fig, ax
    return plt.subplots(nrows, ncols, figsize=(width, height), **kwargs)


# ---------------------------------------------------------------------------
# Palette database & resolution
# ---------------------------------------------------------------------------
_PAL_DB: Optional[dict] = None


def palette_db() -> dict:
    global _PAL_DB
    if _PAL_DB is None:
        with open(DATA_DIR / "palettes.json", encoding="utf-8") as f:
            _PAL_DB = json.load(f)
    return _PAL_DB


def list_palettes(family: Optional[str] = None, kind: Optional[str] = None, keyword: Optional[str] = None) -> List[Dict[str, Any]]:
    """List palette entries with metadata (family, name, type, colors, n_colors, source)."""
    db = palette_db()
    rows = []
    families = [family] if family else list(db.keys())
    for fam in families:
        key_fam = fam
        if fam.lower() not in {k.lower() for k in db}:
            matches = [k for k in db if k.lower().startswith(fam.lower())]
        else:
            matches = [k for k in db if k.lower() == fam.lower()]
        if not matches and fam == "cns":
            matches = ["cns_guides"]
        for mk in matches:
            val = db[mk]
            if mk == "ggplot_hue":
                rows.append({"family": "ggplot_hue", "name": "ggplot_hue", "type": "qualitative",
                             "colors": val["5"], "n_colors": 5, "colorblind_friendly": False})
            elif isinstance(val, dict):
                for k, v in val.items():
                    if not isinstance(v, dict):
                        continue
                    t = v.get("type", "qualitative")
                    cols = v.get("colors") or v.get("qualitative") or []
                    if kind and kind.lower() not in str(t).lower():
                        continue
                    if keyword and keyword.lower() not in (k + " " + str(v.get("zh_name", "")) + " " + str(v.get("journal", ""))).lower():
                        continue
                    rows.append({
                        "family": mk, "name": k, "type": t,
                        "colors": cols, "n_colors": len(cols),
                        "colorblind_friendly": v.get("colorblind_friendly"),
                        "zh_name": v.get("zh_name", ""),
                        "journal": v.get("journal", ""),
                    })
            elif isinstance(val, list):
                pass
    # family label alias normalization
    for r in rows:
        if r["family"] == "extra":
            pass
    return rows


def resolve_palette_spec(palette: Any, kind: str = "qualitative") -> Dict[str, Any]:
    """Resolve a palette name (or hex list) to {'family','name','colors','type','colormap','entry'}."""
    db = palette_db()
    if palette is None:
        palette = "okabe_ito" if kind == "qualitative" else "viridis_like"
    if isinstance(palette, (list, tuple, np.ndarray)):
        cols = [str(c) for c in palette]
        return {"family": "custom", "name": "custom", "colors": cols, "type": kind, "entry": None}
    s = str(palette).strip()
    if "," in s and "#" in s:
        return {"family": "custom", "name": "custom", "colors": [x.strip() for x in s.split(",") if x.strip()], "type": kind, "entry": None}
    if is_hex_color(s):
        return {"family": "custom", "name": s, "colors": [s], "type": kind, "entry": None}

    low = s.lower()
    # Direct list aliases
    if low in ("hue", "default", "ggplot", "ggplot2", "ggplot_hue"):
        return {"family": "ggplot_hue", "name": "ggplot_hue", "colors": db["ggplot_hue"]["8"], "type": "qualitative", "entry": db["ggplot_hue"]}
    if low in ("viridis", "plasma", "magma", "inferno", "cividis", "turbo", "bwr", "coolwarm", "seismic", "blues", "reds", "greys", "spectral"):
        cmap_name = {"viridis_like": "viridis", "spectral": "Spectral", "bwr": "bwr", "coolwarm": "coolwarm", "seismic": "seismic", "blues": "Blues", "reds": "Reds", "greys": "Greys"}.get(low, low)
        cm = mpl.colormaps[cmap_name]
        cols = [rgb_to_hex(cm(x)) for x in np.linspace(0.05, 0.95, 8)]
        return {"family": "mpl", "name": cmap_name, "colors": cols, "type": kind, "colormap": cmap_name, "entry": None}

    # Search families in sensible priority order
    search = []
    if low.startswith("cns_"):
        search = ["cns_guides"]
    elif low.startswith("ggsci_"):
        search = ["ggsci"]
    elif low.startswith("scico_cat_"):
        search = ["scico"]
    elif low.startswith("scico_"):
        search = ["scico"]
    elif low in db.get("RColorBrewer", {}):
        search = ["RColorBrewer"]
    # Try exact matches across families
    exact_hits = []
    for fam in ["cns_guides", "RColorBrewer", "wesanderson", "MetBrewer", "scico", "ggsci", "extra"]:
        d = db.get(fam, {})
        if s in d:
            exact_hits.append((fam, s, d[s]))
        else:
            for k, v in d.items():
                if isinstance(v, dict) and k.lower() == low:
                    exact_hits.append((fam, k, v))
                    break
    if exact_hits:
        # If user asked for qualitative (default) and first hit is a scico diverging/sequential
        # and user typed a bare scico name like 'batlow', prefer exact matching entries first.
        chosen = exact_hits[0]
        # Prefer ggsci alias with exact match (e.g. npg) naturally chosen
        fam, name, entry = chosen
        return _entry_to_spec(fam, name, entry, kind)

    # Prefix alias handling: 'npg' -> ggsci_npg ; 'aaas' -> ggsci_aaas ; 'batlow' -> scico_batlow
    if f"ggsci_{low}" in db.get("ggsci", {}):
        name = f"ggsci_{low}"
        return _entry_to_spec("ggsci", name, db["ggsci"][name], kind)
    if f"scico_{low}" in db.get("scico", {}):
        name = f"scico_{low}"
        return _entry_to_spec("scico", name, db["scico"][name], kind)
    # Substring match in CNS journal / field / zh_name if user says e.g. 'Nature' or '肿瘤'
    if kind != "colormap":
        for k, v in db.get("cns_guides", {}).items():
            blob = f"{k} {v.get('journal','')} {v.get('field','')} {v.get('zh_name','')} {v.get('post_title','')}".lower()
            if low in blob and len(low) >= 2:
                return _entry_to_spec("cns_guides", k, v, kind)
    raise ValueError(
        f"Unknown palette '{palette}'. Use list_palettes() or palettes.py to search "
        f"(RColorBrewer, wesanderson, MetBrewer, scico, ggsci, cns_01..cns_36, okabe_ito, tol_*, hex list)."
    )


def _entry_to_spec(fam: str, name: str, entry: dict, kind: str) -> Dict[str, Any]:
    etype = entry.get("type", "qualitative")
    if fam == "cns_guides":
        k_kind = kind
        if k_kind in ("qualitative", "categorical", "discrete"):
            cols = entry["qualitative"]
            return {"family": fam, "name": name, "colors": list(cols), "type": "qualitative", "colormap": None, "entry": entry}
        if k_kind in ("pair", "two_group", "2group"):
            return {"family": fam, "name": name, "colors": list(entry["pair"]), "type": "pair", "colormap": None, "entry": entry}
        if k_kind in ("sequential_alt", "alt"):
            cols = entry.get("sequential_alt") or entry["sequential"]
            return {"family": fam, "name": name, "colors": list(cols), "type": "sequential",
                    "colormap": LinearSegmentedColormapSpec(name + "_alt", cols).mpl_name, "entry": entry}
        cols = entry.get(kind) or entry.get("diverging") if kind == "diverging" else entry.get("sequential")
        cols = cols or entry["sequential"]
        sub_t = "diverging" if kind == "diverging" else "sequential"
        cmap = LinearSegmentedColormapSpec(f"{name}_{kind}", cols).mpl_name
        return {"family": fam, "name": name, "colors": list(cols), "type": sub_t, "colormap": cmap, "entry": entry}

    t = entry.get("type", "qualitative")
    cols = entry.get("colors", [])
    cont = entry.get("continuous_colors") or []
    cmap = entry.get("colormap") or entry.get("colormap_mpl")
    want_cm = kind in ("sequential", "diverging") or t in ("sequential", "diverging")
    if want_cm and (cont or cols):
        use_cols = cont if cont else cols
        if not cmap or (cont and kind in ("sequential", "diverging")):
            cmap = LinearSegmentedColormapSpec(f"{fam}_{name}_cm", use_cols).mpl_name
    return {"family": fam, "name": name, "colors": list(cols), "type": t, "colormap": cmap, "entry": entry}


_REGISTERED_CMAPS = {}


class LinearSegmentedColormapSpec:
    def __init__(self, name: str, colors: Sequence[str], diverging_mid: bool = False):
        self.name = name
        self.colors = list(colors)
        self.mpl_name = f"sci_{re_safe(name)}_{len(colors)}"
        if self.mpl_name not in _REGISTERED_CMAPS:
            cm = mcolors.LinearSegmentedColormap.from_list(self.mpl_name, self.colors, N=256)
            try:
                mpl.colormaps.register(cm, name=self.mpl_name, force=True)
            except Exception:
                pass
            _REGISTERED_CMAPS[self.mpl_name] = cm
        self.cmap = _REGISTERED_CMAPS[self.mpl_name]


def re_safe(s: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in s)


def _hex_to_lab_rgb(hex_c: str) -> np.ndarray:
    """Convert hex sRGB to CIE L*a*b* (D65) for perceptual color distance."""
    rgb = np.array(mcolors.to_rgb(hex_c), dtype=float)
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124564, 0.3575761, 0.1804375],
                  [0.2126729, 0.7151522, 0.0721750],
                  [0.0193339, 0.1191920, 0.9503041]])
    xyz = (M @ lin) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    return np.array([116.0 * f[1] - 16.0, 500.0 * (f[0] - f[1]), 200.0 * (f[1] - f[2])])


def get_qualitative_colors(n: int, palette: Any = None, cns_kind: str = "qualitative") -> List[str]:
    """Return n discrete hex colors for n groups (uses official by_n tables when available)."""
    n = int(max(1, n))
    if palette is None:
        if n == 1:
            return ["#3360A7"]
        npg_entry = db["ggsci"].get("ggsci_npg") if (db := palette_db()) else None
        base_npg = npg_entry["colors"] if npg_entry else ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        return extend_discrete_palette(base_npg, n)
    spec = resolve_palette_spec(palette, cns_kind if cns_kind != "qualitative" else "qualitative")
    cols = spec["colors"]
    if spec["family"] == "ggplot_hue":
        return db_ggplot_hue(n)
    entry = spec.get("entry") or {}
    by_n = entry.get("by_n") or {}
    if str(n) in by_n and spec["type"] in ("qualitative", "categorical", "sequential"):
        # exact official discrete palette for n groups
        got = [c.upper() for c in by_n[str(n)]]
        return extend_discrete_palette(got, n) if len(got) < n else got[:n]
    if n <= len(cols) and spec["type"] in ("qualitative", "categorical"):
        if n < len(cols) and len(cols) >= 2:
            # MaxMin CIELAB distance subset selection for maximum pairwise distinguishability
            lab = np.array([_hex_to_lab_rgb(c) for c in cols])
            chosen_idx = [0]
            for _ in range(n - 1):
                rem = [i for i in range(len(cols)) if i not in chosen_idx]
                best_i, best_d = rem[0], -1.0
                for ri in rem:
                    d_min = min(float(np.sum((lab[ri] - lab[ci]) ** 2)) for ci in chosen_idx)
                    if d_min > best_d:
                        best_d, best_i = d_min, ri
                chosen_idx.append(best_i)
            return [cols[i] for i in chosen_idx]
        return list(cols[:n])
    if spec["type"] in ("diverging", "sequential") or spec.get("colormap"):
        cm = mpl.colormaps[spec["colormap"]] if spec.get("colormap") else get_colormap(palette)
        if spec["type"] == "diverging":
            slots = [0.10, 0.90, 0.26, 0.74, 0.03, 0.97, 0.38, 0.62]
            pos = slots[:n] if n <= len(slots) else np.linspace(0.05, 0.95, n * 2 + 1)[::2]
            return [rgb_to_hex(cm(float(x))) for x in pos[:n]]
        return [rgb_to_hex(cm(float(x))) for x in np.linspace(0.15, 0.90, n)]
    if n <= len(cols):
        return list(cols[:n])
    return extend_discrete_palette(cols, n)


def db_ggplot_hue(n: int) -> List[str]:
    db = palette_db()
    if str(n) in db["ggplot_hue"]:
        return list(db["ggplot_hue"][str(n)])
    return ggplot_hue_exact(n)


def get_colormap(palette: Any = None, kind: Optional[str] = None, reverse: bool = False):
    """Return matplotlib Colormap. Accepts names like 'RdBu_r', 'scico_vik', 'cns_03' (diverging), hex list."""
    if palette is None:
        if kind == "diverging":
            palette = "RdBu"
        elif kind == "sequential":
            palette = "scico_batlow"
        else:
            palette = "RdBu"
    if isinstance(palette, (list, tuple)):
        return LinearSegmentedColormapSpec("custom_cm", list(palette)).cmap.reversed() if reverse else LinearSegmentedColormapSpec("custom_cm", list(palette)).cmap
    s = str(palette).strip()
    low = s.lower()
    # Reverse suffix convention
    rev = reverse
    if low.endswith("_r") and (low[:-2] in palette_db().get("RColorBrewer", {}) or low[:-2] in mpl.colormaps):
        s = s[:-2]
        rev = not rev
        low = s.lower()
    # Matplotlib builtin name
    mpl_names_lower = {n.lower(): n for n in mpl.colormaps}
    if s in mpl.colormaps:
        return mpl.colormaps[s].reversed() if rev else mpl.colormaps[s]
    if low in mpl_names_lower:
        cm = mpl.colormaps[mpl_names_lower[low]]
        return cm.reversed() if rev else cm
    # For CNS palette default kind: diverging if diverging and kind diverging else sequential
    if low.startswith("cns_") or low.isdigit():
        skind = kind if kind in ("diverging", "sequential") else "sequential"
        spec = resolve_palette_spec(s, skind)
    else:
        # If RColorBrewer diverging and kind=='sequential' vs 'diverging' still use its own type colors
        spec = resolve_palette_spec(s, kind or "qualitative")
        if spec["family"] in ("RColorBrewer", "scico") and spec["type"] in ("sequential", "diverging"):
            pass
        elif kind == "diverging" and spec["type"] not in ("diverging",) and spec["family"] == "cns_guides":
            spec = resolve_palette_spec(s, "diverging")
    cols = spec["colors"]
    if spec["type"] == "diverging" and len(cols) >= 3:
        # expand 5-stop to 11 stops for smooth gradient
        cm = LinearSegmentedColormapSpec(f"{spec['family']}_{spec['name']}_div", cols).cmap
    else:
        cm = LinearSegmentedColormapSpec(f"{spec['family']}_{spec['name']}_{kind}", cols).cmap
    return cm.reversed() if rev else cm


def make_norm(values: Sequence[float], diverging: bool = False, midpoint: float = 0.0,
              vmin: Optional[float] = None, vmax: Optional[float] = None):
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return mcolors.Normalize(0, 1)
    lo = float(np.min(arr)) if vmin is None else float(vmin)
    hi = float(np.max(arr)) if vmax is None else float(vmax)
    if diverging:
        m = float(midpoint)
        max_abs = max(abs(lo - m), abs(hi - m), 1e-6)
        if vmin is None:
            lo = m - max_abs
        if vmax is None:
            hi = m + max_abs
        return mcolors.TwoSlopeNorm(vmin=lo, vcenter=m, vmax=hi)
    if abs(hi - lo) < 1e-12:
        hi = lo + 1.0
    return mcolors.Normalize(vmin=lo, vmax=hi)


# ---------------------------------------------------------------------------
# DataFrame loading, column mapping, matrix conversion
# ---------------------------------------------------------------------------
def load_table(path_or_data: Any, sheet: int | str = 0, delimiter: Optional[str] = None) -> pd.DataFrame:
    """Load CSV/TSV/TXT/XLSX/XLS/JSON or pass-through DataFrame/dict/ndarray/list."""
    if isinstance(path_or_data, pd.DataFrame):
        return path_or_data.copy()
    if isinstance(path_or_data, dict):
        return pd.DataFrame(path_or_data)
    if isinstance(path_or_data, (list, tuple)):
        return pd.DataFrame(path_or_data)
    if isinstance(path_or_data, np.ndarray):
        if path_or_data.ndim == 2:
            cols = [f"V{i+1}" for i in range(path_or_data.shape[1])]
            return pd.DataFrame(path_or_data, columns=cols)
        raise ValueError("1D ndarray requires column name context")
    p = Path(path_or_data)
    if not p.exists():
        raise FileNotFoundError(f"Data file not found: {p}")
    ext = p.suffix.lower()
    if ext in (".xlsx", ".xls", ".xlsm"):
        return pd.read_excel(p, sheet_name=sheet)
    if ext == ".json":
        return pd.read_json(p)
    if ext in (".parquet", ".pq"):
        return pd.read_parquet(p)
    if delimiter:
        return pd.read_csv(p, sep=delimiter)
    if ext == ".csv":
        try:
            return pd.read_csv(p)
        except Exception:
            return pd.read_csv(p, encoding="utf-8-sig")
    # .tsv / .txt / other: sniff separator from first non-empty line
    first_line = ""
    with open(p, encoding="utf-8-sig", errors="ignore") as f:
        for line in f:
            if line.strip():
                first_line = line
                break
    counts = {sep: first_line.count(sep) for sep in ["\t", ",", ";", "|"]}
    sep = max(counts, key=counts.get)
    if counts[sep] == 0:
        sep = r"\s+"
        return pd.read_csv(p, sep=sep, engine="python")
    return pd.read_csv(p, sep=sep)


def numeric_cols(df: pd.DataFrame) -> List[str]:
    return [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])]


def is_discrete_like(s: pd.Series, max_levels: int = 12) -> bool:
    if pd.api.types.is_bool_dtype(s):
        return True
    if s.dtype == object or pd.api.types.is_categorical_dtype(s) or pd.api.types.is_string_dtype(s):
        return True
    if pd.api.types.is_datetime64_any_dtype(s):
        return False
    vals = s.dropna().unique()
    n_levels = len(vals)
    if n_levels == 0:
        return True
    if pd.api.types.is_integer_dtype(s) and n_levels <= max(6, min(max_levels, len(s) // 10)):
        # integer small-cardinality: treat as discrete if <= 6 distinct values
        return n_levels <= 6
    return n_levels <= min(max_levels, max(4, int(np.sqrt(len(s))) // 2))


def pick_xy(df: pd.DataFrame, x: Optional[str] = None, y: Optional[str] = None) -> Tuple[str, str]:
    ncols = numeric_cols(df)
    all_cols = list(df.columns)
    if x is None:
        # prefer first non-numeric / discrete or datetime column when paired with numeric y
        non_num = [c for c in all_cols if c not in ncols and c != y]
        if non_num:
            # only choose non-numeric as x if we have at least one numeric y
            cand_y = y if y is not None else next((c for c in ncols if c != non_num[0]), None)
            if cand_y is not None:
                x = non_num[0]
        if x is None:
            x = next((c for c in ncols if c != y), all_cols[0])
    if y is None:
        y = next((c for c in ncols if c != x), None)
        if y is None:
            others = [c for c in all_cols if c != x]
            y = others[0] if others else x
    if x not in df.columns:
        raise ValueError(f"Column x='{x}' not found. Available columns: {all_cols}")
    if y not in df.columns:
        raise ValueError(f"Column y='{y}' not found. Available columns: {all_cols}")
    return x, y


def to_numeric(s) -> "pd.Series | pd.DataFrame":
    """Coerce Series/DataFrame/list/ndarray to numeric, tolerating comma-separated strings & NA."""
    if isinstance(s, pd.DataFrame):
        return s.apply(lambda col: to_numeric(col))
    if not isinstance(s, pd.Series):
        s = pd.Series(s)
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce")
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")


def as_categories(s) -> List:
    if not isinstance(s, pd.Series):
        s = pd.Series(s)
    vals = s.dropna()
    if pd.api.types.is_categorical_dtype(s):
        return [v for v in s.cat.categories if v in set(vals)]
    seen = []
    seen_set = set()
    for v in vals.tolist():
        key = str(v)
        if key not in seen_set:
            seen_set.add(key)
            seen.append(v)
    return seen


def resolve_mapping(
    df: pd.DataFrame,
    x: Optional[str] = None,
    y: Optional[str] = None,
    group: Optional[str] = None,
    value: Optional[str] = None,
    category: Optional[str] = None,
) -> pd.DataFrame:
    """Normalize common user inputs into tidy data with canonical columns.

    Accepts tidy data with explicit column names, or wide numeric columns that should be melted.
    """
    df = df.copy()
    return df


def long_from_wide(df: pd.DataFrame, columns: Optional[Sequence[str]] = None,
                   var_name: str = "group", value_name: str = "value", id_col: Optional[str] = None) -> pd.DataFrame:
    cols = list(columns) if columns else numeric_cols(df)
    if not id_col:
        return df[cols].melt(var_name=var_name, value_name=value_name)
    return df.melt(id_vars=[id_col], value_vars=cols, var_name=var_name, value_name=value_name)


def to_matrix(
    data: Any,
    row: Optional[str] = None,
    col: Optional[str] = None,
    value: Optional[str] = None,
    numeric_only: bool = True,
) -> pd.DataFrame:
    """Return 2D numeric DataFrame (rows x cols) from:
    - DataFrame already shaped as matrix (index=rows, cols=columns) if numeric & square-ish or all numeric
    - Long/tidy table with (row, col, value) columns
    - Path to CSV/TSV/XLSX (first column used as row ID if non-numeric)
    """
    df = load_table(data)
    ncols = numeric_cols(df)
    # Explicit long mapping
    if row and col and value and all(k in df.columns for k in (row, col, value)):
        piv = df.pivot_table(index=row, columns=col, values=value, aggfunc="mean", sort=False)
        return piv.astype(float)
    # Long triple auto-detect: 3-4 columns, two discrete columns + numeric value, names suggest row/col
    non_num = [c for c in df.columns if c not in ncols]
    if value and value in ncols and len(non_num) >= 2 and len(non_num[0]) > 0:
        r0, c0 = non_num[0], non_num[1]
        return df.pivot_table(index=r0, columns=c0, values=value, aggfunc="mean", sort=False).astype(float)
    # Matrix with first non-numeric ID column (common CSV export)
    if non_num and len(non_num) == 1 and len(ncols) >= 2:
        idc = non_num[0]
        # Ensure rows correspond to IDs (fewer rows than or similar to cols, and ID column looks like labels)
        sub = df[[idc] + ncols].drop_duplicates(subset=[idc]).set_index(idc)
        if sub.index.notna().all():
            return sub[ncols].astype(float)
    # Pure numeric DataFrame -> treat rows as rows, columns as columns
    if len(ncols) >= 2 and len(ncols) == len(df.columns):
        mat = df[ncols].astype(float)
        mat.index = [str(i) for i in df.index]
        return mat
    if len(ncols) >= 2:
        return df[ncols].astype(float)
    raise ValueError(
        f"Cannot interpret data as a matrix. Pass row=, col=, value= for long format, "
        f"or provide a numeric matrix / file with row-name first column. Columns seen: {list(df.columns)}"
    )


def groups_and_colors(df: pd.DataFrame, group: Optional[str], palette: Any = None, n_hint: int = 0) -> Tuple[List, Dict[Any, str]]:
    if group is None or group not in df.columns:
        return [], {}
    groups = as_categories(df[group])
    cols = get_qualitative_colors(max(len(groups), n_hint), palette)
    cmap = {g: cols[i % len(cols)] for i, g in enumerate(groups)}
    return groups, cmap


# ---------------------------------------------------------------------------
# Statistics helpers
# ---------------------------------------------------------------------------
def p_to_stars(p: float, show_ns: bool = False, ns_text: str = "ns") -> str:
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "NA"
    if p < 1e-4:
        return "****"
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return ns_text if show_ns else "ns" if show_ns else ""


def p_to_stars_ns(p: float, show_ns: bool = True) -> str:
    if p < 1e-4:
        return "****"
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "ns" if show_ns else ""


def format_p(p: float, digits: int = 3) -> str:
    if p is None or np.isnan(p):
        return "NA"
    if p < 1e-300:
        return "< 1e-300"
    if p < 0.001:
        exp = int(math.floor(math.log10(max(p, 1e-300))))
        mant = p / (10 ** exp)
        return f"{mant:.1f}×10$^{{{exp}}}$"
    return f"{p:.{digits}f}"


def holm_adjust(pvals: Sequence[float]) -> List[float]:
    m = len(pvals)
    if m == 0:
        return []
    order = np.argsort(pvals)
    adj = np.empty(m, dtype=float)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = (m - rank) * pvals[idx]
        prev = max(prev, val)
        adj[idx] = min(prev, 1.0)
    return adj.tolist()


def pairwise_tests(
    data: Sequence[float] | pd.DataFrame,
    groups: Optional[Sequence] = None,
    value: Optional[str] = None,
    group_col: Optional[str] = None,
    method: str = "auto",
    comparisons: Optional[Sequence[Tuple[Any, Any]]] = None,
    adjust: str = "holm",
) -> List[Tuple[Any, Any, float]]:
    """Return list of (g1, g2, p_adjusted)."""
    if isinstance(data, pd.DataFrame):
        df = data
        val_col = value or numeric_cols(df)[0]
        gcol = group_col or next(c for c in df.columns if c not in (val_col,) and is_discrete_like(df[c]))
        group_vals = as_categories(df[gcol])
        samples = {g: pd.to_numeric(df.loc[df[gcol] == g, val_col], errors="coerce").dropna().values for g in group_vals}
        sample_sizes = {g: len(samples[g]) for g in group_vals}
    else:
        # groups is array of values parallel to data? Here data is 2D list of sample arrays or 1D + labels
        if isinstance(data[0], (list, np.ndarray, tuple, pd.Series)):
            sample_list = [np.asarray(s, dtype=float) for s in data]
            names = list(groups) if groups is not None else [f"G{i+1}" for i in range(len(sample_list))]
            samples = {names[i]: sample_list[i][np.isfinite(sample_list[i])] for i in range(len(names))}
        else:
            arr = np.asarray(data)
            labels = list(groups) if groups is not None else ["G1"] * len(arr)
            names = as_categories(pd.Series(labels))
            samples = {g: np.asarray(arr, dtype=float)[np.array(labels) == g] for g in names}
    if comparisons is None:
        comparisons = [(names[i], names[j]) for i in range(len(names)) for j in range(i + 1, len(names))]
    method_l = method.lower()
    raw_p = []
    kept = []
    for a, b in comparisons:
        if a not in samples or b not in samples:
            continue
        sa, sb = samples[a], samples[b]
        if len(sa) < 2 or len(sb) < 2:
            p = 1.0
        else:
            if method_l in ("auto", "t", "ttest"):
                _, p = sps.ttest_ind(sa, sb, equal_var=False, nan_policy="omit")
            elif method_l in ("welch",):
                _, p = sps.ttest_ind(sa, sb, equal_var=False)
            elif method_l in ("student", "t_student"):
                _, p = sps.ttest_ind(sa, sb, equal_var=True)
            elif method_l in ("wilcoxon", "mannwhitney", "mwu"):
                try:
                    _, p = sps.mannwhitneyu(sa, sb, alternative="two-sided")
                except Exception:
                    p = 1.0
            else:
                _, p = sps.ttest_ind(sa, sb, equal_var=False)
            if np.isnan(p):
                p = 1.0
        kept.append((a, b))
        raw_p.append(float(p))
    if adjust == "holm":
        adj = holm_adjust(raw_p)
    elif adjust == "bonferroni":
        adj = [min(1.0, p * len(raw_p)) for p in raw_p]
    else:
        adj = raw_p
    return [(a, b, p) for (a, b), p in zip(kept, adj)]


def draw_bracket(ax, x1: float, x2: float, y: float, h: float, text: str,
                 lw: float = 0.8, color: str = "#222222", fontsize: float = 8.0) -> None:
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], lw=lw, c=color, clip_on=False)
    ax.text((x1 + x2) / 2.0, y + h, text, ha="center", va="bottom", fontsize=fontsize, color=color)


def place_significance(ax, pos_map: Dict[Any, float], tests: Sequence[Tuple[Any, Any, float]],
                       y_values_max: Dict[Any, float], y_range: float,
                       show_ns: bool = False, stars_only: bool = True,
                       fontsize: float = 8.0, top_margin: float = 0.06) -> float:
    """Draw non-overlapping significance brackets; returns max top y used."""
    base_level = max([y_values_max.get(g, 0.0) for g in pos_map] + [0.0])
    y_unit = y_range if y_range > 0 else 1.0
    step = y_unit * 0.065
    h = y_unit * 0.018
    # Sort brackets by span width then position (small inner brackets first)
    items = []
    for a, b, p in tests:
        if a not in pos_map or b not in pos_map:
            continue
        if stars_only:
            txt = p_to_stars_ns(p, show_ns=show_ns)
            if not txt and not show_ns:
                continue
        else:
            txt = format_p(p)
        x1, x2 = sorted([pos_map[a], pos_map[b]])
        top_local = max(y_values_max.get(a, base_level), y_values_max.get(b, base_level))
        items.append((x2 - x1, x1, x2, txt, top_local))
    items.sort(key=lambda z: (z[0], z[1], z[3]))
    placed: List[Tuple[float, float, float]] = []
    max_top = base_level
    for _, x1, x2, txt, top_local in items:
        # find lowest non-overlapping slot above both local heights
        y_start = max(top_local, base_level * 0.0 + top_local) + y_unit * top_margin
        level = 0
        while True:
            candidate = y_start + level * step
            conflict = False
            for px1, px2, py in placed:
                overlap = not (x2 < px1 - 0.15 or x1 > px2 + 0.15)
                if overlap and abs(candidate - py) < step * 0.85:
                    conflict = True
                    break
            if not conflict:
                break
            level += 1
        y_draw = candidate
        draw_bracket(ax, x1, x2, y_draw, h, txt, lw=0.8, fontsize=fontsize)
        placed.append((x1, x2, y_draw))
        max_top = max(max_top, y_draw + h + step * 1.5)
    ax.set_ylim(top=max(ax.get_ylim()[1], max_top + y_unit * 0.03))
    return max_top


def _cld_columns(groups_means: Sequence[float], pmat: np.ndarray, alpha: float = 0.05) -> Tuple[List[set], List[int]]:
    """Core CLD computation: return (list_of_clique_sets_in_original_index, group_order_desc_mean)."""
    n = len(groups_means)
    if n == 0:
        return [], []
    means = np.array([float(np.mean(g)) for g in groups_means], dtype=float)
    pmat_arr = np.asarray(pmat, dtype=float)
    adj = [set() for _ in range(n)]
    for a in range(n):
        for b in range(n):
            if a != b and (not np.isfinite(pmat_arr[a, b]) or pmat_arr[a, b] >= alpha):
                adj[a].add(b)
    order = sorted(range(n), key=lambda idx: (-means[idx], idx))
    pos_of = {orig: rank for rank, orig in enumerate(order)}
    adj_ranked = [set(pos_of[o] for o in adj[order[r]]) for r in range(n)]

    cliques_rank: List[set] = []

    def _bk(R: set, P: set, X: set) -> None:
        if len(cliques_rank) > 10000:
            return
        if not P and not X:
            cliques_rank.append(set(R))
            return
        union_px = P | X
        piv = max(union_px, key=lambda u: len(P & adj_ranked[u])) if union_px else None
        cands = sorted(P - (adj_ranked[piv] if piv is not None else set()))
        for v in cands:
            _bk(R | {v}, P & adj_ranked[v], X & adj_ranked[v])
            P.discard(v)
            X.add(v)

    _bk(set(), set(range(n)), set())
    covered = set().union(*cliques_rank) if cliques_rank else set()
    for r in range(n):
        if r not in covered:
            cliques_rank.append({r})

    cliques_orig = [{order[r] for r in c} for c in cliques_rank]
    cliques_orig.sort(key=lambda c: (min(pos_of[x] for x in c), -len(c)))
    uniq: List[set] = []
    for c in cliques_orig:
        if c not in uniq:
            uniq.append(c)
    return uniq, order


def _cld_label(idx: int) -> str:
    """Excel-style lowercase letters: a..z, aa..zz, aaa..."""
    s_out = ""
    x = idx
    while True:
        s_out = chr(ord("a") + (x % 26)) + s_out
        x = x // 26 - 1
        if x < 0:
            break
    return s_out


def anova_letters(groups_means: Sequence[float], group_names: Sequence[str], pmat: np.ndarray, alpha: float = 0.05) -> Dict[str, str]:
    """Compact letter display (CLD) via maximal-clique cover of the non-significance graph.

    Guarantees:
      1. Significantly different pairs (pmat < alpha) never share a letter.
      2. Non-significant pairs (pmat >= alpha) always share at least one letter.
      3. Highest-mean group receives letter 'a'; columns are maximal cliques (no subset redundancy).
    """
    n = len(group_names)
    if n == 0:
        return {}
    cliques, order = _cld_columns(groups_means, pmat, alpha)
    pos_of = {orig: rank for rank, orig in enumerate(order)}
    out_list = ["" for _ in range(n)]
    for li, c in enumerate(cliques):
        lbl = _cld_label(li)
        for member in sorted(c, key=lambda m: pos_of[m]):
            out_list[member] += lbl
    # Each group letters concatenated in label-assignment order (already alphabetical order)
    return {group_names[idx]: out_list[idx] for idx in range(n)}


def repel_labels(
    ax,
    xs: Sequence[float],
    ys: Sequence[float],
    texts: Sequence[str],
    fontsize: float = 7.0,
    colors: Any = None,
    seed: int = 42,
    max_iter: int = 90,
    box_pad: float = 3.0,
    fontweight: str = "normal",
    point_radius_px: float = 6.0,
    draw_points: bool = True,
    upward_bias: float = 0.0,
    point_size: float = 18.0,
    alpha: float = 1.0,
) -> List:
    """Place non-overlapping text labels near (xs, ys) with thin leader lines.

    Works purely in pixel coordinates after canvas draw, then converts back to data coordinates.
    """
    rng = np.random.default_rng(seed)
    fig = ax.figure
    fig.canvas.draw()
    trans = ax.transData
    inv = trans.inverted()
    anchors = np.array([[x, y] for x, y in zip(xs, ys)], dtype=float)
    if len(anchors) == 0:
        return []
    ax_box = ax.get_window_extent(renderer=fig.canvas.get_renderer())
    ax_pos = np.array([[ax_box.x0, ax_box.y0], [ax_box.x1, ax_box.y1]])
    pix = trans.transform(anchors)
    n = len(texts)
    # Estimate label size in pixels (DPI aware)
    dpi = fig.dpi
    char_w = fontsize * dpi / 72.0 * 0.58
    line_h = fontsize * dpi / 72.0 * 1.25
    sizes = np.array([[max(8.0, sum(2.0 if ord(ch) > 0x2E80 else 1.0 for ch in str(t)) * char_w * 0.5), line_h] for t in texts])
    # Better width estimate
    for k, t in enumerate(texts):
        w_units = sum(1.85 if ord(ch) > 0x2E80 else 1.0 for ch in str(t))
        sizes[k, 0] = max(10.0, w_units * fontsize * dpi / 72.0 * 0.52)
    pos = pix.copy()
    for i in range(n):
        # spiral / multi-ring initial placement around anchor so dense clusters fan out
        ring = i // 8
        ang = (i % 8) * (2 * np.pi / 8) + (ring * 0.38) + rng.uniform(-0.12, 0.12)
        r0 = point_radius_px + line_h * 1.6 + ring * line_h * 2.0
        pos[i] = pix[i] + np.array([np.cos(ang), np.sin(ang)]) * r0

    for it in range(max_iter):
        disp = np.zeros_like(pos)
        for i in range(n):
            dx = pos[i, 0] - pos[:, 0]
            dy = pos[i, 1] - pos[:, 1]
            ox = (sizes[i, 0] + sizes[:, 0]) / 2 + box_pad - np.abs(dx)
            oy = (sizes[i, 1] + sizes[:, 1]) / 2 + box_pad - np.abs(dy)
            mask = (ox > 0) & (oy > 0)
            mask[i] = False
            if np.any(mask):
                for j in np.where(mask)[0]:
                    if ox[j] < oy[j] * 1.3:
                        sx = np.sign(dx[j]) if dx[j] != 0 else (1 if j % 2 == 0 else -1)
                        push_x = sx * (ox[j] * 0.55 + 0.5)
                        disp[i, 0] += push_x
                        disp[j, 0] -= push_x * 0.5
                    else:
                        sy = np.sign(dy[j]) if dy[j] != 0 else (1 if i % 2 == 0 else -1)
                        push_y = sy * (oy[j] * 0.55 + 0.5)
                        disp[i, 1] += push_y
                        disp[j, 1] -= push_y * 0.5
        # gentle pull toward anchor (weaker when far away so clusters can disperse)
        delta = pix - pos
        dist = np.hypot(delta[:, 0], delta[:, 1]) + 1e-9
        pull = np.where(dist < line_h * 3.0, 0.10, 0.018)
        disp += delta * pull[:, None]
        if upward_bias:
            disp[:, 1] += upward_bias
        half = sizes / 2.0
        xmin = ax_pos[0, 0] + half[:, 0] + 4
        xmax = ax_pos[1, 0] - half[:, 0] - 4
        ymin = ax_pos[0, 1] + half[:, 1] + 4
        ymax = ax_pos[1, 1] - half[:, 1] - 4
        pos[:, 0] = np.clip(pos[:, 0] + disp[:, 0], xmin, xmax)
        pos[:, 1] = np.clip(pos[:, 1] + disp[:, 1], ymin, ymax)

    artists = []
    data_pos = inv.transform(pos)
    for i in range(n):
        x0, y0 = anchors[i]
        x1, y1 = data_pos[i]
        d_px = float(np.hypot(*(pos[i] - pix[i])))
        if d_px > line_h * 0.4:
            ln = ax.plot([x0, x1], [y0, y1], color="#777777", lw=0.6, alpha=0.85, zorder=4)[0]
            artists.append(ln)
        t = ax.text(x1, y1, str(texts[i]), fontsize=fontsize, ha="center", va="center",
                    color=colors[i] if isinstance(colors, (list, tuple, np.ndarray)) and not isinstance(colors, str) else (colors or "#111111"),
                    fontweight=fontweight, alpha=alpha, zorder=6)
        artists.append(t)
    return artists


def text_on_curve(ax, x: Sequence[float], y: Sequence[float], text: str, color: str = "#222222",
                  fontsize: float = 8.0, n_chars_spread: Optional[int] = None) -> None:
    """geomtextpath::geom_textpath-like curved text along polyline."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    fig = ax.figure
    fig.canvas.draw()
    tr = ax.transData
    inv = tr.inverted()
    px = tr.transform(np.column_stack([x, y]))
    seg = np.hypot(np.diff(px[:, 0]), np.diff(px[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    total = s[-1]
    if total < 1:
        return
    n = len(text)
    # put chars from 18% to 82% along curve
    positions = np.linspace(total * 0.2, total * 0.8, max(n, 2))
    for idx, ch in enumerate(text):
        if n == 1:
            target = total * 0.5
        else:
            target = positions[min(idx, len(positions) - 1)]
        sx = np.interp(target, s, px[:, 0])
        sy = np.interp(target, s, px[:, 1])
        # tangent
        t0 = max(0.0, target - 2.0)
        t1 = min(total, target + 2.0)
        tx0, ty0 = np.interp(t0, s, px[:, 0]), np.interp(t0, s, px[:, 1])
        tx1, ty1 = np.interp(t1, s, px[:, 0]), np.interp(t1, s, px[:, 1])
        ang = math.degrees(math.atan2(ty1 - ty0, tx1 - tx0))
        if ang > 90:
            ang -= 180
        elif ang < -90:
            ang += 180
        dx, dy = inv.transform([[sx, sy]])[0]
        ax.text(dx, dy, ch, fontsize=fontsize, color=color, ha="center", va="bottom",
                rotation=ang, rotation_mode="anchor", zorder=6)


# ---------------------------------------------------------------------------
# Geometry helpers (treemap, circle packing, Voronoi, hulls)
# ---------------------------------------------------------------------------
def squarify(sizes: Sequence[float], x: float, y: float, dx: float, dy: float) -> List[Tuple[float, float, float, float]]:
    """Bruls-Huizing-van Wijk squarified treemap layout. Returns (x, y, w, h) per item."""
    sizes = [max(float(s), 0.0) for s in sizes]
    total = sum(sizes)
    if total <= 0 or dx <= 0 or dy <= 0:
        return [(x, y, 0.0, 0.0) for _ in sizes]
    scale = (dx * dy) / total
    vals = [s * scale for s in sizes]
    box_map = {}

    def worst(row_vals, length):
        if not row_vals:
            return float("inf")
        s = sum(row_vals)
        mx = max(row_vals)
        mn = min(row_vals)
        return max((length * length * mx) / (s * s), (s * s) / (length * length * mn))

    def layout_row(row, row_vals, rx, ry, rdx, rdy):
        s = sum(row_vals)
        if s <= 0:
            return rx, ry, rdx, rdy, []
        placed = []
        if rdx >= rdy:
            # row occupies vertical strip of width s/rdy on the left
            w = s / rdy
            cy = ry
            for idx, v in zip(row, row_vals):
                h = v / w if w > 0 else 0
                placed.append((rx, cy, w, h))
                cy += h
            return rx + w, ry, rdx - w, rdy, placed
        else:
            h_row = s / rdx
            cx = rx
            for idx, v in zip(row, row_vals):
                w = v / h_row if h_row > 0 else 0
                placed.append((cx, ry, w, h_row))
                cx += w
            return rx, ry + h_row, rdx, rdy - h_row, placed

    remaining_idx = list(range(len(vals)))
    rx, ry, rdx, rdy = x, y, dx, dy
    while remaining_idx:
        if rdx <= 1e-12 or rdy <= 1e-12:
            for idx in remaining_idx:
                rects.append((rx, ry, 0.0, 0.0))
            break
        length = min(rdx, rdy)
        row = [remaining_idx[0]]
        row_vals = [vals[remaining_idx[0]]]
        rest = remaining_idx[1:]
        while rest:
            cand_vals = row_vals + [vals[rest[0]]]
            if worst(cand_vals, length) <= worst(row_vals, length):
                row.append(rest[0])
                row_vals.append(vals[rest[0]])
                rest = rest[1:]
            else:
                break
        rx, ry, rdx, rdy, placed = layout_row(row, row_vals, rx, ry, rdx, rdy)
        remaining_idx = rest
        for idx, pb in zip(row, placed):
            box_map[idx] = pb
    if "box_map" not in locals():
        box_map = {}
    return [box_map.get(i, (x, y, 0.0, 0.0)) for i in range(len(sizes))]


def circle_pack_positions(radii: Sequence[float], iterations: int = 600, seed: int = 7) -> Tuple[np.ndarray, float]:
    """Compact non-overlapping circle packing via center-contraction + overlap relaxation.

    Places circles with large radii near the center, shrinks the bounding envelope gradually
    and resolves overlaps each iteration so small circles fill gaps tightly.
    """
    r = np.asarray(radii, dtype=float)
    n = len(r)
    if n == 0:
        return np.zeros((0, 2)), 1.0
    scale_r = r / max(np.max(r), 1e-9)
    # sort indices descending radius for placement, keep original output order
    ord_desc = np.argsort(-scale_r)
    r_s = scale_r[ord_desc]
    # spiral initial placement: largest at origin, others on phyllotaxis spiral
    pos = np.zeros((n, 2), dtype=float)
    golden = math.pi * (3.0 - math.sqrt(5.0))
    cum = 0.0
    for k in range(n):
        cum += r_s[k] * 1.6
        ang = k * golden
        rad_pos = math.sqrt(cum / max(math.pi, 1e-9)) * 1.5 if k > 0 else 0.0
        pos[k] = np.array([rad_pos * math.cos(ang), rad_pos * math.sin(ang)])
    n_steps = max(iterations, 900)
    for it in range(n_steps):
        # pairwise overlap repulsion (vectorized per point for speed)
        diff = pos[:, None, :] - pos[None, :, :]
        dist = np.hypot(diff[:, :, 0], diff[:, :, 1]) + 1e-9
        min_d = r_s[:, None] + r_s[None, :]
        overlap = np.maximum(0.0, min_d - dist)
        np.fill_diagonal(overlap, 0.0)
        ux = np.where(overlap > 0, diff[:, :, 0] / dist, 0.0)
        uy = np.where(overlap > 0, diff[:, :, 1] / dist, 0.0)
        disp_x = np.sum(ux * overlap * 0.5, axis=1)
        disp_y = np.sum(uy * overlap * 0.5, axis=1)
        pos[:, 0] += disp_x
        pos[:, 1] += disp_y
        # global gentle contraction toward origin (compacts gaps like packcircles)
        contraction = 0.996 if it < n_steps * 0.7 else 0.999
        pos *= contraction
        # keep center of mass at origin
        pos -= pos.mean(axis=0, keepdims=True) * 0.2
    # final overlap cleanup without contraction to guarantee non-overlap
    for _ in range(250):
        diff = pos[:, None, :] - pos[None, :, :]
        dist = np.hypot(diff[:, :, 0], diff[:, :, 1]) + 1e-9
        min_d = r_s[:, None] + r_s[None, :]
        overlap = np.maximum(0.0, min_d - dist)
        np.fill_diagonal(overlap, 0.0)
        if float(np.max(overlap)) < 1e-5:
            break
        ux = np.where(overlap > 0, diff[:, :, 0] / dist, 0.0)
        uy = np.where(overlap > 0, diff[:, :, 1] / dist, 0.0)
        pos[:, 0] += np.sum(ux * overlap * 0.6, axis=1)
        pos[:, 1] += np.sum(uy * overlap * 0.6, axis=1)
    pos -= pos.mean(axis=0, keepdims=True)
    dist_center = np.hypot(pos[:, 0], pos[:, 1]) + r_s
    outer = float(np.max(dist_center))
    out_pos = np.zeros_like(pos)
    out_pos[ord_desc] = pos
    return out_pos, outer


def convex_hull_padded(points: np.ndarray, pad: float = 0.4, smooth_iter: int = 2) -> np.ndarray:
    """Convex hull polygon expanded radially from centroid by pad, optionally Chaikin-smoothed."""
    pts = np.asarray(points, dtype=float)
    if len(pts) == 0:
        return np.zeros((0, 2))
    if len(pts) == 1:
        ang = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        r = max(pad, 0.3)
        return np.column_stack([pts[0, 0] + r * np.cos(ang), pts[0, 1] + r * np.sin(ang)])
    centroid = pts.mean(axis=0)
    if len(pts) == 2:
        v = pts[1] - pts[0]
        n = np.array([-v[1], v[0]]) / (np.linalg.norm(v) + 1e-12)
        corners = [pts[0] + n * pad * 0.6, pts[1] + n * pad * 0.6, pts[1] - n * pad * 0.6, pts[0] - n * pad * 0.6]
        poly = np.array(corners)
    else:
        from scipy.spatial import ConvexHull
        try:
            hull = ConvexHull(pts)
            poly = pts[hull.vertices]
        except Exception:
            poly = pts
    dist = np.hypot(poly[:, 0] - centroid[0], poly[:, 1] - centroid[1]) + 1e-9
    expanded = poly + (poly - centroid) / dist[:, None] * pad
    for _ in range(smooth_iter):
        q = []
        m = len(expanded)
        for i in range(m):
            p0, p1 = expanded[i], expanded[(i + 1) % m]
            q.append(0.75 * p0 + 0.25 * p1)
            q.append(0.25 * p0 + 0.75 * p1)
        expanded = np.array(q)
    return expanded


def voronoi_bounded(points: np.ndarray, bounds: Tuple[float, float, float, float]) -> List[np.ndarray]:
    """Bounded Voronoi cell polygons via half-plane clipping (Sutherland-Hodgman). Exact, no extra deps."""
    pts = np.asarray(points, dtype=float)
    xmin, xmax, ymin, ymax = bounds
    base = np.array([[xmin, ymin], [xmax, ymin], [xmax, ymax], [xmin, ymax]], dtype=float)
    cells = []
    for i in range(len(pts)):
        poly = base.copy()
        pi = pts[i]
        for j in range(len(pts)):
            if i == j:
                continue
            pj = pts[j]
            # keep points closer to pi than pj: (pj-pi).x <= (|pj|^2 - |pi|^2)/2
            nx, ny = pj[0] - pi[0], pj[1] - pi[1]
            c = (pj[0] ** 2 + pj[1] ** 2 - pi[0] ** 2 - pi[1] ** 2) / 2.0
            out = []
            m = len(poly)
            if m == 0:
                break
            for k in range(m):
                cur = poly[k]
                prv = poly[k - 1]
                fcur = nx * cur[0] + ny * cur[1] - c
                fprv = nx * prv[0] + ny * prv[1] - c
                incur = fcur <= 1e-9
                inprv = fprv <= 1e-9
                if incur:
                    if not inprv:
                        t = fprv / (fprv - fcur + 1e-30)
                        out.append(prv + t * (cur - prv))
                    out.append(cur)
                elif inprv:
                    t = fprv / (fprv - fcur + 1e-30)
                    out.append(prv + t * (cur - prv))
            poly = np.array(out) if out else np.zeros((0, 2))
        cells.append(poly)
    return cells


# ---------------------------------------------------------------------------
# Faceting & multi-panel helpers
# ---------------------------------------------------------------------------
def make_faceted_axes(groups: Sequence, ncol: int = 3, width: float = 8.0, height_per_row: float = 3.2,
                      sharex: bool = False, sharey: bool = False, hspace: float = 0.45, wspace: float = 0.3):
    n = max(1, len(groups))
    ncol = max(1, min(int(ncol), n))
    nrow = int(math.ceil(n / ncol))
    ensure_style()
    fig, axes = plt.subplots(nrow, ncol, figsize=(width, height_per_row * nrow),
                             sharex=sharex, sharey=sharey, squeeze=False)
    axes_flat = axes.ravel()
    for i in range(n, nrow * ncol):
        axes_flat[i].axis("off")
    fig.subplots_adjust(hspace=hspace, wspace=wspace)
    return fig, list(axes_flat[:n])


def add_panel_tag(ax, tag: str, fontsize: float = 11, x: float = -0.16, y: float = 1.05, fontweight: str = "bold") -> None:
    ax.text(x, y, tag, transform=ax.transAxes, fontsize=fontsize, fontweight=fontweight, va="top", ha="left")


def save_figure(fig, out: str | Path, dpi: int = 300, formats: Optional[Sequence[str]] = None,
                close: bool = True) -> List[str]:
    """Save figure to PDF/PNG/TIF/SVG with publication settings.

    - out ending with .pdf/.png/.tif/.svg: if formats is None -> save only that format;
      if formats given -> save those extensions using `out` stem.
    - out without extension: saves `out.<fmt>` for fmt in formats (default ('pdf', 'png')).
    - TIFF saved with LZW compression for manageable file size.
    - PDF/PS exported with fonttype 42 (TrueType text objects editable in Adobe Illustrator).
    """
    ensure_style()
    p = Path(out)
    p.parent.mkdir(parents=True, exist_ok=True)
    valid_exts = {".pdf", ".png", ".tif", ".tiff", ".svg", ".jpg", ".jpeg"}
    ext = p.suffix.lower()
    if formats is None:
        exts = [ext.lstrip(".")] if ext in valid_exts else ["pdf", "png"]
        stem = p.with_suffix("") if ext in valid_exts else p
    else:
        exts = [f.lower().lstrip(".") for f in formats]
        stem = p.with_suffix("") if ext in valid_exts else p
    saved = []
    for e in exts:
        target = Path(str(stem) + f".{e}")
        kw: Dict[str, Any] = {"bbox_inches": "tight", "facecolor": "white"}
        if e in ("tif", "tiff"):
            kw["pil_kwargs"] = {"compression": "tiff_lzw"}
            kw["dpi"] = dpi
        elif e in ("png", "jpg", "jpeg"):
            kw["dpi"] = dpi
        fig.savefig(target, format=e, **kw)
        saved.append(str(target.resolve()))
    if close:
        plt.close(fig)
    return saved


# ---------------------------------------------------------------------------
# Aesthetic helpers
# ---------------------------------------------------------------------------
def star_marker(outer: float = 1.0, inner: float = 0.45, points: int = 5) -> np.ndarray:
    ang = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, 2 * points + 1)
    r = np.where(np.arange(len(ang)) % 2 == 0, outer, inner)
    return np.column_stack([r * np.cos(ang), r * np.sin(ang)])


def arrowhead_line(ax, x0: float, y0: float, x1: float, y1: float, color: str, lw: float = 1.4, ms: float = 10) -> None:
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=ms))


def clean_axis(ax, keep_bottom_left: bool = True) -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
