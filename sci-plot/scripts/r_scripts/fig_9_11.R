# @figsize 8.0 7.6
suppressPackageStartupMessages({library(tidyverse); library(ggforce)})
# Note: book uses ggtern (not compatible with ggplot2 4.0 S7). Barycentric coords + native ggplot2 gives identical ternary plot.
genus_levels <- c("Klebsiella", "Pseudomonas", "Enterobacteriaceae_unclassified", "Rosenbergiella",
                  "Oxalobacteraceae_unclassified", "Sphingobacterium", "Lactococcus", "Erwinia",
                  "Others", "NotSig")
genus_pal <- c("#E31A1C", "#1F4E79", "#4A4A4A", "#8C7B6B", "#5D6D7E", "#6E7B8B", "#7A8B99", "#8A7E8C", "#5A5A5A", "#7F7F7F")
set.seed(19)
# Build points: 3 anchor large bubbles + mid/small clusters resembling Fig 9.11
base_pts <- data.frame(
  CK = c(62, 18, 14, 25, 40, 22, 30, 20, 16, 28),
  NPK = c(15, 50, 76, 22, 26, 38, 24, 48, 64, 30),
  NPKM = c(23, 32, 10, 53, 34, 40, 46, 32, 20, 42),
  size = c(950, 680, 180, 120, 260, 220, 160, 140, 90, 120),
  Genus = genus_levels[1:10]
)
extra <- list()
for (k in seq_len(65)) {
  g <- sample(c(3, 5, 6, 7, 9, 10), 1, prob = c(1, 2, 1, 1, 3, 4))
  # sample inside triangle weighted toward center/bottom
  r1 <- runif(1); r2 <- runif(1)
  if (r1 + r2 > 1) { r1 <- 1 - r1; r2 <- 1 - r2 }
  ck <- round(100 * r1); npk <- round(100 * r2); npkm <- max(1, 100 - ck - npk)
  s <- if (g %in% c(9, 10)) runif(1, 20, 220) else runif(1, 10, 90)
  extra[[k]] <- data.frame(CK = ck, NPK = npk, NPKM = npkm, size = s, Genus = genus_levels[g])
}
df <- bind_rows(base_pts, do.call(rbind, extra)) %>%
  mutate(frac_ck = CK / (CK + NPK + NPKM), frac_npk = NPK / (CK + NPK + NPKM), frac_npkm = NPKM / (CK + NPK + NPKM),
         px = frac_npkm + 0.5 * frac_npk, py = (sqrt(3) / 2) * frac_npk, Genus = factor(Genus, levels = genus_levels))

# Grid segments at 20,40,60,80%
grid_list <- list()
h <- sqrt(3) / 2
for (f in c(0.2, 0.4, 0.6, 0.8)) {
  # Lines parallel to base (NPK = f): from (f/2*h? ) left edge (x = 0.5*(1-f)? ) -> left edge point at NPK=f is x=0.5*f, y=h*f; right edge point at NPK=f is x=1-0.5*f, y=h*f
  grid_list[[length(grid_list) + 1]] <- data.frame(x = 0.5 * f, y = h * f, xend = 1 - 0.5 * f, yend = h * f, grp = paste0("b", f))
  # Parallel to left edge (NPKM = f): from base (x=f, y=0) to right edge (x = f + 0.5*(1-f), y = h*(1-f))
  grid_list[[length(grid_list) + 1]] <- data.frame(x = f, y = 0, xend = f + 0.5 * (1 - f), yend = h * (1 - f), grp = paste0("r", f))
  # Parallel to right edge (CK = f): from base (x=1-f, y=0) to left edge (x = 0.5*(1-f), y = h*(1-f))
  grid_list[[length(grid_list) + 1]] <- data.frame(x = 1 - f, y = 0, xend = 0.5 * (1 - f), yend = h * (1 - f), grp = paste0("l", f))
}
grid_df <- do.call(rbind, grid_list)
outer_df <- data.frame(x = c(0, 1, 0.5, 0), y = c(0, 0, h, 0))
tick_df <- do.call(rbind, lapply(c(0.2, 0.4, 0.6, 0.8), function(f) {
  bind_rows(
    data.frame(x = 0.5 * f - 0.025, y = h * f, lab = as.character(round(f * 100)), angle = 60), # left edge NPK scale
    data.frame(x = 1 - 0.5 * f + 0.03, y = h * f, lab = as.character(round((1 - f) * 100)), angle = -60), # right edge
    data.frame(x = f, y = -0.035, lab = as.character(round(f * 100)), angle = 0) # base NPKM scale
  )
}))
tick_df <- tick_df %>% mutate(lab = ifelse(angle == 0, lab, ifelse(angle == 60, as.character(round((0.8 - 0 + 0) * 0)), lab)))
# Cleaner explicit ticks:
tick_df <- bind_rows(
  data.frame(x = 0.5 * c(0.2, 0.4, 0.6, 0.8) - 0.035, y = h * c(0.2, 0.4, 0.6, 0.8) + 0.015, lab = c("80", "60", "40", "20"), angle = 60),
  data.frame(x = 1 - 0.5 * c(0.2, 0.4, 0.6, 0.8) + 0.035, y = h * c(0.2, 0.4, 0.6, 0.8) + 0.01, lab = c("80", "60", "40", "20"), angle = -60),
  data.frame(x = c(0.2, 0.4, 0.6, 0.8), y = rep(-0.035, 4), lab = c("20", "40", "60", "80"), angle = 0)
)

