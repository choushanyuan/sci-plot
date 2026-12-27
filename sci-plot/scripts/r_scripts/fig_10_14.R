# @figsize 9.8 8.4
# @mode scratch

suppressPackageStartupMessages({library(tidyverse); library(circlize); library(MetBrewer); library(RColorBrewer); library(ComplexHeatmap); library(magrittr)})
orders15 <- c("Burkholderiales", "Rhizobiales", "Pseudomonadales", "Micrococcales", "Tistrellales",
              "Sphingomonadales", "Gemmatimonadales", "Solirubrobacterales", "Propionibacteriales",
              "Bacillales", "Xanthomonadales", "Streptomycetales", "Gaieliales", "Flavobacteriales", "Others")
concs <- c("Control", "100 mM", "200 mM", "300 mM")
set.seed(113)
# Keep each order sector comparable in angular width (~10-13 deg) while varying relative composition
w_mat <- matrix(runif(15*4, 0.4, 2.2), nrow = 15)
row_tot <- runif(15, 5.8, 8.2)
m_share <- w_mat / rowSums(w_mat) * row_tot
m_share <- m_share * 0.82 + matrix(c(0.28, 0.24, 0.27, 0.21), nrow = 15, ncol = 4, byrow = TRUE) * 7.0 * 0.18
rownames(m_share) <- orders15
colnames(m_share) <- concs
# Others sector moderate share so it doesn't swamp inner chords
m_share["Others", ] <- c(5.4, 4.1, 5.6, 3.8)

dfl <- expand.grid(Order = orders15, Conc = concs, stringsAsFactors = FALSE)
dfl$value <- as.vector(m_share)
colnames(dfl) <- c("from", "to", "value")
d <- dfl

# Rich vintage multi-palette (avoid 11 consecutive yellows of single VanGogh2 slice)
vg <- met.brewer("VanGogh2", n = 20)
mn <- met.brewer("Monet", n = 12)
eg <- met.brewer("Egypt", n = 12)
ord_cols_15 <- c("Burkholderiales" = "#243447", "Rhizobiales" = "#4A6572", "Pseudomonadales" = "#7A8B99",
  "Micrococcales" = "#1E242B", "Tistrellales" = "#2F3E3A", "Sphingomonadales" = "#5D7E8C",
  "Gemmatimonadales" = "#6E7258", "Solirubrobacterales" = "#8C8276", "Propionibacteriales" = "#4D5B70",
  "Bacillales" = "#171717", "Xanthomonadales" = "#2E3B2F", "Streptomycetales" = "#9CA6B0",
  "Gaieliales" = "#8A737C", "Flavobacteriales" = "#9A422E", "Others" = "#7FA6C2")
conc_cols <- c("Control" = "#9A2F1B", "100 mM" = "#D97B14", "200 mM" = "#E8B41C", "300 mM" = "#B8860B")
# Make top-right / left ring four concentration arcs match book: Control dark red-brown, 100 mM orange, 200 mM dark charcoal, 300 mM gold
conc_cols <- c("Control" = "#8F2D1E", "100 mM" = "#C96A18", "200 mM" = "#2B2B2B", "300 mM" = "#C9961A")
grid_col <- c(conc_cols, ord_cols_15)
names(grid_col) <- c(concs, orders15)

circos.clear()
gap_vec <- c(3.4, 3.4, 3.4, 3.4, rep(0.7, 15))
circos.par(canvas.xlim = c(-1.05, 1.55), canvas.ylim = c(-1.12, 1.12), start.degree = 78, gap.after = gap_vec)
chordDiagram(d, order = c(concs, orders15),
             link.sort = TRUE, link.decreasing = TRUE, transparency = 0.42,
             annotationTrack = c("grid"), grid.col = grid_col,
             annotationTrackHeight = mm_h(c(5)),
             preAllocateTracks = list(track.height = 0.01))

circos.track(track.index = 2, panel.fun = function(x, y) {
  sn_index <- as.character(CELL_META$sector.index)
  if (sn_index %in% concs) {
    circos.text(mean(CELL_META$xlim), 0.79, sn_index, col = "black", facing = "clockwise",
                font = 2, cex = 0.82, adj = c(0.5, 0.5), niceFacing = TRUE)
  }
}, bg.border = NA, track.height = 0.11)

col_values <- ord_cols_15[orders15]
graphics_list <- lapply(seq_along(col_values), function(i) {
  force(i)
  function(x, y, w, h) grid.points(x, y, gp = gpar(col = col_values[i], fill = col_values[i], pch = 21), pch = 16)
})
lgd <- ComplexHeatmap::Legend(labels = names(col_values),
                              graphics = graphics_list,
                              row_gap = unit(2.2, "mm"), title = NULL, labels_gp = gpar(fontsize = 8))
ComplexHeatmap::draw(lgd, x = unit(0.79, "npc"), y = unit(0.5, "npc"), just = c("left", "center"))
invisible(grDevices::dev.flush())