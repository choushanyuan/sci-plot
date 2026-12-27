# @figsize 9.8 4.8
suppressPackageStartupMessages({library(ggtext); library(tidyverse); library(patchwork)})
df <- tibble(text = c("SiO44-", "CO2", "x2+5x+Ci"), x = c(0.2, 0.1, 0.5), y = c(0.8, 0.4, 0.1))
dff <- df %>% mutate(text = case_match(text,
  "SiO44-" ~ "SiO<sub>4</sub><sup>4-</sup>",
  "CO2" ~ "CO<sub>2</sub>",
  "x2+5x+Ci" ~ "*x*<sup>2</sup> + 5*x* + *C*<sub>*i*</sub>",
  .default = text))
pa <- ggplot(dff, aes(x = x, y = y, label = text)) +
  geom_point(color = "#7294D4", size = 2) +
  geom_richtext(nudge_y = 0.028, fill = NA, label.color = NA, text.colour = "black") +
  xlim(0, 1) + ylim(0, 1) + theme_test() +
  labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pb <- iris %>% ggplot(aes(Sepal.Length, Petal.Length)) +
  geom_point(aes(fill = Species, color = Species)) +
  labs(x = "Sepal.Length<sup>[2]</sup>", y = "Petal.Length<br><span style='font-size:15pt;color:red'>iris</span>") +
  theme_classic() +
  theme(axis.title.x = element_markdown(), axis.title.y = element_markdown()) +
  labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
