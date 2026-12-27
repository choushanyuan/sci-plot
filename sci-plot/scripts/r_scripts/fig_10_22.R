# @figsize 11.2 9.4
# @figsize 10.6 9.0
suppressPackageStartupMessages({library(tidyverse); library(ggrepel); library(ggnewscale)})

ring_pts <- function(n_in, r_in, n_mid, r_mid, n_out, r_out, cx, cy, phase = 0) {
  cnts <- c(n_in, n_mid, n_out); rr <- c(r_in, r_mid, r_out)
  xs <- c(); ys <- c()
  for (k in seq_along(cnts)) {
    m <- cnts[k]
    if (m == 0) next
    for (j in seq_len(m)) {
      a <- (2*pi*(j - 1)/m) + phase + 0.19*(k - 1)
      xs <- c(xs, cx + rr[k]*cos(a)); ys <- c(ys, cy + rr[k]*sin(a))
    }
  }
  data.frame(x = xs, y = ys, stringsAsFactors = FALSE)
}

b_names <- c("FN1","DPP4","EVPL","GALE","STAT3","LCN10","ANXA1","ANXA2","DSP","PKM","ENO1","ALDOA","GAPDH","LDHA",
             "HSP90AA1","UBA2","UBE2A","VPS13C","PAM3","S100A13","S100A8","S100A9","CARG","VPS13B","LAMTOR2","GARS1",
             "MYH9","ACTB","VIM","KRT8","KRT18","KRT19","TUBA1A","CFL1","GSN","PPIA","CALR","CANX","PDIA3","HSPA8","TRA2A")
b_pos <- ring_pts(6, 0.17, 13, 0.35, 22, 0.53, cx = -0.95, cy = -0.05, phase = 0.1)
b_type <- rep("protein", nrow(b_pos))
b_type[c(2,5,7,9,12,14,17,19,22,24,27,30,33,36)] <- "phospho-protein"
b_type[c(4, 15, 28, 38)] <- "mRNA"
df_b <- data.frame(label = b_names, x = b_pos$x, y = b_pos$y, Type = b_type, cl = "B", stringsAsFactors = FALSE)

c_names <- c("PE(16:0_18:1)","PE(18:1_22:6)","PC(33:0)","SM(32:1)","PE(18:1_18:1)","PC(36:4)","PC(34:2)","SM(33:1)",
             "PC(32:0)","PE(35:1p)","PG(32:1)","PE(17:0_18:1)","PC(30:1)","SM(34:1)","PE(33:1)","LPC(16:0)",
             "PC(40:3)","LPE(18:0)","PE(36:2)","PC(38:6)","SM(40:1)","PC(34:1)","PE(18:0_18:1)","SM(d18:1_16:0)",
             "LPI(18:0)","PG(34:2)","LPC(18:1)","PC(18:1_22:6)","PE(16:1_22:6)","PC(O-16:0_20:4)","SM(42:2)","PG(36:2)","LPC(20:4)","PC(38:4)")
c_pos <- ring_pts(5, 0.15, 11, 0.31, 18, 0.47, cx = 0.82, cy = -0.80, phase = 0.35)
df_c <- data.frame(label = c_names, x = c_pos$x, y = c_pos$y, Type = "metabolita", cl = "C", stringsAsFactors = FALSE)

a_names <- c("HRK","IFNE","CLDN2","PRSS2","TGM5","GGT2","HKR","NTF4","SPP1","LOX","MMP9","CCL2","IL6","CXCL8","TGFB1","JUN")
a_pos <- ring_pts(5, 0.10, 11, 0.23, 0, 0, cx = -0.02, cy = 1.05, phase = 0.5)
df_a <- data.frame(label = a_names, x = a_pos$x, y = a_pos$y, Type = "mRNA", cl = "A", stringsAsFactors = FALSE)

df_bridge <- data.frame(
  label = c("TRHR","C1QL4","VWA5B2","AMY1B","LONP1","PFN1"),
  x = c(-0.48, 0.20, 0.02, 0.48, -0.44, -0.32),
  y = c(0.80, -0.22, 0.88, -0.42, -0.34, 0.98),
  Type = c("protein", "mRNA", "protein", "metabolita", "phospho-protein", "mRNA"),
  cl = c("AB","AC","A","BC","AB","A"), stringsAsFactors = FALSE
)
nodes_all <- bind_rows(df_b, df_c, df_a, df_bridge) %>% mutate(id = row_number())

