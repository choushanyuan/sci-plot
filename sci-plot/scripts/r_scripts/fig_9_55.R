# @figsize 9.8 5.6
suppressPackageStartupMessages({library(tidyverse); library(gghalves); library(ggpp); library(rstatix); library(ggpubr); library(ggprism); library(gapminder)})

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
  select(country, year, lifeExp, continent) %>% mutate(year = factor(year))
df_p_val1 <- df %>% group_by(continent) %>%
  wilcox_test(lifeExp ~ year) %>%
  adjust_pvalue(p.col = "p", method = "bonferroni") %>%
  add_significance(p.col = "p.adj") %>% add_xy_position(x = "year", dodge = 0.8)
p <- df %>% ggplot(aes(year, lifeExp)) +
  geom_half_boxplot(aes(fill = year), color = "black", side = "l", errorbar.draw = TRUE,
                    errorbar.length = 0.3, outlier.shape = NA, width = 0.8) +
  geom_point(aes(color = year), size = 1.4, alpha = 0.65, position = ggpp::position_jitternudge(width = 0.10, height = 0, x = 0.20), show.legend = FALSE) +
  stat_pvalue_manual(df_p_val1, label = "p.adj.signif", label.size = 4, hide.ns = FALSE, tip.length = 0.01) +
  facet_wrap(. ~ continent, nrow = 1) +
  scale_x_discrete(guide = "prism_bracket") +
  scale_y_continuous(limits = c(0, 95), breaks = c(0, 20, 40, 60, 80, 95), minor_breaks = seq(0, 95, 5), guide = "prism_offset_minor") +
  scale_fill_manual(values = c("#3B9AB2", "#7294D4", "#E6A0C4")) +
  scale_color_manual(values = c("#3B9AB2", "#7294D4", "#E6A0C4")) +
  labs(x = NULL, y = NULL) + theme_prism_s7(base_size = 10) +
  theme(plot.margin = unit(c(0.5, 0.5, 0.5, 0.5), units = "cm"), strip.text = element_text(size = 12, face = "bold"),
        axis.text.x = element_text(margin = margin(t = -3)), legend.position = "none")
print(p)
