# @figsize 9.8 5.2
suppressPackageStartupMessages({library(ggplot2); library(patchwork); library(ggstar)})
suppressPackageStartupMessages({library(gapminder); library(dplyr)})
gdp <- gapminder %>% filter(year == "2002")

pa <- ggplot(data = gdp, aes(x = gdpPercap, y = lifeExp)) +
  geom_point(shape = 1, color = "#1E90FF") + labs(caption = "(a)") +
  theme(plot.caption = element_text(hjust = 0.5, size = 12, colour = "black"))
pb <- ggplot(data = gdp, aes(x = gdpPercap, y = lifeExp)) +
  geom_star(starshape = 16, color = "#1E90FF") + labs(caption = "(b)") +
  theme(plot.caption = element_text(hjust = 0.5, size = 12, colour = "black"))
pa + pb
