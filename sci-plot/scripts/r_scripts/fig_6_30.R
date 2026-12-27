# @figsize 9.8 5.0
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(patchwork)})
suppressPackageStartupMessages(library(dplyr))
df <- ToothGrowth %>% mutate(dose = as.character(dose)) %>% group_by(supp, dose) %>%
  summarise(len_mean = mean(len), sd = sd(len), se = sd(len) / sqrt(n()), .groups = "drop")

pa <- ggplot(df, aes(dose, len_mean, fill = supp)) +
  geom_bar(stat = "identity", position = position_stack(reverse = TRUE)) + theme_classic() +
  labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
dff <- df %>% arrange(desc(supp)) %>% group_by(dose) %>% mutate(new_len = cumsum(len_mean))
pb <- ggplot(dff, aes(dose, len_mean, fill = supp)) +
  geom_bar(stat = "identity", position = position_stack(reverse = FALSE)) +
  geom_errorbar(aes(x = dose, ymin = new_len - se, ymax = new_len + se), width = 0.1) +
  theme_classic() + labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
