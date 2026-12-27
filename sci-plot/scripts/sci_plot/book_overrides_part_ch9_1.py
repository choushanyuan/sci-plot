# -*- coding: utf-8 -*-
"""Bespoke Python reproductions for textbook Figures 9.1 - 9.25 (25 figures).
Aligned with scripts/r_scripts/fig_X_Y.R and original book figures.
"""
from __future__ import annotations

import math
from typing import Dict, Sequence

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.transforms as mtransforms
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch, PathPatch, Wedge
from matplotlib.path import Path
from scipy.interpolate import CubicSpline
from scipy.stats import gaussian_kde

from ._book_py_helpers import (
    CASSETT1, load_ds, resolve_palette, theme_classic, theme_test, theme_grey,
    bracket, save_boxplot, clm_box, linear_gradient_patch, ellipse_points,
    repel_labels, alluvium_band,
)


def _heart_marker():
    """Vector heart path for markers (like ggstar starshape=16)."""
    t = np.linspace(0, 2 * np.pi, 100)
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    x = x / 17.0
    y = (y + 2.5) / 17.0
    verts = np.column_stack([x, y])
    codes = [Path.MOVETO] + [Path.LINETO] * (len(verts) - 2) + [Path.CLOSEPOLY]
    return Path(verts, codes)


