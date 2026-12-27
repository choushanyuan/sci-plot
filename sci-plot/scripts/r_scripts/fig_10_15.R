# @figsize 8.8 8.8
# @mode scratch

suppressPackageStartupMessages({library(circlize); library(ComplexHeatmap); library(grid)})
# Real hg19 chromosome lengths in bp
chr_names <- c(paste0("chr", 1:22), "chrX", "chrY")
chr_lens_bp <- c(249250621, 243199373, 198022430, 191154276, 180915260, 171115067, 159138663, 146364022,
                 141213431, 135534747, 135006516, 133851895, 115169878, 107349540, 102531392, 90354753,
                 81195210, 78077248, 59128983, 63025520, 48129895, 51304566, 155270560, 59373566)
names(chr_lens_bp) <- chr_names

draw_chrom_ideogram <- function(draw_name_track = TRUE) {
  circos.par(gap.after = c(rep(1.2, 23), 0), start.degree = 90,
             canvas.xlim = c(-1.32, 1.32), canvas.ylim = c(-1.32, 1.32), points.overflow.warning = FALSE, cell.padding = c(0, 0.5, 0, 0.5), track.margin = c(0.006, 0.006))
  circos.initialize(sectors = chr_names, xlim = cbind(rep(0, 24), chr_lens_bp))
  # Outer G-band-like alternating dark/light bands track
  set.seed(201)
  circos.track(ylim = c(0, 1), track.height = 0.032, bg.border = "black", bg.lwd = 0.6,
               panel.fun = function(x, y) {
    xl <- CELL_META$xlim
    # Simulate cytoband blocks with alternating stain intensities
    n_band <- 26
    brks <- sort(c(0, runif(n_band - 1, xl[1], xl[2]), xl[2]))
    shades <- sample(c("grey95", "grey82", "grey60", "grey35", "grey15", "white"), length(brks)-1, replace = TRUE)
    for (b in seq_len(length(brks)-1)) {
      circos.rect(brks[b], 0, brks[b+1], 1, col = shades[b], border = "grey60", lwd = 0.15)
    }
  })
  # Chromosome label track inside (book: white border track with chr1..chrY text)
  circos.track(ylim = c(0, 1), track.height = 0.035, bg.border = "white",
               panel.fun = function(x, y) {
    sector.name <- CELL_META$sector.index
    circos.text(CELL_META$xcenter, CELL_META$ycenter, sector.name, cex = 0.42,
                facing = "bending.inside", niceFacing = TRUE, adj = c(0.5, 0.5), col = "black")
  })
}

draw_chrom_ideogram()

gene_tbl <- tribble(
  ~chr, ~start, ~geneID,
  "chr2", 29446394, "SPOP",
  "chr2", 29480000, "PRCC",
  "chr2", 55073716, "EWSR1",
  "chr3", 101000000, "MIR22HG",
  "chr4", 18078900, "KIT",
  "chr5", 5527152, "ZNF827",
  "chr6", 41683978, "TFEB",
  "chr6", 120000000, "ESR1",
  "chr7", 18789600, "ABCB1",
  "chr8", 55552000, "KHSRP",
  "chr9", 133738000, "ABL1",
  "chr9", 50737800, "NOTCH1",
  "chr10", 89624200, "RET",
  "chr11", 65423096, "NEAT1",
  "chr11", 108222804, "ATM",
  "chr12", 25362892, "KRAS",
  "chr13", 32967800, "BRCA2",
  "chr14", 106000000, "AKT1",
  "chr15", 42375608, "B2M",
  "chr16", 29958900, "TATDN2",
  "chr17", 43044295, "BRCA1",
  "chr17", 59619680, "CLTC",
  "chr18", 58039800, "CCDC6",
  "chr19", 11000000, "MAP2K2",
  "chr20", 31100000, "SRC",
  "chr21", 37678894, "ERG",
  "chr22", 23607773, "BCR",
  "chr22", 29268009, "EWSR1",
  "chrX", 71561910, "USP9X",
  "chrX", 153000000, "FAM104B"
) %>% as.data.frame()
gene_tbl$end <- gene_tbl$start + 50000
bed <- gene_tbl %>% select(chr, start, end, geneID)
circos.genomicLabels(bed, labels.column = 4, side = "outside",
                     connection_height = 0.09, labels.side = "clockwise", cex = 0.52, line_col = "black")

# Fusion links: red (driver fusions) and green (#0B775E)
red_pairs <- list(
  c("chr22", 23607773, "chr9", 133738000),    # BCR-ABL1
  c("chr17", 59619680, "chr2", 29446394),    # CLTC-SP...
  c("chr11", 65423096, "chr6", 41683978),    # NEAT1-TFEB
  c("chr21", 37678894, "chr21", 39900000),   # TMPRSS2-ERG
  c("chr7", 5527152, "chr2", 55073716),      # EWSR1
  c("chr17", 59619680, "chr17", 42900000),   # CLTC...
  c("chr2", 29480000, "chr2", 29446394),
  c("chr19", 11000000, "chr1", 65400000),
  c("chr20", 31100000, "chr16", 29958900),
  c("chrX", 153000000, "chr22", 29268009),
  c("chr3", 101000000, "chr14", 106000000)
)
green_pairs <- list(
  c("chr6", 41683978, "chr17", 59619680),
  c("chr5", 5527152, "chr11", 108222804),
  c("chr12", 25362892, "chr17", 43044295),
  c("chr13", 32967800, "chr4", 18078900),
  c("chr15", 42375608, "chr18", 58039800),
  c("chr6", 120000000, "chr10", 89624200),
  c("chr8", 55552000, "chr20", 31100000),
  c("chrX", 71561910, "chr7", 18789600),
  c("chr1", 120000000, "chr22", 23607773)
)
draw_link_pair <- function(pp, col_hex) {
  for (p in pp) {
    df1 <- data.frame(chr = p[1], start = as.numeric(p[2]), end = as.numeric(p[2]) + 40000)
    df2 <- data.frame(chr = p[3], start = as.numeric(p[4]), end = as.numeric(p[4]) + 40000)
    circos.genomicLink(df1, df2, col = adjustcolor(col_hex, alpha.f = 0.85), border = col_hex, lwd = 0.7)
  }
}
draw_link_pair(red_pairs, "#262626")
draw_link_pair(green_pairs, "#525252")
circos.clear()
invisible(grDevices::dev.flush())