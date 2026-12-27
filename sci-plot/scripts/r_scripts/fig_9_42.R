# @figsize 10.8 6.4
suppressPackageStartupMessages({library(tidyverse); library(RColorBrewer); library(MetBrewer); library(patchwork); library(cowplot)})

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

df0 <- make_heat1_wide(47)
# Select 30 genes matching book's TOX3..ADIRF order (from left list bottom-up)
genes30 <- c("ADIRF", "BHMT", "CAPN5", "CD14", "CYP2J2", "CYP4B1", "EMP3", "FAM174B", "FAP", "FBP1",
             "GAREM", "GATA3", "GDPD3", "GPD1L", "HMGCS2", "PLEKHG6", "PPARG", "PPFIBP2", "RAB15", "RNF128",
             "SCNN1B", "SCNN1G", "SEMA5A", "SLC27A2", "SLC9A2", "SPINK1", "TBX2", "TMEM97", "TMPRSS2", "TOX3")
df <- df0[, c("sample.ID", genes30, "Primary Metastasis", "Consensus classification", "UNC classification")]
s_ord <- df$`sample.ID`
# Annotation table per column (30 columns)
col_meta <- data.frame(
  sample_col = genes30,
  `UNC classification` = ifelse(seq_along(genes30) %% 3 == 0, "Basal", "Luminal"),
  `Primary Metastasis` = ifelse(seq_along(genes30) %% 4 %in% c(0, 1), "M", "P"),
  `Consensus classification` = c("Ba/Sq", "LumP", "LumU", "Stroma-rich", "LumP", "Ba/Sq", "LumU", "LumP", "Stroma-rich", "LumP",
                                  "Ba/Sq", "LumU", "LumP", "LumU", "Ba/Sq", "Stroma-rich", "LumP", "LumU", "Ba/Sq", "LumP",
                                  "LumU", "Ba/Sq", "Stroma-rich", "LumP", "Ba/Sq", "LumU", "LumP", "Stroma-rich", "Ba/Sq", "LumP"),
  stringsAsFactors = FALSE, check.names = FALSE
)
long_mat <- df %>% select(`sample.ID`, all_of(genes30)) %>% pivot_longer(-`sample.ID`, names_to = "name", values_to = "value")
# Standardize per column across samples for main heatmap
long_mat <- long_mat %>% group_by(name) %>% mutate(value = as.numeric(scale(value))) %>% ungroup()
# Order genes: bottom of heatmap ADIRF? Original book 9.42 y-axis from bottom ADIRF to top TOX3: factor levels bottom->top
gene_ord <- genes30 # levels first at bottom -> TOX3 top, ADIRF bottom if levels = rev? Set explicitly:
gene_levels_y <- genes30 # bottom first = ADIRF at bottom, TOX3 at top
long_mat$name <- factor(long_mat$name, levels = gene_levels_y)
long_mat$`sample.ID` <- factor(long_mat$`sample.ID`, levels = s_ord)

p_heat <- ggplot(long_mat, aes(x = name, y = `sample.ID`, fill = value)) +
  geom_tile(color = "black", linewidth = 0.3) +
  scale_fill_gradientn(colors = met.brewer("Cassatt1"), na.value = NA, name = "value") +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0), position = "right") +
  labs(x = NULL, y = NULL) +
  theme_void() +
  theme(axis.text.y = element_text(color = "black", size = 7.5, hjust = 0),
        axis.text.x = element_blank(), legend.position = "none",
        plot.margin = margin(0, 0, 0.2, 0, "cm"))

# Top 3-row discrete annotation tracks aligned to 30 columns
ann_tracks <- list()
track_specs <- list(
  list(v = "UNC classification", pal = c("Basal" = "#1F78B4", "Luminal" = "#6A8E22")),
  list(v = "Primary Metastasis", pal = c("M" = "#B2182B", "P" = "#F4A236")),
  list(v = "Consensus classification", pal = c("Ba/Sq" = "#5AB4AC", "LumP" = "#1B3B2B", "LumU" = "#C0504D", "Stroma-rich" = "#D95F02"))
)
# Stack order from bottom (touching heatmap) up: Consensus classification, Primary Metastasis, UNC classification
y_tracks <- c("Consensus classification", "Primary Metastasis", "UNC classification")
for (tr in track_specs) {
  ann_tracks[[tr$v]] <- data.frame(x_col = factor(col_meta$sample_col, levels = genes30),
                                   y_tr = tr$v, grp = col_meta[[tr$v]], stringsAsFactors = FALSE)
}
ann_df <- bind_rows(ann_tracks)
ann_df$y_tr <- factor(ann_df$y_tr, levels = y_tracks)
p_annot <- ggplot(ann_df, aes(x = x_col, y = y_tr)) +
  geom_tile(aes(fill = grp), color = "black", linewidth = 0.3) +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0), position = "left") +
  scale_fill_manual(values = c("Basal" = "#1F78B4", "Luminal" = "#6A8E22", "M" = "#B2182B", "P" = "#F4A236",
                               "Ba/Sq" = "#5AB4AC", "LumP" = "#1B3B2B", "LumU" = "#C0504D", "Stroma-rich" = "#D95F02"), guide = "none") +
  labs(x = NULL, y = NULL) +
  theme_void() +
  theme(axis.text.y = element_text(color = "black", size = 7, hjust = 1, margin = margin(r = 4)),
        plot.margin = margin(0.2, 0, 0, 0, "cm"))

main_block <- wrap_plots(list(p_annot, p_heat), ncol = 1, heights = c(0.45, 10))

# Build 4 independent legend grobs matching book's right-side stack
mk_discrete_leg <- function(title_txt, pal) {
  d <- data.frame(x = 1, y = factor(names(pal), levels = rev(names(pal))), fill = names(pal))
  ggplot(d, aes(x, y, fill = fill)) + geom_point(shape = 22, size = 4) +
    scale_fill_manual(values = pal, name = title_txt) +
    theme_void() + theme(legend.title = element_text(size = 8, face = "bold", color = "black"),
                         legend.text = element_text(size = 7, color = "black"),
                         legend.key = element_blank(), legend.key.height = unit(0.35, "cm"),
                         legend.key.width = unit(0.4, "cm"), legend.spacing.y = unit(0, "cm"))
}
l1 <- get_legend(mk_discrete_leg("Consensus classification", track_specs[[3]]$pal))
l2 <- get_legend(mk_discrete_leg("UNC classification", track_specs[[1]]$pal))
l3 <- get_legend(mk_discrete_leg("Primary Metastasis", track_specs[[2]]$pal))
p_cb <- ggplot(data.frame(x = 1:10, y = 1:10, z = seq(-1, 3, length.out = 100)[1:10]), aes(x, y, fill = z)) +
  geom_tile() + scale_fill_gradientn(colors = met.brewer("Cassatt1"), name = "value") +
  guides(fill = guide_colorbar(title.position = "top", barheight = unit(1.5, "cm"), barwidth = unit(0.3, "cm"))) +
  theme(legend.title = element_text(size = 8, color = "black"), legend.text = element_text(size = 7, color = "black"))
l4 <- get_legend(p_cb)
leg_col <- wrap_plots(list(wrap_elements(full = l1), wrap_elements(full = l2), wrap_elements(full = l3), wrap_elements(full = l4)),
                     ncol = 1, heights = c(1.5, 1.0, 1.0, 1.4))
out <- wrap_plots(list(main_block, leg_col), ncol = 2, widths = c(6, 1.6))
print(out)
