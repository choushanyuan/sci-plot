# @figsize 8.8 8.4
suppressPackageStartupMessages({library(tidyverse); library(patchwork)})
genes38 <- c("ADIRF", "CAPN5", "CD14", "CYP2J2", "CYP4B1", "FAM174B", "FBP1", "GAREM", "GATA3",
             "GDPD3", "GPD1L", "HMGCS2", "PLEKHG6", "PPARG", "PPFIBP2", "RAB15", "RNF128", "SCNN1B",
             "SEMA5A", "SPINK1", "TBX2", "TOX3", "TMPRSS2", "TRAK1", "UPK1A", "UPK2", "VGLL1",
             "AHNAK2", "ALOX5AP", "CDK6", "CHST15", "EMP3", "GLIPR1", "MSN", "MT1X", "MT2A",
             "PALM2", "PEBP4", "SBSN4")

set.seed(119)
n_g <- length(genes38)
fac_mat <- matrix(rnorm(n_g * 3), nrow = n_g, ncol = 3)
r_mat <- cor(fac_mat)
# Densify correlations by factor model structure
L_fac <- matrix(rnorm(n_g * 3, 0, 1.4), nrow = n_g, ncol = 3)
z_exp <- L_fac %*% t(L_fac) + matrix(rnorm(n_g * n_g, 0, 0.22), nrow = n_g, ncol = n_g)
z_exp <- (z_exp + t(z_exp)) / 2
diag(z_exp) <- 1
sd_v <- sqrt(diag(z_exp))
r_mat <- matrix(pmax(-0.97, pmin(0.97, as.vector(z_exp / outer(sd_v, sd_v)))), nrow = n_g, ncol = n_g)
edge_list <- expand.grid(i = 1:n_g, j = 1:n_g)
edge_list <- edge_list[edge_list$i < edge_list$j, ]
edge_list$r <- r_mat[cbind(edge_list$i, edge_list$j)]
edge_list <- edge_list[order(-abs(edge_list$r)), ]
edge_list <- edge_list[1:min(200, nrow(edge_list)), ]
edge_list$col <- ifelse(edge_list$r > 0, "#A59ACB", "#C994AD")

ang_vec <- pi/2 - 2*pi*(0:(n_g-1))/n_g
lay_df <- data.frame(name = genes38, x = cos(ang_vec), y = sin(ang_vec), ang = ang_vec,
                     rad_deg = (ang_vec * 180/pi) %% 360, stringsAsFactors = FALSE)
deg_tab <- table(factor(c(edge_list$i, edge_list$j), levels = 1:n_g))
lay_df$node_deg <- 3.4 + as.numeric(pmin(14, deg_tab)) * 0.16
# Radial upright labels matching Python: right half ang=deg, hjust=0; left half ang=deg-180, hjust=1
lay_df$ang_txt <- ifelse(lay_df$rad_deg <= 90 | lay_df$rad_deg >= 270, lay_df$rad_deg, lay_df$rad_deg - 180)
lay_df$hjust_t <- ifelse(lay_df$rad_deg <= 90 | lay_df$rad_deg >= 270, 0, 1)
lay_df$lx <- lay_df$x * 1.06; lay_df$ly <- lay_df$y * 1.06

curves_list <- list()
for (k in seq_len(nrow(edge_list))) {
  i <- edge_list$i[k]; j <- edge_list$j[k]
  p0x <- lay_df$x[i]; p0y <- lay_df$y[i]; p3x <- lay_df$x[j]; p3y <- lay_df$y[j]
  pcx <- (p0x + p3x) * 0.5 * 0.12; pcy <- (p0y + p3y) * 0.5 * 0.12
  tt <- seq(0, 1, length.out = 40)
  curves_list[[k]] <- data.frame(x = (1-tt)^2*p0x + 2*(1-tt)*tt*pcx + tt^2*p3x,
                                 y = (1-tt)^2*p0y + 2*(1-tt)*tt*pcy + tt^2*p3y,
                                 gid = k, col = edge_list$col[k])
}
curves_df <- bind_rows(curves_list)

p_net <- ggplot() +
  geom_path(data = curves_df, aes(x = x, y = y, group = gid, color = I(col)), linewidth = 0.48, alpha = 0.65) +
  geom_point(data = lay_df, aes(x = x, y = y, size = node_deg), fill = "grey8", color = "white", stroke = 0.3, shape = 21) +
  scale_size_identity() +
  geom_text(data = lay_df, aes(x = lx, y = ly, label = name, angle = ang_txt, hjust = hjust_t),
            size = 2.9, fontface = "bold", color = "black") +
  coord_fixed(xlim = c(-1.45, 1.45), ylim = c(-1.42, 1.42), expand = FALSE) +
  theme_void() +
  theme(plot.background = element_rect(fill = "white", color = NA), legend.position = "none",
        plot.margin = margin(0.1, 0.1, 0.1, 0.1, "cm"))

p_leg <- ggplot() +
  # Hollow circle sizes
  geom_point(data = data.frame(x = 0.12, y = c(0.90, 0.80, 0.70, 0.60, 0.50), sz = c(2.5, 3.6, 4.7, 5.8, 6.9)),
             aes(x = x, y = y, size = sz), shape = 21, fill = "white", color = "black", stroke = 0.6) +
  geom_text(data = data.frame(y = c(0.90, 0.80, 0.70, 0.60, 0.50), lb = c("5", "10", "15", "20", "25")),
            aes(x = 0.36, y = y, label = lb), size = 2.8, hjust = 0, color = "black") +
  annotate("segment", x = 0.02, xend = 0.22, y = c(0.40, 0.33), yend = c(0.40, 0.33), color = c("#A59ACB", "#C994AD"), linewidth = 1.2) +
  annotate("text", x = 0.28, y = c(0.40, 0.33), label = c("Positive", "Negative"), size = 2.9, hjust = 0, color = "black") +
  annotate("point", x = 0.12, y = c(0.21, 0.13), color = "black", size = 3.5) +
  annotate("text", x = 0.28, y = c(0.21, 0.13), label = c("Basal markers", "Luminal markers"), size = 2.8, hjust = 0, color = "black") +
  scale_size_identity() +
  xlim(0, 1.05) + ylim(0, 1) +
  theme_void() + theme(plot.background = element_rect(fill = "white", color = NA))

out <- wrap_plots(p_net, p_leg, widths = c(3.5, 1.1)) +
  plot_annotation(theme = theme(plot.background = element_rect(fill = "white", color = NA)))
print(out)
