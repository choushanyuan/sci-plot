# -*- coding: utf-8 -*-
"""Unified high-level plotting engine for sci-plot.

Supports:
  - plot_recipe(recipe, data=..., x=..., y=..., group=..., palette=..., out=..., formats=...)
  - plot_book_figure('图9.12' or '9.12' or '火山图', data=..., out=..., ...)
Column-parameter adaptation maps generic roles (x, y, group, category, value, label, ...) to each
recipe's actual parameter names, so user data with arbitrary column names plots cleanly.
"""
from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from . import common as C
from . import registry
from . import book_map
from . import palettes as P

C.apply_style()

# Role-specific parameter name candidates in priority order (used ONLY when the exact key is NOT in function params)
_ROLE_CANDIDATES: Dict[str, List[str]] = {
    "x": ["x", "category"],
    "y": ["y", "value"],
    "category": ["category", "x"],
    "value": ["value", "y", "freq"],
    "group": ["group"],  # never map group -> x implicitly
    "label": ["label"],
    "color": ["color", "group"],
    "size": ["size"],
    "size_col": ["size_col", "size"],
    "row": ["row"],
    "col": ["col"],
    "word": ["word"],
    "freq": ["freq", "value", "y"],
}

# Keys that are clearly plot-control knobs (never treated as column-name strings to remap)
_NON_COLUMN_KEYS = {
    "variant", "mode", "family", "figsize", "dpi", "formats", "out", "close", "palette", "title",
    "gradient", "max_stages", "n_axes", "brick", "mask_shape", "show_outline", "ncol", "thresholds",
    "cut_row", "cut_col", "cluster_rows", "cluster_cols", "z_score", "show_values", "vmin", "vmax",
    "max_intersections", "sets", "set_names", "edge_style", "threshold", "center", "max_edges",
    "level_cols", "max_rows", "max_cols", "highlight_rows", "show_labels", "scale_mode", "ring_style",
    "n_plots", "n_perm", "start_ang", "end_ang", "n_rings", "n_ang", "n_outer_groups", "label_map",
    "label_colors", "custom_text_map", "label_side", "rotation", "rotate", "span", "method",
    "two_groups", "show_diff", "show_mean_line", "show_diff", "jitter", "horizontal", "sort", "max_panels",
    "plasmid_name", "inner_size", "explode", "donut_width", "gap_deg", "rad", "max_words", "min_font", "max_font",
}


def _is_column_role_key(key: str) -> bool:
    return key in _ROLE_CANDIDATES and key not in _NON_COLUMN_KEYS


