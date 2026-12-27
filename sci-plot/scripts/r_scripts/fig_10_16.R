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
set.seed(216)
pos_vec <- c(
  "chr14",104769349, "chr11",108222804, "chr17",43044295, "chr6",36676460,
  "chr2",29446394, "chr7",55073716, "chr1",65423096, "chr5",5527152,
  "chr19",11000000, "chr19",40000000, "chr17",59619680, "chr22",29268009,
  "chr3",101000000, "chr4",18078900, "chr9",133738000, "chr11",118000000,
  "chr12",25362892, "chrX",71561910, "chr21",37678894, "chr18",58039800,
  "chr13",32967800, "chr8",55552000, "chr15",42375608, "chr16",29958900
)
midx <- matrix(pos_vec, ncol = 2, byrow = TRUE)
chr_v <- midx[,1]; st_v <- as.numeric(midx[,2])
exp_mat <- matrix(runif(length(chr_v)*4, -1, 1), nrow = length(chr_v), ncol = 4)
bed_exp <- data.frame(chr = chr_v, start = st_v, end = st_v + 150000, exp_1 = exp_mat[,1], exp_2 = exp_mat[,2], exp_3 = exp_mat[,3], exp_4 = exp_mat[,4], check.names = FALSE)

col_fun <- circlize::colorRamp2(c(-1, -0.5, 0, 0.5, 1), c("#3A0D3F", "#6E4B78", "#2B2B2B", "#4A8F68", "#0B3B1E"))
circos.genomicHeatmap(bed_exp, col = col_fun, side = "inside", heatmap_height = 0.25,
                      connection_height = mm_h(5), border = "white", numeric.column = 4:7)
gene25 <- c("MTOR","SFPO","PRCC","KAT2B","PPARG","FOXF1","PARP14","EIF4A2","RCHY1","MATR3","CDKN1A","TFEB","ESR1",
            "ACTB","PTPN12","CDKN2A","VCP","PTGS1","MAPK8","SIRT3","NEAT1","ATM","MDM2","HSP90AA1","AKT1")
gene25 <- gene25[1:length(chr_v)]
bed_g25 <- data.frame(chr = chr_v, start = st_v, end = st_v + 100000, gene = gene25)
circos.genomicLabels(bed_g25, labels.column = 4, side = "outside", connection_height = 0.08,
                     labels.side = "clockwise", cex = 0.50, line_col = "black", font = 2)

# Pure grid vector expression colorbar in the center (0 padding issues, crisp vector)
cb_vals <- seq(-1, 1, length.out = 40)
cb_cols <- col_fun(cb_vals)
bx0 <- 0.5 - 0.13; bw_tot <- 0.26; by0 <- 0.49; bh <- 0.022
for (k in seq_along(cb_cols)) {
  grid::grid.rect(x = bx0 + (k - 1) * bw_tot / 40 + bw_tot / 80, y = by0, width = bw_tot / 40 + 0.0005, height = bh,
                  gp = grid::gpar(fill = cb_cols[k], col = NA))
}
grid::grid.rect(x = 0.5, y = by0, width = bw_tot, height = bh, gp = grid::gpar(fill = NA, col = "black", lwd = 0.6))
grid::grid.text("expression", x = 0.5, y = by0 + 0.042, gp = grid::gpar(col = "black", fontsize = 10, fontface = "bold"))
tick_vals <- c(-1, -0.5, 0, 0.5, 1)
for (tv in tick_vals) {
  tx <- bx0 + (tv + 1) / 2 * bw_tot
  grid::grid.segments(tx, by0 - bh / 2 - 0.004, tx, by0 - bh / 2, gp = grid::gpar(col = "black", lwd = 0.6))
  grid::grid.text(as.character(tv), x = tx, y = by0 - bh / 2 - 0.018, gp = grid::gpar(col = "black", fontsize = 8))
}
circos.clear()
invisible(grDevices::dev.flush())