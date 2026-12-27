# @figsize 12.8 5.8
suppressPackageStartupMessages({library(tidyverse); library(RColorBrewer); library(patchwork)})
genus_names <- c("unclassified_Peptostreptococcales", "Permianibacter", "Xanthobacter", "Giesbergeria",
                 "Sphingobium", "GCA_003244245", "Actinophytocola", "Azospira", "CAJAWW01", "UBA2250",
                 "Hydrogenophaga", "FEB_7", "unclassified_Rhodocyclaceae", "Aquabacterium", "Paucimonas", "Afipia")
phylum_grp <- c("Proteobacteria", "Proteobacteria", "Actinobacteriota", "Proteobacteria",
                "Proteobacteria", "Actinobacteriota", "Actinobacteriota", "Proteobacteria",
                "Proteobacteria", "Proteobacteria", "Proteobacteria", "Proteobacteria",
                "Proteobacteria", "Proteobacteria", "Firmicutes", "Proteobacteria")
mda_vals <- c(16.2, 15.1, 13.6, 12.4, 11.8, 10.5, 9.8, 8.9, 8.2, 7.5, 6.6, 5.8, 5.1, 4.4, 3.5, 2.8)


# Row centers yc = 16 down to 1 for genus 1..16
yc_vec <- 16:1
df_bar <- data.frame(x = -mda_vals, y = yc_vec, group = phylum_grp)
# Left MDA bar panel: geom_segment thick bars from 0 to mda_vals with scale_x_reverse (0 on right, 16 on left)
df_bar$group <- factor(df_bar$group, levels = c("Actinobacteriota", "Firmicutes", "Proteobacteria"))
df_bar$xpos <- -df_bar$x
p_bar <- ggplot(df_bar, aes(x = xpos, y = y)) +
  geom_segment(aes(x = 0, xend = xpos, y = y, yend = y, color = group), linewidth = 6.2, lineend = "butt") +
  scale_color_manual(values = c("Actinobacteriota" = "#6FA8C9", "Firmicutes" = "#438EC0", "Proteobacteria" = "#8D7E99"), guide = "none") +
  scale_x_reverse(limits = c(0, 17.4), position = "top", breaks = c(0, 4, 8, 12, 16), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0.0, 17.5), expand = c(0, 0)) +
  labs(x = "Mean Decrease Accuracy", y = NULL) +
  annotate("rect", xmin = 16.3, xmax = 15.5, ymin = c(3.3, 2.35, 1.4), ymax = c(3.8, 2.85, 1.9),
           fill = c("#6FA8C9", "#438EC0", "#8D7E99")) +
  annotate("text", x = 15.2, y = c(3.55, 2.6, 1.65), label = c("Actinobacteriota", "Firmicutes", "Proteobacteria"),
           hjust = 0, size = 2.7, color = "black") +
  theme_classic() +
  theme(panel.background = element_rect(fill = "white", color = NA), panel.grid = element_blank(),
        axis.text.y = element_blank(), axis.ticks.y = element_blank(),
        axis.text.x = element_text(color = "black", size = 9),
        axis.title.x.top = element_text(color = "black", face = "bold", size = 10, margin = margin(b = 6)),
        axis.title.x = element_text(color = "black", face = "bold", size = 10),
        axis.line.x.top = element_line(color = "black", linewidth = 0.8),
        axis.ticks.x.top = element_line(color = "black"),
        axis.line.x.bottom = element_blank(), axis.ticks.x.bottom = element_blank(), axis.text.x.bottom = element_blank(),
        axis.line.y = element_blank(),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.2, 0.05, 0.2, 0.3, "cm"))

# Right ridgeline: single data.frame + single geom_ribbon (pure native ggplot, no patchwork side effects)
set.seed(110)
t_grid <- 1:144
pal16 <- rep("#F7F7F7", 16); pal16[5] <- "#E9CFA8"; pal16[1] <- "#EEF2F5"
names(pal16) <- as.character(1:16)
rib_dfs <- list()
for (i in 1:16) {
  base_prof <- abs(rnorm(length(t_grid), 0, 0.6))
  bcs <- sample(1:144, 7)
  for (bc in bcs) {
    base_prof <- base_prof + runif(1, 1.5, 4.5) * exp(-0.5 * ((t_grid - bc) / sample(c(1.2, 2.5, 4.0), 1))^2)
  }
  z <- as.numeric(scale(base_prof)); hp <- pmax(0, z + 1.2)
  hp <- hp / max(hp) * 0.90
  yb <- (17 - i) - 0.42
  rib_dfs[[i]] <- data.frame(x = t_grid, ymin = yb, ymax = yb + hp, grp = factor(as.character(i), levels = as.character(1:16)))
}
df_rib <- bind_rows(rib_dfs)
p_rid <- ggplot(df_rib, aes(x = x, ymin = ymin, ymax = ymax, group = grp)) +
  geom_ribbon(aes(fill = grp), color = "black", linewidth = 0.4) +
  scale_fill_manual(values = pal16, guide = "none") +
  geom_vline(xintercept = c(48, 96), color = "black", linewidth = 0.55) +
  annotate("text", x = c(24, 72, 120), y = 16.75, label = c("D1", "D3", "D6"), fontface = "bold", size = 4.2, color = "black") +
  scale_y_continuous(breaks = yc_vec, labels = genus_names, position = "right", limits = c(0.0, 17.5), expand = c(0, 0)) +
  scale_x_continuous(limits = c(1, 144), expand = c(0.01, 0.01)) +
  coord_cartesian(ylim = c(0.0, 17.5), clip = "off") +
  theme_void() +
  theme(panel.background = element_rect(fill = "white", color = NA), panel.grid = element_blank(),
        axis.text.y = element_text(color = "black", size = 8.5, hjust = 0, margin = margin(l = 5)),
        axis.ticks.y = element_blank(),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.2, 0.2, 0.2, 0.08, "cm"))
out <- (p_bar | p_rid) + plot_layout(widths = c(1.05, 2.55))
print(out)
