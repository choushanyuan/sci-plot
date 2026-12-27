# @figsize 8.6 8.0
suppressPackageStartupMessages({library(tidyverse); library(ggtext); library(geomtextpath)})
set.seed(25)
# 84 genes around ring; values med_LFC between 0.4 and 5.6 with clusters of tall bars
gene_syms <- c("ARF6", "RNF13", "BRD2", "UBE2D3", "PSMC2", "BHLHE40", "AURKB", "UBE2C", "MRPL1B", "TGIF2",
               "SLC39A1", "CTSK", "NAP1L1", "NUDT3", "C17orf59", "PIP4K2C", "ARFIP2", "RBM3", "CSNK1A1", "RPL13",
               "COPS7B", "IDH1", "PKM", "LDHA", "ENO1", "TPI1", "PGK1", "GPI", "PFKP", "ALDOA", "GAPDH",
               "SRC", "ACTB", "CDK4", "CCND1", "MYC", "EGFR", "MET", "KRAS", "NRAS", "BRAF", "MAPK1",
               "MAPK3", "AKT1", "PIK3CA", "PTEN", "MTOR", "STAT3", "JAK2", "SRCIN1", "DEPDC1", "CDK1",
               "CCNB1", "BUB1", "PLK1", "KIF11", "TOP2A", "EZH2", "SUZ12", "EED", "DNMT1", "HDAC1",
               "HDAC2", "SIRT1", "PRKAA1", "STK11", "LKB1", "FOXO1", "FOXO3", "PPARG", "PPARA", "RXRA",
               "AR", "ESR1", "GR", "NR3C1", "SP1", "NFKB1", "RELA", "TP53", "RB1", "CDKN1A", "BAX")
n_g <- length(gene_syms)
med_lfc <- numeric(n_g)
for (i in seq_len(n_g)) {
  # Left-top cluster (indices 15..28) tall, right-top (80..84) tall, bottom moderate
  if (i >= 18 && i <= 30) med_lfc[i] <- runif(1, 3.2, 5.5)
  else if (i >= 78 && i <= 84) med_lfc[i] <- runif(1, 3.5, 5.8)
  else if (i >= 38 && i <= 48) med_lfc[i] <- runif(1, 0.6, 1.8)
  else med_lfc[i] <- runif(1, 1.2, 3.4)
}
types_raw <- sample(c("MGT1 high vs low", "MGT4 high vs low", "PNGT3 high vs low"), n_g, replace = TRUE, prob = c(0.2, 0.55, 0.25))
df <- data.frame(geneSymbol = gene_syms, med_LFC = med_lfc, type = types_raw, id = seq_len(n_g)) %>%
  mutate(type = case_match(type,
    "MGT1 high vs low" ~ "MGT#1<sup>-high</sup> vs MGT#1<sup>-low</sup>",
    "MGT4 high vs low" ~ "MGT#4<sup>-high</sup> vs MGT#4<sup>-low</sup>",
    "PNGT3 high vs low" ~ "PNG#T3<sup>-high</sup> vs PNG#T3<sup>-low</sup>",
    .default = type))
# Ensure factor levels align so MGT1 blue, MGT4 purple-grey, PNGT3 green as in book col
df$type <- factor(df$type, levels = c("MGT#1<sup>-high</sup> vs MGT#1<sup>-low</sup>",
                                      "MGT#4<sup>-high</sup> vs MGT#4<sup>-low</sup>",
                                      "PNG#T3<sup>-high</sup> vs PNG#T3<sup>-low</sup>"))
col <- c("#3E5C94", "#2B2B2B", "#1E3B70")
p <- ggplot(df) +
  annotate("segment", x = -Inf, xend = Inf, y = seq(0, 6, 2), yend = seq(0, 6, 2),
           color = "grey50", linewidth = 0.3, linetype = 6) +
  geom_bar(aes(x = id, y = med_LFC, fill = type, color = type), stat = "identity", linewidth = 0.4) +
  geom_textpath(aes(x = id, y = med_LFC, label = geneSymbol),
               angle = 90, hjust = -0.3, size = 2.6, vjust = 0.5, color = "black") +
  coord_polar() +
  scale_y_continuous(limits = c(-8, 6), expand = c(0, 0)) +
  geom_point(data = df, aes(x = id, y = med_LFC, size = med_LFC), shape = 19, color = "black") +
  scale_size_continuous(range = c(1, 4.5), breaks = c(2, 3, 4, 5)) +
  scale_x_continuous(expand = c(0, 0)) +
  scale_fill_manual(values = col, labels = levels(df$type), name = "comparison") +
  scale_color_manual(values = col, guide = "none") +
  guides(size = guide_legend(title = "med_LFC", nrow = 1, override.aes = list(shape = 19), order = 2),
         fill = guide_legend(title = "comparison", override.aes = list(size = 3), order = 1)) +
  labs(x = NULL, y = NULL) +
  theme(panel.background = element_blank(), plot.background = element_blank(),
        axis.text = element_blank(), axis.ticks = element_blank(),
        legend.text = element_markdown(size = 7, face = "bold"),
        legend.title = element_text(vjust = 0.5, hjust = 0.5, face = "bold", size = 8),
        legend.key = element_blank(), legend.position.inside = c(0.5, 0.5),
        legend.background = element_blank(), panel.grid.major = element_blank(), panel.grid.minor = element_blank(),
        plot.margin = margin(0, 0, 0, 0)) +
  annotate("label", x = 0.2, y = seq(0, 6, 2), label = seq(0, 6, 2),
           color = "black", size = 3, fill = NA, label.padding = unit(0.2, "lines"), label.size = 0)
print(p)
