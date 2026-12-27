# @figsize 11.4 5.8
suppressPackageStartupMessages({library(tidyverse); library(MetBrewer); library(magrittr)})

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

df <- make_heat1_wide(47)
df1 <- df %>% select(`sample.ID`, where(is.numeric)) %>%
  column_to_rownames(var = "sample.ID") %>%
  scale() %>% as.data.frame() %>%
  rownames_to_column(var = "sample") %>%
  pivot_longer(-sample)
s_ord <- df$`sample.ID`
df1$sample <- factor(df1$sample, levels = s_ord)
gene_levels <- colnames(df)[seq(2, 48)]
# Use numeric x via factor so annotate numeric x positions (0.5..47.5) work directly
p <- ggplot(df1, aes(y = sample, x = factor(name, levels = gene_levels))) +
  geom_tile(color = "black", aes(fill = value), linewidth = 0.4) +
  scale_fill_gradientn(colors = met.brewer("Cassatt1"), na.value = NA) +
  scale_x_discrete(limits = gene_levels, expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0)) +
  labs(x = NULL, y = NULL) +
  theme_bw() +
  theme(axis.text.x = element_text(color = "black", size = 7, angle = 60, vjust = 1, hjust = 1),
        axis.text.y = element_text(color = "black", size = 7, hjust = 1, margin = margin(r = 12)),
        plot.background = element_blank(), panel.background = element_blank(),
        panel.grid = element_blank(), axis.ticks = element_blank(),
        legend.text = element_text(color = "black"), legend.title = element_blank(),
        plot.margin = margin(1.0, 0.5, 0.5, 1.2, "cm"))

plot <- p +
  # Gene class annotation bars (x is discrete factor 1..47)
  annotate(geom = "rect", xmin = 0.5, xmax = 14.5, ymin = 17.5, ymax = 18.6, fill = "#7294D4", color = "black", linewidth = 0.3) +
  annotate(geom = "rect", xmin = 14.5, xmax = 47.5, ymin = 17.5, ymax = 18.6, fill = "skyblue", color = "black", linewidth = 0.3) +
  annotate(geom = "text", x = 7.5, y = 18.05, label = "Basal markers", size = 3.5, color = "black", fontface = "bold") +
  annotate(geom = "text", x = 31, y = 18.05, label = "Luminal markers", size = 3.5, color = "black", fontface = "bold") +
  # Sample group annotation bars on left (drawn in x<0.5 margin area)
  annotate(geom = "rect", xmin = -0.95, xmax = -0.45, ymin = 0.5, ymax = 5.5, fill = "#0B7751", alpha = 0.8) +
  annotate(geom = "rect", xmin = -0.95, xmax = -0.45, ymin = 5.5, ymax = 17.5, fill = "#046C9A", alpha = 0.8) +
  annotate(geom = "text", x = -0.7, y = 3, label = "Basal", size = 3, color = "black", angle = 90, fontface = "bold") +
  annotate(geom = "text", x = -0.7, y = 11.5, label = "Luminal", size = 3, color = "black", angle = 90, fontface = "bold")
print(plot)
