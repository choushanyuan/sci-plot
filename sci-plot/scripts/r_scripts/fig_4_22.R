# @figsize 8.2 5.8
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
p1 <- ggplot(iris) + geom_point(aes(Sepal.Length, Sepal.Width))
p3 <- ggplot(iris) + geom_boxplot(aes(Species, Sepal.Length, fill = Species))
p1 + inset_element(p3, left = 0.55, right = 0.98, bottom = 0.42, top = 0.90)