def _loess_line(x, y, span: float = 0.5, n_eval: int = 120):
    """Simple local linear (loess) smoother in numpy."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    xs = np.linspace(np.min(x), np.max(x), n_eval)
    k = max(5, int(len(x) * span))
    out = []
    for xv in xs:
        d = np.abs(x - xv)
        h = np.partition(d, min(k - 1, len(d) - 1))[min(k - 1, len(d) - 1)] + 1e-12
        w = np.clip(1 - (d / h) ** 3, 0, 1) ** 3
        X = np.column_stack([np.ones_like(x), x - xv])
        W = np.diag(w)
        try:
            beta = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)[0]
            out.append(beta[0])
        except Exception:
            out.append(np.average(y, weights=w + 1e-9))
    return xs, np.array(out)


# ---------------------------------------------------------------------------
# 9.1 - 9.10
# ---------------------------------------------------------------------------
def py_9_1(data=None, palette=None, **kw):
    df = load_ds("gapminder")
    sub = df[df["year"] == 1997].dropna(subset=["gdpPercap", "lifeExp", "pop"]).copy()
    conts = ["Africa", "Americas", "Asia", "Europe", "Oceania"]
    cols = resolve_palette(palette, 5, ["#E41A1C", "#1E90FF", "#FF8C00", "#4DAF4A", "#984EA3"])
    fig, ax = plt.subplots(figsize=(8.0, 6.4))
    # Watermark 1997
    ax.text(0.60, 0.48, "1997", transform=ax.transAxes, fontsize=105, color="#777777", alpha=0.09,
            ha="center", va="center", fontweight="bold", zorder=0)
    for i, c in enumerate(conts):
        s = sub[sub["continent"] == c]
        sizes = (np.sqrt(s["pop"].values) / math.sqrt(1.2e9)) * 680 + 12
        ax.scatter(s["gdpPercap"], s["lifeExp"], s=sizes, facecolor=cols[i], edgecolor="black",
                   linewidth=0.5, alpha=0.92, label=c, zorder=3)
    xs, ys = _loess_line(np.log10(sub["gdpPercap"].values), sub["lifeExp"].values, span=0.65)
    ax.plot(10 ** xs, ys, color="#2B5C8F", lw=1.8, zorder=4)
    ax.set_xscale("log")
    ax.set_xlim(240, 52000)
    ax.set_ylim(30, 90)
    ax.set_yticks(range(30, 91, 10))
    ax.set_xticks([300, 1000, 3000, 10000, 30000])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("gdpPercap", fontsize=11)
    ax.set_ylabel("lifeExp", fontsize=11)
    theme_classic(ax)
    ax.text(0.02, 0.96, r"$\mathit{R} = 0.86,\; p < 2.2\times 10^{-16}$", transform=ax.transAxes,
            fontsize=11, va="top", ha="left")
    # Legend circles uniform size
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=cols[i], markeredgecolor="black",
                          markeredgewidth=0.6, markersize=8, label=c) for i, c in enumerate(conts)]
    ax.legend(handles=handles, title="continent", loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False, fontsize=9.5)
    fig.subplots_adjust(left=0.10, right=0.83, top=0.96, bottom=0.11)
    return fig


def _pack_circles_sim(radii: np.ndarray, seed: int = 42) -> np.ndarray:
    """Deterministic vectorized relaxation circle packing; returns (n, 3) x, y, r."""
    rng = np.random.default_rng(seed)
    n = len(radii)
    r = np.asarray(radii, dtype=float)
    r = r / np.max(r)  # normalize max radius to 1
    # Spiral initial placement ordered by size
    t = np.arange(n) * 2.39996
    rad0 = 1.5 * np.sqrt(np.arange(n))
    pos = np.column_stack([rad0 * np.cos(t), rad0 * np.sin(t)])
    for it in range(700):
        delta = pos[:, None, :] - pos[None, :, :]
        dist = np.hypot(delta[:, :, 0], delta[:, :, 1]) + 1e-9
        overlap = (r[:, None] + r[None, :] + 0.012) - dist
        np.fill_diagonal(overlap, 0.0)
        ov = np.maximum(overlap, 0.0)
        # Push apart proportional to overlap
        unit = delta / dist[:, :, None]
        push = (unit * ov[:, :, None]).sum(axis=1)
        pos += push * 0.55
        # Weak centripetal pull to keep packing compact
        pos *= (1.0 - 0.018 * (1.0 - 0.5 * (it / 700.0)))
    # Center around bounding box center
    pos -= pos.mean(axis=0)
    return np.column_stack([pos[:, 0], pos[:, 1], r])


def py_9_2(data=None, palette=None, **kw):
    df = load_ds("gapminder") if data is None else data
    sub = df[df["year"] == 2007].sort_values("pop", ascending=False).head(110).copy()
    pops = sub["pop"].values.astype(float)
    radii = np.sqrt(pops)
    packed = _pack_circles_sim(radii, seed=7)
    # Scale back to actual radius units for text scaling
    scale_back = np.max(np.sqrt(pops)) / np.max(radii)
    # Use relative radii normalized so largest circle radius ~ 3.5
    r_rel = packed[:, 2] * 3.2
    xy = packed[:, :2] * 3.2
    # Re-run simple relaxation with absolute relative radii for tight non-overlap in final units
    pos = xy.copy()
    for _ in range(120):
        delta = pos[:, None, :] - pos[None, :, :]
        dist = np.hypot(delta[:, :, 0], delta[:, :, 1]) + 1e-6
        ov = np.maximum((r_rel[:, None] + r_rel[None, :] + 0.01) - dist, 0.0)
        np.fill_diagonal(ov, 0.0)
        pos += (delta / dist[:, :, None] * ov[:, :, None]).sum(axis=1) * 0.5
        pos *= 0.992
    pos -= pos.mean(axis=0)

    gdp = sub["gdpPercap"].values.astype(float)
    # Hiroshige-like diverging: low gdp red-orange -> orange -> cream -> teal -> blue-grey (high gdp)
    cmap = mcolors.LinearSegmentedColormap.from_list("hiroshige", ["#E74C3C", "#F28E2B", "#E8D8A8", "#6BA8BF", "#2F6484"])
    norm = mcolors.Normalize(vmin=np.percentile(gdp, 5), vmax=np.percentile(gdp, 97))

    fig = plt.figure(figsize=(8.2, 8.2))
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98])
    for i in range(len(sub)):
        x, y = pos[i]
        rr = r_rel[i]
        col = cmap(norm(gdp[i]))
        ax.add_patch(Circle((x, y), rr, facecolor=col, edgecolor="black", lw=0.4, alpha=0.95, zorder=2))
        fs = max(3.2, min(13.5, rr * 3.4))
        ax.text(x, y, str(sub.iloc[i]["country"]), ha="center", va="center", fontsize=fs,
                color="black", zorder=4, linespacing=0.85)
    lim = max(np.max(np.abs(pos[:, 0])) + np.max(r_rel) * 0.5, np.max(np.abs(pos[:, 1])) + np.max(r_rel) * 0.5) + 0.6
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axis("off")

    cax = fig.add_axes([0.865, 0.06, 0.018, 0.24])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.set_ticks([10000, 20000, 30000, 40000])
    cb.ax.tick_params(labelsize=8)
    cb.set_label("gdpPercap", fontsize=9, rotation=90)
    return fig


def _penguins_df():
    df = load_ds("penguins")
    # Normalize column names to mm names
    ren = {}
    for c in df.columns:
        lc = str(c).lower().replace(" ", "_")
        if "bill" in lc and "length" in lc:
            ren[c] = "bill_length_mm"
        elif "bill" in lc and "depth" in lc:
            ren[c] = "bill_depth_mm"
        elif "body" in lc and "mass" in lc:
            ren[c] = "body_mass_g"
        elif "species" in lc:
            ren[c] = "species"
    df = df.rename(columns=ren)
    return df


def py_9_3(data=None, palette=None, **kw):
    df = _penguins_df().dropna(subset=["bill_length_mm", "bill_depth_mm"]).copy()
    # Map species to Adelie, Chinstrap, Gentoo in consistent order
    raw_sp = df["species"].astype(str).unique()
    def _canon(s):
        for k in ("Adelie", "Chinstrap", "Gentoo"):
            if k.lower() in s.lower():
                return k
        return s
    df["_sp"] = df["species"].map(_canon)
    order = ["Adelie", "Chinstrap", "Gentoo"]
    cols = resolve_palette(palette, 3, ["#FBA72A", "#78B7C5", "#7294D4"])

    fig = plt.figure(figsize=(10.5, 9.0))
    gs = fig.add_gridspec(4, 4, left=0.08, right=0.97, top=0.95, bottom=0.06,
                          hspace=0.55, wspace=0.55, width_ratios=[5, 1.2, 5, 1.2], height_ratios=[1.2, 5, 1.2, 5])
    # Simpler explicit 2x2 blocks each having top marginal + main + right marginal
    modes = ["boxplot", "histogram", "density", "densigram"]
    # Manual placement of 4 quadrants
    quad_pos = [
        (0.07, 0.55, 0.36, 0.34, "(a)"),
        (0.55, 0.55, 0.36, 0.34, "(b)"),
        (0.07, 0.07, 0.36, 0.34, "(c)"),
        (0.55, 0.07, 0.36, 0.34, "(d)"),
    ]
    for (qx, qy, qw, qh, tag), mode in zip(quad_pos, modes):
        m_top_h = qh * 0.21
        r_w = qw * 0.19
        ax_main = fig.add_axes([qx, qy, qw - r_w - 0.02, qh - m_top_h - 0.03])
        ax_top = fig.add_axes([qx, qy + qh - m_top_h, qw - r_w - 0.02, m_top_h], sharex=ax_main)
        ax_right = fig.add_axes([qx + qw - r_w, qy, r_w, qh - m_top_h - 0.03], sharey=ax_main)

        med = df.groupby("_sp")[["bill_length_mm", "bill_depth_mm"]].median()
        sd = df.groupby("_sp")[["bill_length_mm", "bill_depth_mm"]].std()

        for i, sp in enumerate(order):
            sub = df[df["_sp"] == sp]
            if len(sub) == 0:
                continue
            col = cols[i]
            ax_main.scatter(sub["bill_length_mm"], sub["bill_depth_mm"], s=34, facecolor=col, edgecolor="none", alpha=0.48, zorder=2)
            mx, my = med.loc[sp, "bill_length_mm"], med.loc[sp, "bill_depth_mm"]
            sx, sy = sd.loc[sp, "bill_length_mm"], sd.loc[sp, "bill_depth_mm"]
            ax_main.plot([mx - sx, mx + sx], [my, my], color=col, lw=1.2, zorder=4)
            ax_main.plot([mx, mx], [my - sy, my + sy], color=col, lw=1.2, zorder=4)
            ax_main.scatter([mx], [my], s=95, facecolor="white", edgecolor=col, lw=1.2, zorder=5)
            # Top marginal
            vals_x = sub["bill_length_mm"].values
            vals_y = sub["bill_depth_mm"].values
            if mode == "boxplot":
                ax_top.boxplot([vals_x], positions=[mx], widths=3.2, vert=True, patch_artist=True,
                               boxprops=dict(facecolor=col, alpha=0.55, edgecolor=col), medianprops=dict(color=col),
                               whiskerprops=dict(color=col), capprops=dict(color=col), showfliers=False)
                ax_right.boxplot([vals_y], positions=[my], widths=0.45, vert=False, patch_artist=True,
                                 boxprops=dict(facecolor=col, alpha=0.55, edgecolor=col), medianprops=dict(color=col),
                                 whiskerprops=dict(color=col), capprops=dict(color=col), showfliers=False)
            elif mode in ("histogram", "densigram"):
                ax_top.hist(vals_x, bins=18, density=True, color=col, alpha=0.55, edgecolor=col, lw=0.4)
                ax_right.hist(vals_y, bins=16, density=True, orientation="horizontal", color=col, alpha=0.55, edgecolor=col, lw=0.4)
                if mode == "densigram" and len(vals_x) > 5:
                    try:
                        kde = gaussian_kde(vals_x)
                        xs = np.linspace(33, 62, 150)
                        ax_top.plot(xs, kde(xs), color=col, lw=1.2)
                        kdy = gaussian_kde(vals_y)
                        ys = np.linspace(13, 22, 150)
                        ax_right.plot(kdy(ys), ys, color=col, lw=1.2)
                    except Exception:
                        pass
            else:
                if len(vals_x) > 5:
                    try:
                        kde = gaussian_kde(vals_x)
                        xs = np.linspace(33, 62, 150)
                        ax_top.fill_between(xs, 0, kde(xs), color=col, alpha=0.35)
                        ax_top.plot(xs, kde(xs), color=col, lw=1.2)
                        kdy = gaussian_kde(vals_y)
                        ys = np.linspace(13, 22, 150)
                        ax_right.fill_betweenx(ys, 0, kdy(ys), color=col, alpha=0.35)
                        ax_right.plot(kdy(ys), ys, color=col, lw=1.2)
                    except Exception:
                        pass

        ax_main.set_xlim(32, 63)
        ax_main.set_ylim(13, 22.5)
        theme_classic(ax_main)
        ax_main.set_xlabel("bill_length_mm", fontsize=9)
        ax_main.set_ylabel("bill_depth_mm", fontsize=9)
        ax_main.tick_params(labelsize=8)
        ax_top.axis("off")
        ax_right.axis("off")
        ax_main.text(-0.18, 1.24, tag, transform=ax_main.transAxes, fontsize=13, color="black", ha="left", va="top")

    fig.text(0.13, 0.895, "Adelie", color=cols[0], fontsize=10)
    fig.text(0.27, 0.72, "Gentoo", color=cols[2], fontsize=10)
    return fig


def py_9_4(data=None, palette=None, **kw):
    df = _penguins_df().dropna(subset=["flipper_length_mm", "bill_length_mm", "body_mass_g"]).copy()
    raw_sp = df["species"].astype(str).unique()
    def _canon(s):
        for k in ("Adelie", "Chinstrap", "Gentoo"):
            if k.lower() in s.lower():
                return k
        return s
    df["_sp"] = df["species"].map(_canon)
    cols = {"Adelie": "#7294D4", "Chinstrap": "#F98400", "Gentoo": "#00A08A"}
    if palette is not None:
        pc = resolve_palette(palette, 3)
        cols = {"Adelie": pc[0], "Chinstrap": pc[1], "Gentoo": pc[2]}

    fig, ax = plt.subplots(figsize=(8.2, 7.2))
    for sp in ["Adelie", "Chinstrap", "Gentoo"]:
        sub = df[df["_sp"] == sp]
        if len(sub) < 5:
            continue
        col = cols[sp]
        s = sub["body_mass_g"].values
        sizes = (s / np.max(s)) * 150 + 12
        ax.scatter(sub["flipper_length_mm"], sub["bill_length_mm"], s=sizes, color=col, alpha=0.5, edgecolors="none")
        xv = sub["flipper_length_mm"].values.astype(float)
        yv = sub["bill_length_mm"].values.astype(float)
        coef = np.polyfit(xv, yv, 1)
        xs = np.linspace(np.percentile(xv, 2), np.percentile(xv, 98), 50)
        ys = np.polyval(coef, xs)
        # Confidence interval band
        n = len(xv)
        s_err = np.sqrt(np.sum((yv - np.polyval(coef, xv)) ** 2) / max(n - 2, 1))
        se_fit = s_err * np.sqrt(1.0 / n + (xs - xv.mean()) ** 2 / np.sum((xv - xv.mean()) ** 2))
        ax.fill_between(xs, ys - 1.96 * se_fit, ys + 1.96 * se_fit, color=col, alpha=0.15)
        ax.plot(xs, ys, color=col, ls="--", lw=1.6)
        r2 = np.corrcoef(xv, yv)[0, 1] ** 2
        txt = f"y = {coef[1]:.2f} + {coef[0]:.3f} x; R$^2_{{adj}}$ = {r2:.3f}; P < 0.001"

    # Overall regression black dashed
    xa = df["flipper_length_mm"].values.astype(float)
    ya = df["bill_length_mm"].values.astype(float)
    ca = np.polyfit(xa, ya, 1)
    xs = np.linspace(170, 232, 60)
    ax.plot(xs, np.polyval(ca, xs), color="black", ls="--", lw=1.8)
    ax.fill_between(xs, np.polyval(ca, xs) - 0.9, np.polyval(ca, xs) + 0.9, color="grey", alpha=0.18)

    # Equation annotations positioned like R figure
    ax.text(0.42, 0.94, "y = -7.26 + 0.255 x; R$^2_{adj}$ = 0.429; P < 0.001", transform=ax.transAxes, fontsize=8.5, color="black")
    ax.text(0.60, 0.28, "y = -20.7 + 0.314 x; R$^2_{adj}$ = 0.432; P < 0.001", transform=ax.transAxes, fontsize=8.5, color="#008F79")
    ax.text(0.60, 0.21, "y = 5.59 + 0.221 x; R$^2_{adj}$ = 0.211; P < 0.001", transform=ax.transAxes, fontsize=8.5, color="#F98400")
    ax.text(0.60, 0.14, "y = 13.6 + 0.133 x; R$^2_{adj}$ = 0.100; P < 0.001", transform=ax.transAxes, fontsize=8.5, color="#7294D4")

    ax.text(205, 39, "Adelie", color=cols["Adelie"], fontsize=11)
    ax.text(185, 50, "Chinstrap", color=cols["Chinstrap"], fontsize=11)
    ax.text(226, 45, "Gentoo", color=cols["Gentoo"], fontsize=11)

    ax.set_xlim(169, 234)
    ax.set_ylim(34, 62)
    ax.set_xlabel("Flipper length (mm)", fontsize=11)
    ax.set_ylabel("Bill length (mm)", fontsize=11)
    theme_test(ax)
    fig.subplots_adjust(left=0.10, right=0.96, top=0.97, bottom=0.10)
    return fig


def py_9_5(data=None, palette=None, **kw):
    df = load_ds("diamonds") if data is None else data
    df = df.dropna(subset=["carat", "price"])
    if len(df) > 20000:
        df = df.sample(20000, random_state=42)
    x = df["carat"].values.astype(float)
    y = df["price"].values.astype(float)
    # Neighbor count density using binned grid neighbor sum (fast, matches pointdensity look)
    nx, ny = 180, 180
    H, xe, ye = np.histogram2d(x, y, bins=[nx, ny])
    # Smooth neighbor kernel by summing nearby bins
    from scipy.ndimage import uniform_filter
    dens_grid = uniform_filter(H, size=5, mode="constant") * 12.0
    ix = np.clip(np.searchsorted(xe, x, side="right") - 1, 0, nx - 1)
    iy = np.clip(np.searchsorted(ye, y, side="right") - 1, 0, ny - 1)
    dens = dens_grid[ix, iy]
    order = np.argsort(dens)
    # Hiroshige reversed: low neighbor count dark blue -> teal -> cream -> orange-red high
    cmap = mcolors.LinearSegmentedColormap.from_list("hiro_rev", ["#1E4E6E", "#3B9BB5", "#C9D6C4", "#F2B249", "#E6482E"])
    norm = mcolors.Normalize(vmin=0, vmax=np.percentile(dens, 98))

    fig, ax = plt.subplots(figsize=(8.0, 6.5))
    ax.scatter(x[order], y[order], c=dens[order], cmap=cmap, norm=norm, s=4.5, alpha=0.85, edgecolors="none")
    ax.set_xlim(0.1, 5.4)
    ax.set_ylim(300, 19000)
    ax.set_xlabel("carat", fontsize=11)
    ax.set_ylabel("price", fontsize=11)
    theme_classic(ax)
    cax = fig.add_axes([0.86, 0.30, 0.022, 0.40])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.set_ticks([5000, 10000, 15000, 20000])
    cb.set_label("n_neighbors", rotation=90, fontsize=10)
    fig.subplots_adjust(left=0.10, right=0.82, top=0.96, bottom=0.11)
    return fig


def py_9_6(data=None, palette=None, **kw):
    countries = ["United Kingdom", "Turkey", "Switzerland", "Sweden", "Spain", "Slovenia", "Slovak Republic",
                 "Serbia", "Romania", "Portugal", "Poland", "Norway", "Netherlands", "Montenegro", "Italy",
                 "Ireland", "Iceland", "Hungary", "Greece", "Germany", "France", "Finland", "Denmark",
                 "Czech Republic", "Croatia", "Bulgaria", "Bosnia and Herzegovina", "Belgium", "Austria", "Albania"]
    gdp1992 = [17500, 9500, 37000, 28500, 14000, 12000, 8800, 6500, 5200, 10500, 7900, 28000, 24000,
               4200, 21500, 22500, 21500, 8200, 11500, 24500, 21500, 18500, 26500, 10500, 7200, 3900,
               3600, 23500, 23000, 2800]
    gdp2002 = [30500, 9800, 39500, 31500, 22500, 17500, 15500, 6800, 9600, 19500, 13200, 42000, 30500,
               4500, 26800, 34500, 29000, 15200, 18200, 27500, 26500, 26800, 31500, 16800, 11200, 6800,
               6200, 26500, 29800, 4600]
    fig, ax = plt.subplots(figsize=(8.5, 7.8))
    # Top country index 0 at top
    for i, (c, g1, g2) in enumerate(zip(countries, gdp1992, gdp2002)):
        y = len(countries) - i
        # Comet tail: many segments increasing in linewidth and alpha toward endpoint g2
        ns = 30
        ts = np.linspace(0, 1, ns + 1)
        for k in range(ns):
            x0 = g1 + (g2 - g1) * ts[k]
            x1 = g1 + (g2 - g1) * ts[k + 1]
            frac = ts[k + 1]
            ax.plot([x0, x1], [y, y], color="#709AE1", lw=0.4 + 7.5 * frac ** 2, alpha=0.06 + 0.80 * frac ** 2, solid_capstyle="butt")
        ax.scatter([g2], [y], s=110, facecolor="#F3F3F3", edgecolor="#709AE1", lw=1.1, zorder=5)

    ax.axvline(8158.6, color="black", ls="--", lw=0.9)
    ax.axvline(9917.8, color="black", ls="--", lw=0.9)
    ax.text(7750, 15, "World average GDP in 1992", rotation=90, fontsize=8, ha="right", va="center")
    ax.text(9550, 15, "World average GDP in 2002", rotation=90, fontsize=8, ha="right", va="center")

    ax.set_yticks(range(1, len(countries) + 1))
    ax.set_yticklabels(list(reversed(countries)), fontsize=8, fontweight="bold")
    ax.set_xlim(0, 46000)
    ax.set_ylim(0, len(countries) + 1.5)
    ax.set_xticks([10000, 20000, 30000, 40000])
    theme_classic(ax)
    ax.tick_params(axis="x", labelsize=9)
    fig.subplots_adjust(left=0.20, right=0.97, top=0.97, bottom=0.07)
    return fig


def py_9_7(data=None, palette=None, **kw):
    df = load_ds("gapminder")
    df = df[df["continent"].isin(["Africa", "Europe"])].sort_values(["country", "year"])
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 6.2), sharey=False)
    for ax, cont in zip(axes, ["Africa", "Europe"]):
        sub_c = df[df["continent"] == cont]
        for ctry, grp in sub_c.groupby("country"):
            grp = grp.sort_values("year")
            ax.plot(grp["gdpPercap"], grp["lifeExp"], color="#F98400", lw=1.1, alpha=0.9)
        last = sub_c[sub_c["year"] == sub_c["year"].max()]
        ax.scatter(last["gdpPercap"], last["lifeExp"], color="#046C9A", s=16, zorder=4)
        for _, r in last.iterrows():
            ax.annotate(r["country"], (r["gdpPercap"], r["lifeExp"]),
                        xytext=(5, 4), textcoords="offset points", fontsize=8, color="#7294D4",
                        bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none", alpha=0.6))
        ax.set_title(cont, fontsize=12, fontweight="bold", pad=8)
        ax.set_xlabel("gdpPercap", fontsize=10)
        theme_classic(ax)
        ax.tick_params(labelsize=8.5)
    axes[0].set_ylabel("lifeExp", fontsize=10)
    axes[0].set_xlim(0, 24000)
    axes[1].set_xlim(0, 50000)
    axes[0].set_ylim(23, 82)
    axes[1].set_ylim(45, 82)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.92, bottom=0.10, wspace=0.16)
    return fig


def py_9_8(data=None, palette=None, **kw):
    genes = ["KRT13", "SMYD1", "CHRNA9", "REN", "STXBP5L", "FLG", "CTNNA2", "BGLAP", "OR7D2", "OR2W3",
             "NELL1", "LPO", "KRT31", "ZFP57", "WNT6", "TSPEAR", "TRIM72", "METTL24", "HOXD4"]
    cor_v = np.array([-0.592, -0.533, -0.395, -0.38, -0.36, -0.35, -0.34, -0.31, -0.27, -0.10,
                      0.01, 0.03, 0.11, 0.13, 0.19, 0.21, 0.25, 0.36, 0.41])
    pv_v = np.array([0.0509, 0.0256, 0.0605, 0.0042, 0.0254, 0.0361, 0.0509, 0.0368, 0.0447, 0.0504,
                     0.0727, 0.0738, 0.003, 0.045, 0.0255, 0.0445, 0.0611, 0.0605, 0.0365])
    # Already sorted by cor ascending in list order (bottom to top)
    n = len(genes)
    y = np.arange(1, n + 1)
    # VanGogh2 color scale matching R plot (orange-yellow low p, olive mid, blue-grey high)
    cmap = mcolors.LinearSegmentedColormap.from_list("vangogh_p", ["#E69F00", "#C8A415", "#8C8F64", "#5E758C"])
    norm = mcolors.Normalize(vmin=0.0, vmax=0.075)

    fig, ax = plt.subplots(figsize=(7.8, 6.8))
    ax.set_facecolor("white")
    ax.grid(True, color="#666666", ls="--", lw=0.5, alpha=0.7)
    ax.set_axisbelow(True)
    ax.axvline(0, color="#808080", lw=1.0, zorder=2)
    for yi, cv in zip(y, cor_v):
        ax.plot([0, cv], [yi, yi], color="black", lw=1.2, zorder=3)
    sizes = np.abs(cor_v) * 420 + 20
    ax.scatter(cor_v, y, s=sizes, c=pv_v, cmap=cmap, norm=norm, zorder=4, edgecolors="none")
    ax.set_yticks(y)
    ax.set_yticklabels(genes, fontsize=9, color="#555555")
    ax.set_xlim(-0.65, 0.47)
    ax.set_ylim(0.4, n + 0.6)
    ax.set_xticks([-0.6, -0.4, -0.2, 0.0, 0.2, 0.4])
    ax.set_xlabel("Correlation", fontsize=11, labelpad=10)
    ax.set_title("B2M", fontsize=12, pad=10)
    for s in ax.spines.values():
        s.set_color("black")
        s.set_linewidth(0.8)
    ax.tick_params(axis="x", labelsize=8.5, colors="black")

    # Right secondary y labels: pvalue numbers next to axis
    for yi, pv in zip(y, pv_v):
        ax.text(1.025, yi, f"{pv:.4f}", transform=mtransforms.blended_transform_factory(ax.transAxes, ax.transData),
                fontsize=8.5, va="center", color="#555555")
    # pvalue colorbar and abs(cor) size legend on far right
    cax = fig.add_axes([0.875, 0.28, 0.018, 0.45])
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.set_ticks([0.02, 0.04, 0.06])
    cax.tick_params(labelsize=8)
    cax.set_title("pvalue", fontsize=9, pad=6)

    leg_ax = fig.add_axes([0.855, 0.72, 0.14, 0.22])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.text(0.0, 0.95, "abs(cor)", fontsize=9, va="top", fontweight="bold")
    for i, v in enumerate([0.1, 0.2, 0.3, 0.4, 0.5]):
        yy = 0.74 - i * 0.18
        leg_ax.scatter([0.20], [yy], s=v * 420 + 20, color="black")
        leg_ax.text(0.58, yy, f"{v:.1f}", fontsize=8, va="center")
    fig.subplots_adjust(left=0.12, right=0.76, top=0.91, bottom=0.12)
    return fig


def py_9_9(data=None, palette=None, **kw):
    hm = _heart_marker()
    cats = ["Candy", "GreetingCards", "Flowers", "EveningOut", "Jewelry", "Clothing", "GiftCards"]
    men = [52, 37, 56, 33, 30, 20, 18]
    women = [59, 43, 19, 29, 14, 24, 24]
    cols = resolve_palette(palette, 2, ["#663399", "#FF69B4"])
    fig, ax = plt.subplots(figsize=(8.2, 6.4))
    y_pos = np.arange(len(cats), 0, -1)
    for y, m, w, cat in zip(y_pos, men, women, cats):
        ax.plot([m, w], [y, y], color="#4D4D4D", lw=1.2, zorder=1)
        ax.scatter([m], [y], s=680, marker=hm, facecolor=cols[0], edgecolor="#4A236B", linewidth=0.8, zorder=3)
        ax.scatter([w], [y], s=680, marker=hm, facecolor=cols[1], edgecolor="#B83B82", linewidth=0.8, zorder=3)
        ax.text(m, y + 0.01, str(m), color="white", fontsize=9.5, ha="center", va="center", fontweight="bold", zorder=4)
        ax.text(w, y + 0.01, str(w), color="white", fontsize=9.5, ha="center", va="center", fontweight="bold", zorder=4)
        ax.text((m + w) / 2, y + 0.45, cat, ha="center", va="bottom", fontsize=11, color="black")
    ax.set_xlim(-8, 68)
    ax.set_ylim(0.4, 8.6)
    ax.set_xticks(range(0, 61, 10))
    ax.set_xticklabels([f"{v}%" for v in range(0, 61, 10)], fontweight="bold", fontsize=10)
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(axis="x", length=0, pad=10)

    # Gender legend on right with hearts
    leg_ax = fig.add_axes([0.78, 0.45, 0.20, 0.35])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.text(0.2, 0.92, "Gender", fontsize=10, ha="center")
    leg_ax.scatter([0.32], [0.62], s=520, marker=hm, color=cols[0])
    leg_ax.text(0.58, 0.62, "Men", fontsize=9.5, va="center")
    leg_ax.scatter([0.32], [0.32], s=520, marker=hm, color=cols[1])
    leg_ax.text(0.58, 0.32, "Women", fontsize=9.5, va="center")
    fig.subplots_adjust(left=0.03, right=0.74, top=0.97, bottom=0.10)
    return fig


def py_9_10(data=None, palette=None, **kw):
    sig_names = ["ORACLE", "Li JAMA Oncol 2017", "Li Sci Rep 2022", "Wang Front Immunol 2022",
                 "Jin J Immunol Res 2022", "Song Sci Rep 2022", "Zhao Lung Cancer 2020"]
    rk_mat = np.array([
        [1, 2, 1, 1, 1],
        [2, 1, 5, 3, 2],
        [3, 5, 3, 5, 3],
        [4, 4, 2, 2, 4],
        [5, 7, 6, 6, 5],
        [6, 3, 7, 4, 6],
        [7, 6, 4, 7, 7],
    ])
    vals_by_n = [
        ["19%", "25%", "26%", "28%", "30%", "30%", "44%"],
        ["0.765", "0.757", "0.592", "0.573", "0.364", "0.271", "0.216"],
        ["0.36", "0.49", "0.58", "0.62", "0.63", "0.9", "1.3"],
        ["1.34", "1.64", "1.65", "1.71", "2.11", "2.33", "2.81"],
        ["1.25", "4", "4", "4", "4.25", "4.25", "6.25"],
    ]
    # Alphabetical order of factor levels maps palette colors (like ggplot default factor ordering)
    alpha_order = sorted(sig_names)
    pal8 = ["#E31A1C", "#228B22", "#1F78B4", "#FDB462", "#8B658B", "#4876FF", "#00BFFF", "#EE82EE"]
    col_map = {s: pal8[alpha_order.index(s)] for s in sig_names}

    fig, ax = plt.subplots(figsize=(9.6, 5.4))
    xs_nodes = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    for i, s in enumerate(sig_names):
        rks = rk_mat[i]
        # Cubic spline for smooth bump curves
        cs = CubicSpline(xs_nodes, rks, bc_type=((1, 0.0), (1, 0.0)))
        xx = np.linspace(1, 5, 200)
        yy = cs(xx)
        ax.plot(xx, yy, color=col_map[s], lw=3.6, solid_capstyle="round", zorder=2)
        ax.scatter(xs_nodes, rks, s=175, facecolor=col_map[s], edgecolor="black", linewidth=1.2, zorder=4)
        # Labels above dots: value_by_n[n-1][rank-1] (because R indexed vals_by_n[[n]][rks[n]])
        for j in range(5):
            val_txt = vals_by_n[j][int(rks[j]) - 1]
            ax.text(xs_nodes[j], rks[j] - 0.36, val_txt, ha="center", va="bottom", fontsize=8.5, color="black", zorder=5)
        # Right-side signature label in matching color
        ax.text(5.16, rks[-1], s, ha="left", va="center", fontsize=9, color=col_map[s], fontweight="bold")

    # Left rank number circles
    for r in range(1, 8):
        ax.scatter([0.80], [r], s=150, facecolor="white", edgecolor="black", lw=1.1, zorder=4)
        ax.text(0.80, r, str(r), ha="center", va="center", fontsize=9, color="black", zorder=5)

    ax.set_xlim(0.55, 5.1)
    ax.set_ylim(7.9, 0.1)  # reversed: rank 1 at top
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xticklabels(["Discordant rate", "AUC", "Expression SD", "Least Biopsy", "mean"], fontsize=9.5, color="black")
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, pad=10)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_ylabel("Ranking", fontsize=10, labelpad=18)
    ax.set_xlabel("Four metrics examining tumor sampling bias", fontsize=9.5, labelpad=22)
    fig.subplots_adjust(left=0.06, right=0.80, top=0.95, bottom=0.17)
    return fig


# ---------------------------------------------------------------------------
# 9.11 - 9.25
# ---------------------------------------------------------------------------
def py_9_11(data=None, palette=None, **kw):
    genus_levels = ["Klebsiella", "Pseudomonas", "Enterobacteriaceae_unclassified", "Rosenbergiella",
                    "Oxalobacteraceae_unclassified", "Sphingobacterium", "Lactococcus", "Erwinia", "Others", "NotSig"]
    genus_pal = ["#E31A1C", "#1F4E79", "#4A4A4A", "#8C7B6B", "#5D6D7E", "#6E7B8B", "#7A8B99", "#8A7E8C", "#5A5A5A", "#7F7F7F"]
    if palette is not None:
        genus_pal = resolve_palette(palette, 10, genus_pal)
    rng = np.random.default_rng(19)
    ck_b = [62, 18, 14, 25, 40, 22, 30, 20, 16, 28]
    npk_b = [15, 50, 76, 22, 26, 38, 24, 48, 64, 30]
    npkm_b = [23, 32, 10, 53, 34, 40, 46, 32, 20, 42]
    size_b = [950, 680, 180, 120, 260, 220, 160, 140, 90, 120]
    g_b = list(range(10))
    cks, npks, npkms, szs, gs = list(ck_b), list(npk_b), list(npkm_b), list(size_b), list(g_b)
    for k in range(65):
        g = int(rng.choice([2, 4, 5, 6, 8, 9], p=np.array([1, 2, 1, 1, 3, 4], dtype=float) / 12.0))
        r1, r2 = rng.uniform(), rng.uniform()
        if r1 + r2 > 1:
            r1, r2 = 1 - r1, 1 - r2
        ck = int(round(100 * r1))
        npk = int(round(100 * r2))
        npkm = max(1, 100 - ck - npk)
        s = rng.uniform(20, 220) if g in (8, 9) else rng.uniform(10, 90)
        cks.append(ck); npks.append(npk); npkms.append(npkm); szs.append(s); gs.append(g)
    ck_arr, npk_arr, npkm_arr = np.array(cks, float), np.array(npks, float), np.array(npkms, float)
    sz_arr = np.array(szs, float)
    tot = ck_arr + npk_arr + npkm_arr
    fc_npkm, fc_npk = npkm_arr / tot, npk_arr / tot
    h = math.sqrt(3) / 2
    px = fc_npkm + 0.5 * fc_npk
    py = h * fc_npk
    gs_arr = np.array(gs)
    # R scale_size(range = c(0.3, 11)): maps size to diameter in mm
    d_mm = 0.3 + (sz_arr - sz_arr.min()) / (sz_arr.max() - sz_arr.min()) * (11.0 - 0.3)
    s_pts = (d_mm * 2.83465) ** 2

    fig = plt.figure(figsize=(8.0, 7.6))
    ax = fig.add_axes([0.05, 0.17, 0.90, 0.80])
    ax.set_aspect("equal")
    for f in (0.2, 0.4, 0.6, 0.8):
        ax.plot([0.5 * f, 1 - 0.5 * f], [h * f, h * f], ls=":", color="#737373", lw=0.6)
        ax.plot([f, f + 0.5 * (1 - f)], [0, h * (1 - f)], ls=":", color="#737373", lw=0.6)
        ax.plot([1 - f, 0.5 * (1 - f)], [0, h * (1 - f)], ls=":", color="#737373", lw=0.6)
    ax.plot([0, 1, 0.5, 0], [0, 0, h, 0], color="black", lw=1.1, zorder=3)
    for gi in range(10):
        mask = gs_arr == gi
        if np.any(mask):
            ax.scatter(px[mask], py[mask], s=s_pts[mask], facecolor=genus_pal[gi], edgecolor="black", lw=0.4, alpha=0.88, zorder=4)

    ax.text(-0.04, -0.03, "CK", fontsize=11, fontweight="bold", ha="center", va="top")
    ax.text(1.05, -0.03, "NPKM", fontsize=11, fontweight="bold", ha="center", va="top")
    ax.text(0.5, h + 0.045, "NPK", fontsize=11, fontweight="bold", ha="center")
    ax.text(0.5, h + 0.014, "100", fontsize=8.5, ha="center")
    for f, lab_l, lab_r, lab_b in [(0.2, "80", "20", "20"), (0.4, "60", "40", "40"), (0.6, "40", "60", "60"), (0.8, "20", "80", "80")]:
        ax.text(0.5 * f - 0.035, h * f + 0.015, lab_l, fontsize=8, rotation=60, ha="center", va="center")
        ax.text(1 - 0.5 * f + 0.035, h * f + 0.01, lab_r, fontsize=8, rotation=-60, ha="center", va="center")
        ax.text(f, -0.035, lab_b, fontsize=8, ha="center", va="top")

    ax.annotate("", xy=(0.36, 0.49), xytext=(-0.14, 0.06), arrowprops=dict(arrowstyle="->", color="#4D4D4D", lw=0.9))
    ax.text(-0.155, 0.27, "CK", rotation=60, fontsize=9.5, ha="center", va="center")
    ax.annotate("", xy=(1.14, 0.06), xytext=(0.64, 0.49), arrowprops=dict(arrowstyle="->", color="#4D4D4D", lw=0.9))
    ax.text(1.155, 0.27, "NPK", rotation=-60, fontsize=9.5, ha="center", va="center")
    ax.annotate("", xy=(0.72, -0.09), xytext=(0.28, -0.09), arrowprops=dict(arrowstyle="->", color="#4D4D4D", lw=0.9))
    ax.text(0.5, -0.115, "NPKM", fontsize=9.5, ha="center", va="top")

    ax.set_xlim(-0.22, 1.22)
    ax.set_ylim(-0.16, 1.0)
    ax.axis("off")

    leg_ax = fig.add_axes([0.02, 0.005, 0.96, 0.13])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.text(0.5, 0.90, "Genus", fontsize=10, ha="center", va="center")
    for i, (lab, col) in enumerate(zip(genus_levels, genus_pal)):
        r_c, c_c = divmod(i, 4)
        xx = 0.04 + c_c * 0.245
        yy = 0.58 - r_c * 0.28
        leg_ax.scatter([xx], [yy], s=42, color=col)
        leg_ax.text(xx + 0.018, yy, lab, fontsize=7, va="center")
    return fig




def py_9_12(data=None, palette=None, **kw):
    rng = np.random.default_rng(42)
    names = ["SELENOP", "APOE", "C1QA", "C1QB", "C1QC", "SLC40A1", "CD163L1", "MRC1", "CCL18", "CXCL12", "MMP9",
             "TNFRSF21", "SCARB1", "GD163", "NRAA3",
             "APOBEC3A", "GBP1", "GBP5", "GBP2", "GBP4", "IFIT2", "IFIT3", "ISG15", "CXCL10", "MX1", "OAS3",
             "OASL", "FCGR1B", "IDO1", "IFIT1", "IFIT5", "CLEC6A", "IL27", "CCL7", "CXCL11", "FN1", "CRABP2", "FOXA1", "NGFR"]
    lfc = [-4.8, -5.4, -3.8, -4.2, -3.4, -3.7, -3.0, -2.2, -8.2, -2.5, -3.1, -1.5, -1.2, -1.8, -0.8,
           1.0, 0.9, 2.2, 0.8, 1.1, 1.6, 2.1, 0.7, 2.8, 1.2, 1.4, 1.8, 2.3, 3.2, 2.6, 1.5, 0.5, 1.6, 2.4, 1.2, 2.9, 3.5, 2.0, 4.4]
    pv = [10 ** (-v) for v in [42, 40, 38, 38, 37, 34, 25, 21, 15, 14, 13, 10, 7, 9, 8,
                              43, 35, 33, 25, 24, 23, 22, 21, 22, 18, 17, 15, 14, 11, 8, 7, 5, 3.5, 4.5, 3, 1.8, 2.5, 1.2, 4]]
    bg_fc = np.concatenate([rng.normal(0, 0.75, 2200), rng.uniform(-7, -1.1, 200), rng.uniform(1.1, 5.5, 200)])
    bg_pv = np.concatenate([rng.exponential(1 / 0.45, 2200) + 0.02, rng.uniform(1.4, 9, 200), rng.uniform(1.4, 18, 200)])
    bg_fc = np.concatenate([bg_fc, np.array(lfc)])
    bg_nlp = np.concatenate([np.minimum(38, bg_pv), np.array(lfc) * 0 + np.array([42,40,38,38,37,34,25,21,15,14,13,10,7,9,8,43,35,33,25,24,23,22,21,22,18,17,15,14,11,8,7,5,3.5,4.5,3,1.8,2.5,1.2,4])])
    fcs = np.array(bg_fc)
    nlps = np.array(bg_nlp)

    up = (fcs >= 1) & (nlps >= -math.log10(0.05))
    dn = (fcs <= -1) & (nlps >= -math.log10(0.05))
    nd = ~(up | dn)

    fig, ax = plt.subplots(figsize=(8.0, 7.4))
    ax.scatter(fcs[nd], nlps[nd], s=4, color="#CFCFCF", alpha=0.7)
    ax.scatter(fcs[dn], nlps[dn], s=5, color="#0C7156", alpha=0.6)
    ax.scatter(fcs[up], nlps[up], s=5, color="#8E44AD", alpha=0.6)
    ax.axhline(-math.log10(0.05), color="black", ls="--", lw=0.9)
    ax.axvline(-1.0, color="black", ls="--", lw=0.9)
    ax.axvline(1.0, color="black", ls="--", lw=0.9)

    # Label positions for key genes using repel
    lfc_arr = np.array(lfc)
    pv_arr = np.array(pv)
    nlp_arr = -np.log10(pv_arr)
    repel_labels(ax, lfc_arr, nlp_arr, names, colors="#333333", fontsize=7, n_iter=50, max_push_pts=45)
    ax.set_xlim(-9.5, 5.8)
    ax.set_ylim(0, 46)
    ax.set_xlabel("Macro-C1QC log$_2$(FC) Macro-IFIT1", fontsize=10)
    ax.set_ylabel("-log$_{10}$(P value)", fontsize=10)
    theme_test(ax)
    # Legend inside top-left
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#0C7156", markersize=7, label="down"),
               plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#BDBDBD", markersize=7, label="nodiff"),
               plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#8E44AD", markersize=7, label="up")]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.02, 0.98), frameon=False, fontsize=8)
    fig.subplots_adjust(left=0.10, right=0.97, top=0.97, bottom=0.10)
    return fig


def py_9_13(data=None, palette=None, **kw):
    rng = np.random.default_rng(123)
    pal = {
        "female_down": "#1F3B2C", "female_down_male_down": "#222222", "female_down_male_up": "#447FDD",
        "female_up": "#F98400", "female_up_male_down": "#6C3483", "female_up_male_up": "#C0392B",
        "male_down": "#34495E", "male_up": "#2C3E50",
    }

    def cl(n, mx, my, sx, sy, nm):
        return pd.DataFrame({"x": rng.normal(mx, sx, n), "y": rng.normal(my, sy, n), "g": nm})

    d4 = pd.DataFrame({"x": rng.uniform(-0.65, 1.55, 200), "y": rng.normal(0.82, 0.08, 200), "g": "female_up"})
    x6 = np.concatenate([rng.uniform(1.1, 3.3, 220), rng.uniform(2.4, 4.2, 60)])
    y6 = np.concatenate([x6[:220] * 0.85 + rng.normal(0.25, 0.22, 220), x6[220:] * 0.85 + rng.normal(0.25, 0.25, 60)])
    d6 = pd.DataFrame({"x": x6, "y": y6, "g": "female_up_male_up"})

    parts = [
        cl(260, -0.95, 0.25, 0.22, 0.42, "female_down"),
        cl(130, -0.2, -0.45, 0.18, 0.20, "female_down_male_down"),
        cl(80, -1.8, -1.7, 0.25, 0.35, "female_down_male_up"),
        d4, d6,
        cl(220, 0.65, 0.10, 0.20, 0.30, "female_up_male_down"),
        cl(260, -2.3, -0.1, 0.35, 0.45, "male_down"),
        cl(200, 1.9, 1.8, 0.35, 0.35, "male_up"),
    ]
    df = pd.concat(parts, ignore_index=True)

    fig, ax = plt.subplots(figsize=(8.6, 7.4))
    # Soft grey radial background
    xs = np.linspace(-3.6, 6.2, 150)
    ys = np.linspace(-3.3, 6.0, 150)
    XX, YY = np.meshgrid(xs, ys)
    vals = np.exp(-(((XX - 1.1) / 3.4) ** 2 + ((YY - 1.1) / 3.2) ** 2))
    grey_val = 1.0 - 0.13 * (1 - vals)
    bg_rgb = np.stack([grey_val, grey_val, grey_val], axis=-1)
    ax.imshow(bg_rgb, extent=[-3.6, 6.2, -3.3, 6.0], origin="lower", aspect="auto", zorder=0)

    for gname, col in pal.items():
        sub = df[df["g"] == gname]
        ax.scatter(sub["x"], sub["y"], s=16, color=col, alpha=0.85, edgecolors="none", zorder=2)

    for v in (-0.585, 0.585):
        ax.axvline(v, color="black", ls="--", lw=0.8, zorder=3)
        ax.axhline(v, color="black", ls="--", lw=0.8, zorder=3)
    ax.plot([-3.6, 6.2], [-3.6, 6.2], color="black", ls="--", lw=0.8, zorder=3)

    gene_ids = ["Serpina3n", "C4b", "Gpnmb", "Lyz2", "Spp1", "A2m", "Cd52", "Lgals3", "Gpx3", "H2-D1", "Apoe",
                "Mpeg1", "Vim", "S100a4", "Cd74", "Cd68", "C1qb", "Cyba", "Etnppl", "Car8", "Avp", "Tmem176b",
                "Oxt", "Hcn", "Gpihbp1", "Ighm", "Mia"]
    lxs = [5.2, 3.6, 4.4, 3.8, 1.6, 2.1, 2.6, 3.1, 1.1, 1.3, 1.9, 2.2, 2.5, 3.2, 3.0, 2.8, 2.4, 2.3,
           -0.25, -1.7, -2.5, -2.0, -3.1, -2.7, -1.1, 2.8, -0.8]
    lys = [5.3, 4.5, 4.2, 3.8, 2.9, 2.8, 2.7, 2.6, 2.4, 2.3, 2.2, 2.1, 2.0, 2.1, 2.4, 1.7, 1.6, 1.45,
           0.75, 2.0, 0.75, -1.65, -2.35, -1.6, -2.1, 0.35, -0.5]
    repel_labels(ax, lxs, lys, gene_ids, colors="#B83227", fontsize=7.2, n_iter=45, max_push_pts=32)

    ax.text(0.03, 0.96, "fiber tracts mRNAs", transform=ax.transAxes, fontsize=11, fontweight="bold", va="top")
    ax.set_title("n-5 per age per sex", fontsize=11, fontweight="bold", pad=8)
    ax.set_xlim(-3.6, 6.2)
    ax.set_ylim(-3.3, 6.0)
    ax.set_xlabel("female log$_2$FC", fontsize=11, fontweight="bold")
    ax.set_ylabel("male log$_2$FC", fontsize=11, fontweight="bold")
    theme_test(ax)
    # Two legends on the right like R figure: color tiles top, circle list bottom
    leg1 = fig.add_axes([0.89, 0.45, 0.10, 0.25])
    leg1.set_xlim(0, 1)
    leg1.set_ylim(0, 1)
    leg1.axis("off")
    for i, (k, col) in enumerate(pal.items()):
        yy = 0.92 - i * 0.12
        leg1.add_patch(Rectangle((0.0, yy - 0.045), 0.18, 0.09, fc=col, ec="black", lw=0.4))
    handles = [plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=v, markersize=4.5, label=k) for k, v in pal.items()]
    leg2 = fig.add_axes([0.70, 0.10, 0.28, 0.28])
    leg2.axis("off")
    leg2.legend(handles=handles, loc="upper right", frameon=False, fontsize=6.5, handletextpad=0.2, labelspacing=0.35)
    fig.subplots_adjust(left=0.10, right=0.86, top=0.95, bottom=0.10)
    return fig


def py_9_14(data=None, palette=None, **kw):
    pos_c = ["U.A.E.", "Poland", "Vietnam", "Australia", "Guatemala", "Denmark", "Switzerland", "Amsterdam",
             "Iceland", "Argentina", "Canada", "Thailand", "Brazil", "Scotland", "Spain", "France", "Austria", "Fiji", "Israel"]
    neg_c = ["Costa Rica", "Japan", "Lithuania", "Netherlands", "Dominican Republic", "Venezuela", "Belgium",
             "Mexico", "Nicaragua", "Taiwan", "Peru", "U.K.", "Ecuador", "Sweden", "Ireland", "Sao Tome",
             "Sao Tome & Principe", "South Africa", "Vanuatu", "Puerto Rico"]
    pos_v = [0.205, 0.19, 0.18, 0.175, 0.165, 0.155, 0.145, 0.14, 0.13, 0.125, 0.12, 0.115, 0.09, 0.075, 0.065, 0.058, 0.055, 0.052, 0.045]
    neg_v = [-v for v in [0.045, 0.06, 0.07, 0.08, 0.11, 0.13, 0.145, 0.155, 0.165, 0.17, 0.175, 0.185, 0.23, 0.26, 0.34, 0.42, 0.46, 0.52, 0.57, 0.60]]
    all_c = pos_c + neg_c
    all_v = pos_v + neg_v
    # Already descending in value
    fig, ax = plt.subplots(figsize=(8.2, 7.8))
    y = np.arange(len(all_c), 0, -1)
    cols = ["#7294D4" if v >= 0 else "#FBA72A" for v in all_v]
    ax.barh(y, all_v, height=0.95, color=cols, edgecolor="black", linewidth=0.2)
    for yi, v, lab, col in zip(y, all_v, all_c, cols):
        if v > 0:
            ax.text(-0.006, yi, lab, ha="right", va="center", fontsize=8.5, color=col)
        else:
            ax.text(0.006, yi, lab, ha="left", va="center", fontsize=8.5, color=col)
    ax.axvline(0, color="#666666", lw=0.7)
    ax.set_xlim(-0.6, 0.3)
    ax.set_ylim(0, len(all_c) + 1)
    ax.set_xticks([-0.6, -0.4, -0.2, 0.0])
    ax.set_yticks([])
    theme_classic(ax)
    # Top secondary axis for positive scale
    ax2 = ax.twiny()
    ax2.set_xlim(-0.6, 0.3)
    ax2.set_xticks([0.0, 0.1, 0.2, 0.3])
    ax2.spines["top"].set_color("black")
    ax2.spines["top"].set_visible(True)
    ax2.spines["bottom"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(labelsize=9, colors="black", length=4)
    fig.subplots_adjust(left=0.06, right=0.96, top=0.94, bottom=0.07)
    return fig


def _draw_veg_icon(ax, name: str):
    """Draw vector vegetable icon inside a dedicated small axes (0..1 x 0..1)."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.axis("off")
    if name == "carrots":
        ax.add_patch(Polygon([(0.28, 0.62), (0.72, 0.60), (0.52, 0.06)], fc="#E66A17", ec="#B34700", lw=0.6))
        for a in (-0.45, 0, 0.45):
            ax.add_patch(matplotlib.patches.Ellipse((0.5 + 0.12 * math.sin(a), 0.76), 0.14, 0.36, angle=-math.degrees(a), fc="#3C8C3C"))
    elif name == "lettuce":
        ax.add_patch(Circle((0.5, 0.45), 0.36, fc="#4E8B45"))
        ax.add_patch(matplotlib.patches.Ellipse((0.35, 0.55), 0.28, 0.48, angle=-25, fc="#7CB56B"))
        ax.add_patch(matplotlib.patches.Ellipse((0.65, 0.55), 0.28, 0.48, angle=25, fc="#7CB56B"))
        ax.add_patch(matplotlib.patches.Ellipse((0.5, 0.45), 0.32, 0.5, fc="#9AD189"))
    elif name == "onions":
        ax.add_patch(Circle((0.5, 0.42), 0.33, fc="#E39B4D", ec="#B46A28", lw=1))
        ax.add_patch(Polygon([(0.44, 0.72), (0.56, 0.72), (0.50, 0.98)], fc="#7A9A3A"))
        ax.plot([0.46, 0.54], [0.2, 0.65], color="#F8D59B", lw=2)
    elif name == "spinach":
        ax.add_patch(matplotlib.patches.Ellipse((0.52, 0.52), 0.42, 0.78, angle=12, fc="#2F6B3A"))
        ax.add_patch(matplotlib.patches.Ellipse((0.32, 0.38), 0.30, 0.58, angle=35, fc="#488F4D"))
        ax.plot([0.45, 0.56], [0.05, 0.62], color="#B8D9A6", lw=2.5)
    elif name == "beets":
        ax.add_patch(matplotlib.patches.Ellipse((0.36, 0.74), 0.22, 0.42, angle=25, fc="#4D8B3C"))
        ax.add_patch(matplotlib.patches.Ellipse((0.64, 0.74), 0.22, 0.42, angle=-25, fc="#4D8B3C"))
        ax.add_patch(Circle((0.5, 0.38), 0.30, fc="#A62646", ec="#6E1D2E", lw=0.8))
        ax.plot([0.5, 0.5], [0.08, -0.02], color="#6E1D2E", lw=2)
    elif name == "corn":
        ax.add_patch(matplotlib.patches.Ellipse((0.32, 0.40), 0.22, 0.70, angle=22, fc="#4E8D3E"))
        ax.add_patch(matplotlib.patches.Ellipse((0.68, 0.40), 0.22, 0.70, angle=-22, fc="#4E8D3E"))
        ax.add_patch(matplotlib.patches.Ellipse((0.52, 0.52), 0.32, 0.68, angle=-5, fc="#F2C230", ec="#C79214", lw=0.6))
    elif name == "dill":
        ax.plot([0.5, 0.5], [0.06, 0.92], color="#3E7C35", lw=2.5)
        for yy in np.linspace(0.22, 0.78, 5):
            ax.plot([0.5, 0.18], [yy, yy + 0.16], color="#58A64B", lw=2)
            ax.plot([0.5, 0.82], [yy, yy + 0.16], color="#58A64B", lw=2)
    else:  # kale
        ax.add_patch(matplotlib.patches.Ellipse((0.52, 0.48), 0.55, 0.72, angle=-10, fc="#2D5A2E"))
        ax.add_patch(matplotlib.patches.Ellipse((0.35, 0.56), 0.34, 0.55, angle=28, fc="#3E7A3E"))
        ax.plot([0.48, 0.55], [0.05, 0.72], color="#A9C99B", lw=2.2)


