# @figsize 6.4 5.8
suppressPackageStartupMessages(library(ggplot2))
p <- ggplot(mpg, aes(class, displ)) +
  geom_boxplot(width = 0.5, staplewidth = 0.1, outliers = FALSE) +
  coord_radial(start = 0.25 * pi, end = 1.75 * pi) +
  guides(theta = guide_axis_theta(angle = 0), r = guide_axis(angle = 0))
print(p)
