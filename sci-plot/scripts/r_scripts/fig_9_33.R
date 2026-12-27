# @figsize 9.4 7.8
suppressPackageStartupMessages({library(tidyverse); library(magrittr); library(ggh4x)})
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
yrs <- 1950:2021
t <- (yrs - 1950) / 71
world <- 45.5 + 28.5 * t - 2.2 * exp(-((yrs - 1960) / 3.5)^2) # dip around 1960
ents <- c("Africa", "Asia", "Europe", "High-income countries", "Low-income countries",
          "Lower-middle-income countries", "Middle-income countries", "Oceania", "United States")
# Life expectancy curves per entity (start -> end, curvature)
params <- list(
  Africa = c(38, 64, 1.35), Asia = c(43, 75, 0.65), Europe = c(61, 79, 0.75),
  `High-income countries` = c(66, 81, 0.75), `Low-income countries` = c(38, 63, 1.2),
  `Lower-middle-income countries` = c(41, 68, 0.95), `Middle-income countries` = c(44, 73, 0.85),
  Oceania = c(61, 79, 0.85), `United States` = c(69, 79, 0.95)
)
wdf <- data.frame(Year = yrs, World = world)
for (nm in names(params)) {
  p0 <- params[[nm]]
  curve <- p0[1] + (p0[2] - p0[1]) * (t^p0[3]) - (2.5 * exp(-((yrs - 1960) / 3)^2) * (nm %in% c("Africa", "Asia", "Low-income countries", "Lower-middle-income countries", "Middle-income countries")))
  wdf[[nm]] <- curve + runif(length(yrs), -0.25, 0.25)
}
df <- wdf %>% pivot_longer(-c(Year, World)) %>% set_colnames(c("Year", "World", "Entity", "LifeExpectancy"))
df$Entity <- factor(df$Entity, levels = ents)
df2 <- df %>% dplyr::rename("Entity2" = "Entity")
p <- ggplot(df) +
  geom_line(data = df2, aes(Year, LifeExpectancy, group = Entity2), color = "grey85", linewidth = 0.65) +
  geom_line(aes(Year, LifeExpectancy, group = Entity, color = "Entity"), linewidth = 0.65) +
  geom_line(aes(Year, World, group = 1, color = "World"), linewidth = 0.65) +
  scale_color_manual(values = c("World" = "#0064ee", "Entity" = "#ee1300")) +
  scale_x_continuous(limits = c(1950, 2021), expand = c(0, 0), breaks = seq(1950, 2021, by = 20)) +
  facet_wrap2(vars(Entity), ncol = 3, axes = "all") +
  ggh4x::stat_difference(aes(x = Year, ymin = World, ymax = LifeExpectancy), alpha = 0.5) +
  scale_fill_manual(values = c("+" = "#FF0000", "-" = "#00A08A")) +
  theme_minimal() +
  theme(legend.position = "bottom", legend.justification = "left", legend.title = element_blank(),
        strip.text = element_text(face = "bold", hjust = 0.5, size = 8), panel.spacing = unit(0.5, "cm"),
        panel.grid.major = element_line(linetype = "dashed", linewidth = 0.35, color = "grey85"),
        panel.grid.minor = element_line(linetype = "dashed", linewidth = 0.25, color = "grey85"),
        axis.ticks.y = element_line(linewidth = 0.35, color = "grey85"), axis.title.x = element_blank(),
        axis.title.y = element_text(hjust = 0.5, margin = margin(r = 10)), axis.text.x = element_text(size = 8),
        plot.background = element_rect(fill = "white", color = NA), plot.margin = margin(0.5, 0.5, 0.5, 0.5, unit = "cm")) +
  labs(y = "LifeExpectancy")
print(p)
