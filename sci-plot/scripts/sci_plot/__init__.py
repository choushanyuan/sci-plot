# -*- coding: utf-8 -*-
"""sci-plot: Academic & scientific plotting engine, data-driven recommender and journal color palette library.

Covers all 208 numbered figures from the ggplot2 academic plotting textbook (chapters 3-10),
170 reusable Python plotting recipes, automatic data profiling + plot suggestion + rendering,
and 36 CNS literature color cards + official R palette families (ggsci, RColorBrewer, scico, MetBrewer, wesanderson).
"""
from __future__ import annotations

__version__ = "2.0.0"

from .common import apply_style, load_table  # noqa: F401
from .registry import get_recipe, recipe_info, all_recipe_info, list_recipes, keyword_route, resolve_recipe_id  # noqa: F401
from .book_map import get_figure, search_figures, list_chapters, load_book_figures, coverage_summary  # noqa: F401
from .plotter import plot_recipe, plot_book_figure, draw_all_book_figures  # noqa: F401
from .profiler import profile_data, suggest_plots, suggest_and_plot  # noqa: F401
from . import palettes  # noqa: F401
from .dual_engine import detect_r_environment, render_book_figure_r, render_recipe_r  # noqa: F401


from pathlib import Path


def launch_studio(port: int = 8765, open_browser: bool = True, background: bool = False):
    """Launch the interactive sci-plot Studio (data->all candidate plots, live palette/font/size switch, multi-panel composer).
    By default opens a local browser window; if background=True returns a Popen handle."""
    import subprocess, sys, time
    start_py = Path(__file__).resolve().parents[2] / "start_studio.py"
    cmd = [sys.executable, str(start_py), "--port", str(port)]
    if not open_browser:
        cmd.append("--no-browser")
    if background:
        return subprocess.Popen(cmd)
    subprocess.run(cmd)


__all__ = [
    "__version__",
    "apply_style", "load_table",
    "get_recipe", "recipe_info", "all_recipe_info", "list_recipes", "keyword_route", "resolve_recipe_id",
    "get_figure", "search_figures", "list_chapters", "load_book_figures", "coverage_summary",
    "plot_recipe", "plot_book_figure", "draw_all_book_figures",
    "profile_data", "suggest_plots", "suggest_and_plot",
    "palettes", "detect_r_environment", "render_book_figure_r", "render_recipe_r", "launch_studio",
]
