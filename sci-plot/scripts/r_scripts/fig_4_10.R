# @figsize 9.6 5.2
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
pa <- ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
  geom_point() +
  labs(title = "guide_legend", tag = "A") +
  guides(color = guide_legend(title = "group",
    theme = theme(legend.title = element_text(vjust = 0.5, hjust = 0.5),
                  legend.text = element_text(angle = 90, vjust = 0.5, hjust = 1),
                  legend.key = element_blank(), legend.text.position = "bottom",
                  legend.title.position = "bottom", legend.direction = "horizontal"),
    keywidth = 0.5, keyheight = 0.5, override.aes = list(size = 5, shape = 19, alpha = 0.6), nrow = 1, reverse = TRUE))
pb <- ggplot(faithful, aes(waiting, eruptions)) +
  stat_density_2d(geom = "tile", contour = FALSE, n = 60, aes(fill = after_stat(density))) +
  theme_classic() +
  scale_x_continuous(expand = c(0, 0)) + scale_y_continuous(expand = c(0, 0)) +
  guides(fill = guide_colourbar(direction = "vertical",
    theme = theme(legend.frame = element_rect(colour = "red"),
                  legend.ticks = element_line("white"), legend.ticks.length = unit(0.3, "cm"),
                  legend.key.height = unit(1, "null")))) +
  labs(title = "guide_colourbar", tag = "B")
pa + pb + plot_layout(ncol = 2)
