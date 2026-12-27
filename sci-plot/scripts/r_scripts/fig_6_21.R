# @figsize 6.8 3.0
suppressPackageStartupMessages({library(ggplot2); library(grid)})
grid.newpage()
lt_names <- c("1 solid (实线)", "2 dashed (虚线)", "3 dotted (点线)", "4 dotdash (点划线)", "5 longdash (长虚线)", "6 twodash (双虚线)")
lt_codes <- c("solid", "dashed", "dotted", "dotdash", "longdash", "twodash")
for (i in seq_along(lt_codes)) {
  yy <- 0.90 - (i - 1) * 0.16
  grid.text(lt_names[i], x = 0.02, y = yy, just = "left", gp = gpar(fontsize = 10.5, fontface = "bold", fontfamily = "Microsoft YaHei"))
  grid.segments(x0 = 0.42, x1 = 0.96, y0 = yy, y1 = yy, gp = gpar(lwd = 2, lty = lt_codes[i], col = "black"))
}
