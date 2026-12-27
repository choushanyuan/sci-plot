# @figsize 8.6 7.6
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr); library(grid)})
suppressPackageStartupMessages({library(tidyverse); library(patchwork)})
set.seed(42)
n_per <- 25
# Clusters matching original book Fig 7.6: SCNC_A blue lower-left/center, SCNC_N dark upper-center, SCNC_Y orange right
mA <- matrix(rnorm(n_per * 2, 0, 1), nrow = n_per) %*% matrix(c(0.055, 0.01, 0.005, 0.035), 2, 2) + matrix(c(-0.04, -0.04), n_per, 2, byrow = TRUE)
mN <- matrix(rnorm(n_per * 2, 0, 1), nrow = n_per) %*% matrix(c(0.065, 0.0, 0.0, 0.045), 2, 2) + matrix(c(0.05, 0.07), n_per, 2, byrow = TRUE)
mY <- matrix(rnorm(n_per * 2, 0, 1), nrow = n_per) %*% matrix(c(0.045, 0.0, 0.0, 0.03), 2, 2) + matrix(c(0.16, -0.01), n_per, 2, byrow = TRUE)
pcoadata <- data.frame(PC1 = c(mA[, 1], mN[, 1], mY[, 1]), PC2 = c(mA[, 2], mN[, 2], mY[, 2]),
                       Subtype = factor(rep(c("SCNC_A", "SCNC_N", "SCNC_Y"), each = n_per), levels = c("SCNC_A", "SCNC_N", "SCNC_Y")))
pal4 <- c("SCNC_A" = "#A6CEE3", "SCNC_N" = "#6E5849", "SCNC_Y" = "#D55E00")
get_lbls <- function(vec) {
  m <- tapply(vec, pcoadata$Subtype, mean)
  o <- names(sort(m, decreasing = TRUE))
  labs <- c("a", "b", "c")[seq_along(o)]
  names(labs) <- o
  labs
}
l1 <- get_lbls(pcoadata$PC1)
l2 <- get_lbls(pcoadata$PC2)
dt1 <- pcoadata %>% group_by(Subtype) %>% summarise(mx = max(PC1), .groups = "drop")
dt1$lab <- l1[as.character(dt1$Subtype)]
dt2 <- pcoadata %>% group_by(Subtype) %>% summarise(mx = max(PC2), .groups = "drop")
dt2$lab <- l2[as.character(dt2$Subtype)]

plot <- ggplot(pcoadata, aes(PC1, PC2)) +
  geom_point(aes(colour = Subtype), size = 3.4) +
  scale_color_manual(values = pal4) +
  labs(x = "(PCo1: 28.14%)", y = "(PCo2: 17.69%)") +
  geom_vline(xintercept = 0, linetype = "dotted") +
  geom_hline(yintercept = 0, linetype = "dotted") +
  theme_bw() +
  theme(legend.title = element_blank(), legend.background = element_rect(colour = "black", fill = "white"),
        legend.position = c(0.02, 0.98), legend.justification = c(0, 1), legend.box.background = element_rect(colour = "black"))

p2 <- ggplot(pcoadata, aes(Subtype, PC1, fill = Subtype)) +
  geom_boxplot(outlier.shape = NA, width = 0.5, color = "black", staplewidth = 0.4) +
  geom_text(data = dt1, aes(label = lab, y = mx), angle = 0, color = "black", vjust = -0.5, size = 4) +
  scale_fill_manual(values = pal4) + theme_bw() + coord_flip() +
  theme(axis.text = element_blank(), axis.ticks = element_blank(), legend.position = "none")

p3 <- ggplot(pcoadata, aes(Subtype, PC2, fill = Subtype)) +
  geom_boxplot(outlier.shape = NA, width = 0.55, color = "black", staplewidth = 0.4) +
  geom_text(data = dt2, aes(label = lab, y = mx), angle = 0, color = "black", vjust = -0.4, size = 4) +
  scale_fill_manual(values = pal4) + theme_bw() +
  theme(axis.text = element_blank(), axis.ticks = element_blank(), legend.position = "none")

p4 <- ggplot() +
  geom_text(aes(x = 0.5, y = 0.5, label = "PERMANOVA:\ndf = 2\nR2 = 0.50128\np-value = 0.005"), size = 3.3, color = "black", fontface = "bold") +
  xlim(0, 1) + ylim(0, 1) +
  theme_void() + theme(panel.background = element_rect(fill = "white", colour = "#CCCCCC"))

print((p2 + p4) / (plot + p3) + plot_layout(widths = c(4, 1), heights = c(1, 4)))
