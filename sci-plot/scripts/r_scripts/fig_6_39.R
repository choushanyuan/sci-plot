# @figsize 9.8 4.8
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
pa <- iris %>% ggplot(., aes(Species, Sepal.Length)) +
  geom_violin(trim = FALSE, aes(fill = Species)) + geom_jitter(width = 0.1) + theme_classic() + labs(caption = "(a)")
pb <- iris %>% ggplot(., aes(Species, Sepal.Length)) +
  geom_violin(trim = FALSE, aes(fill = Species)) + geom_boxplot(width = 0.1, outliers = FALSE, staplewidth = 0.5) + theme_classic() + labs(caption = "(b)")
th <- theme(plot.caption = element_text(hjust = 0.5, size = 12))
wrap_plots(list(pa + th, pb + th), ncol = 2)
