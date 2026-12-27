# @figsize 4.4 5.6
# 图3.1 tidyverse包集合（R包与功能对照表）
suppressPackageStartupMessages(library(grid))
if (.Platform$OS.type == "windows") try(grDevices::windowsFonts(sans = grDevices::windowsFont("Microsoft YaHei")), silent = TRUE)
grid.newpage()
rows <- data.frame(
  pkg = c("ggplot2", "dplyr", "tidyr", "readr", "purrr", "tibble", "stringr", "forcats", "lubridate"),
  fun = c("数据可视化", "数据清洗", "数据格式转换", "数据快速加载", "循环加速", "数据框强化", "字符串处理", "因子处理", "日期格式处理"),
  stringsAsFactors = FALSE
)
n <- nrow(rows) + 1
x_edges <- c(0.05, 0.41, 0.95)
top_y <- 0.97; bot_y <- 0.03
rh <- (top_y - bot_y) / n
# Header row
for (j in 1:2) {
  grid.rect(x = x_edges[j], y = top_y - rh, width = x_edges[j+1] - x_edges[j], height = rh,
            just = c("left", "bottom"), gp = gpar(fill = "#244A7C", col = "white", lwd = 1.5))
}
grid.text("R包", x = (x_edges[1] + x_edges[2]) / 2, y = top_y - rh / 2, gp = gpar(col = "white", fontsize = 12, fontface = "bold", fontfamily = "Microsoft YaHei"))
grid.text("功能", x = (x_edges[2] + x_edges[3]) / 2, y = top_y - rh / 2, gp = gpar(col = "white", fontsize = 12, fontface = "bold", fontfamily = "Microsoft YaHei"))
for (i in seq_len(nrow(rows))) {
  yy <- top_y - (i + 1) * rh
  bg <- if (i %% 2 == 1) "#EEF3FA" else "#FFFFFF"
  for (j in 1:2) {
    grid.rect(x = x_edges[j], y = yy, width = x_edges[j+1] - x_edges[j], height = rh,
              just = c("left", "bottom"), gp = gpar(fill = bg, col = "#5B6B7F", lwd = 1.2))
  }
  grid.text(rows$pkg[i], x = (x_edges[1] + x_edges[2]) / 2, y = yy + rh / 2,
            gp = gpar(col = "black", fontsize = 11.5, fontface = "bold", fontfamily = "Microsoft YaHei"))
  grid.text(rows$fun[i], x = (x_edges[2] + x_edges[3]) / 2, y = yy + rh / 2,
            gp = gpar(col = "black", fontsize = 11.5, fontface = "bold", fontfamily = "Microsoft YaHei"))
}
