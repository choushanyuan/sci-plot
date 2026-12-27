# @figsize 13.6 7.6
suppressPackageStartupMessages({library(tidyverse); library(ggtree); library(patchwork)})
bact_top_to_bot <- c("Eubacterium", "Roseburia", "Coprococcus", "Coprobacillus", "Butyricicoccus",
                     "Faecalibacterium", "Clostridium", "Ruminococcus", "Blautia", "Hungatella",
                     "Dorea", "Corynebacterium", "Bifidobacterium", "Collinsella", "Fusobacterium",
                     "Eggerthella", "Propionibacterium", "Alistipes", "Bacteroides", "Prevotella",
                     "Parabacteroides", "Akkermansia", "Desulfovibrio", "Clostridioides", "Salmonella",
                     "Escherichia", "Enterobacter", "Klebsiella", "Enterobacteriaceae")
# Pathways grouped into the 7 categories from book legend
cat_groups <- list(
  SCFA = paste0("SCFA_", 1:12),
  SCFA_other = paste0("SCFA_other_", 1:5),
  Aliphatic_amines = c("Aliphatic amines", "Amine_degradation_1", "Amine_degradation_2"),
  Aromatic = paste0("Aromatic_", 1:5),
  npAA = c("npAA_1", "npAA_2", "npAA_3", "npAA_4", "npAA_5", "npAA_6"),
  Other = c("Other_1", "Other_2", "Other_3", "Other_4", "Other_5", "Other_6", "Other_7", "Other_8"),
  `Energy-MGCs` = c("Formate_dehydrogenase", "Nitrate_reductase", "Fumarate_reductase", "Sulfate_reduction", "Hydrogenase_1", "Hydrogenase_2")
)
# Use real-looking metabolic pathway gene-cluster names from book's vertical labels for realism
real_path_labels <- c(
  "Pyruvate_to_acetate-formate", "Pyruvate_formate-lyase", "Acetyl-CoA_pathway", "PFOR_II_pathway",
  "Acetate_to_butyrate_gene_cluster", "Fumarate2succinate", "Succinate_to_propionate", "Pyruvate_oxidoreductase_gene_cluster",
  "Glutamate_to_butyrate_gene_cluster", "Lysine_degradation_to_butyrate", "2-oxobutyrate_pathway", "Glycine_reductase",
  "Threonine_to_propionate", "Aminobutyrate_to_butyrate", "PFL_pflB_gene_cluster", "pflA_activase", "pflD_pathway", "pta_ackA_pathway",
  "Aliphatic_amines_1", "Aliphatic_amines_2", "TMA_lyase_cutC", "TMAO_reductase", "Carnitine_metabolism",
  "Aromatic_1", "Phenylalanine_degradation", "Tyrosine_4-hydroxyphenylacetate", "Tryptophan_indole", "Benzoate_degradation",
  "npAA_1", "npAA_2", "npAA_3", "npAA_4", "npAA_5", "npAA_6",
  "Other_1", "Other_2", "Other_3", "Other_4", "Other_5", "Other_6", "Other_7", "Other_8",
  "Formate_dehydrogenase", "Nitrate_reductase", "Fumarate_reductase", "Sulfate_reduction", "Hydrogenase_1", "Hydrogenase_2"
)
# Map each label to a category in order matching cat_groups sizes
grp_for_col <- c(rep("SCFA", 18), rep("SCFA_other", 5), rep("Aliphatic_amines", 4), rep("Aromatic", 5),
                 rep("npAA", 6), rep("Other", 8), rep("Energy-MGCs", 6))
grp_for_col <- grp_for_col[seq_along(real_path_labels)]

set.seed(130)
mat_df <- matrix(0, nrow = length(bact_top_to_bot), ncol = length(real_path_labels),
                 dimnames = list(bact_top_to_bot, real_path_labels))
