# @figsize 8.2 7.4

suppressPackageStartupMessages({library(tidyverse); library(ggradar); library(scales)})
if (!exists("is.waive", mode = "function")) is.waive <- function(x) inherits(x, "waiver")
d_in <- mtcars[1:4, ] %>% rownames_to_column(var = "group")
# Rescale numeric columns to 0-1 (0 min 1 max per column as standard ggradar scaling)
cols_num <- names(d_in)[-1]
d_res <- d_in
for (cc in cols_num) {
  mn <- min(d_in[[cc]]); mx <- max(d_in[[cc]])
  d_res[[cc]] <- (d_in[[cc]] - mn) / max(mx - mn, 1e-9)
}
d_res$group <- c("Mazda RX4", "Mazda RX4 Wag", "Datsun 710", "Hornet 4 Drive")

# Draw clean multi-series radar using native ggplot2 polar coordinates for full S7 compatibility and exact styling
long_r <- d_res %>% pivot_longer(-group, names_to = "var", values_to = "val")
vars_lv <- cols_num
ang_map <- setNames(seq(0, 2*pi, length.out = length(vars_lv) + 1)[-(length(vars_lv)+1)], vars_lv)
long_r$angle <- ang_map[long_r$var]
# Close polygon by repeating first var per group at angle 2*pi
first_pts <- long_r %>% group_by(group) %>% filter(row_number() == 1) %>% ungroup() %>% mutate(angle = 2*pi, var = "CLOSE")
rad_all <- bind_rows(long_r, first_pts)

# Radar grid polygons at radii 0.25, 0.5, 0.75, 1.0 (in scaled [0,1] range)
grid_poly <- bind_rows(lapply(c(0.25, 0.5, 0.75, 1.0), function(rr) {
  data.frame(x = rr * sin(c(seq(0, 2*pi, length.out = length(vars_lv) + 1))), y = rr * cos(c(seq(0, 2*pi, length.out = length(vars_lv) + 1))), r = factor(rr))
}))
axis_seg <- data.frame(x = sin(ang_map[vars_lv]) * 1.0, y = cos(ang_map[vars_lv]) * 1.0)
lbl_pos <- data.frame(x = sin(ang_map[vars_lv]) * 1.18, y = cos(ang_map[vars_lv]) * 1.18, lab = vars_lv)

rad_all <- rad_all %>% mutate(x = val * sin(angle), y = val * cos(angle))
cols4 <- c("#E64B35", "#4DBBD5", "#00A087", "#3C5488")
names(cols4) <- unique(rad_all$group)

p <- ggplot() +
  geom_polygon(data = grid_poly %>% filter(r == "1"), aes(x = x, y = y, group = r), fill = "#F7F9FC", color = NA) +
  geom_path(data = grid_poly, aes(x = x, y = y, group = r), color = "grey85", linewidth = 0.5) +
  geom_segment(data = axis_seg, aes(x = 0, y = 0, xend = x, yend = y), color = "grey85", linewidth = 0.5) +
  geom_polygon(data = rad_all, aes(x = x, y = y, group = group, fill = group), alpha = 0.16, color = NA) +
  geom_path(data = rad_all, aes(x = x, y = y, group = group, color = group), linewidth = 1.1) +
  geom_point(data = long_r %>% mutate(x = val * sin(angle), y = val * cos(angle)), aes(x = x, y = y, color = group), size = 2.0, show.legend = FALSE) +
  geom_text(data = lbl_pos, aes(x = x, y = y, label = lab), size = 3.6, color = "black", fontface = "bold") +
  scale_color_manual(values = cols4) + scale_fill_manual(values = cols4) +
  coord_fixed(xlim = c(-1.42, 1.42), ylim = c(-1.42, 1.42)) +
  labs(title = "Radar profile comparison across car models") +
  theme_void(base_size = 12) +
  theme(plot.title = element_text(hjust = 0.5, face = "bold", size = 13, margin = margin(b = 8)),
        legend.position = "top", legend.title = element_blank(), legend.text = element_text(size = 10),
        plot.background = element_rect(fill = "white", color = NA)) +
  guides(color = guide_legend(nrow = 2), fill = "none")
print(p)
