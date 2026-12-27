# @figsize 7.6 7.2

suppressPackageStartupMessages({library(tidyverse); library(gghalves); library(ggpp); library(cowplot); library(ggpubr); library(grid)})

# Generate a 4-tree canopy PNG strip self-contained
tree_png <- file.path(tempdir(), "scip_trees_strip.png")
grDevices::png(tree_png, width = 1600, height = 360, bg = "white", res = 150)
par(mfrow = c(1, 4), mar = c(0.4, 0.4, 0.4, 0.4), xaxs = "i", yaxs = "i")
set.seed(107)
for (ti in 1:4) {
  plot(c(0, 10), c(0, 10), type = "n", axes = FALSE, xlab = "", ylab = "", asp = 1)
  # Sky-ish light background rectangle
  rect(0, 0, 10, 10, col = "#E8F1F5", border = NA)
  # Dark trunk
  rect(4.6, 0, 5.4, 4.2, col = "#4A3B2C", border = NA)
  # Crown blobs of varying greens
  n_blobs <- 180
  for (b in 1:n_blobs) {
    ang <- runif(1, 0, 2*pi)
    rad <- sqrt(runif(1)) * (3.2 + 0.7*sin(ti*2))
    bx <- 5 + cos(ang)*rad*1.05
    by <- 6.2 + sin(ang)*rad*0.88
    if (by < 1.2) next
    cols_g <- c("#1E3F24", "#2E5D34", "#3F7443", "#4F8A4D", "#244A2B", "#66A05A", "#17331C")
    cc <- sample(cols_g, 1, prob = c(0.25, 0.25, 0.18, 0.12, 0.1, 0.05, 0.05))
    points(bx, by, pch = 19, col = cc, cex = runif(1, 1.4, 3.8))
  }
  # Subtle frame like photo thumbnails
  rect(0, 0, 10, 10, col = NA, border = "#555555", lwd = 1.5)
}
dev.off()

df <- data.frame(
  mean_sos = c(rnorm(90, 122, 8), rnorm(90, 109, 7)),
  site = rep(c("Rural", "Urban"), each = 90),
  SP = factor(sample(rep(c("Ginkgo", "Acer", "Fraxinus", "Platanus"), 45), 180),
              levels = c("Ginkgo", "Acer", "Fraxinus", "Platanus"))
)

