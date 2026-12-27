# @figsize 6.2 5.4
suppressPackageStartupMessages({library(ggplot2); library(ggforce)})
df <- data.frame(type = c("A", "B", "C", "D"), value = c(25, 5, 15, 25))
# Compute cumulative angles: ggplot pie starts at 12 o'clock going clockwise
tot <- sum(df$value)
df$frac <- df$value / tot
df$end <- cumsum(df$frac) * 2 * pi
df$start <- c(0, head(df$end, -1))
# Convert standard position where 0 rad = 12 o'clock clockwise to ggforce angle (0 = 3 o'clock ccw):
df$start_gf <- pi/2 - df$end
df$end_gf <- pi/2 - df$start
# Explode group A by offset (dx, dy) along mid-angle of A
mid_A <- pi/2 - (df$start[1] + df$end[1]) / 2
dx <- 0.16 * cos(mid_A); dy <- 0.16 * sin(mid_A)
df$x0 <- ifelse(df$type == "A", dx, 0)
df$y0 <- ifelse(df$type == "A", dy, 0)
df$pct <- paste0(round(df$value / tot * 100, 0), " %")
mid_ang <- (df$start_gf + df$end_gf) / 2
df$lx <- df$x0 + 0.62 * cos(mid_ang); df$ly <- df$y0 + 0.62 * sin(mid_ang)
p <- ggplot(df) +
  geom_arc_bar(aes(x0 = x0, y0 = y0, r0 = 0, r = 1, start = start_gf, end = end_gf, fill = type), color = "white", linewidth = 0.6) +
  geom_text(aes(x = lx, y = ly, label = pct), size = 4.5, color = "black") +
  coord_fixed() + theme_void() +
  labs(fill = "type") + theme(legend.position = "right", legend.title = element_text(size = 11), plot.margin = margin(6, 6, 6, 6))
print(p)
