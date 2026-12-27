# @figsize 11.0 4.6
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
p <- ggplot(mpg, aes(displ, hwy)) + geom_point() + geom_smooth(method = "lm", formula = y ~ x)
p1 <- p + coord_radial(start = 0, theta = "y") + labs(title = "0 to + π") + theme(plot.title = element_text(hjust = 0.5, size = 11))
p2 <- p + coord_radial(start = -0.5 * pi, end = 0.5 * pi) + labs(title = "-0.5π to +0.5π") + theme(plot.title = element_text(hjust = 0.5, size = 11))
p3 <- p + coord_radial(start = 0, end = 0.5 * pi) + labs(title = "0 to +0.5π") + theme(plot.title = element_text(hjust = 0.5, size = 11))
p1 + p2 + p3
