# @figsize 9.0 8.2
suppressPackageStartupMessages({library(tidyverse); library(MetBrewer); library(geomtextpath)})
set.seed(48)
genes <- c("VGLL1", "UPK2", "UPK1A", "TRAK1", "TOX3", "TMPRSS2", "TMEM97", "TBX2", "SPINK1", "SEMA5A",
           "SLC9A2", "SLC27A2", "SCNN1G", "RAB15", "RNF128", "PPFIBP2", "PRRX1", "PRKCDBP", "PLEKHG6",
           "PPARG", "PDGFC", "PALD1", "MT2A", "MT1X", "MSN", "HMGCS2", "GPD1L", "GATA3", "GAREM", "FBP1",
           "FAP", "FAM174B", "EMP3", "CYP4B1", "CYP2J2", "CD14", "CAPN5", "BHMT", "ADIRF")
samples <- c("WCM085_P", "WCM085_M", "WCM068_P", "WCM053_M", "WCM031_M2")
grid_d <- expand.grid(sample = samples, gene = genes, stringsAsFactors = FALSE)
grid_d$value <- runif(nrow(grid_d), 0.2, 8.0)
grid_d$log_val <- log(grid_d$value + 1)
df <- grid_d %>% rename(`log(FPKM+1)` = log_val) %>% mutate(sample = factor(sample, levels = rev(samples)))
# book: df$gene <- factor(df$gene, levels = unique(df$gene) %>% rev()) with x=gene, y=sample
df$gene <- factor(df$gene, levels = rev(genes))
p <- df %>% ggplot(aes(y = sample, x = gene)) +
  geom_tile(color = "black", aes(fill = `log(FPKM+1)`), linewidth = 0.25) +
  scale_fill_gradientn(colors = met.brewer("Hiroshige"), na.value = NA) +
  labs(x = NULL, y = NULL) +
  coord_radial(start = 0, end = 1.5 * pi, inner.radius = 0.6, clip = "off") +
  geom_textpath(aes(label = gene, y = 6), size = 2.8, parse = FALSE, angle = 90, vjust = 0.5, hjust = 0, color = "black", fontface = "bold") +
  geom_textpath(aes(label = round(`log(FPKM+1)`, digits = 2)), size = 2, color = "black") +
  guides(fill = guide_colorbar(position = "inside", barheight = unit(0.5, "cm"), barwidth = unit(5, "cm"),
                               title.position = "top", title.hjust = 0.5)) +
  theme(axis.text.x = element_blank(),
        axis.text.y = element_text(color = "black", size = 7, hjust = 0),
        plot.background = element_blank(), panel.background = element_blank(),
        axis.ticks = element_blank(), legend.direction = "horizontal",
        legend.title.position = "top", legend.title = element_text(hjust = 0.5, size = 11, face = "bold"),
        legend.background = element_blank(), legend.position.inside = c(0.5, 0.5),
        legend.text = element_text(size = 7)) +
  labs(fill = "log(FPKM+1)") +
  theme(legend.title = element_blank(), legend.position = "inside", legend.position.inside = c(0.5, 0.5)) +
  # Title label above internal colorbar via annotate
  annotate("text", x = 20, y = 2.5, label = "log(FPKM+1)", fontface = "bold", size = 4)
print(p)
