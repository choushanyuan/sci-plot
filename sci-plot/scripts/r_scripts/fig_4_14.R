# @figsize 9.4 5.2
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
p <- ggplot(iris, aes(Sepal.Length, Petal.Length, color = Species)) +
  theme(legend.background = element_blank(), legend.key = element_blank())
pa <- p + geom_point(key_glyph = "crossbar") + labs(color = "crossbar")
pb <- p + geom_point(key_glyph = "vpath") + labs(color = "vpath")
pa + pb + plot_layout(ncol = 2)
