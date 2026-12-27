# @figsize 8.5 7.8
suppressPackageStartupMessages({library(tidyverse); library(ggforce)})
countries <- c("United Kingdom", "Turkey", "Switzerland", "Sweden", "Spain", "Slovenia", "Slovak Republic",
               "Serbia", "Romania", "Portugal", "Poland", "Norway", "Netherlands", "Montenegro", "Italy",
               "Ireland", "Iceland", "Hungary", "Greece", "Germany", "France", "Finland", "Denmark",
               "Czech Republic", "Croatia", "Bulgaria", "Bosnia and Herzegovina", "Belgium", "Austria", "Albania")
set.seed(7)
# Approximate realistic GDP per capita values matching book plot positions
gdp1992 <- c(17500, 9500, 37000, 28500, 14000, 12000, 8800, 6500, 5200, 10500, 7900, 28000, 24000,
             4200, 21500, 22500, 21500, 8200, 11500, 24500, 21500, 18500, 26500, 10500, 7200, 3900,
             3600, 23500, 23000, 2800)
gdp2002 <- c(30500, 9800, 39500, 31500, 22500, 17500, 15500, 6800, 9600, 19500, 13200, 42000, 30500,
             4500, 26800, 34500, 29000, 15200, 18200, 27500, 26500, 26800, 31500, 16800, 11200, 6800,
             6200, 26500, 29800, 4600)
df <- data.frame(country = countries, `1992_gdp` = gdp1992, `2002_gdp` = gdp2002, check.names = FALSE) %>%
  rownames_to_column(var = "index") %>% mutate(index = as.numeric(index))
p <- df %>% ggplot() +
  ggforce::geom_link(aes(x = `1992_gdp`, y = country, xend = `2002_gdp`, yend = country,
                         size = after_stat(index), alpha = after_stat(index)), color = "#709AE1FF") +
  geom_point(aes(x = `2002_gdp`, y = country), color = "#709AE1FF", shape = 21, size = 5, fill = "#F3F3F3") +
  geom_vline(xintercept = 8158.609, linetype = "dashed") +
  geom_text(data = data.frame(x = 7700, y = 15, label = "World average GDP in 1992"),
            mapping = aes(x = x, y = y, label = label), inherit.aes = FALSE, size = 2.5, angle = 90) +
  geom_vline(xintercept = 9917.848, linetype = "dashed") +
  geom_text(data = data.frame(x = 9500, y = 15, label = "World average GDP in 2002"),
            mapping = aes(x = x, y = y, label = label), inherit.aes = FALSE, size = 2.5, angle = 90) +
  theme_classic() +
  theme(legend.position = "none", panel.grid.major.x = element_blank(), panel.grid.minor = element_blank(),
        axis.text = element_text(size = 8, face = "bold", color = "black"),
        axis.title.y = element_blank(), axis.title.x = element_blank())
print(p)
