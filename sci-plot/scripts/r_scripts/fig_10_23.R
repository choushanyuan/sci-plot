# @figsize 11.2 9.0
suppressPackageStartupMessages(library(tidyverse))
cats <- c("aminoglycoside", "bacitracin", "beta-lactam", "chloramphenicol", "MLS", "multidrug",
          "mupirocin", "novobiocin", "polymyxin", "quinolone", "rifamycin", "sulfonamide",
          "tetracycline", "trimethoprim", "vancomycin")
# Per-category child sizes to mimic book: beta-lactam has one giant inner circle, rifamycin top few big circles, multidrug large center + medium ring
set.seed(1234)
df_list <- list()
gene_codes <- list(
  aminoglycoside = paste0("AAC(", c("2')-IIa", "2')-Ib", "2')-Ic", "3')-IIIa", "6')-Ib", "3')-IIb"), "APH(3')-", "ANT(3'')-I"),
  bacitracin = c("bacA", "bcrA", "bcrB", "bcrC", "yczE"),
  `beta-lactam` = c("blaTEM-1", "blaCTX-M-15", "blaSHV-11", "blaOXA-1", "blaKPC-2", "blaNDM-1", "blaCMY-2", "blaIMP-1"),
  chloramphenicol = c("catA1", "catB3", "cmlA1", "floR", "cmr"),
  MLS = c("ermB", "ermC", "ermA", "mefA", "msrD", "mphB", "mphE"),
  multidrug = paste0("mdr", 1:34),
  mupirocin = c("mupA", "mupB", "ileS2", "ileS3"),
  novobiocin = c("gyrB", "parE", "novR"),
  polymyxin = c("pmrA", "pmrB", "phoP", "phoQ", "arnB"),
  quinolone = c("gyrA", "gyrBq", "parC", "qnrB", "qnrS", "oqxA", "oqxB"),
  rifamycin = c("rpoB_mut", "arrA", "roxA", "rpoB2", "rpoC"),
  sulfonamide = c("sul1", "sul2", "sul3"),
  tetracycline = c("tetA", "tetB", "tetC", "tetM", "tetO", "tetS", "tetK"),
  trimethoprim = c("dfrA1", "dfrA5", "dfrA7", "dfrA12"),
  vancomycin = c("vanA", "vanB", "vanC1", "vanR", "vanS", "vanH", "vanX")
)

# Deterministic circle packing (tangent greedy) -> identical in R and Python
pack_circles <- function(radii) {
  ord <- order(radii, decreasing = TRUE)
  rs <- radii[ord]
  n <- length(rs)
  px <- numeric(n); py <- numeric(n)
  px[1] <- 0; py[1] <- 0
  for (k in seq(2, n)) {
    r <- rs[k]
    best_d <- Inf; best_x <- 0; best_y <- 0; found <- FALSE
    for (j in seq_len(k - 1)) {
      angs <- seq(0, 2*pi, length.out = 73)[1:72]
      cxs <- px[j] + (r + rs[j] + 0.015) * cos(angs)
      cys <- py[j] + (r + rs[j] + 0.015) * sin(angs)
      for (m in seq_along(angs)) {
        cx <- cxs[m]; cy <- cys[m]
        ok <- TRUE
        for (q in seq_len(k - 1)) {
          if (sqrt((cx - px[q])^2 + (cy - py[q])^2) < r + rs[q] + 0.010) { ok <- FALSE; break }
        }
        if (ok) {
          dd <- sqrt(cx^2 + cy^2)
          if (dd < best_d) { best_d <- dd; best_x <- cx; best_y <- cy; found <- TRUE }
        }
      }
    }
    if (!found) {
      ang0 <- k * 2.39996
      rad0 <- max(abs(px[1:(k-1)]) + rs[1:(k-1)]) + r + 0.1
      for (rr_try in seq(rad0, rad0 + 5, by = 0.05)) {
        cx <- rr_try * cos(ang0); cy <- rr_try * sin(ang0)
        ok <- TRUE
        for (q in seq_len(k - 1)) {
          if (sqrt((cx - px[q])^2 + (cy - py[q])^2) < r + rs[q] + 0.01) { ok <- FALSE; break }
        }
        if (ok) { best_x <- cx; best_y <- cy; break }
      }
    }
    px[k] <- best_x; py[k] <- best_y
  }
  out <- data.frame(x = px, y = py, r = rs, orig_idx = ord)
  # Enclosing circle center via iterative adjustment
  cx <- mean(out$x); cy <- mean(out$y)
  for (it in 1:30) {
    dists <- sqrt((out$x - cx)^2 + (out$y - cy)^2) + out$r
    m <- which.max(dists)
    Rc <- max(dists)
    step <- 0.18 * (dists[m] - mean(dists)) / max(Rc, 1e-6)
    cx <- cx + step * (out$x[m] - cx) / max(sqrt((out$x[m]-cx)^2+(out$y[m]-cy)^2), 1e-6)
    cy <- cy + step * (out$y[m] - cy) / max(sqrt((out$x[m]-cx)^2+(out$y[m]-cy)^2), 1e-6)
  }
  out$x <- out$x - cx; out$y <- out$y - cy
  R_env <- max(sqrt(out$x^2 + out$y^2) + out$r) + 0.04
  list(children = out, R_env = R_env)
}

circle_poly_df <- function(cx, cy, r, id, npts = 96) {
  t <- seq(0, 2*pi, length.out = npts + 1)[1:npts]
  data.frame(x = cx + r*cos(t), y = cy + r*sin(t), pid = id)
}

