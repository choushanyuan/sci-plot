# -*- coding: utf-8 -*-
"""Optional R / ggplot2 bridge for sci-plot.

Design:
  - Primary engine of sci-plot is Python/matplotlib (works everywhere without R).
  - This bridge exports:
      1) plot_data.csv: plot-ready tidy data with STANDARD column names (x, y, group, label, ...) so R code never breaks on non-ASCII column names.
      2) figure.R: clean, self-contained, tested ggplot2 script (compatible with ggplot2 3.3+; uses size rather than linewidth for broad compatibility).
  - If Rscript is installed locally, `run_r_script()` executes it to produce a native ggplot2 PDF.
  - If Rscript is NOT installed (e.g., typical Windows PC), it gracefully returns executed=False with clear guidance,
    without affecting any Python functionality.
  - Also reports the original book figure's R `packages` and `geoms` for cross-referencing with the textbook.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from . import common as C, book_map, registry, palettes as P

# Standard ggplot2 theme used across templates
_R_THEME = """
theme_set(theme_bw(base_size = 11))
theme_update(panel.grid.minor = element_blank(),
             panel.grid.major = element_line(colour = "#EEEEEE", size = 0.4),
             axis.text = element_text(colour = "#222222"),
             legend.title = element_text(size = 9))
"""

# Palette colors in R vector form (standard hex strings -> works without extra palette packages!)
# Templates inject `pal <- c("...","...")` explicitly, so NO need for ggsci / RColorBrewer installation.

# Each template entry: dict of:
#   - cols: list of standard columns to export from kwargs / role inference
#   - packages: extra R packages needed (beyond ggplot2)
#   - code: ggplot2 body using `df` with standard columns (x, y, group, label, lower, upper, hr, pvalue)
_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "box_basic": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = factor(x), y = as.numeric(y), fill = factor(x))) +\n  geom_boxplot(width = 0.62, outlier.alpha = 0.4, color = "#333333") +\n  scale_fill_manual(values = pal) +\n  labs(x = "x", y = "y") +\n  theme(legend.position = "none") + theme_bw(base_size = 11)'},
    "box_signif": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = factor(x), y = as.numeric(y), fill = factor(x))) +\n  geom_boxplot(width = 0.6, outlier.shape = NA, color = "#333333") +\n  geom_jitter(width = 0.12, size = 1.2, alpha = 0.5, color = "#444444") +\n  scale_fill_manual(values = pal) +\n  labs(x = "x", y = "y") +\n  theme_bw(base_size = 11) + theme(legend.position = "none")'},
    "ttest_plot": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = factor(x), y = as.numeric(y), fill = factor(x))) +\n  geom_boxplot(width = 0.55, outlier.shape = NA, color = "#333333") +\n  geom_jitter(width = 0.1, size = 1.4, alpha = 0.6) +\n  scale_fill_manual(values = pal) +\n  stat_compare_means(method = "wilcox.test", label.y = max(df$y, na.rm = TRUE) * 1.1) +\n  labs(x = "x", y = "y") +\n  theme_bw(base_size = 11) + theme(legend.position = "none")', "packages": ["ggpubr"]},
    "anova_plot": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = factor(x), y = as.numeric(y), fill = factor(x))) +\n  geom_boxplot(width = 0.58, outlier.shape = NA) +\n  geom_jitter(width = 0.1, size = 1.1, alpha = 0.5) +\n  scale_fill_manual(values = pal) +\n  labs(x = "x", y = "y") +\n  theme_bw(base_size = 11) + theme(legend.position = "none")'},
    "violin_basic": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = factor(x), y = as.numeric(y), fill = factor(x))) +\n  geom_violin(trim = FALSE, alpha = 0.8, color = "#333333") +\n  geom_boxplot(width = 0.15, fill = "white", outlier.shape = NA) +\n  scale_fill_manual(values = pal) +\n  labs(x = "x", y = "y") +\n  theme_bw(base_size = 11) + theme(legend.position = "none")'},
    "raincloud_plot": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = factor(x), y = as.numeric(y), fill = factor(x))) +\n  geom_violin(trim = TRUE, alpha = 0.55, color = NA) +\n  geom_boxplot(width = 0.18, outlier.shape = NA, color = "#333333") +\n  geom_point(position = position_jitter(width = 0.12), size = 1, alpha = 0.4) +\n  scale_fill_manual(values = pal) +\n  labs(x = "x", y = "y") +\n  theme_bw(base_size = 11) + theme(legend.position = "none")'},
    "scatter_base": {"cols": ["x", "y", "group"], "optional": ["group"], "code": 'ggplot(df, aes(x = as.numeric(x), y = as.numeric(y), color = factor(group))) +\n  geom_point(size = 2, alpha = 0.8) +\n  scale_color_manual(values = pal) +\n  labs(x = "x", y = "y", color = "group") +\n  theme_bw(base_size = 11)'},
    "scatter_fit": {"cols": ["x", "y", "group"], "optional": ["group"], "code": 'if ("group" %in% names(df) && !all(is.na(df$group))) {\n  p <- ggplot(df, aes(x = as.numeric(x), y = as.numeric(y), color = factor(group), fill = factor(group))) +\n    geom_point(size = 1.8, alpha = 0.7) + geom_smooth(method = "lm", se = TRUE, size = 0.8) +\n    scale_color_manual(values = pal) + scale_fill_manual(values = pal) + theme_bw(base_size = 11)\n} else {\n  p <- ggplot(df, aes(x = as.numeric(x), y = as.numeric(y))) +\n    geom_point(size = 1.8, alpha = 0.7, color = "#3B6FB6") + geom_smooth(method = "lm", color = "#D1495B", se = TRUE) + theme_bw(base_size = 11)\n}\nprint(p)'},
    "line_base": {"cols": ["x", "y", "group"], "optional": ["group"], "code": 'ggplot(df, aes(x = x, y = as.numeric(y), group = factor(group), color = factor(group))) +\n  geom_line(size = 0.8) + geom_point(size = 1.5) +\n  scale_color_manual(values = pal) + labs(x = "x", y = "y") + theme_bw(base_size = 11)'},
    "bar_basic": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = factor(x), y = as.numeric(y), fill = factor(x))) +\n  geom_col(width = 0.65) + scale_fill_manual(values = pal) +\n  labs(x = "x", y = "y") + theme_bw(base_size = 11) + theme(legend.position = "none")'},
    "bar_grouped": {"cols": ["x", "y", "group"], "code": 'ggplot(df, aes(x = factor(x), y = as.numeric(y), fill = factor(group))) +\n  geom_col(position = position_dodge(width = 0.75), width = 0.65) +\n  scale_fill_manual(values = pal) + labs(x = "x", y = "y", fill = "group") + theme_bw(base_size = 11)'},
    "diverging_bar": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = reorder(factor(x), as.numeric(y)), y = as.numeric(y))) +\n  geom_col(aes(fill = as.numeric(y) >= 0), width = 0.7) + coord_flip() +\n  scale_fill_manual(values = c("TRUE" = "#E64B35", "FALSE" = "#3C5488")) +\n  labs(x = NULL, y = "y") + theme_bw(base_size = 11) + theme(legend.position = "none")'},
    "lollipop_plot": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = reorder(factor(x), as.numeric(y)), y = as.numeric(y))) +\n  geom_segment(aes(xend = reorder(factor(x), as.numeric(y)), yend = 0), color = "#3C5488", size = 0.6) +\n  geom_point(size = 2.5, color = "#E64B35") + coord_flip() +\n  labs(x = NULL, y = "y") + theme_bw(base_size = 11)'},
    "histogram_plot": {"cols": ["x"], "code": 'ggplot(df, aes(x = as.numeric(x))) +\n  geom_histogram(bins = 30, fill = "#3B6FB6", color = "white", alpha = 0.85) +\n  labs(x = "x", y = "count") + theme_bw(base_size = 11)'},
    "density_plot": {"cols": ["x", "group"], "optional": ["group"], "code": 'ggplot(df, aes(x = as.numeric(x), fill = factor(group), color = factor(group))) +\n  geom_density(alpha = 0.3, size = 0.8) +\n  scale_fill_manual(values = pal) + scale_color_manual(values = pal) + theme_bw(base_size = 11)'},
    "pie_basic": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = "", y = as.numeric(y), fill = factor(x))) +\n  geom_col(width = 1, color = "white") + coord_polar(theta = "y") +\n  scale_fill_manual(values = pal) + theme_void()'},
    "pie_donut": {"cols": ["x", "y"], "code": 'ggplot(df, aes(x = 2, y = as.numeric(y), fill = factor(x))) +\n  geom_col(width = 1, color = "white") + coord_polar(theta = "y") +\n  xlim(0.5, 2.5) + scale_fill_manual(values = pal) + theme_void()'},
    "volcano_plot": {"cols": ["x", "y", "label"], "optional": ["label"], "code": '''pv <- as.numeric(df$y)
if (max(pv, na.rm = TRUE) <= 1) {
  pv_pos <- pv[is.finite(pv) & pv > 0]
  fl <- if (length(pv_pos) > 0) min(pv_pos) * 0.5 else 1e-6
  df$nl <- -log10(pmax(pmin(pv, 1), fl))
} else { df$nl <- pv }
df$fc <- as.numeric(df$x)
df$sig <- ifelse(df$fc >= 1 & df$nl >= -log10(0.05), "Up", ifelse(df$fc <= -1 & df$nl >= -log10(0.05), "Down", "NS"))
ggplot(df, aes(x = fc, y = nl, color = sig)) +
  geom_point(size = 1.2, alpha = 0.75) +
  scale_color_manual(values = c("Up" = "#E64B35", "Down" = "#3C5488", "NS" = "#CCCCCC")) +
  geom_vline(xintercept = c(-1, 1), linetype = "dashed", color = "#666666") +
  geom_hline(yintercept = -log10(0.05), linetype = "dashed", color = "#666666") +
  labs(x = "log2(fold change)", y = "-log10(P value)") + theme_bw(base_size = 11) + theme(legend.position = "none")'''},
    "manhattan_plot": {"cols": ["x", "y"], "code": 'df$chr <- as.factor(df$x)\nchr_n <- tapply(as.numeric(df$pos), df$chr, max)\n' if False else 'df$chr <- factor(x, levels = unique(x))\ndf$pos <- as.numeric(pos); df$nl <- -log10(pmax(as.numeric(pval), 1e-300))\nchr_len <- tapply(df$pos, df$chr, max)\noffsets <- c(0, cumsum(as.numeric(chr_len))[-length(chr_len)])\nnames(offsets) <- names(chr_len)\ndf$xpos <- df$pos + offsets[as.character(df$chr)]\ndf$colg <- factor(as.integer(df$chr) %% 2)\nggplot(df, aes(x = xpos, y = nl, color = colg)) + geom_point(size = 0.8) +\n  scale_color_manual(values = c("0" = "#3B6FB6", "1" = "#1B2A4A")) +\n  geom_hline(yintercept = -log10(5e-8), color = "#D1495B", linetype = "dashed") +\n  labs(x = "Chromosome", y = "-log10(P)") + theme_bw(base_size = 11) + theme(legend.position = "none")'},
    "forest_plot": {"cols": ["label", "hr", "lower", "upper"], "code": 'df$label <- factor(df$label, levels = rev(df$label))\nall_pos <- min(df$lower, na.rm = TRUE) > 0\nggplot(df, aes(x = as.numeric(hr), y = label)) +\n  geom_vline(xintercept = if (all_pos) 1 else 0, linetype = "dashed", color = "#888888") +\n  geom_errorbarh(aes(xmin = as.numeric(lower), xmax = as.numeric(upper)), height = 0.2, color = "#3C5488") +\n  geom_point(size = 2.2, color = "#E64B35") +\n  labs(x = "Effect size (HR / OR, 95% CI)", y = NULL) + theme_bw(base_size = 11)'},
    "heatmap_basic": {"cols": None, "is_matrix": True, "code": 'library(reshape2)\ndf_m <- df\nnames(df_m)[1] <- "rowname"\ndf_long <- melt(df_m, id.vars = "rowname", variable.name = "colname", value.name = "val")\np <- ggplot(df_long, aes(x = colname, y = rowname, fill = as.numeric(val))) +\n  geom_tile(color = "white") + scale_fill_gradient2(low = "#3C5488", mid = "#FFFFFF", high = "#E64B35", midpoint = 0) +\n  labs(x = NULL, y = NULL) + theme_bw(base_size = 10) + theme(axis.text.x = element_text(angle = 45, hjust = 1))\nprint(p)'},
    "pca_plot": {"cols": None, "is_pca": True, "code": 'mat <- as.matrix(df[, sapply(df, is.numeric)])\nif (nrow(mat) > 3 && ncol(mat) > 2) {\n  pca <- prcomp(mat, center = TRUE, scale. = TRUE)\n  ve <- round(summary(pca)$importance[2, 1:2] * 100, 1)\n  dfp <- data.frame(x = pca$x[,1], y = pca$x[,2])\n  p <- ggplot(dfp, aes(x = x, y = y)) + geom_point(size = 2.2, color = "#3B6FB6", alpha = 0.85) +\n    stat_ellipse(level = 0.95, color = "#3B6FB6") +\n    labs(x = paste0("PC1 (", ve[1], "%)"), y = paste0("PC2 (", ve[2], "%)")) + theme_bw(base_size = 11)\n  print(p)\n}'},
    "corr_pval_heatmap": {"cols": None, "is_corr": True, "code": 'mat <- cor(as.matrix(df[, sapply(df, is.numeric)]), use = "pairwise.complete.obs", method = "spearman")\nlibrary(reshape2)\ndf_long <- melt(mat)\nnames(df_long) <- c("Var1", "Var2", "r")\nggplot(df_long, aes(x = Var1, y = Var2, fill = r)) +\n  geom_tile(color = "white") + scale_fill_gradient2(low = "#2166AC", mid = "#FFFFFF", high = "#B2182B", midpoint = 0, limits = c(-1, 1)) +\n  geom_text(aes(label = sprintf("%.2f", r)), size = 2.8) +\n  labs(x = NULL, y = NULL) + theme_bw(base_size = 10) +\n  theme(axis.text.x = element_text(angle = 45, hjust = 1)) + coord_equal()'},
}


def r_available() -> bool:
    """Return True if Rscript executable is found on PATH."""
    return shutil.which("Rscript") is not None


def _pick_group_col(df: pd.DataFrame) -> Optional[str]:
    for c in df.columns:
        if df[c].dtype == object or df[c].nunique() <= 10:
            nu = df[c].nunique()
            if 2 <= nu <= 15:
                return c
    return None


def _standardize_columns(df: pd.DataFrame, recipe_id: str, kwargs: Dict[str, Any], tpl: Dict[str, Any]) -> tuple:
    """Build an export DataFrame whose columns are clean standard R names according to template's 'cols' spec."""
    role_map = {k: kwargs.get(k) for k in ("x", "y", "group", "label", "hr", "lower", "upper", "pvalue", "category", "value") if kwargs.get(k) is not None}
    # map hr/lower/upper/pvalue from custom kwargs if present
    out_cols: Dict[str, Any] = {}
    notes: List[str] = []
    ncols = C.numeric_cols(df)

    def col_or(role, fallback):
        c = role_map.get(role)
        if c and c in df.columns:
            return c
        return fallback

    if tpl.get("is_matrix"):
        mdf = df.iloc[: min(len(df), 50), : min(df.shape[1], 20)].copy()
        mdf.insert(0, "rowname", mdf.index.astype(str))
        mdf.index = range(len(mdf))
        return mdf, notes

    if tpl.get("is_pca"):
        ncols_use = [c for c in ncols if c not in ("label", "hr")] [:15]
        sub = df[ncols_use].apply(C.to_numeric).copy() if ncols_use else df.select_dtypes(include=[np.number]).iloc[:, :12].copy()
        sub.columns = [f"V{i+1}" for i in range(sub.shape[1])]
        return sub.dropna(), notes

    if tpl.get("is_corr"):
        ncols_use = ncols[:14]
        return df[ncols_use].apply(C.to_numeric).dropna(), notes

    wanted = list(tpl.get("cols") or [])
    opt = set(tpl.get("optional") or [])

    # recipe-specific role defaults
    if recipe_id in ("forest_plot",):
        wanted = ["label", "hr", "lower", "upper"]
    elif recipe_id in ("manhattan_plot",):
        wanted = ["x", "y"]
        # handled specially below
    for w in wanted:
        val = None
        if w == "x":
            if recipe_id in ("pie_basic", "pie_donut"):
                c = col_or("category", col_or("x", df.columns[0]))
            elif recipe_id in ("volcano_plot", "histogram_plot", "density_plot", "scatter_fit", "scatter_base", "line_base"):
                c = col_or("x", ncols[0] if ncols else df.columns[0])
            else:
                c = col_or("category", col_or("x", None))
                if c is None:
                    non_num = [c0 for c0 in df.columns if c0 not in ncols and c0 != "label"]
                    c = non_num[0] if non_num else (ncols[0] if ncols else df.columns[0])
            out_cols["_src_x_name"] = str(c)
            val = df[c].values
            notes.append(f"x <- '{c}'")
        elif w == "y":
            if recipe_id == "manhattan_plot":
                # For R template Manhattan below use x=pos, pval columns instead
                pass
            used_x_col = out_cols.get("_src_x_name")
            if recipe_id in ("volcano_plot",):
                c = col_or("y", next((pc for pc in ncols if any(k in str(pc).lower() for k in ("pval", "padj", "p_val", "fdr", "p.value")) and pc != used_x_col), None))
            else:
                c = col_or("value", col_or("y", None))
            if c is None and ncols:
                c = next((nc for nc in ncols if nc != used_x_col), ncols[0])
            if c and c in df.columns:
                val = df[c].values
                notes.append(f"y <- '{c}'")
        elif w == "group":
            c = col_or("group", None)
            if c is None and recipe_id not in ("density_plot", "scatter_base", "scatter_fit", "line_base"):
                c = _pick_group_col(df)
            if c and c in df.columns and c != role_map.get("x"):
                val = df[c].values
                notes.append(f"R 列 group <- 原始列 '{c}'")
            elif recipe_id in ("scatter_base", "scatter_fit", "line_base"):
                val = pd.Series(["group1"] * len(df)).values
                notes.append("无分组列时默认赋统一分组 group1")
        elif w == "label":
            c = col_or("label", None)
            if c and c in df.columns:
                val = df[c].values
                notes.append(f"R 列 label <- 原始列 '{c}'")
        elif w in ("hr", "lower", "upper"):
            pass
        if val is not None:
            out_cols[w] = val
        elif w in opt and w not in out_cols:
            pass

    if recipe_id == "forest_plot":
        # map hr / lower / upper by role_map or auto find
        hr_c = role_map.get("hr") or next((c for c in ncols if str(c).lower() in ("hr", "or", "estimate")), ncols[0] if ncols else None)
        low_c = role_map.get("lower") or next((c for c in ncols if "low" in str(c).lower() or "lcl" in str(c).lower()), ncols[1] if len(ncols) > 1 else None)
        up_c = role_map.get("upper") or next((c for c in ncols if "up" in str(c).lower() or "ucl" in str(c).lower()), ncols[2] if len(ncols) > 2 else None)
        lab_c = role_map.get("label") or next((c for c in df.columns if str(c).lower() in ("term", "variable", "feature", "gene", "item")), None) or next((c for c in df.columns if df[c].dtype == object and c not in ("group",)), None) or (df.index.astype(str).values if True else None)
        out_cols = {
            "label": (df[lab_c].astype(str).values if isinstance(lab_c, str) else lab_c),
            "hr": df[hr_c].values if hr_c else np.ones(len(df)),
            "lower": df[low_c].values if low_c else np.ones(len(df)),
            "upper": df[up_c].values if up_c else np.ones(len(df)),
        }
        lab_desc = str(lab_c) if isinstance(lab_c, str) else "行索引"
        notes = [f"label <- {lab_desc}", f"hr <- '{hr_c}'", f"lower <- '{low_c}'", f"upper <- '{up_c}'"]

    if recipe_id == "manhattan_plot":
        # Custom clean Manhattan script with standard columns pos, pval, chr
        pos_c = role_map.get("x") or next((c for c in ncols if "pos" in str(c).lower() or "bp" in str(c).lower()), ncols[0])
        p_c = role_map.get("y") or next((c for c in ncols if "p" in str(c).lower() and np.nanmax(C.to_numeric(df[c]).values) <= 1.0), ncols[1])
        chr_c = role_map.get("group") or next((c for c in df.columns if "chr" in str(c).lower()), None)
        cdf = pd.DataFrame({"pos": df[pos_c].values, "pval": df[p_c].values})
        cdf["chr"] = df[chr_c].astype(str).values if chr_c else "1"
        notes = [f"pos <- '{pos_c}', pval <- '{p_c}', chr <- '{chr_c or '默认染色体1'}'"]
        return cdf, notes

    out_cols.pop("_src_x_name", None)
    out_df = pd.DataFrame(out_cols)
    # drop NA rows in main numeric columns
    num_cols_out = out_df.select_dtypes(include=[np.number]).columns
    if len(num_cols_out) > 0:
        out_df = out_df.dropna(subset=list(num_cols_out))
    return out_df, notes