n_tot <- nrow(nodes_all)
edge_rows <- list()
add_edge <- function(i, j, corr) {
  d <- sqrt((nodes_all$x[i]-nodes_all$x[j])^2 + (nodes_all$y[i]-nodes_all$y[j])^2)
  if (d > 0.28) return(NULL)
  data.frame(x = nodes_all$x[i], y = nodes_all$y[i], xend = nodes_all$x[j], yend = nodes_all$y[j],
             Correlation = corr, stringsAsFactors = FALSE)
}
for (i in seq_len(n_tot)) {
  for (delta in c(1, 2, 3, 5)) {
    j <- i + delta
    if (j > n_tot) next
    if ((i*7 + j*11) %% 7 < 5) {
      corr <- 0.48 + ((i*13 + j*17) %% 48) / 100
      e <- add_edge(i, j, corr)
      if (!is.null(e)) edge_rows[[length(edge_rows)+1]] <- e
    }
  }
}
bridge_links <- matrix(c(
  match("TRHR", nodes_all$label), match("SPP1", nodes_all$label),
  match("VWA5B2", nodes_all$label), match("HRK", nodes_all$label),
  match("C1QL4", nodes_all$label), match("VIM", nodes_all$label),
  match("C1QL4", nodes_all$label), match("PE(16:0_18:1)", nodes_all$label),
  match("AMY1B", nodes_all$label), match("PC(33:0)", nodes_all$label),
  match("LONP1", nodes_all$label), match("FN1", nodes_all$label),
  match("LONP1", nodes_all$label), match("PG(32:1)", nodes_all$label),
  match("PFN1", nodes_all$label), match("DPP4", nodes_all$label),
  match("TRHR", nodes_all$label), match("EVPL", nodes_all$label)
), ncol = 2, byrow = TRUE)
for (k in seq_len(nrow(bridge_links))) {
  i <- bridge_links[k, 1]; j <- bridge_links[k, 2]
  edge_rows[[length(edge_rows)+1]] <- data.frame(
    x = nodes_all$x[i], y = nodes_all$y[i], xend = nodes_all$x[j], yend = nodes_all$y[j],
    Correlation = 0.62 + (k %% 4)*0.06, stringsAsFactors = FALSE)
}
edges_all <- bind_rows(edge_rows)
type_cols <- c("metabolita" = "#111111", "mRNA" = "#8E2424", "phospho-protein" = "#1F5C8B", "protein" = "#14264A")


# Custom book-like positions for 10.22: big dense upper network lobe + lower-left lipid lobe + lower-right small lobe
set.seed(222)
nB <- nrow(df_b)
# Spread cluster B nodes in a broad upper elliptical cloud centered (-0.25, 0.55)
a_b <- seq(0, 2*pi, length.out = nB + 1)[1:nB] * 2.39996
rr_b <- sqrt((seq_len(nB) - 0.5)/nB)
xB <- -0.25 + 1.05 * rr_b * cos(a_b); yB <- 0.58 + 0.62 * rr_b * sin(a_b)
nodes_b22 <- df_b; nodes_b22$x <- xB; nodes_b22$y <- yB; nodes_b22$subcl <- sample(1:6, nrow(df_b), replace = TRUE, prob = c(3, 2, 2, 2, 1, 2))

nC <- nrow(df_c)
a_c <- seq(0, 2*pi, length.out = nC + 1)[1:nC] * 2.39996
rr_c <- sqrt((seq_len(nC) - 0.5)/nC)
xC <- -0.95 + 0.62 * rr_c * cos(a_c); yC <- -0.72 + 0.42 * rr_c * sin(a_c)
nodes_c22 <- df_c; nodes_c22$x <- xC; nodes_c22$y <- yC; nodes_c22$subcl <- 3L

a_a <- seq(0, 2*pi, length.out = nrow(df_a) + 1)[1:nrow(df_a)] * 2.39996
rr_a <- sqrt((seq_len(nrow(df_a)) - 0.5)/nrow(df_a))
xA <- 0.95 + 0.42 * rr_a * cos(a_a); yA <- -0.62 + 0.34 * rr_a * sin(a_a)
nodes_a22 <- df_a; nodes_a22$x <- xA; nodes_a22$y <- yA; nodes_a22$subcl <- sample(c(4, 5, 6), nrow(df_a), replace = TRUE)

nodes22 <- bind_rows(nodes_b22 %>% select(label, x, y, Type, subcl),
                     nodes_c22 %>% select(label, x, y, Type, subcl),
                     nodes_a22 %>% select(label, x, y, Type, subcl))
