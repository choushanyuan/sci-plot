# @figsize 7.6 5.8
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
# 注：原书正文写 (p2/p4)，但原书原图4.19下方为箱线图（p3），此处与原书原图对齐使用 p3。
p2 <- ggplot(iris) + geom_point(aes(Sepal.Length, Sepal.Width)) + facet_grid(. ~ Species)
p3 <- ggplot(iris) + geom_boxplot(aes(Species, Sepal.Length, fill = Species))
(p2 / p3) + plot_layout(heights = c(2, 1))
