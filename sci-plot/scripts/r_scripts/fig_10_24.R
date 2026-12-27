# @figsize 12.2 8.6
suppressPackageStartupMessages({library(tidyverse); library(RColorBrewer)})
pathways <- c(
  "Purine metabolism",
  "Glycerophospholipid metabolism",
  "Arginine and proline metabolism",
  "Alanine, aspartate and glutamate metabolism",
  "Citrate cycle (TCA cycle)",
  "Pentose phosphate pathway",
  "Sphingolipid metabolism",
  "beta-Alanine metabolism",
  "Arginine biosynthesis",
  "D-Glutamine and D-glutamate metabolism",
  "Taurine and hypotaurine metabolism",
  "Phenylalanine, tyrosine and tryptophan biosynthesis"
)
mets <- c("L-Glutamate", "Pyruvate", "2-Oxoglutarate", "5-Phospho-alpha-D-ribose 1-diphosphate",
          "Spermine", "Spermidine", "3'-Phosphoadenylyl sulfate", "Adenylyl sulfate", "Deoxyguanosine",
          "GMP", "Xanthosine", "Deoxyinosine", "AMP", "ATP", "GDP", "CDP-ethanolamine",
          "sn-Glycero-3-phosphocholine", "Acetylcholine", "Choline", "Choline phosphate",
          "1-Acyl-sn-glycero-3-phosphocholine", "Phosphatidylcholine", "Phosphatidylethanolamine",
          "1-Pyrroline-4-hydroxy-2-carboxylate", "Phosphocreatine", "L-Proline", "Citrate",
          "N-Acetyl-L-aspartate", "Phosphoenolpyruvate", "Isocitrate", "Sedoheptulose 7-phosphate",
          "2-Deoxy-D-ribose 5-phosphate", "Galactosylceramide", "N-Acylsphingosine", "Sphingomyelin",
          "Carnosine", "L-Citrulline", "D-Glutamine", "5-L-Glutamyl-taurine", "Taurine", "L-Tyrosine")

# Assign metabolites to pathways matching book's visual stream topology
met_path_map <- list(
  "L-Glutamate" = c("Alanine, aspartate and glutamate metabolism", "Arginine and proline metabolism", "D-Glutamine and D-glutamate metabolism"),
  "Pyruvate" = c("Citrate cycle (TCA cycle)", "Alanine, aspartate and glutamate metabolism"),
  "2-Oxoglutarate" = c("Citrate cycle (TCA cycle)", "Alanine, aspartate and glutamate metabolism"),
  "5-Phospho-alpha-D-ribose 1-diphosphate" = c("Purine metabolism", "Pentose phosphate pathway"),
  "Spermine" = c("Arginine and proline metabolism", "beta-Alanine metabolism"),
  "Spermidine" = c("Arginine and proline metabolism"),
  "3'-Phosphoadenylyl sulfate" = c("Purine metabolism"),
  "Adenylyl sulfate" = c("Purine metabolism", "Pentose phosphate pathway"),
  "Deoxyguanosine" = c("Purine metabolism"), "GMP" = c("Purine metabolism"), "Xanthosine" = c("Purine metabolism"),
  "Deoxyinosine" = c("Purine metabolism"), "AMP" = c("Purine metabolism"), "ATP" = c("Purine metabolism", "Taurine and hypotaurine metabolism"),
  "GDP" = c("Purine metabolism"), "CDP-ethanolamine" = c("Glycerophospholipid metabolism"),
  "sn-Glycero-3-phosphocholine" = c("Glycerophospholipid metabolism"), "Acetylcholine" = c("Glycerophospholipid metabolism"),
  "Choline" = c("Glycerophospholipid metabolism"), "Choline phosphate" = c("Glycerophospholipid metabolism"),
  "1-Acyl-sn-glycero-3-phosphocholine" = c("Glycerophospholipid metabolism"), "Phosphatidylcholine" = c("Glycerophospholipid metabolism"),
  "Phosphatidylethanolamine" = c("Glycerophospholipid metabolism"), "1-Pyrroline-4-hydroxy-2-carboxylate" = c("Arginine and proline metabolism"),
  "Phosphocreatine" = c("Arginine and proline metabolism"), "L-Proline" = c("Arginine and proline metabolism"),
  "Citrate" = c("Citrate cycle (TCA cycle)"), "N-Acetyl-L-aspartate" = c("Alanine, aspartate and glutamate metabolism"),
  "Phosphoenolpyruvate" = c("Alanine, aspartate and glutamate metabolism", "Phenylalanine, tyrosine and tryptophan biosynthesis"),
  "Isocitrate" = c("Citrate cycle (TCA cycle)"), "Sedoheptulose 7-phosphate" = c("Pentose phosphate pathway"),
  "2-Deoxy-D-ribose 5-phosphate" = c("Pentose phosphate pathway"), "Galactosylceramide" = c("Sphingolipid metabolism"),
  "N-Acylsphingosine" = c("Sphingolipid metabolism"), "Sphingomyelin" = c("Sphingolipid metabolism"),
  "Carnosine" = c("beta-Alanine metabolism"), "L-Citrulline" = c("Arginine biosynthesis", "Arginine and proline metabolism"),
  "D-Glutamine" = c("D-Glutamine and D-glutamate metabolism", "Arginine biosynthesis"),
  "5-L-Glutamyl-taurine" = c("Taurine and hypotaurine metabolism"), "Taurine" = c("Taurine and hypotaurine metabolism"),
  "L-Tyrosine" = c("Phenylalanine, tyrosine and tryptophan biosynthesis")
)

