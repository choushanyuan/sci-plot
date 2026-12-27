# @figsize 6.0 4.8
suppressPackageStartupMessages({library(ggplot2); library(RColorBrewer)})
data <- data.frame(category = c("A", "B", "C", "D", "E"), value = c(3, 7, 2, 9, 4))
p <- ggplot(data, aes(x = category, y = value, fill = category)) +
  geom_bar(stat = "identity", show.legend = FALSE, color = "black", linewidth = 0.3) +
  scale_fill_brewer(palette = "Set1") +
  theme_minimal()
print(p)
