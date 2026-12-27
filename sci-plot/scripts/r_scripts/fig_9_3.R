# @figsize 10.5 9.0
suppressPackageStartupMessages({library(tidyverse); library(palmerpenguins); library(ggExtra); library(patchwork)})
df <- penguins %>% group_by(species) %>%
  summarize(across(contains("_"), list(median = ~ median(.x, na.rm = TRUE), sd = ~ sd(.x, na.rm = TRUE))), .groups = "drop")
p <- ggplot(penguins, aes(bill_length_mm, bill_depth_mm, color = species, fill = species)) +
  geom_point(aes(size = body_mass_g), shape = 21, alpha = 0.5) +
  geom_errorbar(data = df, aes(x = bill_length_mm_median,
    ymin = bill_depth_mm_median - bill_depth_mm_sd, ymax = bill_depth_mm_median + bill_depth_mm_sd,
    color = species), inherit.aes = FALSE, width = 0.5, linewidth = 0.8) +
  geom_errorbar(data = df, aes(y = bill_depth_mm_median,
    xmin = bill_length_mm_median - bill_length_mm_sd, xmax = bill_length_mm_median + bill_length_mm_sd,
    color = species), inherit.aes = FALSE, width = 0.2, linewidth = 0.8) +
  geom_point(data = df, aes(bill_length_mm_median, bill_depth_mm_median), size = 6, pch = 21, fill = "white") +
  scale_color_manual(values = c("#FBA72A", "#78B7C5", "#7294D4")) +
  scale_fill_manual(values = c("#FBA72A", "#78B7C5", "#7294D4")) +
  guides(colour = "none", size = "none", fill = "none", x = guide_axis(minor.ticks = TRUE), y = guide_axis(minor.ticks = TRUE)) +
  annotate(geom = "text", x = 35, y = 20, label = "Adelie", size = 4, color = "#FBA72A") +
  annotate(geom = "text", x = 56.5, y = 18.5, label = "Chinstrap", size = 4, color = "#78B7C5") +
  annotate(geom = "text", x = 54, y = 15, label = "Gentoo", size = 4, color = "#7294D4") +
  theme_classic()

g1 <- ggMarginal(p, type = "boxplot", groupColour = TRUE, groupFill = TRUE)
g2 <- ggMarginal(p, type = "histogram", groupColour = TRUE, groupFill = TRUE, margins = "x")
g3 <- ggMarginal(p, type = "density", groupColour = TRUE, groupFill = TRUE)
g4 <- ggMarginal(p, type = "densigram", groupColour = TRUE, groupFill = TRUE)

wrap_g <- function(x) wrap_elements(full = x)
# Avoid & theme per project rule: apply tag theme via plot_annotation theme
pw <- wrap_plots(list(wrap_g(g1), wrap_g(g2), wrap_g(g3), wrap_g(g4)), ncol = 2, nrow = 2) +
  plot_annotation(tag_levels = list(c("(a)", "(b)", "(c)", "(d)")), theme = theme(plot.tag = element_text(size = 13, hjust = 0.5)))
print(pw)