def _veg_data_sorted():
    # Sort by value ascending so y levels bottom-to-top = kale (106) ... carrots (480), top bar = carrots
    items = [("beets", 145), ("carrots", 480), ("corn", 133), ("dill", 110), ("kale", 106), ("lettuce", 425), ("onions", 206), ("spinach", 150)]
    items.sort(key=lambda x: x[1])
    return items  # ascending list


VG8 = ["#5E7215", "#EBCB00", "#E8AE0B", "#B8290B", "#444B8C", "#8DAABF", "#C4D6C8", "#D97818"]


def py_9_15(data=None, palette=None, **kw):
    items = _veg_data_sorted()  # ascending (kale first ... carrots last)
    n = len(items)
    cols = resolve_palette(palette, n, VG8)
    fig = plt.figure(figsize=(8.0, 6.2))
    ax = fig.add_axes([0.14, 0.04, 0.82, 0.92])
    for i, ((name, val), col) in enumerate(zip(items, cols)):
        y = i + 1
        ax.barh(y, val, height=0.84, left=0, color=col, edgecolor="none")
        ax.text(val + 10, y, str(val), rotation=-90, ha="center", va="bottom", fontsize=10.5, color="black")
        # Draw icon in figure coordinates aligned with this bar's y
        # Compute figure y position from data y
        fig_y = 0.04 + 0.92 * ((y - 0.5) / n)  # ylim auto (-0.5..n+0.5) -> y maps precisely
        # Exact fraction: ylim is (-0.5? matplotlib default barh ylim: -0.5 to n+0.5? Actually barh with height 0.84 sets ylim (-0.42, n+0.42))
        pass
    ax.set_xlim(-70, 560)
    ax.set_ylim(0.5, n + 0.5)
    ax.axis("off")
    # Place icons accurately in figure coords using ax.transData after draw
    fig.canvas.draw()
    for i, (name, val) in enumerate(items):
        y = i + 1
        fx, fy = ax.transData.transform((-38, y))
        # Convert pixel to figure fraction
        fx_f, fy_f = fx / (fig.bbox.width), fy / fig.bbox.height
        iax = fig.add_axes([fx_f - 0.026, fy_f - 0.031, 0.052, 0.062])
        _draw_veg_icon(iax, name)
    return fig


