# @figsize 9.2 7.4
suppressPackageStartupMessages({library(tidyverse); library(patchwork)})
heights <- c(3433, 1176, 594, 535, 449, 426, 357, 288, 272, 230, 225, 208, 187, 175, 175)
# Book-like intersection membership for Leaf (y=4), Stem (y=3), Rhizome (y=2), Root (y=1):
# Column 1 is all 4 shared; column 2 bottom two (Root+Rhizome) etc.
pat_list <- list(
  c(1,1,1,1), c(0,0,1,1), c(1,1,0,0), c(1,0,0,0), c(0,1,0,0), c(0,1,1,0),
  c(1,0,0,1), c(0,0,1,0), c(1,0,1,0), c(0,1,0,1), c(0,0,1,1), c(1,1,1,0),
  c(1,1,0,1), c(1,0,1,1), c(0,1,1,1)
)
bar_df <- data.frame(x = 1:15, h = heights,
                     col_f = factor(c("first", rep("rest", 14)), levels = c("first", "rest")))
dot_df <- expand.grid(x = 1:15, y = 1:4)
dot_df$on <- mapply(function(x, y) pat_list[[x]][5 - y], dot_df$x, dot_df$y)
seg_df <- bind_rows(lapply(1:15, function(x) {
  ys <- which(pat_list[[x]] == 1)
  y_lo <- 5 - max(ys); y_hi <- 5 - min(ys)
  data.frame(x = x, y1 = y_lo, y2 = y_hi)
}))
set_df <- data.frame(y = 4:1, sz = c(6250, 5850, 5550, 5200))

p_top <- ggplot(bar_df, aes(x = x, y = h)) +
  geom_col(aes(fill = col_f), width = 0.68, show.legend = FALSE) +
  scale_fill_manual(values = c("first" = "#1A1A1A", "rest" = "#1E3A68")) +
  geom_text(aes(label = h), vjust = -0.4, size = 2.8, fontface = "bold", color = "black") +
  scale_x_continuous(limits = c(0.3, 15.7), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 3850), breaks = c(0, 1000, 2000, 3000), expand = c(0, 0)) +
  labs(x = NULL, y = "ASE gene set number") +
  theme_classic(base_size = 11) +
  theme(axis.text.x = element_blank(), axis.ticks.x = element_blank(),
        axis.text.y = element_text(color = "black", size = 9, face = "bold"),
        axis.title.y = element_text(color = "black", face = "bold", size = 11, margin = margin(r = 8)),
        axis.line = element_line(color = "black", linewidth = 0.7),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.3, 0.3, 0.0, 0.2, "cm"))

p_mat <- ggplot() +
  geom_tile(data = expand.grid(x = 1:15, y = 1:4), aes(x = x, y = y), fill = "white", color = "white") +
  geom_point(data = dot_df, aes(x = x, y = y), color = "#E6E6E6", size = 2.6) +
  geom_segment(data = seg_df, aes(x = x, xend = x, y = y1, yend = y2), color = "black", linewidth = 0.85) +
  geom_point(data = dot_df %>% filter(on == 1), aes(x = x, y = y), color = "#141414", size = 2.8) +
  scale_x_continuous(limits = c(0.3, 15.7), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0.4, 4.6), breaks = 4:1, labels = c("Leaf", "Stem", "Rhizome", "Root"), position = "left", expand = c(0, 0)) +
  theme_classic(base_size = 11) +
  theme(axis.line.y = element_blank(), axis.line.x = element_blank(), axis.ticks = element_blank(),
        axis.text.x = element_blank(),
        axis.text.y = element_text(color = "black", size = 10, face = "bold", hjust = 1, margin = margin(r = 4)),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.0, 0.3, 0.2, 0.0, "cm"))

p_set <- ggplot(set_df, aes(x = sz, y = y)) +
  geom_col(orientation = "y", fill = "#C8444E", width = 0.56, show.legend = FALSE) +
  scale_x_reverse(limits = c(7000, 0), breaks = c(6000, 4000, 2000, 0), position = "bottom", expand = c(0, 0)) +
  scale_y_continuous(limits = c(0.4, 4.6), expand = c(0, 0)) +
  labs(x = "Set Size", y = NULL) +
  theme_classic(base_size = 11) +
  theme(axis.line.y = element_blank(), axis.ticks.y = element_blank(), axis.text.y = element_blank(),
        axis.text.x = element_text(color = "black", size = 8, face = "bold"),
        axis.title.x = element_text(color = "black", size = 10, face = "bold"),
        axis.line.x = element_line(color = "black", linewidth = 0.7),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.0, 0.25, 0.2, 0.2, "cm"))

bottom_row <- (p_set | p_mat) + plot_layout(widths = c(1.0, 2.35))
out <- (p_top / bottom_row) + plot_layout(heights = c(2.4, 1.35)) +
  plot_annotation(theme = theme(plot.background = element_rect(fill = "white", color = NA)))
print(out)
