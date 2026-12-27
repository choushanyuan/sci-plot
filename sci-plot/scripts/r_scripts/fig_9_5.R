# @figsize 8.0 6.5
suppressPackageStartupMessages({library(tidyverse); library(ggpointdensity); library(MetBrewer)})
p <- diamonds %>% ggplot(aes(carat, price)) +
  geom_pointdensity(method = "neighbors", size = 0.8) +
  scale_color_gradientn(colors = rev(met.brewer("Hiroshige"))) +
  theme_classic()
print(p)