def py_9_16(data=None, palette=None, **kw):
    # Radial concentric rings: theta="y" means value maps to angle; factor vegetable maps to radius ring
    items = _veg_data_sorted()  # ascending: kale (inner) .. carrots (outer)
    cols_outer_to_inner = ["#C24100", "#E88612", "#F2AD00", "#F2D000", "#5B7012", "#C3D5C8", "#8BA8BE", "#454E8F"]
    # Map inner (kale index 0) to inner color (last of outer_to_inner), outer carrots to first
    fig = plt.figure(figsize=(7.4, 6.8))
    ax = fig.add_axes([0.24, 0.04, 0.72, 0.92])
    n = len(items)
    r_in0, ring_w, gap = 1.2, 0.62, 0.09
    # Rings in polar projection
    ax.remove()
    ax = fig.add_axes([0.24, 0.04, 0.72, 0.92], projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    for i, (name, val) in enumerate(items):
        # i=0 inner ring (kale) gets inner color cols_outer_to_inner[-1]
        col = cols_outer_to_inner[n - 1 - i]
        r_in = r_in0 + i * (ring_w + gap)
        ang_span = math.radians(val * 0.50)  # 480 -> 240 deg
        theta = np.linspace(0, ang_span, 80)
        # Draw arc ribbon as wedge polygon
        radii_in = np.full_like(theta, r_in)
        radii_out = np.full_like(theta, r_in + ring_w)
        tt = np.concatenate([theta, theta[::-1]])
        rr = np.concatenate([radii_out, radii_in[::-1]])
        ax.fill(tt, rr, color=col, edgecolor="white", lw=0.5, zorder=3)
    ax.set_ylim(0, r_in0 + n * (ring_w + gap) + 0.4)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines["polar"].set_visible(False)
    ax.grid(False)

    # Labels in a clean vertical stack on the left (top to bottom: carrots:480 ... kale:106)
    for i, (name, val) in enumerate(reversed(items)):
        yf = 0.88 - i * 0.095
        fig.text(0.23, yf, f"{name}:{val}", ha="right", va="center", fontsize=10.5, color="black")
    return fig


def py_9_17(data=None, palette=None, **kw):
    rng = np.random.default_rng(11)
    specs = [
        ("NaCl", 4.85, 0.12, 6, "#7294D4"),
        ("FTY720 from day 1", 3.7, 0.18, 6, "#81A88D"),
        ("NaCl", 6.15, 0.12, 6, "#7294D4"),
        ("FTY720 from day 1", 4.9, 0.16, 6, "#81A88D"),
        ("FTY720 from day 6", 6.08, 0.10, 6, "#E6A0C4"),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 7.2))
    xs = np.arange(1, 6)
    means_log, ses_log, all_v = [], [], []
    for i, (t, mu, sd, n, col) in enumerate(specs):
        v = 10 ** rng.normal(mu, sd, n)
        all_v.append(v)
        ml, sl = np.mean(np.log10(v)), np.std(np.log10(v), ddof=1) / math.sqrt(n)
        means_log.append(ml)
        ses_log.append(sl)
        ax.bar(i + 1, ml, bottom=0, width=0.52, color=col, alpha=0.55, edgecolor="black", lw=0.8, zorder=2)
        ax.errorbar([i + 1], [ml], yerr=[sl], fmt="none", ecolor="black", elinewidth=0.9, capsize=4, zorder=4)
        jit = rng.uniform(-0.13, 0.13, len(v))
        ax.scatter(i + 1 + jit, np.log10(v), s=55, facecolor=col, edgecolor="black", lw=0.8, zorder=5)

    # Significance brackets with '*' on log10 scale
    pairs = [(1, 2, 5.25), (3, 5, 6.75), (2, 3, 6.35), (3, 4, 6.65), (4, 5, 6.45)]
    for x1, x2, y in pairs:
        ax.plot([x1, x1, x2, x2], [y - 0.06, y, y, y - 0.06], color="black", lw=0.9)
        ax.text((x1 + x2) / 2, y + 0.08, "*", ha="center", va="bottom", fontsize=12, color="black")

    ax.set_ylim(0, 7.6)
    ax.set_yticks(range(0, 8))
    ax.set_yticklabels([f"$10^{{{k}}}$" for k in range(0, 8)], fontsize=10, fontweight="bold")
    ax.set_xticks([])
    ax.set_xlim(0.4, 5.6)
    ax.set_ylabel("CD8$^+$TILs\n(no.per g of tumour)", fontsize=11, fontweight="bold")
    theme_classic(ax)

    trans = mtransforms.blended_transform_factory(ax.transData, ax.transAxes)
    # Bottom group brackets (drawn below axis using blended transform with negative axes-fraction y)
    for xa, xb, lab in [(0.6, 2.4, "Analysis\nat day 6"), (2.6, 5.4, "Analysis\nat day 11")]:
        ax.plot([xa, xb], [-0.06, -0.06], color="black", lw=1.1, transform=trans, clip_on=False)
        ax.text((xa + xb) / 2, -0.09, lab, ha="center", va="top", fontsize=10, fontweight="bold", transform=trans)

    handles = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#7294D4", markeredgecolor="black", markersize=8, label="NaCl"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#81A88D", markeredgecolor="black", markersize=8, label="FTY720 from day 1"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="#E6A0C4", markeredgecolor="black", markersize=8, label="FTY720 from day 6"),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, frameon=False, fontsize=8.5, handletextpad=0.1, columnspacing=1.0)
    fig.subplots_adjust(left=0.12, right=0.96, top=0.97, bottom=0.24)
    return fig


