# @figsize 6.2 5.2
suppressPackageStartupMessages({library(geomtextpath); library(ggplot2)})
p <- ggplot(iris, aes(Sepal.Width, Sepal.Length, color = Species)) + geom_point() +
  stat_ellipse(aes(label = Species), geom = "textpath", hjust = 0.3, level = 0.95, linewidth = 0.5) +
  scale_color_manual(values = c("#3B9AB2", "#7294D4", "#DD8D29")) +
  theme_classic() + theme(legend.position = "none")
print(p)
