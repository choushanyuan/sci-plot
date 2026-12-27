# @figsize 11.2 8.2
suppressPackageStartupMessages({library(tidyverse); library(RColorBrewer); library(ggtext)})
genera28 <- c("Nocardioides", "Sphingomonas", "Bacillus", "Gemmatimonadaceae_uncultured", "Lysobacter",
              "Pseudomonas", "Pseudarthrobacter", "Gaiella", "MND1", "Microvirga", "Microscillaceae_uncultured",
              "Anaerolineaceae_uncultured", "Nitrospira", "A4b_norank", "Steroidobacteraceae_uncultured",
              "Geminicoccaceae_uncultured", "Flavobacterium", "TRA3-20_norank", "RB41")
env10 <- c("Zn", "NO2-", "NH4+", "Hg", "CuSO4", "Cd", "As", "AP", "AN", "AK")
env10_html <- sapply(env10, function(v) dplyr::case_when(
  v == "NH4+" ~ "NH<sub>4</sub><sup>+</sup>",
  v == "NO2-" ~ "NO<sub>2</sub><sup>-</sup>",
  v == "CuSO4" ~ "CuSO<sub>4</sub>", TRUE ~ v))
names(env10_html) <- NULL
set.seed(128)
n_cell <- length(genera28) * length(env10)
r_vals <- round(runif(n_cell, -0.35, 0.32), 2)
p_vals <- runif(n_cell, 0.001, 0.95)
df <- expand.grid(genus = genera28, env = env10, stringsAsFactors = FALSE)
df$r <- r_vals; df$p <- p_vals
df$p_signif <- dplyr::case_when(df$p < 0.001 ~ "***", df$p < 0.01 ~ "**", df$p < 0.05 ~ "*", TRUE ~ "")
df$genus <- factor(df$genus, levels = genera28)
env_disp_unique <- sapply(env10, function(v) env10_html[match(v, env10)]); names(env_disp_unique) <- NULL
df$env_f <- factor(env10_html[match(df$env, env10)], levels = rev(env10_html[1:10]))

# Color maps
pal_p_exact <- colorRamp(c("#B84738", "#E58B78", "#FFFFFF", "#9CC5E0", "#3B86B8"), space = "Lab")
pal_r_sym <- colorRamp(c("#C95B7C", "#ECA9BC", "#FFFFFF", "#D3E3AE", "#7C9A3E"), space = "Lab")
p_hex <- rgb(pal_p_exact(pmin(1, pmax(0, df$p))) / 255)
r_hex <- rgb(pal_r_sym(pmin(1, pmax(0, (df$r + 0.4)/0.8))) / 255)
xc <- as.numeric(df$genus); yc <- as.numeric(df$env_f)

tri_p <- bind_rows(lapply(seq_len(nrow(df)), function(i) data.frame(
  x = c(xc[i]-0.5, xc[i]-0.5, xc[i]+0.5), y = c(yc[i]+0.5, yc[i]-0.5, yc[i]-0.5),
  pid = i, fill_col = p_hex[i])))
tri_r <- bind_rows(lapply(seq_len(nrow(df)), function(i) data.frame(
  x = c(xc[i]-0.5, xc[i]+0.5, xc[i]+0.5), y = c(yc[i]+0.5, yc[i]+0.5, yc[i]-0.5),
  pid = i + 10000, fill_col = r_hex[i])))
# Ensure polygon vertices ordered consistently (non-self-intersecting)
tri_p <- bind_rows(lapply(seq_len(nrow(df)), function(i) data.frame(
  x = c(xc[i]-0.5, xc[i]-0.5, xc[i]+0.5), y = c(yc[i]+0.5, yc[i]-0.5, yc[i]-0.5),
  pid = paste0("p", i), fill_col = p_hex[i])))
tri_r <- bind_rows(lapply(seq_len(nrow(df)), function(i) data.frame(
  x = c(xc[i]-0.5, xc[i]+0.5, xc[i]+0.5), y = c(yc[i]+0.5, yc[i]+0.5, yc[i]-0.5),
  pid = paste0("r", i), fill_col = r_hex[i])))
