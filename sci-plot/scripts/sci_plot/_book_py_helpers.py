# -*- coding: utf-8 -*-
"""Shared helpers for bespoke textbook Python figure reproductions (pure numpy/scipy/matplotlib)."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Polygon, Circle, PathPatch, Ellipse
from matplotlib.path import Path as MplPath
import matplotlib.colors as mcolors
import matplotlib.transforms as mtransforms

DATA_DIR = Path(__file__).resolve().parents[2] / "assets" / "book_data"

CASSETT1 = ["#b1615c", "#d88782", "#e3aba7", "#edd7d9", "#c9c9dd", "#9d9dc7", "#8282aa", "#5a5a83"]
PAIRED3 = ["#A6CEE3", "#B89B74", "#ED8F47"]

matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False


def load_ds(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / f"{name}.csv")


def resolve_palette(palette=None, n: int = 6, default: Optional[Sequence[str]] = None) -> List[str]:
    """Return default colors when palette is None; otherwise map selected palette name/hex list."""
    if palette is None:
        if default is not None:
            return [str(c) for c in default][:max(n, len(default))]
        default = ["#3C5488", "#E64B35", "#00A087", "#4DBBD5", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        return [str(c) for c in default][:max(n, len(default))]
    if isinstance(palette, (list, tuple)) and len(palette) > 0:
        return [str(c) for c in palette][:max(n, len(palette))]
    try:
        from . import palettes as P
        cols = P.get_colors(max(n, 6), palette=palette)
        if cols:
            cols = [str(c) for c in cols if str(c).startswith("#")]
            if cols:
                return cols[:max(n, len(cols))] if n > len(cols) else cols[:max(n, 1)]
    except Exception:
        pass
    try:
        from . import common as C
        cols = C.get_qualitative_colors(max(n, 6), str(palette))
        if cols:
            cols = [str(c) for c in cols]
            return [cols[i % len(cols)] for i in range(max(n, 1))]
    except Exception:
        pass
    if default is not None:
        return [str(c) for c in default]
    return ["#3C5488", "#E64B35", "#00A087", "#4DBBD5"][:max(n, 1)]


def theme_classic(ax, grid: bool = False):
    ax.set_facecolor("white")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("black")
        ax.spines[s].set_linewidth(0.9)
    ax.tick_params(colors="black", labelsize=9, length=3.5, direction="out")
    if grid:
        ax.grid(True, color="#EBEBEB", lw=0.8)
        ax.set_axisbelow(True)


def theme_test(ax, grid: bool = False, border_lw: float = 0.9):
    ax.set_facecolor("white")
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(True)
        ax.spines[s].set_color("black")
        ax.spines[s].set_linewidth(border_lw)
    ax.tick_params(colors="black", labelsize=9, length=3.5, direction="out")
    if grid:
        ax.grid(True, color="#EBEBEB", lw=0.8)
        ax.set_axisbelow(True)


def theme_grey(ax):
    ax.set_facecolor("#EBEBEB")
    ax.grid(True, which="major", color="white", linewidth=0.9)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(colors="#333333", labelsize=9, length=2.5, direction="out")


def bracket(ax, x1, x2, y, text: str, h: float = 0.5, fontsize: float = 10, color: str = "black", lw: float = 0.9, va_text: str = "center"):
    ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color=color, lw=lw, clip_on=False)
    if text:
        ax.text((x1 + x2) / 2.0, y + fontsize * 0.085, text, ha="center", va="center", fontsize=fontsize, color=color)


def save_boxplot(ax, groups_vals: Sequence[np.ndarray], positions: Sequence[float], colors: Sequence[str],
                 widths: float = 0.6, showcaps: bool = True, showfliers: bool = True, staple: bool = False):
    bp = ax.boxplot(
        groups_vals, positions=positions, widths=widths, patch_artist=True,
        showcaps=showcaps, showfliers=showfliers, manage_ticks=False,
        boxprops=dict(edgecolor="black", linewidth=0.9),
        medianprops=dict(color="black", linewidth=1.3),
        whiskerprops=dict(color="black", linewidth=0.8),
        capprops=dict(color="black", linewidth=0.8),
        flierprops=dict(marker="o", markersize=3, markerfacecolor="black", markeredgecolor="black", alpha=0.8),
    )
    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
    if staple:
        for cap in bp["caps"]:
            x, _ = cap.get_xy()
            cap.set_xdata([x - widths * 0.2, x + widths * 0.2])
    if positions:
        pmin, pmax = min(positions), max(positions)
        span = max(pmax - pmin + widths * 2, 1.0)
        ax.set_xlim(pmin - span * 0.28, pmax + span * 0.28)
    all_v = np.concatenate([np.asarray(v, dtype=float) for v in groups_vals if len(v) > 0]) if groups_vals else np.array([0.0, 1.0])
    if len(all_v):
        lo, hi = float(np.nanmin(all_v)), float(np.nanmax(all_v))
        pad = max((hi - lo) * 0.12, 0.05)
        ax.set_ylim(lo - pad, hi + pad)
    return bp


def clm_box(ax, positions, means, ses, colors, widths=0.5, capsize=3, err_lw=1.0):
    bars = ax.bar(positions, means, width=widths, color=colors, edgecolor="none", zorder=2)
    ax.errorbar(positions, means, yerr=ses, fmt="none", ecolor="black", elinewidth=err_lw, capsize=capsize, capthick=err_lw, zorder=4)
    return bars


def linear_gradient_patch(ax, xmin, xmax, ymin, ymax, colors: Sequence[str], vertical: bool = False, alpha: float = 1.0, zorder: int = 0):
    """Draw a smooth multi-stop linear gradient inside a data-coordinate rectangle."""
    n = 256
    cmap = mcolors.LinearSegmentedColormap.from_list("grad_bg", list(colors))
    if vertical:
        arr = np.linspace(0, 1, n).reshape(-1, 1)
        rgba = cmap(arr)
        rgba[:, :, 3] = rgba[:, :, 3] * alpha
        ax.imshow(rgba, extent=[xmin, xmax, ymin, ymax], origin="lower", aspect="auto", zorder=zorder, interpolation="bicubic")
    else:
        arr = np.linspace(0, 1, n).reshape(1, -1)
        rgba = cmap(arr)
        rgba[:, :, 3] = rgba[:, :, 3] * alpha
        ax.imshow(rgba, extent=[xmin, xmax, ymin, ymax], origin="lower", aspect="auto", zorder=zorder, interpolation="bicubic")


def ellipse_points(cx, cy, w, h, angle_deg=0.0, n=200):
    t = np.linspace(0, 2 * np.pi, n)
    x = (w / 2.0) * np.cos(t)
    y = (h / 2.0) * np.sin(t)
    a = math.radians(angle_deg)
    xr = cx + x * math.cos(a) - y * math.sin(a)
    yr = cy + x * math.sin(a) + y * math.cos(a)
    return xr, yr


def curved_text(ax, x, y, s: str, fontsize: float = 8, color: str = "black", rot_offset: float = 0.0):
    """Draw text labels following a polyline arc (mimics geomtextpath)."""
    # Simplify: rotate whole string along average tangent of arc at midpoint, position at midpoint
    n = len(x)
    mid = n // 2
    dx = x[min(n - 1, mid + 8)] - x[max(0, mid - 8)]
    dy = y[min(n - 1, mid + 8)] - y[max(0, mid - 8)]
    ang = math.degrees(math.atan2(dy, dx))
    if ang > 90:
        ang -= 180
    elif ang < -90:
        ang += 180
    ax.text(x[mid], y[mid], s, fontsize=fontsize, color=color, ha="center", va="center",
            rotation=ang + rot_offset, rotation_mode="anchor",
            bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none", alpha=0.0))


# ---------------------------------------------------------------------------
# Pure numpy/scipy survival & Cox helpers
# ---------------------------------------------------------------------------
def kaplan_meier(times: np.ndarray, events: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return t_unique (starting at 0), survival S, Greenwood SE, n_at_risk at unique event/censor times."""
    times = np.asarray(times, dtype=float)
    events = np.asarray(events, dtype=int)
    t_grid = np.unique(times)
    S = 1.0
    se_var = 0.0
    ts, ss, ses, nrisks = [0.0], [1.0], [0.0], [int(len(times))]
    for t in t_grid:
        n_risk = int(np.sum(times >= t))
        d = int(np.sum((times == t) & (events == 1)))
        c = int(np.sum((times == t) & (events == 0)))
        if n_risk <= 0:
            continue
        if d > 0:
            S *= (1.0 - d / n_risk)
            if n_risk > d:
                se_var += d / (n_risk * (n_risk - d))
            ts.append(float(t))
            ss.append(float(S))
            ses.append(float(math.sqrt(se_var) * S))
            nrisks.append(n_risk)
    return np.array(ts), np.array(ss), np.array(ses), np.array(nrisks)


