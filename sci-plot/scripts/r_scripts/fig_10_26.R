# @figsize 9.2 8.4

suppressPackageStartupMessages({library(tidyverse); library(RColorBrewer); library(linkET); library(vegan)})
data("varechem", package = "vegan")
data("varespec", package = "vegan")

mantel <- mantel_test(varespec, varechem,
                      spec_select = list(Spec01 = 1:7, Spec02 = 8:18, Spec03 = 19:20)) %>%
  mutate(rd = cut(r, breaks = c(-Inf, 0.2, 0.4, Inf), labels = c("< 0.2", "0.2-0.4", "≥ 0.4")),
         pd = cut(p, breaks = c(-Inf, 0.01, 0.05, Inf), labels = c("< 0.01", "0.01-0.05", "≥ 0.05")),
         sign = ifelse(r > 0, "Positive", "Negative"))

p <- qcorrplot(correlate(varechem, method = "spearman"), diag = FALSE, type = "lower") +
  geom_tile(color = "white") +
  geom_mark(size = 2.3, sep = "\n") +
  geom_couple(aes(colour = pd, size = rd, linetype = sign), data = mantel,
              label.colour = "black", curvature = nice_curvature(0.15), nudge_x = 0.2,
              label.fontface = 2, label.size = 3.8, drop = TRUE) +
  scale_fill_gradientn(colours = c("#1D2B53", "#2C4D75", "#6E8CA0", "#C9C2B8", "#C26A4A", "#9C3222", "#5E1412"), limits = c(-0.35, 0.45), breaks = c(-0.4, -0.2, 0, 0.2, 0.4)) +
  scale_size_manual(values = c(0.7, 1.4, 2.8)) +
  scale_linetype_manual(values = c("Positive" = 1, "Negative" = 2)) +
  scale_colour_manual(values = c("#7A2222", "#B0583E", "#C9BEBE")) +
  guides(linetype = guide_legend(title = "Mantel's r sign", order = 1),
         size = guide_legend(title = "Mantel's r abs", order = 2),
         colour = guide_legend(title = "Mantel's p", order = 3),
         fill = guide_colorbar(title = "Spearman's r", order = 4)) +
  theme(plot.margin = unit(c(0.5, 0, 0, 0.5), units = "cm"),
        legend.background = element_blank(), legend.key = element_blank(),
        legend.spacing.y = unit(-0.1, "cm"),
        legend.title = element_text(color = "black", face = "bold", size = 9),
        legend.text = element_text(color = "black", size = 8),
        axis.text = element_text(color = "black", size = 8))
print(p)