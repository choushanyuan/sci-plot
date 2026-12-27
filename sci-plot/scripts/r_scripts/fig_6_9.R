# @figsize 9.8 5.2
suppressPackageStartupMessages({library(ggforce); library(tidyverse); library(ggrepel); library(patchwork)})
suppressPackageStartupMessages({library(gapminder); library(dplyr)})
gdp <- gapminder %>% filter(year == "2002")

pa <- gdp %>% head(20) %>%
  ggplot(., aes(x = gdpPercap, y = lifeExp, label = country)) +
  geom_point(color = "black", size = 2) +
  geom_text_repel(data = gdp %>% filter(country %in% c("Brazil", "Cameroon", "Bahrain")),
                  seed = 42, box.padding = 0.5, segment.size = 0.5, segment.color = "black", color = "black") +
  theme_classic() + labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- gdp %>% head(20) %>%
  ggplot(., aes(x = gdpPercap, y = lifeExp, label = country)) +
  geom_point(color = "black", size = 2) +
  geom_mark_circle(data = gdp %>% filter(country %in% c("Brazil", "Cameroon", "Bahrain")),
                   aes(label = country, fill = country), expand = unit(1.8, "mm"), label.buffer = unit(8, "mm"),
                   alpha = 0, label.fontsize = 10, show.legend = FALSE) +
  theme_classic() + labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
