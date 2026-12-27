# @figsize 7.2 5.8
suppressPackageStartupMessages(library(ggplot2))
library(grid)
p <- ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
  geom_point() +
  coord_cartesian(clip = "off") +
  theme(plot.margin = margin(c(3, 0.5, 0.5, 0.5), unit = "cm")) +
  annotation_custom(grob = grid.text(label = "some text", hjust = 0, vjust = 0, rot = 0, gp = gpar(col = "black", fontsize = 12, fontface = "bold")), xmin = 5, xmax = 5, ymin = 5, ymax = 5) +
  annotation_custom(grob = grid.segments(gp = gpar(col = "black", lwd = 2, lty = "dashed")), xmin = 5, xmax = 7, ymin = 4.9, ymax = 4.9) +
  annotation_custom(grob = grid.segments(gp = gpar(col = "red", fill = "red", lwd = 2), arrow = arrow(type = "open", ends = "last", length = unit(3, "mm"))), xmin = 5, xmax = 7, ymin = 5.2, ymax = 5.2) +
  annotation_custom(grob = grid.circle(gp = gpar(fill = "#7294D4", col = "white"), r = 0.5), xmin = 4.2, xmax = 4.5, ymin = 4.5, ymax = 4.8) +
  annotation_custom(grob = curveGrob(x1 = 0.8, y1 = 1.2, x2 = 1, y2 = 1, square = FALSE, ncp = 8, curvature = 0.1, gp = gpar(col = "red", fill = "red", lwd = 2), arrow = arrow(length = unit(3, "mm"))))
print(p)