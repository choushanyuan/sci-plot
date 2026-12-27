# @figsize 10.4 8.6
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
th <- theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa <- ggplot(diamonds, aes(cut, price)) + geom_boxplot(staplewidth = 0.2) + theme_classic() + labs(caption = "(a)") + th
pb <- ggplot(diamonds, aes(cut, price)) + geom_boxplot(staplewidth = 0.2, outlier.shape = NA) + theme_classic() + labs(caption = "(b)") + th
pc <- ggplot(diamonds, aes(cut, price)) + geom_boxplot(staplewidth = 0.2, outliers = FALSE) + theme_classic() + labs(caption = "(c)") + th
pd <- ggplot(diamonds, aes(cut, price, fill = cut)) + geom_boxplot(staplewidth = 0.2, outliers = FALSE, color = "#7294D4") + theme_classic() + labs(caption = "(d)") + th
wrap_plots(list(pa, pb, pc, pd), ncol = 2, nrow = 2)
