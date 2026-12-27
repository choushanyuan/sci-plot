# @figsize 9.6 5.0
suppressPackageStartupMessages({library(ggplot2); library(MetBrewer); library(patchwork)})
pa <- ggplot(data = iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
  geom_point(size = 2) + theme_bw() +
  scale_color_manual(values = met.brewer("Renoir", 3))
pb <- ggplot(data = iris, aes(x = Species, y = Sepal.Width, color = Sepal.Width)) +
  geom_point(size = 3) + theme_bw() +
  scale_color_gradientn(colors = met.brewer("Cassatt1"))
pa + pb + plot_layout(ncol = 2)
