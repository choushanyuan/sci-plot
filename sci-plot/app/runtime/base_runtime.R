# Unified R graphics runtime for sci-plot studio (compatible with ggplot2 3.x & 4.x / S7).

options(warn = -1, stringsAsFactors = FALSE)
if (!exists("is.waive", mode = "function")) is.waive <- function(x) inherits(x, "waiver")
if (.Platform$OS.type == "windows") {
  try(grDevices::windowsFonts(sans = grDevices::windowsFont("Microsoft YaHei")), silent = TRUE)
}
suppressPackageStartupMessages({
  library(ggplot2)
  library(grid)
})

# Preload common packages & datasets so textbook R scripts run out of the box
# Fast on-demand package loading: core plotting stack always loaded (<0.8s startup),
# domain extensions loaded only when referenced in the target script (saves ~4.2s per render).
.load_pkgs_base <- c("dplyr", "tidyr", "tibble", "scales", "patchwork")
.load_pkgs_all <- c("dplyr", "tidyr", "tibble", "scales", "ggrepel", "ggtext", "patchwork", "ggpubr",
              "ggh4x", "viridis", "RColorBrewer", "ggthemes", "ggalluvial", "ggvenn", "eulerr",
              "ComplexHeatmap", "circlize", "pheatmap", "corrplot", "survival", "survminer",
              "ggsurvfit", "vegan", "ggtree", "ggforce", "ggbeeswarm", "ggdist", "waffle",
              "gggenes", "geomtextpath", "ggpointdensity", "gghighlight", "ggstream", "ggHoriPlot",
              "ggtern", "ggpattern", "ggbreak", "plotrix", "agricolae", "GGally", "jstable",
              "ggimage", "ggprism", "legendry", "shadowtext", "packcircles", "treemapify",
              "ggupset", "rstatix", "MetBrewer", "wesanderson", "scico", "ggExtra", "multcompView")
for (pkg in .load_pkgs_base) {
  suppressPackageStartupMessages(try(library(pkg, character.only = TRUE), silent = TRUE))
}
.load_pkg_patterns <- list(
  ggrepel="geom_text_repel|geom_label_repel", ggtext="ggtext|element_markdown|geom_richtext",
  ggpubr="ggpubr|stat_compare_means|ggbarplot|ggboxplot", ggh4x="ggh4x|guide_axis_nested|facet_nested",
  viridis="viridis", RColorBrewer="brewer\\.pal|RColorBrewer",
  ggthemes="theme_economist|theme_wsj|ggthemes|theme_few|theme_tufte",
  ggalluvial="geom_alluvium|geom_stratum|ggalluvial", ggvenn="ggvenn", eulerr="eulerr|euler\\(",
  ComplexHeatmap="ComplexHeatmap|Heatmap\\(|HeatmapAnnotation", circlize="circlize|circos\\.|chordDiagram",
  pheatmap="pheatmap", corrplot="corrplot", survival="survfit\\(|Surv\\(", survminer="ggsurvplot|survminer",
  ggsurvfit="ggsurvfit", vegan="vegan|mantel\\(|metaMDS", ggtree="ggtree",
  ggforce="geom_circle|geom_mark_ellipse|ggforce", ggbeeswarm="geom_quasirandom|geom_beeswarm",
  ggdist="stat_slabinterval|ggdist|stat_halfeye", waffle="waffle|geom_waffle",
  gggenes="geom_gene_arrow", geomtextpath="geom_textpath|geom_textcurve|geomtextpath",
  ggpointdensity="geom_pointdensity", gghighlight="gghighlight", ggstream="geom_stream",
  ggHoriPlot="geom_horizon", ggtern="ggtern", ggpattern="geom_bar_pattern",
  ggbreak="scale_y_break|scale_x_break", plotrix="plotrix|floating\\.pie",
  agricolae="agricolae|LSD\\.test|HSD\\.test", GGally="ggpairs|GGally", ggimage="geom_image",
  ggprism="ggprism|theme_prism", legendry="legendry", shadowtext="shadowtext",
  packcircles="packcircles|circleLayoutVertices", treemapify="geom_treemap", ggupset="geom_upset",
  rstatix="rstatix|wilcox_test|t_test\\(", MetBrewer="MetBrewer|met\\.brewer",
  wesanderson="wesanderson|wes_palette", scico="scico", ggExtra="ggMarginal", multcompView="multcompView|multcompLetters"
)
.sci_load_script_pkgs <- function(code_txt) {
  for (nm in names(.load_pkg_patterns)) {
    if (grepl(.load_pkg_patterns[[nm]], code_txt, perl = TRUE)) {
      suppressPackageStartupMessages(try(library(nm, character.only = TRUE), silent = TRUE))
    }
  }
  invisible(TRUE)
}
.sci_load_all_pkgs <- function() {
  for (pkg in .load_pkgs_all) suppressPackageStartupMessages(try(library(pkg, character.only = TRUE), silent = TRUE))
  invisible(TRUE)
}
if (exists("script_path") && is.character(script_path) && file.exists(script_path)) {
  .src_txt <- paste(readLines(script_path, warn = FALSE, encoding = "UTF-8"), collapse = "\n")
  .sci_load_script_pkgs(.src_txt)
  rm(.src_txt)
}