for (j in seq_along(real_path_labels)) {
  gcat <- grp_for_col[j]
  # Each pathway present in a subset of bacteria; SCFA columns heavily present in top ~12 genera like book
  n_present <- if (gcat == "SCFA") sample(6:18, 1) else if (gcat == "Energy-MGCs") sample(10, 1) else sample(4:15, 1)
  chosen <- sample(bact_top_to_bot, n_present)
  mat_df[chosen, j] <- runif(n_present, 0.2, 1.0)
}


hc <- hclust(dist(mat_df), method = "ward.D2")
N_b <- length(bact_top_to_bot)
tmp_tree <- ggtree(hc, layout = "rectangular", branch.length = "none")
td <- tmp_tree$data
tips <- td[td$isTip, ]
tips <- tips[order(-tips$y), ]
top_to_bot_ordered <- as.character(tips$label)

tree_panel <- tmp_tree +
  coord_cartesian(ylim = c(0.5, N_b + 0.5), expand = c(0, 0)) +
  theme_void() +
  theme(plot.margin = margin(0.2, 0.05, 0.2, 0.15, "cm"), plot.background = element_rect(fill = "white", color = NA))

y_vec <- N_b:1
p_names <- ggplot(data.frame(x = rep(0, N_b), y = y_vec, txt = top_to_bot_ordered)) +
  geom_text(aes(x = x, y = y, label = txt), hjust = 0, size = 2.45, fontface = "italic", color = "black") +
  scale_y_continuous(limits = c(0.5, N_b + 0.5), expand = c(0, 0)) +
  scale_x_continuous(limits = c(-0.1, 7.2), expand = c(0, 0)) +
  theme_void() +
  theme(plot.margin = margin(0.2, 0.05, 0.2, 0.12, "cm"), plot.background = element_rect(fill = "white", color = NA))

bar_df <- data.frame(y = y_vec, value = as.numeric(rowSums(mat_df != 0)[top_to_bot_ordered]))
p2 <- ggplot(bar_df) +
  geom_segment(aes(x = 0, xend = value, y = y, yend = y), color = "black", linewidth = 2.0, lineend = "butt") +
  labs(x = "Total number\nof pathways", y = NULL) +
  scale_x_continuous(position = "top", limits = c(0, 23), expand = expansion(mult = c(0, 0.05)), breaks = c(0, 5, 10, 15, 20)) +
  scale_y_continuous(limits = c(0.5, N_b + 0.5), expand = c(0, 0)) +
  theme_bw() +
  theme(axis.text.y = element_blank(), axis.ticks.y = element_blank(),
        axis.text.x.top = element_text(color = "black", size = 7.5, margin = margin(b = 2)),
        axis.title.x.top = element_text(color = "black", size = 8, face = "bold", lineheight = 1.05),
        axis.ticks.x.top = element_line(linewidth = 0.5), axis.ticks.x.bottom = element_blank(),
        axis.text.x.bottom = element_blank(),
        axis.line.x.top = element_line(color = "black", linewidth = 0.5), axis.line = element_blank(),
        panel.border = element_blank(), panel.grid = element_blank(),
        plot.margin = margin(0.2, 0.08, 0.2, 0.05, unit = "cm"),
        plot.background = element_rect(fill = "white", color = NA))

grp_levels <- c("SCFA", "SCFA_other", "Aliphatic_amines", "Aromatic", "npAA", "Other", "Energy-MGCs")
colm <- setNames(c("#55BF93", "#E9972A", "#205FA7", "#DD5AA3", "#F9CC13", "#91409A", "#111111"), grp_levels)
grp_labels <- c("SCFA", "SCFA_other", "Aliphatic amines", "Aromatic", "npAA", "Other", "Energy-MGCs")
df1 <- as.data.frame(mat_df) %>% rownames_to_column("Bacteria") %>% pivot_longer(-Bacteria) %>%
  filter(value > 0) %>%
  mutate(type = ifelse(value > 0.5, ">50% bacteria", "<=50% bacteria"),
         name = factor(name, levels = real_path_labels),
         group = factor(grp_for_col[match(as.character(name), real_path_labels)], levels = grp_levels),
         y = N_b + 1 - match(Bacteria, top_to_bot_ordered))
