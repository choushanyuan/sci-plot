# @figsize 10.5 4.4

suppressPackageStartupMessages({library(gt); library(gtExtras); library(dplyr); library(patchwork)})
tbl_df <- data.frame(
  Group = c("Control", "Treatment A", "Treatment B", "Treatment C", "P value"),
  N = c("62", "58", "61", "57", ""),
  `Age (years)` = c("54.2 ± 8.1", "55.6 ± 7.9", "53.8 ± 8.6", "56.1 ± 7.4", "0.42"),
  `BMI (kg/m2)` = c("23.4 ± 2.6", "24.1 ± 2.9", "23.8 ± 2.7", "24.5 ± 3.0", "0.31"),
  `Systolic BP (mmHg)` = c("122.5 ± 11.3", "119.8 ± 10.5", "118.2 ± 9.8", "117.5 ± 10.2", "0.04"),
  `Heart rate (bpm)` = c("72.4 ± 8.5", "71.8 ± 7.9", "70.5 ± 8.2", "69.7 ± 7.6", "0.12"),
  `Female, n (%)` = c("32 (51.6)", "29 (50.0)", "35 (57.4)", "34 (59.6)", "0.58"),
  `Smoking, n (%)` = c("14 (22.6)", "12 (20.7)", "11 (18.0)", "10 (17.5)", "0.71"),
  check.names = FALSE, stringsAsFactors = FALSE
)

gt_tbl <- tbl_df %>%
  gt() %>%
  tab_header(title = md("**Table 1. Baseline characteristics of study participants**")) %>%
  tab_spanner(label = "Anthropometrics & Vitals", columns = c(`Age (years)`, `BMI (kg/m2)`, `Systolic BP (mmHg)`, `Heart rate (bpm)`)) %>%
  tab_style(style = cell_text(weight = "bold"), locations = cells_column_labels()) %>%
  tab_style(style = list(cell_fill(color = "#EEF3F8"), cell_text(weight = "bold")),
            locations = cells_body(rows = `Group` == "P value")) %>%
  tab_style(style = cell_fill(color = "#F7F9FC"), locations = cells_body(rows = seq(1, nrow(tbl_df), by = 2))) %>%
  tab_options(table.border.top.color = "black", table.border.bottom.color = "black",
              column_labels.border.top.color = "black", column_labels.border.bottom.color = "black",
              table.width = pct(100), table.font.size = px(11), column_labels.font.size = px(11)) %>%
  cols_width(Group ~ px(105), everything() ~ px(96))) %>%
  gt::as_gtable()
out <- patchwork::wrap_elements(full = gt_tbl)
print(out)
