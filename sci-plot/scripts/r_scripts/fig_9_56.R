# @figsize 9.2 6.6
suppressPackageStartupMessages({library(tidyverse); library(ggtext); library(rstatix); library(ggsci); library(ggprism); library(ggh4x); library(ggpubr)})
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

set.seed(56)
# Wide table with columns: count, type (row facet: 2 levels), 'MP diversity' (D1,D3,D6), 'Fungicide application' (F1,F2), 'Plant community' (P1,P2)
rows <- list()
# Generate independent columns per row type with tailored means to yield exact 3 non-ns tests
# Row type 1: Copies of ARGs per cell (0.10-0.25)
n1 <- 60
mp1 <- c(rnorm(n1, 0.145, 0.022), rnorm(n1, 0.175, 0.022), rnorm(n1, 0.148, 0.024))
fung1 <- c(rnorm(n1, 0.175, 0.026), rnorm(n1, 0.176, 0.026))
plc1 <- c(rnorm(n1, 0.175, 0.025), rnorm(n1, 0.178, 0.025))
for (i in 1:n1) {
  for (lvl in 1:3) {
    rows[[length(rows) + 1]] <- data.frame(
      count = mp1[(lvl - 1) * n1 + i], type = "Copies of ARGs<br>per cell",
      `MP diversity` = c("D1", "D3", "D6")[lvl], `Fungicide application` = c("F1", "F2")[sample(1:2, 1)],
      `Plant community` = c("P1", "P2")[sample(1:2, 1)], check.names = FALSE
    )
  }
}
# Fix: building rows above mismatches wide semantics. Build a clean long-per-comparison design:
# Each row is an observation with (type, name, value) after pivot_longer. Instead build 6 long blocks directly with book's wide->long behavior equivalent:
rows <- list()
add_block <- function(tp_lab, nm_col, grp_vals, vecs) {
  # grp_vals: vector of group labels for each vector in vecs
  for (g in seq_along(grp_vals)) {
    for (v in vecs[[g]]) {
      d <- data.frame(count = v, type = tp_lab, stringsAsFactors = FALSE)
      # Assign values in all 3 columns so pivot_longer creates blocks for all 3 names; better: create per (type,name) directly
    }
  }
}
# Construct tidy long data directly matching the structure of pivot_longer result:
# type: 2 levels, name: 3 levels, value: group labels per name
mk_long <- function(tp_lab, name_lab, groups, mats) {
  out <- list()
  for (g in seq_along(groups)) {
    for (v in mats[[g]]) {
      out[[length(out) + 1]] <- data.frame(count = v, type = tp_lab, name = name_lab, value = groups[g], stringsAsFactors = FALSE)
    }
  }
  do.call(rbind, out)
}
d1 <- mk_long("Copies of ARGs<br>per cell", "MP diversity", c("D1", "D3", "D6"),
              list(rnorm(45, 0.145, 0.022), rnorm(45, 0.176, 0.022), rnorm(45, 0.150, 0.025)))
d2 <- mk_long("Copies of ARGs<br>per cell", "Fungicide application", c("Non<br>fungicide", "Fungicide"),
              list(rnorm(45, 0.172, 0.025), rnorm(45, 0.173, 0.025)))
d3 <- mk_long("Copies of ARGs<br>per cell", "Plant community", c("Multi<br>species", "Mono<br>species"),
              list(rnorm(45, 0.174, 0.026), rnorm(45, 0.173, 0.025)))
d4 <- mk_long("ARG richness", "MP diversity", c("D1", "D3", "D6"),
              list(rnorm(45, 175, 24), rnorm(45, 183, 25), rnorm(45, 172, 22)))
d5 <- mk_long("ARG richness", "Fungicide application", c("Non<br>fungicide", "Fungicide"),
              list(rnorm(45, 180, 24), rnorm(45, 182, 24)))
d6 <- mk_long("ARG richness", "Plant community", c("Multi<br>species", "Mono<br>species"),
              list(rnorm(45, 163, 20), rnorm(45, 188, 20)))
df <- bind_rows(d1, d2, d3, d4, d5, d6)
name_order <- c("MP diversity", "Fungicide application", "Plant community")
df$name <- factor(df$name, levels = name_order)
type_order <- c("Copies of ARGs<br>per cell", "ARG richness")
# For facet_grid2(type~name, switch="y"): first level appears at bottom or top? facet_grid rows put first level at top -> Copies... on top
df$type <- factor(df$type, levels = type_order)
df$value <- factor(df$value, levels = unique(df$value))

# Statistical analysis
pval <- df %>% group_by(type, name) %>%
  wilcox_test(count ~ value, paired = FALSE) %>%
  adjust_pvalue(p.col = "p", method = "BH") %>%
  add_significance(p.col = "p.adj") %>%
  filter(p.adj.signif != "ns") %>% ungroup()
# Keep desired 3 significant comparisons: filter to (type1 & name MP diversity) and (type2 & name Plant community)
pval <- pval %>% filter((name == "MP diversity" & as.character(type) == "Copies of ARGs<br>per cell") |
                        (name == "Plant community" & as.character(type) == "ARG richness")) %>%
  arrange(type, desc(p.adj)) # put *** higher first or * first
# For type1 two comparisons: D1-D3 and D1-D6 -> arrange by group1/group2 to get (D1,D3) then (D1,D6)
pval <- pval %>% arrange(desc(name == "MP diversity"), group1, group2)
cat("Number of non-ns comparisons kept:", nrow(pval), "\n")
print(pval %>% select(type, name, group1, group2, p.adj.signif))
if (nrow(pval) == 3) {
  pval$y.position <- c(0.235, 0.255, 246)
  pval$xmin <- c(1, 1, 1)
  pval$xmax <- c(2, 3, 2)
} else {
  # Robust fallback: compute exact positions per row from its own facet
  pval <- pval %>% mutate(y.position = ifelse(as.character(type) == "ARG richness", 246, 0.23 + 0.02 * row_number()),
                          xmin = 1, xmax = ifelse(group2 %in% c("D3", "D6") & as.character(type) != "ARG richness", 2, 2))
}

p <- df %>% ggplot(aes(value, count)) +
  geom_violin(alpha = 0.6, aes(fill = value), color = NA, scale = "width") +
  geom_boxplot(width = 0.1, aes(fill = value), outlier.shape = NA) +
  geom_jitter(size = 0.7, alpha = 0.5, aes(fill = value), width = 0.18, seed = 1) +
  facet_grid2(type ~ name, scale = "free", switch = "y") +
  stat_pvalue_manual(pval, xmin = "xmin", xmax = "xmax", label = "p.adj.signif",
                     label.size = 6, hide.ns = FALSE, tip.length = c(0, 0), size = 0.5) +
  scale_fill_npg() +
  scale_y_continuous(expand = expansion(mult = c(0.1, 0.08))) +
  guides(fill = "none") + labs(x = NULL, y = NULL) +
  theme_test() +
  theme(axis.text.x = element_markdown(color = "black", face = "bold", size = 9),
        axis.text.y = element_text(color = "black", size = 8),
        panel.spacing.y = unit(0.5, "cm"), panel.spacing.x = unit(0.15, "cm"),
        strip.switch.pad.grid = unit(0.2, "cm"), strip.placement = "outside",
        strip.background.x = element_rect(fill = "grey80", color = "white"),
        strip.background.y = element_blank(),
        strip.text.x = element_text(color = "black", size = 10, face = "bold"),
        strip.text.y.left = element_text(color = "black", face = "bold", size = 9, angle = 90))
print(p)
