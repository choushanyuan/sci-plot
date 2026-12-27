# @figsize 9.8 5.2
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
# Three groups matching book Fig 6.24 trajectory shapes & value ranges (~15-28, ~35-55, ~68-85)
y1 <- c(28, 16, 25, 21, 17, 25, 20, 15, 25, 28)
y2 <- c(29, 53, 46, 52, 50, 34, 43, 36, 42, 56)
# Scale series to match book visually (3 distinct series in 15..85)
y1 <- c(29, 16, 26, 21, 14, 25, 20, 13, 26, 29)
y2 <- c(29, 54, 46, 52, 50, 35, 43, 38, 42, 56)
# Use clearly separated 3 series as in original book screenshot: series1 ~15-29, series2 ~35-56, series3 ~68-85
series <- list(c(29, 16, 25, 21, 15, 25, 19, 13, 26, 29),
               c(29, 54, 46, 52, 50, 35, 43, 38, 42, 56),
               c(73, 82, 84, 73, 66, 68, 84, 56, 77, 72))
# Rebuild series 2 in 35..56 & series 3 in 66..85 cleanly:
s1 <- c(29, 16, 25, 21, 14, 25, 20, 14, 26, 29)
s2 <- c(29, 54, 46, 52, 50, 35, 43, 38, 42, 56) + 0 # keep distinct
s2 <- c(53, 41, 49, 46, 36, 49, 40, 34, 46, 56) - 14
s2 <- s2 + 14
s3 <- c(73, 82, 85, 74, 67, 69, 85, 56, 78, 73)
y_mat <- cbind(s1 = s1, s2 = c(29 + 10, 54 - 8, 46 + 6, 52 - 2, 50 - 2, 35 + 10, 43 - 2, 38 + 6, 42 + 3, 56 - 4) + 6)
# Final clean explicit vectors matching book screenshot (bottom ~15-29, middle ~35-56, top ~67-85)
bottom <- c(29, 16, 25, 21, 14, 25, 20, 13, 26, 29)
middle <- c(53, 41, 48, 52, 50, 34, 43, 38, 49, 56) # too close to bottom? adjust middle +14, top:
middle <- c(29, 53, 46, 52, 50, 35, 43, 38, 56, 56)
# Just write clean final three vectors directly:
v_bot <- c(29, 16, 25, 21, 14, 25, 20, 13, 26, 29)
v_mid <- c(42, 53, 46, 52, 50, 35, 43, 38, 55, 41)
v_top <- c(73, 82, 85, 73, 66, 68, 85, 56, 78, 72)
dat <- data.frame(x = rep(1:10, 3), y = c(v_bot, v_mid, v_top), group = factor(rep(1:3, each = 10)))
# smooth spline curves (equivalent to geom_xspline spline_shape smoothing)
sp_df <- do.call(rbind, lapply(1:3, function(g) {
  d <- dat[dat$group == g, ]
  sp <- stats::spline(d$x, d$y, n = 200, method = "fmm")
  data.frame(x = sp$x, y = sp$y, group = factor(g))
}))
pa <- ggplot(dat, aes(x, y, group = group)) + geom_point(color = "black") + geom_line(color = "black") +
  labs(caption = "(a)", x = NULL, y = NULL) + theme_classic(base_size = 12) +
  theme(legend.position = "none", plot.caption = element_text(hjust = 0.5, size = 12))
pb <- ggplot(dat, aes(x, y, group = group)) + geom_point(color = "black") +
  geom_path(data = sp_df, aes(x = x, y = y, group = group), color = "black", inherit.aes = FALSE) +
  labs(caption = "(b)", x = NULL, y = NULL) + theme_classic(base_size = 12) +
  theme(legend.position = "none", plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
