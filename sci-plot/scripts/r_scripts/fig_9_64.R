# @figsize 9.2 9.6
suppressPackageStartupMessages(library(ggplot2))
suppressPackageStartupMessages(library(deldir))
suppressPackageStartupMessages(library(polyclip))
suppressPackageStartupMessages(library(ggsci))
suppressPackageStartupMessages(library(scales))
orders <- c("Others", "Burkholderiales", "Rhizobiales", "Pseudomonadales", "Micrococcales",
            "Tistrellales", "Sphingomonadales", "Gemmatimonadales", "Solirubrobacterales",
            "Propionibacteriales", "Bacillales", "Xanthomonadales", "Streptomycetales",
            "Gaieliales", "Flavobacteriales")
vals_raw <- c(39.56, 11.7, 6.57, 5.96, 5.5, 6.22, 4.36, 0.6, 4.35, 3.49, 3.87, 4.27, 4.9, 0.44, 0.17)
vals <- vals_raw / sum(vals_raw)

set.seed(123)
u1 <- runif(6000)
v1 <- runif(6000)
rr <- sqrt(u1)
ang_th <- 2 * pi * v1
px <- rr * cos(ang_th)
py <- rr * sin(ang_th)
ang_d <- seq(0, 2 * pi, length.out = 240)
disk_poly <- list(list(x = cos(ang_d), y = sin(ang_d)))

K <- length(vals)
init_ang <- seq(0, 2 * pi, length.out = K + 1)[-(K + 1)]
init_rad <- c(0.12, 0.52, 0.46, 0.62, 0.66, 0.56, 0.62, 0.70, 0.62, 0.68, 0.55, 0.66, 0.70, 0.60, 0.64)
p0 <- numeric(2 * K)
for (k in seq_len(K)) {
  p0[2 * k - 1] <- init_rad[k] * cos(init_ang[k])
  p0[2 * k] <- init_rad[k] * sin(init_ang[k])
}

area_frac <- function(par) {
  sx <- par[seq(1, 2 * K, by = 2)]
  sy <- par[seq(2, 2 * K, by = 2)]
  d1 <- outer(px, sx, "-")^2 + outer(py, sy, "-")^2
  assign_id <- max.col(-d1)
  as.numeric(tabulate(assign_id, nbins = K)) / length(px)
}
loss_fn <- function(par) {
  af <- area_frac(par)
  sum((af - vals)^2 * 100)
}
opt <- optim(p0, loss_fn, method = "Nelder-Mead", control = list(maxit = 900, reltol = 1e-5))
sx <- opt$par[seq(1, 2 * K, by = 2)]
sy <- opt$par[seq(2, 2 * K, by = 2)]

vor <- deldir(sx, sy, rw = c(-1.25, 1.25, -1.25, 1.25), suppressMsge = TRUE)
tiles <- tile.list(vor)
poly_rows <- list()
for (k in seq_along(tiles)) {
  tp <- tiles[[k]]
  ring <- list(x = as.numeric(tp$x), y = as.numeric(tp$y))
  A_arg <- list(ring)
  inter <- polyclip::polyclip(A = A_arg, B = disk_poly, op = "intersection")
  if (length(inter) == 0) next
  best_area <- -1
  best_mat <- NULL
  for (poly in inter) {
    r1 <- if (!is.null(poly$x)) poly else poly[[1]]
    m1 <- cbind(as.numeric(r1$x), as.numeric(r1$y))
    if (nrow(m1) < 3) next
    x2 <- c(m1[-1, 1], m1[1, 1])
    y2 <- c(m1[-1, 2], m1[1, 2])
    ar <- abs(sum(m1[, 1] * y2 - m1[, 2] * x2)) / 2
    if (ar > best_area) {
      best_area <- ar
      best_mat <- m1
    }
  }
  if (is.null(best_mat)) next
  poly_rows[[k]] <- data.frame(x = best_mat[, 1], y = best_mat[, 2], group = k, stringsAsFactors = FALSE)
}
poly_df <- do.call(rbind, poly_rows)
cent_df <- data.frame(x = sx, y = sy, group = 1:K, pct = paste0(round(vals * 100, 2), "%"), stringsAsFactors = FALSE)

simpson_cols <- c("#EACC4B", "#75B3D6", "#626468", "#A49B56", "#E87752", "#93C1A9", "#6D9DCB", "#7A8B8E",
                  "#E2715A", "#4A7BB7", "#2C2C2C", "#F0D264", "#B5D8A8", "#5B8DB8", "#C9A66B")
names(simpson_cols) <- as.character(1:K)
simpson_cols["1"] <- "#8DA6BA"

p <- ggplot() +
  geom_polygon(data = poly_df, aes(x = x, y = y, group = factor(group), fill = factor(group)),
               colour = "white", linewidth = 1.1, alpha = 0.88) +
  geom_text(data = cent_df, aes(x = x, y = y, label = pct), size = 3.0, color = "black", fontface = "bold") +
  scale_fill_manual(values = simpson_cols, labels = setNames(orders, as.character(1:K))) +
  coord_fixed(xlim = c(-1.02, 1.02), ylim = c(-1.02, 1.02)) +
  guides(fill = guide_legend(title = NULL, ncol = 1, keyheight = unit(0.5, "cm"))) +
  theme_void() +
  theme(legend.position = "right", legend.text = element_text(size = 9.5, color = "black"),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.3, 0.5, 0.3, 0.3, unit = "cm"))
print(p)
