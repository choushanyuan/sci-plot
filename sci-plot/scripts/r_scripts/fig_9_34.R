# @figsize 9.0 7.2
suppressPackageStartupMessages({library(tidyverse); library(ggthemes); library(ggHoriPlot); library(MetBrewer)})
data("climate_CPH", package = "ggHoriPlot")
climate_CPH <- as_tibble(climate_CPH) %>% select(-any_of("State")) %>% drop_na()
ori <- sum(range(climate_CPH$AvgTemperature)) / 2
sca <- seq(range(climate_CPH$AvgTemperature)[1], range(climate_CPH$AvgTemperature)[2], length.out = 7)[-4]
p <- climate_CPH %>% ggplot() +
  geom_horizon(aes(date_mine, AvgTemperature, fill = after_stat(Cutpoints)), origin = ori, horizonscale = sca) +
  scale_fill_manual(values = met.brewer("VanGogh2", 6)) +
  facet_grid(Year ~ .) +
  theme_few() +
  theme(panel.spacing.y = unit(0, "in"), strip.text.y = element_text(size = 7, angle = 0, hjust = 0),
        axis.text.y = element_blank(), axis.title.y = element_blank(), axis.ticks.y = element_blank(),
        panel.border = element_blank(), strip.text.y.right = element_text(size = 7, angle = 0, hjust = 0, margin = margin(l = 2))) +
  scale_x_date(expand = c(0, 0), date_breaks = "1 month", date_labels = "%b") +
  labs(x = "Date", fill = "AvgTemperature") +
  ggtitle("Average daily temperature in Copenhagen", "from 1995 to 2019")
print(p)
