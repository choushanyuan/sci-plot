# @figsize 11.6 8.4

suppressPackageStartupMessages({library(tidyverse); library(scales); library(ggtext); library(rstatix); library(ggpubr); library(ggh4x); library(patchwork)})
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

# 13 facets in 3x5 layout, book keys and short labels
facet_keys <- c("AMIN\nAPR", "CARB\nSUO", "CEPH\nCID", "CEPH\nCTO", "MEMB\nPOL",
                "MEMB\nSCH", "MEMB\nSPR", "MEMB\nTRD", "TETR\nERA", "TETR\nOMA",
                "TOPO\nDEL", "TOPO\nGEP", "TOPO\nZOL")
ab_short <- sub(".*\n", "", facet_keys)
strip_labels <- sub("\n.*", "", facet_keys)

# Build paired MIC data: control first then recent in pairs
set.seed(106)
df_list <- list()
for (k in seq_along(facet_keys)) {
  ab <- ab_short[k]
  n_pairs <- sample(14:26, 1)
  # Simulate MIC values spanning orders of magnitude; some categories trend up (orange), some mixed
  base_ctrl <- 10^runif(n_pairs, -1.5, 1.5)
  shift <- sample(c(1.4, 0.9, 1.2, 1.1, 1.5, 1.3, 0.85, 1.25, 1.4, 1.35, 1.6, 0.9, 1.45)[k], 1)
  mic_recent <- pmin(800, pmax(0.0015, base_ctrl * shift * 10^rnorm(n_pairs, 0, 0.35)))
  mic_ctrl <- pmin(800, pmax(0.0015, base_ctrl))
  # Interleave control and recent rows
  for (p_i in 1:n_pairs) {
    sid <- paste0("strain", k, "_", p_i)
    df_list[[length(df_list)+1]] <- data.frame(
      class_antibiotic_short = strip_labels[k], antibiotic_figure_recent = ab,
      mic = mic_ctrl[p_i], control_vs_recent = paste0(sid, "_control"), class_ab_short_ab = facet_keys[k],
      strain_ab_control_recent = paste0("pair_", sid), stringsAsFactors = FALSE)
    df_list[[length(df_list)+1]] <- data.frame(
      class_antibiotic_short = strip_labels[k], antibiotic_figure_recent = ab,
      mic = mic_recent[p_i], control_vs_recent = paste0(sid, "_recent"), class_ab_short_ab = facet_keys[k],
      strain_ab_control_recent = paste0("pair_", sid), stringsAsFactors = FALSE)
  }
}
raw_df <- bind_rows(df_list)
# Keep factor order matching book's panel order via factor levels
raw_df$class_ab_short_ab <- factor(raw_df$class_ab_short_ab, levels = facet_keys)
df <- raw_df %>%
  mutate(group = word(control_vs_recent, 3, sep = "_")) %>%
  mutate(group = case_when(group == "recent" ~ antibiotic_figure_recent, TRUE ~ "control")) %>%
  mutate(row_id = row_number(), pair_id = ceiling(row_id / 2)) %>%
  group_by(pair_id) %>%
  mutate(delta = mic - first(mic),
         col = case_when(
           n() == 2 & last(mic) > first(mic) ~ "#E18727FF",
           n() == 2 & last(mic) < first(mic) ~ "#222222",
           n() == 2 & last(mic) == first(mic) ~ "#E18727FF",
           TRUE ~ NA_character_)) %>% ungroup() %>%
  select(-row_id, -pair_id, -delta)
df$group <- factor(df$group, levels = unique(df$group))
# Ensure control comes first in x-axis within each panel (group levels global: control first, then antibiotic abbreviations)
# For per-panel x order, make x factor per facet using facet_wrap2 scales="free_x"? Book uses scales="free" with global factor levels unique(df$group) -> control first then all ab in appearance order -> each panel has 2 non-NA x levels!
# Compute p-values per facet between control and ab group
pvl <- df %>% group_by(class_ab_short_ab) %>%
  rstatix::wilcox_test(mic ~ group, paired = TRUE) %>%
  adjust_pvalue(p.col = "p", method = "BH") %>%
  add_significance(p.col = "p.adj") %>%
  mutate(xmin = 1, xmax = 2, y.position = 10^2.62) %>% ungroup()

lab_map <- setNames(strip_labels, facet_keys)
lab_map[1] <- "AMIN" # keep specific labels from book
strip_fill <- c("#3B9AB2", "#7294D4", "#E6A0C4", "#E6A0C4", "#E18727FF",
                "#E18727FF", "#E18727FF", "#E18727FF", "#E18727FF", "#95CC5EFF",
                "#95CC5EFF", "#8E44ADFF", "#8E44ADFF")

p <- df %>% ggplot(aes(group, mic)) +
  geom_boxplot(show.legend = FALSE, staplewidth = 0.2, outliers = FALSE, width = 0.55, linewidth = 0.6) +
  geom_line(aes(color = I(col), group = strain_ab_control_recent), alpha = 0.65, position = position_dodge(0.1), linewidth = 0.65) +
  geom_point(data = df, aes(group, mic, color = I(col)), alpha = 0.55, stroke = 0, size = 1.4, position = position_dodge(0.1)) +
  scale_y_log10(limits = c(1e-3, 1e3), breaks = 10^seq(-3, 3),
                labels = scales::trans_format("log10", math_format(10^.x))) +
  stat_pvalue_manual(pvl, label = "p.adj.signif", bracket.size = 0, label.size = 3.8, hide.ns = FALSE) +
  facet_wrap2(~ class_ab_short_ab, scales = "free", nrow = 3, dir = "h",
              labeller = as_labeller(lab_map),
              strip = strip_nested(background_x = elem_list_rect(fill = strip_fill))) +
  labs(x = "Control or recent antibiotic",
       y = expression(paste("Minimum inhibitory concentration (", mu, "g ml"^{-1}, ")"))) +
  theme_test(base_size = 11) +
  theme(axis.text = element_text(color = "black", size = 8),
        axis.text.x = element_text(angle = 0, size = 7.5),
        axis.title = element_markdown(color = "black", face = "bold", size = 11),
        strip.text = element_text(color = "black", face = "bold", size = 10),
        panel.spacing = unit(0.35, "lines"),
        plot.background = element_rect(fill = "white", color = NA))
print(p)
