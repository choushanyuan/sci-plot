# @figsize 9.4 6.2
suppressPackageStartupMessages({library(scico); library(ggplot2)})
p <- scico::scico_palette_show() + theme(legend.position = "none")
print(p)
