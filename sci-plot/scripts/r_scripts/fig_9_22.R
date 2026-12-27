# @figsize 9.2 7.4
suppressPackageStartupMessages({library(tidyverse); library(ggtree); library(aplot); library(MetBrewer); library(patchwork)})
if (!exists("is.waive", mode = "function")) is.waive <- function(x) inherits(x, "waiver")
set.seed(22)
phyla <- c("Acidobacteria", "Actinobacteria", "Alphaproteobacteria", "Bacteroidetes", "Betaproteobacteria",
           "Deltaproteobacteria", "Firmicutes", "Gammaproteobacteria", "Nitrospirae", "Other",
           "Planctomycetes", "Verrucomicrobia")
s_p <- paste0("Perithecium", 1:13)
s_s <- paste0("Straw", 1:13)
samples <- c(s_p, s_s)
grp_lab <- c(rep("Perithecium", 13), rep("Straw", 13))
# Create cluster-correlated abundance profiles so Perithecium & Straw mix into groups like book dendrogram
mat <- matrix(0, nrow = 26, ncol = 12)
for (i in 1:26) {
  base_p <- c(14, 6, 32, 14, 5, 8, 10, 6, 2, 2, 1, 1)
  if (grp_lab[i] == "Straw") base_p <- c(18, 5, 40, 10, 4, 6, 8, 5, 2, 1, 1, 1)
  # Add sub-cluster offsets to create two main clades with mixed tips
  if (i %% 3 == 0) base_p <- base_p * c(1.5, 1, 0.8, 1.4, 1, 1, 0.9, 1.2, 1, 1, 1, 1)
  v <- base_p * runif(12, 0.7, 1.3)
  mat[i, ] <- v / sum(v)
}
colnames(mat) <- phyla; rownames(mat) <- samples
hc <- hclust(dist(mat))
tree <- ggtree(hc, layout = "rectangular", branch.length = "none")
leaf_ord <- tree$data$label[order(tree$data$y)]
# In ggtree rectangular branch.length="none", top leaf corresponds to smallest y or largest y? Extract labels sorted by y descending:
ord_df <- tree$data %>% filter(isTip) %>% arrange(desc(y))
leaf_names <- as.character(ord_df$label)
# Note: ggtree tip labels may include node labels if not filtered by isTip
is_tip_idx <- which(!is.na(ord_df$node) & ord_df$isTip == TRUE)
leaf_names <- as.character(ord_df$label[ord_df$isTip])

group_df <- data.frame(label = leaf_names, Group = ifelse(leaf_names %in% s_p, "Perithecium", "Straw"), stringsAsFactors = FALSE)
tp <- tree %<+% group_df +
  geom_tippoint(aes(fill = Group, color = Group, shape = Group), size = 3) +
  theme(legend.position = "none", plot.margin = margin(0.5, 0, 0.5, 0.3, "cm")) +
  scale_fill_manual(values = c("Perithecium" = "#7294D4", "Straw" = "#00A08A")) +
  scale_color_manual(values = c("Perithecium" = "#7294D4", "Straw" = "#00A08A")) +
  xlim(NA, max(tree$data$x) + 7) +
  theme_tree2() + theme(axis.line = element_blank(), axis.text = element_blank(), axis.ticks = element_blank(), axis.title = element_blank(), panel.grid = element_blank(), legend.position = "none")
# Use ggtree tip labels geom directly via ggtree label size small
tp <- tp + geom_tiplab(size = 2.6, offset = 0.4, color = "black", show.legend = FALSE)

long_mat <- as.data.frame(mat[leaf_names, , drop = FALSE]) %>%
  rownames_to_column(var = "id") %>%
  pivot_longer(-id, names_to = "Phylum", values_to = "Abundance") %>%
  mutate(Group = ifelse(id %in% s_p, "Perithecium", "Straw"),
         id = factor(id, levels = rev(leaf_names)),
         Phylum = factor(Phylum, levels = phyla))
y_axis_colors <- ifelse(rev(leaf_names) %in% s_p, "#7294D4", "#00A08A")
# Match y_axis_colors order to levels(long_mat$id): levels are rev(leaf_names), first level at bottom -> color vector matches levels order
p1 <- long_mat %>% ggplot(aes(Abundance, id, fill = Phylum)) +
  geom_bar(stat = "identity", position = "fill", width = 0.96, color = "black", linewidth = 0.18) +
  labs(x = NULL, y = NULL) +
  theme_classic() +
  theme(axis.title = element_blank(), axis.ticks.y = element_blank(),
        axis.text.y = element_blank(),
        axis.text.x = element_text(color = "black", size = 9),
        legend.title = element_blank(), legend.key = element_blank(),
        legend.key.width = unit(0.5, "cm"), legend.key.height = unit(0.4, "cm"),
        plot.margin = margin(0.5, 0.5, 0.5, 0, unit = "cm"), panel.background = element_blank()) +
  scale_fill_manual(values = c("Acidobacteria"="#2B4C7E", "Actinobacteria"="#3E6496", "Alphaproteobacteria"="#6C93BE", "Bacteroidetes"="#8BB3D1", "Betaproteobacteria"="#C9D69B", "Deltaproteobacteria"="#E6D264", "Firmicutes"="#E9C46A", "Gammaproteobacteria"="#DBA24A", "Nitrospirae"="#C88A36", "Other"="#8A5224", "Planctomycetes"="#4E3126", "Verrucomicrobia"="#2B1D17"), breaks = phyla, limits = phyla) +
  scale_x_continuous(expand = c(0, 0), breaks = seq(0, 1, 0.25)) +
  scale_y_discrete(expand = c(0, 0))
pw <- wrap_plots(list(tp, p1), ncol = 2, widths = c(1.5, 2.2))
print(pw)
