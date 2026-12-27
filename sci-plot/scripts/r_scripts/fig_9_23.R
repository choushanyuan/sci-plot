# @figsize 10.2 6.8
suppressPackageStartupMessages({library(tidyverse); library(scales); library(ggh4x); library(MetBrewer)})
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

set.seed(23)
phyla <- c("Proteobacteria", "Bacteroidetes", "Cyanobacteria", "Actinobacteria", "Firmicutes",
           "Planctomycetes", "Chlamydiae", "PhylaUnknown", "others", "Verrucomicrobia",
           "Fusobacteria", "Spirochaetae", "Lentisphaerae")
types_info <- list(
  list(type = "Biofilm Swab", trials = c("1", "2")),
  list(type = "Oyster Larvae", trials = c("1", "2")),
  list(type = "Rearing Water", trials = c("1", "2", "3"))
)
day_cyc <- c("5", "12", "8", "9")
rows <- list()
for (ti in types_info) {
  for (tr in ti$trials) {
    for (di in seq_along(day_cyc)) {
      dy <- day_cyc[di]
      # 2 samples per Day panel
      for (k in 1:2) {
        smp <- paste(ti$type, tr, dy, k, sep = "_")
        # Dominant Proteobacteria (~70-85%) plus Bacteroidetes/Firmicutes etc -> mostly dark fills
        p1 <- runif(1, 58, 84)
        p2 <- runif(1, 4, 15)
        rest <- 100 - p1 - p2
        w_rest <- runif(length(phyla) - 2, 1, 5)
        w_rest <- w_rest / sum(w_rest) * rest
        vals <- c(p1, p2, w_rest)
        names(vals) <- phyla
        for (nm in phyla) {
          rows[[length(rows) + 1]] <- data.frame(Type = ti$type, Trial = tr, Day = dy, Samples = smp,
            Taxa = nm, number = vals[[nm]] / 100, stringsAsFactors = FALSE)
        }
      }
    }
  }
}
df <- do.call(rbind, rows)
df$Day <- factor(df$Day, levels = unique(day_cyc))
# Keep Type/Trial factor levels in desired order
df$Type <- factor(df$Type, levels = c("Biofilm Swab", "Oyster Larvae", "Rearing Water"))
df$Trial <- factor(df$Trial, levels = c("1", "2", "3"))
df <- df %>% mutate(Taxa = fct_reorder(Taxa, number, .fun = mean, .desc = TRUE))

pal <- c("#E64B35FF", "#4DBBD5FF", "#00A087FF", "#7294D4", "#F39B7FFF", "#7294D4",
         "#F39B7FFF", "#7294D4", "#F39B7FFF", "#7294D4", "#91D1C2FF", "#E6A0C4",
         "#4DBBD5FF", "#00A087FF", "#91D1C2FF", "#E6A0C4", "#4DBBD5FF", "#00A087FF",
         "#7294D4", "#E6A0C4", "#7294D4", "#00A087FF", "#91D1C2FF", "#7294D4")

p <- ggplot(df, aes(Samples, number, fill = Taxa)) +
  geom_col(position = "stack", color = "white", linewidth = 0.08, width = 0.96) +
  facet_nested(. ~ Type + Trial + Day, drop = TRUE, scale = "free", space = "free", switch = "x",
               strip = strip_nested(background_x = elem_list_rect(fill = pal), by_layer_x = FALSE)) +
  coord_cartesian(clip = "off") +
  scale_fill_manual(values = c("#435B6B", "#2B3D52", "#5E6F42", "#4F7A56", "#D9825B", "#C96F53", "#A85A56", "#6B4B5E", "#B59442", "#C49A2C", "#9E5828", "#8C3B48", "#5A6E88"), breaks = levels(df$Taxa)) +
  labs(x = NULL, y = "Percent Phyla Abundance", fill = "Phylum") +
  scale_y_continuous(expand = c(0, 0), labels = scales::percent) +
  theme(strip.background = element_rect(fill = "white", color = "black", linewidth = 0.3),
        panel.spacing = unit(0, "lines"), axis.text.x = element_blank(), axis.ticks.x = element_blank(),
        legend.key = element_blank(), legend.key.width = unit(0.5, "cm"), legend.key.height = unit(0.35, "cm"),
        panel.grid.major = element_blank(), panel.grid.minor = element_blank(), panel.background = element_blank(),
        strip.text.x = element_text(size = 8, color = "black")) +
  guides(fill = guide_legend(ncol = 1))
print(p)
