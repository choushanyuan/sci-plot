# @figsize 8.6 4.4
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

suppressPackageStartupMessages({library(tidyverse); library(survival)})
lung_df <- as.data.frame(survival::lung)
lung_df$status_bin <- as.integer(lung_df$status == 2)
lung_df$male <- as.numeric(lung_df$sex == 1)  # Male vs Female reference (matches book HR ~1.7)
lung_df$kk <- ifelse(lung_df$pat.karno >= 70, "1", "0")
lung_df$age_grp <- ifelse(lung_df$age > 65, ">65", "<=65")

fit_row <- function(sub, label, show_hr = TRUE) {
  if (!show_hr || nrow(sub) < 10) {
    return(data.frame(Variable = label, Count = NA_real_, Percent = NA_real_, HR = NA_real_, Lower = NA_real_, Upper = NA_real_, HR_str = "", P_str = "", stringsAsFactors = FALSE))
  }
  fit <- survival::coxph(Surv(time, status_bin) ~ male, data = sub)
  s <- summary(fit)
  hr <- s$coefficients[1, "exp(coef)"]
  lo <- s$conf.int[1, "lower .95"]
  hi <- s$conf.int[1, "upper .95"]
  pv <- s$coefficients[1, "Pr(>|z|)"]
  pstr <- if (pv < 0.001) "<0.001" else sprintf("%.3f", pv)
  data.frame(Variable = label, Count = nrow(sub), Percent = round(100 * nrow(sub) / nrow(lung_df), 1),
             HR = hr, Lower = lo, Upper = hi,
             HR_str = sprintf("%.2f (%.2f-%.2f)", hr, lo, hi), P_str = pstr, stringsAsFactors = FALSE)
}
dff <- do.call(rbind, list(
  fit_row(lung_df, "Overall", TRUE),
  data.frame(Variable = "kk", Count = NA_real_, Percent = NA_real_, HR = NA_real_, Lower = NA_real_, Upper = NA_real_, HR_str = "", P_str = ""),
  fit_row(lung_df[lung_df$kk == "0", ], "  0", TRUE),
  fit_row(lung_df[lung_df$kk == "1", ], "  1", TRUE),
  data.frame(Variable = "age", Count = NA_real_, Percent = NA_real_, HR = NA_real_, Lower = NA_real_, Upper = NA_real_, HR_str = "", P_str = ""),
  fit_row(lung_df[lung_df$age_grp == ">65", ], "  >65", TRUE),
  fit_row(lung_df[lung_df$age_grp == "<=65", ], "  <=65", TRUE)
))
dff$id <- nrow(dff):1
dff$y <- dff$id
dmax_id <- max(dff$y)

# All text positions inside x scale limits (-6.5, 10.5) -> never clipped
x_var <- -6.1
x_cnt <- -3.0
x_pct <- -1.4
x_hr <- 4.9
x_p <- 8.1
p <- ggplot(dff, aes(y = y)) +
  geom_rect(data = dff %>% filter(id %% 2 != 0), inherit.aes = FALSE,
            aes(ymin = y - 0.5, ymax = y + 0.5, xmin = -0.3, xmax = 4.3), fill = "#E0E0E0", color = NA) +
  geom_segment(data = dff %>% filter(!is.na(HR)), aes(x = Lower, xend = Upper, y = y, yend = y), color = "black", linewidth = 0.8) +
  geom_segment(data = dff %>% filter(!is.na(HR)), aes(x = Lower, xend = Lower, y = y - 0.12, yend = y + 0.12), color = "black", linewidth = 0.7) +
  geom_segment(data = dff %>% filter(!is.na(HR)), aes(x = Upper, xend = Upper, y = y - 0.12, yend = y + 0.12), color = "black", linewidth = 0.7) +
  geom_point(data = dff %>% filter(!is.na(HR)), aes(x = HR, y = y), shape = 15, size = 2.8, color = "black") +
  geom_text(aes(x = -6.1, y = y, label = Variable), size = 3.2, hjust = 0, color = "black") +
  geom_text(aes(x = -3.0, y = y, label = ifelse(is.na(Count), "", as.character(as.integer(Count)))), size = 3.2, hjust = 0.5, color = "black") +
  geom_text(aes(x = -1.4, y = y, label = ifelse(is.na(Percent), "", sprintf("%.1f", Percent))), size = 3.2, hjust = 0.5, color = "black") +
  geom_text(aes(x = 4.9, y = y, label = HR_str), size = 3.0, hjust = 0, color = "black") +
  geom_text(aes(x = 8.1, y = y, label = P_str), size = 3.0, hjust = 0, color = "black") +
  annotate("text", x = -6.1, y = dmax_id + 0.95, label = "Variable", size = 3.3, fontface = "bold", hjust = 0) +
  annotate("text", x = -3.0, y = dmax_id + 0.95, label = "Count", size = 3.3, fontface = "bold", hjust = 0.5) +
  annotate("text", x = -1.4, y = dmax_id + 0.95, label = "Percent", size = 3.3, fontface = "bold", hjust = 0.5) +
  annotate("text", x = 4.9, y = dmax_id + 0.95, label = "HR(95%)", size = 3.3, fontface = "bold", hjust = 0) +
  annotate("text", x = 8.1, y = dmax_id + 0.95, label = "P value", size = 3.3, fontface = "bold", hjust = 0) +
  annotate("segment", x = 1, xend = 1, y = 0.45, yend = dmax_id + 0.5, color = "black", linetype = 2, linewidth = 0.6) +
  annotate("segment", x = 0, xend = 4, y = 0.45, yend = 0.45, color = "black", linewidth = 0.8) +
  scale_x_continuous(limits = c(-6.5, 10.5), breaks = 0:4, expand = c(0, 0)) +
  scale_y_continuous(limits = c(0.3, dmax_id + 1.5), expand = c(0, 0)) +
  theme(axis.line = element_blank(), axis.ticks.x = element_line(color = "black"),
        axis.ticks.y = element_blank(), axis.title = element_blank(),
        axis.text.y = element_blank(), axis.text.x = element_text(color = "black", size = 10, margin = margin(t = 4)),
        panel.background = element_blank(), panel.grid = element_blank(),
        plot.margin = margin(10, 10, 10, 10))
print(p)
