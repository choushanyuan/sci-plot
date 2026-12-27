# @figsize 7.8 6.8
suppressPackageStartupMessages({library(tidyverse); library(MetBrewer); library(ggh4x)})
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

genes <- c("KRT13", "SMYD1", "CHRNA9", "REN", "STXBP5L", "FLG", "CTNNA2", "BGLAP", "OR7D2", "OR2W3",
           "NELL1", "LPO", "KRT31", "ZFP57", "WNT6", "TSPEAR", "TRIM72", "METTL24", "HOXD4")
# Book table gives first 3 rows: KRT13 -0.592/0.0509, SMYD1 -0.533/0.0256, CHRNA9 -0.395/0.0605
# Figure displays 19 genes sorted by cor ascending
cor_v  <- c(-0.592, -0.533, -0.395, -0.38, -0.36, -0.35, -0.34, -0.31, -0.27, -0.10,
             0.01,  0.03,  0.11,  0.13, 0.19, 0.21, 0.25, 0.36, 0.41)
pv_v   <- c(0.0509, 0.0256, 0.0605, 0.0042, 0.0254, 0.0361, 0.0509, 0.0368, 0.0447, 0.0504,
            0.0727, 0.0738, 0.003, 0.045, 0.0255, 0.0445, 0.0611, 0.0605, 0.0365)
df <- data.frame(gene_1 = "B2M", gene_2 = genes, cor = cor_v, pvalue = pv_v) %>% arrange(cor)
df$gene_2 <- factor(df$gene_2, levels = df$gene_2)
pvalue <- round(df$pvalue, digits = 4)
p <- df %>% ggplot(aes(cor, gene_2)) +
  geom_segment(aes(yend = gene_2, xend = 0), linewidth = 0.8, color = "black") +
  geom_point(aes(size = abs(cor), color = pvalue)) +
  labs(x = "\nCorrelation", y = NULL) +
  geom_vline(xintercept = 0, color = "grey50") +
  scale_color_gradientn(colors = met.brewer("VanGogh2")) +
  ggtitle(label = "B2M") +
  guides(y.sec = guide_axis_manual(labels = pvalue, color = ifelse(pvalue < 0.05, "red", "black")),
         x.sec = "axis", color = guide_colorbar(barwidth = unit(0.5, "cm"), barheight = unit(7, "cm"))) +
  theme(plot.title = element_text(color = "black", vjust = 0.5, hjust = 0.5),
        plot.margin = unit(c(0.5, 0.5, 0.5, 0.5), units = "cm"),
        panel.grid = element_line(color = "grey40", linewidth = 0.2, linetype = 2),
        plot.background = element_blank(), panel.background = element_blank(),
        axis.line = element_line(colour = "black"), axis.text.x.top = element_blank(),
        axis.ticks.x.top = element_blank(), axis.ticks.y.right = element_blank())
print(p)
