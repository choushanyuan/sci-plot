# @figsize 9.2 7.8

suppressPackageStartupMessages({library(tidyverse); library(treemapify)})
# Inline defense-system data matching book proportions & labels
mk_grp <- function(grp, nms, vals) data.frame(Ds = nms, Effector = grp, num_means = vals, stringsAsFactors = FALSE)
d1 <- mk_grp("Nucleic acid degrading",
  c("RM", "CasFinder", "Gabija", "CapRel", "DarTG", "Wadjet", "RloC", "SoFIC", "SEPs", "SEP8", "Zorya",
    "Thoeris", "AbiD", "MazEF", "Hma", "Septu", "BREX", "DRT", "TIR-ALP", "CdnG"),
  c(25, 9, 7.5, 5.5, 4.2, 3.8, 3.2, 2.4, 2.0, 1.8, 1.6, 1.4, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5))
d2 <- mk_grp("Nucleotide modifying", c("Pycsar", "CBASS-N", "Gajed", "Reva"), c(3.0, 1.8, 1.2, 0.8))
d3 <- mk_grp("Membrane disrupting", c("PfnC", "Kiawa", "Wadi-B", "Swan"), c(2.6, 1.5, 1.0, 0.7))
d4 <- mk_grp("Diverse", c("CBASS", "Retron", "pAgo", "DRT-2", "Shedu", "Abil", "SanaTA", "AbiE", "Kiwa",
                        "Hachiman", "LnaA", "Druantia", "Borg", "Card1", "Mokosh", "PrtC"), rep(c(1.3, 1.1, 0.9, 0.8), length.out = 16))
d5 <- mk_grp("Unknown", paste0("ORF", sprintf("%03d", c(12, 31, 44, 58, 73, 89, 105, 118, 129, 143, 157, 172, 188, 205, 219, 234, 251, 268, 290))),
             c(9.0, 5.2, 3.6, 2.8, 2.2, 1.8, 1.5, 1.3, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.4, 0.3))
df <- bind_rows(d1, d2, d3, d4, d5)
p <- ggplot(data = df, aes(area = num_means, fill = Effector, subgroup = Effector)) +
  geom_treemap(color = "white", linewidth = 0.4) +
  geom_treemap_text(aes(label = Ds), colour = "black", place = "topleft", size = 9, fontface = "bold") +
  geom_treemap_subgroup_text(place = "centre", grow = TRUE, alpha = 0.28, colour = "white", fontface = "bold") +
  scale_fill_manual(values = c("Nucleic acid degrading" = "#EDB942", "Nucleotide modifying" = "#51B1AE",
                               "Membrane disrupting" = "#377DBE", "Diverse" = "#CB5E65", "Unknown" = "#A6A6A6")) +
  guides(fill = guide_legend(nrow = 1, title.position = "left")) +
  labs(fill = "Effector") +
  theme(legend.position = "bottom", legend.title = element_text(face = "bold", size = 12),
        legend.text = element_text(size = 10), plot.background = element_rect(fill = "white", color = NA))
print(p)
