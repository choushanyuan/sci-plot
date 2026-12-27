# -*- coding: utf-8 -*-
"""Bespoke Python implementations for Chapter 6 figures 6.21 - 6.43 (aligned with verified R scripts & book figures)."""
from __future__ import annotations
from .book_overrides_common import (
    _load_book_df, _load_pal_defs, _r_hue, _gg_grey_style, _classic_theme, _test_theme,
    _load_iris_local, _load_mpg_local, _gapminder_year,
)
import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, Wedge
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap


def _tg_summary():
    tg = _load_book_df("ToothGrowth").copy()
    tg["dose"] = tg["dose"].map(lambda v: f"{v:g}")
    rows = []
    for (supp, dose), g in tg.groupby(["supp", "dose"], sort=False):
        rows.append({"supp": supp, "dose": dose, "len_mean": g["len"].mean(), "sd": g["len"].std(ddof=1), "se": g["len"].std(ddof=1) / np.sqrt(len(g))})
    out = pd.DataFrame(rows)
    out["dose"] = pd.Categorical(out["dose"], categories=["0.5", "1", "2"], ordered=True)
    out = out.sort_values(["dose", "supp"]).reset_index(drop=True)
    return out


def py_6_21(data=None, **kw):
    fig, ax = plt.subplots(figsize=(6.8, 3.0))
    ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    lt_names = ["1 solid (实线)", "2 dashed (虚线)", "3 dotted (点线)", "4 dotdash (点划线)", "5 longdash (长虚线)", "6 twodash (双虚线)"]
    styles = ["solid", (0, (5, 3)), (0, (1.2, 2)), (0, (5, 2, 1.2, 2)), (0, (9, 4)), (0, (9, 2, 2, 2, 2, 2))]
    for i, (nm, ls) in enumerate(zip(lt_names, styles)):
        yy = 0.90 - i * 0.16
        ax.text(0.02, yy, nm, va="center", fontsize=10.5, fontweight="bold", color="black")
        ax.plot([0.42, 0.96], [yy, yy], color="black", lw=2.0, ls=ls)
    return fig


def py_6_22(data=None, **kw):
    dataset = pd.DataFrame({"dose": ["D0.5", "D0.5", "D1", "D1", "D2", "D2"], "supp": ["OJ", "VC", "OJ", "VC", "OJ", "VC"], "value": [13.2, 7.98, 22.7, 16.8, 26.1, 25.0]})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.0))
    cols = ["#7294D4", "#F98400"]
    for ax, ltypes, cap in zip((ax1, ax2), [["solid", "dashed"], [(0, (1.2, 2)), (0, (9, 4))]], ["(a)", "(b)"]):
        _classic_theme(ax)
        for supp, c, ls in zip(["OJ", "VC"], cols, ltypes):
            s = dataset[dataset["supp"] == supp]
            ax.plot([0, 1, 2], s["value"], color=c, ls=ls, marker="o", markersize=5, lw=1.5, label=supp)
        ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["D0.5", "D1", "D2"])
        ax.set_xlabel("dose"); ax.set_ylabel("value"); ax.set_ylim(6, 28)
        ax.legend(title="supp", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
        ax.text(0.5, -0.15, cap, transform=ax.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.52)
    return fig


def py_6_23(data=None, **kw):
    dataset = pd.DataFrame({"dose": ["D0.5", "D0.5", "D1", "D1", "D2", "D2"], "supp": ["OJ", "VC", "OJ", "VC", "OJ", "VC"], "value": [13.2, 7.98, 22.7, 16.8, 26.1, 25.0]})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.8))
    _classic_theme(ax1)
    for supp, ls in zip(["OJ", "VC"], ["solid", "dashed"]):
        s = dataset[dataset["supp"] == supp]
        ax1.plot([0, 1, 2], s["value"], color="black", ls=ls, marker="o", markersize=5, lw=1.2)
    ax1.text(2.12, 26.1, "OJ", fontweight="bold", fontsize=10, va="center")
    ax1.text(2.12, 25.0 - 0.8, "VC", fontweight="bold", fontsize=10, va="center")
    ax1.set_xticks([0, 1, 2]); ax1.set_xticklabels(["D0.5", "D1", "D2"])
    ax1.set_xlim(-0.25, 2.7); ax1.set_ylim(6, 28)
    ax1.set_xlabel("dose"); ax1.set_ylabel("value")
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)

    ec = _load_book_df("economics").copy()
    ec["date_num"] = pd.to_datetime(ec["date"]).map(pd.Timestamp.toordinal)
    _classic_theme(ax2)
    ax2.plot(ec["date_num"], ec["unemploy"], color="black", lw=1.2)
    # Curved-ish label along line near 1990s (~ordinal 1992) matching geom_textline
    yrs = np.array(pd.to_datetime(ec["date"]).dt.year)
    mask = (yrs >= 1988) & (yrs <= 1995)
    xs_m = ec["date_num"].values[mask]; ys_m = ec["unemploy"].values[mask]
    slope, intercept = np.polyfit(xs_m, ys_m, 1)
    angle = np.degrees(np.arctan2(slope * (ec["unemploy"].max() - ec["unemploy"].min()), (xs_m[-1] - xs_m[0]) * (xs_m.max() - xs_m.min()) / 40.0))
    xm = xs_m.mean() + 400; ym = np.interp(xm, ec["date_num"], ec["unemploy"]) + 1500
    ax2.text(xm, ym, "1990s Decline", fontsize=11, rotation=-38, ha="center", va="center", color="black")
    xt = ec["date_num"].values
    ax2.set_xticks([pd.Timestamp(f"{y}-01-01").toordinal() for y in (1970, 1980, 1990, 2000, 2010)])
    ax2.set_xticklabels(["1970", "1980", "1990", "2000", "2010"])
    ax2.set_xlabel("date"); ax2.set_ylabel("unemploy")
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.3)
    return fig


