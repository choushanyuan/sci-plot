# @figsize 9.8 5.2
suppressPackageStartupMessages({library(ggplot2); library(patchwork); library(RColorBrewer)})
suppressPackageStartupMessages({library(gapminder); library(dplyr)})
gdp <- gapminder %>% filter(year == "2002")

pa <- ggplot(data = gdp, aes(x = gdpPercap, y = lifeExp)) +
  geom_point(aes(fill = gdpPercap), shape = 21) +
  scale_fill_gradientn(colours = RColorBrewer::brewer.pal(11, "RdBu")) +
  theme_classic() + labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- ggplot(data = gdp, aes(x = gdpPercap, y = lifeExp)) +
  geom_point(aes(size = gdpPercap, fill = gdpPercap), shape = 21) +
  scale_fill_gradientn(colours = rev(RColorBrewer::brewer.pal(11, "RdBu")), guide = guide_legend()) +
  theme_classic() + labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
