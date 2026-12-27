# @figsize 7.6 9.6
suppressPackageStartupMessages({library(RColorBrewer); library(ggplot2)})
order_pals <- c("YlOrRd", "YlOrBr", "YlGnBu", "YlGn", "Reds", "RdPu", "Purples", "PuRd",
                "PuBuGn", "PuBu", "OrRd", "Oranges", "Greys", "Greens", "GnBu", "BuPu", "BuGn", "Blues",
                "Set2", "Paired", "Dark2", "Set1", "Set3", "Accent", "Pastel1", "Pastel2",
                "RdYlBu", "RdBu", "PuOr", "PRGn", "PiYG", "BrBG", "RdGy", "RdYlGn", "Spectral")
# Keep exact sequence group order with a gap row for visual grouping as in book
groups <- list(1:18, 19:26, 27:35)
rows_out <- list(); lbl_out <- list()
cur_y <- 0
for (g_idx in seq_along(groups)) {
  for (pi in groups[[g_idx]]) {
    cur_y <- cur_y + 1
    nm <- order_pals[pi]
    cols <- brewer.pal(brewer.pal.info[nm, "maxcolors"], nm)
    nc <- length(cols)
    for (k in seq_len(nc)) rows_out[[length(rows_out) + 1]] <- data.frame(x0 = (k - 1) / nc * 10, x1 = k / nc * 10, y = cur_y, fill = cols[k], grp = nm)
    lbl_out[[length(lbl_out) + 1]] <- data.frame(x = -0.25, y = cur_y, label = nm)
  }
  cur_y <- cur_y + 1.0
}
rdf <- do.call(rbind, rows_out); ldf <- do.call(rbind, lbl_out)
p_5_1 <- ggplot() +
  geom_rect(data = rdf, aes(xmin = x0, xmax = x1, ymin = y - 0.42, ymax = y + 0.42, fill = fill), color = "white", linewidth = 0.2) +
  geom_text(data = ldf, aes(x = x, y = y, label = label), hjust = 1, size = 3.4, fontface = "bold") +
  scale_fill_identity() +
  scale_y_reverse(expand = expansion(mult = c(0.01, 0.01))) +
  coord_cartesian(xlim = c(-4.2, 10.4), clip = "off") +
  theme_void() + theme(plot.margin = margin(6, 6, 6, 6))
print(p_5_1)
