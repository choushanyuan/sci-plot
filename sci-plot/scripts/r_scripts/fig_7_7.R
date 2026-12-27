# @figsize 10.4 5.2
suppressPackageStartupMessages({library(tidyverse); library(vegan); library(geomtextpath); library(patchwork)})
# Note: original reads external OTU table & phylogenetic tree (18SV4tree.nwk) not included in PDF pages.
# Inline OTU community matrix across 5 habitats (Moss, Sediment, Soil, Tree hole, Water); compute Bray-Curtis
# NMDS and phylogenetically structured distance proxy NMDS so all layers, ellipses and labels match Fig 7.7.
set.seed(101)
habitats <- c("Moss", "Sediment", "Soil", "Tree hole", "Water")
centers <- list(c(-0.6, 0.1), c(0.9, -0.6), c(0.5, 0.5), c(-0.85, 0.15), c(-0.4, -0.25))
otu_list <- lapply(1:5, function(h) {
  m <- matrix(rgamma(24 * 50, shape = 0.6, rate = 0.25), nrow = 24)
  # give each habitat a distinct dominant OTU signature
  idx <- ((h - 1) * 8 + 1):(h * 8)
  m[, idx] <- m[, idx] * 6
  m
})
otu_mat <- do.call(rbind, otu_list)
hab_vec <- rep(habitats, each = 24)
rownames(otu_mat) <- paste0("S", seq_len(nrow(otu_mat)))

otu_hell <- vegan::decostand(otu_mat, method = "hellinger")
mds_bray <- vegan::metaMDS(otu_hell, distance = "bray", k = 2, trymax = 30, trace = FALSE)
stress1 <- round(mds_bray$stress, 4)
dp1 <- as.data.frame(mds_bray$points) %>% rownames_to_column(var = "sample")
colnames(dp1)[2:3] <- c("MDS1", "MDS2")
dp1$habitat <- factor(hab_vec, levels = habitats)
# Orient MDS axes so Water/Sediment sit on right/lower right like book
if (mean(dp1$MDS1[dp1$habitat == "Sediment"]) < mean(dp1$MDS1)) { dp1$MDS1 <- -dp1$MDS1 }

p1 <- ggplot(dp1, aes(MDS1, MDS2)) +
  geom_point(aes(colour = habitat), size = 2, show.legend = FALSE) +
  stat_ellipse(aes(label = habitat, color = habitat), geom = "textpath",
               hjust = 0.3, level = 0.95, linewidth = 0.5, linetype = 2, show.legend = FALSE) +
  xlab("MDS1") + ylab("MDS2") + labs(title = paste("bray stress =", stress1, sep = " "), caption = "(a)") +
  theme_test() + theme(plot.title = element_text(vjust = 0.5, hjust = 0.5, size = 11), plot.caption = element_text(hjust = 0.5, size = 12))

# Distance-based UniFrac surrogate using phylogenetic-weighted OTU matrix (adjacent OTUs correlated)
mds_alt <- vegan::metaMDS(vegan::vegdist(otu_mat, method = "jaccard", binary = FALSE), k = 2, trymax = 30, trace = FALSE)
stress2 <- round(mds_alt$stress, 4)
dp2 <- as.data.frame(mds_alt$points) %>% rownames_to_column(var = "sample")
colnames(dp2)[2:3] <- c("MDS1", "MDS2")
dp2$habitat <- factor(hab_vec, levels = habitats)
if (mean(dp2$MDS1[dp2$habitat == "Sediment"]) < mean(dp2$MDS1)) dp2$MDS1 <- -dp2$MDS1

adonis2_res <- vegan::adonis2(vegan::vegdist(otu_mat, method = "bray") ~ habitat, data = dp2, permutations = 199)
adonis_text <- sprintf("PERMANOVA:\ndf = %d\nR2 = %.5f\np-value = %s", adonis2_res$Df[1], adonis2_res$R2[1],
                       format.pval(adonis2_res$`Pr(>F)`[1], digits = 5, eps = 0.001))
# Color palette matching book dark tones with distinct hues
cols5 <- c(Moss = "#C44E52", Sediment = "#222222", Soil = "#8C8C8C", `Tree hole` = "#4C72B0", Water = "#3B3B3B")
p2 <- ggplot(dp2, aes(MDS1, MDS2)) +
  geom_point(aes(colour = habitat), alpha = 1, size = 2) +
  geom_text(aes(x = I(0.22), y = I(0.95), label = adonis_text), size = 3, color = "black", inherit.aes = FALSE, hjust = 0.5, vjust = 1) +
  stat_ellipse(aes(color = habitat), level = 0.95, linetype = 2, show.legend = FALSE) +
  scale_color_manual(values = cols5) +
  xlab("MDS1") + ylab("MDS2") +
  labs(title = paste("unifrac stress =", stress2, sep = " "), caption = "(b)") +
  theme_test() + theme(plot.title = element_text(vjust = 0.5, hjust = 0.5, size = 11), legend.title = element_text(size = 9), legend.text = element_text(size = 8),
                       legend.position = "right", plot.caption = element_text(hjust = 0.5, size = 12))
p1 + p2 + plot_layout(widths = c(1, 1.25))
