# @figsize 9.2 6.2
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr)})
set.seed(12)
n_samp <- 32
neg_arch <- round(runif(n_samp, 8, 34), 1)
pos_arch <- round(runif(n_samp, 0, 8), 1)
neg_bac   <- round(c(runif(16, 45, 68), runif(16, 18, 36)), 1)
pos_bac   <- round(c(runif(16, 3, 12), runif(16, 12, 32)), 1)
others <- round(pmax(5, 100 - neg_arch - pos_arch - neg_bac - pos_bac), 1)
mat <- cbind(neg_arch, pos_arch, pos_bac, neg_bac, others)
mat <- round(t(apply(mat, 1, function(r) r / sum(r) * 100)), 2)
colnames(mat) <- c("neg-arch", "pos-arch", "pos-bac", "neg-bac", "others")
pal <- c("neg-bac" = "#7294D4", "pos-bac" = "#DD8D29", "neg-arch" = "#81A88D", "pos-arch" = "#E6A0C4", "others" = "white")
# Stack order bottom-to-top: neg-arch, pos-arch, pos-bac, neg-bac, others (like ggplot levels rev)
stack_cats <- c("neg-arch", "pos-arch", "pos-bac", "neg-bac", "others")
cum_mat <- t(apply(mat[, stack_cats, drop = FALSE], 1, function(v) c(0, cumsum(v))))

w_bar <- 0.55
# Build smooth ribbon polygons between adjacent bars
ribbon_list <- list()
idx <- 0
for (i in 1:(n_samp - 1)) {
  xa <- i - w_bar / 2 + w_bar
  xb <- (i + 1) - w_bar / 2
  ts <- seq(0, 1, length.out = 25)
  # Smooth step (cosine ease)
  ease <- 0.5 - 0.5 * cos(pi * ts)
  xs <- xa + (xb - xa) * ts
  for (ci in seq_along(stack_cats)) {
    b0 <- cum_mat[i, ci]; t0 <- cum_mat[i, ci + 1]
    b1 <- cum_mat[i + 1, ci]; t1 <- cum_mat[i + 1, ci + 1]
    yt <- t0 + (t1 - t0) * ease
    yb <- b0 + (b1 - b0) * ease
    poly <- data.frame(x = c(xs, rev(xs)), y = c(yt, rev(yb)),
                       fill_grp = stack_cats[ci], gid = paste(i, ci, sep = "_"))
    idx <- idx + 1
    ribbon_list[[idx]] <- poly
  }
}
rib_df <- do.call(rbind, ribbon_list)
bar_rows <- list()
for (ci in seq_along(stack_cats)) {
  b <- cum_mat[, ci]; t <- cum_mat[, ci + 1]
  bar_rows[[ci]] <- data.frame(xmin = seq_len(n_samp) - w_bar/2, xmax = seq_len(n_samp) + w_bar/2,
                               ymin = b, ymax = t, fill_grp = stack_cats[ci])
}
bar_df <- do.call(rbind, bar_rows)

p <- ggplot() +
  geom_polygon(data = rib_df, aes(x = x, y = y, group = gid, fill = fill_grp), color = "grey45", linewidth = 0.12, alpha = 0.82) +
  geom_rect(data = bar_df, aes(xmin = xmin, xmax = xmax, ymin = ymin, ymax = ymax, fill = fill_grp), color = "black", linewidth = 0.25) +
  scale_fill_manual(values = pal, breaks = c("others", "neg-bac", "pos-bac", "pos-arch", "neg-arch")) +
  scale_x_continuous(limits = c(0.4, n_samp + 0.6), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 101), expand = c(0, 0), breaks = c(0, 25, 50, 75, 100)) +
  labs(x = NULL, y = "Relative Abundance(%)") +
  theme_test() +
  theme(legend.position = "top", legend.justification = "left", legend.title = element_blank(),
        legend.key = element_blank(), legend.text = element_text(color = "black", face = "bold", size = 10),
        axis.text.x = element_blank(), axis.ticks.x = element_blank(),
        axis.text.y = element_text(color = "black"), axis.title.y = element_text(color = "black", face = "bold")) +
  guides(fill = guide_legend(nrow = 1, byrow = TRUE, override.aes = list(color = "black")))
print(p)
