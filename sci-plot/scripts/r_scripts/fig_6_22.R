# @figsize 9.8 5.0
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
dataset <- data.frame(dose = c("D0.5", "D0.5", "D1", "D1", "D2", "D2"),
                      supp = c("OJ", "VC", "OJ", "VC", "OJ", "VC"),
                      value = c(13.2, 7.98, 22.7, 16.8, 26.1, 25))
pa <- dataset %>% ggplot(aes(dose, value, color = supp, group = supp)) +
  geom_line(aes(linetype = supp)) + geom_point() +
  scale_color_manual(values = c("#7294D4", "#F98400")) +
  labs(caption = "(a)") + theme_classic() + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- dataset %>% ggplot(aes(dose, value, color = supp, group = supp)) +
  geom_line(aes(linetype = supp)) + geom_point() +
  scale_linetype_manual(values = c("dotted", "longdash")) +
  scale_color_manual(values = c("#7294D4", "#F98400")) +
  labs(caption = "(b)") + theme_classic() + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
