# @figsize 10.0 10.8
suppressPackageStartupMessages({library(MetBrewer); library(ggplot2)})
nms <- names(MetPalettes)
ncol_p <- 4
per_col <- ceiling(length(nms) / ncol_p)
tiles <- list(); titles <- list()
for (col_i in 0:(ncol_p - 1)) {
  idx_vec <- seq.int(col_i * per_col + 1, min((col_i + 1) * per_col, length(nms)))
  for (ii in seq_along(idx_vec)) {
    nm <- nms[idx_vec[ii]]
    cols <- as.character(MetPalettes[[nm]][[1]])
    nc <- length(cols)
    y0 <- (per_col - ii + 1) * 1.2
    titles[[length(titles) + 1]] <- data.frame(x = col_i * 3.0 + 1.3, y = y0 + 0.42, label = nm)
    for (k in seq_len(nc)) {
      x_left <- col_i * 3.0 + (k - 1) * (2.5 / nc)
      tiles[[length(tiles) + 1]] <- data.frame(xmin = x_left, xmax = x_left + 2.5 / nc, ymin = y0 - 0.28, ymax = y0 + 0.26, fill = cols[k])
    }
  }
}
tdf <- do.call(rbind, tiles); ttdf <- do.call(rbind, titles)
p <- ggplot() +
  geom_rect(data = tdf, aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = fill), colour = "#555555", linewidth = 0.2) +
  geom_text(data = ttdf, aes(x = x, y = y, label = label), size = 2.7, fontface = "bold", colour = "black") +
  scale_fill_identity() + coord_cartesian(clip = "off") + theme_void()
print(p)
