# @figsize 10.4 6.4
# @mode scratch
suppressPackageStartupMessages({library(tidyverse); library(corrplot); library(ComplexHeatmap); library(grid)})
vars16 <- c("android", "bf", "bmi", "bw", "cho", "fat", "fatmass", "ffm_bw", "fiber", "kcal", "PA", "pro", "sat", "sodium", "sugar", "vaf")
set.seed(47)
mat <- matrix(runif(8 * 16, 0, 0.55), nrow = 8, ncol = 16)
colnames(mat) <- vars16
rownames(mat) <- paste0("Factor", 1:8)
# Strong corner bars like book 3D heatmap (some tall dark-green cubes bottom-left)
mat[8, 1] <- 0.66; mat[7, 1] <- 0.62; mat[6, 1] <- 0.5
mat[5, 1] <- 0.45; mat[8, 2] <- 0.25
# Build linear gradient palette from PRGn-like black-green to light lavender (book colorbar: 0 dark, 0.6 white-lavender)
col_fun <- circlize::colorRamp2(c(0, 0.2, 0.4, 0.6), c("#12352B", "#4D5D57", "#9E93A6", "#F4EFF5"))
ht3d <- Heatmap3D(mat, name = "mat", column_title = " ",
                  row_names_gp = gpar(fontsize = 10),
                  column_names_gp = gpar(fontsize = 10),
                  column_title_gp = gpar(fontsize = 11),
                  row_order = NULL, col = col_fun, bar_max_length = unit(1.3, "cm"))
ht3d <- draw(ht3d, heatmap_legend_side = "right")
