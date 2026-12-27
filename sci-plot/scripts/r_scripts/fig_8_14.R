# @figsize 11.4 5.6
suppressPackageStartupMessages({library(tidyverse); library(legendry); library(ggtext)})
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

set.seed(15)
samples <- c("WCM071_P1", "WCM071_P2", "WCM065_P", "WCM078_M", "WCM010_P", "WCM078_M2", "WCM019_P",
             "WCM018_M", "WCM068_M", "WCM088_P", "WCM068_M1", "WCM010_P", "WCM083_P", "WCM010_M2", "WCM010_M3",
             "WCM018_M2", "WCM018_P", "WCM072_P", "WCM075_P", "WCM045_P", "WCM045_M", "WCM062_P", "WCM067_M",
             "WCM062_M", "WCM081_P", "WCM068_P", "WCM056_P", "WCM053_P", "WCM010_P", "WCM084_P", "WCM073_P",
             "WCM083_M", "WCM083_M", "WCM072_P", "WCM084_P", "WCM078_P", "WCM085_P")[1:35]
rows_spec <- data.frame(
  row_name = c("Sex", "Chemotherapy history", "Check point inhibitor history", "UCB History", "Smoking history", "Tissue site", "Primary Metastatic", "WES RNA-seq"),
  group_title = c("Sex", "Chemotherapy\nhistory", "Check point\ninhibitor history", "UCB History", "Smoking history", "Tissue site", "Primary\nMetastatic", "WES\nRNA-seq"),
  stringsAsFactors = FALSE
)
# Build long format values: paste(name, value) for unique mapping
mk_vals <- function(n, opts, probs) sample(opts, n, replace = TRUE, prob = probs)
mat_list <- list(
  Sex = mk_vals(35, c("M", "F"), c(0.65, 0.35)),
  `Chemotherapy history` = sample(c("N", "Y"), 35, replace = TRUE, prob = c(0.6, 0.4)),
  `Check point inhibitor history` = sample(c("N", "Y"), 35, replace = TRUE, prob = c(0.45, 0.55)),
  `UCB History` = sample(c("N", "Y"), 35, replace = TRUE, prob = c(0.75, 0.25)),
  `Smoking history` = sample(c("N", "Y"), 35, replace = TRUE, prob = c(0.7, 0.3)),
  `Tissue site` = mk_vals(35, c("Renal pelvis", "Ureter", "Bone", "RetroPeritoneum", "Lung", "Adrenal gland", "Peritoneum", "Lymph node", "Liver", "Mediastinum"), rep(0.1, 10)),
  `Primary Metastatic` = mk_vals(35, c("Primary", "Metastatic", "Local recurrence"), c(0.4, 0.45, 0.15)),
  `WES RNA-seq` = mk_vals(35, c("WES", "Both", "RNA-seq"), c(0.4, 0.3, 0.3))
)
tib_list <- lapply(names(mat_list), function(nm) {
  data.frame(sample = samples, row_name = nm, value = mat_list[[nm]], stringsAsFactors = FALSE)
})
df_long <- do.call(rbind, tib_list)
df_long$row_name <- factor(df_long$row_name, levels = rev(rows_spec$row_name))
# Unique combined values label as book: paste0(name, " ", value)
df_long$vals_full <- paste0(df_long$row_name, " ", df_long$value)

# Build exact 25-color vector and lookup key_group_lut
lev <- df_long %>% distinct(vals_full, row_name, value) %>% arrange(row_name, value)
col25 <- c("#E6A0C4", "#C6CDF7", "white", "grey40",
           "white", "grey40", "grey40", "grey40", "white",
           "#4e6d58", "#749e89", "#abccbe", "#e3cacf", "#c399a2", "#9f6e71",
           "#41507b", "#7d87b2", "#c2cae3", "#C6CDF7",
           "grey", "grey40", "white", "#78B7C5", "#D3DDDC", "#C6CDF7")
col25 <- col25[seq_len(nrow(lev))]
col_vec <- setNames(col25, lev$vals_full)
lut <- tryCatch(legendry::key_group_lut(lev$vals_full, as.character(lev$row_name)), error = function(e) tryCatch(legendry::key_group_lut(keys = lev$vals_full, groups = as.character(lev$row_name)), error = function(e2) NULL))

p_base <- df_long %>% ggplot(aes(x = sample, y = row_name, fill = vals_full)) +
  geom_tile(color = "black") +
  scale_y_discrete(expand = c(0, 0), labels = function(x) gsub("_", " ", x)) +
  scale_x_discrete(expand = c(0, 0)) +
  scale_fill_manual(values = col_vec, breaks = lev$vals_full, labels = lev$value) +
  labs(x = NULL, y = NULL) +
  theme(axis.ticks = element_blank(),
        axis.text.y = element_text(color = "black", size = 9),
        axis.text.x = element_text(angle = 90, vjust = 0.5, hjust = 1, size = 8, color = "black"),
        legend.title = element_blank(),
        legend.position = "bottom",
        legend.key.spacing.y = unit(0, "cm"), legend.key.spacing.x = unit(0.2, "cm"),
        legend.key.height = unit(0.38, "cm"), legend.key.width = unit(0.38, "cm"),
        legend.text = element_text(size = 7.5), legend.background = element_blank())
p <- if (!is.null(lut)) p_base + guides(fill = legendry::guide_legend_group(key = lut, title = NULL, ncol = 8, direction = "horizontal")) else p_base
print(p)
