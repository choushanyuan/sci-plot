# @figsize 6.8 5.4
suppressPackageStartupMessages({library(tidyverse); library(scico)})
vol_df <- data.frame(
  x = rep(seq_len(ncol(volcano)), each = nrow(volcano)),
  y = rep(seq_len(nrow(volcano)), ncol(volcano)),
  height = as.vector(volcano)
)
p <- ggplot(vol_df, aes(x = x, y = y, fill = height)) + geom_raster() +
  scale_fill_scico(palette = "corkO") +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0)) + theme_bw()
print(p)