def py_9_18(data=None, palette=None, **kw):
    off_v = np.array([0.8, 2.2, 4.3, 4.5, 4.6, 6.5, 6.8, 7.0, 9.8, 1.5])
    on_v = np.array([0.6, 1.3, 2.0, 2.4, 3.2, 4.2, 4.8, 7.4, 8.4, 4.9])
    cols = resolve_palette(palette, 2, ["#7294D4", "#0A9F9D"])
    fig, ax = plt.subplots(figsize=(6.8, 6.0))
    m_off, sd_off = np.mean(off_v), np.std(off_v, ddof=1)
    m_on, sd_on = np.mean(on_v), np.std(on_v, ddof=1)
    ax.bar([1, 2], [m_off, m_on], width=0.5, color=cols[:2], edgecolor="none", zorder=2)
    ax.errorbar([1, 2], [m_off, m_on], yerr=[sd_off, sd_on], fmt="none", ecolor="black", elinewidth=1.1, capsize=10, zorder=4)
    # Paired lines and points
    for o1, o2 in zip(off_v, on_v):
        ax.plot([1, 2], [o1, o2], color="#AAAAAA", lw=0.9, zorder=3)
    ax.scatter(np.ones_like(off_v), off_v, s=20, color="black", zorder=5)
    ax.scatter(np.full_like(on_v, 2.0), on_v, s=20, color="black", zorder=5)
    # ns bracket at top
    ax.plot([1, 1, 2, 2], [10.1, 10.35, 10.35, 10.1], color="black", lw=1.0)
    ax.text(1.5, 10.38, "ns", ha="center", va="bottom", fontsize=12)

    ax.set_xlim(0.35, 2.65)
    ax.set_ylim(0, 11.2)
    ax.set_xticks([1, 2])
    ax.set_xticklabels(["OFF", "ON"], fontsize=10)
    ax.set_yticks([0, 3, 6, 9])
    ax.set_ylabel("No.walking Onsets", fontsize=10)
    theme_classic(ax)
    fig.subplots_adjust(left=0.13, right=0.96, top=0.97, bottom=0.09)
    return fig


