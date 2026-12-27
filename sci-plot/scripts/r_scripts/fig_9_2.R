# @figsize 8.2 8.2
suppressPackageStartupMessages({library(tidyverse); library(MetBrewer); library(packcircles); library(ggforce); library(gapminder)})
df <- as_tibble(gapminder) %>% filter(year == 2007) %>% arrange(desc(pop))
pack <- circleProgressiveLayout(df$pop, sizetype = "area")
packdf <- as.data.frame(pack) %>% mutate(id = row_number())
df2 <- bind_cols(df, packdf[, c("x", "y", "radius")]) %>%
  mutate(lbl_size = pmin(4.6, pmax(1.2, radius * 0.85)))
p <- ggplot(df2) +
  geom_circle(aes(x0 = x, y0 = y, r = radius, fill = gdpPercap), color = "black", linewidth = 0.25, alpha = 0.95) +
  geom_text(aes(x = x, y = y, label = country, size = lbl_size), color = "black", check_overlap = FALSE, lineheight = 0.85) +
  coord_fixed(ratio = 1) +
  scale_fill_gradientn(colors = met.brewer("Hiroshige")) +
  scale_size_continuous(range = c(1.3, 4.4), guide = "none") +
  labs(fill = "gdpPercap") +
  theme_void() +
  theme(panel.background = element_blank(), plot.background = element_blank(),
        axis.text = element_blank(), axis.ticks = element_blank(),
        legend.position = c(0.88, 0.22), legend.key.height = unit(1.4, "cm"))
print(p)