pw_cols <- c("#B22222", "#5BA8C9", "#1F3B2D", "#E27D7D", "#6B8E23", "#F7E98E", "#222222", "#8C8C8C",
             "#8B5A2B", "#1C3A4A", "#C84B31", "#111111")
names(pw_cols) <- pathways
met_cols_vec <- c("#1C2B2A","#243B2E","#2D4A3E","#E69F00","#2B2B2B","#7A5C2E","#B8860B","#E5BE00","#F0CC00","#E69A1F",
                  "#A0522D","#8B3A2B","#4F6D7A","#5E503F","#8C6A3F","#3B7A57","#2F5D50","#C97C5D","#B85C3E","#6C8EBF",
                  "#7A9E9F","#4A6FA5","#8E7F66","#5C7457","#D4A373","#6D597A","#B56576","#355070","#6D8EA0","#4D5D53",
                  "#C9A66B","#7B6D5D","#52796F","#84A98C","#CAD2C5","#9C6644","#7F5539","#A68A64","#B08968","#9C89B8","#5E6472")
names(met_cols_vec) <- mets
bub_vals <- tribble(
  ~pathNames, ~logP, ~Hit_Ratio, ~count_b,
  "Purine metabolism", 3.1, 0.44, 7.0,
  "Glycerophospholipid metabolism", 5.0, 0.34, 6.5,
  "Arginine and proline metabolism", 3.3, 0.35, 5.8,
  "Alanine, aspartate and glutamate metabolism", 2.4, 0.28, 5.0,
  "Citrate cycle (TCA cycle)", 2.5, 0.25, 3.8,
  "Pentose phosphate pathway", 1.3, 0.22, 3.5,
  "Sphingolipid metabolism", 1.3, 0.18, 4.0,
  "beta-Alanine metabolism", 1.2, 0.16, 3.5,
  "Arginine biosynthesis", 2.4, 0.34, 4.2,
  "D-Glutamine and D-glutamate metabolism", 4.9, 0.50, 6.5,
  "Taurine and hypotaurine metabolism", 2.2, 0.20, 2.6,
  "Phenylalanine, tyrosine and tryptophan biosynthesis", 1.1, 0.12, 2.0
)

# Build links
link_rows <- list()
set.seed(124)
for (m in mets) {
  for (pw in met_path_map[[m]]) {
    link_rows[[length(link_rows)+1]] <- data.frame(met = m, pw = pw, stringsAsFactors = FALSE)
  }
}
links <- bind_rows(link_rows)
n_met <- length(mets); n_pw <- length(pathways)
H_tot <- 44.0
y_met_vec <- seq(H_tot, 0.8, length.out = n_met)  # top to bottom metabolite centers
names(y_met_vec) <- mets
# Pathway y positions evenly spaced, matching book order (top Purine -> bottom Phenylalanine...)
y_pw_vec <- seq(H_tot - 1.2, 2.0, length.out = n_pw)
names(y_pw_vec) <- pathways

w_edge <- 0.13
# Left node sub-slots (ordered by pathways order)
met_sub_idx <- list()
for (m in mets) {
  sub_pw <- intersect(pathways, links$pw[links$met == m])
  met_sub_idx[[m]] <- setNames(seq_along(sub_pw), sub_pw)
}
pw_sub_idx <- list()
for (pw in pathways) {
  sub_m <- mets[mets %in% links$met[links$pw == pw]]
  pw_sub_idx[[pw]] <- setNames(seq_along(sub_m), sub_m)
}
links$left_y0 <- mapply(function(m, pw) y_met_vec[m] + (met_sub_idx[[m]][pw] - (length(met_sub_idx[[m]])+1)/2)*w_edge, links$met, links$pw)
links$right_y1 <- mapply(function(m, pw) y_pw_vec[pw] + (pw_sub_idx[[pw]][m] - (length(pw_sub_idx[[pw]])+1)/2)*w_edge, links$met, links$pw)

