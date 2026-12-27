# @figsize 10.6 9.0
suppressPackageStartupMessages({library(tidyverse); library(ggrepel)})
set.seed(121)
nB <- 52; nA <- 16; nC <- 23
# Organic Gaussian clusters matching book: big left lobe, upper small lobe, lower-right lipid lobe
xB <- rnorm(nB, -0.72, 0.27); yB <- rnorm(nB, 0.02, 0.25)
xA <- rnorm(nA, 0.05, 0.19); yA <- rnorm(nA, 1.02, 0.17)
xC <- rnorm(nC, 0.85, 0.26); yC <- rnorm(nC, -0.62, 0.23)

prot_pool <- c("STAT3","GARS1","VPS13C","C1QL4","FN1","DPP4","EVPL","PON2","PPL","ANXA2","ANXA3","DSP","GALE","PALLD","GANAB","C1QL3","HSP90AA1","UBA2","LAMTOR2","LCN10","GGC7","CARG","DNPH1","SNX2","STXBP2","RAB7A","ATP6V1","SLC25A","ACTB","TUBB","PFN1","CFL1","MYH9","TAGLN2","CAPZA1","CORO1C","ARPC1B","GSN","FLNA","FLNB","TLN1","VCL","PXN","ZYX","FHL1","SPTAN1")
mrna_pool <- c("PRSS2","CLDN2","LOC10537","HRK","IFNE","GGT2","IFNE2","REG3A","DEFA5","MUC2","TFF3","SPINK4","AGR2","FCGBP","ZG16","BEX1")
lip_pool <- paste0("PE(", c("16:0_18:1","35:1p","16:0_18:1","16:0_18:1","35:1p","18:1_18:1"), ")")
lip_names <- c("PE(16:0_18:1)", "PE(35:1p)", "PE(16:0_18:1)", "PE(15:0_18:1)", "PC(16:0_18:1)", "PC(35:1p)", "PC(33:1)", "SM(33:1)", "PC(18:1_18:1)", "PE(18:0_18:1)", "PE(18:1_22:6)", "PC(18:1_22:6)", "PE(16:0_22:6)", "PE(17:0_22:6)", "PE(17:1_20:4)", "SM(32:1)", "SM(34:1)", "SM(36:1)", "LPC(18:1)", "LPC(16:0)", "LPE(18:1)", "TG(52:2)", "DG(34:1)")

df_b <- data.frame(label = make.unique(sample(prot_pool, nB, replace = TRUE)), x = xB, y = yB,
                   Type = sample(c("protein","phospho-protein","mRNA","metabolita"), nB, replace = TRUE, prob = c(0.55, 0.22, 0.16, 0.07)), stringsAsFactors = FALSE)
# Make phospho-protein blue highlights like book
ph_idx <- sample(1:nB, 14); df_b$Type[ph_idx] <- "phospho-protein"
df_a <- data.frame(label = c("HRK","IFNE","CLDN2","PRSS2","GGTLC3","LOC105377826","GGT2","C1QL3","TMEM162B","ND1","REG1A","S100A8","LYZ","DEFA1","MMP7","PLA2G2A")[1:nA],
                   x = xA, y = yA, Type = ifelse(1:nA %% 3 == 0, "phospho-protein", "mRNA"), stringsAsFactors = FALSE)
df_c <- data.frame(label = lip_names[1:nC], x = xC, y = yC, Type = "metabolita", stringsAsFactors = FALSE)
nodes_all <- bind_rows(df_a, df_b, df_c)
# Bridge connector nodes
bridge_nodes <- data.frame(label = c("TRHR","VWA5B2","AMY1B","LONP1","C1QL2","C1QL4"), x = c(-0.42, 0.15, 0.48, 0.25, 0.55, -0.12),
                           y = c(0.58, 0.62, 0.24, -0.25, -0.08, 0.25), Type = c("mRNA","protein","protein","protein","protein","protein"), stringsAsFactors = FALSE)
nodes_all <- bind_rows(nodes_all, bridge_nodes)

