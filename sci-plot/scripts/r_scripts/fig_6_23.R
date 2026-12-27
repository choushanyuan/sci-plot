# @figsize 9.8 4.8
suppressPackageStartupMessages({library(ggplot2); library(patchwork); library(geomtextpath)})
dataset <- data.frame(dose = c("D0.5", "D0.5", "D1", "D1", "D2", "D2"),
                      supp = c("OJ", "VC", "OJ", "VC", "OJ", "VC"),
                      value = c(13.2, 7.98, 22.7, 16.8, 26.1, 25))
pa <- dataset %>% ggplot(aes(dose, value, color = supp, group = supp)) +
  geom_line(aes(linetype = supp)) + geom_point() + coord_cartesian(clip = "off") +
  geom_text(data = subset(dataset, dose == "D2"), aes(label = supp), nudge_x = 0.12, fontface = "bold", show.legend = FALSE) +
  theme_classic() + theme(legend.position = "none", plot.caption = element_text(hjust = 0.5, size = 12)) +
  labs(caption = "(a)")
pb <- ggplot(economics, aes(date, unemploy)) +
  geom_textline(linecolour = "grey", size = 4, vjust = -1.5, label = "1990s Decline", text_smoothing = 30) +
  theme_classic() + theme(plot.caption = element_text(hjust = 0.5, size = 12)) +
  labs(caption = "(b)")
pa + pb
