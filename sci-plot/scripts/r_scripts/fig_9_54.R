# @figsize 10.8 5.6
suppressPackageStartupMessages({library(tidyverse); library(ggsci); library(ggprism); library(rstatix); library(ggpubr); library(ggpp); library(ggpmisc); library(gapminder)})

theme_prism_s7 <- function(base_size = 11, base_line_size = 0.7, base_fontface = "plain") {
  (ggplot2::theme_bw(base_size = base_size) + ggplot2::theme(
      panel.background = ggplot2::element_rect(fill = "white", color = NA),
      panel.border = ggplot2::element_blank(),
      panel.grid.major = ggplot2::element_line(color = "#e5e5e5", linewidth = 0.2),
      panel.grid.minor = ggplot2::element_blank(),
      axis.line = ggplot2::element_line(color = "black", linewidth = base_line_size),
      axis.line.top = ggplot2::element_blank(), axis.line.right = ggplot2::element_blank(),
      axis.ticks = ggplot2::element_line(color = "black", linewidth = 0.5),
      axis.ticks.top = ggplot2::element_blank(), axis.ticks.right = ggplot2::element_blank(),
      axis.text = ggplot2::element_text(color = "black", size = base_size - 1, face = base_fontface),
      axis.title = ggplot2::element_text(color = "black", size = base_size, face = "bold"),
      strip.background = ggplot2::element_rect(fill = "white", color = NA),
      strip.text = ggplot2::element_text(color = "black", face = "bold", size = base_size + 1),
      legend.background = ggplot2::element_blank(), legend.key = ggplot2::element_blank()
  ))
}

df <- as_tibble(gapminder) %>%
  filter(year %in% c(1957, 2002, 2007), continent != "Oceania") %>%
  select(country, year, lifeExp, continent) %>%
  mutate(paired = rep(1:(n() / 3), each = 3), year = factor(year))
df_p_val1 <- df %>% group_by(continent) %>%
  wilcox_test(lifeExp ~ year) %>%
  adjust_pvalue(p.col = "p", method = "bonferroni") %>%
  add_significance(p.col = "p.adj") %>%
  add_xy_position(x = "year", dodge = 0.8)
p <- df %>% ggplot(aes(year, lifeExp)) +
  geom_boxplot(staplewidth = 0.3, outliers = FALSE, position = position_dodge(width = 0.2), width = 0.4) +
  geom_line(aes(group = paired), color = "grey80", position = position_dodge(0.2), linewidth = 0.3) +
  geom_point(aes(fill = year, group = paired, size = lifeExp, alpha = lifeExp), pch = 21,
             position = position_dodge(0.2), stroke = 0.4) +
  stat_pvalue_manual(df_p_val1, label = "p.adj.signif", label.size = 4, hide.ns = FALSE, tip.length = 0.01) +
  scale_size_continuous(range = c(1, 3), guide = "none") +
  scale_alpha_continuous(range = c(0.7, 1), guide = "none") +
  geom_smooth(method = "lm", formula = y ~ x, linewidth = 0.8, se = TRUE, color = "black", linetype = "dashed", aes(group = 1)) +
  stat_cor(label.y = 25, color = "black", aes(label = paste(after_stat(rr.label), after_stat(p.label), sep = "~','~")), label.x.npc = "left", size = 3.2) +
  stat_regline_equation(label.y = 16, aes(group = 1), color = "black", size = 3.2) +
  facet_wrap(. ~ continent, nrow = 1) +
  scale_fill_npg() +
  scale_x_discrete(guide = "prism_bracket") +
  scale_y_continuous(limits = c(0, 95), minor_breaks = seq(0, 95, 5), guide = "prism_offset_minor") +
  theme_prism_s7(base_line_size = 0.5) +
  theme(plot.margin = unit(c(0.5, 0.5, 0.5, 0.5), units = "cm"), strip.text = element_text(size = 12, face = "bold"),
        axis.line = element_line(color = "black", linewidth = 0.4), panel.grid.minor = element_blank(),
        panel.grid.major = element_line(linewidth = 0.2, color = "#e5e5e5"),
        axis.text.y = element_text(color = "black", size = 10),
        axis.text.x = element_text(margin = margin(t = -5), color = "black", size = 10),
        axis.title = element_text(color = "black", size = 12, face = "bold"), legend.position = "none") +
  guides(fill = "none", size = "none", alpha = "none")
print(p)
