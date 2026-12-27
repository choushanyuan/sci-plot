# @figsize 10.5 4.8

suppressPackageStartupMessages({library(gt); library(gtExtras); library(dplyr); library(patchwork); library(scales)})
tbl2 <- data.frame(
  Variable = c("CD3+ T cells", "CD4+ T cells", "CD8+ T cells", "B cells", "NK cells", "Monocytes", "Neutrophils", "Dendritic cells"),
  Mean = c(1420, 860, 540, 210, 265, 410, 3650, 38),
  SD = c(285, 192, 135, 68, 112, 96, 820, 12),
  Pct = c(62.5, 38.2, 24.1, 8.6, 10.8, 14.5, 58.2, 1.4),
  P_value = c(0.002, 0.015, 0.043, 0.21, 0.08, 0.12, 0.003, 0.62),
  stringsAsFactors = FALSE
)
gt_tbl <- tbl2 %>%
  gt() %>%
  fmt_number(columns = c(Mean, SD, Pct), decimals = 1) %>%
  fmt_number(columns = P_value, decimals = 3) %>%
  tab_header(title = md("**Table 2. Immune cell subset quantification and statistics**")) %>%
  tab_spanner(label = "Cell abundance", columns = c(Mean, SD, Pct)) %>%
  data_color(columns = Mean, colors = col_numeric(palette = c("#E3F2FD", "#64B5F6", "#1565C0"), domain = NULL)) %>%
  gtExtras::gt_highlight_rows(rows = P_value < 0.05, fill = "#FDE2E1", font_weight = "bold") %>%
  cols_label(Variable = "Cell subset", Mean = "Mean", SD = "SD", Pct = "Percentage (%)", P_value = "P value") %>%
  tab_options(table.border.top.color = "black", table.border.bottom.color = "black",
              column_labels.border.bottom.color = "black", table.width = pct(100), table.font.size = px(11))
g_tb <- tryCatch(gt::as_gtable(gt_tbl), error = function(e) NULL)
if (is.null(g_tb)) g_tb <- tryCatch(gt::as_gtable(print(gt_tbl)), error = function(e) NULL)
out <- patchwork::wrap_elements(full = g_tb)
print(out)
