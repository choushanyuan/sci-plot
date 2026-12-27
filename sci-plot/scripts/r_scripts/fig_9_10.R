# @figsize 9.6 5.4
suppressPackageStartupMessages({library(tidyverse); library(ggbump)})
sig_names <- c("ORACLE", "Li JAMA Oncol 2017", "Li Sci Rep 2022", "Wang Front Immunol 2022",
               "Jin J Immunol Res 2022", "Song Sci Rep 2022", "Zhao Lung Cancer 2020")
# Ranks for each signature across 5 metrics (each column a permutation of 1..7)
rk_mat <- rbind(
  c(1, 2, 1, 1, 1), # ORACLE
  c(2, 1, 5, 3, 2), # Li JAMA Oncol 2017
  c(3, 5, 3, 5, 3), # Li Sci Rep 2022
  c(4, 4, 2, 2, 4), # Wang Front Immunol 2022
  c(5, 7, 6, 6, 5), # Jin J Immunol Res 2022
  c(6, 3, 7, 4, 6), # Song Sci Rep 2022
  c(7, 6, 4, 7, 7)  # Zhao Lung Cancer 2020
)
rownames(rk_mat) <- sig_names
vals_by_n <- list(
  c("19%", "25%", "26%", "28%", "30%", "30%", "44%"),
  c("0.765", "0.757", "0.592", "0.573", "0.364", "0.271", "0.216"),
  c("0.36", "0.49", "0.58", "0.62", "0.63", "0.9", "1.3"),
  c("1.34", "1.64", "1.65", "1.71", "2.11", "2.33", "2.81"),
  c("1.25", "4", "4", "4", "4.25", "4.25", "6.25")
)
rows <- list()
for (j in seq_along(sig_names)) {
  s <- sig_names[j]
  rks <- rk_mat[s, ]
  for (n in 1:5) {
    rows[[length(rows) + 1]] <- data.frame(signature = s, n = n, rank = rks[n], value = vals_by_n[[n]][rks[n]])
  }
}
dff <- do.call(rbind, rows)
p <- dff %>% ggplot(aes(n, rank)) +
  geom_bump(aes(color = signature), size = 2, smooth = 10, show.legend = FALSE) +
  geom_point(aes(fill = signature), size = 6, pch = 21, color = "black", stroke = 1, show.legend = FALSE) +
  geom_text(aes(label = value), color = "black", nudge_y = 0.4, vjust = 0.5, hjust = 0.5, size = 10, size.unit = "pt") +
  geom_point(data = tibble(x = 0.8, y = 1:7), aes(x = x, y = y), inherit.aes = FALSE,
             color = "black", fill = "white", size = 6, stroke = 1, pch = 21) +
  geom_text(data = tibble(x = 0.8, y = 1:7), aes(x = x, y = y, label = y), inherit.aes = FALSE, color = "black") +
  geom_text(data = dff %>% filter(n == 5), aes(label = signature, color = signature, x = 5.1, y = rank),
            nudge_y = 0, nudge_x = 0, size = 10, size.unit = "pt", hjust = 0, show.legend = FALSE) +
  scale_y_reverse() +
  scale_x_continuous(breaks = c(1, 2, 3, 4, 5),
                     labels = c("Discordant rate", "AUC", "Expression SD", "Least Biopsy", "mean")) +
  scale_color_manual(values = c("#E31A1C", "#228B22", "#1F78B4", "#FDB462", "#8B658B", "#4876FF", "#00BFFF", "#EE82EE")) +
  scale_fill_manual(values = c("#E31A1C", "#228B22", "#1F78B4", "#FDB462", "#8B658B", "#4876FF", "#00BFFF", "#EE82EE")) +
  coord_cartesian(clip = "off") +
  labs(x = "Four metrics examining tumor sampling bias", y = "Ranking") +
  theme(plot.margin = margin(c(0.5, 3.6, 0.5, 0.5), unit = "cm"), axis.ticks = element_blank(),
        axis.text.y = element_blank(), axis.text.x = element_text(color = "black", margin = margin(b = 0.5, unit = "cm")),
        panel.background = element_blank(), plot.background = element_blank())
print(p)
