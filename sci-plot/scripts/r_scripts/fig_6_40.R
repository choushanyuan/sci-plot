# @figsize 9.8 4.8
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
df <- data.frame(category = c("A", "B", "C", "D"), value = c(25, 5, 15, 25))
pa <- ggplot(df, aes(x = "", y = value, fill = category)) +
  geom_bar(width = 1, stat = "identity") + coord_polar("y") + theme_void() + labs(caption = "(a)")
df$percentage <- df$value / sum(df$value) * 100
pb <- ggplot(df, aes(x = "", y = value, fill = category)) +
  geom_bar(width = 1, stat = "identity") + coord_polar("y") +
  geom_text(aes(label = paste0(category, "\n", round(percentage, 1), "%")), position = position_stack(vjust = 0.5)) +
  theme_void() + theme(legend.position = "none") + labs(caption = "(b)")
th <- theme(plot.caption = element_text(hjust = 0.5, size = 12))
wrap_plots(list(pa + th, pb + th), ncol = 2)