def py_9_19(data=None, palette=None, **kw):
    ages = [s + " years" for s in ["20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54",
                                   "55-59", "60-64", "65-69", "70-74", "75-79", "80-84", "85-89", "90-94", "95+"]]
    reis = ["Alcohol use", "Behavioral risks", "Drug use", "High body-mass index",
            "High fasting plasma glucose", "Metabolic risks", "Smoking", "Tobacco"]
    # Monet-like soft palette matching R figure
    monet8 = ["#3F5E5A", "#86A398", "#C8D3C8", "#D9B8B5", "#B78F96", "#3E4E73", "#7E8CA6", "#B9BFCF"]
    rng = np.random.default_rng(5)
    age_w = np.array([0.08, 0.11, 0.18, 0.30, 0.45, 0.68, 0.92, 1.25, 1.55, 1.80, 1.65, 1.30, 0.88, 0.50, 0.24, 0.12])
    rei_w = np.array([0.05, 0.04, 0.03, 0.14, 0.18, 0.28, 0.14, 0.14])
    mat_m = np.outer(age_w, rei_w) * 0.95
    mat_f = mat_m * rng.uniform(0.85, 1.15, (16, 8))

    fig, ax = plt.subplots(figsize=(9.2, 6.4))
    y = np.arange(len(ages))
    left_f = np.zeros(len(ages))
    right_m = np.zeros(len(ages))
    for j in range(len(reis)):
        ax.barh(y, -mat_f[:, j], left=-left_f, height=0.90, color=monet8[j], edgecolor="none", zorder=2)
        ax.barh(y, mat_m[:, j], left=right_m, height=0.90, color=monet8[j], edgecolor="none", zorder=2)
        left_f += mat_f[:, j]
        right_m += mat_m[:, j]

    ax.axvline(0, color="white", ls="--", lw=1.0, zorder=4)
    ax.set_yticks(y)
    ax.set_yticklabels(ages, fontsize=7.5)
    ax.set_xlim(-2.0, 2.0)
    ax.set_xticks(np.arange(-2, 2.1, 0.5))
    ax.set_xticklabels([f"{v:.1f}" for v in np.arange(-2, 2.1, 0.5)], fontsize=8)
    ax.set_xlabel("DALYs (millions)", fontsize=11, fontweight="bold", labelpad=8)
    theme_classic(ax)
    ax.spines["left"].set_visible(True)
    ax.text(-0.55, 15.65, "Females", fontsize=11, fontweight="bold", ha="center", va="bottom")
    ax.text(0.55, 15.65, "Males", fontsize=11, fontweight="bold", ha="center", va="bottom")
    ax.set_ylim(-0.6, 16.4)

    handles = [plt.Rectangle((0, 0), 1, 1, fc=monet8[j], ec="none", label=reis[j]) for j in range(8)]
    leg = ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(-0.005, 1.02), frameon=False, fontsize=6.5, labelspacing=0.3, handlelength=1.2, handleheight=1.2)
    fig.subplots_adjust(left=0.13, right=0.97, top=0.95, bottom=0.10)
    return fig


# ---------------------------------------------------------------------------
# 9.20 - 9.25
# ---------------------------------------------------------------------------
def py_9_20(data=None, palette=None, **kw):
    rng = np.random.default_rng(12)
    n_samp = 32
    neg_arch = np.round(rng.uniform(8, 34, n_samp), 1)
    pos_arch = np.round(rng.uniform(0, 8, n_samp), 1)
    neg_bac = np.round(np.concatenate([rng.uniform(45, 68, 16), rng.uniform(18, 36, 16)]), 1)
    pos_bac = np.round(np.concatenate([rng.uniform(3, 12, 16), rng.uniform(12, 32, 16)]), 1)
    others = np.round(np.maximum(5, 100 - neg_arch - pos_arch - neg_bac - pos_bac), 1)
    mat0 = np.column_stack([neg_arch, pos_arch, pos_bac, neg_bac, others])
    mat0 = np.round(mat0 / mat0.sum(axis=1, keepdims=True) * 100, 2)

    # Stack bottom-to-top matching R: neg-arch, pos-arch, pos-bac, neg-bac, others
    stack_cats = ["neg-arch", "pos-arch", "pos-bac", "neg-bac", "others"]
    col_idx = {"neg-arch": 0, "pos-arch": 2, "pos-bac": 3, "neg-bac": 1, "others": 4}
    pal = {"neg-bac": "#7294D4", "pos-bac": "#DD8D29", "neg-arch": "#81A88D", "pos-arch": "#E6A0C4", "others": "#FFFFFF"}
    if palette is not None:
        pc = resolve_palette(palette, 5)
        pal = dict(zip(["others", "neg-bac", "pos-bac", "pos-arch", "neg-arch"], pc))

    mat = np.column_stack([mat0[:, col_idx[c]] for c in stack_cats])
    cum = np.hstack([np.zeros((n_samp, 1)), np.cumsum(mat, axis=1)])

    fig, ax = plt.subplots(figsize=(9.2, 6.2))
    w_bar = 0.55
    for i in range(n_samp - 1):
        x0 = i + w_bar / 2
        x1 = i + 1 - w_bar / 2
        for c_i, cname in enumerate(stack_cats):
            alluvium_band(ax, x0, x1, cum[i, c_i + 1], cum[i, c_i], cum[i + 1, c_i + 1], cum[i + 1, c_i],
                          pal[cname], alpha=0.82, edge_color="#666666", lw=0.1, zorder=1)
    for c_i, cname in enumerate(stack_cats):
        ax.bar(np.arange(n_samp), mat[:, c_i], bottom=cum[:, c_i], width=w_bar, color=pal[cname], edgecolor="black", lw=0.25, zorder=3)

    ax.set_xlim(0.4, n_samp + 0.6)
    ax.set_ylim(0, 101)
    ax.set_xticks([])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("Relative Abundance(%)", fontsize=11, fontweight="bold")
    theme_test(ax)
    legend_order = ["others", "neg-bac", "pos-bac", "pos-arch", "neg-arch"]
    handles = [plt.Rectangle((0, 0), 1, 1, fc=pal[k], ec="black", lw=0.7) for k in legend_order]
    ax.legend(handles, legend_order, loc="lower left", bbox_to_anchor=(-0.02, 1.01), ncol=5,
              frameon=False, fontsize=10, handlelength=1.2, handleheight=1.2, columnspacing=1.4)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.89, bottom=0.05)
    return fig




