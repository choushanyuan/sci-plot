# @figsize 9.8 5.0
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(scales); library(patchwork)})
p <- ggplot(ToothGrowth %>% mutate(dose = as.character(dose)), aes(dose, len, fill = supp)) +
  geom_col(position = position_fill())
pa <- p + theme(plot.caption = element_text(hjust = 0.5, size = 12)) + labs(caption = "(a)")
pb <- p + scale_y_continuous(labels = label_percent(), expand = c(0, 0)) + theme_classic() +
  theme(plot.caption = element_text(hjust = 0.5, size = 12)) + labs(caption = "(b)")
pa + pb
