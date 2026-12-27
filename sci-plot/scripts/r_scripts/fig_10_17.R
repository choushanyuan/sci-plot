# @figsize 8.8 8.8
# @mode scratch

# Pure vector reproduction of CCPlotR::cc_circos option B (arrows from ligands to receptors)
lig_spinous <- c("CXCL3","CXCL1","WNT5A","TGFA","TNF","SEMA3C","MIF","IL1RN","GRN","FAM3C","COPA","PTPRK",
                 "F2R","ANTXR1","NRG1","EFNB2","EFNA5","EFNA1","CXCL3","CCL5","CCL2","IL6","VEGFA","HBEGF",
                 "AREG","EREG","BTC","FGF2","IGF1","HGF","GDF15","INHBA","BMP2","BMP4","LTA","CSF2","CSF3","KITLG","SLIT2","SPP1")
lig_extra <- c("EFNB1") # near top between Spinous and Basal
rec_basal <- c("CXCR2","EPHA2","EPHA1","EPHB3","SORT1","CD74","CXADR","EGFR","HLA-C","TNFRSF1A","IL1R",
               "IL1R1","IL6R","EGFR","MET","FGFR1","TGFBR1","TNFRSF10B")
rec_supra <- c("CD74","CXADR") # right-upper blue arc genes (book Supraspinous small arc at top-right)

# Construct sector assignment and order around circle clockwise from 12 o'clock
# Match book: Spinous (dark teal) big left arc from ~8 o'clock to 12:30 CCW; Basal (orange) right-bottom big arc; Supraspinous (blue) short arc at top-right
sectors_info <- list(
  list(name = "Spinous", color = "#153E3C", genes = c(lig_spinous[1:20], lig_extra[1], lig_spinous[21:length(lig_spinous)])),
  list(name = "Supraspinous", color = "#4F81BD", genes = c("EFNB1","EFNA1")[-1]), # keep small or add genes below
  list(name = "Basal", color = "#E86A17", genes = c("CXCR2","EPHA2","EPHA1","EPHB3","SORT1","CD74","CXADR","EGFR","HLA-C","TNFRSF1A","IL1R","IL1R1","IL6R","MET","FGFR1","TGFBR1","TNFRSF10B","EFNB1"))
)
# Clean sectors (unique genes per sector, place lig_extra EFNB1 only once in Spinous, Supraspinous gets EPHA4/EPHB2 etc):
supra_genes <- c("EFNB1","EPHA4","EPHA3","SEMA4D","NTN1","SLIT1")
sectors_info <- list(
  list(name = "Spinous", color = "#153E3C", genes = unique(lig_spinous)),
  list(name = "Supraspinous", color = "#4F81BD", genes = supra_genes),
  list(name = "Basal", color = "#E86A17", genes = unique(rec_basal))
)

# Clockwise order: Basal from 12:15 going clockwise down right to 7:30, Spinous from 7:30 CCW? Use clockwise starting top (pi/2)
# Sequence clockwise: Basal (top-right + right + bottom) -> Spinous (left + top-left) -> Supraspinous (top small arc)
ordered_secs <- list(sectors_info[[3]], sectors_info[[2]], sectors_info[[1]]) # Basal, Supraspinous, Spinous
total_genes <- sum(sapply(ordered_secs, function(s) length(s$genes)))
gap_deg <- 1.6
avail_deg <- 360 - gap_deg * length(ordered_secs)

ang_start <- pi/2 # 12 o'clock, decreasing angle for clockwise
gene_pos <- list() # env for quick lookup by list of 1
gene_xy <- list()
sec_polys <- list()

cur_ang <- pi/2
for (s in ordered_secs) {
  n_g <- length(s$genes)
  span_rad <- (n_g / total_genes) * (avail_deg * pi / 180)
  a_begin <- cur_ang
  a_end <- cur_ang - span_rad # clockwise
  # Draw ring band polygon (outer r=0.97, inner r=0.88)
  ths <- seq(a_begin, a_end, length.out = 100)
  outer_pts <- cbind(0.97 * cos(ths), 0.97 * sin(ths))
  inner_pts <- cbind(0.88 * cos(rev(ths)), 0.88 * sin(rev(ths)))
  sec_polys[[length(sec_polys)+1]] <- list(mat = rbind(outer_pts, inner_pts), col = s$color)
  # Position each gene at center of its slot
  for (j in seq_along(s$genes)) {
    g_ang <- a_begin - ((j - 0.5) / n_g) * span_rad
    gene_pos[[s$genes[j]]] <- g_ang
    gene_xy[[length(gene_xy)+1]] <- data.frame(ang = g_ang, gene = s$genes[j], col = s$color, stringsAsFactors = FALSE)
  }
  cur_ang <- a_end - gap_deg * pi / 180
}

