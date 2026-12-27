# @figsize 6.2 5.0
suppressPackageStartupMessages({library(ggplot2); library(ggbeeswarm)})
p <- ggplot(iris, aes(Species, Sepal.Length)) +
  geom_violin(scale = "width", width = 0.8) +
  geom_quasirandom(aes(color = Species), method = "tukeyDense") +
  stat_summary(geom = "point", fun = "mean", color = "red") +
  theme_test()
print(p)
