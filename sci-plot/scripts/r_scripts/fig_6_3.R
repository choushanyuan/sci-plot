# @figsize 8.4 6.4
suppressPackageStartupMessages({library(ggplot2); library(ggstar)})
if (!exists("is.waive", mode = "function")) is.waive <- function(x) inherits(x, "waiver")
order_shp <- c(26, 27, 28, 29, 30, 21, 22, 23, 24, 25, 16, 17, 18, 19, 20,
               11, 12, 13, 14, 15, 6, 7, 8, 9, 10, 1, 2, 3, 4, 5)
order_nm <- c("thin triangle", "anise star4", "square diamond", "plus filled", "antiparallelogram",
              "rectangle", "triangle star", "regular triangle down", "hexagonal star", "ellipse",
              "heart", "left-triangle1", "right-triangle1", "left-triangle2", "right-triangle2",
              "regular triangle", "rhombus", "square", "four-pointed star", "circle",
              "hexagon", "regular heptagon", "regular octagon", "anise star2", "anise star3",
              "pentagram", "magen david", "seven pointed star", "anise star", "regular pentagon")
idx <- seq_len(30)
df <- data.frame(x = (idx - 1) %% 5, y = -((idx - 1) %/% 5) * 1.4, shp = order_shp, nm = order_nm)
star_layers <- lapply(seq_len(nrow(df)), function(i) {
  ggstar::geom_star(data = df[i, ], mapping = aes(x = x, y = y), starshape = df$shp[i], size = 5, fill = "#D9534F", colour = "black", stroke = 0.6, show.legend = FALSE, inherit.aes = FALSE)
})
p <- ggplot() + star_layers +
  geom_text(data = df, aes(x = x, y = y - 0.42, label = shp), size = 3.1, colour = "black") +
  geom_text(data = df, aes(x = x, y = y + 0.55, label = nm), size = 2.6, fontface = "bold", colour = "black") +
  scale_x_continuous(limits = c(-0.7, 4.7)) +
  scale_y_continuous(limits = c(-7.4, 1.2)) +
  theme_void()
print(p)
