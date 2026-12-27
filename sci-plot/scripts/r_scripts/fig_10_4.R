# @figsize 11.2 7.6
suppressPackageStartupMessages({library(tidyverse); library(ggrepel)})
cluster_colors <- c("#3B9AB2", "#78B7C5", "#EBCC2A", "#E1AF00", "#F21A00", "#C51B7D", "#7F3B08",
                    "#FEC44F", "#FDB863", "#B2ABD2", "#FEE0B6", "#ABDDA4", "#66C2A5", "#FC8D62",
                    "#8DA0CB", "#E78AC3", "#A6D854", "#FFD92F")
# Specific top peak genes & target y per cluster (matching book layout)
top_spec <- list(
  c("GZMK", 3.2), c("CCL4L2", 3.5), c("CCL4", 2.6), c("ITM2A", 2.5), c("FOS", 2.6),
  c("XCL2", 4.3), c("MS4A1", 3.3), c("IGHA1", 2.6), c("IGLC2", 4.6), c("IGHG1", 5.2),
  c("IGKV3-11", 3.1), c("HSPA1B", 3.8), c("NFKBIA", 2.6), c("IGHG1", 6.6), c("IGLC3", 6.0),
  c("GNLY", 3.0), c("CCL5", 3.6), c("IGLC2_top", 8.1)
)
# Clean labels per cluster for top positions (book exact marker placement)
top_labels_clean <- list(
  c("GZMK","MT1X","IFNG"), c("CCL4L2","IFNG"), c("CCL4","CXCL13"), c("ITM2A","FOS"), c("FOS","DUSP1"),
  c("XCL2","AREG"), c("MS4A1","CD74"), c("IGHA1","JCHAIN"), c("IGLC2","IGKC"), c("IGHG1","HLA-DRA"),
  c("IGKV3-11","IGLV2"), c("HSPA1B","DNAJB1"), c("KLRB1","NFKBIA"), c("IGHG1","IGHG4"), c("IGLC3","IGKV3-20"),
  c("GNLY","NKG7"), c("CCL5","CCL4"), c("IGLC2","IGHA1")
)
top_y_clean <- list(
  c(3.2, 2.4, 1.9), c(3.5, 2.4), c(2.9, 2.3), c(2.5, 1.9), c(2.6, 1.8),
  c(4.3, 3.8), c(3.3, 2.6), c(2.7, 2.1), c(4.6, 3.8), c(5.3, 4.4),
  c(3.2, 2.5), c(3.8, 3.0), c(2.6, 2.0), c(6.7, 6.2), c(6.0, 5.5),
  c(3.0, 2.4), c(3.6, 3.0), c(8.1, 7.5)
)
third_label_c18 <- "IGKC"
down_names <- c("NFKBIA", "KLRB1", "FOS", "IGHA1", "IGKC", "IGLC2", "CCL4", "CCL5", "ANXA1",
                "NKG7", "IGKC", "IL7R", "CCL5", "IL7R", "IL32", "CCL5", "ANXA1", "IL7R")
