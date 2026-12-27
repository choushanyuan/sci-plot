# @figsize 8.6 6.4
suppressPackageStartupMessages({library(ggplot2); library(scales); library(ggsci)})
Gene_lv <- c("Core", "Softcore", "Dispensable", "Private")
col_names <- c("Double", "Variable", "Single")
mat_vals <- matrix(c(
  22.0, 1.2, 5.5, 1.3,
  10.5, 5.2, 10.0, 4.3,
  0.8, 1.5, 9.0, 33.7
), nrow = 4, ncol = 3, byrow = FALSE)
# mat_vals[gene_idx, col_idx] built explicitly per row below for clarity
m <- matrix(c(
  22.0, 10.5, 0.8,   # Core
  1.2,  5.2,  1.5,   # Softcore
  5.5,  10.0, 9.0,   # Dispensable
  1.3,  4.3,  33.7   # Private
), nrow = 4, byrow = TRUE)
col_tot <- colSums(m)
tot_all <- sum(col_tot)
col_w <- col_tot / tot_all
# x segments with small offset 0.01
off <- 0.012
x_starts <- c(0, cumsum(col_w)[1:2])
x_segs <- list()
rect_rows <- list()
for (j in seq_along(col_names)) {
  xa <- x_starts[j]; xb <- x_starts[j] + col_w[j]
  # y shares within column, stack Private at bottom? Original geom_mosaic stacks first level Core at top or bottom: standard mosaic stacks first level at bottom or top; NPG Core red block place at top like book -> stack from top
  y_cum <- 1.0
  for (i in seq_along(Gene_lv)) {
    frac <- m[i, j] / col_tot[j]
    ya <- y_cum - frac; yb <- y_cum
    y_cum <- ya
    rect_rows[[length(rect_rows)+1]] <- data.frame(
      xmin = xa + off/2, xmax = xb - off/2, ymin = ya + off/2, ymax = yb - off/2,
      Gene = Gene_lv[i], name = col_names[j], stringsAsFactors = FALSE
    )
  }
}
rect_df <- do.call(rbind, rect_rows)
rect_df$Gene <- factor(rect_df$Gene, levels = Gene_lv)

p <- ggplot(rect_df) +
  geom_rect(aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = Gene),
            color = "grey25", linewidth = 0.45) +
  scale_y_continuous(labels = scales::percent, expand = c(0, 0)) +
  scale_x_continuous(breaks = x_starts + col_w/2, labels = col_names, expand = c(0, 0)) +
  scale_fill_npg() +
  labs(x = "Gene set groups", y = NULL) +
  guides(fill = guide_legend(override.aes = list(size = 1.5), title = NULL)) +
  theme_classic(base_size = 12) +
  theme(legend.position = "top", legend.title = element_blank(),
        axis.text = element_text(color = "black", size = 11, face = "bold"),
        axis.text.x = element_text(margin = margin(t = 6)),
        axis.ticks.x = element_blank(),
        axis.line = element_line(color = "black", linewidth = 0.6),
        plot.background = element_rect(fill = "white", color = NA))
print(p)