try(data(gapminder, package = "gapminder", envir = globalenv()), silent = TRUE)
try(penguins <- palmerpenguins::penguins, silent = TRUE)
if (exists("gapminder", envir = globalenv())) {
  gm <- get("gapminder", envir = globalenv())
  gdp_obj <- tryCatch(dplyr::filter(gm, year == 2002), error = function(e) gm)
  assign("gdp", gdp_obj, envir = globalenv())
}
select <- dplyr::select; filter <- dplyr::filter; mutate <- dplyr::mutate

.scistate <- new.env()
.scistate$plots <- list()
.sci_record <- function(x) {
  .scistate$plots[[length(.scistate$plots) + 1]] <- x
}

# Palette override wrappers
.scipal <- function() {
  s <- Sys.getenv("SCIPLOT_PALETTE_HEX", "")
  if (!nzchar(s)) return(NULL)
  cols <- strsplit(s, ",", fixed = TRUE)[[1]]
  cols[nzchar(cols)]
}

dedup_args <- function(args) {
  nms <- names(args)
  if (is.null(nms)) return(args)
  keep <- rep(TRUE, length(args))
  non_empty <- which(!is.na(nms) & nzchar(nms))
  # keep last occurrence of named args
  for (i in non_empty) {
    later_same <- non_empty[non_empty > i & nms[non_empty] == nms[i]]
    if (length(later_same) > 0) keep[i] <- FALSE
  }
  args[keep]
}

wrap_manual_scale <- function(orig_fn) {
  force(orig_fn)
  function(...) {
    args <- dedup_args(list(...))
    pal <- .scipal()
    if (!is.null(pal) && length(pal) >= 1) {
      nms <- names(args)
      if (!is.null(args$values)) {
        v <- args$values
        if (!is.null(names(v))) {
          cols_use <- rep(pal, length.out = length(v))
          names(cols_use) <- names(v)
          args$values <- cols_use
        } else {
          args$values <- rep(pal, length.out = 64)
        }
      } else if (length(args) >= 1 && (is.null(nms) || !nzchar(nms[1]))) {
        # Positional first argument IS values in scale_*_manual(values, ...)
        args[[1]] <- rep(pal, length.out = 64)
        if (is.null(names(args))) names(args) <- rep("", length(args))
        names(args)[1] <- "values"
      } else {
        args$values <- rep(pal, length.out = 64)
      }
    }
    do.call(orig_fn, args)
  }
}

# Manual scales are intentionally NOT wrapped at build time to avoid double-override & level shifts.
# Palette overrides are applied once right before drawing via apply_post_palette_override().

wrap_gradn_scale <- function(orig_fn) {
  force(orig_fn)
  function(...) {
    args <- dedup_args(list(...))
    pal <- .scipal()
    if (!is.null(pal) && length(pal) >= 2) {
      args$colours <- pal
      args$colors <- pal
    }
    do.call(orig_fn, args)
  }
}
assign("scale_color_gradientn", wrap_gradn_scale(ggplot2::scale_color_gradientn), envir = globalenv())
assign("scale_fill_gradientn", wrap_gradn_scale(ggplot2::scale_fill_gradientn), envir = globalenv())

# Recursive font scaling over grob tree (works for gg, patchwork, ggtree via grid.grabExpr)
scale_grob_fonts <- function(g, factor = 1) {
  if (is.null(g)) return(g)
  if (is.list(g$gp) && !is.null(g$gp$fontsize)) {
    fs <- g$gp$fontsize
    if (is.numeric(fs)) g$gp$fontsize <- fs * factor
  }
  if (!is.null(g$children) && length(g$children) > 0 && is.list(g$children)) {
    ch <- g$children
    for (i in seq_along(ch)) ch[[i]] <- scale_grob_fonts(ch[[i]], factor)
    g$children <- ch
  }
  # gtable layout grobs can also live directly in $grobs
  if (!is.null(g$grobs) && is.list(g$grobs) && inherits(g, "gtable")) {
    gs <- g$grobs
    for (i in seq_along(gs)) gs[[i]] <- scale_grob_fonts(gs[[i]], factor)
    g$grobs <- gs
  }
  g
}

