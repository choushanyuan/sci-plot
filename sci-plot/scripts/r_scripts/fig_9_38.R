# @figsize 8.2 6.4
# @mode scratch
suppressPackageStartupMessages({library(eulerr); library(grid)})
fit <- euler(c("A" = 845, "B" = 1336, "C" = 14, "A&B" = 57, "A&C" = 51, "B&C" = 2, "A&B&C" = 4))
grid.newpage()
plot(fit, quantities = TRUE, fill = c("#1E90FF", "#FF8C00", "#4DAF4A"), lty = 1, alpha = 0.6, labels = list(font = 2))
