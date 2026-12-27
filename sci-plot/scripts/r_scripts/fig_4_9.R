# @figsize 11.2 5.4
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
pa <- ggplot(mpg, aes(x = displ, y = hwy)) +
  geom_point() +
  facet_wrap(vars(class), nrow = 2, dir = "h", strip.position = "top") +
  labs(tag = "A") + theme(plot.tag.position = c(0, 1))
pb <- ggplot(mpg, aes(x = displ, y = hwy)) +
  geom_point() +
  facet_grid(rows = vars(drv), cols = vars(cyl), scales = "free_y", space = "fixed",
             labeller = as_labeller(c("4" = "Four", "5" = "Five", "6" = "Six", "8" = "Eight", "f" = "F", "r" = "R"))) +
  labs(tag = "B") + theme(plot.tag.position = c(0, 1))
pa + pb + plot_layout(widths = c(1, 1))