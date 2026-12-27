# @figsize 12.4 5.4
suppressPackageStartupMessages({library(ggplot2); library(patchwork); library(ggstar)})
if (!exists("is.waive", mode = "function")) is.waive <- function(x) inherits(x, "waiver")
suppressPackageStartupMessages({library(gapminder); library(dplyr)})
gdp <- gapminder %>% filter(year == "2002")

pa <- ggplot(data = gdp, aes(x = gdpPercap, y = lifeExp)) +
  geom_point(aes(shape = continent, color = continent), size = 1.5, alpha = 0.8) +
  scale_shape_manual(values = c(8, 1, 2, 5, 7)) +
  scale_color_manual(values = c("#E41A1C", "#1E90FF", "#FF8C00", "#4DAF4A", "#984EA3")) +
  theme_classic() + labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- ggplot(data = gdp, aes(x = gdpPercap, y = lifeExp)) +
  ggstar::geom_star(aes(starshape = continent, color = continent), size = 1.5, alpha = 0.8) +
  ggstar::scale_starshape_manual(values = c(4, 16, 24, 29, 25)) +
  scale_color_manual(values = c("#E41A1C", "#1E90FF", "#FF8C00", "#4DAF4A", "#984EA3")) +
  theme_classic() + labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
