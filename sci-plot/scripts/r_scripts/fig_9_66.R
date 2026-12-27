# @figsize 8.6 8.2

suppressPackageStartupMessages({library(tidyverse); library(geomtextpath); library(ggnewscale); library(grid); library(magick); library(cowplot)})

# Generate self-contained bamboo icon PNG (transparent background, black stalk & leaves)
bamboo_png <- file.path(tempdir(), "scip_bamboo.png")
grDevices::png(bamboo_png, width = 600, height = 600, bg = "transparent", res = 150)
par(mar = c(0,0,0,0))
plot(c(0, 1), c(0, 1), type = "n", axes = FALSE, xlab = "", ylab = "", asp = 1)
# Main bamboo stalk (thick black segmented)
rect(0.47, 0.08, 0.53, 0.90, col = "black", border = NA)
# Joint nodes
for (yy in c(0.27, 0.46, 0.65, 0.82)) rect(0.455, yy-0.012, 0.545, yy+0.012, col = "black", border = NA)
# Side branch
lines(c(0.49, 0.31), c(0.28, 0.43), col = "black", lwd = 5)
# Bamboo leaves (polygons)
draw_leaf <- function(x0, y0, x1, y1, w) {
  ang <- atan2(y1 - y0, x1 - x0)
  nx <- -sin(ang)*w; ny <- cos(ang)*w
  mx <- (x0+x1)/2 + nx; my <- (y0+y1)/2 + ny
  mx2 <- (x0+x1)/2 - nx; my2 <- (y0+y1)/2 - ny
  polygon(c(x0, mx, x1, mx2), c(y0, my, y1, my2), col = "black", border = NA)
}
draw_leaf(0.50, 0.46, 0.28, 0.58, 0.032)
draw_leaf(0.50, 0.46, 0.73, 0.60, 0.034)
draw_leaf(0.50, 0.65, 0.68, 0.76, 0.030)
draw_leaf(0.50, 0.65, 0.34, 0.74, 0.026)
draw_leaf(0.31, 0.43, 0.20, 0.52, 0.026)
draw_leaf(0.31, 0.43, 0.22, 0.34, 0.024)
dev.off()

# Data from book: inner 3 groups, outer 6 subgroups
inner_df <- data.frame(
  group = c("Core", "Softcore", "Dispensable"),
  total = c(5353, 2074, 2497),
  col_in = c("#D4202C", "#3B68AD", "#009B83"),
  stringsAsFactors = FALSE
)
# Inner xmin/xmax cumulative (order Core, Softcore, Dispensable -> right, bottom-left, top-left with coord_polar)
inner_df <- inner_df %>%
  mutate(xmin = lag(cumsum(total), default = 1),
         xmax = if_else(row_number() == 1, total, xmin + total)) %>%
  mutate(xmin = case_when(xmin != 1 ~ xmin + 25, TRUE ~ xmin),
         text = paste0(group, "<br>", total))

outer_raw <- data.frame(
  sub = c("Core_double", "Core_variable", "Softcore_double", "Softcore_variable", "Dispensable_double", "Dispensable_variable"),
  n = c(2372, 2981, 104, 1970, 1263, 1234),
  grp = c("Core", "Core", "Softcore", "Softcore", "Dispensable", "Dispensable"),
  col_out = c("#E64248", "#D92B32", "#6B96D6", "#5B86C8", "#19B3A0", "#37BFA8"),
  stringsAsFactors = FALSE
)
# Order outer to align angularly with inner Core (0..5353), Softcore (next 2074), Dispensable (next 2497):
outer_raw <- outer_raw[match(c("Core_double", "Core_variable", "Softcore_double", "Softcore_variable", "Dispensable_double", "Dispensable_variable"), outer_raw$sub), ]
outer_df <- outer_raw %>%
  mutate(xmin = lag(cumsum(n), default = 1),
         xmax = if_else(row_number() == 1, n, xmin + n)) %>%
  mutate(xmin = case_when(xmin != 1 ~ xmin + 22, TRUE ~ xmin),
         text = paste0(sub, "<br>", n))

# Helper to create arc paths for geom_textpath curved labels
arc_path_df <- function(d_sub, r_y, pad_frac = 0.07, npts = 40) {
  rows <- lapply(seq_len(nrow(d_sub)), function(i) {
    xa <- d_sub$xmin[i]; xb <- d_sub$xmax[i]; len <- xb - xa
    if (len <= 0) return(NULL)
    pad <- max(len * pad_frac, min(25, len*0.2))
    xs <- seq(xa + pad, xb - pad, length.out = npts)
    data.frame(x = xs, y = r_y, grp = i, label = rep(d_sub$text[i], npts), stringsAsFactors = FALSE)
  })
  bind_rows(rows)
}
path_in <- arc_path_df(inner_df, 1.5, pad_frac = 0.06, npts = 45)
path_out <- arc_path_df(outer_df %>% filter(n >= 200), 2.52, pad_frac = 0.05, npts = 45)
# Keep outer text orientation readable (flip if on left half where x maps to left side -> adjust angle via hjust)
plot_obj <- ggplot() +
  geom_rect(data = inner_df, aes(xmin = xmin, xmax = xmax, ymin = 1, ymax = 2), fill = inner_df$col_in, color = "white", linewidth = 0.5) +
  geom_rect(data = outer_df, aes(xmin = xmin, xmax = xmax, ymin = 2.02, ymax = 3.02), fill = outer_df$col_out, color = "white", linewidth = 0.5) +
  geom_textpath(data = path_in, aes(x = x, y = y, group = grp, label = label), size = 3.4, color = "black", lineheight = 0.85, rich = TRUE, fontface = "bold") +
  geom_textpath(data = path_out, aes(x = x, y = y, group = grp, label = label), size = 3.0, color = "black", lineheight = 0.85, rich = TRUE) +
  scale_y_continuous(limits = c(-0.5, 3.02), expand = c(0, 0)) +
  coord_polar(theta = "x", start = 0, direction = 1) +
  theme_void() +
  theme(plot.background = element_rect(fill = "white", color = NA))

# Overlay bamboo icon in center with cowplot
img <- magick::image_read(bamboo_png)
p_final <- ggdraw(plot_obj) + draw_image(img, x = 0.5 - 0.125, y = 0.5 - 0.125, width = 0.25, height = 0.25, scale = 1.0)
print(p_final)