# Bridge nodes from original positions placed between lobes
bridge22 <- data.frame(label = c("TRHR","C1QL4","VWA5B2","AMY1B","LONP1","C1QL2"),
                       x = c(0.42, -0.48, 0.30, -0.36, -0.62, 0.55),
                       y = c(0.02, -0.05, 0.24, -0.12, -0.24, -0.24),
                       subcl = c(2, 3, 1, 3, 5, 4), stringsAsFactors = FALSE)
nodes22 <- bind_rows(nodes22, bridge22)

nodes22$x <- as.numeric(nodes22$x); nodes22$y <- as.numeric(nodes22$y)
nodes22 <- nodes22[is.finite(nodes22$x) & is.finite(nodes22$y), ]
# Dense edges: within local neighborhoods (deterministic modular selection) + bridges
ed22 <- list()
nN <- nrow(nodes22)
for (i in seq_len(nN)) {
  for (j in (i+1):nN) {
    d <- sqrt((nodes22$x[i]-nodes22$x[j])^2 + (nodes22$y[i]-nodes22$y[j])^2)
    if (is.finite(d) && d < 0.38 && ((i*5 + j*7) %% 5 < 4)) {
      ed22[[length(ed22)+1]] <- data.frame(x = nodes22$x[i], y = nodes22$y[i], xend = nodes22$x[j], yend = nodes22$y[j])
    }
  }
}
# Add ~30 long bridges for web feel
for (k in 1:28) {
  i <- ((k*7) %% nN) + 1; j <- ((k*23 + 11) %% nN) + 1
  if (i != j) ed22[[length(ed22)+1]] <- data.frame(x = nodes22$x[i], y = nodes22$y[i], xend = nodes22$x[j], yend = nodes22$y[j])
}
edges22 <- bind_rows(ed22)

# 6 pastel background ellipses (fixed centers & radii matching visual clusters)
ell_spec6 <- data.frame(
  cid = 1:6, cx = c(-0.32, -0.75, -0.95, 0.92, 1.12, 0.72),
  cy = c(0.78, 0.48, -0.72, -0.58, -0.78, -0.45),
  rx = c(0.78, 0.62, 0.68, 0.46, 0.38, 0.40),
  ry = c(0.50, 0.42, 0.44, 0.32, 0.26, 0.28)
)
ell_fill6 <- c("1" = "#C9B8E0", "2" = "#F3A683", "3" = "#F2B49B", "4" = "#7FD1CC", "5" = "#9BBCE0", "6" = "#E8B6D9")
ell_dot6 <- setNames(c("#1A1A1A", "#C0392B", "#4A4A4A", "#2A8C82", "#2B5B8C", "#222222"), paste0("cluster ", 1:6))
make_ep <- function(cx, cy, rx, ry, cid) {
  t <- seq(0, 2*pi, length.out = 90)
  data.frame(x = cx + rx*cos(t), y = cy + ry*sin(t), cid = as.character(cid))
}
ell_df6 <- bind_rows(lapply(1:6, function(k) make_ep(ell_spec6$cx[k], ell_spec6$cy[k], ell_spec6$rx[k], ell_spec6$ry[k], ell_spec6$cid[k])))
nodes22$cl_f <- factor(paste0("cluster ", nodes22$subcl), levels = paste0("cluster ", 1:6))

p <- ggplot() +
  geom_polygon(data = ell_df6, aes(x = x, y = y, group = cid, fill = cid), color = NA, alpha = 0.55, show.legend = FALSE) +
  scale_fill_manual(values = ell_fill6) +
  geom_segment(data = edges22, aes(x = x, y = y, xend = xend, yend = yend), color = "black", linewidth = 0.34, alpha = 0.78) +
  geom_point(data = nodes22, aes(x = x, y = y, color = cl_f), size = 1.8, shape = 16) +
  scale_color_manual(values = ell_dot6, name = NULL, guide = guide_legend(override.aes = list(size = 3.2))) +
  geom_text(data = nodes22, aes(x = x, y = y + 0.025, label = label), size = 1.85, fontface = "bold", color = "black") +
  theme_void() +
  theme(legend.position = "right", legend.text = element_text(size = 9, color = "black"),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.3, 0.3, 0.3, 0.3, "cm")) +
  coord_fixed(xlim = c(-1.95, 1.85), ylim = c(-1.35, 1.42), clip = "off")
print(p)
