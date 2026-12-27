# @figsize 8.2 7.2
suppressPackageStartupMessages({library(tidyverse); library(legendry); library(ggpubr); library(rstatix); library(ggtext); library(scales)})
# ---- ggplot2 4.0 (S7) compatibility patch for ggh4x / legendry element merging ----
.scip_compat_merge_elem <- function(e1 = NULL, e2 = NULL, ...) {
  .dots <- list(...)
  if (!is.null(.dots$child)) e1 <- .dots$child
  if (!is.null(.dots$parent)) e2 <- .dots$parent
  if (is.null(e2)) return(e1)
  if (is.null(e1)) return(e2)
  if (inherits(e1, "rel")) {
    if (inherits(e2, "rel")) return(ggplot2::rel(as.numeric(unclass(e1)) * as.numeric(unclass(e2))))
    if (is.numeric(e2)) return(ggplot2::rel(as.numeric(unclass(e1)) * e2))
    return(e1)
  }
  if (inherits(e1, "S7_object") || inherits(e1, "element")) {
    if (inherits(e1, "element_blank")) return(e1)
    if (inherits(e2, "element_blank")) {
      inh <- TRUE
      if (inherits(e1, "S7_object")) {
        inh <- tryCatch(S7::prop(e1, "inherit.blank"), error = function(e) TRUE)
      } else if (is.list(e1) && !is.null(e1$inherit.blank)) {
        inh <- e1$inherit.blank
      }
      return(if (isTRUE(inh)) e2 else e1)
    }
    if (inherits(e1, "S7_object")) {
      props <- tryCatch(names(S7::props(e1)), error = function(e) character(0))
      for (pr in props) {
        if (pr == "inherit.blank") next
        v1 <- tryCatch(S7::prop(e1, pr), error = function(e) NULL)
        v2 <- if (inherits(e2, "S7_object")) tryCatch(S7::prop(e2, pr), error = function(e) NULL) else NULL
        if (is.null(v1) && !is.null(v2)) {
          try(S7::prop(e1, pr) <- v2, silent = TRUE)
        }
      }
      for (pr in c("size", "linewidth", "borderwidth")) {
        if (pr %in% props) {
          v1 <- tryCatch(S7::prop(e1, pr), error = function(e) NULL)
          v2 <- if (inherits(e2, "S7_object")) tryCatch(S7::prop(e2, pr), error = function(e) NULL) else NULL
          if (inherits(v1, "rel") && !is.null(v2)) {
            try(S7::prop(e1, pr) <- ggplot2::rel(as.numeric(unclass(v1)) * as.numeric(unclass(v2))), silent = TRUE)
          }
        }
      }
      return(e1)
    }
    if (is.list(e1)) {
      n <- names(e1)[vapply(e1, is.null, logical(1))]
      e1[n] <- e2[n]
      if (inherits(e1$size, "rel") && !is.null(e2$size) && is.numeric(e2$size)) {
        e1$size <- ggplot2::rel(as.numeric(unclass(e1$size)) * e2$size)
      }
      return(e1)
    }
  }
  e1
}
.scip_assign_ns_fn <- function(pkg, nm, fn) {
  if (requireNamespace(pkg, quietly = TRUE)) {
    ns <- asNamespace(pkg)
    if (exists(nm, envir = ns, inherits = FALSE)) {
      tryCatch({
        if (bindingIsLocked(nm, ns)) unlockBinding(nm, ns)
        assign(nm, fn, envir = ns)
        lockBinding(nm, ns)
      }, error = function(e) NULL)
    }
  }
}
.scip_assign_ns_fn("ggh4x", "inherit_element", .scip_compat_merge_elem)
.scip_assign_ns_fn("legendry", "combine_elements", .scip_compat_merge_elem)
# Ensure packages load later also get patched: wrap packageEvent if loaded later
if (!"ggh4x" %in% loadedNamespaces() || !"legendry" %in% loadedNamespaces()) {
  .scip_hook <- function(...) {
    .scip_assign_ns_fn("ggh4x", "inherit_element", .scip_compat_merge_elem)
    .scip_assign_ns_fn("legendry", "combine_elements", .scip_compat_merge_elem)
  }
  setHook(packageEvent("ggh4x", "onLoad"), function(...) .scip_assign_ns_fn("ggh4x", "inherit_element", .scip_compat_merge_elem), action = "append")
  setHook(packageEvent("legendry", "onLoad"), function(...) .scip_assign_ns_fn("legendry", "combine_elements", .scip_compat_merge_elem), action = "append")
}

