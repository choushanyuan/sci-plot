# @figsize 7.4 4.4
suppressPackageStartupMessages(library(ggplot2))
data(Nile)
df <- data.frame(year = 1871:1970, level = as.vector(Nile))
p <- df %>% ggplot(aes(year, level)) +
  geom_ribbon(aes(ymin = level - 120, ymax = level + 120), fill = "#C6CDF4") +
  geom_line(color = "#7294D4") + scale_x_continuous(expand = c(0, 0)) + theme_test()
print(p)