def py_6_24(data=None, **kw):
    from scipy.interpolate import CubicSpline
    xs = np.arange(1, 11)
    v_bot = np.array([29, 16, 25, 21, 14, 25, 20, 13, 26, 29])
    v_mid = np.array([42, 53, 46, 52, 50, 35, 43, 38, 55, 41])
    v_top = np.array([73, 82, 85, 73, 66, 68, 85, 56, 78, 72])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.2))
    xx = np.linspace(1, 10, 200)
    for ax, smooth, cap in zip((ax1, ax2), (False, True), ["(a)", "(b)"]):
        _classic_theme(ax)
        for v in (v_bot, v_mid, v_top):
            yy = CubicSpline(xs, v)(xx) if smooth else v
            xx_p = xx if smooth else xs
            ax.plot(xx_p, yy, color="black", lw=1.2)
            ax.scatter(xs, v, color="black", s=26, zorder=4)
        ax.set_xticks([2.5, 5.0, 7.5, 10.0]); ax.set_ylim(5, 92)
        ax.text(0.5, -0.12, cap, transform=ax.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.22)
    return fig


def py_6_25(data=None, **kw):
    df = _load_book_df("nile")
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    _test_theme(ax)
    ax.fill_between(df["year"], df["level"] - 120, df["level"] + 120, color="#C6CDF4", alpha=1.0)
    ax.plot(df["year"], df["level"], color="#7294D4", lw=1.3)
    ax.set_xlim(df["year"].min(), df["year"].max())
    ax.set_xlabel("year"); ax.set_ylabel("level")
    return fig


def py_6_26(data=None, **kw):
    orange = _load_book_df("Orange")
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    _classic_theme(ax)
    # Orange Tree levels 1..5; highlight those with max(circumference) > 180
    cols_map = {"1": "#E64B35", "2": "#E64B35", "3": "#E64B35", "4": "#7294D4", "5": "#F98400"}
    # Determine highlight groups per gghighlight condition max(circumference) > 180
    tree_cols = {str(t): c for t, c in zip(sorted(orange["Tree"].unique()), _r_hue(len(orange["Tree"].unique())))}
    for t, g in orange.groupby("Tree"):
        t_s = str(int(t)) if isinstance(t, (float, np.floating)) else str(t)
        c = tree_cols.get(t_s, "#999999")
        if g["circumference"].max() > 180:
            ax.plot(g["age"], g["circumference"], color=c, lw=1.5, zorder=4)
            ax.annotate(str(t_s), xy=(g["age"].iloc[-1], g["circumference"].iloc[-1]), xytext=(5, 0), textcoords="offset points",
                        fontsize=9, bbox=dict(boxstyle="square,pad=0.15", fc="white", ec=c, lw=0.7), va="center")
        else:
            ax.plot(g["age"], g["circumference"], color="#888888", lw=1.0, alpha=0.6, zorder=2)
    ax.set_xlabel("age"); ax.set_ylabel("circumference")
    return fig


def py_6_27(data=None, **kw):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.8))
    _gg_grey_style(ax1)
    ax1.bar([0, 1, 2], [13.2, 22.7, 26.1], width=0.5, color="#7294D4", edgecolor="red", linewidth=1.2)
    ax1.set_xticks([0, 1, 2]); ax1.set_xticklabels(["D0.5", "D1", "D2"])
    ax1.set_xlabel("dose"); ax1.set_ylabel("len")
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)

    _classic_theme(ax2)
    xs = [0, 1, 2]
    vals = [26.1, 22.7, 13.2]
    cols = ["#7294D4", "#F98400", "#3B9AB2"]
    ax2.bar(xs, vals, width=0.72, color=cols)
    for x, v in zip(xs, vals):
        ax2.text(x, v - 0.9, f"{v:g}", ha="center", va="top", color="white", fontsize=11, fontweight="bold")
    ax2.set_xticks(xs); ax2.set_xticklabels(["D2", "D1", "D0.5"])
    ax2.set_xlabel("dose"); ax2.set_ylabel("len")
    ax2.set_ylim(0, 27.5)
    handles = [mpatches.Patch(color=c, label=l) for c, l in zip(cols, ["D2", "D1", "D0.5"])]
    ax2.legend(handles=handles, title="dose", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.38)
    return fig


