# @figsize 9.2 8.4
suppressPackageStartupMessages({library(tidyverse); library(ggridges); library(gapminder)})
df <- as_tibble(gapminder) %>% filter(continent %in% c("Asia", "Europe"))
# Order countries by mean lifeExp within continent like book figure (sorted bottom-to-top)
df <- df %>% mutate(country = fct_reorder(country, lifeExp, .fun = mean))
p <- df %>% ggplot(aes(y = country, x = lifeExp, fill = continent)) +
  geom_density_ridges(scale = 3, color = "white", linewidth = 0.5, show.legend = FALSE) +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0)) +
  facet_wrap(vars(continent), scales = "free_y", ncol = 2) +
  scale_fill_manual(values = c("#7294D4", "#F98400")) +
  labs(x = NULL, y = NULL) + theme_minimal() +
  theme(strip.text = element_text(color = "black", face = "bold", size = 11),
        axis.text = element_text(color = "black", size = 6.5), axis.title = element_blank(),
        panel.grid.major.y = element_blank())
print(p)
