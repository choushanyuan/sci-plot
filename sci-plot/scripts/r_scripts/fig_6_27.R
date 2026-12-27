# @figsize 9.6 4.8
suppressPackageStartupMessages({library(ggplot2); library(patchwork)})
df <- data.frame(dose = c("D0.5", "D1", "D2"), len = c(13.2, 22.7, 26.1))
pa <- ggplot(df, aes(dose, len)) + geom_bar(stat = "identity", width = 0.5, color = "red", fill = "#7294D4") +
  labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
df$dose <- factor(df$dose, levels = c("D2", "D1", "D0.5"))
pb <- ggplot(df, aes(dose, len, fill = dose)) + geom_bar(stat = "identity") +
  geom_text(aes(label = len), vjust = 1, hjust = 0.5, color = "white") +
  scale_fill_manual(values = c("#7294D4", "#F98400", "#3B9AB2")) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.03))) + theme_classic() +
  labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
pa + pb
