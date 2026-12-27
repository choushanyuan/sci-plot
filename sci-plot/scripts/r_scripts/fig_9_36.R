# @figsize 11.4 5.8
suppressPackageStartupMessages({library(tidyverse); library(ggvenn); library(grid); library(cowplot); library(patchwork)})

make_venn_lists <- function() {
  # Exclusive counts: A=845, B=1336, C=14, A&B=57, A&C=51, B&C=2, A&B&C=4 (total union = 2309)
  a_only <- paste0("AO_", seq_len(845))
  b_only <- paste0("BO_", seq_len(1336))
  c_only <- paste0("CO_", seq_len(14))
  ab <- paste0("AB_", seq_len(57))
  ac <- paste0("AC_", seq_len(51))
  bc <- paste0("BC_", seq_len(2))
  abc <- paste0("ABC_", seq_len(4))
  list(
    A = c(a_only, ab, ac, abc),
    B = c(b_only, ab, bc, abc),
    C = c(c_only, ac, bc, abc)
  )
}

xx <- make_venn_lists()
pa <- ggvenn(xx, show_percentage = TRUE, show_elements = FALSE, digits = 1, stroke_color = NA,
             fill_color = c("#1E90FF", "#FF8C00", "#4DAF4A"), set_name_color = c("#1E90FF", "#FF8C00", "#4DAF4A")) +
  ggtitle(NULL)
patterns <- list(
  radialGradient(c("white", "#1E90FF"), group = FALSE),
  radialGradient(c("white", "#FF8C00"), group = FALSE),
  radialGradient(c("white", "#4DAF4A"), group = FALSE))
pb <- ggvenn(xx, show_percentage = TRUE, show_elements = FALSE, digits = 1, stroke_color = NA,
             set_name_color = c("#1E90FF", "#FF8C00", "#4DAF4A")) +
  scale_fill_manual(values = patterns)
pw <- wrap_plots(list(pa, pb), ncol = 2) +
  plot_annotation(tag_levels = list(c("(a)", "(b)")), theme = theme(plot.tag = element_text(size = 14, hjust = 0.5)))
print(pw)
