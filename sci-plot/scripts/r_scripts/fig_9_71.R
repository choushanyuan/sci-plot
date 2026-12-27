# @figsize 8.4 7.6

suppressPackageStartupMessages({library(tidyverse); library(gggenes)})
data("example_genes", package = "gggenes")
p <- ggplot(example_genes, aes(xmin = start, xmax = end, y = molecule, fill = gene)) +
  geom_gene_arrow(arrowhead_height = unit(3, "mm"), arrowhead_width = unit(2, "mm")) +
  facet_wrap(~ molecule, scales = "free", ncol = 1) +
  scale_fill_brewer(palette = "Paired") +
  theme_genes() +
  theme(axis.text = element_text(color = "black"), axis.text.y = element_blank(),
        legend.position = "none", plot.background = element_rect(fill = "white", color = NA))
print(p)
