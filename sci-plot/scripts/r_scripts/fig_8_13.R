# @figsize 11.0 5.2
suppressPackageStartupMessages({library(tidyverse); library(legendry); library(ggforce); library(RColorBrewer)})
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

set.seed(33)
pathways <- c("TCR.Signaling", "Stress_response", "Pro_apoptosis", "NFKB_Signaling", "Naive", "MAPK_Signaling",
              "Exhaustion", "Cytokine_Cytokine.receptor", "Anergy", "Adhesion", "Activation_Effector_function")
# Samples matching book bottom labels:
# Group_1: D30_Arm (TCM, TEM), D30_Cl13 (Tint, Tprog, Ttex), D8_Arm (MPEC, SLEC), D8_Cl13 (Tint, Tprog)
# Let's map exact structure from book Fig 8.12 bottom two lines:
# Outer layer (line 1 from bottom): D30_Arm, D30_Cl13, D8_Arm, D8_Cl13
# Inner layer (line 2 from bottom): TCM, TEM, Tint, Tprog, Ttex, MPEC, SLEC, Tint, Tprog (9 groups) -> total ~31 columns
sample_specs <- list(
  list(g1 = "D30_Arm", g2 = "TCM", n = 3),
  list(g1 = "D30_Arm", g2 = "TEM", n = 3),
  list(g1 = "D30_Cl13", g2 = "Tint", n = 3),
  list(g1 = "D30_Cl13", g2 = "Tprog", n = 4),
  list(g1 = "D30_Cl13", g2 = "Ttex", n = 4),
  list(g1 = "D8_Arm", g2 = "MPEC", n = 3),
  list(g1 = "D8_Arm", g2 = "SLEC", n = 4),
  list(g1 = "D8_Cl13", g2 = "Tint", n = 4),
  list(g1 = "D8_Cl13", g2 = "Tprog", n = 4)
)
srows <- list(); sid <- 0
for (sp in sample_specs) {
  for (k in seq_len(sp$n)) {
    sid <- sid + 1
    smp_name <- paste0(tolower(sp$g2), k)  # avoid "." in sample names (book note: avoid '.' in text)
    for (pw in pathways) {
      sc <- rnorm(1, mean = ifelse(pw == "Naive" & sp$g1 == "D8_Arm", 1.2, ifelse(pw %in% c("TCR.Signaling", "Stress_response", "Exhaustion", "Adhesion", "Activation_Effector_function"), 0.4, -0.2)), sd = 0.9)
      srows[[length(srows) + 1]] <- data.frame(Pathway = pw, Sample = smp_name, Score = max(-2.5, min(2.5, sc)), Group_1 = sp$g1, Group_2 = sp$g2)
    }
  }
}
nested <- do.call(rbind, srows)
nested$Pathway <- factor(nested$Pathway, levels = rev(pathways))
nested$Group_1 <- factor(nested$Group_1, levels = c("D30_Arm", "D30_Cl13", "D8_Arm", "D8_Cl13"))
nested$Group_2 <- factor(nested$Group_2, levels = unique(nested$Group_2))
nested$Sample <- factor(nested$Sample, levels = unique(nested$Sample))

p <- ggplot(nested, aes(x = interaction(Sample, Group_2, Group_1, sep = "."), y = Pathway, fill = Score)) +
  ggforce::geom_shape(radius = unit(0.25 * 0.7, "cm"), expand = unit(0.4 * 0.7, "cm")) +
  scale_fill_gradient2(low = "#69AADB", mid = "white", high = "#D45590", midpoint = 0, name = "Activation score") +
  guides(x = legendry::guide_axis_nested(type = "box",
    key = key_range_auto(sep = "\\."), drop_zero = FALSE, pad_discrete = 0.5,
    levels_text = list(element_blank(), element_text(color = "black", face = "bold", size = 8), element_text(color = "black", face = "bold")),
    levels_box = list(element_rect(fill = c("#FB9A99", "#FDBF6F", "#FF7F00", "#CAB2D6"), color = "black"),
                      element_rect(fill = c("#A6CEE3", "#1F78B4", "#B2DF8A", "#33A02C"), color = "black")))) +
  theme_minimal() +
  theme(axis.ticks = element_blank(), axis.text.y = element_text(size = 9, color = "black"),
        axis.title = element_blank(), panel.grid = element_blank(),
        legend.key.height = unit(1, "null"), legend.title.position = "left",
        legend.title = element_text(angle = 90, vjust = 0.5, hjust = 0.5))
print(p)