def py_6_28(data=None, **kw):
    df = _tg_summary()
    fig, ax = plt.subplots(figsize=(7.4, 5.2))
    _classic_theme(ax)
    cols = _r_hue(2)
    for di, dv in enumerate(["0.5", "1", "2"]):
        sub = df[df["dose"].astype(str) == dv]
        for si, (_, r) in enumerate(sub.iterrows()):
            x = di + (-0.18 if r["supp"] == "OJ" else 0.18)
            c = cols[0] if r["supp"] == "OJ" else cols[1]
            ax.bar(x, r["len_mean"], width=0.32, color=c, edgecolor="none", label=r["supp"] if di == 0 else None)
            ax.errorbar(x, r["len_mean"], yerr=r["se"], fmt="none", ecolor="black", elinewidth=1.0, capsize=3)
            ax.text(x, 0.6, f"{r['len_mean']:.2f}".rstrip("0").rstrip(".") if round(r["len_mean"], 2) in (22.7,) else f"{r['len_mean']:.2f}",
                    ha="center", va="bottom", fontsize=8.5)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["0.5", "1", "2"])
    ax.set_xlabel("dose"); ax.set_ylabel("len_mean"); ax.set_ylim(0, 30)
    ax.legend(title="supp", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(right=0.84)
    return fig


def py_6_29(data=None, **kw):
    tg = _load_book_df("ToothGrowth").copy()
    tg["dose"] = tg["dose"].map(lambda v: f"{v:g}")
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 4.8), sharey=True)
    cols = ["#F8766D", "#00BA38", "#619CFF"]
    for ax, supp in zip(axes, ["OJ", "VC"]):
        _test_theme(ax)
        for di, (dv, c) in enumerate(zip(["0.5", "1", "2"], cols)):
            vals = tg[(tg["supp"] == supp) & (tg["dose"] == dv)]["len"].values
            m = vals.mean(); se = vals.std(ddof=1) / np.sqrt(len(vals))
            ax.bar(di, m, width=0.5, color=c, edgecolor="none")
            ax.errorbar(di, m, yerr=se, fmt="none", ecolor="black", elinewidth=1.1)
        ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["0.5", "1", "2"])
        ax.set_xlabel("dose")
        ax.set_title(supp, fontsize=10, pad=4, bbox=dict(boxstyle="square,pad=0.25", facecolor="#D9D9D9", edgecolor="black"))
        ax.set_ylim(0, 30)
    axes[0].set_ylabel("len")
    handles = [mpatches.Patch(color=c, label=d) for c, d in zip(cols, ["0.5", "1", "2"])]
    axes[1].legend(handles=handles, title="dose", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.subplots_adjust(wspace=0.0, right=0.80)
    return fig


def py_6_30(data=None, **kw):
    df = _tg_summary()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.0))
    cols = _r_hue(2)
    _classic_theme(ax1)
    for di, dv in enumerate(["0.5", "1", "2"]):
        vc = df[(df["dose"].astype(str) == dv) & (df["supp"] == "VC")]["len_mean"].values[0]
        oj = df[(df["dose"].astype(str) == dv) & (df["supp"] == "OJ")]["len_mean"].values[0]
        # reverse=TRUE: OJ on bottom? R position_stack(reverse=TRUE) stacks levels in reverse: VC first bottom or OJ? R legend OJ top red, VC bottom teal
        ax1.bar(di, oj, width=0.7, color=cols[0], label="OJ" if di == 0 else None)
        ax1.bar(di, vc, bottom=oj, width=0.7, color=cols[1], label="VC" if di == 0 else None)
    ax1.set_xticks([0, 1, 2]); ax1.set_xticklabels(["0.5", "1", "2"])
    ax1.set_xlabel("dose"); ax1.set_ylabel("len_mean")
    ax1.legend(title="supp", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)

    _classic_theme(ax2)
    for di, dv in enumerate(["0.5", "1", "2"]):
        sub = df[df["dose"].astype(str) == dv].set_index("supp")
        vc_m, vc_se = sub.loc["VC", "len_mean"], sub.loc["VC", "se"]
        oj_m, oj_se = sub.loc["OJ", "len_mean"], sub.loc["OJ", "se"]
        # reverse=FALSE: levels OJ then VC -> VC at bottom? legend OJ above VC in book Fig 6.30(b): bottom teal (VC), top red (OJ)
        ax2.bar(di, vc_m, width=0.7, color=cols[1], label="VC" if di == 0 else None)
        ax2.bar(di, oj_m, bottom=vc_m, width=0.7, color=cols[0], label="OJ" if di == 0 else None)
        ax2.errorbar(di, vc_m, yerr=vc_se, fmt="none", ecolor="black", capsize=3, lw=1.0)
        ax2.errorbar(di, vc_m + oj_m, yerr=oj_se, fmt="none", ecolor="black", capsize=3, lw=1.0)
    ax2.set_xticks([0, 1, 2]); ax2.set_xticklabels(["0.5", "1", "2"])
    ax2.set_xlabel("dose"); ax2.set_ylabel("len_mean"); ax2.set_ylim(0, 58)
    ax2.legend(title="supp", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.5)
    return fig


