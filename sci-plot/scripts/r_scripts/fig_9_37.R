# @figsize 9.4 6.2
suppressPackageStartupMessages({library(tidyverse); library(ggvenn); library(magrittr); library(cowplot); library(ggpubr)})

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
Intersect <- function(x) Reduce(intersect, x)
p1 <- list(A = xx$A, B = xx$B, C = xx$C) %>%
  ggvenn(show_percentage = TRUE, show_elements = FALSE, digits = 1, stroke_color = "white",
         fill_color = c("#1E90FF", "#FF8C00", "#4DAF4A"), set_name_color = c("#1E90FF", "#FF8C00", "#4DAF4A"))
hub <- data.frame(`hub-gene` = c("NEDD8", "MRAP", "SLC25A13", "CHCHD2"), check.names = FALSE)
p2 <- ggtexttable(hub, rows = NULL, theme = ttheme("lBlueWhite"))
out <- ggdraw() +
  draw_plot(p1, x = 0.02, y = 0.02, width = 0.70, height = 0.96) +
  draw_plot(p2, x = 0.69, y = 0.33, width = 0.27, height = 0.26)
print(out)
