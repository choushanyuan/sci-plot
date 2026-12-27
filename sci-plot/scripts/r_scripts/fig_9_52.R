# @figsize 11.4 4.8
# @mode scratch
cancers32 <- c("KIRC", "LIHC", "KIRP", "LGG", "GBM", "BRCA", "LUAD", "LUSC", "READ", "COAD", "OV", "UCEC",
               "UCS", "PRAD", "THCA", "SKCM", "STAD", "HNSC", "CESC", "BLCA", "SARC", "PAAD", "ESCA",
               "ACC", "CHOL", "DLBC", "KICH", "MESO", "PCPG", "TGCT", "LAML", "THYM")
# Ensure 32 unique codes like R original
cancers32 <- c("KIRC", "LIHC", "KIRP", "LGG", "GBM", "BRCA", "LUAD", "LUSC", "READ", "COAD", "OV", "UCEC",
               "UCS", "PRAD", "THCA", "SKCM", "STAD", "HNSC", "CESC", "BLCA", "SARC", "PAAD", "ESCA",
               "ACC", "CHOL", "DLBC", "KICH", "MESO", "PCPG", "TGCT", "THYM", "LAML")[1:32]
cells6 <- c("B_cell", "CD4_Tcell", "CD8_Tcell", "Neutrophil", "Macrophage", "Dendritic")
set.seed(52)
mat <- matrix(runif(6 * 32, 0.05, 0.95), nrow = 6, ncol = 32, dimnames = list(cells6, cancers32))

# Blues palette from RColorBrewer (light -> dark blue)
blues <- colorRampPalette(c("#F7FBFF", "#DEEBF7", "#C6DBEF", "#9ECAE1", "#6BAED6", "#3182BD", "#08519C"))(200)
map_col <- function(v, vmin = 0.05, vmax = 0.95) {
  idx <- 1 + round((v - vmin) / (vmax - vmin) * 199)
  blues[pmax(1, pmin(200, idx))]
}

grid.newpage()
grid::pushViewport(grid::viewport(x = 0.5, y = 0.5, width = 0.96, height = 0.96))
# Layout coordinates in npc-like [0,1] space; reserve left 0.09, bottom 0.22, top 0.16
x0m <- 0; y0m <- 0
# Use grid coordinate system in native units for exact circles: viewport width 1, height = (6/32)*(0.96/0.92)*... easier: draw via grid with unit()
plot_grob <- grid::grobTree()
# Use grid::grid.* with npc coordinates and aspect-safe radius in x units by computing y radius compensation via device size
dev_w <- grid::convertWidth(unit(1, "npc"), "in", valueOnly = TRUE)
dev_h <- grid::convertHeight(unit(1, "npc"), "in", valueOnly = TRUE)
asp <- dev_h / dev_w  # 1 unit of x npc = 1/asp units of y npc for square circle

left_pad <- 0.085; bot_pad <- 0.24; top_pad <- 0.14; right_pad <- 0.015
w_use <- 1 - left_pad - right_pad
h_use <- 1 - bot_pad - top_pad
cell_w <- w_use / 32
cell_h <- h_use / 6
r_x <- min(cell_w, cell_h * asp) * 0.42
r_y <- r_x / asp

# Draw faint grid cell borders and labels
for (j in 1:32) {
  xc <- left_pad + (j - 0.5) * cell_w
  grid::grid.text(cancers32[j], x = grid::unit(xc, "npc"), y = grid::unit(bot_pad + h_use + 0.022, "npc"),
                  rot = 90, just = "left", gp = grid::gpar(fontsize = 7.5, col = "black"))
}
for (i in 1:6) {
  yc <- bot_pad + h_use - (i - 0.5) * cell_h  # i=1 B_cell at top
  grid::grid.text(cells6[i], x = grid::unit(left_pad - 0.012, "npc"), y = grid::unit(yc, "npc"),
                  just = "right", gp = grid::gpar(fontsize = 8.5, col = "black"))
}
# Cell rectangle frame lines
grid::grid.rect(x = grid::unit(left_pad, "npc"), y = grid::unit(bot_pad, "npc"),
                width = grid::unit(w_use, "npc"), height = grid::unit(h_use, "npc"),
                just = c("left", "bottom"), gp = grid::gpar(fill = NA, col = "grey60", lwd = 0.6))
