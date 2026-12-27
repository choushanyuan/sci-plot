# @figsize 7.2 5.0
suppressPackageStartupMessages({library(ggplot2); library(gghighlight)})
data(Orange)
p <- ggplot(Orange) +
  geom_line(aes(x = age, y = circumference, color = Tree)) +
  gghighlight(max(circumference) > 180, use_direct_label = TRUE) +
  scale_color_manual(values = c("#7294D4", "#F98400")) +
  theme_classic()
print(p)
