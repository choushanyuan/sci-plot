# @figsize 8.8 6.8

suppressPackageStartupMessages({library(tidyverse); library(ggwordcloud); library(wordcloud2); library(RColorBrewer)})
data("demoFreq", package = "wordcloud2")
set.seed(42)
wc_df <- demoFreq %>% filter(freq > 0) %>% head(220)
soft_cols <- c("#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000",
               "#7E6148", "#B09C85", "#2E9AD0", "#E6B422", "#58A55C", "#A569BD", "#E377C2", "#5F9EA0")
wc_df$col_grp <- sample(soft_cols, nrow(wc_df), replace = TRUE)
# Assign warm pastels for tiny words so cloud looks like classic pastel wordcloud
tiny_pastel <- c("#F4A582", "#A6D9E0", "#B8D8A8", "#D9B3D9", "#F7D27A", "#9BC4E2", "#E6A8C0", "#C8BFE7", "#B2E0D4", "#F6B26B")
wc_df$col_grp[wc_df$freq < quantile(wc_df$freq, 0.55)] <- sample(tiny_pastel, sum(wc_df$freq < quantile(wc_df$freq, 0.55)), replace = TRUE)
names(soft_cols) <- soft_cols
p <- ggplot(wc_df, aes(label = word, size = freq)) +
  geom_text_wordcloud_area(aes(color = col_grp), shape = "oval", eccentricity = 1.35, area_corr_power = 1.0) +
  scale_size_area(max_size = 34) +
  scale_color_identity() +
  theme_void() +
  theme(plot.background = element_rect(fill = "white", color = NA), plot.margin = margin(0.2, 0.2, 0.2, 0.2, unit = "cm"))
print(p)
