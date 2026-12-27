# @figsize 6.6 5.2
suppressPackageStartupMessages(library(tidyverse))
p <- ggplot(mtcars, aes(wt, mpg)) +
  geom_point() +
  geom_text(aes(label = rownames(mtcars)), size = 10, size.unit = "pt") +
  theme(axis.text = element_text(size = 10), text = element_text(family = "Microsoft YaHei")) +
  labs(x = "汽车质量", y = "油耗")
print(p)