# Bezier ribbon polygon for each link (sampling t in [0,1], smooth horizontal tangents)
t_seq <- seq(0, 1, length.out = 32)
ribbon_poly <- function(x0, y0, x1, y1, w, pid) {
  c1x <- x0 + (x1 - x0)*0.48; c2x <- x1 - (x1 - x0)*0.48
  xt <- (1-t_seq)^3*x0 + 3*(1-t_seq)^2*t_seq*c1x + 3*(1-t_seq)*t_seq^2*c2x + t_seq^3*x1
  yt <- (1-t_seq)^3*y0 + 3*(1-t_seq)^2*t_seq*y0 + 3*(1-t_seq)*t_seq^2*y1 + t_seq^3*y1
  xs <- c(xt, rev(xt)); ys <- c(yt + w/2, rev(yt - w/2))
  data.frame(x = xs, y = ys, pid = pid)
}
rib_list <- lapply(seq_len(nrow(links)), function(k) ribbon_poly(0.0, links$left_y0[k], 6.2, links$right_y1[k], w_edge, paste0("r", k)))
rib_df <- bind_rows(rib_list)

# Node rectangles (left width 0.22 at x in [-0.22, 0]; right width 0.30 at x in [6.2, 6.5])
met_rect <- data.frame(met = mets, x0 = -0.22, x1 = 0.0, yc = y_met_vec[mets],
                       n = sapply(met_sub_idx, length))
met_rect$ylo <- met_rect$yc - pmax(met_rect$n, 1)*w_edge/2
met_rect$yhi <- met_rect$yc + pmax(met_rect$n, 1)*w_edge/2
met_rect$col <- met_cols_vec[met_rect$met]

pw_rect <- data.frame(pw = pathways, x0 = 6.2, x1 = 6.5, yc = y_pw_vec[pathways],
                      n = sapply(pw_sub_idx, length))
pw_rect$ylo <- pw_rect$yc - pmax(pw_rect$n, 1)*w_edge/2
pw_rect$yhi <- pw_rect$yc + pmax(pw_rect$n, 1)*w_edge/2
pw_rect$col <- pw_cols[pw_rect$pw]

# Right bubble panel: aligned by exact pathway y (y_pw_vec) -> absolute vertical alignment guaranteed
bub_vals2 <- bub_vals
bub_vals2$yc <- y_pw_vec[bub_vals2$pathNames]
bx0 <- 17.8; bx1 <- 23.4
bub_vals2$xb <- bx0 + (bub_vals2$logP / 5.5) * (bx1 - bx0)

p <- ggplot() +
  geom_polygon(data = rib_df, aes(x = x, y = y, group = pid), fill = "#6E6A66", alpha = 0.58, color = NA) +
  geom_rect(data = met_rect, aes(xmin = x0, xmax = x1, ymin = ylo, ymax = yhi, fill = I(col)), color = NA) +
  geom_rect(data = pw_rect, aes(xmin = x0, xmax = x1, ymin = ylo, ymax = yhi, fill = I(col)), color = NA) +
  geom_text(data = met_rect, aes(x = x0 - 0.12, y = yc, label = met), hjust = 1, size = 2.3, color = "black") +
  geom_text(data = pw_rect, aes(x = x1 + 0.14, y = yc, label = pw), hjust = 0, size = 2.3, color = "black") +
  # Bubble panel frame and points
  geom_rect(aes(xmin = bx0 - 0.3, xmax = bx1 + 0.3, ymin = 0.2, ymax = H_tot + 0.6), fill = "white", color = "black", linewidth = 0.5) +
  geom_point(data = bub_vals2, aes(x = xb, y = yc, size = count_b, fill = Hit_Ratio), shape = 21, color = "grey35", stroke = 0.35) +
  scale_size_continuous(range = c(2.4, 8.0), breaks = c(2.5, 5.0, 7.5), name = "count") +
  scale_fill_gradientn(colours = colorRampPalette(RColorBrewer::brewer.pal(9, "YlOrBr")[3:8])(100), name = "Hit Ratio",
                       limits = c(0.1, 0.52), breaks = c(0.2, 0.3, 0.4, 0.5),
                       guide = guide_colorbar(order = 1, barwidth = unit(0.4, "cm"), barheight = unit(2.6, "cm"))) +
  # Manual x ticks on bubble panel bottom
  annotate("segment", x = bx0 + (c(2,3,4,5)/5.5)*(bx1 - bx0), xend = bx0 + (c(2,3,4,5)/5.5)*(bx1 - bx0), y = 0.2, yend = -0.15, color = "black", linewidth = 0.4) +
  annotate("text", x = bx0 + (c(2,3,4,5)/5.5)*(bx1 - bx0), y = -0.95, label = c("2", "3", "4", "5"), size = 3.0, color = "black") +
  annotate("text", x = (bx0 + bx1)/2, y = -2.25, label = "-log(Pvalue)", size = 3.3, color = "black") +
  scale_x_continuous(limits = c(-7.8, bx1 + 0.4)) +
  scale_y_continuous(limits = c(-2.8, H_tot + 0.8)) +
  guides(size = guide_legend(order = 2, title.position = "top", override.aes = list(fill = "#E5B14B"))) +
  theme_void() +
  theme(legend.position = "right", legend.box = "vertical", legend.title = element_text(size = 8.5, face = "bold", color = "black"),
        legend.text = element_text(size = 7.5, color = "black"),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.3, 0.3, 0.3, 0.3, "cm"))
print(p)