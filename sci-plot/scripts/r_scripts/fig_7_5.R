# @figsize 6.8 5.8
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr); library(grid)})
suppressPackageStartupMessages({library(tidyverse); library(ggrepel)})
set.seed(42)
genes <- c("DLL1", "DLL3", "EPCAM", "ASCL1", "NOTCH3", "NOTCH2", "YAP1", "TGFB1", "VIM",
           "REST", "MYCN", "NEUROD1", "MYC", "POU2F3", "FOXA2")
# Loadings in target PC1/PC2 book space
ld <- data.frame(
  gene = genes,
  PC1 = c(-1.45, -1.62, -1.75, -1.30, 0.45, 1.05, 0.95, 1.35, 2.10, 2.25, -0.55, -0.35, 2.45, -0.25, -0.85),
  PC2 = c(1.25, 1.05, 1.12, 0.95, -1.85, -1.55, -1.95, -1.25, -0.85, 0.25, -2.05, -2.25, -0.35, -1.30, -0.95)
)
# Build sample coordinates matching original figure: blue left, dark center, orange right/lower-right
n_per <- 20
centers <- list(c(-2.1, 0.35), c(0.35, 0.55), c(1.1, -1.35))
subtypes <- rep(c("SCNC_A", "SCNC_N", "SCNC_Y"), each = n_per)
pts_list <- lapply(1:3, function(g) {
  m <- matrix(rnorm(n_per * 2, 0, 0.85), nrow = n_per, ncol = 2)
  sweep(m, 2, centers[[g]], "+")
})
pc_pts <- do.call(rbind, pts_list)
# Add a couple of outlier points like book (top-left high blue, bottom outlier)
pc_pts[1, ] <- c(-2.4, 2.15)
pc_pts[6, ] <- c(-1.8, -2.1)
pdf_df <- data.frame(x = pc_pts[, 1], y = pc_pts[, 2], Subtype = factor(subtypes, levels = c("SCNC_A", "SCNC_N", "SCNC_Y")))
p <- ggplot(pdf_df, aes(x, y)) +
  geom_point(aes(color = Subtype), size = 2.8) +
  geom_segment(data = ld, aes(x = 0, y = 0, xend = PC1, yend = PC2), inherit.aes = FALSE,
               arrow = arrow(length = unit(0.16, "cm")), color = "grey45", linewidth = 0.5) +
  geom_text_repel(data = ld, aes(x = PC1 * 1.12, y = PC2 * 1.12, label = gene), inherit.aes = FALSE,
                  color = "#C26A85", size = 3.8, box.padding = 0.35, point.padding = 0.2, min.segment.length = 0, seed = 42) +
  geom_hline(yintercept = 0, linetype = "dashed", color = "black", linewidth = 0.6) +
  geom_vline(xintercept = 0, linetype = "dashed", color = "black", linewidth = 0.6) +
  scale_color_manual(values = c("SCNC_A" = "#64A4C9", "SCNC_N" = "#4A3B31", "SCNC_Y" = "#C9642B")) +
  scale_x_continuous(limits = c(-3.4, 3.4), breaks = c(-2.5, 0.0)) +
  scale_y_continuous(limits = c(-3.2, 2.6), breaks = c(-4, -2, 0, 2)) +
  labs(x = "(PC1: 32.28%)", y = "(PC2: 13.8%)") +
  theme_bw() +
  theme(panel.background = element_rect(fill = "white", colour = "black"),
        panel.grid.major = element_line(colour = "#F0F0F0"),
        plot.title = element_blank(), legend.title = element_blank(),
        legend.position = "right", legend.justification = c(1, 0),
        axis.text = element_text(color = "black"))
print(p)
