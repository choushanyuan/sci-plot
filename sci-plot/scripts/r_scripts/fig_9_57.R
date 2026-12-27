# @figsize 11.2 4.8
suppressPackageStartupMessages({library(tidyverse); library(ggpubr)})
set.seed(57)
cell_types <- c("B.cells", "T.cells", "CD8.T.cells", "Cytotoxic.lymphocytes", "Endothelial.cells",
                "Fibroblasts", "Monocytic.lineage", "Myeloid.dendritic.cells", "Neutrophils", "NK.cells")
# Means for low-risk vs high-risk per cell type to match book Fig 9.57 shapes & p-values
mu_low  <- c(7.8, 7.9, 8.0, 7.8, 6.8, 8.0, 8.0, 8.6, 7.8, 7.9)
mu_high <- c(7.6, 7.7, 7.6, 7.7, 6.8, 8.8, 8.3, 8.3, 7.7, 8.0)
sd_low  <- c(0.85, 0.8, 0.9, 0.8, 0.35, 1.1, 0.85, 0.8, 0.75, 0.8)
sd_high <- c(0.65, 0.65, 0.9, 0.7, 0.32, 1.4, 0.95, 0.9, 0.8, 0.8)
raw_list <- list()
for (i in seq_along(cell_types)) {
  for (g in 1:2) {
    mu <- if (g == 1) mu_low[i] else mu_high[i]
    sdv <- if (g == 1) sd_low[i] else sd_high[i]
    v <- rnorm(60, mu, sdv)
    raw_list[[length(raw_list) + 1]] <- data.frame(x0 = i, cell = cell_types[i], value = v,
                                                  signature = ifelse(g == 1, "low-risk", "high-risk"), stringsAsFactors = FALSE)
  }
}
raw_df <- do.call(rbind, raw_list)
raw_df$signature <- factor(raw_df$signature, levels = c("low-risk", "high-risk"))
# Compute half-violin polygons for each (cell, signature)
poly_list <- list()
for (i in seq_along(cell_types)) {
  for (g in 1:2) {
    sub <- raw_df %>% filter(x0 == i, signature == levels(raw_df$signature)[g])
    y_grid <- seq(min(sub$value) - 0.3, max(sub$value) + 0.3, length.out = 120)
    den <- density(sub$value, from = min(y_grid), to = max(y_grid), n = 120, adjust = 1.5)$y
    # Scale density to max half-width 0.36
    hw <- 0.36 * den / max(den)
    # Left half (g=1) extends left from center i; right half (g=2) extends right
    xs <- if (g == 1) i - hw else i + hw
    px <- c(i, xs, i)
    py <- c(min(y_grid), y_grid, max(y_grid))
    poly_list[[length(poly_list) + 1]] <- data.frame(px = px, py = py, grp = sub$signature[1],
                                                    gid = paste(i, g, sep = "_"))
  }
}
poly_df <- do.call(rbind, poly_list)
# Inner boxplots and means using standard stat_summary on a dodged x position
dd2 <- raw_df
p <- ggplot() +
  geom_polygon(data = poly_df, aes(x = px, y = py, group = gid, fill = grp), color = NA) +
  # Thin central violin outline lines
  geom_path(data = poly_df, aes(x = px, y = py, group = gid), color = "black", linewidth = 0.25) +
  # Mean and SE error bars per group dodged slightly
  stat_summary(data = dd2, aes(x = x0, y = value, group = signature), fun.data = "mean_se",
               fun = "mean", geom = "errorbar", position = position_dodge(0.12), width = 0.08, linewidth = 0.45) +
  stat_summary(data = dd2, aes(x = x0, y = value, group = signature), fun = "mean", geom = "point",
               position = position_dodge(0.12), size = 1.6, color = "black") +
  stat_compare_means(data = dd2, aes(x = x0, y = value, group = signature), method = "t.test",
                     label = "p.format", label.y = 12.2, size = 2.8) +
  scale_x_continuous(breaks = seq_along(cell_types), labels = cell_types, limits = c(0.3, 10.7), expand = c(0.01, 0)) +
  scale_fill_manual(values = c("#C6CDF7", "#E6A0C4"), name = NULL) +
  scale_y_continuous(limits = c(3.8, 12.8), breaks = c(4, 6, 8, 10, 12)) +
  labs(x = NULL, y = NULL) +
  theme(axis.title = element_blank(),
        axis.text.x = element_text(angle = 45, hjust = 1, vjust = 1, color = "black", size = 9, margin = margin(b = 2)),
        axis.text.y = element_text(color = "black", size = 9, margin = margin(r = 1)),
        panel.background = element_rect(fill = NA, color = NA),
        panel.grid.minor = element_line(linewidth = 0.2, color = "#e5e5e5"),
        panel.grid.major = element_line(linewidth = 0.2, color = "#e5e5e5"),
        panel.border = element_rect(fill = NA, color = "black", linewidth = 1, linetype = "solid"),
        legend.key = element_blank(), legend.title = element_blank(),
        legend.text = element_text(color = "black", size = 8),
        legend.key.width = unit(0.5, "cm"), legend.key.height = unit(0.5, "cm"),
        legend.position = c(1, 0), legend.justification = c(1, 0),
        legend.background = element_rect(fill = "white", color = "black", linewidth = 0.3))
print(p)
