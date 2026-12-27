# @figsize 7.2 6.8
suppressPackageStartupMessages({library(GGally); library(ggplot2)})
p <- ggpairs(iris, columns = 1:4, aes(color = Species),
             lower = list(continuous = "smooth")) +
  theme_test() + theme(panel.spacing.x = unit(0, "cm"), panel.spacing.y = unit(0, "cm"))
print(p)
