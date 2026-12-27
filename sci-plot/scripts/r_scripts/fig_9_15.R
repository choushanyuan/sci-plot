# @figsize 8.0 6.2
suppressPackageStartupMessages({library(tidyverse); library(MetBrewer); library(ggimage); library(grid)})

# Self-contained icon PNGs drawn with base graphics into tempdir (replaces external png files)
make_icon <- function(name, path) {
  png(path, width = 120, height = 120, bg = "transparent", type = "cairo")
  par(mar = c(0, 0, 0, 0), xpd = NA)
  plot(c(-1, 1), c(-1, 1), type = "n", axes = FALSE, xlab = "", ylab = "", asp = 1)
  leaf <- function(cx, cy, w, h, a, col) {
    th <- seq(0, 2 * pi, length.out = 60)
    x <- cx + w * cos(th) * cos(a) - h * sin(th) * sin(a)
    y <- cy + w * cos(th) * sin(a) + h * sin(th) * cos(a)
    polygon(x, y, col = col, border = NA)
  }
  if (name == "carrots") {
    polygon(c(-0.45, 0.45, 0.05), c(0.35, 0.25, -0.85), col = "#E66A17", border = "#B34700")
    leaf(-0.1, 0.55, 0.10, 0.32, -0.3, "#3C8C3C"); leaf(0.1, 0.55, 0.10, 0.32, 0.3, "#4CA64C"); leaf(0, 0.55, 0.1, 0.35, 0, "#2E7031")
  } else if (name == "lettuce") {
    symbols(0, -0.05, circles = 0.7, inches = FALSE, add = TRUE, fg = NA, bg = "#4E8B45")
    leaf(-0.3, 0.2, 0.25, 0.5, -0.6, "#7CB56B"); leaf(0.3, 0.2, 0.25, 0.5, 0.6, "#7CB56B"); leaf(0, -0.1, 0.3, 0.55, 0, "#9AD189")
  } else if (name == "onions") {
    symbols(0, -0.1, circles = 0.62, inches = FALSE, add = TRUE, fg = "#B46A28", bg = "#E39B4D")
    leaf(0, 0.6, 0.12, 0.35, 0, "#7A9A3A"); lines(c(0, 0.05), c(-0.5, 0.3), col = "#F8D59B", lwd = 3)
  } else if (name == "spinach") {
    leaf(0, 0, 0.42, 0.82, -0.25, "#2F6B3A"); leaf(-0.2, -0.1, 0.32, 0.65, -0.7, "#488F4D")
    segments(0.05, -0.85, 0, 0.4, col = "#B8D9A6", lwd = 4)
  } else if (name == "beets") {
    leaf(-0.2, 0.5, 0.2, 0.5, -0.4, "#4D8B3C"); leaf(0.2, 0.5, 0.2, 0.5, 0.4, "#4D8B3C")
    symbols(0, -0.2, circles = 0.58, inches = FALSE, add = TRUE, fg = "#6E1D2E", bg = "#A62646")
    segments(0, -0.7, 0, -0.95, col = "#6E1D2E", lwd = 4)
  } else if (name == "corn") {
    leaf(-0.25, -0.1, 0.22, 0.75, -0.35, "#4E8D3E"); leaf(0.25, -0.1, 0.22, 0.75, 0.35, "#4E8D3E")
    symbols(0.05, 0.05, circles = 0.42, inches = FALSE, add = TRUE, fg = "#C79214", bg = "#F2C230")
  } else if (name == "dill") {
    segments(0, -0.9, 0, 0.75, col = "#3E7C35", lwd = 5)
    for (yy in seq(-0.6, 0.6, by = 0.25)) {
      segments(0, yy, -0.55, yy + 0.25, col = "#58A64B", lwd = 3)
      segments(0, yy, 0.55, yy + 0.25, col = "#58A64B", lwd = 3)
    }
  } else { # kale
    leaf(0, -0.05, 0.55, 0.78, 0.15, "#2D5A2E"); leaf(-0.2, 0.1, 0.38, 0.6, -0.5, "#3E7A3E")
    segments(0, -0.9, 0.05, 0.45, col = "#A9C99B", lwd = 4)
  }
  dev.off()
}
df <- data.frame(
  vegetable = c("beets", "carrots", "corn", "dill", "kale", "lettuce", "onions", "spinach"),
  value = c(145, 480, 133, 110, 106, 425, 206, 150)
)
icon_dir <- file.path(tempdir(), "veg_icons"); dir.create(icon_dir, showWarnings = FALSE)
for (v in df$vegetable) make_icon(v, file.path(icon_dir, paste0(v, ".png")))
df$image <- file.path(icon_dir, paste0(df$vegetable, ".png"))

p <- df %>%
  ggplot(aes(x = value, y = reorder(vegetable, value), fill = vegetable)) +
  geom_bar(stat = "identity", width = 0.85) +
  geom_image(aes(image = image, x = -20), size = 0.11, asp = 1) +
  geom_text(aes(label = value, x = value + 8), color = "black", size = 4, angle = -90, vjust = 0, hjust = 0.5) +
  scale_fill_manual(values = met.brewer("VanGogh2")) +
  scale_x_continuous(limits = c(-85, 560)) +
  theme_void() +
  theme(legend.position = "none", plot.margin = unit(c(0.5, 0.5, 0.5, 0.5), "cm"))
print(p)