def cox_univariate(time: np.ndarray, event: np.ndarray, x: np.ndarray) -> Tuple[float, float, float]:
    """Fit univariate Cox PH model via Newton-Raphson; return HR, lower95, upper95, p."""
    from scipy.stats import norm
    t = np.asarray(time, dtype=float)
    e = np.asarray(event, dtype=int)
    z = np.asarray(x, dtype=float)
    mask = ~(np.isnan(t) | np.isnan(e) | np.isnan(z))
    t, e, z = t[mask], e[mask], z[mask]
    beta = 0.0
    order = np.argsort(-t)  # descending time for risk set cumsum

    for _ in range(30):
        bz = np.exp(np.clip(beta * z, -30, 30))
        # Sort descending for risk sets
        ts, bs, zs, es = t[order], bz[order], z[order], e[order]
        cum_b = np.cumsum(bs)
        cum_bz = np.cumsum(bs * zs)
        cum_bzz = np.cumsum(bs * zs * zs)
        # Map back to ascending index positions: for each sorted position i, risk set is j <= i with same time
        loglik = 0.0
        grad = 0.0
        hess = 0.0
        # Efficient: group by unique event times
        for ut in np.unique(t[e == 1]):
            mask_r = t >= ut
            mask_e = (t == ut) & (e == 1)
            d = int(np.sum(mask_e))
            if d == 0:
                continue
            w = np.exp(np.clip(beta * z[mask_r], -30, 30))
            s0 = np.sum(w)
            s1 = np.sum(w * z[mask_r])
            s2 = np.sum(w * z[mask_r] ** 2)
            loglik += np.sum(beta * z[mask_e]) - d * math.log(max(s0, 1e-300))
            grad += np.sum(z[mask_e]) - d * (s1 / s0)
            hess -= d * (s2 / s0 - (s1 / s0) ** 2)
        step = -grad / hess if abs(hess) > 1e-10 else 0.0
        beta += step
        if abs(step) < 1e-8:
            break
    se = math.sqrt(1.0 / max(-hess, 1e-10))
    zstat = beta / se
    p = 2.0 * norm.sf(abs(zstat))
    return math.exp(beta), math.exp(beta - 1.96 * se), math.exp(beta + 1.96 * se), p


