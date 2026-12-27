# @figsize 6.6 3.2
# 图3.2 宽表转长表（wide -> long 彩色结构示意图，对应 pivot_longer）
suppressPackageStartupMessages(library(grid))
grid.newpage()
cols_wide <- c("#FFFFFF", "#2B8C5A", "#C43D2B", "#E87A2E")
id_cols <- c("#B5332A", "#1F3A68")
# wide table on left
grid.text("wide", x = 0.19, y = 0.90, gp = gpar(fontsize = 13, fontface = "bold", col = "#444444"))
grid.text("→", x = 0.50, y = 0.50, gp = gpar(fontsize = 28, fontface = "bold", col = "#666666"))
grid.text("long", x = 0.80, y = 0.90, gp = gpar(fontsize = 13, fontface = "bold", col = "#444444"))

draw_cell <- function(x, y, w, h, txt, fill, txt_col = "white", fs = 13) {
  grid.rect(x = x, y = y, width = w, height = h, just = c("left", "bottom"), gp = gpar(fill = fill, col = "white", lwd = 1.6))
  grid.text(txt, x = x + w / 2, y = y + h / 2, gp = gpar(col = txt_col, fontsize = fs, fontface = "bold"))
}
# wide grid: 4 cols (id, x, y, z), header + 2 rows
wx0 <- 0.07; wy_top <- 0.78; cw <- 0.075; ch <- 0.22
headers <- c("id", "x", "y", "z")
hcols <- c("#B0B0B0", "#2B8C5A", "#C43D2B", "#E87A2E")
for (j in 1:4) draw_cell(wx0 + (j-1)*cw, wy_top - ch, cw, ch, headers[j], hcols[j], if(j==1) "#222222" else "white")
row1 <- c("1", "a", "c", "e")
row2 <- c("2", "b", "d", "f")
r1c <- c("#B5332A", "#5EA77B", "#8B3A5B", "#E27D3E")
r2c <- c("#1F3A68", "#2D6A8E", "#4A3D68", "#E27D3E")
for (j in 1:4) {
  draw_cell(wx0 + (j-1)*cw, wy_top - 2*ch, cw, ch, row1[j], r1c[j])
  draw_cell(wx0 + (j-1)*cw, wy_top - 3*ch, cw, ch, row2[j], r2c[j])
}
# long grid: 3 cols (id, key, val), header + 6 rows
lx0 <- 0.63; ly_top <- 0.78; lcw <- 0.085; lch <- 0.11
lheads <- c("id", "key", "val")
lhcols <- c("#C9B8C9", "#2B8C5A", "#5A8F6B")
for (j in 1:3) draw_cell(lx0 + (j-1)*lcw, ly_top - lch, lcw, lch, lheads[j], "#D8D8D8", "#222222", 11)
lrows <- list(
  list("1", "x", "a", "#B5332A", "#C43D2B", "#5EA77B"),
  list("2", "x", "b", "#1F3A68", "#2B8C5A", "#2D6A8E"),
  list("1", "y", "c", "#B5332A", "#C43D2B", "#8B3A5B"),
  list("2", "y", "d", "#1F3A68", "#2B8C5A", "#4A3D68"),
  list("1", "z", "e", "#B5332A", "#C43D2B", "#E27D3E"),
  list("2", "z", "f", "#1F3A68", "#2B8C5A", "#1F5B7A")
)
for (i in seq_along(lrows)) {
  r <- lrows[[i]]
  for (j in 1:3) draw_cell(lx0 + (j-1)*lcw, ly_top - lch*(i+1), lcw, lch, r[[j]], r[[j+3]], "white", 10)
}
