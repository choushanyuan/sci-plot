# @figsize 10.6 6.8

suppressPackageStartupMessages({library(tidyverse); library(patchwork)})
variants_df <- tribble(
  ~id, ~Clade, ~Strain, ~Variant, ~`Variant ERG gene`,
  1, "I", "1", "M504I", "ERG11",
  2, "I", "2", "E165*(T308M)", "ERG11(+ERG3)",
  3, "I", "3", "R318", "ERG6",
  4, "I", "4", "Y177*", "ERG6",
  5, "I", "5", "Q587*", "NCP1",
  6, "I", "6", "T451fs", "NCP1",
  7, "III", "7", "T369M(G108*)", "ERG11(+ERG3)",
  8, "III", "8", "M306I", "ERG11",
  9, "III", "9", "Transl.", "NCP1",
  10, "III", "10", "K234_D236del", "ERG6",
  11, "III", "11", "Q368*", "NCP1",
  12, "III", "12", "E86fs", "ERG6",
  13, "IV", "13", "E311fs", "ERG6",
  14, "IV", "14", "E329*", "ERG6",
  15, "IV", "15", "R100fs", "ERG6",
  16, "IV", "16", "E18Q", "ERG12",
  17, "IV", "17", "R983S", "HMG1",
  18, "IV", "18", "T244N", "ERG10",
  19, "II", "19", "E429*(W182*)", "ERG11(+ERG3)"
)
drugs <- c("AMB", "POS", "FLU", "MCF", "CAS", "ANF", "5FC", "GEL")
# Construct numeric RR(AUC) matrix matching book's color pattern: AMB/POS/FLU warm red/orange, MCF/CAS/ANF cool blue, 5FC mixed, GEL blue
set.seed(125)
rr_mat <- matrix(NA_real_, nrow = 19, ncol = 8)
colnames(rr_mat) <- drugs
for (i in 1:19) {
  rr_mat[i, ] <- c(
    runif(1, 2.2, 13.5), runif(1, 1.2, 8.2), runif(1, 1.1, 6.5),
    runif(1, 0.06, 0.45), runif(1, 0.05, 0.3), runif(1, 0.04, 0.25),
    runif(1, 0.12, 1.5), runif(1, 0.05, 0.8)
  )
}
rr_mat[3, 1] <- 2.22; rr_mat[12, 6] <- 8.49; rr_mat[16, 4] <- 2.09; rr_mat[19, 3] <- 8.39; rr_mat[19, 7] <- 2.6
rr_mat[2, 2] <- 7.4; rr_mat[1, 7] <- 0.51
rr_mat[1, ] <- c(12.3, 5.77, 4.88, 0.1, 0.07, 0.4, 0.51, 0.95)
rr_mat[2, 1] <- 12.6

d_wide <- cbind(variants_df, as.data.frame(rr_mat, check.names = FALSE))
# Left table p1: use long format pivot of first 5 cols
df_tbl_long <- d_wide %>% select(1:5) %>%
  mutate(Strain = as.character(Strain)) %>%
  pivot_longer(-id, names_to = "name", values_to = "value") %>%
  mutate(name = factor(name, levels = c("Clade", "Strain", "Variant", "Variant ERG gene")))
df_tbl_long$id <- factor(df_tbl_long$id, levels = rev(unique(df_tbl_long$id)))