plot_main <- ggplot() +
  annotate(geom = "rect", xmin = 0.6, xmax = 1.05, ymin = 90, ymax = 150, fill = "#709AE1FF", alpha = 0.7) +
  annotate(geom = "rect", xmin = 1.05, xmax = 1.25, ymin = 90, ymax = 150, fill = "#709AE1FF", alpha = 0.4) +
  annotate(geom = "rect", xmin = 1.95, xmax = 2.4, ymin = 90, ymax = 150, fill = "#FF410DFF", alpha = 0.3) +
  annotate(geom = "rect", xmin = 1.75, xmax = 1.95, ymin = 90, ymax = 150, fill = "#FF410DFF", alpha = 0.5) +
  # Rural boxplots (left nudged right)
  geom_boxplot(data = df %>% filter(site == "Rural"),
               aes(site, mean_sos, fill = SP, color = SP), width = 0.12, staplewidth = 1,
               outliers = FALSE, alpha = 0.5, position = ggpp::position_dodgenudge(0.2, x = 0.18), show.legend = FALSE) +
  geom_half_violin(data = df %>% filter(site == "Rural"),
                   aes(site, mean_sos), fill = "#709AE1FF", color = "#709AE1FF",
                   adjust = 0.5, width = 0.55, side = "l", position = position_nudge(x = -0.12), show.legend = FALSE) +
  geom_point(data = df %>% filter(site == "Rural"), aes(site, mean_sos), color = "#709AE1FF", size = 2.0, alpha = 0.55, stroke = 0, position = ggpp::position_jitternudge(width = 0.035, height = 0, x = -0.08)) +
  stat_summary(data = df %>% filter(site == "Rural"), aes(site, mean_sos),
               fun = "mean", geom = "point", size = 3.2, position = position_nudge(x = -0.12), color = "black") +
  stat_summary(data = df %>% filter(site == "Rural"), aes(site, mean_sos),
               fun.data = mean_sd, geom = "errorbar", width = 0.05, color = "black", position = position_nudge(x = -0.12)) +
  # Urban group
  geom_boxplot(data = df %>% filter(site != "Rural"),
               aes(site, mean_sos, fill = SP, color = SP), width = 0.12, staplewidth = 1,
               outliers = FALSE, alpha = 0.5, position = ggpp::position_dodgenudge(0.2, x = -0.18), show.legend = FALSE) +
  geom_half_violin(data = df %>% filter(site != "Rural"),
                   aes(site, mean_sos), fill = "#FF410DFF", color = "#FF410DFF",
                   adjust = 0.5, width = 0.55, side = "r", alpha = 0.65, position = position_nudge(x = 0.12), show.legend = FALSE) +
  geom_point(data = df %>% filter(site != "Rural"), aes(site, mean_sos), color = "#FF410DFF", size = 2.0, alpha = 0.55, stroke = 0, position = ggpp::position_jitternudge(width = 0.035, height = 0, x = 0.08)) +
  stat_summary(data = df %>% filter(site != "Rural"), aes(site, mean_sos),
               fun = "mean", geom = "point", size = 3.2, position = position_nudge(x = 0.12), color = "black") +
  stat_summary(data = df %>% filter(site != "Rural"), aes(site, mean_sos),
               fun.data = mean_sd, geom = "errorbar", width = 0.05, color = "black", position = position_nudge(x = 0.12)) +
  coord_cartesian(clip = "off") +
  geom_hline(yintercept = 151, linetype = 2, color = "black", linewidth = 0.6) +
  scale_y_continuous(limits = c(90, 175), breaks = seq(90, 150, 10), expand = expansion(mult = c(0.01, 0.01))) +
  labs(x = NULL, y = "Leaf-out date (d)") +
  scale_fill_manual(values = c("#E64B35", "#4DBBD5", "#00A087", "#3C5488")) +
  scale_color_manual(values = c("#E64B35", "#4DBBD5", "#00A087", "#3C5488")) +
  guides(fill = "none") +
  theme_test() +
  theme(legend.position = "none",
        axis.text = element_text(color = "black", size = 11),
        axis.title.y = element_text(color = "black", size = 12, face = "bold"),
        plot.background = element_rect(fill = "white", color = NA))

# Legend strip above dashed line for tree species dots (draw directly in top panel area using ggplot annotation or manual points in data coords)
# Draw 4 colored dots + labels just above y=151 (between 152 and 155) and place tree images at npc top (y=0.84..0.97)
plot_with_leg <- plot_main +
  annotate("point", x = c(1.06, 1.42, 1.78, 2.14), y = 154.5, color = c("#E64B35", "#4DBBD5", "#00A087", "#3C5488"), size = 2.5) +
  annotate("text", x = c(1.12, 1.48, 1.84, 2.20), y = 154.5, label = c("Ginkgo", "Acer", "Fraxinus", "Platanus"),
           hjust = 0, size = 3.2, fontface = "bold", color = "black") +
  scale_x_discrete(expand = expansion(add = c(0.3, 0.3)))

img <- magick::image_read(tree_png)
plot2 <- ggdraw(plot_with_leg) +
  draw_image(img, x = 0.16, y = 0.80, width = 0.72, height = 0.17, scale = 1.0)
# Use patchwork-friendly wrapper so runtime captures vector object cleanly: wrap_elements(ggdraw) is grob-capable via patchwork::wrap_elements(full = grid::gTree)
# Instead convert cowplot ggdraw to ggplot via cowplot::as_ggplot (available in cowplot) or keep ggdraw object (inherits 'gg', 'ggplot'!)
print(plot2)