# Recursively set CJK font on text grobs whose labels contain non-ASCII characters
apply_cjk_font_to_grobs <- function(g) {
  if (is.null(g)) return(g)
  if (!is.null(g$label) && is.character(g$label)) {
    lbls <- as.character(g$label)
    has_nonascii <- any(tryCatch(grepl("[^\x01-\x7F]", lbls), error = function(e) FALSE))
    if (has_nonascii) {
      g$gp$fontfamily <- "Microsoft YaHei"
      g$gp$font <- g$gp$font %||% 1
    }
  }
  if (!is.null(g$children) && length(g$children) > 0) {
    for (i in seq_along(g$children)) g$children[[i]] <- apply_cjk_font_to_grobs(g$children[[i]])
  }
  if (!is.null(g$grobs) && length(g$grobs) > 0) {
    for (i in seq_along(g$grobs)) g$grobs[[i]] <- apply_cjk_font_to_grobs(g$grobs[[i]])
  }
  g
}
`%||%` <- function(a, b) if (is.null(a)) b else a


# Apply user palette to non-manual / named-space / positional scales right before drawing
apply_post_palette_override <- function(obj) {
  pal <- .scipal()
  if (is.null(pal) || length(pal) == 0) return(obj)
  if (inherits(obj, "patchwork")) {
    for (i in seq_along(obj)) {
      try(obj[[i]] <- apply_post_palette_override(obj[[i]]), silent = TRUE)
    }
    return(obj)
  }
  if (!inherits(obj, "ggplot")) return(obj)
  # Determine whether fill / colour scales are continuous or discrete
  sc_list <- tryCatch(obj$scales$scales, error = function(e) list())
  scale_kind <- function(ae) {
    for (s in sc_list) {
      aes_nms <- tryCatch(s$aesthetics, error = function(e) character(0))
      if (ae %in% aes_nms) {
        if (any(grepl("ScaleContinuous", class(s)))) return("continuous")
        return("discrete")
      }
    }
    # Check mapping data type for layers / main mapping
    for (ly in obj$layers) {
      ae_q <- ly$mapping[[ae]]
      if (is.null(ae_q)) ae_q <- obj$mapping[[ae]]
      if (!is.null(ae_q)) {
        sym_txt <- tryCatch(rlang::as_label(ae_q), error = function(e) "")
        if (nzchar(sym_txt) && !is.null(obj$data) && is.data.frame(obj$data) && sym_txt %in% names(obj$data)) {
          vals <- obj$data[[sym_txt]]
          if (is.numeric(vals) && length(unique(vals[!is.na(vals)])) > 8) return("continuous")
          return("discrete")
        }
      }
    }
    # Check if any layer maps fill / colour in its mapping
    has_map <- FALSE
    for (ly in obj$layers) {
      if (!is.null(ly$mapping[[ae]]) || !is.null(obj$mapping[[ae]])) has_map <- TRUE
    }
    if (!has_map) return("none")
    "discrete"
  }
  # Geom types that inherently use fill (bar, col, boxplot, violin, area, density) even without aes(fill=...) if palette chosen
  geom_types <- unique(unlist(lapply(obj$layers, function(ly) class(ly$geom)[1])))
  fill_geom_hint <- any(grepl("Bar|Col|Boxplot|Violin|Area|Density|Tile|Ribbon|Ridge|Crossbar", geom_types))
  col_geom_hint <- any(grepl("Point|Line|Smooth|Segment|Boxplot|Violin", geom_types))

  kf <- scale_kind("fill")
  if (kf == "continuous") {
    obj <- suppressMessages(obj + ggplot2::scale_fill_gradientn(colours = pal, na.value = "grey90"))
  } else if (kf == "discrete" || (kf == "none" && fill_geom_hint && is.null(obj$mapping$fill) == FALSE)) {
    obj <- suppressMessages(obj + ggplot2::scale_fill_manual(values = rep(pal, length.out = 64), na.value = "grey80"))
  } else if (kf == "none" && fill_geom_hint) {
    # Only apply fill override if original fill scale existed (don't override explicit constant fill colors)
    has_fill_sc <- any(vapply(sc_list, function(s) "fill" %in% tryCatch(s$aesthetics, error = function(e) character(0)), logical(1)))
    if (has_fill_sc) obj <- suppressMessages(obj + ggplot2::scale_fill_manual(values = rep(pal, length.out = 64), na.value = "grey80"))
  }

  kc <- scale_kind("colour")
  if (kc == "continuous") {
    obj <- suppressMessages(obj + ggplot2::scale_color_gradientn(colours = pal, na.value = "grey90"))
  } else if (kc == "discrete") {
    obj <- suppressMessages(obj + ggplot2::scale_color_manual(values = rep(pal, length.out = 64), na.value = "grey80"))
  } else if (kc == "none") {
    has_col_sc <- any(vapply(sc_list, function(s) "colour" %in% tryCatch(s$aesthetics, error = function(e) character(0)), logical(1)))
    if (has_col_sc) obj <- suppressMessages(obj + ggplot2::scale_color_manual(values = rep(pal, length.out = 64), na.value = "grey80"))
  }
  obj
}

