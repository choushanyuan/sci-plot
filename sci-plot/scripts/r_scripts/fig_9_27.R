# @figsize 8.4 6.8
suppressPackageStartupMessages({library(tidyverse); library(gapminder); library(MetBrewer); library(ggpmisc); library(ggtext)})
df <- as_tibble(gapminder) %>% filter(continent == "Africa", country == "Angola") %>% select(year, lifeExp)
# Spline curve equivalent of ggalt::geom_xspline(spline_shape=-0.5)
sp <- stats::spline(df$year, df$lifeExp, n = 250, method = "fmm")
sp_df <- data.frame(year = sp$x, lifeExp = sp$y)
p <- df %>% ggplot(aes(year, lifeExp)) +
  geom_col(aes(fill = lifeExp), width = 3.5) +
  geom_path(data = sp_df, aes(x = year, y = lifeExp), color = "#D68E24", linewidth = 1) +
  geom_point(size = 3, pch = 19, color = "#139E56") +
  geom_text(aes(label = year, y = 29.45), color = "white", size = 2.8, fontface = "bold") +
  geom_smooth(method = "lm", formula = y ~ x, se = FALSE, linewidth = 0.7, color = "black", linetype = "dashed") +
  scale_fill_gradientn(colors = met.brewer("Hiroshige")) +
  stat_poly_eq(formula = y ~ x, use_label(c("eq", "adj.R2", "p"), sep = "*\"; \"*"),
               size = 3.5, color = "black", label.x = "left", label.y = "top") +
  # Equivalent of scale_y_break(c(0,30)): zoom into 30..43 while allowing bottom break labels
  coord_cartesian(ylim = c(30, 43.2), clip = "off") +
  scale_y_continuous(breaks = seq(30, 42, 2), labels = c("30", "32", "34", "36", "38", "40", "42")) +
  scale_x_continuous(breaks = seq(1952, 2007, 5)) +
  labs(x = NULL, y = NULL) +
  theme(axis.text.x = element_blank(), axis.ticks.x = element_blank(),
        axis.text.y = element_text(size = 10, color = "black"),
        axis.text.y.right = element_blank(), axis.ticks.y.right = element_blank(),
        legend.text = element_text(size = 10), legend.title = element_blank(),
        plot.margin = margin(0.6, 0.5, 0.5, 0.5, "cm")) +
  guides(fill = guide_colorbar(reverse = FALSE, barwidth = unit(0.5, "cm"), barheight = unit(9, "cm"))) +
  annotate("segment", x = 1949, xend = 2010, y = 30.1, yend = 30.1, color = "black", linewidth = 0.6)
print(p)