def nested_axis_brackets(ax, group_spans: Sequence[Tuple[float, float, str]], y_line: float, height: float = 0.035,
                         color: str = "black", fontsize: float = 9, fontweight: str = "bold",
                         bracket_style: str = "bracket", label_y_offset: float = -0.06):
    """Draw x-axis nested group brackets/lines in blended data-x / axes-fraction-y coordinates."""
    trans = mtransforms.blended_transform_factory(ax.transData, ax.transAxes)
    for x0, x1, lab in group_spans:
        if bracket_style == "line":
            ax.plot([x0, x1], [y_line, y_line], color=color, lw=1.1, transform=trans, clip_on=False)
        else:
            ax.plot([x0, x0, x1, x1], [y_line + height * 0.6, y_line, y_line, y_line + height * 0.6],
                    color=color, lw=1.0, transform=trans, clip_on=False)
        ax.text((x0 + x1) / 2.0, y_line + label_y_offset, lab, ha="center", va="top",
                fontsize=fontsize, color=color, fontweight=fontweight, transform=trans)


def vertical_colorbar(fig, ax_pos, cmap, vmin, vmax, title: str = "", ticks: Optional[Sequence[float]] = None, label_size: int = 9):
    """Draw a vertical colorbar at [left, bottom, width, height] in figure fraction coordinates."""
    cax = fig.add_axes(ax_pos)
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=mcolors.Normalize(vmin=vmin, vmax=vmax), orientation="vertical")
    if ticks is not None:
        cb.set_ticks(list(ticks))
    cax.yaxis.tick_left() if False else None
    cax.tick_params(labelsize=label_size - 1, length=2)
    if title:
        cax.set_title(title, fontsize=label_size, pad=8, rotation=0)
        # Also set vertical title on left like original book guides(fill = guide_colorbar(title.position='left'))
    return cb


