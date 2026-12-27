# @figsize 6.2 6.8

suppressPackageStartupMessages({library(tidyverse); library(rstatix); library(ggpubr); library(ggprism)})
set.seed(102)
# 8 columns = 4 conditions x 2 transfections (siCtrl+ / siGNPTAB+)
cond_labels <- c("−AA", "−AA", "+AA", "+AA", "10'", "10'", "30'", "30'")
x_levels <- paste0("col", 1:8)
# Build data with 8 sample positions
means_y <- c(0.26, 0.32, 0.52, 0.50, 0.48, 0.38, 0.50, 0.46)
cols8 <- c("#7D7772", "#035C86", "#A68B72", "#2E8CB0", "#7D7772", "#035C86", "#7D7772", "#035C86")
df_list <- lapply(1:8, function(i) {
  v <- pmax(0, rnorm(46, means_y[i], 0.13))
  data.frame(col_f = factor(x_levels[i], levels = x_levels), value = v, col_idx = i, stringsAsFactors = FALSE)
})
dff <- bind_rows(df_list)

# p-values between pairs for significance stars (** and **** as in book)
p_comp <- data.frame(
  xmin = c(4.8, 6.9), xmax = c(6.1, 8.1), y.position = c(0.88, 0.88),
  label = c("****", "**"), stringsAsFactors = FALSE
)

p <- ggplot(dff, aes(col_f, value, color = col_f)) +
  geom_jitter(width = 0.16, size = 2.2, stroke = 0) +
  stat_summary(fun = "mean", geom = "errorbar", width = 0.35, aes(ymin = after_stat(y), ymax = after_stat(y)), color = "black", linewidth = 0.8) +
  stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.14, color = "black", linewidth = 0.7) +
  geom_hline(yintercept = -0.2, color = "black", linewidth = 0.6) +
  annotate("segment", x = 1:8, xend = 1:8, y = -0.23, yend = -0.2, color = "black", linewidth = 0.5) +
  # Row labels on left and staggered +/- symbols for siCtrl and siGNPTAB
  annotate("text", x = 0.62, y = -0.35, label = "siCtrl", size = 3.6, fontface = "bold", color = "black", hjust = 1) +
  annotate("text", x = 0.62, y = -0.45, label = "siGNPTAB", size = 3.4, fontface = "bold", color = "black", hjust = 1) +
  annotate("text", x = 1:8, y = -0.35, label = c("+","-","+","-","+","-","+","-"), size = 4.2, color = "black") +
  annotate("text", x = 1:8, y = -0.45, label = c("-","+","-","+","-","+","-","+"), size = 4.2, color = "black") +
  # Condition labels at y = -0.57
  annotate("text", x = c(1.5, 3.5, 5.5, 7.5), y = -0.57, label = c("−AA", "+AA", "10'", "30'"),
           size = 4.0, fontface = "bold", color = "black") +
  # Bottom bracket spanning 10' and 30' labeled -/+AA
  annotate("segment", x = c(1.05, 3.05), xend = c(1.95, 3.95), y = -0.65, yend = -0.65, color = "black", linewidth = 0.65) +
  annotate("segment", x = 4.8, xend = 8.2, y = -0.65, yend = -0.65, color = "black", linewidth = 0.6) +
  annotate("text", x = 6.5, y = -0.72, label = "−/+AA", size = 4.0, fontface = "bold", color = "black") +
  # Significance brackets
  geom_segment(data = p_comp, aes(x = xmin, xend = xmax, y = y.position, yend = y.position), inherit.aes = FALSE, color = "black", linewidth = 0.6) +
  geom_text(data = p_comp, aes(x = (xmin+xmax)/2, y = y.position + 0.04, label = label), inherit.aes = FALSE, size = 4.5, fontface = "bold", color = "black") +
  scale_color_manual(values = cols8) +
  scale_y_continuous(expand = c(0, 0), breaks = seq(0, 1, by = 0.2), labels = sprintf("%.1f", seq(0, 1, by = 0.2))) +
  scale_x_discrete(expand = expansion(add = c(0.6, 0.4))) +
  labs(x = NULL, y = "mTOR/LAMP2 colocalization\n(Pearson's coefficient)") +
  coord_cartesian(ylim = c(-0.80, 1.0), clip = "off") +
  theme_classic() +
  theme(axis.text.y = element_text(color = "black", size = 10),
        axis.text.x = element_blank(),
        axis.ticks.x = element_blank(),
        axis.title.y = element_text(color = "black", size = 10, face = "bold"),
        axis.ticks.y = element_line(linewidth = 0.7),
        legend.position = "none",
        plot.margin = margin(0.4, 0.4, 0.3, 0.6, unit = "cm"),
        plot.background = element_rect(fill = "white", color = NA))
print(p)