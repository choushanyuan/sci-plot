# @figsize 11.2 5.2

suppressPackageStartupMessages({library(gt); library(gtExtras); library(dplyr); library(patchwork); library(scales)})
tbl3 <- data.frame(
  Gene = c("EGFR", "KRAS", "TP53", "MYC", "BRAF", "PIK3CA", "PTEN", "ALK"),
  Cohort_A = c(18.5, 24.2, 42.6, 9.8, 7.1, 12.4, 11.2, 4.6),
  Cohort_B = c(21.0, 19.8, 38.4, 12.6, 8.5, 10.1, 14.7, 6.2),
  HR = c(1.42, 1.65, 1.88, 1.29, 1.15, 1.31, 0.76, 0.92),
  CI = c("1.08-1.87", "1.24-2.20", "1.45-2.44", "0.96-1.74", "0.84-1.58", "0.98-1.75", "0.56-1.03", "0.67-1.26"),
  P = c("0.011", "<0.001", "<0.001", "0.092", "0.39", "0.068", "0.078", "0.63"),
  stringsAsFactors = FALSE
)
gt_tbl <- tbl3 %>% gt() %>%
  tab_header(title = md("**Table 3. Mutation prevalence and hazard ratios in two cohorts**")) %>%
  tab_spanner(label = "Mutation rate (%)", columns = c(Cohort_A, Cohort_B)) %>%
  fmt_number(columns = c(Cohort_A, Cohort_B, HR), decimals = 2) %>%
  cols_label(Cohort_A = "Cohort A", Cohort_B = "Cohort B", HR = "HR", CI = "95% CI", P = "P value") %>%
  data_color(columns = c(Cohort_A, Cohort_B), colors = col_numeric(palette = c("#FFFFFF", "#BDD7E7", "#3182BD"), domain = c(0, 45))) %>%
  tab_style(style = cell_text(weight = "bold", color = "#B22222"), locations = cells_body(columns = P, rows = P == "<0.001")) %>%
  tab_options(table.border.top.color = "black", table.border.bottom.color = "black",
              column_labels.border.bottom.color = "black", table.width = pct(100))
g_tb <- gt::as_gtable(gt_tbl)
out <- patchwork::wrap_elements(full = g_tb)
print(out)
