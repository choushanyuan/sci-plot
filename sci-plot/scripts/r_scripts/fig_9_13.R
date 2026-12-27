# @figsize 8.6 7.4
suppressPackageStartupMessages({library(tidyverse); library(ggrepel); library(ggtext)})
set.seed(123)
names_levels <- c("female_down", "female_down_male_down", "female_down_male_up", "female_up",
                  "female_up_male_down", "female_up_male_up", "male_down", "male_up")
# Simulate clusters matching the 8 colored lobes of Fig 9.13
mk_cl <- function(n, mx, my, sx, sy, nm) {
  data.frame(female_Log2 = rnorm(n, mx, sx), male_Log2 = rnorm(n, my, sy), Names = nm)
}
d1 <- mk_cl(260, -0.95, 0.25, 0.22, 0.42, "female_down")
d2 <- mk_cl(130, -0.2, -0.45, 0.18, 0.20, "female_down_male_down")
d3 <- mk_cl(80, -1.8, -1.7, 0.25, 0.35, "female_down_male_up")
d4 <- mk_cl(110, 0.05, 0.85, 0.12, 0.06, "female_up") # will adjust below
d4 <- data.frame(female_Log2 = runif(200, -0.65, 1.55), male_Log2 = rnorm(200, 0.82, 0.08), Names = "female_up")
d5 <- mk_cl(220, 0.65, 0.10, 0.20, 0.30, "female_up_male_down")
d6 <- mapply(function(x, y) NULL, 1, 1) # placeholder removed below
d6 <- {
  x <- c(runif(220, 1.1, 3.3), runif(60, 2.4, 4.2))
  y <- c(x[1:220] * 0.85 + rnorm(220, 0.25, 0.22), x[221:280] * 0.85 + rnorm(60, 0.25, 0.25))
  data.frame(female_Log2 = x, male_Log2 = y, Names = "female_up_male_up")
}
d7 <- mk_cl(260, -2.3, -0.1, 0.35, 0.45, "male_down")
d8 <- mk_cl(200, 1.9, 1.8, 0.35, 0.35, "male_up")
df <- bind_rows(d1, d2, d3, d4, d5, d6, d7, d8)
# Assign explicit gene labels at specific coordinates matching book
lab_points <- data.frame(
  `Gene ID` = c("Serpina3n", "C4b", "Gpnmb", "Lyz2", "Spp1", "A2m", "Cd52", "Lgals3", "Gpx3", "H2-D1", "Apoe",
                "Mpeg1", "Vim", "S100a4", "Cd74", "Cd68", "C1qb", "Cyba", "Etnppl", "Car8", "Avp", "Tmem176b",
                "Oxt", "Hcn", "Gpihbp1", "Ighm", "Mia"),
  female_Log2 = c(5.2, 3.6, 4.4, 3.8, 1.6, 2.1, 2.6, 3.1, 1.1, 1.3, 1.9, 2.2, 2.5, 3.2, 3.0, 2.8, 2.4, 2.3,
                  -0.25, -1.7, -2.5, -2.0, -3.1, -2.7, -1.1, 2.8, -0.8),
  male_Log2 = c(5.3, 4.5, 4.2, 3.8, 2.9, 2.8, 2.7, 2.6, 2.4, 2.3, 2.2, 2.1, 2.0, 2.1, 2.4, 1.7, 1.6, 1.45,
                0.75, 2.0, 0.75, -1.65, -2.35, -1.6, -2.1, 0.35, -0.5),
  Names = "female_up_male_up", check.names = FALSE
)
df_all <- bind_rows(df, as_tibble(lab_points))
# Only label selected top genes (avoid 600 labels)
lab_sel <- lab_points %>% as_tibble()
# Background soft radial gradient raster
gx <- expand.grid(x = seq(-3.5, 6, length.out = 120), y = seq(-3.2, 5.8, length.out = 120))
cx <- (gx$x - 1.2) / 5.2; cy <- (gx$y - 1.2) / 5.0
r2 <- cx^2 + cy^2
col_mat <- matrix(rgb(1 - pmin(0.16, r2 * 0.14), 1 - pmin(0.16, r2 * 0.14), 1 - pmin(0.16, r2 * 0.14)), nrow = 120)
xs <- seq(-3.5, 6, length.out = 100); ys <- seq(-3.2, 5.8, length.out = 100)
bg_df <- expand.grid(x = xs, y = ys)
vals <- outer(xs, ys, function(x, y) exp(-(((x - 1.1) / 3.4)^2 + ((y - 1.1) / 3.2)^2)))
bg_df$col <- rgb(1 - 0.13 * (1 - vals), 1 - 0.13 * (1 - vals), 1 - 0.13 * (1 - vals))

p <- df_all %>% ggplot(aes(female_Log2, male_Log2, fill = Names, color = Names)) +
  annotate("rect", xmin = -3.6, xmax = 6.2, ymin = -3.3, ymax = 6.0, fill = "grey90") +
  geom_tile(data = bg_df, aes(x = x, y = y, fill = I(col)), width = 0.098, height = 0.093, inherit.aes = FALSE) +
  geom_point(size = 2.4, stroke = 0, alpha = 0.85) +
  scale_color_manual(values = c("female_down"="#1F3B2C", "female_down_male_down"="#222222", "female_down_male_up"="#447fdd", "female_up"="#f98400", "female_up_male_down"="#6C3483", "female_up_male_up"="#C0392B", "male_down"="#34495E", "male_up"="#2C3E50")) +
  scale_fill_manual(values = c("female_down"="#1F3B2C", "female_down_male_down"="#222222", "female_down_male_up"="#447fdd", "female_up"="#f98400", "female_up_male_down"="#6C3483", "female_up_male_up"="#C0392B", "male_down"="#34495E", "male_up"="#2C3E50")) +
  geom_vline(xintercept = c(-0.585, 0.585), linetype = 2, linewidth = 0.6) +
  geom_hline(yintercept = c(-0.585, 0.585), linetype = 2, linewidth = 0.6) +
  geom_abline(slope = 1, intercept = 0, linetype = 2, linewidth = 0.6, color = "black") +
  geom_text_repel(data = lab_sel, aes(female_Log2, male_Log2, label = `Gene ID`, color = Names),
                  seed = 42, max.overlaps = 30, box.padding = 0.15, show.legend = FALSE, size = 3.4, inherit.aes = FALSE) +
  labs(x = "female log<sub>2</sub>FC", y = "male log<sub>2</sub>FC", title = "n-5 per age per sex") +
  guides(color = guide_legend(position = "inside")) +
  annotate(geom = "text", x = I(0.15), y = I(0.98), label = "fiber tracts mRNAs",
           color = "black", size.unit = "pt", size = 12, fontface = "bold") +
  theme_classic() +
  theme(panel.background = element_rect(fill = "grey90"),
        plot.title = element_text(color = "black", size = 12, hjust = 0.5, face = "bold"),
        axis.title = element_markdown(face = "bold", size = 12),
        axis.text = element_text(color = "black", size = 10), legend.background = element_blank(),
        legend.key = element_blank(), legend.key.spacing.y = unit(-2, "pt"), legend.text = element_text(size = 8),
        legend.title = element_blank(), legend.position.inside = c(0.8, 0.16))
print(p)
