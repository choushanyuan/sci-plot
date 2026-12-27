# @figsize 7.2 6.6
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
# Reproduce region magnification (ggmagnify geom_magnify equivalent via patchwork inset_element with border & connectors)
p <- ggplot(iris, aes(Petal.Length, Petal.Width, colour = Species)) + geom_point() +
  coord_cartesian(clip = "off") + theme_classic()
# Zoom source window: x in [4,5], y in [1,1.5]; target inset box at lower right
p_base <- p +
  geom_rect(xmin = 4, xmax = 5, ymin = 1, ymax = 1.5, fill = NA, colour = "black", linewidth = 0.45) +
  annotate("segment", x = 4, xend = 4.3, y = 1.0, yend = 0.15, linetype = "dashed", colour = "black", linewidth = 0.4) +
  annotate("segment", x = 5, xend = 6.4, y = 1.0, yend = 0.55, linetype = "dashed", colour = "black", linewidth = 0.4) +
  theme(plot.margin = margin(10, 45, 10, 10))
p_inset <- ggplot(iris, aes(Petal.Length, Petal.Width, colour = Species)) +
  geom_point() + xlim(4, 5) + ylim(1, 1.5) +
  theme_bw(base_size = 9) + theme(panel.border = element_rect(colour = "black", linewidth = 0.9, fill = NA),
                                 legend.position = "none")
p_final <- p_base + inset_element(p_inset, left = 0.58, right = 1.02, bottom = 0.02, top = 0.34, align_to = "panel")
print(p_final)
