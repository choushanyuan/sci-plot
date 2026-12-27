# @figsize 7.0 5.0
suppressPackageStartupMessages(library(ggplot2))
p <- ToothGrowth %>% transform(dose = factor(dose)) %>% subset(dose != 2) %>%
  ggplot(aes(x = dose, y = len, color = supp, group = supp)) +
  stat_summary(fun = "mean", geom = "point", size = 3, position = position_dodge(0.2)) +
  stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.04, position = position_dodge(0.2)) +
  stat_summary(fun = mean, geom = "text", aes(label = round(after_stat(y), digits = 1)), vjust = 0.5, hjust = 1.6, show.legend = FALSE, position = position_dodge(0.2)) +
  theme_test()
print(p)
