#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Optional MCP (Model Context Protocol) stdio server for sci-plot.

Inspired by Paper2Agent's idea of turning domain resources into callable agent tools.
Requires the Python package `mcp` (pip install mcp). If not installed, exits gracefully with guidance.

Example MCP client config (Claude Desktop / Cursor / MCP-compatible agents):
{
  "mcpServers": {
    "sci-plot": {
      "command": "python",
      "args": ["<path-to-sci-plot>/scripts/sci_plot_mcp.py"]
    }
  }
}
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    from mcp.server.fastmcp import FastMCP  # type: ignore
except Exception as exc:
    sys.stderr.write(
        "sci-plot MCP server requires the 'mcp' package (pip install mcp).\n"
        f"Import error: {exc}\n"
        "Tip: All sci-plot functionality is also directly available via Python API (sci_plot package) "
        "or CLI (scripts/sci_plot_cli.py) without installing mcp.\n"
    )
    sys.exit(1)

from sci_plot import plotter, profiler, palettes as P, book_map, registry, r_bridge  # noqa: E402

mcp = FastMCP("sci-plot")


@mcp.tool()
def plot_book_figure(fig_key: str, out_dir: str = "./sci_plot_mcp_out", palette: str = None,
                     data_path: str = None, with_title: bool = False) -> dict:
    """Plot one of the 208 textbook figures by figure number ('9.12' or '图9.12') or exact caption/keyword.

    Returns saved file paths (vector PDF with editable text + PNG 300dpi) and textbook metadata.
    """
    out_dir_p = Path(out_dir).expanduser().resolve()
    out_dir_p.mkdir(parents=True, exist_ok=True)
    rec = book_map.get_figure(fig_key)
    stem = out_dir_p / f"Fig{rec['fig_id'].replace('.', '_')}_{rec['recipe_id']}"
    r = plotter.plot_book_figure(fig_key, data=data_path, out=str(stem), formats=("pdf", "png"),
                                 dpi=300, palette=palette, with_title=with_title, close=True)
    return {"recipe_id": r["recipe_id"], "files": r["files"], "book_info": r.get("book_figure")}


@mcp.tool()
def plot_recipe(recipe: str, data_path: str = None, x: str = None, y: str = None, group: str = None,
                palette: str = None, out_dir: str = "./sci_plot_mcp_out") -> dict:
    """Plot a specific chart recipe (e.g. 'volcano_plot', 'box_basic', 'violin_basic') with optional user data."""
    out_dir_p = Path(out_dir).expanduser().resolve()
    out_dir_p.mkdir(parents=True, exist_ok=True)
    kw = {k: v for k, v in {"x": x, "y": y, "group": group}.items() if v}
    stem = out_dir_p / registry.resolve_recipe_id(recipe)
    r = plotter.plot_recipe(recipe, data=data_path, out=str(stem), formats=("pdf", "png"), dpi=300,
                            palette=palette, close=True, **kw)
    return {"recipe_id": r["recipe_id"], "files": r["files"]}


@mcp.tool()
def suggest_and_plot(data_path: str, out_dir: str = "./sci_plot_mcp_suggest", top_k: int = 6,
                     palette: str = None, colorblind_safe: bool = False, prefer: str = None) -> dict:
    """Profile user data (CSV/TSV/Excel/JSON), recommend suitable chart types + palettes with reasons, and render them."""
    rep = profiler.suggest_and_plot(data_path, out_dir, top_k=top_k, palette=palette,
                                    colorblind_safe=colorblind_safe, prefer=prefer)
    return {
        "n_rendered": rep["n_rendered"],
        "rendered_plots": [
            {
                "title_zh": p["title_zh"], "recipe_id": p["recipe_id"], "reason": p["reason"],
                "column_mapping": p["column_mapping"], "palette": p["palette"], "files": p["files"],
            } for p in rep["rendered_plots"]
        ],
        "report_markdown": rep["report_markdown"],
    }


@mcp.tool()
def recommend_color_palette(n_groups: int = 4, data_type: str = "categorical",
                            colorblind_safe: bool = False, style: str = None) -> dict:
    """Recommend color combinations (hex codes + rationale + CNS journal card info) for n_groups groups."""
    return {"recommendations": P.recommend_palettes(n_groups=n_groups, data_type=data_type,
                                                     colorblind_safe=colorblind_safe, style=style, top_k=5)}


@mcp.tool()
def draw_palette_card(palette_name: str, n: int = 6, out_dir: str = "./sci_plot_mcp_palettes") -> dict:
    """Draw a detailed palette swatch card with hex labels, colorblind simulation and quality metrics."""
    out_dir_p = Path(out_dir).expanduser().resolve()
    out_dir_p.mkdir(parents=True, exist_ok=True)
    from sci_plot import common as C
    fig = P.draw_palette_card(palette_name, n=n)
    stem = out_dir_p / f"card_{palette_name}"
    paths = C.save_figure(fig, str(stem), dpi=300, formats=("pdf", "png"), close=True)
    return {"files": paths}


if __name__ == "__main__":
    mcp.run()
