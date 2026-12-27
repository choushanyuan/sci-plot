# @figsize 9.8 5.0
suppressPackageStartupMessages({library(ggplot2); library(patchwork); library(scales)})
pa <- ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
  geom_point() +
  scale_x_continuous(limits = c(4, 10), breaks = c(seq(4, 10, 2)), expand = expansion(mult = c(0, 0)),
                     name = "sepal.length", position = "top") +
  theme_classic() +
  theme(axis.text.x.bottom = element_blank(), axis.ticks.x.bottom = element_blank(),
        plot.caption.position = "plot", plot.caption = element_text(hjust = 0.5, size = 11, colour = "black")) +
  labs(caption = "(a) scale_x_continuous函数输出结果")
pb <- ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
  geom_point() +
  scale_color_manual(values = c("setosa" = "#788FCE", "versicolor" = "#E6956F", "virginica" = "#A88AD2"),
                     name = "group", limits = c("versicolor", "setosa", "virginica"), breaks = c("setosa", "virginica"),
                     labels = c("A", "B"), na.translate = FALSE) +
  theme_classic() +
  labs(x = "Sepal.Length", y = "Sepal.Width", caption = "(b) scale_color_manual()函数输出结果") +
  theme(plot.caption.position = "plot", plot.caption = element_text(hjust = 0.5, size = 11, colour = "black"))
pa + pb
