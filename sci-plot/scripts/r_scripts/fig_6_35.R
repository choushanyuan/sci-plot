# @figsize 9.8 5.0
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
p <- ggplot(mpg, aes(class, hwy, fill = class)) + theme_test() + theme(axis.text.x = element_blank())
pa <- p + geom_boxplot(notch = TRUE, staplewidth = 0.2, outliers = FALSE) + labs(caption = "(a)")
pb <- p + geom_boxplot(varwidth = TRUE, staplewidth = 0.2, outliers = FALSE) + labs(caption = "(b)")
th <- theme(plot.caption = element_text(hjust = 0.5, size = 12))
wrap_plots(list(pa + th, pb + th), ncol = 2)