for (i in 1:6) {
  yc <- bot_pad + h_use - (i - 0.5) * cell_h
  # Draw pie circles
  for (j in 1:32) {
    xc <- left_pad + (j - 0.5) * cell_w
    v <- mat[i, j]
    colv <- map_col(v)
    # Background pie circle in pale blue tint scaled by value, with dark border
    bg_col <- grDevices::adjustcolor(colv, alpha.f = 0.18)
    grid::grid.circle(x = grid::unit(xc, "npc"), y = grid::unit(yc, "npc"),
                      r = grid::unit(r_x, "npc"), gp = grid::gpar(fill = bg_col, col = "#1A3B5C", lwd = 0.5))
    # Foreground filled sector from top clockwise covering v fraction (like corrplot method="pie" is.corr=FALSE standard pie)
    nseg <- max(8, round(v * 60))
    th <- seq(pi/2, pi/2 - 2 * pi * v, length.out = nseg + 1)
    xs <- xc + c(0, r_x * cos(th), 0)
    ys <- yc + c(0, r_y * sin(th), 0)
    grid::grid.polygon(x = grid::unit(xs, "npc"), y = grid::unit(ys, "npc"),
                       gp = grid::gpar(fill = colv, col = NA))
    # Circle outline crisp on top
    grid::grid.circle(x = grid::unit(xc, "npc"), y = grid::unit(yc, "npc"),
                      r = grid::unit(r_x, "npc"), gp = grid::gpar(fill = NA, col = "#1A3B5C", lwd = 0.45))
  }
}

# Bottom horizontal colorbar: Proportion of lncRNAs
cb_x0 <- 0.28; cb_y0 <- 0.085; cb_w <- 0.50; cb_h <- 0.025
ncolors <- 200
for (k in 1:ncolors) {
  grid::grid.rect(x = grid::unit(cb_x0 + (k - 1) / ncolors * cb_w, "npc"),
                  y = grid::unit(cb_y0, "npc"),
                  width = grid::unit(1 / ncolors * cb_w + 0.001, "npc"),
                  height = grid::unit(cb_h, "npc"), just = c("left", "bottom"),
                  gp = grid::gpar(fill = blues[k], col = NA))
}
grid::grid.rect(x = grid::unit(cb_x0, "npc"), y = grid::unit(cb_y0, "npc"),
                width = grid::unit(cb_w, "npc"), height = grid::unit(cb_h, "npc"), just = c("left", "bottom"),
                gp = grid::gpar(fill = NA, col = "black", lwd = 0.5))
cb_ticks <- c(0.06, 0.24, 0.42, 0.59, 0.77, 0.95)
for (tv in cb_ticks) {
  tx <- cb_x0 + (tv - 0.05) / 0.90 * cb_w
  grid::grid.lines(x = grid::unit(c(tx, tx), "npc"), y = grid::unit(c(cb_y0 - 0.008, cb_y0), "npc"), gp = grid::gpar(lwd = 0.6))
  grid::grid.text(sprintf("%.2f", tv), x = grid::unit(tx, "npc"), y = grid::unit(cb_y0 - 0.022, "npc"), gp = grid::gpar(fontsize = 8))
}
grid::grid.text("Proportion of lncRNAs", x = grid::unit(cb_x0 + cb_w / 2, "npc"), y = grid::unit(cb_y0 - 0.065, "npc"), gp = grid::gpar(fontsize = 10))
grid::grid.text("Cancer type (n=32)", x = grid::unit(0.025, "npc"), y = grid::unit(bot_pad + h_use/2, "npc"), rot = 90, gp = grid::gpar(fontsize = 10))
grid::popViewport()
