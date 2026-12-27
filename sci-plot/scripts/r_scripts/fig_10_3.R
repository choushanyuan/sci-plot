# @figsize 8.8 6.2

suppressPackageStartupMessages({library(tidyverse); library(ggforce)})
gdp <- data.frame(
  country = c("France", "Finland", "Denmark", "Czech Republic", "Croatia", "Bulgaria",
              "Bosnia and Herzegovina", "Belgium", "Austria", "Albania"),
  `1952_lifeExp` = c(67, 67, 71, 67, 61, 60, 54, 68, 67, 55),
  `2007_lifeExp` = c(81, 79, 78, 76, 76, 73, 75, 79, 80, 76),
  mean = c(74.3, 73.0, 74.4, 71.5, 70.1, 69.7, 67.7, 73.6, 73.1, 68.4),
  difference = c(14, 12, 7, 9, 15, 13, 21, 11, 13, 21),
  type = c("A", "A", "A", "A", "B", "B", "B", "A", "A", "B"),
  check.names = FALSE, stringsAsFactors = FALSE
)
# Set factor levels reversed so France is at the top on y axis
gdp$country <- factor(gdp$country, levels = rev(gdp$country))
p <- gdp %>% ggplot() +
  geom_link(aes(x = `1952_lifeExp`, xend = `2007_lifeExp`, y = country, yend = country),
            linewidth = 4.8, lineend = "round", color = "#7294D4") +
  geom_point(aes(x = `1952_lifeExp`, y = country), color = "white", size = 3.4) +
  geom_point(aes(x = `2007_lifeExp`, y = country), color = "white", size = 3.4) +
  geom_text(aes(x = `1952_lifeExp`, y = country, label = `1952_lifeExp`), color = "black", size = 3, fontface = "bold", nudge_x = -1.6) +
  geom_text(aes(x = `2007_lifeExp`, y = country, label = `2007_lifeExp`), color = "black", size = 3, fontface = "bold", nudge_x = 1.6) +
  geom_text(aes(x = 50, y = country, label = mean), hjust = 0.5, size = 3, fontface = "bold", color = "black") +
  geom_point(aes(x = 44.5, y = country, fill = type), size = 8.5, pch = 21, show.legend = FALSE) +
  geom_text(aes(x = 44.5, y = country, label = difference), size = 3.0, color = "white") +
  scale_fill_manual(values = c("#5785C1", "#FBA72A")) +
  coord_cartesian(clip = "off", xlim = c(38, 86), ylim = c(0.2, 11.2)) +
  theme(legend.position = "top",
        axis.ticks = element_blank(), axis.text.x = element_blank(),
        axis.text.y = element_text(color = "grey30", face = "bold", size = 10),
        axis.title = element_blank(), panel.background = element_rect(fill = "white", color = NA),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(20, 14, 6, 8)) +
  annotate("text", x = 50, y = 11.05, label = "mean", color = "#8AB64B", hjust = 0.5, size = 3.8, fontface = "bold") +
  annotate("text", x = 44.5, y = 11.05, label = "difference", color = "#EDB749", hjust = 0.5, size = 3.6, fontface = "bold") +
  annotate("segment", x = 53.5, xend = 82.5, y = 10.55, yend = 10.55, linewidth = 0.5, color = "grey75") +
  annotate("text", x = c(53.5, 82.5), y = 10.95, label = c("1952", "2007"), size = 3.2, fontface = "bold", color = "grey45") +
  annotate("text", x = 67.5, y = 11.35, label = "The lifeExp of European countries from 1952 to 2007",
           color = "#3CB2EC", hjust = 0.5, size = 4.2, fontface = "bold")
print(p)
