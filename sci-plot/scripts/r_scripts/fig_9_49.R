# @figsize 9.4 8.4
suppressPackageStartupMessages({library(tidyverse); library(RColorBrewer); library(ggnewscale); library(geomtextpath)})
set.seed(49)
# Build ~125 TF members grouped into 8 TF families
fam_info <- list(
  list(fam = "bHLH", genes = c("MYOD1", "MYOG", "MYF5", "MYF6", "ASCL1", "ASCL2", "OLIG1", "OLIG2", "NEUROD1", "NEUROD2", "HAND1", "HAND2", "TWIST1", "TWIST2", "BHLHA15")),
  list(fam = "BZIP", genes = c("JUN", "JUNB", "JUND", "FOS", "FOSB", "FOSL1", "FOSL2", "ATF1", "ATF2", "ATF3", "ATF4", "ATF6", "CEBPA", "CEBPB", "CEBPE", "BACH1", "BACH2", "NFE2L2")),
  list(fam = "C2H2 ZF", genes = c("ZNF1", "ZNF2", "ZNF3", "ZNF4", "ZNF5", "ZNF6", "ZNF7", "ZNF8", "ZNF9", "ZNF10", "KLF1", "KLF2", "KLF3", "KLF4", "KLF5", "KLF6", "KLF9", "SP1", "SP3", "EGR1", "EGR2", "WT1", "YY1", "CTCF", "REST")),
  list(fam = "Homeodomain", genes = c("HOXA1", "HOXA2", "HOXA5", "HOXA9", "HOXB1", "HOXB4", "HOXB6", "HOXD4", "HOXD9", "HOXD10", "PAX1", "PAX3", "PAX6", "POU2F1", "POU5F1", "NKX2-1", "NKX3-1", "LHX2", "LHX3", "ISL1", "OTX2", "SIX1", "SIX3", "DLX1", "DLX2", "MSOX1")),
  list(fam = "Others", genes = c("ETV1", "ETV4", "ETS1", "ETS2", "ELK1", "ELK3", "FLI1", "ERG", "RUNX1", "RUNX2", "RUNX3", "SPI1", "SPIC", "ELF1", "ELF2", "ELF3")),
  list(fam = "Otx", genes = c("OTX1", "CRX", "RAX", "PITX1", "PITX2", "PITX3", "UNCX", "PHOX2A")),
  list(fam = "Rel", genes = c("RELA", "RELB", "REL", "NFKB1", "NFKB2", "NFATC1", "NFATC2", "NFAT5", "STAT1", "STAT3", "STAT5A", "IRF1", "IRF3", "IRF7", "IRF8")),
  list(fam = "T-box", genes = c("TBX1", "TBX2", "TBX3", "TBX4", "TBX5", "TBX6", "TBX15", "TBX18", "TBX19", "TBX20", "TBX21", "TBX22", "EOMES", "TBR1", "T"))
)
# Use book color style for families matching original legend: blue/teal/green/olive/pink/red/orange
fam_cols <- c("bHLH" = "#7BAFD4", "BZIP" = "#1F78B4", "C2H2 ZF" = "#8B9E3B", "Homeodomain" = "#2F4F2F",
              "Others" = "#F4C2C2", "Otx" = "#A61C3C", "Rel" = "#E87722", "T-box" = "#C44E2A")
