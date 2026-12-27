# @figsize 11.0 5.8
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


suppressPackageStartupMessages({library(tidyverse); library(MetBrewer); library(ggh4x)})
set.seed(11)
basal_samples <- c("WCM085_P", "WCM085_M", "WCM068_P", "WCM053_M", "WCM031_M2")
lum_samples <- c("WCM079_M", "WCM078_M1", "WCM075_P", "WCM068_M2", "WCM068_M1", "WCM056_P",
                 "WCM054_P1", "WCM031_M1", "WCM010_P", "WCM010_M3", "WCM010_M2", "WCM010_M1")
basal_genes <- c("AHNAK2", "ALOX15B", "CAV1", "CDH3", "COL17A1", "DSG3", "EGFR", "ITGA6", "KRT5", "KRT14", "KRT17", "TP63", "SNAI2", "VIM")
lum_genes <- paste0("LUM_G", sprintf("%02d", 1:33))
all_genes <- c(basal_genes, lum_genes)
rows_list <- list()
for (s in basal_samples) {
  for (gi in seq_along(all_genes)) {
    fpkm <- if (gi <= 14) runif(1, 25, 65) else runif(1, 1, 12)
    if (runif(1) < 0.10) fpkm <- runif(1, 55, 90)
    rows_list[[length(rows_list) + 1]] <- data.frame(sample = s, gene = all_genes[gi], FPKM = fpkm, group = ifelse(gi <= 14, "Basal markers", "Luminal markers"))
  }
}
for (s in lum_samples) {
  for (gi in seq_along(all_genes)) {
    fpkm <- if (gi > 14) runif(1, 25, 65) else runif(1, 1, 12)
    if (runif(1) < 0.10) fpkm <- runif(1, 55, 90)
    rows_list[[length(rows_list) + 1]] <- data.frame(sample = s, gene = all_genes[gi], FPKM = fpkm, group = ifelse(gi <= 14, "Basal markers", "Luminal markers"))
  }
}
dff <- do.call(rbind, rows_list)
# Top block: Basal (5 rows, topmost = WCM085_P), bottom block: Luminal (12 rows, topmost = WCM079_M)
# In facet_grid(type ~ group, scales="free_y", space="free_y") first factor level is at TOP
dff$group <- factor(dff$group, levels = c("Basal markers", "Luminal markers"))
dff$gene <- factor(dff$gene, levels = all_genes)
# Create row type column matching factor level of group so facet_grid2 columns align cleanly
dff$panel_grp <- factor(dff$group, levels = c("Basal markers", "Luminal markers"))
dff$sample <- factor(dff$sample, levels = rev(c(lum_samples, basal_samples)))
# facet_grid2(panel_grp ~ gene) would create 47 columns x 2 rows; instead facet_wrap2 by gene marker group and guide_axis_nested for y group:
dff$type_grp <- factor(ifelse(dff$sample %in% basal_samples, "Basal", "Luminal"), levels = c("Basal", "Luminal"))
dff$yint <- factor(paste0(as.character(dff$sample), ".", as.character(dff$type_grp)),
                   levels = paste0(rep(rev(c(lum_samples, basal_samples)), 1), ".", rep(c(rep("Luminal", 12), rep("Basal", 5)), 1)[seq_len(17)]))
# Build explicit clean levels: bottom-to-top on y scale (levels[1] at bottom) = Luminal bottom->top then Basal bottom->top
lv_y <- c(paste0(rev(lum_samples), ".Luminal"), paste0(rev(basal_samples), ".Basal"))
dff$yint <- factor(paste0(as.character(dff$sample), ".", as.character(dff$type_grp)), levels = lv_y)

strips <- strip_themed(background_x = elem_list_rect(fill = c("#7294D4", "skyblue")))
p <- dff %>% ggplot(aes(y = yint, x = gene)) +
  geom_tile(color = "black", linewidth = 0.2, aes(fill = log(FPKM + 1))) +
  scale_fill_gradientn(colors = rev(met.brewer("Cassatt1")), na.value = NA) +
  facet_wrap2(. ~ group, nrow = 1, scales = "free_x", strip = strips) +
  force_panelsizes(cols = c(14, 33), respect = FALSE) +
  scale_y_discrete(labels = function(x) sub("\\..*$", "", x)) +
  guides(y = legendry::guide_axis_nested(
    key = legendry::key_range_auto(sep = "\\."),
    levels_text = list(
      element_text(angle = 0, size = 8, color = "black"),
      element_text(angle = 90, face = "bold", size = 9, color = c("#046C9A", "#0B7751"))),
    theme = legendry::theme_guide(bracket = element_line(color = c("#046C9A", "#0B7751"), linewidth = 0.9)))) +
  labs(x = NULL, y = NULL) +
  theme(axis.text.x = element_text(color = "black", size = 8, angle = 60, vjust = 1, hjust = 1),
        axis.text.y = element_text(color = "black", size = 8),
        panel.background = element_blank(), panel.spacing.x = unit(0, "pt"),
        axis.ticks = element_blank(),
        legend.title.position = "left", legend.title = element_text(angle = 90, hjust = 0.5)) +
  guides(fill = guide_colorbar(title = "log(FPKM+1)"))
print(p)