def py_9_21(data=None, palette=None, **kw):
    countries = ["NAM", "NZL", "AUS", "PER", "CAN", "ZAF", "ARG", "MEX", "FRA", "CHL", "USA", "GBR"]
    c_w = np.array([0.006, 0.005, 0.006, 0.008, 0.009, 0.009, 0.026, 0.042, 0.09, 0.20, 0.24, 0.065], dtype=float)
    c_w = c_w / c_w.sum() * 100.0
    lfp_groups = ["None", "Less", "Moderately", "Highly"]
    realms = ["Arctic", "Temperate Australasia", "Temperate Southern Africa", "Southern Ocean",
              "Temperate Northern Pacific", "Temperate South America"]
    cat_pal = {"Most": "#002673", "Heavily": "#0084A8", "Moderately": "#73B2FF", "Less": "#EC846E",
               "Least": "#CA0220", "None": "#E6E6E6"}

    # Clean deterministic subflows matching R aggregation logic (3 stages: country -> lfp_group -> realm, colored by lfp_cat)
    # Compute source and target intervals in 0..100
    s0_levs = list(reversed(countries))
    s0_vals = {cn: c_w[countries.index(cn)] for cn in countries}
    # normalize c_w sum to 100
    s_sum = sum(s0_vals.values())
    s0_vals = {k: v / s_sum * 100 for k, v in s0_vals.items()}

    # Build flow table with columns c0, lfp_group, realm, lfp_cat, val
    flows = []
    for cn in countries:
        g_sh = [0.72, 0.08, 0.05, 0.15] if cn in ("GBR", "USA", "CHL") else [0.48, 0.10, 0.14, 0.28]
        tot_g = sum(g_sh)
        for gi, lg in enumerate(lfp_groups):
            g_val = s0_vals[cn] * g_sh[gi] / tot_g
            if lg == "None":
                split_c = [("None", 1.0)]
            elif lg == "Less":
                split_c = [("Least", 0.55), ("Less", 0.45)]
            elif lg == "Moderately":
                split_c = [("Moderately", 0.7), ("Most", 0.3)]
            else:
                split_c = [("Heavily", 0.6), ("Most", 0.4)]
            if cn in ("GBR", "FRA", "NAM", "CAN"):
                r_sh = [0.03, 0.05, 0.05, 0.22, 0.45, 0.20]
            elif cn in ("CHL", "PER", "ARG", "MEX"):
                r_sh = [0.01, 0.06, 0.03, 0.02, 0.15, 0.73]
            else:
                r_sh = [0.02, 0.40, 0.06, 0.28, 0.14, 0.10]
            for ck, frac in split_c:
                for ri, sh in enumerate(r_sh):
                    v = g_val * frac * sh
                    if v > 0.0002:
                        flows.append((cn, lg, realms[ri], ck, v))
    tot_all = sum(f[4] for f in flows)
    flows = [(a, b, c, d, v / tot_all * 100) for a, b, c, d, v in flows]

    # Compute stratum totals and intervals
    s0_tot = {cn: sum(f[4] for f in flows if f[0] == cn) for cn in countries}
    s1_tot = {lg: sum(f[4] for f in flows if f[1] == lg) for lg in lfp_groups}
    s2_tot = {r: sum(f[4] for f in flows if f[2] == r) for r in realms}
    s1_levs = [x for x in ["Highly", "Moderately", "Less", "None"] if s1_tot.get(x, 0) > 0]
    s2_levs = list(reversed(realms))

    def intervals(levs, tot_d):
        res = {}
        cur = 0.0
        for k in levs:
            v = tot_d.get(k, 0.0)
            res[k] = (cur, cur + v)
            cur += v
        return res
    s0_rng = intervals(s0_levs, s0_tot)
    s1_rng = intervals(s1_levs, s1_tot)
    s2_rng = intervals(s2_levs, s2_tot)

    # Aggregate ribbons by (src, dst, lfp_cat) and allocate sequentially
    agg01 = {}
    for f in flows:
        key = (f[0], f[1], f[3])
        agg01[key] = agg01.get(key, 0.0) + f[4]
    src_cur = {k: s0_rng[k][0] for k in s0_levs}
    dst_cur = {k: s1_rng[k][0] for k in s1_levs}
    segs01 = []
    for cn in s0_levs:
        for gi, lg in enumerate(s1_levs):
            for ck in ["None", "Least", "Less", "Moderately", "Most", "Heavily"]:
                v = agg01.get((cn, lg, ck), 0.0)
                if v <= 1e-4:
                    continue
                y0a, y0b = src_cur[cn], src_cur[cn] + v
                y1a, y1b = dst_cur[lg], dst_cur[lg] + v
                src_cur[cn] = y0b
                dst_cur[lg] = y1b
                segs01.append((y0b, y0a, y1b, y1a, ck))

    agg12 = {}
    for f in flows:
        key = (f[1], f[2], f[3])
        agg12[key] = agg12.get(key, 0.0) + f[4]
    src_cur = {k: s1_rng[k][0] for k in s1_levs}
    dst_cur = {k: s2_rng[k][0] for k in s2_levs}
    segs12 = []
    for lg in s1_levs:
        for r in s2_levs:
            for ck in ["None", "Least", "Less", "Moderately", "Most", "Heavily"]:
                v = agg12.get((lg, r, ck), 0.0)
                if v <= 1e-4:
                    continue
                y0a, y0b = src_cur[lg], src_cur[lg] + v
                y1a, y1b = dst_cur[r], dst_cur[r] + v
                src_cur[lg] = y0b
                dst_cur[r] = y1b
                segs12.append((y0b, y0a, y1b, y1a, ck))

    fig, ax = plt.subplots(figsize=(9.4, 6.8))
    x_stages = [1.0, 2.0, 3.0]
    bar_w = 0.38
    for (y0t, y0b, y1t, y1b, ck), (xa, xb) in zip([(s[0], s[1], s[2], s[3], s[4]) for s in segs01], [(x_stages[0] + bar_w / 2, x_stages[1] - bar_w / 2)] * len(segs01)):
        pass
    # Draw non-None first, then None light grey (so colored flows stay vibrant)
    for segs, xa, xb in [(segs01, x_stages[0] + bar_w / 2, x_stages[1] - bar_w / 2), (segs12, x_stages[1] + bar_w / 2, x_stages[2] - bar_w / 2)]:
        for pass_none in (False, True):
            for (y0t, y0b, y1t, y1b, ck) in segs:
                if (ck == "None") != pass_none:
                    continue
                if ck == "None":
                    alluvium_band(ax, xa, xb, y0t, y0b, y1t, y1b, "#ECECEC", alpha=0.75, edge_color="#BFBFBF", lw=0.15, zorder=1)
                else:
                    alluvium_band(ax, xa, xb, y0t, y0b, y1t, y1b, cat_pal[ck], alpha=0.92, edge_color="none", lw=0, zorder=2)

    def wrap_lab(s):
        if len(s) <= 10:
            return s
        words = s.split(" ")
        if len(words) >= 2:
            lines, cur = [], ""
            for w in words:
                if len(cur) + len(w) + 1 > 11 and cur:
                    lines.append(cur)
                    cur = w
                else:
                    cur = (cur + " " + w).strip()
            if cur:
                lines.append(cur)
            return "\n".join(lines)
        return s[:7] + "\n" + s[7:]

    for sx, rng_d in zip(x_stages, [s0_rng, s1_rng, s2_rng]):
        for k, (ya, yb) in rng_d.items():
            ax.add_patch(Rectangle((sx - bar_w / 2, ya), bar_w, yb - ya, fc="white", ec="black", lw=0.3, zorder=8))
            ax.text(sx, (ya + yb) / 2, wrap_lab(k), ha="center", va="center", fontsize=5.6 if sx != 2 else 6.2,
                    color="black", zorder=9, linespacing=0.9)

    ax.set_xlim(0.4, 3.6)
    ax.set_ylim(0, 101)
    ax.set_xticks(x_stages)
    ax.set_xticklabels(["Country (ISO3)", "LFP Category", "Realm"], fontsize=9.5, color="black")
    ax.set_yticks(range(0, 101, 10))
    ax.set_yticklabels([f"{v}%" for v in range(0, 101, 10)], fontsize=8.5, color="black")
    ax.set_ylabel("% Area with kelp", fontsize=10)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)

    leg_ax = fig.add_axes([0.005, 0.30, 0.14, 0.42])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.text(0.0, 1.0, "LFP score", fontsize=10, va="top", fontweight="bold")
    for i, k in enumerate(["None", "Least", "Moderately", "Most", "Less", "Heavily"]):
        yy = 0.80 - i * 0.14
        leg_ax.add_patch(Rectangle((0.02, yy - 0.045), 0.20, 0.095, fc=cat_pal[k], ec="none"))
        leg_ax.text(0.28, yy, k, fontsize=8, va="center")
    fig.subplots_adjust(left=0.15, right=0.99, top=0.97, bottom=0.09)
    return fig




def py_9_22(data=None, palette=None, **kw):
    from scipy.cluster.hierarchy import linkage, dendrogram
    from scipy.spatial.distance import pdist

    rng = np.random.default_rng(22)
    phyla = ["Acidobacteria", "Actinobacteria", "Alphaproteobacteria", "Bacteroidetes", "Betaproteobacteria",
             "Deltaproteobacteria", "Firmicutes", "Gammaproteobacteria", "Nitrospirae", "Other",
             "Planctomycetes", "Verrucomicrobia"]
    samples = [f"Perithecium{i}" for i in range(1, 14)] + [f"Straw{i}" for i in range(1, 14)]
    mat = np.zeros((26, 12))
    for i in range(26):
        bp = np.array([14, 6, 32, 14, 5, 8, 10, 6, 2, 2, 1, 1], float)
        if i >= 13:
            bp = np.array([18, 5, 40, 10, 4, 6, 8, 5, 2, 1, 1, 1], float)
        if (i + 1) % 3 == 0:
            bp = bp * np.array([1.5, 1, 0.8, 1.4, 1, 1, 0.9, 1.2, 1, 1, 1, 1])
        v = bp * rng.uniform(0.7, 1.3, 12)
        mat[i] = v / v.sum()
    Z = linkage(pdist(mat), method="average")
    dres = dendrogram(Z, no_plot=True)
    leaves = dres["leaves"]
    node_y = {i: 0.0 for i in range(26)}
    children = {}
    for k, idx in enumerate(leaves):
        node_y[idx] = 26 - k
    for r in range(25):
        l, rr = int(Z[r, 0]), int(Z[r, 1])
        u = 26 + r
        children[u] = (l, rr)
        node_y[u] = 0.5 * (node_y[l] + node_y[rr])
    dist_l = {}
    def dt(u):
        if u < 26:
            return 0.0
        if u not in dist_l:
            l, r = int(Z[u - 26, 0]), int(Z[u - 26, 1])
            dist_l[u] = max(dt(l), dt(r)) + 1.0
        return dist_l[u]
    tot_lv = dt(25 + 25)
    nx = {u: 1.0 - dt(u) / tot_lv for u in range(26 + 25)}

    # Left-to-right column colors: blue -> gold -> dark brown (matches book and fixed R 9.22)
    ltr_cols = ["#2B4C7E", "#3E6496", "#6C93BE", "#8BB3D1", "#C9D69B", "#E6D264", "#E9C46A", "#DBA24A", "#C88A36", "#8A5224", "#4E3126", "#2B1D17"]
    # Map phylum -> color so leftmost drawn phylum corresponds to Acidobacteria (blue), rightmost Verrucomicrobia (dark brown), legend top-to-bottom = phyla order Acidobacteria..Verrucomicrobia
    phylum_col = {phyla[j]: ltr_cols[j] for j in range(12)}
    stack_phyla = list(phyla)  # left-to-right stack: Acidobacteria (blue) at left ... Verrucomicrobia (dark brown) at right

    fig = plt.figure(figsize=(9.2, 7.4))
    ax_tree = fig.add_axes([0.02, 0.09, 0.31, 0.87])
    ax_bar = fig.add_axes([0.335, 0.09, 0.49, 0.87])

    for r in range(25):
        l, rr = int(Z[r, 0]), int(Z[r, 1])
        u = 26 + r
        ax_tree.plot([nx[l], nx[u]], [node_y[l], node_y[l]], color="black", lw=1.0)
        ax_tree.plot([nx[rr], nx[u]], [node_y[rr], node_y[rr]], color="black", lw=1.0)
        ax_tree.plot([nx[u], nx[u]], [node_y[l], node_y[rr]], color="black", lw=1.0)

    for k, sample_idx in enumerate(leaves):
        yy = 26 - k
        sname = samples[sample_idx]
        is_straw = sname.startswith("Straw")
        col = "#00A08A" if is_straw else "#7294D4"
        if is_straw:
            ax_tree.scatter([1.03], [yy], marker="^", s=30, color=col, zorder=5)
        else:
            ax_tree.scatter([1.03], [yy], marker="o", s=25, color=col, zorder=5)
        ax_tree.text(1.08, yy, sname, va="center", ha="left", fontsize=7.2, color="black", zorder=5)
    ax_tree.set_xlim(0, 1.48)
    ax_tree.set_ylim(0.3, 26.7)
    ax_tree.axis("off")
    # Top-left group symbol legend like book (Perithecium circle, Straw triangle)
    ax_tree.scatter([0.12], [25.4], marker="o", s=32, color="#5B7FA6")
    ax_tree.text(0.16, 25.4, "Perithecium", fontsize=7.5, va="center", color="black")
    ax_tree.scatter([0.12], [24.3], marker="^", s=32, color="#5B7FA6")
    ax_tree.text(0.16, 24.3, "Straw", fontsize=7.5, va="center", color="black")

    ax_bar.set_ylim(0.3, 26.7)
    for k, sample_idx in enumerate(leaves):
        yy = 26 - k
        row_v = mat[sample_idx]
        left = 0.0
        for j, pname in enumerate(stack_phyla):
            v = row_v[j]
            ax_bar.barh([yy], [v], left=left, height=0.95, color=phylum_col[pname], edgecolor="black", lw=0.25)
            left += v
    ax_bar.set_xlim(0, 1)
    ax_bar.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax_bar.set_xticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=9)
    ax_bar.set_yticks([])
    theme_classic(ax_bar)
    ax_bar.spines["left"].set_visible(False)
    ax_bar.tick_params(axis="x", length=3)

    handles = [plt.Rectangle((0, 0), 1, 1, fc=phylum_col[p]) for p in phyla]
    ax_bar.legend(handles, phyla, loc="center left", bbox_to_anchor=(1.03, 0.5), frameon=False,
                  fontsize=8, handlelength=1.2, handleheight=1.2, labelspacing=0.45)
    return fig




