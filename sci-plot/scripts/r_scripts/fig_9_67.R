# @figsize 7.2 5.4

suppressPackageStartupMessages({library(tidyverse); library(waffle)})
d_waf <- data.frame(group = factor(c("A", "B", "C"), levels = c("A", "B", "C")), value = c(25, 20, 35))
# 80 squares in 10x8 grid (8 rows), filled by group order A(25), B(20), C(35) -> total 80
grp_vec <- c(rep("A", 25), rep("B", 20), rep("C", 35))
grid_df <- expand.grid(x = 1:10, y = 1:8) %>% arrange(-y, x) %>% mutate(group = factor(grp_vec, levels = c("A","B","C")))
p <- ggplot(grid_df, aes(x = x, y = y, fill = group)) +
  geom_tile(color = "white", linewidth = 0.7, width = 1, height = 1) +
  coord_equal() +
  scale_fill_manual(values = c("A" = "#E6A0C4", "B" = "#C6CDF7", "C" = "#7294D4")) +
  labs(fill = NULL) +
  theme_void() +
  theme(legend.position = "right", legend.text = element_text(size = 12, color = "black"),
        legend.key.size = unit(0.5, "cm"), plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.5, 1, 0.5, 1, unit = "cm"))
print(p)