def build_ggplot2_code(recipe_id: str, out_dir, palette_hex: Sequence[str], mapping_notes: List[str],
                       book_meta: Optional[Dict[str, Any]] = None, csv_name: str = "plot_data.csv",
                       fig_width: float = 7.0, fig_height: float = 5.2) -> str:
    tpl = _TEMPLATES.get(recipe_id)
    extra_pkgs = list(tpl.get("packages") or []) if tpl else []
    base_pkgs = ["ggplot2"] + extra_pkgs
    pal_r_vec = "c(" + ", ".join(f'"{c}"' for c in palette_hex[:12]) + ")"

    lines: List[str] = [
        "# -*- coding: utf-8 -*-",
        f"# Auto-generated by sci-plot R bridge for recipe: {recipe_id}",
        "# Compatible with ggplot2 3.3+ (uses size instead of linewidth).",
        f"# Column mapping from user data: " + ("; ".join(mapping_notes) if mapping_notes else "standard column names"),
    ]
    if book_meta:
        lines.append(f"# Textbook reference: 图{book_meta['fig_id']} {book_meta['caption']} (book page {book_meta['book_page']}, section {book_meta.get('section', '')} {book_meta.get('section_title', '')})")
        if book_meta.get("packages"):
            lines.append(f"# Textbook R packages mentioned: {', '.join(book_meta['packages'])}")
        if book_meta.get("geoms"):
            lines.append(f"# Textbook geoms mentioned: {', '.join(book_meta['geoms'])}")
    lines += [
        "",
        "# Optional: install missing packages first",
        "# install.packages(c(" + ", ".join(f'"{p}"' for p in base_pkgs) + "))",
        "library(ggplot2)",
    ]
    for p in extra_pkgs:
        lines.append(f"if (requireNamespace('{p}', quietly = TRUE)) {{ library({p}) }}")
    if tpl and tpl.get("is_matrix") or (tpl and tpl.get("is_corr")):
        lines.append('if (!requireNamespace("reshape2", quietly = TRUE)) install.packages("reshape2")')
        lines.append("library(reshape2)")
    lines += [
        "",
        f"# Read standardized plot-ready CSV exported by Python (UTF-8 with BOM for Excel compatibility)",
        'csv_file <- file.path(dirname(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value=TRUE)[1])), "' + csv_name + '")',
        'if (is.na(csv_file) || !file.exists(csv_file)) csv_file <- "' + csv_name + '"',
        'if (!file.exists(csv_file)) csv_file <- file.path(getwd(), "' + csv_name + '")',
        f"df <- read.csv(csv_file, stringsAsFactors = FALSE, check.names = FALSE, fileEncoding = 'UTF-8-BOM')",
        f"pal <- {pal_r_vec}",
        "",
        _R_THEME.strip(),
        "",
    ]
    if recipe_id == "manhattan_plot":
        body = """df$chr <- factor(df$chr, levels = unique(df$chr))
df$pos <- as.numeric(df$pos)
df$nl <- -log10(pmax(as.numeric(df$pval), 1e-12))
chr_max <- tapply(df$pos, df$chr, max)
cum_off <- cumsum(as.numeric(chr_max)) - as.numeric(chr_max)
names(cum_off) <- names(chr_max)
df$xpos <- df$pos + cum_off[as.character(df$chr)]
df$gcol <- as.factor(as.integer(df$chr) %% 2)
p <- ggplot(df, aes(x = xpos, y = nl, color = gcol)) + geom_point(size = 0.8) +
  scale_color_manual(values = c("0" = "#3B6FB6", "1" = "#1B2A4A")) +
  geom_hline(yintercept = -log10(5e-8), color = "#D1495B", linetype = "dashed") +
  labs(x = "Chromosome", y = "-log10(P)") + theme_bw(base_size = 11) + theme(legend.position = "none")
print(p)"""
    elif recipe_id == "forest_plot":
        body = tpl["code"].replace("geom_errorbarh", "geom_linerange") + "\n" if False else (
            'df$label <- factor(df$label, levels = rev(unique(df$label)))\n'
            'all_pos <- min(df$lower, na.rm = TRUE) > 0\n'
            'p <- ggplot(df, aes(x = as.numeric(hr), y = label)) +\n'
            '  geom_vline(xintercept = if (all_pos) 1 else 0, linetype = "dashed", color = "#888888") +\n'
            '  geom_segment(aes(x = as.numeric(lower), xend = as.numeric(upper), y = label, yend = label), color = "#3C5488", size = 0.8) +\n'
            '  geom_point(size = 2.2, color = "#E64B35") +\n'
            '  labs(x = "Effect size (HR / OR, 95% CI)", y = NULL) + theme_bw(base_size = 11)\n'
            'print(p)'
        )
    elif tpl:
        body = tpl["code"]
        if "\nprint(" not in body and not body.strip().startswith("if (") and "\np <- " not in body and "\np <-" not in body:
            body = "p <- " + body + "\nprint(p)"
        elif "print(" not in body:
            body = body + "\nprint(p)"
    else:
        # Generic clean fallback ggplot2 template (picks first numeric & first categorical columns of df)
        body = (
            'num_cols <- names(df)[sapply(df, is.numeric)]\n'
            'cat_cols <- names(df)[sapply(df, function(v) !is.numeric(v))]\n'
            'if (length(num_cols) >= 2) {\n'
            '  p <- ggplot(df, aes(x = as.numeric(.data[[num_cols[1]]]), y = as.numeric(.data[[num_cols[2]]]))) +\n'
            '    geom_point(size = 1.8, color = "#3C5488", alpha = 0.8) + theme_bw(base_size = 11) +\n'
            '    labs(x = num_cols[1], y = num_cols[2])\n'
            '} else if (length(cat_cols) >= 1 && length(num_cols) >= 1) {\n'
            '  p <- ggplot(df, aes(x = .data[[cat_cols[1]]], y = .data[[num_cols[1]]], fill = .data[[cat_cols[1]]])) +\n'
            '    geom_boxplot(outlier.size = 0.5) + scale_fill_manual(values = pal) + theme_bw(base_size = 11) + theme(legend.position = "none") +\n'
            '    labs(x = cat_cols[1], y = num_cols[1])\n'
            '} else { stop("Insufficient columns for generic ggplot2 template") }\n'
            'print(p)'
        )
        if book_meta and book_meta.get("geoms"):
            lines.append(f"# Note: textbook uses geoms {book_meta['geoms']}; adapt geom layers below to your exact study design.")

    lines += [
        "",
        "# ---- ggplot2 plotting code ----",
        body,
        "",
        f'out_pdf <- file.path(dirname("' + csv_name + '"), "' + recipe_id + '_ggplot2.pdf")',
        'ggsave(filename = file.path(getwd(), "' + recipe_id + '_ggplot2.pdf"), plot = last_plot(), width = ' + f"{fig_width}" + ', height = ' + f"{fig_height}" + ', device = grDevices::cairo_pdf)',
        "# Fallback if cairo_pdf is unavailable on your system:",
        '# ggsave("' + recipe_id + '_ggplot2.pdf", width = 7, height = 5.2)',
        "",
    ]
    return "\n".join(lines)


