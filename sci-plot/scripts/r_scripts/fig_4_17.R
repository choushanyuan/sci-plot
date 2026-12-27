# @figsize 11.0 5.4
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(patchwork); library(grid)})
p <- mpg %>% filter(drv %in% c("f", "r")) %>%
  ggplot(., aes(x = displ, y = hwy, color = class)) +
  geom_point() +
  labs(title = "Fuel Efficiency vs. Engine Displacement") +
  facet_wrap(. ~ drv, nrow = 1) +
  guides(x = guide_axis(minor.ticks = TRUE), y = guide_axis(minor.ticks = TRUE))
p_right <- p + theme(legend.key = element_rect(color = NA, fill = "white"),
  legend.key.height = unit(0.2, "in"), legend.key.width = unit(0.2, "in"),
  legend.direction = "vertical", legend.title.position = "top", legend.position = "right",
  legend.justification = "bottom", legend.text = element_text(color = "black", size = 10),
  legend.box.background = element_rect(color = "black"), legend.margin = margin(c(0, 0.2, 0, 0), unit = "cm"),
  legend.title = element_text(color = "black"), plot.background = element_rect(fill = "white"),
  panel.background = element_rect(fill = "white"), panel.border = element_rect(color = "black", fill = NA),
  panel.grid.major = element_blank(), panel.grid.minor = element_blank(),
  plot.margin = margin(c(0.5, 0.5, 0.5, 0.5), unit = "cm"), axis.text.x = element_text(color = "black"),
  axis.title.x = element_text(color = "black"), axis.ticks.x = element_line(color = "black"),
  axis.ticks.length.x = unit(-0.1, "cm"), axis.minor.ticks.length = rel(1),
  axis.minor.ticks.x.bottom = element_line(colour = "red"), axis.minor.ticks.y.left = element_line(colour = "blue"),
  strip.text = element_text(color = "black", face = "bold"), strip.background.x = element_rect(fill = "grey", color = "grey"),
  panel.spacing.x = unit(0, "cm"), plot.title = element_text(size = 10, vjust = 0.5, hjust = 0.5))
p + p_right