def repel_labels(ax, xs, ys, texts, colors=None, fontsize: float = 7.5, n_iter: int = 60, max_push_pts: float = 28.0, line_color: str = "#888888"):
    """Simple display-space label repulsion to avoid overlapping text labels, with optional leader lines."""
    xs = np.asarray(xs, dtype=float)
    ys = np.asarray(ys, dtype=float)
    n = len(xs)
    if n == 0:
        return
    if colors is None:
        colors = ["#333333"] * n
    elif isinstance(colors, str):
        colors = [colors] * n
    # Convert points to display pixels
    fig = ax.figure
    fig.canvas.draw()
    disp = ax.transData.transform(np.column_stack([xs, ys]))
    pos = disp.copy()
    # Initial deterministic spread based on quadrant
    offsets = np.tile(np.array([[8.0, 8.0], [-8.0, 8.0], [8.0, -8.0], [-8.0, -8.0]]), (n // 4 + 1, 1))[:n]
    pos = pos + offsets
    # Approximate half-width/height of each label in pixels
    hw = np.array([max(8.0, len(str(t)) * fontsize * 0.34) for t in texts])
    hh = np.full(n, fontsize * 0.68)
    for _ in range(n_iter):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                dx = pos[i, 0] - pos[j, 0]
                dy = pos[i, 1] - pos[j, 1]
                ox = (hw[i] + hw[j]) - abs(dx)
                oy = (hh[i] + hh[j]) - abs(dy)
                if ox > 0 and oy > 0:
                    moved = True
                    if ox < oy:
                        push = (ox * 0.52) * (1 if dx >= 0 else -1)
                        pos[i, 0] += push
                        pos[j, 0] -= push
                    else:
                        push = (oy * 0.52) * (1 if dy >= 0 else -1)
                        pos[i, 1] += push
                        pos[j, 1] -= push
        # Soft spring pulling labels back toward their points
        delta = disp - pos
        dist = np.hypot(delta[:, 0], delta[:, 1])
        for i in range(n):
            if dist[i] > max_push_pts:
                scale = (dist[i] - max_push_pts) / dist[i]
                pos[i] -= delta[i] * min(scale * 0.4, 1.0)
        if not moved:
            break
    # Draw leader lines where displaced noticeably and labels
    inv = ax.transData.inverted()
    for i in range(n):
        lp = inv.transform(pos[i])
        px, py = xs[i], ys[i]
        if np.hypot(pos[i, 0] - disp[i, 0], pos[i, 1] - disp[i, 1]) > 7.0:
            ax.plot([px, lp[0]], [py, lp[1]], color=line_color, lw=0.45, alpha=0.7, zorder=5, clip_on=True)
        ha = "left" if pos[i, 0] >= disp[i, 0] else "right"
        dx_pt = 1.5 if ha == "left" else -1.5
        ax.annotate(str(texts[i]), xy=(px, py), xytext=(lp[0] + dx_pt * 0.6, lp[1]),
                    fontsize=fontsize, color=colors[i], ha=ha, va="center", zorder=6,
                    arrowprops=dict(arrowstyle="-", color=line_color, lw=0.0))


def alluvium_band(ax, x0, x1, top0, bot0, top1, bot1, color, alpha: float = 0.75, edge_color="none", lw: float = 0.3, zorder: int = 1):
    """Draw a smooth S-curved alluvial ribbon between two strata intervals."""
    t = np.linspace(0, 1, 40)
    s = 3 * t ** 2 - 2 * t ** 3
    xx = x0 + (x1 - x0) * t
    top = top0 * (1 - s) + top1 * s
    bot = bot0 * (1 - s) + bot1 * s
    ax.fill_between(xx, bot, top, facecolor=color, alpha=alpha, edgecolor="none", zorder=zorder)
    if edge_color != "none":
        ax.plot(xx, top, color=edge_color, lw=lw, alpha=min(1.0, alpha + 0.2), zorder=zorder + 0.1)
        ax.plot(xx, bot, color=edge_color, lw=lw, alpha=min(1.0, alpha + 0.2), zorder=zorder + 0.1)
