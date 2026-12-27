# @figsize 8.0 6.4
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
p1 <- ggplot(iris) + geom_point(aes(Sepal.Length, Sepal.Width))
p2 <- ggplot(iris) + geom_point(aes(Sepal.Length, Sepal.Width)) + facet_grid(. ~ Species)
p3 <- ggplot(iris) + geom_boxplot(aes(Species, Sepal.Length, fill = Species))
p4 <- ggplot(iris) + geom_bar(aes(Species, Sepal.Length, fill = Species), stat = "identity")
(p1 | p2) / (p3 | p4) + plot_layout(widths = c(2, 1), heights = c(1, 2)) + plot_layout(guides = "collect")
