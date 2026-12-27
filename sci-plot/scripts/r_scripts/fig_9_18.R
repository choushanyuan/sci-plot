# @figsize 6.8 6.0
suppressPackageStartupMessages({library(tidyverse); library(rstatix); library(ggpubr)})
set.seed(15)
# OFF and ON paired values matching book Fig 9.18 (crossing lines, means ~4.2 vs ~3.3, ns)
off_v <- c(0.8, 2.2, 4.3, 4.5, 4.6, 6.5, 6.8, 7.0, 9.8, 1.5)
on_v  <- c(0.6, 1.3, 2.0, 2.4, 3.2, 4.2, 4.8, 7.4, 8.4, 4.9)
df <- bind_rows(
  data.frame(ID = factor(1:10), Stimulation = "OFF", name = "No. Onsets", value = off_v),
  data.frame(ID = factor(1:10), Stimulation = "ON", name = "No. Onsets", value = on_v)
)
df$Stimulation <- factor(df$Stimulation, levels = c("OFF", "ON"))
df_p_val1 <- df %>% group_by(name) %>%
  wilcox_test(value ~ Stimulation, paired = TRUE) %>%
  adjust_pvalue(p.col = "p", method = "bonferroni") %>%
  add_significance(p.col = "p.adj") %>%
  add_xy_position(x = "Stimulation", dodge = 0.8) %>%
  mutate(xmin = 1, xmax = 2)

p <- df %>% filter(name == "No. Onsets") %>%
  ggplot(aes(Stimulation, value)) +
  stat_summary(fun.data = mean_sd, geom = "errorbar", width = 0.1) +
  stat_summary(fun = "mean", geom = "bar", size = 3, width = 0.5, aes(fill = Stimulation)) +
  geom_point() +
  geom_line(aes(group = ID), color = "grey", show.legend = FALSE) +
  stat_pvalue_manual(df_p_val1 %>% filter(name == "No. Onsets"),
                     label = "p.adj.signif", label.size = 4, hide.ns = FALSE,
                     tip.length = 0.01, color = "black") +
  scale_y_continuous(expand = expansion(mult = c(0, 0.05)), limits = c(0, 11)) +
  scale_fill_manual(values = c("#7294D4", "#0A9F9D")) +
  scale_color_manual(values = c("#7294D4", "#0A9F9D")) +
  labs(x = NULL, y = "No.walking Onsets") +
  theme(plot.margin = unit(c(1, 0.5, 0.5, 0.5), units = "cm"),
        panel.background = element_blank(), plot.background = element_blank(),
        axis.line = element_line(color = "black", linewidth = 0.4),
        legend.position = "none")
print(p)
