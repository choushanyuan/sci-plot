# @figsize 9.4 6.2
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr); library(grid)})
suppressPackageStartupMessages({library(tidyverse); library(grid)})
set.seed(7)
groups_lv <- c("ES", "Lake", "Marine", "HS", "Galcier", "SRF", "DCM")
vals_map <- list(
  ES = c(0.019, 0.020, 0.021, 0.0215, 0.022, 0.0225, 0.0245, 0.0248),
  Lake = c(0.001, 0.002, 0.005, 0.007, 0.008, 0.009, 0.012, 0.014, 0.0235, 0.0238),
  Marine = c(0.006, 0.008, 0.009, 0.01, 0.011, 0.012, 0.018, 0.0185),
  HS = c(0.015, 0.016, 0.017, 0.019, 0.02, 0.026, 0.028, 0.032, 0.033),
  Galcier = c(0.0011, 0.0012, 0.0013, 0.0014),
  SRF = c(0.0009, 0.0010, 0.0011, 0.0012),
  DCM = c(0.0003, 0.00035, 0.0004, 0.00045)
)
df1 <- do.call(rbind, lapply(groups_lv, function(g) data.frame(group = g, yval = vals_map[[g]])))
names(df1)[2] <- "yval"
df1$group <- factor(df1$group, levels = groups_lv)
patterns1 <- grid::linearGradient(colours = c("#66c2a5", "#F0FAF0", "white"), stops = c(0, 0.5, 1), x1 = 0.5, y1 = 0, x2 = 0.5, y2 = 1)
patterns2 <- grid::linearGradient(colours = c("#4682B4CC", "#B0C4DEAA", "#FFFFFF00"), stops = c(0, 0.5, 1), x1 = 0, y1 = 0.5, x2 = 1, y2 = 0.5)
col_map <- c("ES" = "#5A77D1", "Lake" = "#44007A", "Marine" = "#9AC2CD", "HS" = "#6B9B3C",
             "Galcier" = "#82B7F5", "SRF" = "#FAD77B", "DCM" = "#EC7A05")
p <- ggplot(data = df1, aes(x = group, y = yval)) +
  geom_rect(aes(xmin = 0.5, xmax = 5.5, ymin = -Inf, ymax = Inf), fill = patterns1, inherit.aes = FALSE) +
  geom_rect(aes(xmin = 5.5, xmax = 7.5, ymin = -Inf, ymax = Inf), fill = patterns2, inherit.aes = FALSE) +
  geom_boxplot(staplewidth = 0.2, fill = "white", width = 0.5, outlier.shape = NA, aes(color = group)) +
  geom_point(position = position_jitter(width = 0.2, height = 0, seed = 7), size = 1.6, aes(color = group)) +
  geom_vline(xintercept = 5.5, linetype = 2) +
  scale_color_manual(values = col_map) +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 0.036), breaks = c(0.00, 0.01, 0.02, 0.03), expand = c(0, 0)) +
  annotate("text", x = 3.0, y = 0.0335, label = "Cyanobacterial\naggregates", size = 4, fontface = "bold", lineheight = 0.95) +
  annotate("text", x = 6.5, y = 0.0335, label = "Free-living\nmicrobe", size = 4, fontface = "bold", lineheight = 0.95) +
  labs(y = "Reads percentage of\nH\u2082-uptake hydrogenase", x = NULL) + theme_bw(base_size = 11) +
  theme(axis.text.x = element_text(color = "black"), axis.text.y = element_text(color = "black"),
        legend.position = "none", panel.grid.major = element_blank(), panel.grid.minor = element_blank())
print(p)
