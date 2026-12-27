# @figsize 8.0 8.0
# @mode scratch
suppressPackageStartupMessages({library(circlize); library(MetBrewer)})
set.seed(999)
mat <- matrix(sample(18, 18), 3, 6)
rownames(mat) <- paste0("S", 1:3)
colnames(mat) <- paste0("E", 1:6)
circos.clear()
grid_col_12 <- c("S2" = "#B8331A", "S1" = "#D9700E", "S3" = "#5D7452", "E4" = "#4B6E8C", "E1" = "#E9A00E",
                 "E5" = "#8C9B6E", "E2" = "#7A5064", "E6" = "#A4BCC3", "E3" = "#454B87")
# Blend exact MetBrewer VanGogh2 / Monet / Egypt hues so palette matches original paper chord colors
vg <- met.brewer("VanGogh2", n = 20)
mn <- met.brewer("Monet", n = 12)
eg <- met.brewer("Egypt", n = 12)
pal_mix <- c(vg[1], vg[5], mn[1], eg[4], vg[9], mn[5], eg[5], mn[9], vg[20])
names(pal_mix) <- c("S2", "S1", "S3", "E4", "E1", "E5", "E2", "E6", "E3")
grid_col_12 <- pal_mix
circos.par(start.degree = 90, gap.after = 4, canvas.xlim = c(-1.12, 1.12), canvas.ylim = c(-1.12, 1.12))
chordDiagram(mat, order = c("S2", "S1", "S3", "E4", "E1", "E5", "E2", "E6", "E3"),
             grid.col = grid_col_12,
             link.border = NA,
             annotationTrack = c("grid", "name"),
             annotationTrackHeight = c(0.045, 0.065),
             transparency = 0.28, link.sort = TRUE, link.decreasing = TRUE,
             preAllocateTracks = NULL)
circos.clear()
invisible(grDevices::dev.flush())