# In original Fig 9.49, C2H2 ZF (olive green) covers large left arc; reorder along circle so C2H2 ZF occupies big continuous left block
ordered_fams <- c("C2H2 ZF", "bHLH", "BZIP", "Homeodomain", "Otx", "Rel", "T-box", "Others")
# Build member list
members <- list()
for (fn in ordered_fams) {
  gs <- fam_info[[which(sapply(fam_info, function(z) z$fam) == fn)]]$genes
  # Pad C2H2 ZF to more members to fill large left arc like book
  if (fn == "C2H2 ZF") {
    extra_g <- paste0("ZNF", 100:145)
    gs <- c(gs, extra_g)
  }
  for (g in gs) {
    cnt <- if (fn == "C2H2 ZF") sample(12:42, 1) else if (fn %in% c("Homeodomain", "Rel")) sample(8:32, 1) else sample(2:18, 1)
    # Highlight a few known genes with exact labels from book
    lbl <- paste0(g, "(", cnt, ")")
    members[[length(members) + 1]] <- data.frame(group = fn, label = lbl, counts = cnt, stringsAsFactors = FALSE)
  }
}
df2 <- do.call(rbind, members)
# Clean assignment of famous TF labels matching book figure
set_lbl_safe <- function(gene_str, new_lbl, cnt_new = NULL) {
  idx <- which(grepl(paste0("^", gene_str, "[(]"), df2$label))[1]
  if (!is.na(idx)) {
    df2$label[idx] <- new_lbl
    if (!is.null(cnt_new)) df2$counts[idx] <- cnt_new
  }
}
set_lbl_safe("EGR1", "EGR1(22)", 22)
set_lbl_safe("HOXB6", "HOXB6(4)", 4)
set_lbl_safe("HOXD4", "HOXD4(7)", 7)
set_lbl_safe("HOXB1", "HOXB1(18)", 18)
set_lbl_safe("HOXA9", "HOXC4(56)", 56)
set_lbl_safe("MYOD1", "NPAS4(1)", 1)
set_lbl_safe("JUNB", "MFAT5(3)", 3)
set_lbl_safe("EOMES", "EOMES(28)", 28)
set_lbl_safe("TBX2", "OTX2(20)", 20)
set_lbl_safe("TBX21", "BACH2(13)", 13)
set_lbl_safe("TBR1", "HSF5(2)", 2)
df2$group <- factor(df2$group, levels = c("C2H2 ZF", "bHLH", "BZIP", "Homeodomain", "Otx", "Rel", "T-box", "Others"))
N <- nrow(df2)
# Outer discrete factor id per member (in order) -> so id runs 1..N around circle
df2$n <- seq_len(N)
df2$id <- factor(df2$n, levels = as.character(seq_len(N)))
# Ring tiles inner 4 rows df1: mostly light grey/white with scattered red/blue squares (like book inner ring)
names4 <- c("D2", "D3", "D4", "D5")
df1_list <- list()
for (j in seq_len(N)) {
  for (nm in names4) {
    v <- sample(c("low", "mid", "high"), 1, prob = c(0.68, 0.24, 0.08))
    df1_list[[length(df1_list) + 1]] <- data.frame(id = factor(df2$n[j], levels = as.character(seq_len(N))), name = nm, value = v, stringsAsFactors = FALSE)
  }
}
df1 <- do.call(rbind, df1_list)
# Original book's inner ring fill scale (Set1 brewer with custom override) -> we use Set1 colors on 3 discrete levels
# To mimic mostly white inner ring with occasional red/blue, use named fill colors mapped via scale_fill_brewer type Set1 with alpha? Keep original book's exact Set1 scale:
p <- ggplot() +
  geom_tile(data = df1, aes(x = id, y = as.numeric(factor(name, levels = names4)), fill = value), color = "black", linewidth = 0.1, show.legend = FALSE) +
  scale_fill_manual(values = c("low" = "#F7F7F7", "mid" = "#B2182B", "high" = "#2166AC")) +
  new_scale_fill() +
  # Ring band for family groups at y=5.5
  geom_tile(data = df2, aes(x = id, y = 5.5, fill = group, color = group), linewidth = 0.1, show.legend = TRUE) +
  # Outer bars from ymin=6.5 to 6.5+scaled_counts
  geom_tile(data = df2, aes(x = id, y = 6.5 + counts / 13, height = counts / 6.5, fill = group), width = 0.88, color = NA, show.legend = FALSE) +
  scale_fill_manual(values = fam_cols, name = NULL) +
  # Curved outer text labels
  geom_textpath(data = df2, aes(x = id, y = 6.5 + counts / 6.5, label = label),
                size = 2.5, angle = 90, vjust = 0.6, hjust = -0.1, color = "black") +
  coord_radial(start = 0, end = 2 * pi, inner.radius = 0.38, clip = "off") +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0)) +
  theme_void() +
  theme(legend.position = "right", legend.background = element_blank(), legend.key = element_blank(),
        legend.key.height = unit(0.42, "cm"), legend.key.width = unit(0.42, "cm"),
        legend.text = element_text(size = 9, color = "black"), plot.margin = margin(0.3, 0.8, 0.3, 0.3, "cm"))
print(p)
