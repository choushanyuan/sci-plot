# @figsize 7.0 5.0
suppressPackageStartupMessages(library(ggplot2))
dataset <- data.frame(dose = c("D0.5", "D0.5", "D1", "D1", "D2", "D2"),
                      supp = c("OJ", "VC", "OJ", "VC", "OJ", "VC"),
                      value = c(13.2, 7.98, 22.7, 16.8, 26.1, 25))
p <- dataset %>% ggplot(aes(dose, value, color = supp, group = supp)) +
  geom_line() + geom_point() + theme_classic()
print(p)
