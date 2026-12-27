# @figsize 11.2 6.4
suppressPackageStartupMessages({library(tidyverse); library(ggprism)})
set.seed(101)
treat_names <- c("Ctrl", "HD5", "PKI 14-22", "H89", "IBMX", "RO 20-1724", "KH7",
                 "AZD4547", "AZD6244", "SP600125", "SB203580", "Gefitinib", "Bisindolylmaleimide",
                 "Rapamycin", "PI-103", "U-73122", "BAPTA-AM (5 μM)", "BAPTA-AM (10 μM)")
# Pathway mapping matching book colors: 1 white, 2-7 blue (cAMP-PKA), 8-11 rust (RAS-MAPK), 12-13 purple (EGFR-PKC), 14-15 tan-pink (PI3K-Akt-mTOR), 16-18 green (Ca2+)
grp_of <- c("white", "cAMP-PKA", "cAMP-PKA", "cAMP-PKA", "cAMP-PKA", "cAMP-PKA", "cAMP-PKA",
            "RAS-MAPK", "RAS-MAPK", "RAS-MAPK", "RAS-MAPK", "EGFR-PKC", "EGFR-PKC",
            "PI3K-Akt-mTOR", "PI3K-Akt-mTOR", "Ca2+ signaling", "Ca2+ signaling", "Ca2+ signaling")
means_vec <- c(2.2, 2.0, 16.2, 15.8, 3.8, 18.2, 14.5, 23.5, 21.0, 20.8, 20.6, 19.5, 17.2, 18.8, 20.2, 17.0, 15.6, 15.0)
rows <- list()
for (i in seq_along(treat_names)) {
  vals <- pmax(0.5, rnorm(28, means_vec[i], sd = means_vec[i]*0.24))
  for (v in vals) rows[[length(rows)+1]] <- data.frame(name = treat_names[i], value = v, group = grp_of[i], stringsAsFactors = FALSE)
}
df <- bind_rows(rows)
df$group_col <- factor(ifelse(df$group == "white", NA_character_, df$group),
                       levels = c("cAMP-PKA", "RAS-MAPK", "EGFR-PKC", "PI3K-Akt-mTOR", "Ca2+ signaling"))
df$name <- factor(df$name, levels = treat_names)
pal5 <- c("#3A5A9E", "#C94A2C", "#8C4B7C", "#D9A98C", "#2E7D32")
# Clean 3 nested brackets starting above Ctrl (x=1) like book: to PKI(3), H89(4), KH7(7)
br_df <- data.frame(x1 = c(1, 1, 1), x2 = c(3, 4, 7), y = c(28, 34, 39),
                    star = c("**", "****", "****"), ptxt = c("P = 0.0083", "p < 0.0001", "p < 0.0001"))
br_segs <- bind_rows(lapply(1:3, function(k) data.frame(x = c(br_df$x1[k], br_df$x1[k], br_df$x2[k], br_df$x2[k]),
                                                         y = c(br_df$y[k]-1.0, br_df$y[k], br_df$y[k], br_df$y[k]-1.0), gid = k)))

p <- ggplot(df, aes(name, value)) +
  geom_jitter(data = df %>% filter(group == "white"), color = "grey45", fill = "white", pch = 21, width = 0.26, size = 1.6) +
  geom_jitter(data = df %>% filter(group != "white"), aes(color = group_col, fill = group_col), width = 0.26, size = 1.6) +
  stat_summary(fun = "mean", geom = "crossbar", width = 0.72, fatten = 1, color = "black") +
  stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.24, linewidth = 0.65, color = "black") +
  geom_path(data = br_segs, aes(x = x, y = y, group = gid), color = "black", linewidth = 0.6, inherit.aes = FALSE) +
  geom_text(data = br_df, aes(x = (x1+x2)/2, y = y + 0.3, label = paste0(star, "\n", ptxt)), inherit.aes = FALSE,
            size = 2.7, color = "black", vjust = 0, lineheight = 0.95, fontface = "bold") +
  scale_color_manual(values = pal5, na.translate = FALSE, guide = "none") +
  scale_fill_manual(values = pal5, name = NULL, na.translate = FALSE) +
  scale_y_continuous(breaks = seq(0, 40, by = 10), expand = c(0, 0)) +
  coord_cartesian(ylim = c(-15, 48), xlim = c(0.3, 18.7), clip = "off") +
  annotate("segment", x = 1.6, xend = 18.3, y = -9.5, yend = -9.5, color = "black", linewidth = 0.85) +
  annotate("text", x = 10, y = -12.3, label = "+HD5", size = 4.5, fontface = "bold", color = "black") +
  labs(y = "Filopodia length per μm peri", x = NULL, title = "Filopodia generation capacity") +
  theme_classic() +
  theme(axis.text.x = element_text(angle = 50, vjust = 1, hjust = 1, color = "black", size = 9, face = "bold"),
        axis.text.y = element_text(color = "black", size = 10),
        axis.line.x = element_line(color = "black"), axis.ticks.x = element_line(color = "black"),
        axis.title.y = element_text(color = "black", face = "bold", size = 11),
        plot.title = element_text(hjust = 0.5, size = 12.5, face = "bold", color = "black"),
        legend.position = "right", legend.text = element_text(size = 9, color = "black"),
        legend.key.width = unit(0.5, "cm"), legend.key.height = unit(0.5, "cm"),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.5, 0.8, 0.8, 0.5, "cm")) +
  guides(fill = guide_legend(override.aes = list(color = NA, shape = 22, size = 3), nrow = 5, byrow = TRUE))
print(p)
