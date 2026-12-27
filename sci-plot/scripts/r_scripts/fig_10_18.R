# @figsize 8.2 8.0
suppressPackageStartupMessages(library(tidyverse))
suppressPackageStartupMessages(library(ggforce))
suppressPackageStartupMessages(library(corrplot))

set.seed(118)
genes18 <- c("ADIRF", "BHMT", "CAPN5", "CD14", "CYP2J2", "CYP4B1", "FAM174B", "FBP1", "GAREM",
             "GATA3", "GDPD3", "GPD1L", "HMGCS2", "PLEKHG6", "PPARG", "PPFIBP2", "RAB15", "SLC27A2")
r_to_adirf <- c(1.0, 0.42, -0.12, 0.15, -0.25, 0.78, 0.55, 0.62, -0.1,
                -0.35, 0.72, -0.05, 0.68, 0.88, 0.48, 0.22, 0.85, 0.12)
names(r_to_adirf) <- genes18

# Nodes around circle with ADIRF at top (0, 1), 17 others clockwise evenly
ang_vec <- c(pi / 2, pi / 2 - seq(2 * pi / 18, 2 * pi * 17 / 18, length.out = 17))
lay_df <- data.frame(
  name = genes18,
  x = cos(ang_vec),
  y = sin(ang_vec),
  fill_r = r_to_adirf,
  stringsAsFactors = FALSE
)

# Build curved bezier edges (concave toward inside of circle like book's fan edges)
bez_list <- list()
for (j in 2:18) {
  x0 <- 0; y0 <- 1
  x3 <- lay_df$x[j]; y3 <- lay_df$y[j]
  # Control point near center (0.12 * (p0 + p3)) bows curve inward gracefully
  cx <- 0.22 * (x0 + x3) * 0.5
  cy <- 0.22 * (y0 + y3) * 0.5
  bez_list[[j - 1]] <- data.frame(
    x = c(x0, cx, x3), y = c(y0, cy, y3),
    grp = j - 1, rel_col = "Positive", stringsAsFactors = FALSE
  )
  bez_list[[j - 1]]$rel_col <- ifelse(r_to_adirf[j] > 0, "Positive", "Negative")
}
bez_df <- do.call(rbind, bez_list)

# Split into positive and negative data frames for clean color scale on geom_bezier(aes(color = rel_col))
bez_df$rel_col <- factor(bez_df$rel_col, levels = c("Negative", "Positive"))

# Tangent angle at point (x, y) for radial outward label orientation
rad_ang_deg <- atan2(lay_df$y, lay_df$x) * 180 / pi
txt_ang <- rad_ang_deg - 90
# Flip angles on left half so labels are never upside down
flip_mask <- lay_df$x < 0
txt_ang[flip_mask] <- txt_ang[flip_mask] + 180
lay_df$txt_ang <- txt_ang
lay_df$hjust_v <- 0.5
lay_df$label_x <- lay_df$x * 1.20
lay_df$label_y <- lay_df$y * 1.20

p <- ggplot() +
  ggforce::geom_bezier(data = bez_df, aes(x = x, y = y, group = grp, color = rel_col), linewidth = 0.85, show.legend = TRUE) +
  scale_color_manual(values = c("Negative" = "grey65", "Positive" = "#7294D4"), name = NULL,
                     guide = guide_legend(order = 2, override.aes = list(linewidth = 0.9))) +
  geom_point(data = lay_df, aes(x = x, y = y, fill = fill_r, size = abs(fill_r)), shape = 21, color = "black", stroke = 0.9) +
  scale_fill_gradientn(colors = corrplot::COL2("PRGn"), limits = c(-0.5, 1), name = NULL,
                       guide = guide_colorbar(order = 1, barwidth = unit(0.4, "cm"), barheight = unit(3.0, "cm"))) +
  scale_size(range = c(3, 6.5), guide = "none") +
  geom_text(data = lay_df, aes(x = label_x, y = label_y, label = name, angle = txt_ang, hjust = hjust_v),
            size = 3.6, color = "black", vjust = 0.5) +
  theme_void() +
  theme(legend.position = "right", legend.title = element_blank(),
        legend.text = element_text(color = "black", size = 10),
        legend.box = "vertical", legend.spacing.y = unit(0.5, "cm"),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.4, 0.4, 0.4, 0.4, unit = "cm")) +
  coord_fixed(clip = "off", xlim = c(-1.65, 1.65), ylim = c(-1.55, 1.65)) +
  expand_limits(x = c(-1.65, 1.65), y = c(-1.55, 1.65))
print(p)