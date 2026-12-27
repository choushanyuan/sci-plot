# @figsize 11.4 5.4
suppressPackageStartupMessages({library(tidyverse); library(ggtext); library(ggpubr); library(rstatix); library(ggh4x)})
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

set.seed(53)
dmr_raw <- c("17:74694778-74695322", "12:111215962-111216713", "10:29617838-29618345", "16:58053198-58053760",
             "2:2103405-2103918", "10:66298612-66299270", "20:59128555-59129121", "8:97222923-97223542",
             "1:112391278-112391963", "5:15321130-15321640")
# Target log10 p values so labels match ~6.83e-06 .. 0.000701 sequence
mu_diffs <- c(0.48, 0.45, 0.37, 0.37, 0.33, 0.32, 0.30, 0.30, 0.30, 0.29)
rows <- list()
for (k in seq_along(dmr_raw)) {
  for (tp in c("ESCC", "HC")) {
    mu <- if (tp == "ESCC") 0.16 + mu_diffs[k] else 0.16
    vals <- pmin(0.95, pmax(0.01, rnorm(50, mu, 0.09)))
    for (v in vals) rows[[length(rows) + 1]] <- data.frame(dmr = dmr_raw[k], type = tp, m_ratio = v)
  }
}
df0 <- do.call(rbind, rows)
df <- df0 %>% mutate(dmr = paste("chr", dmr)) %>%
  mutate(dmr = str_replace_all(dmr, c(":" = "<br>", "-" = "<br>-")),
         type = str_replace_all(type, c("normal" = "HC", "tumor" = "ESCC")))
# dmr_raw format used "-" separator inside numbers -> replace ":" and "-" works
df$dmr <- factor(df$dmr, levels = unique(df$dmr))
df$type <- factor(df$type, levels = df$type %>% unique() %>% rev()) # unique first is ESCC, rev gives HC, ESCC
tab <- table(df$type)
df_pval <- df %>% group_by(dmr) %>%
  wilcox_test(m_ratio ~ type) %>%
  adjust_pvalue(p.col = "p", method = "bonferroni") %>%
  add_significance(p.col = "p.adj") %>%
  add_xy_position(x = "dmr", dodge = 0.8, scales = "free") %>%
  mutate(y.position = 1.02) %>% mutate(xmin = 1, xmax = 2)
df_pval$p_fmt <- sprintf("%.2e", df_pval$p.adj)

p <- df %>% ggplot(aes(type, m_ratio)) +
  geom_boxplot(aes(fill = type), position = position_dodge(), outliers = FALSE, staplewidth = 0.3, show.legend = FALSE) +
  scale_fill_manual(values = c("#7294D4", "#E6A0C4")) +
  scale_x_discrete(position = c("bottom")) +
  scale_y_continuous(limits = c(0, 1.1), breaks = seq(0, 1, 0.25)) +
  stat_pvalue_manual(df_pval, label = "p_fmt", hide.ns = FALSE, tip.length = 0.01, label.size = 3.5, color = "black", size = 0.4) +
  facet_wrap(. ~ dmr, nrow = 1, scales = "free_x") +
  labs(x = NULL, y = "Malignant ratio") +
  theme_classic() +
  theme(strip.text.x.top = element_markdown(size = 8.5, color = "black"),
        strip.background = element_rect(fill = "white", color = "black", linewidth = 0.7),
        strip.placement = "outside", panel.spacing.x = unit(0.15, "lines"),
        axis.text.x.top = element_blank(), axis.ticks.x.top = element_blank(), axis.line.x.top = element_blank(),
        axis.text.x.bottom = element_text(color = "black", size = 9), axis.text.y = element_text(color = "black"),
        axis.title.y = element_text(color = "black", face = "bold"))
print(p)
