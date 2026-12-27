# -*- coding: utf-8 -*-
"""
R-first dual engine for sci-plot.

Policy (user specification):
  - engine="auto" (default): detect R on the user's machine (PATH, Windows registry, common install directories).
    If R is installed, prefer R for plotting; if R execution fails, transparently fall back to Python engine.
    If R is not installed, use Python directly.
  - engine="r": force R (raises error if R unavailable or script fails).
  - engine="python": force Python matplotlib engine.

Outputs vector PDF (editable text via cairo_pdf / pdf.fonttype=42) and high-DPI PNG.
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

# Path resolution inside skill folder:
# <skill_root>/scripts/sci_plot/dual_engine.py
_PKG_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = _PKG_DIR.parent
SKILL_ROOT = SCRIPTS_DIR.parent
R_SCRIPTS_DIR = SCRIPTS_DIR / "r_scripts"
APP_RUNTIME_DIR = SKILL_ROOT / "app" / "runtime"
BASE_RUNTIME_R = APP_RUNTIME_DIR / "base_runtime.R"
EXEC_SCRIPT_R = APP_RUNTIME_DIR / "exec_script.R"
GALLERY_DATA_DIR = SKILL_ROOT / "assets" / "gallery" / "data"

_R_ENV_CACHE: Optional[Dict[str, Any]] = None


def detect_r_environment(refresh: bool = False) -> Dict[str, Any]:
    """Detect Rscript executable and version. Returns dict with r_available, rscript, r_version, default_engine."""
    global _R_ENV_CACHE
    if _R_ENV_CACHE is not None and not refresh:
        return dict(_R_ENV_CACHE)

    candidates: List[str] = []
    for env_key in ("RSCRIPT", "RSCRIPT_PATH"):
        v = os.environ.get(env_key)
        if v and os.path.isfile(v):
            candidates.append(v)
    r_home = os.environ.get("R_HOME")
    if r_home:
        c = os.path.join(r_home, "bin", "Rscript.exe")
        if os.path.isfile(c):
            candidates.append(c)

    which_r = shutil.which("Rscript") or shutil.which("Rscript.exe")
    if which_r:
        candidates.append(which_r)

    if os.name == "nt":
        try:
            import winreg
            for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                for sub in (r"SOFTWARE\R-core\R", r"SOFTWARE\WOW6432Node\R-core\R"):
                    try:
                        with winreg.OpenKey(hive, sub) as k:
                            ip, _ = winreg.QueryValueEx(k, "InstallPath")
                            c = os.path.join(ip, "bin", "Rscript.exe")
                            if os.path.isfile(c):
                                candidates.append(c)
                    except Exception:
                        pass
        except Exception:
            pass
        for drive in ("D:", "C:", "E:", "F:"):
            for pat in (r"R-*\*\bin\Rscript.exe", r"R*\bin\Rscript.exe", r"Program Files\R\R-*\bin\Rscript.exe"):
                candidates.extend(sorted(glob.glob(os.path.join(drive + "\\", pat)), reverse=True))
    else:
        for c in ("/usr/local/bin/Rscript", "/usr/bin/Rscript", "/opt/homebrew/bin/Rscript"):
            if os.path.isfile(c):
                candidates.append(c)

    seen = set()
    for c in candidates:
        key = os.path.normcase(os.path.abspath(c))
        if key in seen or not os.path.isfile(c):
            continue
        seen.add(key)
        try:
            p = subprocess.run([c, "--version"], capture_output=True, text=True, timeout=8)
            out = (p.stdout or "") + (p.stderr or "")
            m = re.search(r"version\s+([0-9.]+)", out, re.IGNORECASE)
            ver = m.group(1) if m else "unknown"
            if p.returncode == 0 or "version" in out.lower():
                _R_ENV_CACHE = {
                    "r_available": True, "rscript": c, "r_version": ver, "default_engine": "r",
                    "message": f"检测到本机 R {ver}（{c}），默认优先使用 R 引擎绘图。",
                }
                return dict(_R_ENV_CACHE)
        except Exception:
            continue

    _R_ENV_CACHE = {
        "r_available": False, "rscript": None, "r_version": None, "default_engine": "python",
        "message": "未检测到本机 R 环境，使用 Python 引擎绘图（安装 R 后自动切换为 R 优先）。",
    }
    return dict(_R_ENV_CACHE)


# ---------------------------------------------------------------------------
# User data mapping for inline simulated CSV scripts
# ---------------------------------------------------------------------------
def extract_inline_csv_headers(r_code: str) -> List[str]:
    cols: List[str] = []
    for m in re.finditer(r'read\.csv\(text\s*=\s*"((?:\\.|[^"\\])*)"', r_code):
        raw = m.group(1)
        header = raw.split("\\n")[0].replace('\\"', '"')
        for p in header.split(","):
            p = p.strip().strip('"')
            if p and p not in cols:
                cols.append(p)
    return cols


def adapt_user_df(user_df: pd.DataFrame, expected_cols: List[str], max_rows: int = 800) -> pd.DataFrame:
    """Map arbitrary user columns onto expected R template columns by name & type semantics."""
    if not expected_cols:
        return user_df.head(max_rows).copy()
    import numpy as np
    user_cols = list(user_df.columns)
    num_cols = [c for c in user_cols if pd.api.types.is_numeric_dtype(user_df[c])]
    cat_cols = [c for c in user_cols if c not in num_cols or user_df[c].nunique(dropna=True) <= 8]

    out = pd.DataFrame(index=user_df.index)
    for ec in expected_cols:
        low = ec.lower()
        # exact or case-insensitive match first
        exact = next((c for c in user_cols if str(c).lower() == low), None)
        if exact is not None:
            out[ec] = user_df[exact]
            continue
        # keyword match in user's own column names
        kw_match = next((c for c in user_cols if any(tok in str(c).lower() for tok in [low])), None)
        if kw_match is not None:
            out[ec] = user_df[kw_match]
            continue
        if any(k in low for k in ("p_val", "pval", "pvalue", "fdr", "padj")):
            src = next((c for c in num_cols if any(k in str(c).lower() for k in ("p_val", "pval", "p", "fdr"))), num_cols[0] if num_cols else None)
            out[ec] = pd.to_numeric(user_df[src], errors="coerce").fillna(0.02) if src else np.random.RandomState(1).uniform(0.001, 0.2, len(user_df))
        elif any(k in low for k in ("log2", "logfc", "avg_log", "fc")):
            src = next((c for c in num_cols if any(k in str(c).lower() for k in ("log", "fc"))), num_cols[0] if num_cols else None)
            out[ec] = pd.to_numeric(user_df[src], errors="coerce").fillna(0.0) if src else 0.0
        elif any(k in low for k in ("gene", "name", "symbol", "label", "taxa", "genus")) and cat_cols:
            src = next((c for c in cat_cols if any(k in str(c).lower() for k in ("gene", "name", "label", "id"))), cat_cols[0])
            out[ec] = user_df[src].astype(str)
        elif any(k in low for k in ("group", "type", "class", "species", "continent", "category")) and cat_cols:
            src = cat_cols[hash(ec) % len(cat_cols)]
            out[ec] = user_df[src].astype(str)
        elif num_cols:
            src = num_cols[hash(ec) % len(num_cols)]
            out[ec] = pd.to_numeric(user_df[src], errors="coerce").fillna(0.0)
        else:
            out[ec] = np.random.RandomState(abs(hash(ec)) % 10000).normal(10, 3, len(user_df))
    if len(out) > max_rows:
        out = out.sample(max_rows, random_state=42).reset_index(drop=True)
    return out


def _palette_hex(palette, n: int = 8) -> str:
    if not palette:
        return ""
    if isinstance(palette, (list, tuple)):
        return ",".join(str(c) for c in palette if str(c).startswith("#"))
    try:
        from . import palettes as P
        cols = P.get_colors(n, palette=str(palette))
        if cols:
            return ",".join(str(c) for c in cols if str(c).startswith("#"))
    except Exception:
        pass
    return ""


def _load_user_df(data) -> Optional[pd.DataFrame]:
    if data is None:
        return None
    if isinstance(data, pd.DataFrame):
        return data.copy()
    try:
        from . import common as C
        return C.load_table(data)
    except Exception:
        p = Path(str(data))
        if p.exists() and p.suffix.lower() in (".xlsx", ".xls"):
            return pd.read_excel(p)
        return pd.read_csv(p)


# ---------------------------------------------------------------------------
# Generic R code runner (used by both studio bridge and direct API)
# ---------------------------------------------------------------------------
def run_r_script(
    r_script_path: Path,
    data=None,
    palette=None,
    font_size: Optional[float] = None,
    figsize: Tuple[float, float] = (8.0, 6.0),
    out_dir: Optional[Path] = None,
    dpi: int = 300,
    timeout: int = 150,
) -> Dict[str, Any]:
    env_info = detect_r_environment()
    if not env_info["r_available"]:
        return {"ok": False, "engine_used": "R", "error": "Rscript not found on this machine"}
    if not BASE_RUNTIME_R.exists() or not EXEC_SCRIPT_R.exists():
        return {"ok": False, "engine_used": "R", "error": "R runtime files (app/runtime/*.R) not found in skill folder"}

    r_script_path = Path(r_script_path)
    r_code = r_script_path.read_text(encoding="utf-8")

    wdir_root = Path(tempfile.gettempdir()) / "sci_plot_dual_r" / uuid.uuid4().hex[:10]
    work_dir = wdir_root / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    # Prepare user data CSV if supplied
    user_csv_arg = "NONE"
    udf = _load_user_df(data)
    if udf is not None and len(udf) > 0:
        exp_cols = extract_inline_csv_headers(r_code)
        adf = adapt_user_df(udf, exp_cols)
        ucsv = work_dir / "user_data_mapped.csv"
        adf.to_csv(ucsv, index=False)
        user_csv_arg = str(ucsv).replace("\\", "/")

    pal_hex = _palette_hex(palette)
    fscale = max(0.4, min(3.0, float(font_size) / 11.0)) if font_size else 1.0
    w_in, h_in = float(figsize[0]), float(figsize[1])

    out_pdf = wdir_root / "figure.pdf"
    out_png = wdir_root / "figure_r.png"

    env = os.environ.copy()
    env["SCIPLOT_R_RUNTIME"] = str(BASE_RUNTIME_R).replace("\\", "/")
    env["SCIPLOT_GALLERY_DATA"] = str(GALLERY_DATA_DIR).replace("\\", "/") if GALLERY_DATA_DIR.exists() else ""

    cmd = [
        env_info["rscript"], "--vanilla", str(EXEC_SCRIPT_R),
        str(r_script_path).replace("\\", "/"),
        user_csv_arg,
        pal_hex if pal_hex else "NONE",
        f"{fscale:.4f}",
        f"{w_in:.3f}",
        f"{h_in:.3f}",
        str(out_pdf).replace("\\", "/"),
        str(out_png).replace("\\", "/"),
        str(int(dpi)),
        str(work_dir).replace("\\", "/"),
    ]
    try:
        p = subprocess.run(cmd, cwd=str(work_dir), env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        log = (p.stdout or "") + "\n" + (p.stderr or "")
        if not out_pdf.exists() or out_pdf.stat().st_size < 800:
            return {"ok": False, "engine_used": "R", "error": log[-400:] or "R did not produce PDF"}

        # Verify vector content and produce clean single-page PDF + PNG at exact requested dpi
        import pymupdf
        doc = pymupdf.open(str(out_pdf))
        if len(doc) == 0:
            return {"ok": False, "engine_used": "R", "error": "R PDF has 0 pages"}
        scores = [len(doc[i].get_drawings()) + 4 * len(doc[i].get_images()) + 0.02 * len(doc[i].get_text()) for i in range(len(doc))]
        mx = max(scores)
        if mx < 4:
            return {"ok": False, "engine_used": "R", "error": "R produced blank PDF page"}
        cand = [i for i, s in enumerate(scores) if s >= 0.65 * mx and s > 5]
        bi = cand[-1] if cand else int(max(range(len(scores)), key=lambda i: scores[i]))
        single = pymupdf.open()
        single.insert_pdf(doc, from_page=bi, to_page=bi)
        single.save(str(wdir_root / "single.pdf"))
        single.close()
        doc.close()
        with pymupdf.open(str(wdir_root / "single.pdf")) as sdoc:
            sdoc[0].get_pixmap(dpi=dpi).save(str(out_png))
        return {
            "ok": True, "engine_used": "R", "r_version": env_info["r_version"],
            "pdf": str(wdir_root / "single.pdf"), "png": str(out_png), "log": log[-600:],
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "engine_used": "R", "error": f"R script timed out after {timeout}s"}
    except Exception as e:
        return {"ok": False, "engine_used": "R", "error": f"{type(e).__name__}: {e}"}


def save_fig_files(render_res: Dict[str, Any], out: Optional[str], formats: Optional[Sequence[str]] = None, dpi: int = 300) -> Dict[str, str]:
    """Copy produced pdf/png into user-requested `out` path stem."""
    formats = list(formats or ("pdf", "png"))
    if out is None:
        return {"pdf": render_res["pdf"], "png": render_res["png"]} if render_res.get("pdf") and render_res.get("png") else {}
    out_p = Path(out)
    stem = out_p.parent / out_p.stem
    stem.parent.mkdir(parents=True, exist_ok=True)
    files: Dict[str, str] = {}
    for fmt in formats:
        f_low = fmt.lower()
        if f_low == "pdf" and render_res.get("pdf"):
            dst = stem.with_suffix(".pdf")
            if Path(render_res["pdf"]).resolve() != dst.resolve():
                shutil.copyfile(render_res["pdf"], dst)
            files["pdf"] = str(dst)
        elif f_low in ("png", "tif", "tiff", "jpg") and render_res.get("png"):
            ext = ".png" if f_low == "png" else f".{f_low}"
            dst = stem.with_suffix(ext)
            if f_low == "png":
                shutil.copyfile(render_res["png"], dst)
            else:
                from PIL import Image
                Image.open(render_res["png"]).save(str(dst), dpi=(dpi, dpi))
            files[f_low] = str(dst)
    return files


def render_book_figure_r(
    fig_id: str,
    data=None,
    palette=None,
    font_size: Optional[float] = None,
    figsize: Optional[Tuple[float, float]] = None,
    dpi: int = 300,
) -> Dict[str, Any]:
    r_file = R_SCRIPTS_DIR / f"fig_{str(fig_id).replace('.', '_')}.R"
    if not r_file.exists():
        return {"ok": False, "error": f"R script not found for figure {fig_id} at {r_file}"}
    # Original aspect ratio preset per figure: prefer refined R script's own @figsize from manifest.json
    if figsize is None:
        try:
            import json as _json
            mpath = R_SCRIPTS_DIR / "manifest.json"
            if mpath.exists():
                mdata = _json.loads(mpath.read_text(encoding="utf-8"))
                entry = mdata.get(str(fig_id)) or {}
                fs_in = entry.get("figsize_in")
                if fs_in and len(fs_in) == 2:
                    figsize = (float(fs_in[0]), float(fs_in[1]))
        except Exception:
            pass
    if figsize is None:
        try:
            from . import book_map
            info = book_map.get_figure(fig_id)
            pk = info.get("preset_kwargs") or {}
            figsize = tuple(pk["figsize"]) if "figsize" in pk and isinstance(pk["figsize"], (list, tuple)) and len(pk["figsize"]) == 2 else (8.0, 6.2)
        except Exception:
            figsize = (8.0, 6.2)
    return run_r_script(r_file, data=data, palette=palette, font_size=font_size, figsize=figsize, dpi=dpi)



def render_recipe_r(
    recipe_id: str,
    data=None,
    kwargs: Optional[Dict[str, Any]] = None,
    palette=None,
    font_size: Optional[float] = None,
    figsize: Tuple[float, float] = (7.0, 5.2),
    dpi: int = 300,
) -> Dict[str, Any]:
    """Render a registered recipe via R (ggplot2), preferring verified textbook R scripts or r_bridge ggplot2 templates.
    Returns dict {ok, pdf, png, engine_used, r_version, r_script_used} or {ok: False, error}."""
    env_info = detect_r_environment()
    if not env_info["r_available"]:
        return {"ok": False, "engine_used": "R", "error": "R not installed"}

    # Strategy 1: verified textbook R script matching this recipe_id (ONLY when data is None, because
    # refined textbook scripts are self-contained with inline book data, NOT user data!)
    if data is None and R_SCRIPTS_DIR.exists():
        try:
            from . import book_map
            for fid, info in book_map.load_book_figures().items():
                if info.get("recipe_id") == recipe_id:
                    cand_r = R_SCRIPTS_DIR / f"fig_{fid.replace('.', '_')}.R"
                    if cand_r.exists():
                        # Use original textbook aspect ratio from preset figsize if caller did not explicitly resize
                        fs_use = figsize
                        res = run_r_script(cand_r, data=data, palette=palette, font_size=font_size, figsize=fs_use, dpi=dpi, timeout=120)
                        if res.get("ok"):
                            res["r_script_used"] = str(cand_r)
                            return res
        except Exception:
            pass

    # Strategy 2: r_bridge ggplot2 templates (standardized columns)
    try:
        from . import r_bridge, common as C
        tpl = r_bridge._TEMPLATES.get(recipe_id)
        if tpl is None:
            df_in = _load_user_df(data)
            if df_in is None:
                df_in = pd.DataFrame({"x": ["A", "B", "C", "D"] * 15, "y": [10, 14, 12, 13, 16, 15] * 10, "group": ["G1", "G2", "G3"] * 20})
            df_in = df_in.dropna(how="all")
            num_c = [c for c in df_in.columns if pd.api.types.is_numeric_dtype(df_in[c])]
            cat_c = [c for c in df_in.columns if not pd.api.types.is_numeric_dtype(df_in[c]) or df_in[c].nunique(dropna=True) <= 8]
            rlow = recipe_id.lower()
            cols_want = ["x", "y", "group"]
            if len(num_c) >= 1:
                y_src = num_c[0]
            else:
                y_src = df_in.columns[1] if df_in.shape[1] > 1 else df_in.columns[0]
            x_src = cat_c[0] if cat_c else (num_c[1] if len(num_c) > 1 else (num_c[0] if num_c else df_in.columns[0]))
            g_src = next((c for c in cat_c if c != x_src), None)
            if any(k in rlow for k in ("scatter", "corr", "volcano", "bubble", "manhattan", "ma_plot", "fit", "regression")) and len(num_c) >= 2:
                x_src, y_src = num_c[0], num_c[1]
            out_df = pd.DataFrame({"x": df_in[x_src].values, "y": pd.to_numeric(df_in[y_src], errors="coerce").values})
            if "x" in out_df and not pd.api.types.is_numeric_dtype(out_df["x"]) and out_df["x"].isna().all():
                out_df["x"] = df_in[x_src].astype(str).values
            out_df["group"] = df_in[g_src].astype(str).values if g_src else df_in[x_src].astype(str).values
            out_df = out_df.dropna(subset=["y"])
            notes = [f"x<-{x_src}", f"y<-{y_src}"]

            # Build appropriate R body by recipe semantics
            is_cont_x = pd.api.types.is_numeric_dtype(out_df["x"]) and out_df["x"].nunique() > 8
            if any(k in rlow for k in ("violin",)):
                body_override = 'ggplot(df, aes(x=factor(x), y=as.numeric(y), fill=factor(x))) + geom_violin(trim=FALSE, alpha=0.85, color="#333333") + geom_boxplot(width=0.15, fill="white", outlier.shape=NA) + scale_fill_manual(values=pal) + theme_bw(base_size=11) + theme(legend.position="none") + labs(x="Group", y="Value")\nprint(last_plot())'
            elif any(k in rlow for k in ("raincloud", "half_box", "gghalves")):
                body_override = 'ggplot(df, aes(x=factor(x), y=as.numeric(y), fill=factor(x))) + geom_violin(alpha=0.65, color=NA) + geom_boxplot(width=0.16, fill="white", outlier.shape=NA) + geom_jitter(width=0.1, size=1, alpha=0.5, color="#444444") + scale_fill_manual(values=pal) + theme_bw(base_size=11) + theme(legend.position="none") + labs(x="Group", y="Value")\nprint(last_plot())'
            elif any(k in rlow for k in ("box", "ttest", "wilcoxon", "anova")):
                body_override = 'ggplot(df, aes(x=factor(x), y=as.numeric(y), fill=factor(x))) + geom_boxplot(width=0.6, outlier.shape=NA, alpha=0.9) + geom_point(position=position_jitter(width=0.12, height=0), size=1.1, alpha=0.6, color="#333333") + scale_fill_manual(values=pal) + theme_bw(base_size=11) + theme(legend.position="none") + labs(x="Group", y="Value")\nprint(last_plot())'
            elif any(k in rlow for k in ("density", "ridge")):
                body_override = 'ggplot(df, aes(x=as.numeric(y), fill=factor(group), color=factor(group))) + geom_density(alpha=0.28, linewidth=0.7) + scale_fill_manual(values=pal) + scale_color_manual(values=pal) + theme_bw(base_size=11) + labs(x="Value", y="Density", fill="Group", color="Group")\nprint(last_plot())'
            elif any(k in rlow for k in ("hist",)):
                body_override = 'ggplot(df, aes(x=as.numeric(y))) + geom_histogram(bins=30, fill=pal[1], color="white", alpha=0.9) + theme_bw(base_size=11) + labs(x="Value", y="Count")\nprint(last_plot())'
            elif any(k in rlow for k in ("bar", "lollipop", "dot_plot", "dumbbell", "diverging")):
                if "lollipop" in rlow or "dumbbell" in rlow:
                    body_override = 'agg <- aggregate(as.numeric(y) ~ factor(x), data=df, FUN=mean); colnames(agg) <- c("x","y"); agg <- agg[order(agg$y),]; agg$x <- factor(agg$x, levels=agg$x); ggplot(agg, aes(x=x, y=y)) + geom_segment(aes(x=x, xend=x, y=0, yend=y), color=pal[2], linewidth=0.9) + geom_point(color=pal[1], size=3) + coord_flip() + theme_bw(base_size=11) + labs(x=NULL, y="Mean value")\nprint(last_plot())'
                else:
                    body_override = 'ggplot(df, aes(x=factor(x), y=as.numeric(y), fill=factor(x))) + stat_summary(fun=mean, geom="bar", width=0.65, color="white") + stat_summary(fun.data=mean_se, geom="errorbar", width=0.2, linewidth=0.6) + scale_fill_manual(values=pal) + theme_bw(base_size=11) + theme(legend.position="none") + labs(x="Group", y="Value")\nprint(last_plot())'
            elif any(k in rlow for k in ("pie", "donut", "rose", "nightingale", "waffle", "polar", "radial")):
                body_override = 'tab <- as.data.frame(table(factor(df$x))); colnames(tab) <- c("cat","n"); ggplot(tab, aes(x="", y=n, fill=cat)) + geom_bar(stat="identity", width=1, color="white") + coord_polar(theta="y") + scale_fill_manual(values=pal) + theme_void(base_size=11) + theme(legend.position="right")\nprint(last_plot())'
            elif any(k in rlow for k in ("line", "time", "trend", "area", "stream", "bump", "trajectory")):
                body_override = 'if (is.factor(x) || !is.numeric(x)) df$xnum <- as.numeric(factor(x)) else df$xnum <- as.numeric(x); ggplot(df, aes(x=df$xnum, y=as.numeric(y), color=factor(group), group=factor(group))) + geom_line(linewidth=0.8) + geom_point(size=1.6) + scale_color_manual(values=pal) + theme_bw(base_size=11) + labs(x="x", y="y", color="Group")\nprint(last_plot())'
            elif any(k in rlow for k in ("heatmap", "corr", "bubble_heat")):
                body_override = 'nm <- numeric_cols <- names(df); mat_df <- df; num_idx <- which(sapply(mat_df, is.numeric)); if (length(num_idx) >= 3) { m <- cor(as.matrix(mat_df[, num_idx]), use="pairwise.complete.obs"); mdf <- as.data.frame(as.table(m)); names(mdf) <- c("Var1","Var2","value"); ggplot(mdf, aes(Var1, Var2, fill=value)) + geom_tile(color="white") + scale_fill_gradient2(low="#3B6FB6", mid="white", high="#D1495B", midpoint=0) + theme_minimal(base_size=11) + theme(axis.text.x=element_text(angle=45, hjust=1), axis.title=element_blank()) } else { agg <- aggregate(as.numeric(y) ~ factor(x) + factor(group), data=df, FUN=mean); names(agg) <- c("x","group","y"); ggplot(agg, aes(x, group, fill=y)) + geom_tile(color="white") + scale_fill_gradientn(colours=pal) + theme_minimal(base_size=11) + theme(axis.title=element_blank()) }\nprint(last_plot())'
            elif any(k in rlow for k in ("scatter", "volcano", "bubble", "pca", "pcoa", "nmds", "fit", "bivariate")):
                body_override = 'if (!is.numeric(df$x)) df$xnum <- as.numeric(factor(df$x)) else df$xnum <- as.numeric(df$x); ggplot(df, aes(x=df$xnum, y=as.numeric(y), color=factor(group))) + geom_point(size=2, alpha=0.8) + scale_color_manual(values=pal) + theme_bw(base_size=11) + labs(x="x", y="y", color="Group")\nprint(last_plot())'
            else:
                body_override = None

            # Store override body in a lightweight pseudo-tpl for later injection
            if body_override is not None:
                tpl = {"_body_override": body_override, "packages": [], "cols": ["x", "y", "group"]}
            else:
                tpl = {"cols": ["x", "y", "group"]}
        else:
            df_in = _load_user_df(data)
            if df_in is None:
                # Load demo data from common if available, else mtcars-like built-in table from R export
                demo_csv = SCRIPTS_DIR / "sci_plot" / "assets" / "demo" / "demo.csv"
                df_in = pd.read_csv(demo_csv) if demo_csv.exists() else None
            if df_in is not None:
                out_df, notes = r_bridge._standardize_columns(df_in, recipe_id, kwargs or {}, tpl)
            else:
                # Generate standard-column demo data in R directly (mtcars / ToothGrowth / iris)
                out_df = None
                notes = ["use built-in R dataset mtcars/iris"]

        pal_cols = palette_hex_to_list(palette) or ["#3C5488", "#E64B35", "#4DBBD5", "#00A087", "#F39B7F", "#8491B4"]
        pal_r_vec = "c(" + ", ".join(f'"{c}"' for c in pal_cols[:12]) + ")"

        w_in, h_in = float(figsize[0]), float(figsize[1])
        # Build the ggplot body via r_bridge then strip its own ggsave wrapper (we render via exec_script.R for exact sizing/fonts)
        tmpd = Path(tempfile.gettempdir()) / "sci_plot_rec_r" / uuid.uuid4().hex[:10]
        tmpd.mkdir(parents=True, exist_ok=True)
        csv_p = tmpd / "plot_data.csv"
        csv_p_str = str(csv_p).replace("\\", "/")
        if tpl.get("_body_override"):
            body_clean = tpl["_body_override"].replace("\\n", "\n")
            full_code = None
        else:
            full_code = r_bridge.build_ggplot2_code(recipe_id, tmpd, pal_cols, notes, csv_name="plot_data.csv", fig_width=w_in, fig_height=h_in)
        if full_code is not None:
            s_idx = full_code.find("# ---- ggplot2 plotting code ----")
            e_idx = full_code.find("out_pdf <-", s_idx)
            body = full_code[s_idx:e_idx] if (s_idx != -1 and e_idx != -1) else full_code
            body = body.replace("# ---- ggplot2 plotting code ----", "")
            # Remove any ggsave / cairo_pdf lines inside body
            body_lines = [ln for ln in body.splitlines() if "ggsave(" not in ln and "out_pdf <-" not in ln]
            body_clean = "\n".join(body_lines)

        extra_pkgs = list(tpl.get("packages") or []) if tpl else []
        libs = "library(ggplot2)\n" + "\n".join(f"suppressPackageStartupMessages(try(library({p}), silent=TRUE))" for p in extra_pkgs)
        if out_df is not None and len(out_df) > 0:
            out_df.head(2000).to_csv(csv_p, index=False)
            read_line = f'df <- read.csv("{csv_p.as_posix()}", stringsAsFactors = FALSE, check.names = FALSE)\n'
        else:
            read_line = 'df <- data.frame(x = factor(rep(c("A","B","C","D"), 25)), y = abs(rnorm(100, 20, 6)), group = rep(c("G1","G2"), 50), label = paste0("g", 1:100))\n'

        r_code = f"{libs}\n{read_line}pal <- {pal_r_vec}\n{body_clean}\n"
        r_file = tmpd / "recipe_r_plot.R"
        r_file.write_text(r_code, encoding="utf-8")
        res = run_r_script(r_file, data=None, palette=palette, font_size=font_size, figsize=(w_in, h_in), dpi=dpi, timeout=120)
        if res.get("ok"):
            res["r_script_used"] = str(r_file)
        return res
    except Exception as e:
        return {"ok": False, "engine_used": "R", "error": f"{type(e).__name__}: {str(e)[:200]}"}


def palette_hex_to_list(palette, n: int = 8) -> List[str]:
    s = _palette_hex(palette, n=n)
    return [c for c in s.split(",") if c] if s else []
