# @figsize 8.2 7.8
suppressPackageStartupMessages({library(tidyverse); library(ggh4x)})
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

pos_c <- c("U.A.E.", "Poland", "Vietnam", "Australia", "Guatemala", "Denmark", "Switzerland", "Amsterdam",
           "Iceland", "Argentina", "Canada", "Thailand", "Brazil", "Scotland", "Spain", "France", "Austria", "Fiji", "Israel")
neg_c <- c("Costa Rica", "Japan", "Lithuania", "Netherlands", "Dominican Republic", "Venezuela", "Belgium",
           "Mexico", "Nicaragua", "Taiwan", "Peru", "U.K.", "Ecuador", "Sweden", "Ireland", "Sao Tome",
           "Sao Tome & Principe", "South Africa", "Vanuatu", "Puerto Rico")
pos_v <- c(0.205, 0.19, 0.18, 0.175, 0.165, 0.155, 0.145, 0.14, 0.13, 0.125, 0.12, 0.115, 0.09, 0.075, 0.065, 0.058, 0.055, 0.052, 0.045)
neg_v <- -c(0.045, 0.06, 0.07, 0.08, 0.11, 0.13, 0.145, 0.155, 0.165, 0.17, 0.175, 0.185, 0.23, 0.26, 0.34, 0.42, 0.46, 0.52, 0.57, 0.60)
df <- data.frame(id = c(pos_c, neg_c), value = c(pos_v, neg_v)) %>% arrange(desc(value))
dff <- df %>% mutate(col = case_when(value >= 0 ~ "#7294D4", TRUE ~ "#FBA72A"))
dff$id <- factor(dff$id, levels = dff$id %>% unique() %>% rev())
p <- dff %>% ggplot() +
  geom_col(aes(x = value, y = id, fill = I(col)), linewidth = 0.1, color = "black") +
  geom_text(aes(x = ifelse(value > 0, -0.005, 0.005), y = id, label = id, color = I(col)),
            hjust = ifelse(dff$value > 0, 1, 0), size = 10, size.unit = "pt") +
  geom_vline(xintercept = 0, color = "grey40", linewidth = 0.5) +
  scale_x_continuous(limits = c(-0.6, 0.3), breaks = c(-0.6, -0.4, -0.2, 0),
                     guide = guide_axis(cap = TRUE),
                     sec.axis = dup_axis(breaks = c(0, 0.1, 0.2, 0.3), guide = guide_axis(cap = TRUE))) +
  scale_y_discrete(expand = c(0.02, 0.02)) +
  coord_cartesian(clip = "off") +
  theme(panel.background = element_blank(), plot.background = element_blank(), axis.text.y = element_blank(),
        axis.title = element_blank(), axis.line.x = element_line(color = "black"), axis.ticks.y = element_blank(),
        legend.position = "none", axis.text.x = element_text(size = 10, color = "black"),
        plot.margin = margin(0.5, 0.5, 0.5, 2.5, "cm"))
print(p)