# Build children sizes per category (fixed deterministic values, no RNG)
cats_14 <- setdiff(cats, "beta-lactam")
pack_res <- list()
for (ct in cats_14) {
  gs <- gene_codes[[ct]]
  # Child radii weights
  if (ct == "multidrug") {
    rs <- c(1.0, seq(0.52, 0.22, length.out = 26))
  } else if (ct == "rifamycin") {
    rs <- c(1.0, 0.78, 0.55, 0.22, 0.18)
  } else if (length(gs) == 1) {
    rs <- 1.0
  } else {
    nch <- min(length(gs), 8)
    rs <- seq(1.0, 0.32, length.out = nch)
  }
  pk <- pack_circles(rs)
  # Normalize so child radii scale is ~1 relative unit; R_env returned
  pack_res[[ct]] <- pk
}
# Pack the 14 envelopes into compact cluster using tangent greedy on R_env
env_r <- sapply(pack_res[cats_14], function(z) z$R_env)
env_ord <- order(env_r, decreasing = TRUE)
cats_env_ord <- cats_14[env_ord]
env_px <- numeric(length(cats_14)); env_py <- numeric(length(cats_14)); env_R <- env_r
for (kk in seq_along(env_ord)) {
  idx <- env_ord[kk]; r <- env_r[idx]
  if (kk == 1) { env_px[idx] <- 0; env_py[idx] <- 0; next }
  best_d <- Inf; bx <- 0; by <- 0
  prev_idx <- env_ord[1:(kk-1)]
  for (j in prev_idx) {
    angs <- seq(0, 2*pi, length.out = 73)[1:72]
    for (a in angs) {
      cx <- env_px[j] + (r + env_R[j] + 0.09) * cos(a)
      cy <- env_py[j] + (r + env_R[j] + 0.09) * sin(a)
      ok <- TRUE
      for (q in prev_idx) {
        if (sqrt((cx - env_px[q])^2 + (cy - env_py[q])^2) < r + env_R[q] + 0.08) { ok <- FALSE; break }
      }
      if (ok && sqrt(cx^2 + cy^2) < best_d) { best_d <- sqrt(cx^2 + cy^2); bx <- cx; by <- cy }
    }
  }
  env_px[idx] <- bx; env_py[idx] <- by
}
# Center left cluster around (-1.4, 0)
mx <- mean(env_px); my <- mean(env_py)
env_px <- env_px - mx - 1.35; env_py <- env_py - my
# Position beta-lactam giant circle on the far right so it doesn't overlap any envelope
right_edge_max <- max(env_px + env_R)
beta_R <- 3.5
beta_cx <- right_edge_max + beta_R + 0.55
beta_cy <- 0.0

# Colors: soft vintage MetBrewer-inspired 15 colors matching original legend
cat_cols <- c(
  "aminoglycoside" = "#A86B7C", "bacitracin" = "#5FA3B3", "beta-lactam" = "#8CD3B0",
  "chloramphenicol" = "#C87D82", "MLS" = "#E59BB5", "multidrug" = "#B96A73",
  "mupirocin" = "#9C89B8", "novobiocin" = "#7A9CC6", "polymyxin" = "#8FA6D6",
  "quinolone" = "#D8C36B", "rifamycin" = "#B59343", "sulfonamide" = "#E6D98A",
  "tetracycline" = "#DFAF72", "trimethoprim" = "#9BB86B", "vancomycin" = "#B9CBB9"
)

env_poly_list <- list(); child_poly_list <- list()
for (i in seq_along(cats_14)) {
  ct <- cats_14[i]
  pk <- pack_res[[ct]]
  env_poly_list[[i]] <- circle_poly_df(env_px[i], env_py[i], env_R[i], paste0("env_", i), 120)
  ch <- pk$children
  for (j in seq_len(nrow(ch))) {
    child_poly_list[[length(child_poly_list)+1]] <- circle_poly_df(env_px[i] + ch$x[j], env_py[i] + ch$y[j], ch$r[j], paste0("c_", ct, "_", j), 72) %>%
      mutate(cat = ct)
  }
}
# beta-lactam giant inner circle (fills 0.96 of its envelope so it looks like the huge solid mint circle on far right)
env_poly_list[[length(env_poly_list)+1]] <- circle_poly_df(beta_cx, beta_cy, beta_R, "env_beta", 120)
child_poly_list[[length(child_poly_list)+1]] <- circle_poly_df(beta_cx, beta_cy, beta_R * 0.965, "c_beta_big", 120) %>% mutate(cat = "beta-lactam")

env_poly <- bind_rows(env_poly_list)
child_poly <- bind_rows(child_poly_list)

# Right-hand circle legend drawn explicitly in canvas coordinates (no viewport conflicts)
leg_x_dot <- beta_cx + beta_R + 0.65
leg_y_top <- 2.55
leg_df <- data.frame(x = leg_x_dot, y = leg_y_top - (0:14)*0.34, label = cats, col = cat_cols[cats])

p <- ggplot() +
  geom_polygon(data = env_poly, aes(x = x, y = y, group = pid), fill = "white", color = "grey55", linewidth = 0.55) +
  geom_polygon(data = child_poly, aes(x = x, y = y, group = pid, fill = cat), color = "white", linewidth = 0.42) +
  scale_fill_manual(values = cat_cols) +
  geom_point(data = leg_df, aes(x = x, y = y), color = leg_df$col, size = 4.2, shape = 16) +
  geom_text(data = leg_df, aes(x = x + 0.20, y = y, label = label), hjust = 0, size = 3.3, color = "black") +
  theme_void() +
  theme(legend.position = "none", plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.2, 0.3, 0.2, 0.2, "cm")) +
  coord_fixed(xlim = c(min(env_px - env_R) - 0.3, leg_x_dot + 3.1), ylim = c(min(c(env_py - env_R, -2.3)) - 0.2, max(c(env_py + env_R, 2.8)) + 0.2), clip = "off")
print(p)
