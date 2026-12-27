# @figsize 8.2 7.4

suppressPackageStartupMessages({library(tidyverse); library(ggradar); library(scales)})
if (!exists("is.waive", mode = "function")) is.waive <- function(x) inherits(x, "waiver")
d_in <- mtcars[1:4, ] %>% rownames_to_column(var = "group")
# Rescale numeric columns to 0-1 (0 min 1 max per column as standard ggradar scaling)
cols_num <- names(d_in)[-1]
d_res <- d_in
for (cc in cols_num) {
  mn <- min(d_in[[cc]]); mx <- max(d_in[[cc]])
  d_res[[cc]] <- (d_in[[cc]] - mn) / max(mx - mn, 1e-9)
}
d_res$group <- c("Mazda RX4", "Mazda RX4 Wag", "Datsun 710", "Hornet 4 Drive")

p <- ggradar(d_res,
             base.size = 4.5,
             group.point.size = 2.2,
             group.line.width = 1.0,
             fill = TRUE,
             fill.alpha = 0.25,
             plot.legend = TRUE,
             legend.position = "topright",
             legend.text.size = 12,
             axis.label.size = 3.5,
             grid.label.size = 3.5,
             group.colours = c("#E64B35", "#4DBBD5", "#00A087", "#3C5488"),
             background.circle.colour = "white",
             gridline.min.colour = "grey88",
             gridline.mid.colour = "grey88",
             gridline.max.colour = "grey50")
print(p + theme(legend.position = "top", plot.background = element_rect(fill = "white", color = NA)))