set.seed(11)
# 5 bars as in Fig 9.17:
# day6: NaCl (blue, ~7e4), FTY720 from day1 (green, ~5e3)
# day11: NaCl (blue, ~1.4e6), FTY720 from day1 (green, ~8e4), FTY720 from day6 (pink, ~1.2e6)
specs <- list(
  list(g = "Analysis at day 6", t = "NaCl", mu = 4.85, sd = 0.12, n = 6),
  list(g = "Analysis at day 6", t = "FTY720 from day1", mu = 3.7, sd = 0.18, n = 6),
  list(g = "Analysis at day 11", t = "NaCl", mu = 6.15, sd = 0.12, n = 6),
  list(g = "Analysis at day 11", t = "FTY720 from day1", mu = 4.9, sd = 0.16, n = 6),
  list(g = "Analysis at day 11", t = "FTY720 from day6", mu = 6.08, sd = 0.10, n = 6)
)
rows <- list()
for (s in specs) {
  v <- 10^rnorm(s$n, s$mu, s$sd)
  for (x in v) rows[[length(rows) + 1]] <- data.frame(group = s$g, type = s$t, value = x)
}
df <- do.call(rbind, rows)
df$group <- factor(df$group, levels = c("Analysis at day 6", "Analysis at day 11"))
df$type <- factor(df$type, levels = c("NaCl", "FTY720 from day1", "FTY720 from day6"), labels = c("NaCl", "FTY720 from day 1", "FTY720 from day 6"))
# x categories: ordered combination group_type preserving appearance order of bars
df <- df %>% mutate(new_type = interaction(group, type, sep = "_", drop = TRUE))
# Set explicit factor levels for the 5 bars in exact left-to-right order
bar_lvls <- c("Analysis at day 6.NaCl", "Analysis at day 6.FTY720 from day 1",
              "Analysis at day 11.NaCl", "Analysis at day 11.FTY720 from day 1", "Analysis at day 11.FTY720 from day 6")
df$bar_f <- factor(paste0(df$group, ".", df$type), levels = bar_lvls)
# Real Wilcoxon p-values between selected bar pairs
pairs_idx <- list(c(1, 2), c(1, 3), c(2, 5), c(3, 5), c(3, 4))
pv_list <- list()
for (pr in pairs_idx) {
  a <- df$value[df$bar_f == bar_lvls[pr[1]]]
  b <- df$value[df$bar_f == bar_lvls[pr[2]]]
  w <- wilcox.test(a, b)
  pv_list[[length(pv_list) + 1]] <- w$p.value
}
pvals <- p.adjust(unlist(pv_list), method = "bonferroni")
sig_lbl <- symnum(pvals, cutpoints = c(0, 0.001, 0.01, 0.05, 1), symbols = c("***", "**", "*", "ns")) %>% as.character()
# y positions on log10 scale: pass raw positions (log10 coords if trans handles) -> use explicit raw values for log10 scale
# On ggplot2 continuous log10 scale, stat_pvalue_manual receives y.position in transformed coordinates by default.
ypos_log <- c(5.2, 6.7, 7.0, 6.3, 6.7)
df_pval <- data.frame(
  group1 = bar_lvls[unlist(lapply(pairs_idx, `[`, 1))],
  group2 = bar_lvls[unlist(lapply(pairs_idx, `[`, 2))],
  xmin = c(1, 3, 2, 3, 4),
  xmax = c(2, 5, 3, 5, 5),
  y.position = 10^ypos_log, # raw data scale; ggpubr will transform
  `p.adj.signif` = ifelse(sig_lbl == "ns", "*", sig_lbl),
  check.names = FALSE
)
# Ensure '*' displayed like original plot
df_pval$`p.adj.signif` <- "*"

p <- df %>% ggplot(aes(bar_f, value)) +
  stat_summary(aes(fill = type), alpha = 0.5, show.legend = FALSE,
               fun = "mean", geom = "bar", linewidth = 0.4, width = 0.5, color = "black") +
  stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.2, linewidth = 0.4, color = "black") +
  geom_point(position = position_jitter(0.191, seed = 1), size = 3, pch = 21, aes(fill = type), color = "black") +
  scale_y_continuous(transform = "log10", limits = c(10^0, 10^7.6), expand = expansion(mult = c(0, 0.02)),
                     breaks = 10^(0:7), labels = trans_format("log10", math_format(10^.x)),
                     guide = guide_axis_logticks(long = 2, mid = 1, short = 0.5)) +
  stat_pvalue_manual(df_pval, label = "p.adj.signif", hide.ns = FALSE,
                     tip.length = 0.01, label.size = 5, color = "black", size = 0.4) +
  scale_fill_manual(values = c("#7294D4", "#81A88D", "#E6A0C4"), name = NULL) +
  guides(x = "none") + # draw custom clean nested axis below so no overlap with log ticks
  labs(x = NULL, y = "CD8<sup>+</sup>TILs<br>(no.per g of tumour)") +
  theme_classic() +
  theme(axis.ticks.x = element_blank(), axis.text.x = element_blank(),
        axis.title.y = element_markdown(color = "black", face = "bold", size = 11),
        axis.text.y = element_text(color = "black", size = 9, face = "bold"),
        plot.margin = margin(0.8, 0.5, 1.2, 0.5, unit = "cm"),
        legend.position = "bottom", legend.background = element_blank(),
        legend.text = element_text(color = "black", face = "bold", margin = margin(l = 0, unit = "cm"))) +
  # Bottom group brackets + labels drawn via annotate in data coordinates (y = 0.6-0.85 on log scale)
  annotate("segment", x = 0.6, xend = 2.4, y = 0.55, yend = 0.55, linewidth = 0.8, color = "black") +
  annotate("text", x = 1.5, y = 0.36, label = "Analysis\nat day 6", fontface = "bold", size = 3.8) +
  annotate("segment", x = 2.6, xend = 5.4, y = 0.55, yend = 0.55, linewidth = 0.8, color = "black") +
  annotate("text", x = 4.0, y = 0.36, label = "Analysis\nat day 11", fontface = "bold", size = 3.8)
print(p)