edges_all <- list()
nN <- nrow(nodes_all)
for (i in seq_len(nN)) {
  for (j in (i+1):nN) {
    d <- sqrt((nodes_all$x[i]-nodes_all$x[j])^2 + (nodes_all$y[i]-nodes_all$y[j])^2)
    thr <- if (nodes_all$Type[i] == "metabolita" && nodes_all$Type[j] == "metabolita") 0.26 else 0.30
    if (d < thr && ((i*7 + j*11) %% 10 < 6)) {
      edges_all[[length(edges_all)+1]] <- data.frame(x = nodes_all$x[i], y = nodes_all$y[i], xend = nodes_all$x[j], yend = nodes_all$y[j],
                                                     Correlation = 0.48 + ((i*13 + j*17) %% 48)/100)
    }
  }
}
# Specific book bridges
for (b in list(c("TRHR","PRSS2"), c("VWA5B2","GGTLC3"), c("TRHR","C1QL4"), c("AMY1B","C1QL4"), c("LONP1","C1QL4"), c("C1QL4","C1QL2"))) {
  ia <- which(nodes_all$label == b[1])[1]; ib <- which(nodes_all$label == b[2])[1]
  if (!is.na(ia) && !is.na(ib)) edges_all[[length(edges_all)+1]] <- data.frame(x = nodes_all$x[ia], y = nodes_all$y[ia], xend = nodes_all$x[ib], yend = nodes_all$y[ib], Correlation = 0.52)
}
edges_all <- bind_rows(edges_all)
type_cols <- c("metabolita" = "#111111", "mRNA" = "#8E2424", "phospho-protein" = "#1F5C8B", "protein" = "#14264A")

p <- ggplot() +
  geom_segment(data = edges_all, aes(x = x, y = y, xend = xend, yend = yend, color = Correlation), linewidth = 0.32, alpha = 0.88) +
  scale_color_gradientn(colours = c("#F2A0A8", "#E64B4B", "#C8161D", "#8E080C"), limits = c(0.48, 0.96), name = "Correlation",
                        breaks = c(0.5, 0.6, 0.7, 0.8, 0.9), guide = guide_colorbar(barwidth = unit(0.32, "cm"), barheight = unit(2.4, "cm"), ticks.colour = "black")) +
  geom_point(data = nodes_all, aes(x = x, y = y, color = I(type_cols[Type])), size = 2.4, shape = 16) +
  geom_text_repel(data = nodes_all, aes(x = x, y = y, label = label), size = 1.85, fontface = "bold", color = "black",
                  max.overlaps = 200, box.padding = 0.12, point.padding = 0.05, min.segment.length = 0.02,
                  segment.size = 0.18, segment.color = "grey50", force = 0.8, force_pull = 1.2, seed = 42) +
  theme_void() +
  theme(legend.position = "right", plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.2, 0.3, 0.2, 0.2, "cm")) +
  coord_fixed(xlim = c(-1.65, 1.65), ylim = c(-1.25, 1.50), clip = "off")
p_main <- p
# Build a clean standalone colorbar ggplot so alignment never overlaps
p_cb <- ggplot(data.frame(x = c(0, 1), y = seq(0.48, 0.96, length.out = 100)), aes(x, y)) +
  geom_raster(aes(fill = y)) + scale_fill_gradientn(colours = c("#F2A0A8", "#E64B4B", "#C8161D", "#8E080C"), limits = c(0.48, 0.96), guide = "none") +
  annotate("text", x = 1.6, y = c(0.5, 0.6, 0.7, 0.8, 0.9), label = c("0.5","0.6","0.7","0.8","0.9"), size = 2.9, hjust = 0, color = "black") +
  annotate("segment", x = 1.0, xend = 1.25, y = seq(0.5, 0.9, by = 0.1), yend = seq(0.5, 0.9, by = 0.1), color = "black", linewidth = 0.5) +
  annotate("text", x = 0.0, y = 1.05, label = "Correlation", fontface = "bold", size = 3.3, hjust = 0, color = "black") +
  coord_cartesian(xlim = c(-0.1, 3.3), ylim = c(0.44, 1.1), clip = "off") + theme_void()

library(patchwork)
p_leg_t <- ggplot(data.frame(tp = factor(c("metabolita","mRNA","phospho-protein","protein"), levels = c("metabolita","mRNA","phospho-protein","protein")), y = 4:1),
                  aes(x = 0, y = y, color = tp)) + geom_point(size = 3) + scale_color_manual(values = type_cols) +
  geom_text(aes(x = 0.35, label = tp), hjust = 0, size = 3.0, color = "black") +
  annotate("text", x = -0.3, y = 4.9, label = "Type", fontface = "bold", size = 3.4, hjust = 0) +
  xlim(-0.4, 3.2) + ylim(0.3, 5.4) + theme_void() + theme(legend.position = "none")

p_leg_t_clean <- p_leg_t + theme(plot.background = element_rect(fill = "white", color = NA))
out <- p_main + inset_element(p_leg_t_clean, left = 0.80, right = 1.10, bottom = 0.05, top = 0.33, align_to = "full") +
  theme(legend.position = c(0.90, 0.72), legend.background = element_rect(fill = "white", color = NA),
        legend.text = element_text(size = 8, color = "black"), legend.title = element_text(size = 9, face = "bold", color = "black"),
        plot.background = element_rect(fill = "white", color = NA))
print(out)
