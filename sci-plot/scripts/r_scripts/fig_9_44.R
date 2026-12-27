# @figsize 10.6 6.4
# @mode scratch
suppressPackageStartupMessages({library(tidyverse); library(pheatmap); library(grid)})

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

df <- make_heat1_wide(30)
mat <- df %>% column_to_rownames(var = "sample.ID") %>% select(where(is.numeric)) %>% as.matrix()
# Use standard R pheatmap palette (blue-white-yellow-orange-red) matching original Fig 9.44
p <- pheatmap(mat, scale = "column", cluster_row = TRUE, cluster_col = TRUE,
              border_color = NA, fontsize = 8, cellwidth = 15, cellheight = 12,
              display_numbers = FALSE, fontsize_number = 10, number_color = "white",
              silent = TRUE)
grid.newpage()
grid.draw(p$gtable)
