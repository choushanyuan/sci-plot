# @figsize 7.2 6.0
suppressPackageStartupMessages(library(ggplot2))
p <- ggplot(mpg, aes(displ, hwy, shape = drv, colour = cty, size = year)) +
  geom_point(aes(alpha = cyl)) +
  labs(title = "guide_colourbar+guide_legend") +
  guides(colour = guide_colourbar(position = "bottom"),
         size = guide_legend(position = "top"),
         alpha = guide_legend(position = "inside")) +
  theme(legend.position = "right", legend.position.inside = c(0.55, 0.7))
print(p)
