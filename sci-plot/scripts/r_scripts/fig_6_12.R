# @figsize 10.2 4.8
suppressPackageStartupMessages({library(ggpmisc); library(tidyverse); library(gapminder); library(patchwork)})
df <- gapminder %>% filter(!continent %in% c("Oceania", "Americas"), year == 1987)
pa <- ggplot(data = df, aes(gdpPercap, lifeExp, color = continent)) + geom_point(size = 2.5) +
  stat_poly_line(formula = y ~ x) +
  stat_poly_eq(formula = y ~ x, use_label(c("eq", "adj.R2", "p")), sep = "*\"; \"*", size = 3, label.x = "left", label.y = "top", rr.digits = 3) +
  theme_classic() + labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- ggplot(data = df, aes(gdpPercap, lifeExp)) + geom_point(size = 2.5) +
  stat_poly_line(formula = y ~ poly(x, 3, raw = TRUE)) +
  stat_poly_eq(formula = y ~ poly(x, 3, raw = TRUE), use_label(c("eq", "adj.R2", "p")), sep = "*\"; \"*", size = 3, label.x = "left", label.y = "top", rr.digits = 3) +
  theme_classic() + labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
