# @figsize 9.6 4.8
# 图4.5 原书复现
suppressPackageStartupMessages(library(ggplot2))
suppressPackageStartupMessages(library(patchwork))
gdp <- data.frame(
  country = c("Canada", "Denmark", "France", "Germany", "Italy", "Spain", "Sweden", "United States"),
  continent = factor(c("Americas", "Europe", "Europe", "Europe", "Europe", "Europe", "Europe", "Americas")),
  year = 2002,
  lifeExp = c(79.77, 77.18, 79.59, 78.67, 80.24, 79.78, 80.04, 77.31),
  pop = c(31902268, 5374693, 59925035, 82350671, 57926999, 40152517, 8954175, 287675526),
  gdpPercap = c(33328.85, 32166.85, 28926.05, 30035.80, 27968.10, 24835.70, 29341.63, 39097.06),
  stringsAsFactors = FALSE
)
p1 <- ggplot(data = gdp, aes(x = lifeExp, y = gdpPercap, color = continent)) +
  geom_point(size = 8) +
  geom_spoke(angle = 90, radius = 0.5)
p2 <- ggplot(data = gdp, aes(x = lifeExp, y = gdpPercap)) +
  geom_point(aes(color = continent), size = 8) +
  geom_spoke(angle = 90, radius = 0.5)
p1 + p2 + plot_layout(ncol = 2)
