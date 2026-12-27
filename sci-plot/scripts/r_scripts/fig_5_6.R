# @figsize 10.0 5.0
suppressPackageStartupMessages({library(ggplot2); library(wesanderson); library(patchwork); library(grid)})
# Heatmap data: 16 levels X2 (P,O,M,I,K,J,L,N,G,E,D,C,A,B,H,F), 9 levels X1
set.seed(123)
lv_x <- c("P", "O", "M", "I", "K", "J", "L", "N", "G", "E", "D", "C", "A", "B", "H", "F")
lv_y <- c("b", "a", "d", "c", "f", "e", "h", "g", "i")
X1 <- factor(rep(lv_y, times = length(lv_x)), levels = lv_y)
X2 <- factor(rep(lv_x, each = length(lv_y)), levels = lv_x)
base_val <- outer(seq_along(lv_y), seq_along(lv_x), function(r, c) -6 + (c / 16) * 11 + sin(r) * 1.5)
value <- as.vector(base_val) + rnorm(16 * 9, 0, 1.2)
# left cool vertical band on first 3 cols like book
value[X2 %in% c("P", "O", "M")] <- value[X2 %in% c("P", "O", "M")] - 8
hm <- data.frame(X1 = X1, X2 = X2, value = value)
pa <- ggplot(hm, aes(x = X2, y = X1, fill = value)) + geom_tile() +
  scale_fill_gradientn(colours = wes_palette("Zissou1", 30, type = "continuous")) +
  scale_x_discrete(expand = c(0, 0)) + scale_y_discrete(expand = c(0, 0)) +
  labs(x = NULL, y = NULL) + theme_classic(base_size = 11) +
  theme(axis.line = element_blank(), axis.ticks = element_blank())
pb <- ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
  geom_point() +
  scale_color_manual(values = wes_palette("Zissou1", type = "discrete")) + theme_bw()
pa + pb + plot_layout(widths = c(1.25, 1))
