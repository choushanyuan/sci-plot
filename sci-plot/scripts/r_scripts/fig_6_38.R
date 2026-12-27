# @figsize 7.4 5.2
suppressPackageStartupMessages(library(ggplot2))
p <- ggplot(diamonds, aes(cut, price)) +
  geom_boxplot(outliers = FALSE, linetype = 1, width = 0.3, color = "black", staplewidth = 0.5) +
  stat_summary(geom = "point", fun = "mean", color = "black") +
  geom_text(stat = "summary", fun = mean, aes(label = round(after_stat(y), digits = 2)), size = 3, vjust = 2, color = "red") +
  theme_test()
print(p)