def export_ggplot2_bundle(recipe: str, data=None, out_dir=None, palette=None, kwargs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Export plot-ready CSV + self-contained .R script for any recipe or book figure key.

    Args:
        recipe: recipe_id (e.g. 'box_basic') OR book figure id ('9.12', '图9.12'). If a book figure key is given,
            uses its mapped recipe_id and preset_kwargs (merged with user kwargs).
        data: optional user DataFrame or table path; None uses recipe's built-in demo data to make example data CSV.
        out_dir: output folder (created automatically).
        palette: palette name (resolved via palettes.get_colors) or hex list.
        kwargs: column mapping (x, y, group, label, ...) or plot kwargs.
    """
    kwargs = dict(kwargs or {})
    book_meta = None
    rid = None
    # Check if recipe looks like a book figure number
    s_rec = str(recipe)
    is_book_key = s_rec.startswith("图") or (bool(np.array(s_rec.split(".")).dtype.kind == "U")) and False
    import re as _re
    if s_rec.startswith("图") or _re.match(r"^\d{1,2}\.\d{1,2}$", s_rec):
        try:
            bm = book_map.get_figure(s_rec)
            book_meta = bm
            rid = bm["recipe_id"]
            pkw = dict(bm.get("preset_kwargs") or {})
            pkw.update(kwargs)
            kwargs = pkw
        except Exception:
            pass
    if rid is None:
        rid = registry.resolve_recipe_id(s_rec)

    out_path = Path(out_dir) if out_dir else Path.cwd() / f"r_bundle_{rid}"
    out_path.mkdir(parents=True, exist_ok=True)

    # Obtain demo data if data not supplied: use demo_data for recipe family via fn's get_demo mapping or simple generic demo
    from . import demo_data as D
    if data is None:
        # Map common recipes to demo kinds
        kind_map = {
            "box_basic": "box", "box_signif": "box", "ttest_plot": "ttest", "anova_plot": "anova",
            "violin_basic": "violin", "raincloud_plot": "raincloud", "scatter_base": "xy", "scatter_fit": "xy",
            "line_base": "line", "bar_basic": "bar", "bar_grouped": "bar", "diverging_bar": "cat_posneg",
            "lollipop_plot": "bar", "histogram_plot": "dist", "density_plot": "dist", "pie_basic": "pie",
            "pie_donut": "pie", "volcano_plot": "volcano", "manhattan_plot": "manhattan", "forest_plot": "forest",
            "heatmap_basic": "heat", "pca_plot": "pca", "corr_pval_heatmap": "corr",
        }
        dk = kind_map.get(rid, "xy_group")
        try:
            df = D.make_demo_data(dk)
        except Exception:
            df = D.make_demo_data("xy_group")
    else:
        df = C.load_table(data).copy()

    tpl = _TEMPLATES.get(rid)
    if tpl and tpl.get("is_matrix"):
        # For matrix heatmap ensure numeric matrix from user's df (or square demo)
        num_c = C.numeric_cols(df)
        if len(num_c) >= 3:
            mdf = df[num_c[:20]].apply(C.to_numeric).head(40).copy()
            mdf.insert(0, "rowname", [f"R{i+1}" for i in range(len(mdf))])
            export_df, mnotes = mdf, ["行标签导出至 rowname 列，其余为数值列"]
        else:
            export_df, mnotes = df.iloc[:20, :10].copy(), []
        csv_name = "plot_data.csv"
    else:
        export_df, mnotes = _standardize_columns(df, rid, kwargs, tpl or {"cols": None})
        csv_name = "plot_data.csv"

    # Save CSV with utf-8-sig BOM so R on Windows / Excel opens Chinese labels cleanly
    csv_full = out_path / csv_name
    export_df.to_csv(csv_full, index=False, encoding="utf-8-sig")

    # Palette hex
    if palette is None:
        pal_hex = P.get_colors(8, "NPG")
    elif isinstance(palette, (list, tuple)):
        pal_hex = [str(x) for x in palette]
    else:
        try:
            norm_p = P.normalize_palette_name(palette)
            pal_hex = P.get_colors(8, norm_p)
        except Exception:
            pal_hex = P.get_colors(8, "NPG")

    pal_r_vec = "c(" + ", ".join(f'"{c}"' for c in pal_hex[:12]) + ")"
    r_code = build_ggplot2_code(rid, out_path, pal_hex, mnotes, book_meta=book_meta, csv_name=csv_name)
    r_script = out_path / f"{rid}.R"
    r_script.write_text(r_code, encoding="utf-8")

    # Fix ggsave path inside R script to save directly beside the script regardless of cwd
    r_txt = r_script.read_text(encoding="utf-8")
    # Simplify csv_file resolution to robust script-dir logic
    r_txt = r_txt.replace(
        'out_pdf <- file.path(dirname("' + csv_name + '"), "' + rid + '_ggplot2.pdf")',
        f'script_dir <- tryCatch({{ dirname(normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value=TRUE)[1]))) }}, error = function(e) getwd())\nif (!file.exists(file.path(script_dir, "' + csv_name + '"))) script_dir <- getwd()\nsetwd(script_dir)',
    )
    # ensure setwd happens before read.csv by moving setwd block to just after pal assignment? Simpler: rewrite cleanly:
    lines_clean = []
    # Build clean self-contained R script with script-dir detection at top
    pkg_line = "library(ggplot2)"
    extra_lines = []
    if tpl:
        for p in tpl.get("packages") or []:
            extra_lines.append(f"if (requireNamespace('{p}', quietly = TRUE)) library({p})")
        if tpl.get("is_matrix") or tpl.get("is_corr"):
            extra_lines.append('if (!requireNamespace("reshape2", quietly = TRUE)) install.packages("reshape2")')
            extra_lines.append("library(reshape2)")

    # Extract body between "# ---- ggplot2 plotting code ----" and ggsave footer
    body_part = body_block = r_txt.split("# ---- ggplot2 plotting code ----\n", 1)[1].split("\nout_pdf <-", 1)[0]
    safe_notes = [str(x).replace("\n", " ").replace("\r", " ").replace("'", "")[:120] for x in mnotes]
    mnotes_joined = "; ".join(safe_notes) if safe_notes else "standardized columns (see CSV header)"
    header_clean = f'''# Auto-generated by sci-plot R bridge for recipe: {rid}
# Column mapping: {mnotes_joined}
{("# Textbook ref: " + "图" + book_meta["fig_id"] + " " + book_meta["caption"] + f" (p.{book_meta['book_page']})") if book_meta else ""}
{("# Book packages: " + ", ".join(book_meta["packages"])) if book_meta and book_meta.get("packages") else ""}
{("# Book geoms: " + ", ".join(book_meta["geoms"])) if book_meta and book_meta.get("geoms") else ""}
library(ggplot2)
{chr(10).join(extra_lines)}

# Locate CSV next to this .R script (works in RStudio and via Rscript)
args_cmd <- commandArgs(trailingOnly = FALSE)
file_arg <- sub("^--file=", "", args_cmd[grep("^--file=", args_cmd)])
script_dir <- if (length(file_arg) > 0) dirname(normalizePath(file_arg[1])) else getwd()
csv_file <- file.path(script_dir, "{csv_name}")
if (!file.exists(csv_file)) csv_file <- file.path(getwd(), "{csv_name}")
if (!file.exists(csv_file)) stop("Cannot find {csv_name}; run with working directory set to the bundle folder.")

df <- read.csv(csv_file, stringsAsFactors = FALSE, check.names = FALSE, fileEncoding = "UTF-8-BOM")
pal <- {pal_r_vec}
{_R_THEME.strip()}

# ---- ggplot2 plotting code ----
{body_part}
ggsave(file.path(script_dir, "{rid}_ggplot2.pdf"), plot = last_plot(), width = 7, height = 5.2)
cat("Saved ggplot2 PDF:", file.path(script_dir, "{rid}_ggplot2.pdf"), "\\n")
'''
    r_script.write_text(header_clean, encoding="utf-8")

    return {
        "recipe_id": rid,
        "csv_path": str(csv_full),
        "r_script_path": str(r_script),
        "palette_hex": pal_hex,
        "column_notes": mnotes,
        "book_reference": book_meta,
        "ggplot2_extra_packages": (tpl or {}).get("packages") or [],
        "r_available": r_available(),
    }


def run_r_script(r_script_path: str, timeout: int = 120) -> Dict[str, Any]:
    """Run an exported .R script if Rscript exists; gracefully degrade if R is not installed."""
    if not r_available():
        return {
            "executed": False,
            "reason": "no_rscript",
            "message": "当前系统未检测到 Rscript。Python 绘图引擎不受影响；若需运行 ggplot2 原生脚本，可安装 R/RStudio 后在脚本所在目录运行，或在 RStudio 中打开该 .R 文件直接运行。",
            "r_script_path": str(r_script_path),
        }
    r_script_path = str(r_script_path)
    work_dir = str(Path(r_script_path).resolve().parent)
    try:
        proc = subprocess.run(
            ["Rscript", "--vanilla", Path(r_script_path).name],
            cwd=work_dir, capture_output=True, text=True, timeout=timeout,
            env={**__import__("os").environ, "R_LIBS_USER": __import__("os").environ.get("R_LIBS_USER", "")},
        )
        # check expected pdf
        stem = Path(r_script_path).stem
        pdf_out = Path(work_dir) / f"{stem}_ggplot2.pdf"
        rplots = Path(work_dir) / "Rplots.pdf"
        if rplots.exists():
            try:
                rplots.unlink()
            except Exception:
                pass
        return {
            "executed": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "")[-1500:],
            "stderr": (proc.stderr or "")[-1500:],
            "pdf_path": str(pdf_out) if pdf_out.exists() else None,
            "r_script_path": r_script_path,
        }
    except Exception as e:
        return {"executed": False, "reason": "exception", "message": f"{type(e).__name__}: {e}", "r_script_path": r_script_path}


def export_and_optionally_run(recipe: str, data=None, out_dir=None, palette=None, run_r: bool = False,
                              kwargs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    b = export_ggplot2_bundle(recipe, data=data, out_dir=out_dir, palette=palette, kwargs=kwargs)
    r_res = run_r_script(b["r_script_path"]) if (run_r or b["r_available"]) else {
        "executed": False, "reason": "not_requested_or_no_r",
        "message": "已导出 plot_data.csv 与 .R 脚本；如需本机运行 ggplot2 可传 run_r=True（需安装 R）。",
        "r_script_path": b["r_script_path"],
    }
    b["r_execution"] = r_res
    return b
