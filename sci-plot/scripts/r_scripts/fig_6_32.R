# @figsize 9.8 5.0
suppressPackageStartupMessages({library(ggplot2); library(ggpattern); library(patchwork)})
dt <- data.frame(dose = c("D0.5", "D1", "D2"), len = c(13.2, 22.7, 26.1))
pa <- ggplot(dt, aes(dose, len)) +
  geom_col_pattern(aes(pattern = dose, pattern_angle = dose, pattern_spacing = dose),
                   fill = "white", colour = "black", pattern_density = 0.2,
                   pattern_fill = "black", pattern_color = "black") +
  scale_pattern_spacing_discrete(range = c(0.01, 0.06)) + theme_bw() +
  labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- ggplot(dt, aes(dose, len)) +
  geom_col_pattern(aes(pattern = dose, fill = dose, pattern_fill = dose),
                   colour = "black", pattern_density = 0.3, pattern_key_scale_factor = 1) +
  scale_pattern_spacing_discrete(range = c(0.01, 0.06)) + theme_bw() +
  labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