# Interactions (ligand from Spinous/Supraspinous -> receptor on Basal/Supraspinous)
# Deterministic monotonic pairing: ligands ordered along Spinous arc, receptors ordered along Basal/Supra arcs
sec_spin_genes <- sectors_info[[1]]$genes[sectors_info[[1]]$genes %in% names(gene_pos)]
sec_sup_genes <- sectors_info[[2]]$genes[sectors_info[[2]]$genes %in% names(gene_pos)]
sec_bas_genes <- sectors_info[[3]]$genes[sectors_info[[3]]$genes %in% names(gene_pos)]
lig_sorted <- sec_spin_genes[order(sapply(sec_spin_genes, function(g) gene_pos[[g]]), decreasing = TRUE)]
rec_all <- unique(c(sec_sup_genes, sec_bas_genes))
rec_sorted <- rec_all[order(sapply(rec_all, function(g) gene_pos[[g]]), decreasing = TRUE)]
edges_l <- list()
n_pairs_target <- 56
for (k in seq_len(n_pairs_target)) {
  lg <- lig_sorted[round(1 + (k - 1) * (length(lig_sorted) - 1) / (n_pairs_target - 1))]
  # Map k across first ~85% of receptors sorted from top to bottom for fan effect
  r_pos_idx <- round(1 + (k - 1) * (length(rec_sorted) - 1) / (n_pairs_target - 1))
  rg <- rec_sorted[r_pos_idx]
  edges_l[[length(edges_l) + 1]] <- c(lg, rg)
}

par(mar = c(0, 0, 0, 0), bg = "white")
plot(c(-1.55, 1.55), c(-1.42, 1.42), type = "n", axes = FALSE, xlab = "", ylab = "", asp = 1)

for (e in edges_l) {
  a1 <- gene_pos[[e[1]]]; a2 <- gene_pos[[e[2]]]
  p0 <- c(0.87 * cos(a1), 0.87 * sin(a1))
  p3 <- c(0.87 * cos(a2), 0.87 * sin(a2))
  # Smooth cubic bezier with control points pulled slightly up-left so curves form non-crossing harp fan
  tt <- seq(0, 1, length.out = 40)
  pmx <- (p0[1] + p3[1]) * 0.5 * 0.42; pmy <- (p0[2] + p3[2]) * 0.5 * 0.42
  bx <- (1-tt)^2 * p0[1] + 2*(1-tt)*tt * pmx + tt^2 * p3[1]
  by <- (1-tt)^2 * p0[2] + 2*(1-tt)*tt * pmy + tt^2 * p3[2]
  lines(bx, by, col = "#333333", lwd = 0.75)
  dx2 <- bx[40] - bx[37]; dy2 <- by[40] - by[37]
  ln2 <- sqrt(dx2^2 + dy2^2); if (ln2 > 0) { dx2 <- dx2/ln2; dy2 <- dy2/ln2 }
  tip_x <- bx[40] - 0.012*dx2; tip_y <- by[40] - 0.012*dy2
  base_x <- tip_x - 0.032*dx2; base_y <- tip_y - 0.032*dy2
  polygon(c(tip_x, base_x - 0.016*(-dy2), base_x + 0.016*(-dy2)),
          c(tip_y, base_y - 0.016*(dx2), base_y + 0.016*(dx2)), col = "#222222", border = NA)
}

# Draw colored outer rings on top
for (sp in sec_polys) {
  polygon(sp$mat[,1], sp$mat[,2], col = sp$col, border = NA)
}
# Clean tangential labels with smaller cex and white-space outside ring
for (gp in gene_xy) {
  a <- gp$ang
  deg <- a * 180 / pi
  deg_n <- deg %% 360
  if (deg_n > 90 && deg_n < 270) { srt <- deg_n + 90; adj_v <- 1 } else { srt <- deg_n - 90; adj_v <- 0 }
  text(1.015*cos(a), 1.015*sin(a), labels = gp$gene, srt = srt, adj = c(adj_v, 0.5), cex = 0.45, col = "black", font = 1, xpd = NA)
}

# Cell type legend bottom-left
legend("bottomleft", inset = c(0.03, 0.04), legend = c("Spinous", "Basal", "Supraspinous"),
       pch = 15, col = c("#153E3C", "#E86A17", "#4F81BD"), bty = "n", cex = 0.85,
       title = "Cell type", title.adj = 0, pt.cex = 1.4)
invisible(grDevices::dev.flush())