# Re-order each triangle's 3 points around centroid to avoid crossing when reversed:
# A=(-0.5,+0.5), B=(-0.5,-0.5), C=(+0.5,-0.5) -> CCW order A,C,B or A,B,C? A(top-left), B(bottom-left), C(bottom-right): A->C->B is non-crossing too, A->B->C is CCW? Compute cross product: (B-A)=(0,-1), (C-A)=(1,-1) -> cross = 0*(-1) - (-1)*1 = +1 (CCW, non-crossing!). Both are simple triangles, order along perimeter matters: A(top-left)->B(bottom-left)->C(bottom-right) IS perimeter order! Fine.
lab_r_df <- data.frame(x = xc + 0.21, y = yc + 0.26, lab = sprintf("%.2f", df$r))
lab_p_df <- data.frame(x = xc - 0.25, y = yc - 0.24, lab = df$p_signif) %>% filter(lab != "")

cb_r_df <- data.frame(x = rep(20.65, 50), y = seq(7.0, 10.0, length.out = 50), t = seq(0, 1, length.out = 50))
cb_r_df$fill_col <- rgb(pal_r_sym(cb_r_df$t) / 255)
cb_p_df <- data.frame(x = rep(20.65, 50), y = seq(2.0, 5.0, length.out = 50), t = seq(0, 1, length.out = 50))
cb_p_df$fill_col <- rgb(pal_p_exact(cb_p_df$t) / 255)

p <- ggplot() +
  geom_polygon(data = tri_p, aes(x = x, y = y, group = pid, fill = I(fill_col)), color = NA) +
  geom_polygon(data = tri_r, aes(x = x, y = y, group = pid, fill = I(fill_col)), color = NA) +
  geom_tile(data = expand.grid(xc = 1:19, yc = 1:10), aes(x = xc, y = yc),
            width = 1, height = 1, fill = NA, color = "black", linewidth = 0.35) +
  geom_text(data = lab_r_df, aes(x = x, y = y, label = lab), size = 1.8, color = "black", hjust = 0.5) +
  geom_text(data = lab_p_df, aes(x = x, y = y, label = lab), size = 2.5, color = "black", vjust = 0.7) +
  geom_rect(data = cb_r_df, aes(xmin = x - 0.28, xmax = x + 0.28, ymin = y - 0.03, ymax = y + 0.03, fill = I(fill_col)), color = NA) +
  geom_rect(data = cb_p_df, aes(xmin = x - 0.28, xmax = x + 0.28, ymin = y - 0.03, ymax = y + 0.03, fill = I(fill_col)), color = NA) +
  annotate("text", x = 20.65, y = 10.32, label = "r", size = 4.2, fontface = "italic") +
  annotate("text", x = 21.05, y = c(9.8, 8.5, 7.2), label = c("0.2", "0.0", "-0.2"), size = 3.0, hjust = 0, color = "black") +
  annotate("text", x = 20.65, y = 5.32, label = "p", size = 4.2, fontface = "italic") +
  annotate("text", x = 21.05, y = c(4.8, 3.5, 2.2), label = c("0.75", "0.50", "0.25"), size = 3.0, hjust = 0, color = "black") +
  scale_x_continuous(breaks = 1:19, labels = genera28, limits = c(0.5, 22.8), expand = c(0, 0)) +
  scale_y_continuous(breaks = 1:10, labels = rev(env10_html), limits = c(0.5, 10.5), expand = c(0, 0)) +
  labs(x = NULL, y = NULL) +
  theme_bw(base_size = 10) +
  theme(panel.grid = element_blank(), axis.text.x = element_text(angle = 90, hjust = 1, vjust = 0.5, color = "black", size = 8.5),
        axis.text.y = element_markdown(color = "black", size = 9.5),
        axis.ticks = element_blank(), panel.background = element_rect(fill = "white", color = NA),
        panel.border = element_blank(), plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.3, 0.4, 0.3, 0.4, "cm")) +
  coord_fixed(ratio = 0.85, xlim = c(0.5, 22.8), ylim = c(0.5, 10.5), clip = "off")
print(p)