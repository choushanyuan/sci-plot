# @figsize 7.4 6.8
suppressPackageStartupMessages({library(tidyverse); library(MetBrewer); library(ggtext)})
df <- data.frame(
  vegetable = c("beets", "carrots", "corn", "dill", "kale", "lettuce", "onions", "spinach"),
  value = c(145, 480, 133, 110, 106, 425, 206, 150)
) %>% arrange(value)
df$vegetable <- factor(df$vegetable, levels = df$vegetable %>% unique())
p <- df %>% ggplot(aes(x = vegetable, y = value, fill = vegetable)) +
  geom_bar(width = 0.9, stat = "identity", show.legend = FALSE, color = "white", linewidth = 0.6) +
  coord_polar(theta = "y", start = 0) +
  labs(x = NULL, y = NULL) +
  geom_text(aes(x = vegetable, y = 0, label = paste0(vegetable, ":", value)), hjust = 1.05, size = 4) +
  scale_fill_manual(values = rev(met.brewer("VanGogh2"))) +
  ylim(c(0, 600)) + theme_void() +
  theme(plot.margin = margin(0.5, 1.2, 0.5, 0.5, "cm"))
print(p)
