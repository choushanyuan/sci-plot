# @figsize 7.0 4.8
suppressPackageStartupMessages({library(ggplot2); library(dplyr)})
ToothGrowth <- ToothGrowth %>% mutate(dose = as.character(dose))
p <- ggplot(ToothGrowth, aes(dose, len, fill = dose)) +
  stat_summary(fun = "mean", geom = "bar", size = 3, width = 0.5) +
  facet_wrap(. ~ supp) +
  stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.2) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.05))) +
  theme_test() + theme(panel.spacing.x = unit(0, "cm"))
print(p)
