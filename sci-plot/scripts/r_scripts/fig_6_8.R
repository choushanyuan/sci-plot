# @figsize 9.8 5.2
suppressPackageStartupMessages({library(tidyverse); library(patchwork); library(ggrepel)})
suppressPackageStartupMessages({library(gapminder); library(dplyr)})
gdp <- gapminder %>% filter(year == "2002")

pa <- gdp %>% head(10) %>%
  ggplot(., aes(x = gdpPercap, y = lifeExp, label = country)) +
  geom_point(color = "black", size = 2) +
  geom_text_repel(seed = 42, box.padding = 0.5, segment.size = 0.5, segment.color = "red") +
  theme_bw() + labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- gdp %>% head(10) %>%
  ggplot(., aes(x = gdpPercap, y = lifeExp, label = country)) +
  geom_point(color = "black", size = 2) +
  geom_label_repel(label.r = 0.5) +
  theme_bw() + labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
