# @figsize 9.8 8.8
suppressPackageStartupMessages({library(tidyverse); library(gapminder); library(patchwork)})
p <- gapminder %>% filter(year == "2002") %>% ggplot(aes(gdpPercap, lifeExp)) +
  geom_point(aes(fill = continent), pch = 21, color = "black") + theme_bw()
th <- theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa <- (p + geom_smooth(method = "auto", formula = y ~ x) + labs(caption = "(a)")) + th
pb <- (p + geom_smooth(method = lm, formula = y ~ x) + labs(caption = "(b)")) + th
pc <- (p + geom_smooth(method = loess, formula = y ~ x) + labs(caption = "(c)")) + th
pd <- (p + geom_smooth(method = loess, formula = y ~ x, level = 0.99) + labs(caption = "(d)")) + th
wrap_plots(list(pa, pb, pc, pd), ncol = 2, nrow = 2)