def infer_default_columns(df: pd.DataFrame, recipe_name: str) -> Dict[str, str]:
    """Choose sensible default x/y/group columns from an arbitrary user DataFrame for a given recipe."""
    ncols = C.numeric_cols(df)
    # candidate categorical columns: non-numeric or low-cardinality non-ID columns (exclude obvious IDs with nunique ~ nrows)
    n = len(df)
    cat_cols = []
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]):
            nu = df[c].nunique(dropna=True)
            if nu <= max(2, min(12, n // 2)):
                cat_cols.append(c)
        else:
            nu = df[c].nunique(dropna=True)
            if nu <= max(2, min(30, n)) and nu < n * 0.95:
                cat_cols.append(c)
    out: Dict[str, str] = {}
    r_low = recipe_name.lower()
    is_scatter_like = any(k in r_low for k in ("scatter", "fit", "line", "volcano", "bubble", "trajectory", "ternary", "manhattan", "density_scatter", "bump", "time_trend", "dumbbell", "lollipop"))
    is_time_like = any(k in r_low for k in ("line", "area", "time", "horizon", "trajectory", "bump")) and "scatter" not in r_low

    # pick x
    if is_time_like:
        time_cand = next((c for c in df.columns if any(w in str(c).lower() for w in ("time", "date", "day", "month", "hour", "year", "时间", "日期"))), None)
        out["x"] = time_cand or (cat_cols[0] if cat_cols else (ncols[0] if ncols else df.columns[0]))
    elif is_scatter_like:
        out["x"] = ncols[0] if ncols else (cat_cols[0] if cat_cols else df.columns[0])
    else:
        # box/bar/violin/raincloud/pie favor categorical x if present
        out["x"] = cat_cols[0] if cat_cols else (ncols[0] if ncols else df.columns[0])

    # pick y
    y_cands = [c for c in ncols if c != out["x"]]
    out["y"] = y_cands[0] if y_cands else (ncols[0] if ncols else df.columns[-1])

    # category / value for pie, treemap, waffle
    out["category"] = cat_cols[0] if cat_cols else out["x"]
    out["value"] = out["y"]

    # group: categorical column different from x when available
    g_cands = [c for c in cat_cols if c != out.get("x")]
    out["group"] = g_cands[0] if g_cands else None
    return out


def adapt_kwargs_for_func(fn, kwargs: Dict[str, Any], data_df: Optional[pd.DataFrame] = None,
                          fill_defaults: bool = False) -> Dict[str, Any]:
    """Map generic column role kwargs to the exact parameter names accepted by fn, without losing explicit params."""
    sig = inspect.signature(fn)
    params = sig.parameters
    has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())

    out: Dict[str, Any] = {}
    # Pass 1: explicit parameter names and non-column control knobs take priority unchanged
    for k, v in kwargs.items():
        if v is None and k in ("x", "y", "group", "label", "category", "value"):
            continue
        if k in params or (k not in _ROLE_CANDIDATES):
            if k in params or has_varkw:
                out[k] = v

    # Pass 2: map generic column role keys that were NOT direct parameter names
    mapped_keys_used = set(out.keys())
    for k, v in kwargs.items():
        if v is None:
            continue
        if not _is_column_role_key(k):
            continue
        if k in params:
            # already handled in pass 1
            continue
        # choose candidate param not already assigned with a DIFFERENT value
        cands = _ROLE_CANDIDATES.get(k, [])
        chosen = None
        for cand in cands:
            if cand in params and cand not in out:
                chosen = cand
                break
        if chosen is not None:
            out[chosen] = v

    # Pass 3: if user supplied real data and fill_defaults=True, ensure core x/y params exist so demo
    # defaults ('x', 'y') don't cause KeyError on foreign column names
    if fill_defaults and data_df is not None:
        defaults = infer_default_columns(data_df, fn.__name__)
        # x: required if fn has 'x' or mapped 'category' for bar/box etc.
        if "x" in params and "x" not in out and defaults.get("x") in data_df.columns:
            out["x"] = defaults["x"]
        # for functions with 'category' (pie, waffle) ensure category exists in df or set to column present
        if "category" in params and "category" not in out and defaults.get("category") in data_df.columns:
            out["category"] = defaults["category"]
        # for 'y' or 'value': only set y if 'y' param exists; do not override value for matrix recipes
        if "y" in params and "y" not in out and defaults.get("y") in data_df.columns:
            out["y"] = defaults["y"]
        if "value" in params and "value" not in out and data_df is not None:
            # For pie/waffle/treemap having explicit category+value or only value, provide sensible value;
            # Skip heatmap row/col/value unless user explicitly gave row/col (heatmap handles wide matrix natively).
            is_hm = ("row" in params and "col" in params)
            if not is_hm and defaults.get("value") in data_df.columns:
                # avoid passing 'value' if function uses 'y' as primary numeric and both exist (harmless for most, but skip if 'y' used for value)
                if "y" not in out or params.get("value").default is None and "category" in params:
                    out["value"] = defaults["value"]
        # group auto-fill ONLY when recipe needs group and a distinct categorical column exists and user gave group explicitly? Keep group optional unless explicitly supplied.
        # Exception: recipes whose demo defaults rely on group existing in df (e.g. multi_fit_scatter, line_base) already check 'group' in df.columns -> safe!

    # Final filter: drop kwargs not accepted by signature unless function has **params
    if not has_varkw:
        out = {k: v for k, v in out.items() if k in params}
    return out


def _resolve_out_paths(out, formats, fig) -> Dict[str, str]:
    """Save figure via common.save_figure and return {'pdf': path, 'png': path, ...} mapping."""
    if out is None:
        return {}
    formats = formats or ("pdf", "png")
    if isinstance(formats, str):
        formats = [f.strip() for f in formats.split(",") if f.strip()]
    res = C.save_figure(fig, str(out), dpi=300, formats=list(formats), close=False)
    # common.save_figure may return list of saved paths or dict or None; discover deterministically from out path
    out_p = Path(str(out))
    stem = out_p.with_suffix("") if out_p.suffix.lower() in (".png", ".pdf", ".tif", ".tiff", ".svg", ".jpg") else out_p
    mapping: Dict[str, str] = {}
    for fmt in formats:
        cand = stem.with_suffix("." + fmt.lower().lstrip("."))
        if cand.exists():
            mapping[fmt] = str(cand)
    if not mapping and isinstance(res, (list, tuple)):
        for r in res:
            rp = Path(str(r))
            if rp.exists():
                mapping[rp.suffix.lstrip(".")] = str(rp)
    return mapping


def plot_recipe(recipe: str, data=None, out=None, formats: Optional[Sequence[str]] = None, dpi: int = 300,
                palette=None, title=None, close: bool = True, return_fig: bool = True,
                fill_defaults: Optional[bool] = None, engine: str = "auto", font_size: Optional[float] = None,
                figsize: Optional[Tuple[float, float]] = None, **kwargs) -> Dict[str, Any]:
    """Plot any registered recipe with optional user data, saving vector PDF (editable text) + PNG.

    Parameters:
        recipe: recipe_id function name (e.g. 'volcano_plot', 'box_basic') or Chinese alias ('火山图').
        data: file path (csv/tsv/xlsx/json/parquet) or DataFrame/dict. None uses built-in demo data.
        out: output file path or path prefix without extension (e.g. '/dir/fig1' -> fig1.pdf & fig1.png).
        formats: output formats, default ('pdf', 'png'); PDF always uses pdf.fonttype=42 (editable text).
        palette: palette name (e.g. 'NPG', 'AAAS', 'Set2', 'cns_01', 'okabe_ito', 'Hiroshige', or list of hex codes).
        title: figure title (None keeps recipe default; pass '' for no title).
        kwargs: column mappings (x, y, group, category, value, label, ...) or recipe-specific parameters.
    Returns dict with recipe_id, saved file paths, palette used, and optional fig object.
    """
    fn = registry.get_recipe(recipe)
    rid = fn.__name__

    # Dual-engine R-first policy (default engine='auto'): use R/ggplot2 when available, fall back to Python on absence/failure
    if engine in ("auto", "r"):
        try:
            from . import dual_engine as DE
            env_info = DE.detect_r_environment()
            if env_info["r_available"]:
                fs_use = tuple(figsize) if figsize else (7.0, 5.2)
                # Pop internal-only kwargs (size etc handled by r_bridge or ignored)
                r_kwargs = {k: v for k, v in kwargs.items() if not k.startswith("_")}
                r_res = DE.render_recipe_r(rid, data=data, kwargs=r_kwargs, palette=palette, font_size=font_size, figsize=fs_use, dpi=dpi)
                if r_res.get("ok"):
                    # If title requested and non-empty, we can skip burning title or keep default; keep R native clean
                    files = DE.save_fig_files(r_res, out, formats=formats or ("pdf", "png"), dpi=dpi)
                    info = registry.recipe_info(rid)
                    return {
                        "recipe_id": rid, "figure": None, "files": files, "applied_kwargs": r_kwargs,
                        "family": info["family"], "palette": {"name": palette} if palette else None,
                        "engine_used": "R", "r_version": r_res.get("r_version"),
                        "r_script_used": r_res.get("r_script_used"),
                    }
                if engine == "r":
                    raise RuntimeError(f"R engine requested but failed for recipe {rid}: {r_res.get('error')}")
                # else engine='auto': transparently fall back to Python below
        except RuntimeError:
            raise
        except Exception:
            if engine == "r":
                raise
            # auto: continue to Python

    df = C.load_table(data).copy() if data is not None else None

    call_kw = dict(kwargs)
    if figsize is not None and 'figsize' not in call_kw:
        call_kw['figsize'] = tuple(figsize)
    pal_use = palette
    if isinstance(palette, str):
        try:
            pal_use = P.normalize_palette_name(palette)
        except Exception:
            pal_use = palette
    if pal_use is not None:
        call_kw["palette"] = pal_use
    if title is not None:
        call_kw["title"] = title

    if fill_defaults is None:
        fill_defaults = data is not None
    adapted = adapt_kwargs_for_func(fn, call_kw, data_df=df, fill_defaults=fill_defaults)

    # Set dpi context via params if accepted or rcParams default
    old_dpi = plt.rcParams.get("figure.dpi", 100)
    plt.rcParams["savefig.dpi"] = dpi
    try:
        if data is not None:
            fig = fn(data=df if df is not None else data, **adapted)
        else:
            fig = fn(**adapted)
        if fig is None and plt.get_fignums():
            fig = plt.gcf()
    finally:
        plt.rcParams["figure.dpi"] = old_dpi

    if dpi != 300 and fig is not None:
        # ensure savefig uses requested dpi
        pass

    paths: Dict[str, str] = {}
    if out is not None and fig is not None:
        # temporarily set savefig dpi to requested dpi via savefig.dpi rcParam
        plt.rcParams["savefig.dpi"] = dpi
        try:
            paths = _resolve_out_paths(out, formats or ("pdf", "png"), fig)
        finally:
            pass

    info = registry.recipe_info(rid)
    if close and fig is not None:
        plt.close(fig)
        fig_out = None
    else:
        fig_out = fig

    pal_info = None
    pal_name = palette if isinstance(palette, str) else None
    if pal_name:
        try:
            pal_cols = C.get_qualitative_colors(6, pal_name)
            pal_info = {"name": pal_name, "preview_colors": pal_cols}
        except Exception:
            pal_info = {"name": pal_name, "type": "custom/continuous"}

    return {
        "recipe_id": rid,
        "engine_used": "Python",
        "figure": fig_out,
        "files": paths,
        "applied_kwargs": adapted,
        "family": info["family"],
        "palette": pal_info,
    }


def plot_book_figure(key: Any, data=None, out=None, formats: Optional[Sequence[str]] = None, dpi: int = 300,
                     palette=None, title=None, with_title: bool = False, close: bool = True, engine: str = "auto",
                     font_size: Optional[float] = None, figsize: Optional[Tuple[float, float]] = None, **kwargs) -> Dict[str, Any]:
    """Plot one of the 208 numbered book figures by figure number ('9.12' or '图9.12'), caption or keyword.

    By default no extra book-caption title is burned into the figure (matching journal/book figure style);
    set with_title=True or pass title='...' to render a title on the canvas.
    """
    rec = book_map.get_figure(key)
    rid = rec["recipe_id"]
    pkw = dict(rec.get("preset_kwargs") or {})
    # user kwargs override preset kwargs
    pkw.update(kwargs)
    use_title = title
    if use_title is None and with_title:
        use_title = f"{rec['label']} {rec['caption']}"

    if engine in ("auto", "r"):
        try:
            from . import dual_engine as DE
            env_info = DE.detect_r_environment()
            if env_info["r_available"]:
                r_figsize = figsize
                if r_figsize is None:
                    preset_fs = pkw.pop("figsize", None)
                    if isinstance(preset_fs, (list, tuple)) and len(preset_fs) == 2:
                        r_figsize = (float(preset_fs[0]), float(preset_fs[1]))
                    else:
                        r_figsize = (8.0, 6.2)
                r_res = DE.render_book_figure_r(rec["fig_id"], data=data, palette=palette, font_size=font_size, figsize=r_figsize, dpi=dpi)
                if r_res.get("ok"):
                    files = DE.save_fig_files(r_res, out, formats=formats or ("pdf", "png"), dpi=dpi)
                    res = {
                        "recipe_id": rid, "engine_used": "R", "r_version": r_res.get("r_version"),
                        "figure": None, "files": files, "applied_kwargs": pkw,
                        "palette": {"name": palette} if palette else None,
                        "r_script_used": r_res.get("r_script_used") or "",
                    }
                    res["book_figure"] = {
                        "fig_id": rec["fig_id"], "label": rec["label"], "caption": rec["caption"],
                        "chapter": rec["chapter"], "section": rec["section"],
                        "section_title": rec["section_title"], "book_page": rec["book_page"],
                        "pdf_page": rec["pdf_page"], "packages": rec["packages"], "geoms": rec["geoms"],
                        "note": rec.get("note", ""),
                    }
                    return res
                if engine == "r":
                    raise RuntimeError(f"R engine failed for textbook figure {key}: {r_res.get('error')}")
        except RuntimeError:
            raise
        except Exception:
            if engine == "r":
                raise
    # Python engine: prefer bespoke per-figure faithful reproduction (book_overrides_py) over generic recipe
    if engine in ("python", "auto"):
        try:
            from . import book_overrides_py as BOP
            _call_kw = {k: v for k, v in pkw.items() if k not in ("figsize", "palette", "data")}
            ov_fig = BOP.draw_book_figure_py_override(rec["fig_id"], data=data, palette=palette, font_size=font_size, figsize=figsize, **_call_kw)
            if ov_fig is not None:
                if use_title:
                    try:
                        ov_fig.suptitle(use_title, fontsize=(font_size or 12) + 2)
                    except Exception:
                        pass
                paths: Dict[str, str] = {}
                if out is not None:
                    plt.rcParams["savefig.dpi"] = dpi
                    paths = _resolve_out_paths(out, formats or ("pdf", "png"), ov_fig)
                fig_out = None
                if close:
                    plt.close(ov_fig)
                else:
                    fig_out = ov_fig
                return {
                    "recipe_id": rid,
                    "engine_used": "Python",
                    "figure": fig_out,
                    "files": paths,
                    "applied_kwargs": pkw,
                    "family": "book_override",
                    "palette": {"name": palette} if palette else None,
                    "bespoke_override": True,
                }
        except Exception:
            if engine == "python":
                raise

    res = plot_recipe(rid, data=data, out=out, formats=formats, dpi=dpi, palette=palette, title=use_title, close=close, engine="python", font_size=font_size, figsize=figsize, **pkw)
    res["engine_used"] = "Python"
    res["book_figure"] = {
        "fig_id": rec["fig_id"],
        "label": rec["label"],
        "caption": rec["caption"],
        "chapter": rec["chapter"],
        "section": rec["section"],
        "section_title": rec["section_title"],
        "book_page": rec["book_page"],
        "pdf_page": rec["pdf_page"],
        "packages": rec["packages"],
        "geoms": rec["geoms"],
        "note": rec.get("note", ""),
    }
    return res


def draw_all_book_figures(out_dir, chapters: Optional[Sequence[int]] = None, formats: Sequence[str] = ("pdf", "png"),
                          dpi: int = 200, palette=None, stop_on_error: bool = False, verbose: bool = True) -> Dict[str, Any]:
    """Render all (or selected chapters of) 208 book figures with demo data. Returns manifest and failures list."""
    figs = book_map.load_book_figures()
    out_root = Path(out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    selected = [k for k in sorted(figs.keys(), key=lambda x: (int(x.split(".")[0]), int(x.split(".")[1])))
                if chapters is None or figs[k]["chapter"] in set(chapters)]
    manifest = {}
    failures = []
    for idx, fid in enumerate(selected, 1):
        rec = figs[fid]
        out_stem = out_root / f"Fig{fid.replace('.', '_')}_{rec['recipe_id']}"
        try:
            r = plot_book_figure(fid, out=str(out_stem), formats=formats, dpi=dpi, palette=palette, close=True)
            manifest[fid] = {"recipe_id": r["recipe_id"], "files": r["files"], "caption": rec["caption"], "status": "ok"}
        except Exception as e:
            failures.append({"fig_id": fid, "recipe_id": rec["recipe_id"], "error": f"{type(e).__name__}: {e}"})
            manifest[fid] = {"recipe_id": rec["recipe_id"], "status": "error", "error": f"{type(e).__name__}: {e}"}
            if stop_on_error:
                raise
        if verbose and (idx % 20 == 0 or idx == len(selected)):
            print(f"[sci-plot] rendered {idx}/{len(selected)} figures (failures so far: {len(failures)})", flush=True)
    return {"out_dir": str(out_root), "n_ok": len(selected) - len(failures), "n_total": len(selected),
            "failures": failures, "manifest": manifest}
