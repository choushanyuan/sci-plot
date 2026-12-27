# @figsize 7.8 7.2
suppressPackageStartupMessages({library(tidyverse); library(geomtextpath)})
heart_disease <- rep(10, 12)
respiratory_diseases <- c(22, 38, 12, 30, 8, 10, 14, 16, 34, 26, 12, 10)
all_other <- c(46, 34, 38, 36, 42, 40, 44, 36, 28, 40, 48, 62)
df <- data.frame(month = 1:12, heart_disease, respiratory_diseases, all_other) %>%
  pivot_longer(cols = c("heart_disease", "respiratory_diseases", "all_other"),
               names_to = "cause", values_to = "number") %>%
  group_by(month) %>%
  mutate(label_y = sum(number), month = factor(month.abb[month], levels = month.abb)) %>%
  ungroup()
df$cause <- factor(df$cause, levels = rev(unique(df$cause)))
p <- df %>% ggplot(aes(x = month, y = number, fill = cause)) +
  geom_col(color = "grey30", width = 1) +
  geom_textpath(aes(label = month, y = label_y), vjust = 1.2, size = 3.8, color = "black") +
  scale_fill_manual(name = NULL, values = c("#C6CDF4", "#E6A0C4", "#81A88D"),
                    labels = c("All other deaths", "Respiratory diseases", "Heart disease")) +
  theme_void() + theme(legend.position = "bottom",
                       legend.background = element_blank(),
                       legend.text = element_text(color = "black", size = 9),
                       legend.direction = "horizontal", plot.margin = margin(0.4, 0.4, 0.4, 0.4, "cm")) +
  coord_polar(clip = "off") + ylim(0, 125)
print(p)