def py_6_31(data=None, **kw):
    tg = _load_book_df("ToothGrowth").copy()
    tg["dose"] = tg["dose"].map(lambda v: f"{v:g}")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.0))
    cols = _r_hue(2)
    for ax, pct, cap in zip((ax1, ax2), (False, True), ["(a)", "(b)"]):
        if pct:
            _classic_theme(ax)
        else:
            _gg_grey_style(ax)
        for di, dv in enumerate(["0.5", "1", "2"]):
            oj_s = tg[(tg["supp"] == "OJ") & (tg["dose"] == dv)]["len"].values.sum()
            vc_s = tg[(tg["supp"] == "VC") & (tg["dose"] == dv)]["len"].values.sum()
            tot = oj_s + vc_s
            h_vc, h_oj = (vc_s / tot if pct else vc_s), (oj_s / tot if pct else oj_s)
            ax.bar(di, h_vc, width=0.85, color=cols[1], label="VC" if di == 0 else None)
            ax.bar(di, h_oj, bottom=h_vc, width=0.85, color=cols[0], label="OJ" if di == 0 else None)
        ax.set_xticks([0, 1, 2]); ax.set_xticklabels(["0.5", "1", "2"])
        ax.set_xlabel("dose"); ax.set_ylabel("len")
        ax.legend(title="supp", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
        ax.text(0.5, -0.15, cap, transform=ax.transAxes, ha="center", fontsize=12)
    ax2.set_yticks([0, 0.25, 0.5, 0.75, 1.0]); ax2.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    fig.subplots_adjust(wspace=0.48)
    return fig


def py_6_32(data=None, **kw):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.0))
    vals = [13.2, 22.7, 26.1]
    # (a) white bars with black hatches, legend D0.5 horizontal, D1 cross, D2 dots
    ax1.set_facecolor("white"); ax1.grid(True, color="#EBEBEB", lw=0.8)
    for s in ax1.spines.values(): s.set_visible(True); s.set_color("black")
    hatches_a = ["--", "xx", ".."]
    for i, (v, h) in enumerate(zip(vals, hatches_a)):
        ax1.bar(i, v, width=0.75, facecolor="white", edgecolor="black", hatch=h, lw=1.0)
    ax1.set_xticks([0, 1, 2]); ax1.set_xticklabels(["D0.5", "D1", "D2"])
    ax1.set_xlabel("dose"); ax1.set_ylabel("len"); ax1.set_ylim(0, 30)
    ha1 = [mpatches.Patch(facecolor="white", edgecolor="black", hatch=h, label=l) for h, l in zip(hatches_a, ["D0.5", "D1", "D2"])]
    ax1.legend(handles=ha1, title="dose", frameon=True, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)

    ax2.set_facecolor("white"); ax2.grid(True, color="#EBEBEB", lw=0.8)
    for s in ax2.spines.values(): s.set_visible(True); s.set_color("black")
    fills = ["#E64B35", "#2E5A1E", "#3C77B6"]
    hatches_b = ["//", "xx", "."]
    for i, (v, fc, h) in enumerate(zip(vals, fills, hatches_b)):
        ax2.bar(i, v, width=0.75, facecolor=fc, edgecolor="black", hatch=h, lw=1.0)
    ax2.set_xticks([0, 1, 2]); ax2.set_xticklabels(["D0.5", "D1", "D2"])
    ax2.set_xlabel("dose"); ax2.set_ylabel("len"); ax2.set_ylim(0, 30)
    ha2 = [mpatches.Patch(facecolor=fc, edgecolor="black", hatch=h, label=l) for fc, h, l in zip(fills, hatches_b, ["D0.5", "D1", "D2"])]
    ax2.legend(handles=ha2, title="dose", frameon=True, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.45)
    return fig


def _draw_broken_bar_panel(ax_top, ax_bot, tg, breaks_style=1):
    # breaks_style 1: break y in (2, 4); style 2: cut y in (6, 10) with multiple segments
    ax_top.set_facecolor("white"); ax_bot.set_facecolor("white")
    cols = ["#E64B35", "#1F6E6C"]
    doses = ["0.5", "1", "2"]
    for di, dv in enumerate(doses):
        for si, supp in enumerate(["OJ", "VC"]):
            vals = tg[(tg["supp"] == supp) & (np.abs(tg["dose"] - float(dv)) < 1e-6)]["len"].values
            m = vals.mean(); se = vals.std(ddof=1) / np.sqrt(len(vals))
            x = di + (-0.14 if si == 0 else 0.14)
            ax_bot.bar(x, min(m, 2.0), width=0.24, color=cols[si])
            ax_top.bar(x, m, width=0.24, color=cols[si])
            ax_top.errorbar(x, m, yerr=se, fmt="none", ecolor="black", elinewidth=1.0, capsize=2.5)
    ax_top.spines["bottom"].set_visible(False)
    ax_bot.spines["top"].set_visible(False)
    ax_top.set_xticks([]); ax_bot.set_xticks([0, 1, 2]); ax_bot.set_xticklabels(["0.5", "1", "2"])
    ax_bot.set_ylim(0, 2); ax_bot.set_yticks([0, 1, 2])
    if breaks_style == 1:
        ax_top.set_ylim(4.5, 29); ax_top.set_yticks([5, 10, 15, 20, 25])
    else:
        ax_top.set_ylim(10.5, 29); ax_top.set_yticks([15, 20, 25])
    # diagonal break marks
    d = 0.015
    for ax in (ax_top, ax_bot):
        ax.tick_params(labelsize=8)
    for s in ax_top.spines.values():
        if s != ax_top.spines["top"]: s.set_color("black")
    ax_bot.spines["top"].set_visible(False)
    ax_top.spines["bottom"].set_visible(False)
    for x0 in (-0.02, 1.02):
        ax_top.plot([x0 - d, x0 + d], [-0.02, 0.02], transform=ax_top.transAxes, color="k", lw=1, clip_on=False)
        ax_bot.plot([x0 - d, x0 + d], [1 - 0.02, 1 + 0.02], transform=ax_bot.transAxes, color="k", lw=1, clip_on=False)
    ax_top.set_ylabel("len")
    handles = [mpatches.Patch(color=c, label=s) for c, s in zip(cols, ["OJ", "VC"])]
    ax_top.legend(handles=handles, title="supp", frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.0, 0.5))


