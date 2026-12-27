# @figsize 6.2 5.2
suppressPackageStartupMessages(library(ggplot2))
df <- data.frame(category = c("A", "B", "C", "D"), value = c(25, 5, 15, 25))
df$percentage <- df$value / sum(df$value) * 100
# Original book labels: A 35.7%, B 7.1%, C 21.4%, D 35.7% (or type label)
p <- ggplot(df, aes(x = 1, y = value, fill = category)) +
  geom_bar(width = 1, stat = "identity") +
  geom_text(aes(x = 1, label = paste0(category, "\n", round(percentage, 1), "%")), position = position_stack(vjust = 0.5), size = 4) +
  coord_radial(theta = "y", inner.radius = 0.6, expand = FALSE) +
  theme_void() + labs(fill = "type") + theme(legend.position = "right")
print(p)
