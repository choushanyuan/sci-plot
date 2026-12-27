# @figsize 8.0 7.4
suppressPackageStartupMessages({library(tidyverse); library(ggtext); library(ggrepel)})
set.seed(42)
left_genes <- c("SELENOP", "APOE", "C1QA", "C1QC", "C1QB", "SLC40A1", "CD163L1", "MRC1", "CCL18", "CXCL12", "MMP9", "TNFRSF21")
right_genes <- c("APOBEC3A", "GBP1", "GBP5", "GBP2", "GBP4", "IFIT2", "IFIT3", "ISG15", "CXCL10", "MX1", "OAS3", "OASL", "FCGR1B", "IFIT5", "IL27", "CXCL11")
low_left <- c("CCL18", "FN1", "CRABP2", "CCL7", "FOXA1", "NGFR", "CLEC6A", "IDO1")
# Hand-place labelled genes to match book Fig 9.12 positions
lab_df <- data.frame(
  GeneName = c("SELENOP", "APOE", "C1QA", "C1QB", "C1QC", "SLC40A1", "CD163L1", "MRC1", "CCL18", "CXCL12", "MMP9",
               "TNFRSF21", "SCARB1", "GD163", "NRAA3",
               "APOBEC3A", "GBP1", "GBP5", "GBP2", "GBP4", "IFIT2", "IFIT3", "ISG15", "CXCL10", "MX1", "OAS3",
               "OASL", "FCGR1B", "IDO1", "IFIT1", "IFIT5", "CLEC6A", "IL27", "CCL7", "CXCL11", "FN1", "CRABP2", "FOXA1", "NGFR"),
  avg_log2FC = c(-4.8, -5.4, -3.8, -4.2, -3.4, -3.7, -3.0, -2.2, -8.2, -2.5, -3.1, -1.5, -1.2, -1.8, -0.8,
                 1.0, 0.9, 2.2, 0.8, 1.1, 1.6, 2.1, 0.7, 2.8, 1.2, 1.4, 1.8, 2.3, 3.2, 2.6, 1.5, 0.5, 1.6, 2.4, 1.2, 2.9, 3.5, 2.0, 4.4),
  p_val = 10^(-c(42, 40, 38, 38, 37, 34, 25, 21, 15, 14, 13, 10, 7, 9, 8,
                  43, 35, 33, 25, 24, 23, 22, 21, 22, 18, 17, 15, 14, 11, 8, 7, 5, 3.5, 4.5, 3, 1.8, 2.5, 1.2, 4))
)
n_bg <- 2600
bg_fc <- c(rnorm(2200, 0, 0.75), runif(200, -7, -1.1), runif(200, 1.1, 5.5))
bg_pv <- c(rexp(2200, rate = 0.45) + 0.02, runif(200, 1.4, 9), runif(200, 1.4, 18))
bg <- data.frame(GeneName = paste0("BG", seq_len(length(bg_fc))), avg_log2FC = bg_fc, p_val = 10^(-pmin(38, bg_pv)))
df <- bind_rows(lab_df, bg)
dff <- df %>% mutate(type = case_when(
  avg_log2FC >= 1 & p_val <= 0.05 ~ "up",
  avg_log2FC <= -1 & p_val <= 0.05 ~ "down",
  TRUE ~ "nodiff"))
gene_id <- dff %>% filter(GeneName %in% lab_df$GeneName)
p <- dff %>% ggplot(aes(x = avg_log2FC, y = -log10(p_val))) +
  geom_point(aes(color = type), alpha = 0.6, shape = 16, size = 1) +
  geom_hline(yintercept = -log10(0.05), linetype = "dashed") +
  geom_vline(xintercept = c(-log2(2), log2(2)), linetype = "dashed") + # book typo had log2(2) twice; original plot shows -1 and +1
  geom_text_repel(data = gene_id, aes(label = GeneName), nudge_y = 1, size = 2.8, seed = 42,
                  segment.size = 0.4, segment.color = "black", max.overlaps = 40, box.padding = 0.25) +
  scale_color_manual(values = c("up" = "#8E44ADFF", "down" = "#0c7156", "nodiff" = "grey"), breaks = c("down", "nodiff", "up")) +
  labs(x = "Macro-C1QC log<sub>2</sub>(FC) Macro-IFIT1", y = "-log<sub>10</sub>(P value)") +
  guides(color = guide_legend(position = "inside", override.aes = list(size = 4, shape = 19))) +
  theme_test() +
  theme(axis.title.x = element_markdown(color = "black"), axis.title.y = element_markdown(color = "black"),
        axis.text = element_text(color = "black"), legend.background = element_blank(), legend.key = element_blank(),
        legend.title = element_blank(), legend.position.inside = c(0.1, 0.9))
print(p)
