# @figsize 8.6 6.2
suppressPackageStartupMessages(library(grid))
grid.newpage()
grid.rect(x = 0.06, y = 0.09, width = 0.052, height = 0.82, just = c("left", "bottom"), gp = gpar(fill = "#4DAF4A", col = "black", lwd = 1.4))
grid.text("plot", x = 0.086, y = 0.5, rot = 90, gp = gpar(fontsize = 13, fontface = "bold"))
grid.text("legend.box.spacing", x = 0.145, y = 0.5, rot = 90, gp = gpar(fontsize = 9.5))

draw_lbox <- function(yc) {
  grid.rect(x = 0.21, y = yc - 0.18, width = 0.56, height = 0.36, just = c("left", "bottom"), gp = gpar(fill = "#9E9E9E", col = NA))
  grid.rect(x = 0.23, y = yc + 0.10, width = 0.52, height = 0.06, just = c("left", "bottom"), gp = gpar(fill = "#FDE725", col = "black"))
  grid.text("title", x = 0.24, y = yc + 0.13, just = c("left", "centre"), gp = gpar(fontsize = 10, fontface = "bold"))
  for (r in 0:2) {
    for (c in 0:1) {
      x0 <- 0.23 + c * 0.26
      y0 <- yc + 0.035 - r * 0.082 - 0.03
      grid.rect(x = x0, y = y0, width = 0.062, height = 0.06, just = c("left", "bottom"), gp = gpar(fill = "#C51B8A", col = "black"))
      grid.text("key", x = x0 + 0.031, y = y0 + 0.03, gp = gpar(fontsize = 8.5, col = "white"))
      grid.rect(x = x0 + 0.062, y = y0, width = 0.18, height = 0.06, just = c("left", "bottom"), gp = gpar(fill = "#2C7FB8", col = "black"))
      grid.text("label", x = x0 + 0.062 + 0.09, y = y0 + 0.03, gp = gpar(fontsize = 8.5, col = "white"))
    }
  }
}
draw_lbox(0.68)
draw_lbox(0.26)
arr <- arrow(length = unit(0.09, "inches"))
grid.segments(x0 = 0.77, x1 = 0.81, y0 = 0.80, y1 = 0.80, arrow = arr, gp = gpar(lwd = 1))
grid.text("legend.title = element_text(margin = margin(b = ...))", x = 0.815, y = 0.80, just = c("left", "centre"), gp = gpar(fontsize = 7.6))
grid.segments(x0 = 0.77, x1 = 0.81, y0 = 0.68, y1 = 0.68, arrow = arr, gp = gpar(lwd = 1))
grid.text("legend.key.spacing.y", x = 0.815, y = 0.68, just = c("left", "centre"), gp = gpar(fontsize = 8.2))
grid.segments(x0 = 0.66, x1 = 0.59, y0 = 0.615, y1 = 0.615, arrow = arr, gp = gpar(lwd = 1))
grid.text("legend.key.spacing.x", x = 0.665, y = 0.615, just = c("left", "centre"), gp = gpar(fontsize = 8))
grid.segments(x0 = 0.40, x1 = 0.40, y0 = 0.50, y1 = 0.56, arrow = arr, gp = gpar(lwd = 1))
grid.text("legend.text = element_text(margin = margin(l = ...))", x = 0.41, y = 0.515, just = c("left", "centre"), gp = gpar(fontsize = 7.4))
grid.segments(x0 = 0.18, x1 = 0.18, y0 = 0.49, y1 = 0.43, arrow = arrow(length = unit(0.07, "inches"), ends = "both"), gp = gpar(lwd = 1))
grid.text("legend.spacing.y", x = 0.172, y = 0.46, just = c("right", "centre"), gp = gpar(fontsize = 7.6))
grid.segments(x0 = 0.77, x1 = 0.81, y0 = 0.46, y1 = 0.46, arrow = arr, gp = gpar(lwd = 1))
grid.text("legend.margin", x = 0.815, y = 0.46, just = c("left", "centre"), gp = gpar(fontsize = 8.2))
grid.segments(x0 = 0.77, x1 = 0.81, y0 = 0.40, y1 = 0.40, arrow = arr, gp = gpar(lwd = 1))
grid.text("legend.box.margin", x = 0.815, y = 0.40, just = c("left", "centre"), gp = gpar(fontsize = 8.2))