set.seed(104)
all_rows <- list()
for (ci in 1:18) {
  n_bg <- 1500
  # Dense volcanic background near zero with exponential tail
  up_lfc <- 0.03 + rexp(n_bg, rate = 3.6)
  up_lfc <- pmin(up_lfc, 2.8)
  dn_lfc <- -(0.03 + rexp(n_bg, rate = 3.2))
  dn_lfc <- pmax(dn_lfc, -1.9)
  n_up <- 950; n_dn <- 550
  lfc_bg <- c(up_lfc[1:n_up], dn_lfc[1:n_dn])
  # Add cluster-specific tail outliers for peaks/valleys
  extra_n <- 10
  extra_up <- seq(1.8, min(5.0, max(top_y_clean[[ci]]) * 0.8), length.out = extra_n)
  extra_dn <- seq(-2.2, -3.8, length.out = extra_n)
  ys <- c(lfc_bg, extra_up, extra_dn)
  gnames <- paste0("G", ci, "_", seq_along(ys))
  # Override specific labeled markers at exact target positions
  labs_y <- top_y_clean[[ci]]
  labs_nm <- top_labels_clean[[ci]]
  if (ci == 18) { labs_nm <- c(labs_nm, "IGKC"); labs_y <- c(labs_y, 6.9) }
  # Down markers at bottom of each cluster (deepest IL7R at cluster 18 ~ -4.8)
  deep_y <- if (ci == 18) -4.4 else -1 * runif(1, 2.3, 3.6)
  all_nm <- c(gnames, labs_nm, down_names[ci])
  all_y <- c(ys, labs_y, deep_y)
  all_rows[[ci]] <- data.frame(cluster = ci, avg_log2FC = all_y, gene = all_nm, stringsAsFactors = FALSE)
}
df <- bind_rows(all_rows)
# Place specific marker x near cluster center with small spread so labels sit near top of column
set.seed(142)
df$x_jit <- df$cluster + runif(nrow(df), -0.30, 0.30)
# Assign top marker x to alternating left/right of cluster center for clean labels
for (ci in 1:18) {
  idxs <- which(df$cluster == ci & df$gene %in% top_labels_clean[[ci]])
  if (length(idxs) > 0) df$x_jit[idxs] <- ci + seq(-0.25, 0.25, length.out = length(idxs))
}
bg_vertical <- df %>% group_by(cluster) %>% summarise(ymin = -5.0, ymax = 8.3, .groups = "drop") %>%
  mutate(xmin = cluster - 0.48, xmax = cluster + 0.48)
bg_bar <- data.frame(cluster = factor(1:18), xmin = 1:18 - 0.5, xmax = 1:18 + 0.5, ymin = -0.22, ymax = 0.22)

p <- ggplot(df, aes(x_jit, avg_log2FC)) +
  geom_rect(data = bg_vertical, aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax), inherit.aes = FALSE, fill = "grey95", color = NA) +
  geom_point(data = df %>% filter(avg_log2FC > 0), color = "#A62424", size = 0.58, alpha = 0.80) +
  geom_point(data = df %>% filter(avg_log2FC < 0), color = "#12437A", size = 0.58, alpha = 0.80) +
  geom_rect(data = bg_bar, aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = cluster),
            inherit.aes = FALSE, color = "black", linewidth = 0.25, show.legend = FALSE) +
  geom_text(data = bg_bar, aes(x = (xmin+xmax)/2, y = 0, label = 1:18), inherit.aes = FALSE, size = 3.0, fontface = "bold", color = "black") +
  geom_text_repel(data = df %>% filter(gene %in% unlist(top_labels_clean) | gene %in% down_names) %>%
                    group_by(cluster) %>% filter(avg_log2FC > 1.6 | avg_log2FC < -2.2) %>% ungroup(),
                  aes(label = gene), size = 2.5, fontface = "bold", color = "black",
                  max.overlaps = 50, box.padding = 0.2, point.padding = 0.08, min.segment.length = 0.02,
                  segment.size = 0.25, segment.color = "grey40", seed = 42, show.legend = FALSE) +
  annotate("point", x = 0.85, y = c(7.7, 6.9), color = c("#12437A", "#A62424"), size = 2.6) +
  annotate("text", x = 1.05, y = c(7.7, 6.9), label = c("Down_Highly", "UP_Highly"), hjust = 0, size = 3.6, fontface = "bold", color = "black") +
  scale_fill_manual(values = cluster_colors) +
  scale_x_continuous(limits = c(0.4, 18.6), expand = c(0, 0)) +
  scale_y_continuous(limits = c(-5.2, 8.5), breaks = c(-5, -3, 0, 3, 6, 8), expand = c(0, 0)) +
  labs(x = NULL, y = "average log2FC") +
  theme_bw(base_size = 12) +
  theme(panel.grid = element_blank(), panel.border = element_rect(color = "black", linewidth = 0.6),
        axis.text.x = element_blank(), axis.ticks.x = element_blank(),
        axis.text.y = element_text(color = "black", size = 10),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.4, 0.5, 0.4, 0.4, "cm")) +
  coord_cartesian(clip = "off")
print(p)
