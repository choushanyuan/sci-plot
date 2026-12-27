# @figsize 9.2 5.4
suppressPackageStartupMessages({library(tidyverse); library(ggtext)})
# Inline data matching Nature Communications GPP anomaly & eCO2 fertilization trend
yrs <- seq(2005, 2100, by = 1)
gppfull <- -185 + (yrs - 2005) * 4.6 + sin((yrs - 2005) / 6) * 8
gppbgc <- -200 + (yrs - 2005) * 3.8 + cos((yrs - 2005) / 7) * 7
se_f <- 10 + (yrs - 2005) * 0.45
se_b <- 12 + (yrs - 2005) * 0.5
df <- data.frame(id = yrs, GPPFULL = gppfull, GPPBGC = gppbgc, full_se = se_f, bgc_se = se_b) %>%
  mutate(full_upper = GPPFULL + full_se, full_lower = GPPFULL - full_se,
         bgc_upper = GPPBGC + bgc_se, bgc_lower = GPPBGC - bgc_se)
# Right y-axis data: MedianYear, mean (in eCO2 ppm units), se
myears <- c(2015, 2032, 2050, 2063, 2078, 2092)
means <- c(0.12, -0.04, -0.10, -0.05, -0.10, -0.13) * (300 / 0.6) / (300 / 0.6)
# Convert to original right axis scale: book multiplies mean by (300/0.6) in plotting
mean_orig <- c(0.12, -0.04, -0.10, -0.05, -0.10, -0.13)
se_orig <- c(0.16, 0.11, 0.06, 0.04, 0.04, 0.03)
data <- data.frame(MedianYear = myears, mean = mean_orig, se = se_orig)

df_long <- df %>% select(id, GPPBGC, GPPFULL) %>% pivot_longer(-id)
p <- ggplot() +
  annotate(geom = "rect", xmin = 2011, xmax = Inf, ymin = -Inf, ymax = 0, alpha = 0.2, fill = "grey60") +
  geom_line(data = df_long, aes(x = id, y = value, color = name), linewidth = 1.2) +
  geom_ribbon(data = df, aes(x = id, y = GPPFULL, ymin = full_upper, ymax = full_lower, fill = "#0B7751"), alpha = 0.35) +
  geom_ribbon(data = df, aes(x = id, y = GPPBGC, ymin = bgc_upper, ymax = bgc_lower, fill = "#7294D4"), alpha = 0.35) +
  geom_hline(yintercept = 100, linetype = "dashed", color = "#FF7F00", linewidth = 1) +
  geom_errorbar(data = data, aes(MedianYear, mean * (300 / 0.6), ymin = (mean - se) * (300 / 0.6), ymax = (mean + se) * (300 / 0.6)),
                width = 1.8, size = 1, color = "#FF7F00") +
  geom_point(data = data, aes(MedianYear, mean * (300 / 0.6)), color = "#FF7F00", shape = 23, fill = "#FDD262", size = 4) +
  labs(x = NULL) + guides(alpha = "none") +
  scale_color_manual(values = c(GPPBGC = "#7294D4", GPPFULL = "#0B7751")) +
  scale_y_continuous(name = "GPP anomaly (gC m<sup>-2</sup> yr<sup>-1</sup>)",
    sec.axis = sec_axis(trans = ~ . / (300 / 0.6), name = "eCO<sub>2</sub>(ind)<br>(gCm<sup>-2</sup> ppm<sup>-1</sup>)"),
    limits = c(-220, 310)) +
  scale_x_continuous(expand = c(0, 0), limits = c(2005, 2100)) +
  theme_test() +
  theme(axis.title.y.right = element_markdown(size = 10, color = "#FF7F00"),
        axis.title.y.left = element_markdown(size = 10, color = "black"),
        axis.text.x = element_text(color = "black"), axis.text.y.left = element_text(color = "black"),
        axis.text.y.right = element_text(color = "#FF7F00"),
        axis.line.y.right = element_line(color = "#FF7F00"), axis.ticks.y.right = element_line(color = "#FF7F00"),
        legend.title = element_blank(), legend.position = c(0.45, 0.90)) +
  # Hide ribbon fill legend swatches while keeping line color legend:
  guides(fill = "none", color = guide_legend(override.aes = list(color = c("#7294D4", "#0B7751"), linewidth = 1.2)))
print(p)