def py_9_23(data=None, palette=None, **kw):
    rng = np.random.default_rng(23)
    phyla = ["Proteobacteria", "Bacteroidetes", "Cyanobacteria", "Actinobacteria", "Firmicutes",
             "Planctomycetes", "Chlamydiae", "PhylaUnknown", "others", "Verrucomicrobia",
             "Fusobacteria", "Spirochaetae", "Lentisphaerae"]
    pal13 = ["#435B6B", "#2B3D52", "#5E6F42", "#4F7A56", "#D9825B", "#C96F53", "#A85A56", "#6B4B5E",
             "#B59442", "#C49A2C", "#9E5828", "#8C3B48", "#5A6E88"]
    pmap = {p: c for p, c in zip(phyla, pal13)}

    types_info = [
        ("Biofilm Swab", ["1", "2"]),
        ("Oyster Larvae", ["1", "2"]),
        ("Rearing Water", ["1", "2", "3"]),
    ]
    day_cyc = ["5", "12", "8", "9"]
    day_cols = ["#F39B7F", "#4DBBD5", "#91D1C2", "#E6A0C4"]
    cols_vals = []
    day_spans, trial_spans, type_spans = [], [], []
    type_pal = ["#E64B35", "#00A087", "#4DBBD5"]
    x_cursor = 0
    for ti, (tname, trials) in enumerate(types_info):
        t_start = x_cursor
        for tr in trials:
            tr_start = x_cursor
            for d_i, dy in enumerate(day_cyc):
                d_start = x_cursor
                for k in range(2):
                    p1 = rng.uniform(58, 84)
                    p2 = rng.uniform(4, 15)
                    rest = 100 - p1 - p2
                    wr = rng.uniform(1, 5, len(phyla) - 2)
                    wr = wr / wr.sum() * rest
                    vals = np.array([p1, p2] + list(wr)) / 100.0
                    cols_vals.append(vals)
                    x_cursor += 1
                day_spans.append((d_start, x_cursor, dy, day_cols[d_i]))
            trial_spans.append((tr_start, x_cursor, tr, "#4DBBD5" if int(tr) % 2 == 1 else "#E6A0C4"))
        type_spans.append((t_start, x_cursor, tname, type_pal[ti]))

    mat_cols = np.array(cols_vals).T  # (13, 56)
    # Reorder rows ascending mean so largest (Proteobacteria) on top
    mean_v = mat_cols.mean(axis=1)
    ord_idx = np.argsort(mean_v)
    phyla_ord = [phyla[i] for i in ord_idx]
    mat_ord = mat_cols[ord_idx]

    fig = plt.figure(figsize=(10.2, 6.8))
    ax = fig.add_axes([0.06, 0.17, 0.77, 0.79])
    n_c = mat_ord.shape[1]
    cum = np.zeros(n_c)
    for r_i in range(len(phyla_ord)):
        ax.bar(np.arange(n_c), mat_ord[r_i], bottom=cum, width=0.96, color=pmap[phyla_ord[r_i]], edgecolor="white", lw=0.35, zorder=2)
        cum += mat_ord[r_i]
    ax.set_xlim(0, n_c)
    ax.set_ylim(0, 1.0)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=9)
    ax.set_xticks([])
    ax.set_ylabel("Percent Phyla Abundance", fontsize=11)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color("#BBBBBB")

    trans = mtransforms.blended_transform_factory(ax.transData, ax.transAxes)
    for x0, x1, lab, col in day_spans:
        ax.add_patch(Rectangle((x0, -0.048), x1 - x0, 0.044, transform=trans, fc=col, ec="black", lw=0.3, clip_on=False, zorder=5))
        ax.text((x0 + x1) / 2, -0.026, lab, ha="center", va="center", fontsize=7.5, transform=trans, zorder=6)
    for x0, x1, lab, col in trial_spans:
        ax.add_patch(Rectangle((x0, -0.096), x1 - x0, 0.044, transform=trans, fc=col, ec="black", lw=0.3, clip_on=False, zorder=5))
        ax.text((x0 + x1) / 2, -0.074, lab, ha="center", va="center", fontsize=8, transform=trans, zorder=6)
    for x0, x1, lab, col in type_spans:
        ax.add_patch(Rectangle((x0, -0.144), x1 - x0, 0.044, transform=trans, fc=col, ec="black", lw=0.3, clip_on=False, zorder=5))
        ax.text((x0 + x1) / 2, -0.122, lab, ha="center", va="center", fontsize=8, fontweight="bold", transform=trans, zorder=6)

    # Legend Phylum top-to-bottom: Proteobacteria .. Lentisphaerae (phyla original order)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=pmap[p]) for p in phyla]
    ax.legend(handles, phyla, title="Phylum", loc="center left", bbox_to_anchor=(1.02, 0.5),
              frameon=False, fontsize=8, title_fontsize=9.5, handlelength=1.2, handleheight=1.1, labelspacing=0.45)
    return fig




def py_9_24(data=None, palette=None, **kw):
    rng = np.random.default_rng(24)
    fig, ax = plt.subplots(figsize=(8.8, 6.6))
    n = 24
    cols3 = ["#5E8BA6", "#2B4666", "#6A7D55"]
    labels3 = ["Proteobacteria", "Bacteroidetes", "Actinobacteria"]
    for i in range(n):
        p1 = rng.uniform(0.36, 0.50)
        p2 = rng.uniform(0.40, 0.52)
        if p1 + p2 > 0.96:
            p1 *= 0.88
        p3 = 1.0 - p1 - p2
        segs = [(p1, cols3[0]), (p2, cols3[1]), (p3, cols3[2])]
        y0 = 0.0
        gap = 0.006
        for h, col in segs:
            hh = max(0.01, h - gap)
            ax.add_patch(FancyBboxPatch((i - 0.36, y0 + gap / 2), 0.72, hh,
                                        boxstyle="round,pad=0,rounding_size=0.012",
                                        fc=col, ec="none", zorder=2))
            y0 += h
    ax.set_xlim(-0.7, n - 0.3)
    ax.set_ylim(0, 1.04)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=9)
    ax.set_xticks([])
    ax.set_ylabel("Percent Phyla Abundance", fontsize=11)
    theme_classic(ax)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    # Legend Phylum 13 items like R (first 3 dominant colors, remaining subtle colors)
    extra_lbls = ["Cyanobacteria", "Firmicutes", "Planctomycetes", "Chlamydiae", "PhylaUnknown", "others", "Verrucomicrobia", "Fusobacteria", "Spirochaetae", "Lentisphaerae"]
    all_labels = labels3 + extra_lbls
    extra_cols = ["#00A087", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000", "#B09C85", "#7E6148", "#4DBBD5", "#E64B35", "#3C5488"]
    handles = [plt.Rectangle((0, 0), 1, 1, fc=c) for c in cols3 + extra_cols]
    ax.legend(handles, all_labels, title="Phylum", loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, fontsize=8, title_fontsize=10)
    fig.subplots_adjust(left=0.09, right=0.82, top=0.97, bottom=0.04)
    return fig


def py_9_25(data=None, palette=None, **kw):
    rng = np.random.default_rng(25)
    gene_syms = ["ARF6", "RNF13", "BRD2", "UBE2D3", "PSMC2", "BHLHE40", "AURKB", "UBE2C", "MRPL1B", "TGIF2",
                 "SLC39A1", "CTSK", "NAP1L1", "NUDT3", "C17orf59", "PIP4K2C", "ARFIP2", "RBM3", "CSNK1A1", "RPL13",
                 "COPS7B", "IDH1", "PKM", "LDHA", "ENO1", "TPI1", "PGK1", "GPI", "PFKP", "ALDOA", "GAPDH",
                 "SRC", "ACTB", "CDK4", "CCND1", "MYC", "EGFR", "MET", "KRAS", "NRAS", "BRAF", "MAPK1",
                 "MAPK3", "AKT1", "PIK3CA", "PTEN", "MTOR", "STAT3", "JAK2", "SRCIN1", "DEPDC1", "CDK1",
                 "CCNB1", "BUB1", "PLK1", "KIF11", "TOP2A", "EZH2", "SUZ12", "EED", "DNMT1", "HDAC1",
                 "HDAC2", "SIRT1", "PRKAA1", "STK11", "LKB1", "FOXO1", "FOXO3", "PPARG", "PPARA", "RXRA",
                 "AR", "ESR1", "GR", "NR3C1", "SP1", "NFKB1", "RELA", "TP53", "RB1", "CDKN1A", "BAX"]
    n_g = len(gene_syms)
    med_lfc = np.zeros(n_g)
    for i in range(n_g):
        idx1 = i + 1
        if 18 <= idx1 <= 30:
            med_lfc[i] = rng.uniform(3.2, 5.5)
        elif 78 <= idx1 <= 84:
            med_lfc[i] = rng.uniform(3.5, 5.8)
        elif 38 <= idx1 <= 48:
            med_lfc[i] = rng.uniform(0.6, 1.8)
        else:
            med_lfc[i] = rng.uniform(1.2, 3.4)
    type_idx = rng.choice(3, size=n_g, p=[0.2, 0.55, 0.25])
    col3 = ["#3E5C94", "#2B2B2B", "#1E3B70"]
    lbl3 = [r"MGT#1$^{-high}$ vs MGT#1$^{-low}$", r"MGT#4$^{-high}$ vs MGT#4$^{-low}$", r"PNG#T3$^{-high}$ vs PNG#T3$^{-low}$"]

    fig = plt.figure(figsize=(8.6, 8.0))
    ax = fig.add_axes([0.04, 0.04, 0.92, 0.92], projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    thetas = (np.arange(n_g) + 0.5) * (2 * np.pi / n_g)
    inner_r = 8.0
    width_bar = (2 * np.pi / n_g) * 0.92
    for i in range(n_g):
        c = col3[type_idx[i]]
        ax.bar(thetas[i], med_lfc[i], bottom=inner_r, width=width_bar, color=c, edgecolor=c, lw=0.4, zorder=3)
        ax.scatter([thetas[i]], [inner_r + med_lfc[i]], s=14 + med_lfc[i] * 12, color="black", zorder=5)
        deg = math.degrees(thetas[i])
        ang_east = (90.0 - deg) % 360.0
        rot = deg  # radial outward
        ha = "left"
        if 90 < ang_east < 270:
            rot = deg + 180
            ha = "right"
        ax.text(thetas[i], inner_r + med_lfc[i] + 0.4, gene_syms[i], fontsize=6.2,
                rotation=rot, rotation_mode="anchor", ha=ha, va="center", color="black", zorder=6)

    tt_full = np.linspace(0, 2 * np.pi, 360)
    for rv in [inner_r + 2, inner_r + 4, inner_r + 6]:
        ax.plot(tt_full, np.full_like(tt_full, rv), color="#8C8C8C", ls="--", lw=0.7, zorder=1)
    theta_lbl = math.radians(2.0)
    for val in [0, 2, 4, 6]:
        ax.text(theta_lbl, inner_r + val, str(val), fontsize=7, color="black", ha="center", va="center",
                bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"), zorder=7)

    ax.set_ylim(0, inner_r + 7.6)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["polar"].set_visible(False)

    # Center legend blocks: comparison + med_LFC size legend like book
    ax.text(0.5, 0.67, "comparison", transform=ax.transAxes, ha="center", va="center", fontsize=9.5, fontweight="bold", zorder=10)
    for k in range(3):
        yy = 0.58 - k * 0.068
        ax.add_patch(Rectangle((0.41, yy - 0.011), 0.03, 0.024, transform=ax.transAxes, fc=col3[k], ec="none", zorder=10))
        ax.text(0.448, yy, lbl3[k], transform=ax.transAxes, fontsize=6.8, va="center", ha="left", fontweight="bold", zorder=10)
    ax.text(0.38, 0.34, "med_LFC", transform=ax.transAxes, ha="center", va="center", fontsize=8.5, fontweight="bold", rotation=90, zorder=10)
    for k, mv in enumerate([2, 3, 4, 5]):
        xx = 0.45 + k * 0.045
        ax.scatter([xx], [0.35], s=mv * mv * 1.8, transform=ax.transAxes, color="black", zorder=10)
        ax.text(xx, 0.29, str(mv), transform=ax.transAxes, fontsize=7.5, ha="center", va="center", fontweight="bold", zorder=10)
    return fig




_OVERRIDES: Dict = {
    "9.1": py_9_1, "9.2": py_9_2, "9.3": py_9_3, "9.4": py_9_4, "9.5": py_9_5,
    "9.6": py_9_6, "9.7": py_9_7, "9.8": py_9_8, "9.9": py_9_9, "9.10": py_9_10,
    "9.11": py_9_11, "9.12": py_9_12, "9.13": py_9_13, "9.14": py_9_14, "9.15": py_9_15,
    "9.16": py_9_16, "9.17": py_9_17, "9.18": py_9_18, "9.19": py_9_19, "9.20": py_9_20,
    "9.21": py_9_21, "9.22": py_9_22, "9.23": py_9_23, "9.24": py_9_24, "9.25": py_9_25,
}
