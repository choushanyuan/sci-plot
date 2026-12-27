# @figsize 9.6 8.6
suppressPackageStartupMessages({library(wesanderson); library(ggplot2)})
nms <- names(wes_palettes)
# Arrange 2 columns: split into left and right halves
half <- ceiling(length(nms) / 2)
tiles <- list(); titles <- list(); hext <- list()
cur_y <- 0
for (col_i in 0:1) {
  idx_vec <- if (col_i == 0) seq_len(half) else seq.int(half + 1, length(nms))
  yv <- length(idx_vec)
  for (ii in seq_along(idx_vec)) {
    nm <- nms[idx_vec[ii]]
    cols <- as.character(wes_palettes[[nm]])
    nc <- length(cols)
    y0 <- (length(idx_vec) - ii + 1) * 1.35
    titles[[length(titles) + 1]] <- data.frame(x = col_i * 6.2 + 2.7, y = y0 + 0.52, label = nm)
    for (k in seq_len(nc)) {
      x_left <- col_i * 6.2 + (k - 1) * (5.4 / nc)
      tiles[[length(tiles) + 1]] <- data.frame(xmin = x_left, xmax = x_left + 5.4 / nc, ymin = y0 - 0.38, ymax = y0 + 0.32, fill = cols[k])
      hext[[length(hext) + 1]] <- data.frame(x = x_left + 2.7 / nc, y = y0 - 0.03, label = cols[k])
    }
  }
}
tdf <- do.call(rbind, tiles); ttdf <- do.call(rbind, titles); hdf <- do.call(rbind, hext)
ggplot() +
  geom_rect(data = tdf, aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = fill), colour = "#444444", linewidth = 0.25) +
  geom_text(data = hdf, aes(x = x, y = y, label = label), size = 1.85, colour = "#333333", fontface = "bold") +
  geom_text(data = ttdf, aes(x = x, y = y, label = label), size = 3.0, fontface = "bold", colour = "black") +
  scale_fill_identity() + coord_cartesian(clip = "off") + theme_void()
