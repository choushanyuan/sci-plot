# @figsize 6.8 5.6
suppressPackageStartupMessages(library(ggplot2))
p <- ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
  geom_point() +
  labs(x = NULL, y = "Width", title = "iris", subtitle = "Length-Width", caption = "data:comes from iris") +
  annotate(geom = "text", x = I(0.5), y = I(0.5), label = "some text", size = 8, alpha = 0.5) +
  annotate(geom = "segment", x = 4.5, xend = 7.5, y = 2.5, yend = 4, color = "red", size = 1) +
  annotate(geom = "curve", x = 4.5, xend = 5, y = 4, yend = 4.2, arrow = arrow(type = "closed", length = unit(0.15, "inches"))) +
  theme_classic()
print(p)