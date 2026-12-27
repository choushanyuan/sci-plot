# @figsize 7.8 5.4
suppressPackageStartupMessages({library(tidyverse); library(ggplot2)})
set.seed(123)
p <- iris %>% tidyr::pivot_longer(-Species) %>%
  ggplot(aes(x = name, y = value, color = Species)) +
  geom_point(position = position_jitterdodge(jitter.width = 0.5, jitter.height = 0.5, dodge.width = 1)) +
  theme_classic()
print(p)
