# @figsize 8.0 6.4
suppressPackageStartupMessages({library(tidyverse); library(ggpubr); library(gapminder)})
df <- as_tibble(gapminder) %>% filter(year == 1997)
p <- df %>% ggplot(aes(x = gdpPercap, y = lifeExp)) +
  geom_point(aes(size = pop, fill = continent), shape = 21, color = "black", stroke = 0.3) +
  geom_smooth(method = "auto", se = FALSE, linewidth = 0.8) +
  scale_x_log10() +
  scale_y_continuous(limits = c(30, 90), breaks = seq(30, 90, by = 10)) +
  scale_fill_manual(values = c("#E41A1C", "#1E90FF", "#FF8C00", "#4DAF4A", "#984EA3")) +
  scale_size_continuous(range = c(1, 30)) +
  stat_cor(color = "black", size = 4, label.x.npc = "left", label.y.npc = "top") +
  guides(size = "none", fill = guide_legend(override.aes = list(size = 5, shape = 21))) +
  theme(panel.background = element_blank(), legend.key = element_blank(),
        plot.margin = unit(c(0.5, 0.5, 0.5, 0.5), "cm"),
        panel.grid.minor = element_blank(), panel.grid.major = element_blank(),
        axis.text = element_text(color = "black"),
        axis.line = element_line(color = "black", linewidth = 0.2)) +
  annotate("text", label = "1997", x = I(0.5), y = I(0.5), size = 30, alpha = 0.08)
print(p)
