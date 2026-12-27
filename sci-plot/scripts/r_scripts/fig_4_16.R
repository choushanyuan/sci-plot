# @figsize 9.6 6.8
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(grid)})
p <- mpg %>% filter(drv %in% c("f", "r")) %>%
  ggplot(., aes(x = displ, y = hwy, color = class)) +
  geom_point() +
  labs(title = "Fuel Efficiency vs. Engine Displacement") +
  facet_wrap(. ~ drv, nrow = 1) +
  theme_bw() +
  theme(plot.title = element_text(hjust = 0.5, size = 12, face = "bold"),
        panel.border = element_rect(colour = "#666666", fill = NA),
        strip.background = element_rect(fill = "#BFBFBF", colour = "black"),
        plot.margin = margin(50, 120, 50, 70))
print(p)
arr <- arrow(length = unit(0.11, "inches"))
ar <- function(x0, y0, x1, y1) grid.segments(x0 = x0, x1 = x1, y0 = y0, y1 = y1, arrow = arr, gp = gpar(col = "#8B3A3A", lwd = 1.2))
grid.text("plot.title", x = 0.5, y = 0.96, gp = gpar(fontsize = 10.5))
ar(0.5, 0.95, 0.5, 0.86)
grid.text("plot.background\nplot.margin", x = 0.005, y = 0.86, just = "left", gp = gpar(fontsize = 9))
grid.text("strip.background\nstrip.text", x = 0.72, y = 0.92, just = "left", gp = gpar(fontsize = 9))
ar(0.73, 0.89, 0.55, 0.84)
grid.text("legend.title", x = 0.84, y = 0.85, just = "left", gp = gpar(fontsize = 9.5))
grid.text("legend.direction\nlegend.justification\nlegend.box.background", x = 0.86, y = 0.76, just = "left", gp = gpar(fontsize = 8))
grid.text("panel.background\npanel.border\npanel.grid.major\npanel.grid.minor", x = 0.005, y = 0.68, just = "left", gp = gpar(fontsize = 8.2))
ar(0.11, 0.66, 0.18, 0.66)
grid.text("legend.text", x = 0.87, y = 0.60, just = "left", gp = gpar(fontsize = 9.5))
ar(0.87, 0.59, 0.80, 0.59)
ar(0.07, 0.25, 0.17, 0.25)
grid.text("axis.line.x", x = 0.005, y = 0.22, just = "left", gp = gpar(fontsize = 9))
grid.text("axis.text.x", x = 0.18, y = 0.06, just = "left", gp = gpar(fontsize = 9))
ar(0.25, 0.08, 0.26, 0.14)
grid.text("axis.ticks.x", x = 0.32, y = 0.05, just = "left", gp = gpar(fontsize = 9))
ar(0.35, 0.07, 0.34, 0.14)
grid.text("axis.title.x", x = 0.42, y = 0.015, just = "left", gp = gpar(fontsize = 9))
ar(0.47, 0.035, 0.45, 0.13)
grid.text("panel.spacing.x", x = 0.53, y = 0.03, just = "left", gp = gpar(fontsize = 9))
ar(0.56, 0.05, 0.46, 0.33)
grid.text("legend.key\nlegend.key.height\nlegend.key.width", x = 0.83, y = 0.09, just = "left", gp = gpar(fontsize = 9))
ar(0.83, 0.13, 0.78, 0.50)
