# @figsize 8.4 6.4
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

suppressPackageStartupMessages({library(tidyverse); library(grid); library(MetBrewer)})
set.seed(21)
grp_defs <- list(
  list(name = "Four tissues", terms = c("gene expression", "RNA binding", "endonuclease activity", "innate immune response", "response to cadmium ion"),
       rf = c(0.68, 0.70, 0.72, 0.64, 0.71), cnt = c(200, 260, 150, 120, 180), pv = c(12, 8, 15, 22, 6), col = "#E64B35"),
  list(name = "Leaf", terms = c("ADP binding", "polysaccharide binding", "UDP-glycosyltransferase activity", "lipid binding", "wax biosynthetic process", "cellular response to cold"),
       rf = c(0.24, 0.36, 0.46, 0.58, 0.62, 0.64), cnt = c(180, 90, 60, 70, 40, 40), pv = c(18, 9, 8, 6, 5, 4), col = "#66C2D7"),
  list(name = "Stem", terms = c("cell wall biogenesis", "shoot system development", "response to ozone", "stomatal complex development", "microtubule binding"),
       rf = c(0.20, 0.38, 0.38, 0.37, 0.20), cnt = c(60, 45, 30, 35, 60), pv = c(8, 6, 5, 5, 8), col = "#5CC9A5"),
  list(name = "Rhizome", terms = c("structural constituent of cytoskeleton", "response to fungus", "defense response to oomycetes", "response to nematode", "response to sucrose", "cellular response to iron ion"),
       rf = c(0.44, 0.24, 0.35, 0.23, 0.23, 0.35), cnt = c(35, 40, 40, 40, 40, 30), pv = c(8, 9, 10, 10, 10, 7), col = "#7da7ea"),
  list(name = "Root", terms = c("manganese ion binding", "cell wall", "iron ion binding", "defense response", "response to oomycetes"),
       rf = c(0.66, 0.33, 0.28, 0.27, 0.55), cnt = c(220, 120, 100, 90, 25), pv = c(24, 5, 4, 4, 5), col = "#C4A484")
)
rows <- list()
for (gi in seq_along(grp_defs)) {
  gd <- grp_defs[[gi]]
  for (k in seq_along(gd$terms)) {
    rows[[length(rows) + 1]] <- data.frame(Tissue = gd$name, Description = gd$terms[k], RichFactor = gd$rf[k], Count = gd$cnt[k], Pval = gd$pv[k])
  }
}
df0 <- do.call(rbind, rows)
levels_y <- character(0)
for (gi in length(grp_defs):1) {
  terms_g <- rev(grp_defs[[gi]]$terms)
  levels_y <- c(levels_y, paste0(terms_g, "@@", grp_defs[[gi]]$name))
}
df0$yfac <- factor(paste0(df0$Description, "@@", df0$Tissue), levels = levels_y)

band_rects <- list()
y_centers <- c(25.0, 19.5, 14.0, 8.5, 3.0)
ya_bounds <- c(22.5, 16.5, 11.5, 5.5, 0.5)
yb_bounds <- c(27.5, 22.5, 16.5, 11.5, 5.5)
nsub <- 40
for (gi in seq_along(grp_defs)) {
  ramp_cols <- grDevices::colorRampPalette(c(grp_defs[[gi]]$col, "#FFFFFF"))(nsub)
  xs <- seq(-0.66, -0.34, length.out = nsub + 1)
  for (k in seq_len(nsub)) {
    band_rects[[length(band_rects) + 1]] <- data.frame(
      xmin = xs[k], xmax = xs[k + 1], ymin = ya_bounds[gi], ymax = yb_bounds[gi], fill_hex = ramp_cols[k])
  }
}
bdf <- do.call(rbind, band_rects)
gdf_txt <- data.frame(x = -0.56, y = y_centers, lab = sapply(grp_defs, function(g) g$name))

p <- ggplot(df0, aes(x = RichFactor, y = yfac)) +
  geom_rect(data = bdf, aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = fill_hex),
            inherit.aes = FALSE, color = NA) +
  scale_fill_identity() +
  geom_text(data = gdf_txt, aes(x = x, y = y, label = lab), inherit.aes = FALSE,
            color = "black", fontface = "bold", size = 3.5, hjust = 0.5) +
  geom_point(aes(color = Pval, size = Count), alpha = 0.85) +
  geom_hline(yintercept = c(5.5, 11.5, 16.5, 22.5), color = "grey70", linewidth = 0.6) +
  scale_color_gradientn(colors = met.brewer("Cassatt1"), name = "-log10(P-value)") +
  scale_size_continuous(range = c(2, 7.5), name = "Count") +
  scale_y_discrete(labels = function(x) sub("@@.*$", "", x)) +
  coord_cartesian(xlim = c(0.15, 0.82), ylim = c(0.5, 27.5), clip = "off") +
  labs(y = NULL, x = "RichFactor") +
  theme_bw(base_size = 11) +
  theme(axis.text.y = element_text(color = "black", size = 8.2, hjust = 1, margin = margin(r = 2)),
        axis.text.x = element_text(color = "black"), panel.grid.major = element_line(color = "grey90"),
        panel.grid.minor = element_blank(),
        plot.margin = margin(10, 10, 10, 230)) +
  guides(color = guide_colorbar(order = 2), size = guide_legend(order = 1))
print(p)
