# @figsize 9.8 5.2
suppressPackageStartupMessages({library(tidyverse); library(patchwork); library(ggrepel)})
suppressPackageStartupMessages({library(gapminder); library(dplyr)})
gdp <- gapminder %>% filter(year == "2002")

pa <- gdp %>% head(10) %>%
  ggplot(., aes(x = gdpPercap, y = lifeExp)) +
  geom_point(color = "black", size = 2) +
  geom_text(aes(label = country), nudge_y = -2, vjust = 1, hjust = 0.5) +
  theme_bw() + labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- gdp %>% head(10) %>% ggplot(., aes(x = gdpPercap, y = lifeExp)) +
  geom_point(color = "black", size = 2) +
  geom_text_repel(aes(label = country)) + theme_bw() +
  labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