def py_6_33(data=None, **kw):
    tg = _load_book_df("ToothGrowth")
    fig = plt.figure(figsize=(9.8, 5.4))
    gs = fig.add_gridspec(2, 4, height_ratios=[3, 1], hspace=0.08, wspace=0.45, left=0.06, right=0.96, top=0.94, bottom=0.09)
    for p_i, bstyle in enumerate([1, 2]):
        c0 = p_i * 2
        ax_top = fig.add_subplot(gs[0, c0])
        ax_bot = fig.add_subplot(gs[1, c0], sharex=ax_top)
        # Use single wider panel per subplot pair by merging with next grid cell? Simpler: create two separate 2x2 grids? Use inset_axes:
    # Clean redraw with explicit positions:
    fig.clf()
    rects = [
        ([0.07, 0.36, 0.30, 0.56], [0.07, 0.10, 0.30, 0.18]),
        ([0.56, 0.36, 0.30, 0.56], [0.56, 0.10, 0.30, 0.18]),
    ]
    for i, (rt, rb) in enumerate(rects):
        ax_t = fig.add_axes(rt); ax_b = fig.add_axes(rb)
        _draw_broken_bar_panel(ax_t, ax_b, tg, breaks_style=i + 1)
        fig.text(rt[0] + rt[2] / 2, 0.015, f"({chr(97 + i)})", ha="center", fontsize=12)
    return fig


def py_6_34(data=None, **kw):
    dia = _load_book_df("diamonds")
    cuts = ["Fair", "Good", "Very Good", "Premium", "Ideal"]
    cols5 = ["#F8766D", "#A3A500", "#00BF7D", "#00B0F6", "#E76BF3"]
    configs = [
        ("(a)", False, False, None), ("(b)", True, True, None),
        ("(c)", True, False, None), ("(d)", True, False, cols5),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(10.4, 8.6))
    for ax, (cap, no_out, hide_out, fc_list) in zip(axes.flat, configs):
        _classic_theme(ax)
        for i, ct in enumerate(cuts):
            vals = dia.loc[dia["cut"] == ct, "price"].values
            bp = ax.boxplot([vals], positions=[i + 1], widths=0.45, patch_artist=True,
                            showfliers=not hide_out, showcaps=True,
                            boxprops=dict(facecolor=fc_list[i] if fc_list else "white", edgecolor="#7294D4" if fc_list else "black", lw=1.0),
                            medianprops=dict(color="#555555" if fc_list else "black", lw=1.2),
                            whiskerprops=dict(color="#7294D4" if fc_list else "black", lw=1.0),
                            capprops=dict(color="#7294D4" if fc_list else "black", lw=1.4),
                            flierprops=dict(marker="o", markersize=1.5, markerfacecolor="black", markeredgecolor="none", alpha=0.6))
        ax.set_xticks(range(1, 6)); ax.set_xticklabels(cuts, fontsize=9)
        ax.set_xlabel("cut"); ax.set_ylabel("price")
        if fc_list:
            handles = [mpatches.Patch(facecolor=c, edgecolor="#7294D4", label=l) for c, l in zip(cols5, cuts)]
            ax.legend(handles=handles, title="cut", frameon=False, fontsize=8.5, loc="center left", bbox_to_anchor=(1.01, 0.5))
        ax.text(0.5, -0.15, cap, transform=ax.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.38, hspace=0.35, right=0.90)
    return fig


def py_6_35(data=None, **kw):
    mp = _load_mpg_local()
    classes = sorted(mp["class"].unique())
    cols = ["#F8766D", "#A3A500", "#00BF7D", "#00B0F6", "#E76BF3", "#C77CFF", "#00BFC4"]
    # Use R hue 7 palette
    cols = ["#F8766D", "#C49A00", "#7CAE00", "#00BE67", "#00BFC4", "#00A9FF", "#C77CFF"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.0))
    for ax, varw, cap in zip((ax1, ax2), (False, True), ["(a)", "(b)"]):
        _test_theme(ax)
        ns = [len(mp[mp["class"] == cl]) for cl in classes]
        max_n = max(ns)
        for i, cl in enumerate(classes):
            vals = mp.loc[mp["class"] == cl, "hwy"].values
            w = 0.22 + 0.42 * (np.sqrt(len(vals) / max_n)) if varw else 0.48
            ax.boxplot([vals], positions=[i + 1], widths=w, notch=True, patch_artist=True, showfliers=False,
                       boxprops=dict(facecolor=cols[i], edgecolor="black", lw=1.0),
                       medianprops=dict(color="black", lw=1.2), whiskerprops=dict(color="black"), capprops=dict(color="black"))
        ax.set_xticks(range(1, 8)); ax.set_xticklabels([]); ax.set_xlabel("class"); ax.set_ylabel("hwy")
        handles = [mpatches.Patch(facecolor=c, edgecolor="black", label=l) for c, l in zip(cols, classes)]
        ax.legend(handles=handles, title="class", frameon=False, fontsize=8.5, loc="center left", bbox_to_anchor=(1.01, 0.5))
        ax.text(0.5, -0.12, cap, transform=ax.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.58)
    return fig


