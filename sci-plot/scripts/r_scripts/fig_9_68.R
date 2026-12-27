# @figsize 11.4 7.4

suppressPackageStartupMessages({library(tidyverse)})
# Cluster totals and composition approximating book Fig 9.68 (Number of OCRs on y)
clusters <- paste0("C", 1:12)
comp_mat <- data.frame(
  Cluster = rep(clusters, each = 3),
  Type = rep(c("Distal", "Intragenic", "Proximal"), times = 12),
  n = c(
    102, 15, 3,
    66, 29, 8,
    23, 29, 4,
    62, 42, 6,
    6, 13, 3,
    13, 16, 5,
    58, 42, 8,
    8, 12, 5,
    36, 22, 6,
    9, 15, 5,
    13, 13, 4,
    3, 7, 4
  ),
  stringsAsFactors = FALSE
)
comp_mat$Cluster <- factor(comp_mat$Cluster, levels = clusters)
comp_mat$Type <- factor(comp_mat$Type, levels = c("Distal", "Intragenic", "Proximal"))
comp_mat <- comp_mat %>% arrange(Cluster, Type) %>%
  group_by(Cluster) %>% mutate(y_end = cumsum(n), y_start = lag(y_end, default = 0)) %>% ungroup()

# Build brick rectangles: bricks_per_layer = 4 bricks horizontally; layer height in y units = 2.5
# Each brick is an individual rect with small mortar gap; stagger odd layers by half brick
bpl <- 4
layer_h <- 2.5
gap_x <- 0.045
gap_y <- 0.18
brick_rows <- list()
for (i in seq_len(nrow(comp_mat))) {
  cl <- as.numeric(comp_mat$Cluster[i]); x_center <- cl
  x_min <- x_center - 0.40; x_max <- x_center + 0.40
  bw_total <- (x_max - x_min) / bpl
  ya <- comp_mat$y_start[i]; yb <- comp_mat$y_end[i]
  # Full layers within [ya, yb] aligned to global grid so mortar lines line up across stacks
  layers <- floor(yb / layer_h) - ceiling(ya / layer_h) + 1
  ls_min <- ceiling(ya / layer_h); ls_max <- floor(yb / layer_h) - 1
  if (ls_max >= ls_min) {
    for (L in ls_min:ls_max) {
      by0 <- L * layer_h + gap_y/2; by1 <- (L + 1) * layer_h - gap_y/2
      offset <- if (L %% 2 == 1) 0.5 * bw_total else 0
      # Draw 4 bricks covering [x_min - offset?] -> wrap clip to [x_min, x_max]
      for (b in -1:(bpl)) {
        bx0 <- max(x_min, x_min + (b - 1)*bw_total + offset + gap_x)
        bx1 <- min(x_max, x_min + b*bw_total + offset - gap_x)
        if (bx1 > bx0 + 0.005) {
          brick_rows[[length(brick_rows) + 1]] <- data.frame(xmin = bx0, xmax = bx1, ymin = max(by0, ya), ymax = min(by1, yb),
            Type = comp_mat$Type[i], stringsAsFactors = FALSE)
        }
      }
    }
  }
  # Remaining partial segments at top/bottom of this block so full height is filled
  # Draw base underlay rectangles per type block to guarantee solid columns behind mortar lines
}
type_cols <- c("Distal" = "#788FCE", "Intragenic" = "#E6956F", "Proximal" = "#A6BA96")
base_blocks <- comp_mat
brick_df <- bind_rows(brick_rows)
# Filter bricks strictly inside their own y-block
keep_idx <- sapply(seq_len(nrow(brick_df)), function(r) {
  # approximate via matching cluster: use any overlap exact containment in comp_mat
  any(comp_mat$Type == brick_df$Type[r] & brick_df$ymin[r] >= comp_mat$y_start - 1e-6 & brick_df$ymax[r] <= comp_mat$y_end + 1e-6 &
        brick_df$xmin[r] >= as.numeric(comp_mat$Cluster) - 0.41 & brick_df$xmax[r] <= as.numeric(comp_mat$Cluster) + 0.41 &
        abs(as.numeric(comp_mat$Cluster) - mean(c(brick_df$xmin[r], brick_df$xmax[r]))) < 0.45)
})
# Simpler & cleaner: rebuild bricks directly per y-block without cross-block leakage
brick_rows2 <- list()
for (i in seq_len(nrow(comp_mat))) {
  xc <- as.numeric(comp_mat$Cluster[i])
  x_min <- xc - 0.40; x_max <- xc + 0.40
  bw_total <- (x_max - x_min) / bpl
  ya <- comp_mat$y_start[i]; yb <- comp_mat$y_end[i]
  L_start <- floor(ya / layer_h); L_end <- floor(yb / layer_h)
  for (L in L_start:L_end) {
    by0 <- max(ya, L * layer_h) + gap_y/2
    by1 <- min(yb, (L + 1) * layer_h) - gap_y/2
    if (by1 <= by0 + 0.02) next
    offset <- if (L %% 2 == 1) 0.5 * bw_total else 0
    for (b in -1:(bpl + 1)) {
      bx0 <- max(x_min, x_min + (b - 1)*bw_total + offset + gap_x)
      bx1 <- min(x_max, x_min + b*bw_total + offset - gap_x)
      if (bx1 > bx0 + 0.005) {
        brick_rows2[[length(brick_rows2) + 1]] <- data.frame(xmin = bx0, xmax = bx1, ymin = by0, ymax = by1,
          Cluster = comp_mat$Cluster[i], Type = comp_mat$Type[i], stringsAsFactors = FALSE)
      }
    }
  }
}
brick_df <- bind_rows(brick_rows2)

p <- ggplot() +
  geom_rect(data = brick_df, aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = Type),
            color = NA) +
  geom_rect(data = comp_mat %>% filter(n > 0), aes(xmin = as.numeric(Cluster) - 0.40, xmax = as.numeric(Cluster) + 0.40,
            ymin = y_start, ymax = y_end, color = Type), fill = NA, linewidth = 0.3, show.legend = FALSE) +
  scale_fill_manual(values = type_cols, breaks = c("Distal", "Intragenic", "Proximal")) +
  scale_color_manual(values = type_cols, breaks = NULL) +
  scale_x_discrete(limits = clusters, expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 126), breaks = c(0, 50, 100), expand = expansion(mult = c(0, 0.02))) +
  labs(x = NULL, y = "Number of OCRs", fill = NULL) +
  theme_bw(base_size = 12) +
  theme(panel.grid.major.x = element_blank(), panel.grid.minor = element_blank(),
        panel.grid.major.y = element_line(color = "#ECECEC", linewidth = 0.5),
        panel.border = element_blank(),
        axis.line.y = element_line(color = "black"), axis.line.x = element_blank(),
        axis.text.x = element_text(color = "black", face = "bold", size = 12, margin = margin(t = 5)),
        axis.text.y = element_text(color = "black", size = 11),
        axis.title.y = element_text(color = "black", face = "bold", size = 12),
        axis.ticks.length.x = unit(0, "pt"),
        legend.position = "top", legend.direction = "horizontal",
        legend.text = element_text(face = "bold", size = 12, color = "black"),
        legend.key.height = unit(0.45, "cm"), legend.key.width = unit(0.6, "cm"),
        plot.background = element_rect(fill = "white", color = NA)) +
  guides(fill = guide_legend(nrow = 1, override.aes = list(color = NA)))
print(p)
