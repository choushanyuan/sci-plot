# @figsize 6.6 4.6
suppressPackageStartupMessages(library(ggplot2))
df <- data.frame(x = (0:25) %% 6, y = -(0:25) %/% 6, shp = 0:25)
shp_layers <- lapply(0:25, function(s) {
  d <- df[df$shp == s, ]
  if (s < 21) geom_point(data = d, shape = s, size = 5, stroke = 1.1, colour = "black")
  else geom_point(data = d, shape = s, size = 5, fill = "#F23030", colour = "black", stroke = 1.0)
})
txt_layers <- lapply(0:25, function(s) {
  d <- df[df$shp == s, ]
  geom_text(data = d, aes(x = x, y = y - 0.42, label = s), vjust = 0.5, size = 3.4, colour = "black")
})
p <- ggplot(df, aes(x, y)) + shp_layers + txt_layers +
  scale_x_continuous(limits = c(-0.6, 5.6)) +
  scale_y_continuous(limits = c(-4.7, 0.7)) +
  theme_void()
print(p)