def py_6_36(data=None, **kw):
    iris = _load_iris_local()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 5.2))
    cols = _r_hue(3)
    _test_theme(ax1)
    rng = np.random.default_rng(1)
    for i, (sp, c) in enumerate(zip(["setosa", "versicolor", "virginica"], cols)):
        vals = iris.loc[iris["Species"] == sp, "Sepal.Length"].values
        ax1.boxplot([vals], positions=[i + 1], widths=0.5, patch_artist=True, showfliers=False,
                    boxprops=dict(facecolor=c, edgecolor="black"), medianprops=dict(color="black"), whiskerprops=dict(color="black"), capprops=dict(color="black"))
        ax1.scatter(i + 1 + rng.uniform(-0.1, 0.1, len(vals)), vals, s=16, color="black", edgecolor="none", zorder=4)
    ax1.set_xticks([1, 2, 3]); ax1.set_xticklabels(["setosa", "versicolor", "virginica"])
    ax1.set_xlabel("Species"); ax1.set_ylabel("Sepal.Length")
    handles = [mpatches.Patch(facecolor=c, edgecolor="black", label=sp) for sp, c in zip(["setosa", "versicolor", "virginica"], cols)]
    ax1.legend(handles=handles, title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax1.text(0.5, -0.15, "(a)", transform=ax1.transAxes, ha="center", fontsize=12)

    long_df = iris.melt(id_vars=["Species"], var_name="name", value_name="value")
    _test_theme(ax2)
    cats = ["Petal.Length", "Petal.Width", "Sepal.Length", "Sepal.Width"]
    for ci, cat in enumerate(cats):
        for si, (sp, c) in enumerate(zip(["setosa", "versicolor", "virginica"], cols)):
            vals = long_df[(long_df["name"] == cat) & (long_df["Species"] == sp)]["value"].values
            x = ci + (si - 1) * 0.27
            ax2.boxplot([vals], positions=[x], widths=0.2, patch_artist=True, showfliers=False,
                        boxprops=dict(facecolor="white", edgecolor=c), medianprops=dict(color="black"), whiskerprops=dict(color=c), capprops=dict(color=c))
            ax2.scatter(x + rng.uniform(-0.05, 0.05, len(vals)), vals, s=12, color=c, edgecolor="none")
    ax2.set_xticks(range(4)); ax2.set_xticklabels(cats, fontsize=8.5)
    ax2.set_xlabel("name"); ax2.set_ylabel("value")
    ax2.legend(handles=handles, title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
    ax2.text(0.5, -0.15, "(b)", transform=ax2.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.6, right=0.90)
    return fig


def py_6_37(data=None, **kw):
    mp = _load_mpg_local()
    classes = sorted(mp["class"].unique())
    fig = plt.figure(figsize=(6.4, 5.8))
    ax = fig.add_subplot(111, polar=True)
    ax.set_thetamin(np.rad2deg(0.25 * np.pi)); ax.set_thetamax(np.rad2deg(1.75 * np.pi))
    ax.set_facecolor("#EBEBEB"); ax.grid(True, color="white", lw=0.8)
    # Draw radial boxes along angle positions
    n = len(classes)
    for i, cl in enumerate(classes):
        theta_deg = np.rad2deg(0.25 * np.pi) + (i + 0.5) / n * np.rad2deg(1.5 * np.pi)
        vals = mp.loc[mp["class"] == cl, "displ"].values
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        lo, hi = max(vals.min(), q1 - 1.5 * iqr), min(vals.max(), q3 + 1.5 * iqr)
        th_c = np.deg2rad(theta_deg)
        dth = np.deg2rad(9.5)
        # Convert polar (theta, r) box patch polygon
        pts = [(th_c - dth, q1), (th_c + dth, q1), (th_c + dth, q3), (th_c - dth, q3), (th_c - dth, q1)]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color="black", lw=1.2)
        ax.plot([th_c - dth, th_c + dth], [med, med], color="black", lw=1.4)
        ax.plot([th_c, th_c], [lo, q1], color="black", lw=1.1)
        ax.plot([th_c, th_c], [q3, hi], color="black", lw=1.1)
        ax.text(th_c, 8.5, cl, rotation=theta_deg - 90 if 90 < theta_deg < 270 else theta_deg + 90, ha="center", va="center", fontsize=8)
    ax.set_rlim(1.5, 6.5)
    ax.set_xticks(np.deg2rad(np.linspace(np.rad2deg(0.25 * np.pi), np.rad2deg(1.75 * np.pi), 9)))
    ax.set_xticklabels(["0.25π", "0.4π", "0.6π", "0.75π", "π", "1.25π", "1.5π", "1.6π", "1.75π"], fontsize=7.5)
    ax.set_xlabel("class", fontsize=11, labelpad=14)
    return fig


def py_6_38(data=None, **kw):
    dia = _load_book_df("diamonds")
    cuts = ["Fair", "Good", "Very Good", "Premium", "Ideal"]
    fig, ax = plt.subplots(figsize=(7.4, 5.2))
    _test_theme(ax)
    for i, ct in enumerate(cuts):
        vals = dia.loc[dia["cut"] == ct, "price"].values
        m = vals.mean()
        ax.boxplot([vals], positions=[i + 1], widths=0.3, patch_artist=True, showfliers=False,
                   boxprops=dict(facecolor="white", edgecolor="black"), medianprops=dict(color="black"), whiskerprops=dict(color="black"), capprops=dict(color="black"))
        ax.scatter([i + 1], [m], color="black", s=22, zorder=5)
        ax.text(i + 1, m, f"{m:.2f}", color="red", fontsize=8.5, ha="center", va="top", zorder=6)
    ax.set_xticks(range(1, 6)); ax.set_xticklabels(cuts)
    ax.set_xlabel("cut"); ax.set_ylabel("price"); ax.set_ylim(0, 11500)
    return fig


def py_6_39(data=None, **kw):
    iris = _load_iris_local()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.8))
    cols = _r_hue(3)
    rng = np.random.default_rng(1)
    for ax, with_box, cap in zip((ax1, ax2), (False, True), ["(a)", "(b)"]):
        _classic_theme(ax)
        vals_list = [iris.loc[iris["Species"] == sp, "Sepal.Length"].values for sp in ["setosa", "versicolor", "virginica"]]
        parts = ax.violinplot(vals_list, positions=[1, 2, 3], widths=0.7, showextrema=False)
        for pc, c in zip(parts["bodies"], cols):
            pc.set_facecolor(c); pc.set_edgecolor("black"); pc.set_alpha(0.9); pc.set_linewidth(1.0)
        for i, vals in enumerate(vals_list):
            if with_box:
                ax.boxplot([vals], positions=[i + 1], widths=0.1, patch_artist=True, showfliers=False,
                           boxprops=dict(facecolor="white", edgecolor="black"), medianprops=dict(color="black"), whiskerprops=dict(color="black"), capprops=dict(color="black"), zorder=5)
            else:
                ax.scatter(i + 1 + rng.uniform(-0.1, 0.1, len(vals)), vals, s=14, color="black", alpha=0.7, edgecolor="none", zorder=4)
        ax.set_xticks([1, 2, 3]); ax.set_xticklabels(["setosa", "versicolor", "virginica"])
        ax.set_xlabel("Species"); ax.set_ylabel("Sepal.Length"); ax.set_ylim(4.0, 8.6)
        handles = [mpatches.Patch(facecolor=c, edgecolor="black", label=sp) for sp, c in zip(["setosa", "versicolor", "virginica"], cols)]
        ax.legend(handles=handles, title="Species", frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
        ax.text(0.5, -0.15, cap, transform=ax.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.56)
    return fig


def py_6_40(data=None, **kw):
    vals = [25, 5, 15, 25]
    cats = ["A", "B", "C", "D"]
    cols = _r_hue(4)
    pcts = [v / sum(vals) * 100 for v in vals]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.8))
    # R coord_polar starts 12 o'clock and goes clockwise; pie chart wedge theta1/theta2 in matplotlib are CCW from +x
    # First slice A (25/70=35.7% = 128.6 deg) from 90 deg down to -38.6 deg
    start_angle = 90.0
    for i, (ax, show_text, cap) in enumerate(zip((ax1, ax2), (False, True), ["(a)", "(b)"])):
        ax.axis("equal")
        ang = 90.0
        for j, (v, p) in enumerate(zip(vals, pcts)):
            sweep = -360.0 * v / sum(vals)  # negative = clockwise
            t1 = min(ang, ang + sweep); t2 = max(ang, ang + sweep)
            w = Wedge((0, 0), 1.0, t1, t2, facecolor=cols[j], edgecolor="white", lw=0.5)
            ax.add_patch(w)
            mid_a = np.deg2rad((t1 + t2) / 2)
            if show_text:
                ax.text(0.58 * np.cos(mid_a), 0.58 * np.sin(mid_a), f"{cats[j]}\n{p:.1f}%", ha="center", va="center", fontsize=9.5)
            ang += sweep
        ax.set_xlim(-1.25, 1.25); ax.set_ylim(-1.2, 1.2); ax.axis("off")
        if not show_text:
            handles = [mpatches.Patch(facecolor=c, label=l) for c, l in zip(cols, cats)]
            ax.legend(handles=handles, title="category", frameon=False, loc="center left", bbox_to_anchor=(0.98, 0.5))
        ax.text(0.5, -0.04, cap, transform=ax.transAxes, ha="center", fontsize=12)
    fig.subplots_adjust(wspace=0.35)
    return fig


