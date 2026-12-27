# @figsize 10.2 5.4
suppressPackageStartupMessages({library(tidyverse); library(gghalves); library(rstatix); library(ggpubr); library(ggpp); library(gapminder)})
df <- as_tibble(gapminder) %>%
  filter(year %in% c(1952, 2002), continent != "Oceania") %>%
  mutate(year = as.character(year)) %>%
  mutate(paired = rep(1:(n() / 2), each = 2))
df$year <- factor(df$year, levels = c("1952", "2002"))
df_p_val1 <- df %>% group_by(continent) %>%
  wilcox_test(lifeExp ~ year) %>%
  adjust_pvalue(p.col = "p", method = "bonferroni") %>%
  add_significance(p.col = "p.adj") %>% add_xy_position(x = "year") %>%
  mutate(xmin = 1, xmax = 2.4, y.position = 86)

p <- df %>% ggplot(aes(year, lifeExp)) +
  geom_boxplot(data = df %>% filter(year == "1952"), aes(fill = year), width = 0.08, staplewidth = 0.4,
               outliers = FALSE, position = position_nudge(x = 0), color = "black") +
  geom_half_violin(data = df %>% filter(year == "1952"), aes(fill = year), position = position_nudge(x = -0.1),
                   side = "l", color = "black") +
  geom_line(data = df, aes(group = paired), color = "grey", position = ggpp::position_dodgenudge(0.1, x = 0.2), linewidth = 0.3) +
  geom_point(data = df %>% filter(year == "1952"), aes(group = paired, color = year),
             position = ggpp::position_dodgenudge(0.1, x = 0.2), size = 1.5) +
  geom_point(data = df %>% filter(year == "2002"), aes(group = paired, color = year),
             position = ggpp::position_dodgenudge(0.1, x = 0.2), size = 1.5) +
  geom_boxplot(data = df %>% filter(year == "2002"), aes(fill = year), width = 0.08, staplewidth = 0.4,
               outliers = FALSE, position = position_nudge(x = 0.4), color = "black") +
  geom_half_violin(data = df %>% filter(year == "2002"), aes(fill = year), side = "r", position = position_nudge(x = 0.5), color = "black") +
  stat_pvalue_manual(df_p_val1, label = "p.adj.signif", label.size = 5, hide.ns = FALSE, tip.length = 0.02, color = "black") +
  facet_wrap(. ~ continent, nrow = 1, strip.position = "bottom") +
  scale_fill_manual(values = c("#F98400", "#7294D4")) +
  scale_color_manual(values = c("#F98400", "#7294D4")) +
  annotate(geom = "text", x = I(1), y = I(1), label = "1952", color = "#F98400", size = 4, fontface = "bold") +
  annotate(geom = "text", x = I(2.4), y = I(1), label = "2002", color = "#7294D4", size = 4, fontface = "bold") +
  labs(x = NULL, y = NULL) +
  coord_cartesian(clip = "off", ylim = c(25, 92)) +
  theme(plot.margin = unit(c(0.8, 0.8, 0.8, 0.8), units = "cm"),
        panel.background = element_blank(), plot.background = element_blank(),
        strip.background = element_blank(), strip.placement = "outside",
        strip.text = element_text(color = "black", face = "bold", size = 12),
        axis.line = element_line(color = "black", linewidth = 0.4),
        axis.text.y = element_text(color = "black", size = 10), axis.text.x = element_blank(),
        axis.ticks.x = element_blank(), legend.position = "none", panel.spacing = unit(0.5, "cm"))
print(p)
