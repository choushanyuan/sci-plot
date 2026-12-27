# @figsize 6.8 5.6
# @mode scratch
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr); library(grid)})
suppressPackageStartupMessages({library(tidyverse); library(ComplexHeatmap); library(grid)})
p <- iris %>% as_tibble() %>%
  ggplot(., aes(Sepal.Length, Sepal.Width, color = Species)) + geom_point(size = 1.8) +
  scale_color_manual(values = c("setosa" = "#81D1DA", "versicolor" = "#FFC284", "virginica" = "#CE99FF")) +
  theme(legend.position = "none", plot.margin = margin(0.5, 4.8, 0.5, 0.5, unit = "cm"))
col_values <- c(setosa = "#81D1DA", versicolor = "#FFC284", virginica = "#CE99FF")
graphics_list <- lapply(seq_along(col_values), function(i) {
  local({ ii <- i
    function(x, y, w, h) {
      grid.rect(x, y, width = w, height = h, gp = gpar(fill = col_values[ii], col = NA))
    }
  })
})
lgd <- Legend(labels = names(col_values), graphics = graphics_list, row_gap = unit(1.5, "mm"),
              direction = "vertical", ncol = 1, title = "Species", title_position = "topleft",
              labels_gp = gpar(col = "black", fontsize = 9), title_gp = gpar(fontsize = 10, fontface = "bold"))
grid.newpage()
print(p, newpage = FALSE)
ComplexHeatmap::draw(lgd, x = unit(0.83, "npc"), y = unit(0.5, "npc"), just = c("left", "centre"))
invisible(NULL)
