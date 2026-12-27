# @figsize 10.2 5.0
suppressPackageStartupMessages({library(tidyverse); library(gghalves); library(ggpp); library(ggdist); library(patchwork); library(ggprism)})

theme_prism_s7 <- function(base_size = 11, base_line_size = 0.7, base_fontface = "plain") {
  (ggplot2::theme_bw(base_size = base_size) + ggplot2::theme(
      panel.background = ggplot2::element_rect(fill = "white", color = NA),
      panel.border = ggplot2::element_blank(),
      panel.grid.major = ggplot2::element_line(color = "#e5e5e5", linewidth = 0.2),
      panel.grid.minor = ggplot2::element_blank(),
      axis.line = ggplot2::element_line(color = "black", linewidth = base_line_size),
      axis.line.top = ggplot2::element_blank(), axis.line.right = ggplot2::element_blank(),
      axis.ticks = ggplot2::element_line(color = "black", linewidth = 0.5),
      axis.ticks.top = ggplot2::element_blank(), axis.ticks.right = ggplot2::element_blank(),
      axis.text = ggplot2::element_text(color = "black", size = base_size - 1, face = base_fontface),
      axis.title = ggplot2::element_text(color = "black", size = base_size, face = "bold"),
      strip.background = ggplot2::element_rect(fill = "white", color = NA),
      strip.text = ggplot2::element_text(color = "black", face = "bold", size = base_size + 1),
      legend.background = ggplot2::element_blank(), legend.key = ggplot2::element_blank()
  ))
}

p1 <- iris %>% ggplot(aes(Species, Sepal.Length, fill = Species, color = Species)) +
  geom_half_violin(color = "black", side = "top") +
  geom_boxplot(color = "black", width = 0.08, staplewidth = 1, outliers = FALSE, position = position_nudge(x = -0.1)) +
  geom_point(size = 1.4, alpha = 0.7, position = ggpp::position_jitternudge(width = 0.10, height = 0, x = -0.24)) +
  scale_y_continuous(limits = c(4, 8), guide = "prism_offset_minor") +
  scale_fill_manual(values = c("#FF8C00", "#A034F0", "#159090")) +
  scale_color_manual(values = c("#FF8C00", "#A034F0", "#159090")) +
  coord_flip(clip = "off") + labs(x = NULL, y = NULL) +
  theme_prism_s7(base_size = 12) +
  theme(axis.text.y = element_text(color = c("#FF8C00", "#A034F0", "#159090"), size = 11),
        axis.line.x = element_line(color = "black"), axis.line.y = element_blank(),
        axis.ticks.y = element_blank(), legend.position = "none")

p2 <- iris %>% ggplot(aes(Species, Sepal.Length, fill = Species, color = Species)) +
  geom_boxplot(color = "black", width = 0.08, staplewidth = 1, outliers = FALSE) +
  geom_half_violin(adjust = 0.5, width = 0.55, side = "top", alpha = 0.85, color = "black") +
  geom_point(size = 1.4, alpha = 0.7, position = ggpp::position_jitternudge(width = 0.06, height = 0, x = 0.24)) +
  scale_y_continuous(limits = c(4, 8), guide = "prism_offset_minor") +
  scale_fill_manual(values = c("#FF8C00", "#A034F0", "#159090")) +
  scale_color_manual(values = c("#FF8C00", "#A034F0", "#159090")) +
  coord_flip(clip = "off") + labs(x = NULL, y = NULL) +
  theme_prism_s7(base_size = 12) +
  theme(axis.text.y = element_text(color = c("#FF8C00", "#A034F0", "#159090"), size = 11),
        axis.line.x = element_line(color = "black"), axis.line.y = element_blank(),
        axis.ticks.y = element_blank(), legend.position = "none")
pw <- wrap_plots(list(p1, p2), ncol = 2) +
  plot_annotation(tag_levels = list(c("(a)", "(b)")), theme = theme(plot.tag = element_text(size = 12, hjust = 0.5)))
print(pw)
