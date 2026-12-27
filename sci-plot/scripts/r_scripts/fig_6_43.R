# @figsize 7.4 5.2
suppressPackageStartupMessages({library(plotrix)})
df <- data.frame(type = c("A", "B", "C", "D"), value = c(25, 5, 15, 25))
df$label <- sprintf("%s: %.2f%%", df$type, df$value / sum(df$value) * 100)
# pie3D draws from 12 o'clock clockwise? Use startangle = pi/2 to align labels with top sectors
pie3D(df$value, radius = 1.5,
      col = c("#E54E21", "#5b7314", "#c3d6ce", "#89a6bb"),
      height = 0.25, labels = df$label, labelcol = "black", labelcex = 1,
      theta = pi / 5, border = "white", startangle = 90)
