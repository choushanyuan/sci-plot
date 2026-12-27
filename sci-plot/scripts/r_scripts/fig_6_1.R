# @figsize 7.6 5.8
suppressPackageStartupMessages(library(ggplot2))
suppressPackageStartupMessages({library(gapminder); library(dplyr)})
gdp <- gapminder %>% filter(year == "2002")

p <- ggplot(data = gdp, aes(x = gdpPercap, y = lifeExp)) + geom_point() +
  facet_wrap(. ~ continent, scales = "free_y") + theme_bw()
# Original book figure 6.1 uses default grey theme
p <- ggplot(data = gdp, aes(x = gdpPercap, y = lifeExp)) + geom_point() +
  facet_wrap(. ~ continent, scales = "free_y")
print(p)
