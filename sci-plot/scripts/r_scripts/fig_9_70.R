# @figsize 7.8 7.4
suppressPackageStartupMessages({library(ggwordcloud); library(wordcloud2); library(RColorBrewer); library(png); library(ggplot2); library(dplyr)})
data("demoFreq", package = "wordcloud2")
df_wc <- demoFreq %>% head(360)
heart_mask <- png::readPNG(system.file("extdata", "hearth.png", package = "ggwordcloud"))
p <- ggplot(df_wc, aes(label = word, size = freq, color = log(freq))) +
  geom_text_wordcloud_area(mask = heart_mask, rm_outside = TRUE, eccentricity = 1.0) +
  scale_size_area(max_size = 26) +
  scale_color_gradientn(colours = rev(RColorBrewer::brewer.pal(10, "RdBu")), name = NULL) +
  theme_void() +
  theme(panel.grid = element_blank(), axis.text = element_blank(), axis.title = element_blank(),
        legend.position = "none", plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.2, 0.2, 0.2, 0.2, unit = "cm"))
print(p)
