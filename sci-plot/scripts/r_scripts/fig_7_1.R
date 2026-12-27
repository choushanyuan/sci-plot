# @figsize 9.8 4.8
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr); library(grid)})
suppressPackageStartupMessages({library(tidyverse); library(rstatix); library(ggprism); library(patchwork)})
pv1 <- ToothGrowth %>% rstatix::t_test(len ~ dose, ref.group = "0.5")
col3 <- c("0.5" = "#E66355", "1" = "#0B3D0B", "2" = "#2B5797")
pa <- ToothGrowth %>% mutate(dose = factor(dose)) %>%
  ggplot(., aes(dose, len)) +
  stat_summary(fun = "mean", geom = "bar", width = 0.5, aes(fill = dose), show.legend = FALSE) +
  stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.1) +
  ggprism::add_pvalue(pv1 %>% mutate(y.position = c(21, 28)) %>% select(-1),
                      label = "p.adj.signif", label.size = 5, coord.flip = FALSE, remove.bracket = FALSE) +
  scale_fill_manual(values = col3) +
  scale_y_continuous(expand = c(0, 0), limits = c(0, 35)) + theme_classic() +
  labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- ToothGrowth %>% mutate(dose = factor(dose)) %>%
  ggplot(., aes(dose, len)) +
  stat_summary(fun = "mean", geom = "bar", width = 0.5, aes(fill = dose), show.legend = FALSE) +
  stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.1) +
  annotate("text", x = 2, y = 21.5, label = "****", size = 5) +
  annotate("text", x = 3, y = 28.5, label = "****", size = 5) +
  scale_fill_manual(values = col3) +
  scale_y_continuous(expand = c(0, 0), limits = c(0, 35)) + theme_classic() +
  labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
print(pa + pb)
