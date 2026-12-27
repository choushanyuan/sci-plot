# @figsize 7.0 5.2
suppressPackageStartupMessages({library(tidyverse); library(rstatix); library(ggpubr)})
pval <- ToothGrowth %>% group_by(dose) %>%
  rstatix::wilcox_test(len ~ supp, paired = FALSE) %>%
  rstatix::adjust_pvalue(p.col = "p", method = "BH") %>%
  rstatix::add_significance(p.col = "p.adj") %>%
  rstatix::add_xy_position(x = "dose")
p <- ToothGrowth %>% mutate(dose = factor(dose)) %>%
  ggplot(., aes(dose, len)) +
  geom_boxplot(aes(fill = supp), staplewidth = 0.3, position = position_dodge(1)) +
  ggpubr::stat_pvalue_manual(pval, label = "p.adj.signif", hide.ns = FALSE, tip.length = 0.03, label.size = 5) +
  theme_classic()
print(p)
