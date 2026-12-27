# @figsize 11.4 5.2
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr); library(grid)})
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

suppressPackageStartupMessages({library(tidyverse); library(agricolae); library(patchwork)})
set.seed(2026)
dff <- data.frame(
  Abbreviation = factor(rep(c("CW", "MD", "MW"), each = 12), levels = c("CW", "MD", "MW")),
  value = c(rnorm(12, 0.62, 0.055), rnorm(12, 0.19, 0.05), rnorm(12, 0.22, 0.05))
)
label_data <- dff %>% group_by(Abbreviation) %>%
  summarise(y = mean(value) + sd(value) / sqrt(n()), .groups = "drop")
label_data$lab <- c("a", "b", "b")[match(as.character(label_data$Abbreviation), c("CW", "MD", "MW"))]
pa <- ggplot(dff, aes(Abbreviation, value, fill = Abbreviation)) +
  stat_summary(fun = "mean", geom = "bar", width = 0.5, show.legend = FALSE) +
  stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.1) +
  geom_text(data = label_data, aes(x = Abbreviation, y = y, label = lab), vjust = -0.5, size = 4.5) +
  scale_fill_manual(values = c("CW" = "#E66355", "MD" = "#0B3D0B", "MW" = "#2B5797")) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.3)), limits = c(0, 0.8)) +
  labs(y = "Roots/Shoots", x = "Abbreviation") + theme_test() +
  labs(caption = "(a) Tukey HSD") + theme(plot.caption = element_text(hjust = 0.5, size = 12), axis.title.x = element_text(vjust = -0.5))

eco_levels <- c("Desert grassland", "Temperate grassland", "Alpine grassland", "Subtropical forest",
                "Tropical forest", "Temperate forest", "Boreal forest", "Alpine forest")
means_lg <- c(-0.85, -0.05, 0.06, 0.09, 0.12, 0.14, 0.55, 0.60)
growth <- do.call(rbind, lapply(seq_along(eco_levels), function(i) {
  data.frame(Ecosystem = eco_levels[i], RelGrowth = exp(rnorm(45, means_lg[i], 0.32)))
}))
growth$Ecosystem <- factor(growth$Ecosystem, levels = eco_levels)
lab_pos_df <- data.frame(Ecosystem = factor(eco_levels, levels = eco_levels), lab = c("d", "c", "b", "b", "b", "b", "a", "a"))
grp_cols <- c("Desert grassland" = "darksalmon", "Temperate grassland" = "darksalmon",
              "Alpine grassland" = "darksalmon", "Subtropical forest" = "green4",
              "Tropical forest" = "green4", "Temperate forest" = "darksalmon",
              "Boreal forest" = "green4", "Alpine forest" = "green4")
pb <- ggplot() +
  geom_boxplot(data = growth, aes(x = Ecosystem, y = log(RelGrowth), color = Ecosystem),
               size = 0.35, outlier.shape = NA, staplewidth = 0.2, fill = "white") +
  geom_jitter(data = growth, aes(x = Ecosystem, y = log(RelGrowth), color = Ecosystem), width = 0.1, size = 0.8) +
  scale_color_manual(values = grp_cols) +
  geom_text(data = lab_pos_df, aes(x = Ecosystem, y = 1.62, label = lab), size = 3.8, color = "black", inherit.aes = FALSE) +
  scale_y_continuous(limits = c(-1.5, 1.85)) +
  labs(x = "Ecosystems", y = expression("ln-"*G[mass]*" (mg "*g^-1*" MBC"*"~h"^-1*")")) +
  theme_test() +
  theme(legend.position = "none", axis.text.x = element_text(angle = 60, hjust = 1, color = "black")) +
  labs(caption = "(b) Duncan") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
print(pa + pb)
