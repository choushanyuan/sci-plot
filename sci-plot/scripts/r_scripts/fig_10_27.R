# @figsize 8.8 8.4

suppressPackageStartupMessages({library(tidyverse); library(psych); library(reshape2); library(RColorBrewer); library(ggtext)})
env_vars <- c("AK", "AN", "AP", "As", "CuSO4", "Hg", "NH4+", "NO2-", "Zn")
genera17 <- c("RB41", "TRA3-20_norank", "Flavobacterium", "Geminicoccaceae_uncultured",
              "Steroidobacteraceae_uncultured", "A4b_norank", "Nitrospira", "Anaerolineaceae_uncultured",
              "Microscillaceae_uncultured", "Microvirga", "MND1", "Gaiella", "Pseudarthrobacter",
              "Pseudomonas", "Lysobacter", "Gemmatimonadaceae_uncultured", "Bacillus")
# Include remaining to total 19 or keep 17 as in book (book has 18 rows? Counting earlier: 17 + Sphingomonas, Nocardioides = 19; use 19 rows matching book y labels)
genera19 <- c(genera17, "Sphingomonas", "Nocardioides")
# Reverse order for y so RB41 is on top
set.seed(127)
n_samp <- 30
# Latent factor generation so correlations span -0.4 to +0.5 with clear stars
f_env <- matrix(rnorm(n_samp * 3), nrow = n_samp, ncol = 3)
env_mat <- sapply(1:length(env_vars), function(i) f_env[, (i %% 3) + 1] * 1.1 + rnorm(n_samp, 0, 1.1))
colnames(env_mat) <- env_vars
gen_mat <- sapply(1:length(genera19), function(j) f_env[, (j %% 3) + 1] * sample(c(-1.2, 1.1, 0.6), 1) + rnorm(n_samp, 0, 1.2))
colnames(gen_mat) <- genera19

pp <- psych::corr.test(env_mat, gen_mat, method = "spearman", adjust = "none")
r_mat <- pp$r; p_mat <- pp$p

# Build long df matching melt(cor) column-major ordering with explicit expand.grid sorted by order
df <- expand.grid(env = env_vars, genus = genera19, stringsAsFactors = FALSE)
df$r <- as.vector(r_mat)
df$p <- as.vector(p_mat)
# symnum returns matrix; extract character strings cleanly via as.character on symnum or manual star assignment
df$p_signif <- dplyr::case_when(df$p < 0.001 ~ "***", df$p < 0.01 ~ "**", df$p < 0.05 ~ "*", TRUE ~ "")
# HTML sub/sup notation for special element labels via ggtext::element_markdown
env_disp <- function(v) dplyr::case_when(
  v == "NH4+" ~ "NH<sub>4</sub><sup>+</sup>",
  v == "CuSO4" ~ "CuSO<sub>4</sub>",
  v == "NO2-" ~ "NO<sub>2</sub><sup>-</sup>",
  TRUE ~ v
)
df$env_html <- sapply(df$env, env_disp)
env_levels_html <- sapply(env_vars, env_disp)
# Ensure factor levels in exact desired order (x left-to-right env_vars; y bottom-to-top rev(genera19) so RB41 at top)
df$env <- factor(df$env, levels = env_vars)
# Use factor on env_html with matching levels:
df$env_f <- factor(df$env_html, levels = env_levels_html)
df$genus <- factor(df$genus, levels = rev(genera19))

p <- ggplot(df, aes(env_f, genus)) +
  geom_tile(color = "black", fill = "white", linewidth = 0.4) +
  geom_point(aes(size = abs(r), color = r), shape = 15, stroke = 0) +
  geom_text(aes(label = p_signif), size = 3.8, color = "white", hjust = 0.5, vjust = 0.68) +
  labs(x = NULL, y = NULL, fill = NULL) +
  scale_color_gradientn(colours = c("#18223D", "#2B4C7E", "#6E93BD", "#DCE6F2", "#F8E8E2", "#C94F3D", "#8C2318", "#381010"), name = "Spearman's r",
                        limits = c(min(df$r), max(df$r)), breaks = c(-0.2, 0.0, 0.2), labels = c("-0.2", "0.0", "0.2"), na.value = "white") +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0), position = "right") +
  scale_size(range = c(3.4, 11.0), guide = "none") +
  guides(color = guide_colorbar(title = "Spearman's r", position = "right", barwidth = unit(0.45, "cm"), barheight = unit(3.5, "cm"))) +
  theme_test(base_size = 11) +
  theme(axis.text.x = element_markdown(angle = 45, hjust = 1, vjust = 1, color = "black", size = 10),
        axis.text.y = element_text(color = "black", size = 9.5),
        axis.ticks = element_blank(),
        plot.margin = margin(0.3, 0.3, 0.3, 0.5, unit = "cm"),
        panel.background = element_rect(fill = "white", color = NA),
        legend.key.height = unit(0.8, "null"),
        legend.background = element_blank()) +
  coord_fixed(clip = "off")
# Remove duplicate coord_cartesian before coord_fixed (ggplot replaces coord on +, allowed with warning; clean below)
p$layers <- p$layers
print(p)