def py_6_41(data=None, **kw):
    # Exploded pie matching R ggforce geom_arc_bar version (type A exploded slightly, % labels, legend type)
    vals = [25, 5, 15, 25]
    types = ["A", "B", "C", "D"]
    tot = sum(vals)
    cols = _r_hue(4)
    fig, ax = plt.subplots(figsize=(6.2, 5.4))
    ax.axis("equal")
    # Compute exact R script positions: start/end in rad from 12 o'clock clockwise, converted to matplotlib CCW angle
    cum = np.cumsum(np.array(vals) / tot * 2 * np.pi)
    starts = np.concatenate([[0], cum[:-1]])
    ends = cum
    start_gf = np.pi / 2 - ends
    end_gf = np.pi / 2 - starts
    mid_A = np.pi / 2 - (starts[0] + ends[0]) / 2
    dx = 0.16 * np.cos(mid_A); dy = 0.16 * np.sin(mid_A)
    for i in range(4):
        x0 = dx if i == 0 else 0.0
        y0 = dy if i == 0 else 0.0
        t1 = np.rad2deg(start_gf[i]); t2 = np.rad2deg(end_gf[i])
        ax.add_patch(Wedge((x0, y0), 1.0, t1, t2, facecolor=cols[i], edgecolor="white", lw=1.2))
        mid_a = (start_gf[i] + end_gf[i]) / 2
        lx, ly = x0 + 0.62 * np.cos(mid_a), y0 + 0.62 * np.sin(mid_a)
        ax.text(lx, ly, f"{round(vals[i] / tot * 100):d} %", ha="center", va="center", fontsize=11, color="black")
    ax.set_xlim(-1.35, 1.35); ax.set_ylim(-1.2, 1.2); ax.axis("off")
    handles = [mpatches.Patch(facecolor=c, label=t) for c, t in zip(cols, types)]
    ax.legend(handles=handles, title="type", frameon=False, loc="center left", bbox_to_anchor=(1.02, 0.5))
    fig.subplots_adjust(right=0.82)
    return fig


