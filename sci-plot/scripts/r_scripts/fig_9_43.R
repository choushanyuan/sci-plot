# @figsize 10.4 6.4
suppressPackageStartupMessages({library(tidyverse); library(ggtree); library(aplot); library(MetBrewer); library(ape)})
if (!exists("is.waive", mode = "function")) is.waive <- function(x) inherits(x, "waiver")

make_heat1_wide <- function(n_genes = 47) {
  set.seed(40)
  s_bottom_to_top <- c("WCM010_M1", "WCM010_M2", "WCM010_M3", "WCM010_P", "WCM031_M1",
                       "WCM031_M2", "WCM053_M", "WCM054_P1", "WCM056_P", "WCM068_M2",
                       "WCM068_M1", "WCM068_P", "WCM075_P", "WCM078_M1", "WCM079_M",
                       "WCM085_M", "WCM085_P")
  genes47 <- c("ADIRF", "AHNAK2", "ALOX5AP", "BHMT", "CAPN5", "CD14", "CDK6", "CHST15", "CYP2J2", "CYP4B1",
               "EMP3", "FAM174B", "FAP", "FBP1", "GAREM", "GATA3", "GDPD3", "GLIPR1", "GPD1L", "HMGCS2",
               "MSN", "MT1X", "MT2A", "PALD1", "PDGFC", "PLEKHG6", "PPARG", "PPFIBP2", "PRKCDBP", "PRRX1",
               "RAB15", "RNF128", "SCNN1B", "SCNN1G", "SEMA5A", "SLC27A2", "SLC9A2", "SPINK1", "TBX2", "TMEM97",
               "TMPRSS2", "TOX3", "TRAK1", "TUBB6", "UPK1A", "UPK2", "VGLL1")
  genes47 <- genes47[seq_len(min(n_genes, length(genes47)))]
  ng <- length(genes47)
  m <- matrix(rnorm(17 * ng, mean = 10, sd = 3.5), nrow = 17, ncol = ng)
  # Basal group: bottom 5 samples higher in cols 1:14 (Basal markers)
  for (i in 1:5) m[i, 1:14] <- m[i, 1:14] + runif(14, 8, 22)
  # Luminal group: upper samples high in luminal markers (15:ng), patchy blocks
  for (i in 6:17) m[i, 15:ng] <- m[i, 15:ng] + runif(ng - 14, 2, 14)
  # Some sporadic bright outliers to give scattered blue squares after scale()
  for (k in 1:45) m[sample(1:17, 1), sample(1:ng, 1)] <- m[sample(1:17, 1), sample(1:ng, 1)] + runif(1, 8, 18)
  colnames(m) <- genes47
  df <- as.data.frame(m, check.names = FALSE)
  df <- cbind(`sample.ID` = s_bottom_to_top, df)
  df$`Primary Metastasis` <- ifelse(seq_len(17) <= 5, "P", "M")
  df$`UNC classification` <- ifelse(seq_len(17) <= 5, "Basal", "Luminal")
  df$`Consensus classification` <- c(rep("Stroma-rich", 3), rep("Ba/Sq", 2), rep("LumP", 6), rep("LumU", 6))
  df$`case.ID` <- paste0("CASE_", seq_len(17))
  as_tibble(df)
}

df1 <- make_heat1_wide(47)
dfl <- df1 %>% select(`sample.ID`, where(is.numeric)) %>% select(1:31) %>%
  column_to_rownames(var = "sample.ID")
dfl <- as.data.frame(scale(dfl))
# Row order bottom->top: ggtree rectangular y ascending from bottom
hr <- hclust(dist(dfl, method = "euclidean"), method = "complete")
hr2 <- ggtree(hr, layout = "rectangular", branch.length = "none") +
  geom_tiplab(size = 2.6, offset = 0.3) +
  theme(plot.margin = margin(0, 0, 0, 0)) + xlim(NA, max(hc_x <- ggtree(hr)$data$x) + 8)
hc <- hclust(dist(t(dfl), method = "euclidean"), method = "complete")
hc2 <- ggtree(hc, layout = "rectangular", branch.length = "none") + layout_dendrogram()

# Reorder matrix to match hclust leaf order and build heatmap
hr_ord <- hr$labels[hr$order]
hc_ord <- hc$labels[hc$order]
# In ggtree, y position for tip labels: extract directly from hr2$data to be exact
tip_y_hr <- hr2$data %>% filter(isTip) %>% arrange(y)
row_labels_bottom_to_top <- as.character(tip_y_hr$label)
# ggtree top of tree has largest y -> bottom of heatmap should have smallest y (bottom-up order = row_labels_bottom_to_top)
mat_hm <- dfl[row_labels_bottom_to_top, , drop = FALSE]
# Column order for dendrogram at top: hc2 leaves left-to-right = arrange by x ascending
tip_x_hc <- hc2$data %>% filter(isTip) %>% arrange(x)
col_labels_left_to_right <- as.character(tip_x_hc$label)
# Align rows/cols of matrix and melt to long with explicit factor levels
mat_hm2 <- mat_hm[, col_labels_left_to_right, drop = FALSE]
hm_long <- as.data.frame(mat_hm2) %>% rownames_to_column(var = "sample") %>% pivot_longer(-sample, names_to = "name", values_to = "value")
hm_long$sample <- factor(hm_long$sample, levels = row_labels_bottom_to_top)
hm_long$name <- factor(hm_long$name, levels = col_labels_left_to_right)

p_heat <- ggplot(hm_long, aes(x = name, y = sample, fill = value)) +
  geom_tile(color = "black", linewidth = 0.35) +
  scale_fill_gradientn(colors = met.brewer("Cassatt1"), na.value = NA) +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0)) +
  labs(x = NULL, y = NULL) +
  theme_bw() +
  theme(axis.text.x = element_text(color = "black", angle = 45, vjust = 1, hjust = 1, size = 7),
        axis.text.y = element_text(color = "black", size = 7, hjust = 1),
        panel.grid = element_blank(), panel.border = element_blank(), axis.ticks = element_blank(),
        legend.key.height = unit(1.2, "cm"), legend.key.width = unit(0.35, "cm"), legend.title = element_blank())

# Compose top dendrogram, row dendrogram, and heatmap with patchwork (exact alignment via plot_layout design)
# Ensure hr2 axis/labels sit directly adjacent to p_heat rows:
hr2_clean <- ggtree(hr, layout = "rectangular", branch.length = "none") +
  geom_tiplab(size = 2.5, offset = 0.3, color = "black") +
  theme_void() + theme(plot.margin = margin(0, 0, 0, 0), legend.position = "none") +
  coord_cartesian(clip = "off")
hc2_clean <- ggtree(hc, layout = "rectangular", branch.length = "none") + layout_dendrogram() +
  theme_void() + theme(plot.margin = margin(0, 0, 0, 0))
p_heat2 <- p_heat + theme(axis.text.y = element_blank(), axis.ticks.y = element_blank()) + coord_cartesian(clip = "off")
out <- wrap_plots(list(hc2_clean, plot_spacer(), hr2_clean, p_heat2), ncol = 2, nrow = 2, widths = c(1.5, 4.5), heights = c(1.2, 4.8)) +
  plot_annotation(theme = theme(plot.background = element_rect(fill = "white", color = NA)))
print(out)