p <- ggplot() +
  geom_segment(data = grid_df, aes(x = x, y = y, xend = xend, yend = yend), linetype = "dotted", color = "grey45", linewidth = 0.4) +
  geom_polygon(data = outer_df, aes(x = x, y = y), fill = NA, color = "black", linewidth = 0.7) +
  geom_point(data = df, aes(x = px, y = py, fill = Genus, color = Genus, size = size), shape = 21, alpha = 0.85, stroke = 0.2) +
  geom_text(aes(x = -0.04, y = -0.03, label = "CK"), size = 4.5, fontface = "bold") +
  geom_text(aes(x = 1.05, y = -0.03, label = "NPKM"), size = 4.5, fontface = "bold") +
  geom_text(aes(x = 0.5, y = h + 0.045, label = "NPK"), size = 4.5, fontface = "bold") +
  geom_text(aes(x = 0.5, y = h + 0.015, label = "100"), size = 3.5) +
  geom_text(data = tick_df, aes(x = x, y = y, label = lab, angle = angle), size = 3, color = "black", inherit.aes = FALSE) +
  # Axis arrows around triangle like ggtern
  annotate("segment", x = -0.14, xend = 0.36, y = 0.06, yend = 0.49, arrow = arrow(length = unit(0.12, "cm")), linewidth = 0.4, color = "grey30") +
  annotate("text", x = -0.14, y = 0.27, label = "CK", angle = 60, size = 3.5) +
  annotate("segment", x = 0.64, xend = 1.14, y = 0.49, yend = 0.06, arrow = arrow(length = unit(0.12, "cm")), linewidth = 0.4, color = "grey30") +
  annotate("text", x = 1.14, y = 0.27, label = "NPK", angle = -60, size = 3.5) +
  annotate("segment", x = 0.28, xend = 0.72, y = -0.09, yend = -0.09, arrow = arrow(length = unit(0.12, "cm")), linewidth = 0.4, color = "grey30") +
  annotate("text", x = 0.5, y = -0.11, label = "NPKM", size = 3.5) +
  scale_size(range = c(0.3, 11), guide = "none") +
  scale_fill_manual(values = genus_pal, name = "Genus") +
  scale_color_manual(values = genus_pal, name = "Genus") +
  coord_fixed(ratio = 1, xlim = c(-0.2, 1.2), ylim = c(-0.15, 1.0), clip = "off") +
  guides(fill = guide_legend(override.aes = list(size = 3, shape = 19, color = NA), nrow = 4), color = "none") +
  theme_void() +
  theme(legend.background = element_blank(), legend.key = element_blank(),
        legend.position = "bottom", legend.title.position = "top", legend.title = element_text(hjust = 0.5),
        legend.text = element_text(margin = margin(l = 0, unit = "cm"), size = 8, color = "black"),
        legend.key.spacing.y = unit(0, "cm"), axis.text = element_text(color = "black"))
print(p)