p1 <- ggplot(df_tbl_long, aes(name, id)) +
  geom_text(aes(label = value), size = 2.9, color = "black") +
  geom_segment(aes(x = 0.6, y = 19.5, xend = 4.5, yend = 19.5), inherit.aes = FALSE, colour = "black", linewidth = 0.8) +
  geom_segment(aes(x = 0.6, y = 13.5, xend = 4.5, yend = 13.5), inherit.aes = FALSE, colour = "black", linewidth = 0.6) +
  geom_segment(aes(x = 0.6, y = 7.5, xend = 4.5, yend = 7.5), inherit.aes = FALSE, colour = "black", linewidth = 0.6) +
  geom_segment(aes(x = 0.6, y = 1.5, xend = 4.5, yend = 1.5), inherit.aes = FALSE, colour = "black", linewidth = 0.6) +
  geom_segment(aes(x = 0.6, y = 0.5, xend = 4.5, yend = 0.5), inherit.aes = FALSE, colour = "black", linewidth = 0.8) +
  scale_x_discrete(position = "top") +
  coord_cartesian(xlim = c(0.6, 4.4), ylim = c(0.5, 19.5), clip = "off") +
  theme(panel.background = element_blank(), plot.background = element_blank(),
        axis.text.y = element_blank(), axis.ticks = element_blank(), axis.title = element_blank(),
        axis.line.x.top = element_line(color = "black", linewidth = 0.5),
        axis.text.x = element_blank(), axis.ticks.x = element_blank(),
        plot.margin = margin(0.4, 0, 0.4, 0.2, unit = "cm")) +
  labs(x = NULL, y = NULL)
# Remove inner segment aesthetics inherited (we passed inherit.aes=FALSE and explicit aes on geom_segment? geom_segment(aes(...)) uses own aes -> ok)

# Right discrete heatmap p2
df2 <- d_wide %>% select(1, 6:13) %>% pivot_longer(-id) %>%
  mutate(`RR(AUC)` = case_when(
    value > 16 ~ "> 16",
    value < 16 & value > 8 ~ "8-16",
    value < 8 & value > 4 ~ "4-8",
    value < 4 & value > 2 ~ "2-4",
    value < 2 & value > 1 ~ "1-2",
    value < 1 & value > 0.5 ~ "0.5-1",
    value < 0.5 & value > 0.25 ~ "0.25-0.5",
    value < 0.25 & value > 0.125 ~ "0.125-0.25",
    value < 0.125 & value > 0.06 ~ "0.06-0.125",
    value < 0.06 ~ "< 0.06"
  ), label_num = as.character(round(value, 2)))
lv10 <- c("> 16", "8-16", "4-8", "2-4", "1-2", "0.5-1", "0.25-0.5", "0.125-0.25", "0.06-0.125", "< 0.06")
df2$`RR(AUC)` <- factor(df2$`RR(AUC)`, levels = lv10)
df2$name <- factor(df2$name, levels = drugs)
df2$id <- factor(df2$id, levels = rev(unique(d_wide$id)))

p2 <- df2 %>% ggplot(aes(name, id)) +
  geom_tile(aes(fill = `RR(AUC)`), color = "black", linewidth = 0.4) +
  geom_hline(yintercept = 19.5, color = "black", linewidth = 0.8) +
  geom_text(aes(label = label_num), size = 2.6, color = "black") +
  scale_x_discrete(position = "top") +
  scale_y_discrete(expand = c(0, 0)) +
  scale_fill_manual(values = c("#B2182B", "#D6604D", "#F4A582", "#FDDBC7", "#FEE8C8", "#F7FCFD", "#D1E5F0", "#92C5DE", "#4393C3", "#2166AC"),
                    name = "RR(AUC)", drop = FALSE) +
  coord_cartesian(ylim = c(0.5, 19.5)) +
  theme(panel.background = element_blank(), plot.background = element_blank(),
        axis.text.y = element_blank(), axis.ticks = element_blank(), axis.title = element_blank(),
        axis.text.x = element_blank(), axis.ticks.x = element_blank(),
        legend.key.height = unit(0.36, "cm"), legend.key.width = unit(0.45, "cm"),
        legend.title = element_text(size = 8.5, face = "bold"), legend.text = element_text(size = 7.5),
        plot.margin = margin(0.4, 0.2, 0.4, 0, unit = "cm"))

out <- (p1 + p2) + plot_layout(widths = c(2.0, 1.6)) +
  plot_annotation(theme = theme(plot.background = element_rect(fill = "white", color = NA)))
print(out)