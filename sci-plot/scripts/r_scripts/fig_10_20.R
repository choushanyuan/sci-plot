# @figsize 9.8 9.2
suppressPackageStartupMessages(library(tidyverse))
genera_sp <- list(
  Acer = c("Acer platanoides", "Acer rubrum", "Acer saccharinum", "Acer saccharum", "Acer tataricum",
           "Acer truncatum", "Acer*", "Acer ginnala", "Acer griseum", "Acer negundo", "Acer nigrum",
           "Acer palmatum", "Acer platanoides 'Crimson King'", "Acer pseudoplatanus", "Acer campestre",
           "Acer berguerianum"),
  Fraxinus = c("Fraxinus americana", "Fraxinus pennsylvanica", "Fraxinus*"),
  Prunus = c("Prunus*", "Prunus virginiana", "Prunus serotina", "Prunus cerasifera"),
  Quercus = c("Quercus rubra", "Quercus robur", "Quercus shumardii", "Quercus velutina", "Quercus alba",
              "Quercus bicolor", "Quercus coccinea", "Quercus falcata", "Quercus imbricaria", "Quercus macrocarpa",
              "Quercus palustris", "Quercus phellos", "Quercus acutissima"),
  Tilia = c("Tilia americana", "Tilia cordata", "Tilia tomentosa"),
  Other = c("Aesculus hippocastanum", "Amelanchier*", "Carpinus betulus", "Carpinus caroliniana",
            "Celtis occidentalis", "Cercis canadensis", "Cornus florida", "Cornus mas",
            "Crataegus*", "Gymnocladus dioicus", "Juglans nigra", "Koelreuteria paniculata",
            "Liquidambar styraciflua", "Liriodendron tulipifera", "Maclura pomifera", "Malus*",
            "Morus*", "Ostrya virginiana", "Metasequoia glyptostroboides", "Robinia pseudoacacia",
            "Syringa reticulata", "Taxodium distichum", "Ulmus americana", "Ulmus parvifolia", "Ulmus pumila")
)

top_groups <- c("Acer", "Fraxinus", "origin", "Other", "Prunus", "Quercus", "Tilia")
top_cols <- c("Acer" = "#E66148", "Fraxinus" = "#7D5E22", "origin" = "#6E7F1C", "Other" = "#228B6B",
              "Prunus" = "#2D9CDB", "Quercus" = "#6C6EA5", "Tilia" = "#B85C7A")
sectors_deg <- list(
  "Acer" = c(338, 452),
  "Tilia" = c(95, 115),
  "Quercus" = c(118, 180),
  "Prunus" = c(183, 215),
  "Other" = c(218, 306),
  "Fraxinus" = c(309, 336)
)
R1 <- 1.0; R2 <- 1.62
seg_list <- list(); node_list <- list(); lab_list <- list()
for (g in names(sectors_deg)) {
  a0 <- sectors_deg[[g]][1]; a1 <- sectors_deg[[g]][2]
  amid <- (a0 + a1) / 2
  gx <- R1 * cos(amid * pi / 180); gy <- R1 * sin(amid * pi / 180)
  seg_list[[length(seg_list)+1]] <- data.frame(x = 0, y = 0, xend = gx, yend = gy, grp = g, lwd = 0.85, layer = 1)
  node_list[[length(node_list)+1]] <- data.frame(x = gx, y = gy, grp = g, size = 6.2, type = "genus")
  sps <- genera_sp[[g]]
  nsp <- length(sps)
  ang_seq <- seq(a0 + 1.6, a1 - 1.6, length.out = max(2, nsp))
  for (k in seq_along(sps)) {
    ang <- ang_seq[k] * pi / 180
    sx <- R2 * cos(ang); sy <- R2 * sin(ang)
    seg_list[[length(seg_list)+1]] <- data.frame(x = gx, y = gy, xend = sx, yend = sy, grp = g, lwd = 0.42, layer = 2)
    node_list[[length(node_list)+1]] <- data.frame(x = sx, y = sy, grp = g, size = 2.4, type = "species")
    deg_ang <- ang_seq[k] %% 360
    ang_txt <- deg_ang; hj <- 0
    if (deg_ang > 90 && deg_ang < 270) { ang_txt <- deg_ang - 180; hj <- 1 }
    lab_list[[length(lab_list)+1]] <- data.frame(x = sx * 1.035, y = sy * 1.035, label = sps[k], ang = ang_txt, hj = hj, grp = g)
  }
}
node_list[[length(node_list)+1]] <- data.frame(x = 0, y = 0, grp = "origin", size = 11.5, type = "origin")
segs <- bind_rows(seg_list); nodes <- bind_rows(node_list); labs <- bind_rows(lab_list)
leg_df <- data.frame(x = rep(-9, 7), xend = rep(-8.8, 7), y = 1:7, yend = 1:7, grp = top_groups)

p <- ggplot() +
  geom_segment(data = segs, aes(x = x, y = y, xend = xend, yend = yend, color = grp, linewidth = lwd), lineend = "round", show.legend = FALSE) +
  geom_point(data = nodes, aes(x = x, y = y, size = size, fill = grp), shape = 21, color = "white", stroke = 0.3, show.legend = FALSE) +
  geom_text(data = labs, aes(x = x, y = y, label = label, angle = ang, hjust = hj), size = 2.7, fontface = "italic", color = "black") +
  geom_segment(data = leg_df, aes(x = x, xend = xend, y = y, yend = yend, color = grp), linewidth = 1.1, show.legend = TRUE) +
  scale_color_manual(values = top_cols, breaks = top_groups, name = NULL, guide = guide_legend(override.aes = list(linewidth = 1.2))) +
  scale_fill_manual(values = top_cols) + scale_size_identity() + scale_linewidth_identity() +
  guides(fill = "none", size = "none") +
  theme_void() +
  theme(legend.position = "right", legend.text = element_text(size = 9.5, color = "black"),
        legend.key.height = unit(0.52, "cm"), legend.spacing.y = unit(0.1, "cm"),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.3, 0.4, 0.3, 0.4, "cm")) +
  coord_fixed(clip = "off", xlim = c(-2.25, 2.25), ylim = c(-1.85, 1.85))
print(p)