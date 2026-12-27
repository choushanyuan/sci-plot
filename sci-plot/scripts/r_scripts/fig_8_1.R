# @figsize 10.6 5.6
suppressPackageStartupMessages({library(tidyverse); library(patchwork)})
p1 <- ggplot(mtcars, aes(wt, mpg)) + geom_point() +
  geom_text(aes(label = rownames(mtcars)), size = 10) +
  theme(axis.text = element_text(size = 10)) +
  labs(caption = "(a) 未启用 size.unit 参数") + theme(plot.caption = element_text(hjust = 0.5, size = 11))
p2 <- ggplot(mtcars, aes(wt, mpg)) + geom_point() +
  geom_text(aes(label = rownames(mtcars)), size.unit = "pt", size = 10) +
  theme(axis.text = element_text(size = 10)) +
  labs(caption = "(b) 启用 size.unit 参数") + theme(plot.caption = element_text(hjust = 0.5, size = 11))
p1 + p2
