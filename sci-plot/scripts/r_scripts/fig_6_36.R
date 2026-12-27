# @figsize 9.8 5.2
suppressPackageStartupMessages({library(tidyverse); library(patchwork)})
pa <- iris %>% ggplot(aes(Species, Sepal.Length, fill = Species)) +
  geom_boxplot(width = 0.5, staplewidth = 0.2, outliers = FALSE) +
  geom_jitter(width = 0.1) + theme_test() + labs(caption = "(a)")
pb <- iris %>% tidyr::pivot_longer(-Species) %>%
  ggplot(aes(name, value, color = Species)) +
  geom_boxplot(staplewidth = 0.2, outliers = FALSE, position = position_dodge(1)) +
  geom_point(position = position_jitterdodge(jitter.width = 0.5, jitter.height = 0.5, dodge.width = 1)) +
  theme_test() + labs(caption = "(b)")
th <- theme(plot.caption = element_text(hjust = 0.5, size = 12))
wrap_plots(list(pa + th, pb + th), ncol = 2)