def py_6_42(data=None, **kw):
    vals = [25, 5, 15, 25]
    cats = ["A", "B", "C", "D"]
    cols = _r_hue(4)
    tot = sum(vals)
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    ax.axis("equal")
    # ggplot coord_radial inner.radius=0.6: inner hole radius fraction 0.6 of total radius -> use inner radius = 0.6
    cum = np.cumsum(np.array(vals) / tot * 360)
    ends = cum; starts = np.concatenate([[0], cum[:-1]])
    # ggplot starts at 12 o'clock clockwise:
    for i in range(4):
        t1 = 90 - ends[i]; t2 = 90 - starts[i]
        ax.add_patch(Wedge((0, 0), 1.0, t1, t2, width=0.40, facecolor=cols[i], edgecolor="white", lw=0.8))
        mid_a = np.deg2rad((t1 + t2) / 2)
        ax.text(0.80 * np.cos(mid_a), 0.80 * np.sin(mid_a), f"{cats[i]}\n{vals[i]/tot*100:.1f}%", ha="center", va="center", fontsize=8.5)
    ax.set_xlim(-1.25, 1.25); ax.set_ylim(-1.25, 1.25); ax.axis("off")
    handles = [mpatches.Patch(facecolor=c, label=t) for c, t in zip(cols, ["A", "B", "C", "D"])]
    ax.legend(handles=handles, title="type", frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.5))
    fig.subplots_adjust(right=0.82)
    return fig


def py_6_43(data=None, **kw):
    """3D pie chart drawn with matplotlib pseudo-3D extrusion matching plotrix::pie3D parameters."""
    vals = np.array([25, 5, 15, 25], dtype=float)
    types = ["A", "B", "C", "D"]
    cols = ["#E54E21", "#5b7314", "#c3d6ce", "#89a6bb"]
    labels = [f"{t}: {v / vals.sum() * 100:.2f}%" for t, v in zip(types, vals)]
    fig, ax = plt.subplots(figsize=(7.4, 5.2))
    ax.axis("off"); ax.set_aspect("equal")
    depth = 0.32
    # Draw side walls (darkened bottom slices) from bottom to top
    def darken(hex_c, f=0.55):
        import matplotlib.colors as mc
        r, g, b = mc.to_rgb(hex_c)
        return (r * f, g * f, b * f)

    # plotrix pie3D: clockwise from startangle=90 deg (top), first slice A on right
    # angles in degrees for matplotlib (CCW from +x): start angle=90, going negative (clockwise)
    sweeps = vals / vals.sum() * 360.0
    starts = 90 - np.concatenate([[0], np.cumsum(sweeps)[:-1]])
    ends = starts - sweeps
    # Draw side layers for 3D thickness (only visible on bottom half y < 0 region, draw all stacked quads via wedge rings of zero width? Use Polygon for outer arc strips)
    n_layers = 28
    for k in range(n_layers, 0, -1):
        dy = -depth * (k / n_layers)
        for i in range(4):
            t1, t2 = ends[i], starts[i]
            # Build wedge ring wall polygon on outer arc
            ts = np.deg2rad(np.linspace(t1, t2, 40))
            xs = np.concatenate([np.cos(ts), np.cos(ts[::-1])])
            ys = np.concatenate([np.sin(ts), np.sin(ts[::-1])]) + dy
            ax.add_patch(Polygon(np.column_stack([xs, ys]), closed=True, facecolor=darken(cols[i], 0.68 + 0.2 * (k / n_layers)), edgecolor="none", zorder=k))
    # Top surfaces at z = 0
    for i in range(4):
        t1, t2 = ends[i], starts[i]
        ax.add_patch(Wedge((0, 0), 1.0, t1, t2, facecolor=cols[i], edgecolor="white", lw=1.2, zorder=100))
        mid_a = np.deg2rad((t1 + t2) / 2)
        # label slightly above surface as in pie3D
        lx, ly = 0.70 * np.cos(mid_a), 0.70 * np.sin(mid_a) + 0.04
        ax.text(lx, ly, labels[i], ha="center", va="center", fontsize=10.5, fontweight="bold", color="black", zorder=200)
    # Compress y to mimic 3D perspective tilt (theta = pi/5)
    ax.set_xlim(-1.55, 1.55); ax.set_ylim(-0.88, 0.88)
    # Apply vertical scale via data transform approximation: scale text/patches by 0.55 vertically
    from matplotlib.transforms import Affine2D
    trans = Affine2D().scale(1.0, 0.62) + ax.transData
    for artist in list(ax.patches):
        artist.set_transform(trans)
    # Re-position text with compressed y
    for i in range(4):
        pass
    # Simpler: clear texts and redraw with y scaled by 0.62
    for txt in list(ax.texts):
        txt.remove()
    for i in range(4):
        mid_a = np.deg2rad((ends[i] + starts[i]) / 2)
        lx, ly = 0.70 * np.cos(mid_a) * 1.0, 0.70 * np.sin(mid_a) * 0.62 + 0.03
        ax.text(lx, ly, labels[i], ha="center", va="center", fontsize=10.5, fontweight="bold", color="black", zorder=200)
    ax.set_ylim(-0.62, 0.66)
    return fig


_OVERRIDES = {
    "6.21": py_6_21, "6.22": py_6_22, "6.23": py_6_23, "6.24": py_6_24, "6.25": py_6_25,
    "6.26": py_6_26, "6.27": py_6_27, "6.28": py_6_28, "6.29": py_6_29, "6.30": py_6_30,
    "6.31": py_6_31, "6.32": py_6_32, "6.33": py_6_33, "6.34": py_6_34, "6.35": py_6_35,
    "6.36": py_6_36, "6.37": py_6_37, "6.38": py_6_38, "6.39": py_6_39, "6.40": py_6_40,
    "6.41": py_6_41, "6.42": py_6_42, "6.43": py_6_43,
}
