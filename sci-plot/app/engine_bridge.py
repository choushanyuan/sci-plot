# -*- coding: utf-8 -*-
"""
Unified R/Python dual-engine bridge for sci-plot and the interactive studio.

Engine policy (user requirement):
  engine = 'auto'  -> detect R on user machine first (PATH, registry, common install dirs). If R exists, use R;
                      if R fails or is absent, gracefully fall back to Python engine.
  engine = 'r'     -> force R (return error if R missing)
  engine = 'python'-> force Python
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import pymupdf

APP_DIR = Path(__file__).resolve().parent
SKILL_DIR = APP_DIR.parent
SCRIPTS_DIR = SKILL_DIR / "scripts"
R_SCRIPTS_DIR = SCRIPTS_DIR / "r_scripts"
RUNTIME_R = APP_DIR / "runtime" / "exec_script.R"
BASE_RUNTIME_R = APP_DIR / "runtime" / "base_runtime.R"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

# Where R scripts and caches live for the studio
CACHE_ROOT = Path(tempfile.gettempdir()) / "sci_plot_studio_cache"
CACHE_ROOT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. R environment detection (PATH, registry, drives, RStudio bundled Rtools ignored)
# ---------------------------------------------------------------------------
_R_CACHE: Optional[Tuple[Optional[str], Optional[str]]] = None


def find_rscript(refresh: bool = False) -> Tuple[Optional[str], Optional[str]]:
    """Locate a working Rscript.exe on Windows / macOS / Linux. Returns (path, version)."""
    global _R_CACHE
    if _R_CACHE is not None and not refresh:
        return _R_CACHE

    candidates: List[str] = []

    env_rscript = os.environ.get("RSCRIPT") or os.environ.get("RSCRIPT_PATH")
    if env_rscript and os.path.isfile(env_rscript):
        candidates.append(env_rscript)

    which_r = shutil.which("Rscript") or shutil.which("Rscript.exe")
    if which_r:
        candidates.append(which_r)

    # Windows registry
    if os.name == "nt":
        try:
            import winreg
            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                for sub in (r"SOFTWARE\R-core\R", r"SOFTWARE\WOW6432Node\R-core\R"):
                    try:
                        with winreg.OpenKey(hive, sub) as k:
                            install_path, _ = winreg.QueryValueEx(k, "InstallPath")
                            cand = os.path.join(install_path, "bin", "Rscript.exe")
                            if os.path.isfile(cand):
                                candidates.append(cand)
                    except Exception:
                        pass
        except Exception:
            pass
        # Common drive patterns (D:, C:, E:) for R installations
        for drive in ("D:", "C:", "E:"):
            for pattern in (r"R-*\*\bin\Rscript.exe", r"R*\bin\Rscript.exe", r"Program Files\R\R-*\bin\Rscript.exe", r"R\R-*\bin\Rscript.exe"):
                import glob
                candidates.extend(sorted(glob.glob(os.path.join(drive + "\\", pattern)), reverse=True))
            # also user Desktop-local D:\R-4.1.2\R-4.3.0 layout explicitly via glob above
    else:
        for cand in ("/usr/local/bin/Rscript", "/usr/bin/Rscript", "/opt/homebrew/bin/Rscript"):
            if os.path.isfile(cand):
                candidates.append(cand)

    seen = set()
    for c in candidates:
        c_norm = os.path.normcase(os.path.abspath(c))
        if c_norm in seen or not os.path.isfile(c):
            continue
        seen.add(c_norm)
        try:
            r = subprocess.run([c, "--version"], capture_output=True, text=True, timeout=8)
            out = (r.stdout or "") + (r.stderr or "")
            m = re.search(r"version\s+([0-9.]+)", out, re.IGNORECASE)
            ver = m.group(1) if m else "unknown"
            if r.returncode == 0 or "R version" in out:
                _R_CACHE = (c, ver)
                return _R_CACHE
        except Exception:
            continue

    _R_CACHE = (None, None)
    return _R_CACHE


def resolve_engine(engine: str = "auto") -> Tuple[str, Optional[str], Optional[str]]:
    """Return (engine_to_use 'r'|'python', rscript_path_or_none, r_version_or_none)."""
    engine = (engine or "auto").lower()
    r_path, r_ver = find_rscript()
    if engine == "python":
        return "python", None, None
    if engine == "r":
        return ("r", r_path, r_ver) if r_path else ("python", None, None)
    # auto: R first
    if r_path:
        return "r", r_path, r_ver
    return "python", None, None


# ---------------------------------------------------------------------------
# 2. Palette helper: get hex list from sci_plot palettes (official + CNS 36 cards)
# ---------------------------------------------------------------------------
def palette_hex_list(palette: Optional[str], n: int = 8) -> List[str]:
    try:
        from sci_plot import palettes as P
        if not palette:
            return []
        # Try get_colors first (handles CNS01, Okabe-Ito, etc.)
        cols = None
        try:
            cols = P.get_colors(n, palette=palette)
        except Exception:
            try:
                cols = P.get_colors(n, name=palette)
            except Exception:
                pass
        if cols and isinstance(cols, (list, tuple)):
            cols = [str(c) for c in cols if str(c).startswith("#")]
            if cols:
                return cols
        # Fallback: resolve_palette_spec from common
        try:
            from sci_plot import common as C
            spec = C.resolve_palette_spec(palette)
            if isinstance(spec, dict):
                cs = spec.get("colors") or spec.get("palette") or []
                if cs:
                    return [str(x) for x in cs]
        except Exception:
            pass
    except Exception:
        pass
    return []


# ---------------------------------------------------------------------------
# 3. Data column adaptation for book R scripts
# ---------------------------------------------------------------------------
def extract_expected_cols_from_r(r_code: str) -> List[str]:
    """Extract column names referenced inside inline simulated CSVs (best source of truth)."""
    # Match read.csv(text = "...") blocks generated by our builder
    cols: List[str] = []
    for m in re.finditer(r'read\.csv\(text\s*=\s*"((?:\\.|[^"\\])*)"', r_code):
        raw = m.group(1)
        # first line up to \n is header (escaped \\n in R literal)
        header = raw.split("\\n")[0]
        header = header.replace('\\"', '"')
        parts = [p.strip().strip('"') for p in header.split(",")]
        for p in parts:
            if p and p not in cols:
                cols.append(p)
    return cols


def adapt_user_df_for_script(user_df: pd.DataFrame, expected_cols: List[str], max_rows: int = 600) -> pd.DataFrame:
    """Map arbitrary user DataFrame columns onto the expected column roles of a book R script."""
    user_cols = list(user_df.columns)
    if not user_cols:
        return user_df

    # Classify user columns
    num_cols, cat_cols, id_text_cols = [], [], []
    n = len(user_df)
    for c in user_cols:
        s = user_df[c]
        if pd.api.types.is_numeric_dtype(s):
            nu = s.nunique(dropna=True)
            if nu <= max(2, min(6, n // 4)) and nu <= 6:
                cat_cols.append(c)
            else:
                num_cols.append(c)
        else:
            nu = s.nunique(dropna=True)
            if nu < max(4, min(35, n * 0.6)):
                cat_cols.append(c)
            else:
                id_text_cols.append(c)

    out = pd.DataFrame(index=user_df.index)
    used_num: List[str] = []
    used_cat: List[str] = []

    def pick_num(prefer_keywords: List[str]) -> Optional[str]:
        # first look by name keyword
        for kw in prefer_keywords:
            for c in num_cols:
                if kw in str(c).lower() and c not in used_num:
                    return c
        # any unused numeric col
        for c in num_cols:
            if c not in used_num:
                return c
        if num_cols:
            return num_cols[0]
        return None

    def pick_cat(prefer_keywords: List[str]) -> Optional[str]:
        for kw in prefer_keywords:
            for c in cat_cols + id_text_cols:
                if kw in str(c).lower():
                    return c
        for c in cat_cols:
            if c not in used_cat:
                return c
        if cat_cols:
            return cat_cols[0]
        if id_text_cols:
            return id_text_cols[0]
        return None

    for ec in expected_cols:
        low = ec.lower()
        if any(k in low for k in ("p_val", "pval", "pvalue", "p.value", "padj", "fdr")):
            src = pick_num(["p_val", "pval", "p", "fdr", "padj"]) or pick_num([])
            out[ec] = pd.to_numeric(user_df[src], errors="coerce").fillna(0.01) if src else 0.05
        elif any(k in low for k in ("log2", "logfc", "avg_log", "fc", "effect")):
            src = pick_num(["log2", "logfc", "fc", "avg", "effect"]) or pick_num([])
            out[ec] = pd.to_numeric(user_df[src], errors="coerce").fillna(0.0) if src else 0.0
        elif any(k in low for k in ("genename", "gene_id", "geneid", "symbol", "gene")):
            src = pick_cat(["gene", "symbol", "id", "name"]) or (id_text_cols[0] if id_text_cols else (cat_cols[0] if cat_cols else user_cols[0]))
            out[ec] = user_df[src].astype(str)
        elif any(k in low for k in ("group", "type", "species", "continent", "class", "treatment", "category", "condition", "factor", "dose", "supp", "sex", "status")) and num_cols and len(user_cols) > 2 and ec not in cat_cols:
            # only treat as categorical if a categorical column exists
            src = pick_cat(["group", "type", "species", "class", "treat", "condition", "category", "dose"])
            if src:
                out[ec] = user_df[src].astype(str)
                if src in cat_cols and src not in used_cat:
                    used_cat.append(src)
            else:
                out[ec] = pd.to_numeric(user_df[pick_num([])], errors="coerce")
        elif low in ("id", "sample", "sample_id", "name", "label", "label_x", "label_y", "country", "entity"):
            src = pick_cat(["name", "label", "id", "country", "sample"])
            out[ec] = user_df[src].astype(str) if src else [f"S{i}" for i in range(len(user_df))]
        else:
            # numeric columns by default for non-obvious names
            src = pick_num([])
            if src is not None:
                out[ec] = pd.to_numeric(user_df[src], errors="coerce").fillna(0.0)
                if src not in used_num:
                    used_num.append(src)
            else:
                src_cat = pick_cat([])
                out[ec] = user_df[src_cat].astype(str) if src_cat else 1

    # Limit rows to avoid huge R script CSV if user uploaded 100k rows (sample sensibly)
    if len(out) > max_rows:
        out = out.sample(max_rows, random_state=42).reset_index(drop=True)
    # Fill any all-NaN numeric cols with 1
    for c in out.columns:
        if pd.api.types.is_numeric_dtype(out[c]) and out[c].isna().all():
            out[c] = np.random.RandomState(42).uniform(1, 20, size=len(out))
    return out


# ---------------------------------------------------------------------------
# 4. PDF page selection & single-page vector normalization
# ---------------------------------------------------------------------------
def pdf_has_real_content(pdf_path: Path) -> bool:
    try:
        doc = pymupdf.open(str(pdf_path))
        if len(doc) == 0:
            return False
        best = 0.0
        for pg in doc:
            sc = len(pg.get_drawings()) + 5 * len(pg.get_images()) + 0.05 * len(pg.get_text())
            best = max(best, sc)
        doc.close()
        return best >= 8
    except Exception:
        return False


def best_pdf_page_to_single(in_pdf: Path, out_pdf: Path, out_png: Path, preview_png: Path, dpi_png: int = 600) -> bool:
    try:
        doc = pymupdf.open(str(in_pdf))
        if len(doc) == 0:
            return False
        scores = [len(pg.get_drawings()) + 5 * len(pg.get_images()) + 0.05 * len(pg.get_text()) for pg in doc]
        max_sc = max(scores)
        if max_sc < 5:
            return False
        cand = [i for i, s in enumerate(scores) if s >= 0.65 * max_sc and s > 5]
        idx = cand[-1] if cand else max(range(len(scores)), key=lambda i: scores[i])
        single = pymupdf.open()
        single.insert_pdf(doc, from_page=idx, to_page=idx)
        tmp_pdf = out_pdf.with_name(out_pdf.stem + "_tmp_single.pdf")
        single.save(str(tmp_pdf))
        single.close()
        doc.close()
        shutil.move(str(tmp_pdf), str(out_pdf))
        sdoc = pymupdf.open(str(out_pdf))
        pg = sdoc[0]
        pg.get_pixmap(dpi=140).save(str(preview_png))
        pg.get_pixmap(dpi=dpi_png).save(str(out_png))
        sdoc.close()
        return out_pdf.exists() and out_pdf.stat().st_size > 800
    except Exception:
        return False


# ---------------------------------------------------------------------------
# 5. R code execution via Rscript + exec_script.R
# ---------------------------------------------------------------------------
def run_r_code(
    r_code: str,
    user_df: Optional[pd.DataFrame] = None,
    palette: Optional[str] = None,
    font_size: Optional[float] = None,
    width_in: float = 8.0,
    height_in: float = 6.0,
    out_dir: Optional[Path] = None,
    dpi: int = 600,
    timeout: int = 120,
    inject_user_df: bool = True,
) -> Dict[str, Any]:
    rscript, r_ver = find_rscript()
    if not rscript:
        return {"ok": False, "engine_used": "python", "error": "Rscript not found on this machine"}

    out_dir = Path(out_dir) if out_dir else CACHE_ROOT / "runs" / uuid.uuid4().hex[:12]
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir = out_dir / "work"
    work_dir.mkdir(exist_ok=True)

    # Prepare user data CSV with column mapping to script's expected inline CSV columns
    user_csv_path = ""
    if user_df is not None and len(user_df) > 0 and inject_user_df:
        exp_cols = extract_expected_cols_from_r(r_code)
        if exp_cols:
            adf = adapt_user_df_for_script(user_df, exp_cols)
        else:
            adf = user_df.head(1000).copy()
        ucsv = work_dir / "user_data_mapped.csv"
        adf.to_csv(ucsv, index=False)
        user_csv_path = str(ucsv).replace("\\", "/")

    pal_cols = palette_hex_list(palette, n=8)
    pal_hex_str = ",".join(pal_cols) if pal_cols else ""
    # font scale: target font_size (pt) / reference 11 pt
    fscale = (float(font_size) / 11.0) if font_size else 1.0
    fscale = max(0.4, min(3.0, fscale))

    # Write R code file directly (user CSV substitution is handled natively inside exec_script.R)
    script_file = work_dir / "plot_code.R"
    script_file.write_text(r_code, encoding="utf-8")

    out_pdf = out_dir / "figure.pdf"
    out_png = out_dir / "figure_600dpi.png"
    prev_png = out_dir / "figure_preview.png"
    for p in (out_pdf, out_png, prev_png):
        if p.exists():
            try:
                p.unlink()
            except Exception:
                pass

    env = os.environ.copy()
    env["SCIPLOT_R_RUNTIME"] = str(BASE_RUNTIME_R).replace("\\", "/")
    env["SCIPLOT_PALETTE_HEX"] = pal_hex_str
    env["SCIPLOT_GALLERY_DATA"] = str(SKILL_DIR / "assets" / "gallery" / "data").replace("\\", "/")

    cmd = [
        rscript, "--vanilla", str(RUNTIME_R),
        str(script_file).replace("\\", "/"),
        user_csv_path if user_csv_path else "NONE",
        pal_hex_str if pal_hex_str else "NONE",
        f"{fscale:.4f}",
        f"{width_in:.3f}",
        f"{height_in:.3f}",
        str(out_pdf).replace("\\", "/"),
        str(out_png).replace("\\", "/"),
        str(int(dpi)),
        str(work_dir).replace("\\", "/"),
    ]
    # NOTE: do NOT pass user_csv_path as arg[2] override conflict; exec_script reads .user_df only if used, our header already overrides read.csv


    try:
        proc = subprocess.run(cmd, cwd=str(work_dir), env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
        log = (proc.stdout or "") + "\n" + (proc.stderr or "")
        if not out_pdf.exists() or out_pdf.stat().st_size < 600:
            return {"ok": False, "engine_used": "R", "error": log[-500:] or "R produced no PDF", "rscript": rscript}

        doc = pymupdf.open(str(out_pdf))
        npages = len(doc)
        doc.close()
        if npages != 1 or not pdf_has_real_content(out_pdf):
            ok_s = best_pdf_page_to_single(out_pdf, out_pdf, out_png, prev_png, dpi_png=dpi)
            if not ok_s:
                return {"ok": False, "engine_used": "R", "error": log[-450:] + "\n[R produced blank plot; fallback]", "rscript": rscript}
        else:
            sdoc = pymupdf.open(str(out_pdf))
            pg = sdoc[0]
            pg.get_pixmap(dpi=140).save(str(prev_png))
            pg.get_pixmap(dpi=dpi).save(str(out_png))
            sdoc.close()
        return {
            "ok": True, "engine_used": "R", "r_version": r_ver, "rscript": rscript,
            "pdf": str(out_pdf), "png": str(out_png), "preview_png": str(prev_png), "log": log[-800:],
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "engine_used": "R", "error": f"R execution timed out after {timeout}s"}
    except Exception as e:
        return {"ok": False, "engine_used": "R", "error": str(e)}


# ---------------------------------------------------------------------------
# 6. Python engine execution (recipes, book figures, or custom Python code string)
# ---------------------------------------------------------------------------
def _scale_fig_fonts(fig, target_font_size: Optional[float], base_font_size: float = 10.0):
    import matplotlib.text as mtext
    if not target_font_size:
        return
    ratio = float(target_font_size) / base_font_size
    ratio = max(0.4, min(3.0, ratio))
    for txt in fig.findobj(mtext.Text):
        try:
            txt.set_fontsize(txt.get_fontsize() * ratio)
        except Exception:
            pass


_MPL_LOCK = __import__('threading').RLock()


def _run_python_recipe_impl(
    kind: str,  # 'recipe' or 'book'
    key: str,
    data: Optional[pd.DataFrame] = None,
    kwargs: Optional[Dict[str, Any]] = None,
    palette: Optional[str] = None,
    font_size: Optional[float] = None,
    width_in: float = 8.0,
    height_in: float = 6.0,
    out_dir: Optional[Path] = None,
    dpi: int = 600,
) -> Dict[str, Any]:
    import matplotlib
    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    matplotlib.rcParams["pdf.fonttype"] = 42
    matplotlib.rcParams["ps.fonttype"] = 42

    from sci_plot import plot_recipe, plot_book_figure

    out_dir = Path(out_dir) if out_dir else CACHE_ROOT / "runs" / uuid.uuid4().hex[:12]
    out_dir.mkdir(parents=True, exist_ok=True)
    out_pdf = out_dir / "figure.pdf"
    out_png = out_dir / "figure_600dpi.png"
    prev_png = out_dir / "figure_preview.png"

    kwargs = dict(kwargs or {})
    figsize = kwargs.pop("figsize", None) or (width_in, height_in)
    kwargs["figsize"] = (float(width_in), float(height_in)) if width_in and height_in else figsize

    plt.close("all")
    try:
        if kind == "book":
            from sci_plot import book_map, book_overrides_py as BOP
            info = book_map.get_figure(key)
            rid = info["recipe_id"]
            preset = dict(info.get("preset_kwargs") or {})
            preset.update(kwargs)
            _call_kw = {k: v for k, v in preset.items() if k not in ("figsize", "palette", "data")}
            ov_fig = BOP.draw_book_figure_py_override(key, data=data, palette=palette, font_size=font_size,
                                                      figsize=(float(width_in), float(height_in)), **_call_kw)
            if ov_fig is not None:
                # Do NOT call tight_layout on bespoke composed figures (preserves absolute axes positions)
                ov_fig.savefig(str(out_pdf), format="pdf", dpi=dpi, bbox_inches=None)
                ov_fig.savefig(str(out_png), format="png", dpi=dpi, bbox_inches=None)
                ov_fig.savefig(str(prev_png), format="png", dpi=130, bbox_inches=None)
                plt.close(ov_fig)
                plt.close("all")
                return {"ok": True, "engine_used": "Python", "bespoke_override": True,
                        "pdf": str(out_pdf), "png": str(out_png), "preview_png": str(prev_png)}
            preset = dict(info.get("preset_kwargs") or {})
            preset.update(kwargs)
            if palette:
                preset["palette"] = palette
            out = plot_recipe(rid, data=data, out=None, close=False, return_fig=True, engine="python", **preset)
        else:
            if palette:
                kwargs["palette"] = palette
            out = plot_recipe(key, data=data, out=None, close=False, return_fig=True, engine="python", **kwargs)

        # plot_recipe returns dict with key "figure" (matplotlib Figure) when close=False
        fig = None
        if isinstance(out, dict) and out.get("figure") is not None:
            fig = out["figure"]
        elif hasattr(out, "savefig"):
            fig = out
        if fig is None:
            fig = plt.gcf()

        fig.set_size_inches(float(width_in), float(height_in))
        _scale_fig_fonts(fig, font_size, base_font_size=10.0)
        try:
            fig.tight_layout()
        except Exception:
            pass
        fig.savefig(str(out_pdf), format="pdf", dpi=dpi, bbox_inches=None)
        fig.savefig(str(out_png), format="png", dpi=dpi, bbox_inches=None)
        fig.savefig(str(prev_png), format="png", dpi=130, bbox_inches=None)
        plt.close(fig)
        plt.close("all")
        return {"ok": True, "engine_used": "Python", "pdf": str(out_pdf), "png": str(out_png), "preview_png": str(prev_png)}
    except Exception as e:
        plt.close("all")
        return {"ok": False, "engine_used": "Python", "error": f"{type(e).__name__}: {str(e)[:300]}"}


def _run_python_code_string_impl(
    py_code: str,
    palette: Optional[str] = None,
    font_size: Optional[float] = None,
    width_in: float = 8.0,
    height_in: float = 6.0,
    out_dir: Optional[Path] = None,
    dpi: int = 600,
) -> Dict[str, Any]:
    """Execute gallery/custom Python matplotlib code and capture active figure."""
    import matplotlib
    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt
    matplotlib.rcParams["pdf.fonttype"] = 42
    matplotlib.rcParams["ps.fonttype"] = 42

    out_dir = Path(out_dir) if out_dir else CACHE_ROOT / "runs" / uuid.uuid4().hex[:12]
    out_dir.mkdir(parents=True, exist_ok=True)
    out_pdf = out_dir / "figure.pdf"
    out_png = out_dir / "figure_600dpi.png"
    prev_png = out_dir / "figure_preview.png"
    plt.close("all")
    try:
        g: Dict[str, Any] = {"__name__": "__main__"}
        exec(compile(py_code, "<gallery_py>", "exec"), g)
        figs = [plt.figure(n) for n in plt.get_fignums()]
        figs = [f for f in figs if len(f.axes) > 0]
        if not figs:
            raise RuntimeError("Python code produced no matplotlib figure")
        fig = figs[-1]
        fig.set_size_inches(float(width_in), float(height_in))
        _scale_fig_fonts(fig, font_size, base_font_size=10.0)
        fig.savefig(str(out_pdf), format="pdf", dpi=dpi, bbox_inches=None)
        fig.savefig(str(out_png), format="png", dpi=dpi, bbox_inches=None)
        fig.savefig(str(prev_png), format="png", dpi=130, bbox_inches=None)
        plt.close("all")
        return {"ok": True, "engine_used": "Python", "pdf": str(out_pdf), "png": str(out_png), "preview_png": str(prev_png)}
    except Exception as e:
        plt.close("all")
        return {"ok": False, "engine_used": "Python", "error": f"{type(e).__name__}: {str(e)[:260]}"}


def run_python_recipe(*args, **kwargs):
    with _MPL_LOCK:
        return _run_python_recipe_impl(*args, **kwargs)


def run_python_code_string(*args, **kwargs):
    with _MPL_LOCK:
        return _run_python_code_string_impl(*args, **kwargs)


# ---------------------------------------------------------------------------
# 7. Cached high-level figure rendering for studio
# ---------------------------------------------------------------------------
def _runtime_cache_ver() -> str:
    try:
        rt_dir = SKILL_DIR / "app" / "runtime"
        parts = []
        for fn in ("base_runtime.R", "exec_script.R"):
            fp = rt_dir / fn
            if fp.exists():
                parts.append(hashlib.md5(fp.read_bytes()).hexdigest()[:8])
        eb_file = Path(__file__).resolve()
        if eb_file.exists():
            parts.append(hashlib.md5(eb_file.read_bytes()).hexdigest()[:8])
        return "-".join(parts)
    except Exception:
        return "v1"


def cached_render(
    source: Dict[str, Any],
    user_df: Optional[pd.DataFrame] = None,
    palette: Optional[str] = None,
    font_size: Optional[float] = None,
    width_in: float = 7.0,
    height_in: float = 5.5,
    engine: str = "auto",
    out_base: Optional[Path] = None,
    dpi: int = 600,
) -> Dict[str, Any]:
    """Render with disk cache keyed by all parameters. Returns PDF + 600dpi PNG + preview PNG."""
    data_hash = "builtin"
    if user_df is not None:
        data_hash = hashlib.md5(pd.util.hash_pandas_object(user_df.head(500), index=True).values.tobytes() + str(user_df.columns.tolist()).encode()).hexdigest()[:16]

    src_s = json.dumps(source, sort_keys=True, ensure_ascii=False, default=str)
    key_str = f"{src_s}|{data_hash}|{palette}|{font_size}|{round(width_in,3)}|{round(height_in,3)}|{engine}|{dpi}|{_runtime_cache_ver()}"
    k = hashlib.md5(key_str.encode("utf-8")).hexdigest()[:20]

    base_dir = Path(out_base) if out_base else CACHE_ROOT / "cache"
    cdir = base_dir / k
    cdir.mkdir(parents=True, exist_ok=True)
    done_marker = cdir / "done.json"
    if done_marker.exists():
        try:
            meta = json.loads(done_marker.read_text(encoding="utf-8"))
            if Path(meta["pdf"]).exists() and Path(meta["preview_png"]).exists():
                meta["cached"] = True
                return meta
        except Exception:
            pass

    stype = source.get("type")
    res: Dict[str, Any] = {}
    r_info = find_rscript()

    if stype == "book":
        fid = str(source["fid"])
        r_file = R_SCRIPTS_DIR / f"fig_{fid.replace('.', '_')}.R"
        # Also allow runtime override r_file path
        if source.get("r_file"):
            r_file = Path(source["r_file"])
        eng_used = engine
        if engine in ("auto", "r") and r_info[0] and r_file.exists():
            r_code = r_file.read_text(encoding="utf-8")
            res = run_r_code(r_code, user_df=user_df, palette=palette, font_size=font_size,
                             width_in=width_in, height_in=height_in, out_dir=cdir, dpi=dpi)
            if res.get("ok"):
                res["engine_used"] = "R"
            elif engine == "r":
                return {"ok": False, "engine_used": "R", "error": res.get("error", "R failed")}
        if not res.get("ok"):
            # Fallback Python
            kw = dict(source.get("kwargs") or {})
            res = run_python_recipe("book", fid, data=user_df, kwargs=kw, palette=palette,
                                    font_size=font_size, width_in=width_in, height_in=height_in, out_dir=cdir, dpi=dpi)

    elif stype == "recipe":
        kw = dict(source.get("kwargs") or {})
        use_eng, r_path, r_ver = resolve_engine(engine)
        res = {}
        if use_eng == "r":
            # R-first on user data: render with ggplot2 via dual_engine.render_recipe_r (uses REAL user data)
            try:
                from sci_plot import dual_engine as DE
                r_res = DE.render_recipe_r(str(source["recipe"]), data=user_df, kwargs=kw, palette=palette,
                                           font_size=font_size, figsize=(float(width_in), float(height_in)), dpi=dpi)
                if r_res.get("ok") and r_res.get("pdf") and Path(r_res["pdf"]).exists():
                    # Extract single best page PDF + render 600dpi PNG & preview PNG into cdir
                    s_pdf = Path(r_res["pdf"])
                    tmp_out_pdf = cdir / "_r_multi_tmp.pdf"
                    tmp_out_pdf.write_bytes(s_pdf.read_bytes())
                    ok_s = best_pdf_page_to_single(tmp_out_pdf, cdir / "figure.pdf", cdir / "figure_600dpi.png",
                                                   cdir / "figure_preview.png", dpi_png=dpi)
                    try:
                        tmp_out_pdf.unlink()
                    except Exception:
                        pass
                    if ok_s and pdf_has_real_content(cdir / "figure.pdf"):
                        res = {
                            "ok": True, "engine_used": "R", "r_version": r_res.get("r_version") or r_ver,
                            "pdf": str(cdir / "figure.pdf"), "png": str(cdir / "figure_600dpi.png"),
                            "preview_png": str(cdir / "figure_preview.png"),
                            "r_script_used": r_res.get("r_script_used") or "",
                        }
            except Exception as _re:
                res = {}
        if not res.get("ok"):
            res = run_python_recipe("recipe", str(source["recipe"]), data=user_df, kwargs=kw, palette=palette,
                                    font_size=font_size, width_in=width_in, height_in=height_in, out_dir=cdir, dpi=dpi)

    elif stype == "r_code":
        code = source["code"]
        if user_df is not None and source.get("inject_user_csv") and "read.csv(text" not in code:
            # expose `df` in R from user data via wrapper
            pass
        res = run_r_code(code, user_df=user_df, palette=palette, font_size=font_size,
                         width_in=width_in, height_in=height_in, out_dir=cdir, dpi=dpi)

    elif stype == "py_code":
        res = run_python_code_string(source["code"], palette=palette, font_size=font_size,
                                     width_in=width_in, height_in=height_in, out_dir=cdir, dpi=dpi)
    else:
        return {"ok": False, "error": f"unknown source type {stype}"}

    if res.get("ok"):
        res["cached"] = False
        try:
            done_marker.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
    return res


# ---------------------------------------------------------------------------
# 8. Scientific figure composition (panel assembly) -> vector PDF + 600 dpi PNG
# ---------------------------------------------------------------------------
PANEL_LABEL_STYLES = {
    "upper": lambda i: chr(ord("A") + (i % 26)),
    "lower": lambda i: chr(ord("a") + (i % 26)),
    "number": lambda i: str(i + 1),
    "roman": lambda i: _to_roman(i + 1),
}


def _to_roman(num: int) -> str:
    vals = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for v, s in vals:
        while num >= v:
            out += s
            num -= v
    return out


def compose_panels(
    panels: List[Dict[str, Any]],
    canvas_width_in: float,
    canvas_height_in: float,
    label_style: str = "upper",  # upper | lower | number | roman | custom | none
    label_bold: bool = True,
    label_font_size: float = 16,
    label_prefix: str = "",
    label_suffix: str = "",
    label_dx_in: float = 0.06,
    label_dy_in: float = 0.06,
    save_dir: Optional[Path] = None,
    basename: str = "composition",
) -> Dict[str, Any]:
    """Compose rendered vector PDFs into a single multi-panel PDF (vector Form XObjects)
    plus a 600 dpi PNG and a preview PNG."""
    from concurrent.futures import ThreadPoolExecutor

    save_dir = Path(save_dir) if save_dir else (CACHE_ROOT / "compositions" / uuid.uuid4().hex[:10])
    save_dir.mkdir(parents=True, exist_ok=True)

    # 1. Ensure each panel has its individually sized vector PDF (re-render with per-panel width/height/font_size)
    def prepare_panel(item: Tuple[int, Dict[str, Any]]) -> Dict[str, Any]:
        idx, p = item
        w_in = max(1.0, min(24.0, float(p.get("width", 4.0))))
        h_in = max(1.0, min(24.0, float(p.get("height", 3.5))))
        fsize = p.get("font_size")
        src = p.get("source")
        pdf_path = p.get("pdf_path")
        # Re-render if font_size specified and differs from already rendered, or if no pdf_path
        if src and (not pdf_path or p.get("force_rerender", False)):
            r = cached_render(src, user_df=p.get("user_df"), palette=p.get("palette"), font_size=fsize,
                              width_in=w_in, height_in=h_in, engine=p.get("engine", "auto"), dpi=300)
            if r.get("ok"):
                pdf_path = r["pdf"]
        return {**p, "width": w_in, "height": h_in, "_pdf_path": pdf_path}

    with ThreadPoolExecutor(max_workers=4) as ex:
        prepped = list(ex.map(prepare_panel, enumerate(panels)))

    out_pdf = save_dir / f"{basename}.pdf"
    out_png = save_dir / f"{basename}_600dpi.png"
    prev_png = save_dir / f"{basename}_preview.png"

    doc = pymupdf.open()
    page = doc.new_page(width=canvas_width_in * 72.0, height=canvas_height_in * 72.0)

    for i, p in enumerate(prepped):
        pdf_path = p.get("_pdf_path")
        if not pdf_path or not Path(pdf_path).exists():
            continue
        src = pymupdf.open(str(pdf_path))
        if len(src) == 0:
            continue
        x_in = float(p.get("x", 0.2))
        y_in = float(p.get("y", 0.2))
        w_in = float(p["width"])
        h_in = float(p["height"])
        # Reserve a clean top strip for panel label so labels never overlap y-axis tick numbers
        pad_top_in = 0.0
        if label_style != "none" or (p.get("label_text") or ""):
            pad_top_in = max(0.20, float(label_font_size) / 72.0 * 1.10)
        rect = pymupdf.Rect(x_in * 72.0, (y_in + pad_top_in) * 72.0, (x_in + w_in) * 72.0, (y_in + h_in) * 72.0)
        page.show_pdf_page(rect, src, 0, keep_proportion=True)
        src.close()

        # Panel label in top-left corner strip (vector text object, editable in Illustrator)
        if label_style != "none":
            custom_txt = p.get("label_text")
            if custom_txt is not None and str(custom_txt) != "":
                txt = str(custom_txt)
            elif label_style in PANEL_LABEL_STYLES:
                txt = PANEL_LABEL_STYLES[label_style](i)
            else:
                txt = str(i + 1)
            full_label = f"{label_prefix}{txt}{label_suffix}"
            tx = (x_in + max(0.04, label_dx_in * 0.6)) * 72.0
            ty = (y_in + pad_top_in - 0.08) * 72.0
            fname = "hebo" if label_bold else "helv"
            try:
                page.insert_text(pymupdf.Point(tx, ty), full_label, fontname=fname,
                                 fontsize=float(label_font_size), color=(0, 0, 0))
            except Exception:
                page.insert_text(pymupdf.Point(tx, ty), txt if txt.isascii() else str(i + 1),
                                 fontname="hebo", fontsize=float(label_font_size), color=(0, 0, 0))

    doc.save(str(out_pdf), garbage=4, deflate=True)
    txt_chars = len(page.get_text().strip())
    pix_hi = page.get_pixmap(dpi=600)
    pix_hi.save(str(out_png))
    pix_prev = page.get_pixmap(dpi=110)
    pix_prev.save(str(prev_png))
    doc.close()
    return {"ok": True, "pdf": str(out_pdf), "png": str(out_png), "preview_png": str(prev_png), "pdf_text_chars": txt_chars, "png_dpi": 600}
