# @figsize 7.4 5.2
suppressPackageStartupMessages({library(ggplot2); library(dplyr)})
suppressPackageStartupMessages(library(dplyr))
df <- ToothGrowth %>% mutate(dose = as.character(dose)) %>% group_by(supp, dose) %>%
  summarise(len_mean = mean(len), sd = sd(len), se = sd(len) / sqrt(n()), .groups = "drop")

p <- ggplot(df, aes(dose, len_mean, fill = supp)) +
  geom_bar(stat = "identity", position = position_dodge()) +
  geom_text(aes(label = round(len_mean, 2), y = 0.6), position = position_dodge(width = 0.9), size = 3.2, vjust = 0) +
  geom_errorbar(aes(x = dose, ymin = len_mean - se, ymax = len_mean + se), width = 0.1, position = position_dodge(width = 0.9)) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.05))) + theme_classic()
# Original book code uses label=len_mean (displaying 13.23, 7.98 etc.); use len_mean directly
p$layers[[2]] <- NULL
p <- p + geom_text(aes(label = round(len_mean, 2), y = 0.6), position = position_dodge(width = 0.9), size = 3.2, vjust = 0)
print(p)
