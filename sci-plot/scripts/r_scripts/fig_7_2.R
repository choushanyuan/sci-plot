# @figsize 7.2 5.8
suppressPackageStartupMessages({library(tidyverse); library(rstatix); library(ggpubr)})
p_val2 <- ToothGrowth %>% group_by(dose) %>% rstatix::t_test(len ~ supp) %>%
  rstatix::adjust_pvalue(p.col = "p", method = "bonferroni") %>%
  rstatix::add_significance(p.col = "p.adj") %>%
  rstatix::add_xy_position(x = "dose", dodge = 1) %>%
  select(-n1, -n2, -statistic, -df, -p, -.y., -x)
p_val3 <- rstatix::t_test(ToothGrowth, len ~ dose, p.adjust.method = "bonferroni") %>%
  rstatix::add_xy_position() %>% select(-n1, -n2, -statistic, -df, -p)
p <- ToothGrowth %>% mutate(dose = factor(dose)) %>%
  ggplot(., aes(dose, len)) +
  geom_boxplot(aes(fill = supp), staplewidth = 0.3, position = position_dodge(1)) +
  ggpubr::stat_pvalue_manual(p_val2, xmin = "xmin", xmax = "xmax",
    label = "p.adj.signif", label.size = 6, hide.ns = FALSE, tip.length = c(0.01, 0.05)) +
  ggpubr::stat_pvalue_manual(p_val3, label = "p.adj.signif", bracket.nudge.y = 2,
    step.increase = 0.015, label.size = 6) +
  theme_classic()
print(p)
