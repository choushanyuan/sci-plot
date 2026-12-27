# @figsize 8.4 4.4
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
p1 <- ggplot(iris) + geom_point(aes(Sepal.Length, Sepal.Width))
p3 <- ggplot(iris) + geom_boxplot(aes(Species, Sepal.Length, fill = Species))
(p1 | p3) + plot_layout(widths = c(2, 1))
