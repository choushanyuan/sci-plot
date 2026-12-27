# @figsize 8.4 6.4

suppressPackageStartupMessages({library(ggplot2); library(plotbiomes); library(ggprism)})
# Try plotbiomes base plot first; fallback to package data if S7 issue
suppressPackageStartupMessages(library(ggnewscale))
set.seed(9)
n <- 320
clu <- sample(1:6, n, replace = TRUE, prob = c(0.22, 0.24, 0.18, 0.16, 0.12, 0.08))
mu_mat <- c(8, 18, 24, 2, -8, 15)
mu_map <- c(120, 140, 220, 60, 35, 280)
s_mat <- c(6, 5, 4, 5, 7, 6)
s_map <- c(40, 45, 55, 25, 18, 60)
MAT <- pmin(30, pmax(-12, rnorm(n, mu_mat[clu], s_mat[clu])))
MAP <- pmin(440, pmax(5, rnorm(n, mu_map[clu], s_map[clu])))
SOC <- pmin(200, pmax(10, 180 - 4.2 * (MAP / 5) + runif(n, -45, 45) + rnorm(n, 40, 20)))
df_soil <- data.frame(MAT = MAT, MAP = MAP, SOC = SOC)

wb <- plotbiomes::Whittaker_biomes
biome_fill_cols <- c(
  "Tropical & Subtropical Moist Broadleaf Forests" = "#1E6B4E",
  "Tropical & Subtropical Dry Broadleaf Forests" = "#4E9B47",
  "Tropical & Subtropical Coniferous Forests" = "#2F7F46",
  "Temperate Broadleaf & Mixed Forests" = "#6DAE49",
  "Temperate Coniferous Forests" = "#3E9B75",
  "Boreal Forests / Taiga" = "#527A91",
  "Tropical & Subtropical Grasslands, Savannas & Shrublands" = "#B6D66B",
  "Temperate Grasslands, Savannas & Shrublands" = "#9CCB5A",
  "Flooded Grasslands & Savannas" = "#5CB6C9",
  "Montane Grasslands & Shrublands" = "#A4C98B",
  "Tundra" = "#C6D6DF",
  "Mediterranean Forests, Woodlands & Scrub" = "#E4C97B",
  "Deserts & Xeric Shrublands" = "#F0DFA8",
  "Mangroves" = "#2C9E8A"
)
# Use built-in fill colors stored in Whittaker_biomes if column exists
biome_levels <- as.character(unique(wb$biome))
pal_base <- c("#6DAE49", "#3E9B75", "#527A91", "#B6D66B", "#9CCB5A", "#5CB6C9", "#A4C98B", "#C6D6DF",
              "#E4C97B", "#F0DFA8", "#2C9E8A", "#1E6B4E", "#4E9B47", "#2F7F46")
biome_pal <- setNames(pal_base[seq_along(biome_levels)], biome_levels)
wb$biome_f <- factor(wb$biome, levels = biome_levels)
p_final <- ggplot() +
  geom_polygon(data = wb, aes(x = temp_c, y = precp_cm, group = biome_f, fill = biome_f), color = "white", linewidth = 0.35) +
  scale_fill_manual(values = biome_pal, breaks = biome_levels, labels = biome_levels, guide = guide_legend(order = 2, title = "Whittaker biomes", ncol = 1, keywidth = unit(0.4, "cm"), keyheight = unit(0.4, "cm"))) +
  ggnewscale::new_scale_color() +
  geom_point(data = df_soil, aes(x = MAT, y = MAP, color = SOC), shape = 20, size = 2.5, stroke = 0, alpha = 0.95) +
  scale_color_gradient(low = "#2166AC", high = "#D6604D", name = "SOC\n(g kg-1)", guide = guide_colorbar(order = 1, barheight = unit(2.8, "cm"), barwidth = unit(0.45, "cm"))) +
  scale_x_continuous(breaks = seq(-20, 30, by = 10), limits = c(-15, 30), expand = c(0.01, 0.01)) +
  scale_y_continuous(breaks = seq(0, 450, by = 100), limits = c(0, 450), expand = c(0.01, 0.01)) +
  labs(x = "Mean annual temperature (°C)", y = "Annual precipitation (cm)") +
  theme_bw(base_size = 11) +
  theme(axis.text = element_text(color = "black"), legend.position = "right",
        plot.background = element_rect(fill = "white", color = NA))
print(p_final)