draw_object_with_font_scale <- function(obj, font_scale = 1) {
  obj <- tryCatch(apply_post_palette_override(obj), error = function(e) obj)
  if (inherits(obj, c("gg", "ggplot", "patchwork")) && requireNamespace("ggplot2", quietly = TRUE)) {
    # Force every text theme element with empty family to Microsoft YaHei if plot contains non-ASCII text
    txt_all <- paste(tryCatch(deparse(obj, width.cutoff = 500), error = function(e) character(0)), collapse = " ")
    if (grepl("[^\x01-\x7F]", txt_all)) {
      obj <- tryCatch(obj + ggplot2::theme(
        text = ggplot2::element_text(family = "Microsoft YaHei"),
        axis.title = ggplot2::element_text(family = "Microsoft YaHei"),
        axis.text = ggplot2::element_text(family = "Microsoft YaHei"),
        legend.title = ggplot2::element_text(family = "Microsoft YaHei"),
        legend.text = ggplot2::element_text(family = "Microsoft YaHei"),
        plot.title = ggplot2::element_text(family = "Microsoft YaHei"),
        plot.subtitle = ggplot2::element_text(family = "Microsoft YaHei"),
        plot.caption = ggplot2::element_text(family = "Microsoft YaHei"),
        plot.tag = ggplot2::element_text(family = "Microsoft YaHei")
      ), error = function(e) obj)
    }
  }
  # Always capture grob tree once so CJK text grobs (incl. geom_text/grid.text) are reliably font-fixed
  g <- tryCatch(grid::grid.grabExpr(print(obj)), error = function(e) NULL)
  if (!is.null(g)) {
    g <- tryCatch(apply_cjk_font_to_grobs(g), error = function(e) g)
    grid::grid.newpage()
    if (abs(font_scale - 1) >= 1e-4) g <- scale_grob_fonts(g, font_scale)
    grid::grid.draw(g)
  } else {
    print(obj)
  }
  invisible(TRUE)
}

# Incremental expression parser: never lets one broken line discard the whole file
parse_incremental <- function(lines) {
  blocks <- list()
  buf <- ""
  flush <- function() {
    if (!nzchar(trimws(buf))) return()
    ex <- tryCatch(parse(text = buf, encoding = "UTF-8"), error = function(e) NULL)
    if (!is.null(ex) && length(ex) > 0) {
      for (e1 in ex) blocks[[length(blocks) + 1]] <<- e1
      buf <<- ""
    }
  }
  for (ln in lines) {
    buf <- paste0(buf, if (nzchar(buf)) "\n" else "", ln)
    # Attempt parse if buffer looks complete at end of line (balanced braces/quotes heuristics + parse test)
    ts <- trimws(ln)
    ends_open <- grepl("[[({,+%>%|<>~*/:=-]$", ts)
    if (!ends_open) {
      ex <- tryCatch(parse(text = buf, encoding = "UTF-8"), error = function(e) NULL)
      if (!is.null(ex)) {
        for (e1 in ex) blocks[[length(blocks) + 1]] <- e1
        buf <- ""
      } else {
        # If line alone parses, drop broken buffered continuation and use line alone
        ex_ln <- tryCatch(parse(text = ln, encoding = "UTF-8"), error = function(e) NULL)
        if (!is.null(ex_ln)) {
          for (e1 in ex_ln) blocks[[length(blocks) + 1]] <- e1
          buf <- ""
        } else if (nchar(buf) > 6000) {
          buf <- ""
        }
      }
    }
  }
  if (nzchar(trimws(buf))) flush()
  blocks
}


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