rect_df <- data.frame(name = real_path_labels, group = factor(grp_for_col, levels = grp_levels)) %>%
  mutate(idx = row_number()) %>% group_by(group) %>%
  summarise(xmin = min(idx) - 0.5, xmax = max(idx) + 0.5, .groups = "drop")

p1 <- ggplot(df1, aes(name, y, color = group, size = type)) +
  geom_rect(data = rect_df, aes(xmin = xmin, xmax = xmax, ymin = 0.5, ymax = N_b + 0.5, fill = group),
            inherit.aes = FALSE, alpha = 0.20, show.legend = FALSE) +
  geom_point(stroke = 0) +
  scale_color_manual(values = colm) +
  scale_fill_manual(values = colm) +
  scale_size_manual(values = c(">50% bacteria" = 3.8, "<=50% bacteria" = 2.1), name = NULL) +
  scale_x_discrete(position = "top", limits = real_path_labels, expand = c(0, 0)) +
  scale_y_continuous(limits = c(0.5, N_b + 0.5), expand = c(0, 0)) +
  labs(x = NULL, y = NULL) +
  theme_bw() +
  theme(axis.text.x.top = element_text(angle = 90, color = "black", hjust = 0, vjust = 0.5, size = 7.2, face = "bold"),
        axis.ticks = element_blank(), axis.text.y = element_blank(),
        panel.grid.major = element_line(color = "grey88", linewidth = 0.25),
        panel.border = element_rect(color = "grey70", linewidth = 0.4),
        legend.position = "none", plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.2, 0.15, 0.2, 0.05, unit = "cm"))

# Pure ggplot legends at top-left (2-col category grid + inline size legend, explicit aes everywhere)
leg_cat_df <- data.frame(
  x = c(1, 1, 1, 1, 8.5, 8.5, 8.5),
  y = c(4, 3, 2, 1, 4, 3, 2),
  txt = grp_labels,
  g = factor(grp_levels, levels = grp_levels)
)
p_leg_cat <- ggplot(leg_cat_df) +
  geom_tile(aes(x = x, y = y, fill = g), width = 0.8, height = 0.62, color = NA, show.legend = FALSE) +
  geom_text(aes(x = x + 0.65, y = y, label = txt), hjust = 0, size = 2.7, color = "black") +
  scale_fill_manual(values = colm) +
  scale_x_continuous(limits = c(0, 20), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 5), expand = c(0, 0)) +
  theme_void() + theme(plot.background = element_rect(fill = "white", color = NA))

leg_sz_df <- data.frame(x = c(1, 5.5, 10.6), y = c(3.6, 3.6, 3.6), txt = c(">50% bacteria", "<=50% bacteria", "Primary metabolism"),
                        kind = c("p", "p", "r"), s = c(4.2, 2.6, 0))
p_leg_sz <- ggplot(leg_sz_df) +
  geom_point(data = leg_sz_df[leg_sz_df$kind == "p", ], aes(x = x, y = y, size = s), shape = 16, color = "black") +
  geom_tile(data = leg_sz_df[leg_sz_df$kind == "r", ], aes(x = x, y = y), width = 0.9, height = 0.75, fill = "black") +
  geom_text(aes(x = x + 0.85, y = y, label = txt), hjust = 0, size = 2.7, color = "black") +
  scale_size_identity() +
  scale_x_continuous(limits = c(0, 21), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 5), expand = c(0, 0)) +
  theme_void() + theme(plot.background = element_rect(fill = "white", color = NA))

leg_row <- (p_leg_cat | p_leg_sz) + plot_layout(widths = c(1.15, 1.0))
main_row <- (tree_panel | p_names | p2 | p1) + plot_layout(widths = c(1.05, 1.35, 0.46, 4.4))
combined <- (leg_row / main_row) + plot_layout(heights = c(0.13, 1.0)) +
  plot_annotation(theme = theme(plot.background = element_rect(fill = "white", color = NA)))
print(combined)