# @figsize 12.4 4.8
suppressPackageStartupMessages({library(tidyverse); library(ggrepel)})
set.seed(105)
chr_lens <- round(seq(245, 58, length.out = 29) * 1e6)
SNP_names <- c("RBM8A", "LOC782039", "ATP5ME", "LUZP6", "LARP7", "PET100", "CNTLN",
               "SEC61B", "ZUP1", "EIF5B", "NRXN3", "FAM161A", "COMMD3", "LOC112448833",
               "LOC112441655", "ZNF706", "DEGS1", "COX6B1", "TAF15", "NOVA1", "LOC100848941",
               "PBX2", "FUS", "CAPNS1", "ACADVL", "SNURF", "CSNK2B", "MARVELD1",
               "FAU", "CFL1", "LOC101902301", "CHCHD7")
target_chs <- c(3, 4, 4, 5, 5, 5, 5, 5, 6, 6, 7, 8, 8, 8, 9, 9, 10, 11, 11, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 28, 29)
target_lp <- c(12.5, 14.8, 11.2, 13.8, 15.6, 10.8, 11.9, 10.2, 11.6, 10.4, 15.4, 11.8, 13.4, 12.2, 13.8, 11.6,
               12.8, 11.4, 10.6, 16.5, 18.5, 14.6, 15.2, 17.8, 19.4, 13.6, 14.2, 15.8, 13.4, 14.8, 15.2, 13.9)
tot <- 0
lst <- list()
for (ch in 1:29) {
  L <- chr_lens[ch]
  n_snp <- 1500
  bp <- sort(runif(n_snp, 1, L))
  lp <- pmin(11.2, rexp(n_snp, rate = 0.36) + runif(n_snp, 0, 2.0))
  lst[[ch]] <- data.frame(CHR = ch, BP = bp, lp = lp, x = bp + tot, SNP = paste0("rs", ch*100000 + 1:n_snp), stringsAsFactors = FALSE)
  tot <- tot + L
}
twas <- bind_rows(lst)
for (k in seq_along(SNP_names)) {
  ch <- target_chs[k]
  rows_k <- which(twas$CHR == ch)
  r_idx <- rows_k[max(1, round(length(rows_k) * ((k %% 11 + 1) / 13)))]
  twas$SNP[r_idx] <- SNP_names[k]
  twas$lp[r_idx] <- target_lp[k]
}
axis_df <- twas %>% group_by(CHR) %>% summarise(center = mean(range(x)), xend = max(x), .groups = "drop")
# Find unique Chromosome centers for label offsets
axis_c <- twas %>% group_by(CHR) %>% summarise(minx = min(x), maxx = max(x), center = (min(x)+max(x))/2, .groups = "drop")
x_lbl_pos <- axis_c$maxx[nrow(axis_c)] - 2.0e6

p <- ggplot(twas, aes(x = x, y = lp)) +
  geom_point(aes(color = as.factor(CHR)), size = 0.62, alpha = 0.88) +
  scale_color_manual(values = rep(c("#B395BD", "#EA8379", "#7DAEE0"), 10)) +
  geom_hline(yintercept = 5.57, color = "#D73027", linewidth = 0.45) +
  geom_hline(yintercept = 4.22, color = "#2166AC", linewidth = 0.45) +
  geom_text_repel(data = twas %>% filter(SNP %in% SNP_names), aes(label = SNP, x = x, y = lp),
                  min.segment.length = 0, seed = 42, box.padding = 0.26, size = 2.5, max.overlaps = 45, fontface = "bold", color = "black") +
  annotate("text", x = axis_c$maxx[nrow(axis_c)] * 1.01, y = 5.85, label = "italic(p) == 3.0 %*% 10^-6", parse = TRUE, hjust = 0, size = 3.2, color = "#D73027") +
  annotate("text", x = axis_c$maxx[nrow(axis_c)] * 1.01, y = 3.95, label = "italic(p) == 6.0 %*% 10^-5", parse = TRUE, hjust = 0, size = 3.2, color = "#2166AC") +
  scale_x_continuous(breaks = axis_c$center, labels = axis_c$CHR, expand = c(0.005, 0)) +
  scale_y_continuous(limits = c(0, 14.5), breaks = c(0, 5, 10), expand = c(0, 0)) +
  coord_cartesian(xlim = c(0, axis_c$maxx[nrow(axis_c)] * 1.09), clip = "off") +
  labs(y = expression(paste("-log"[10], "(", italic(p), ")")), x = "Chromosome") +
  theme_bw(base_size = 11) +
  theme(panel.grid = element_blank(), panel.border = element_blank(),
        axis.line = element_line(color = "black", linewidth = 0.6),
        axis.text = element_text(color = "black", size = 8),
        axis.title = element_text(face = "bold", size = 11, color = "black"),
        legend.position = "none",
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.2, 0.3, 0.2, 0.2, "cm"))
print(p)
