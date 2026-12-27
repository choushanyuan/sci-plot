# @figsize 7.6 5.8
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
p1 <- ggplot(iris) + geom_point(aes(Sepal.Length, Sepal.Width))
p2 <- ggplot(iris) + geom_point(aes(Sepal.Length, Sepal.Width)) + facet_grid(. ~ Species)
(p1 | plot_spacer() | p2) + plot_annotation(tag_levels = "A")
