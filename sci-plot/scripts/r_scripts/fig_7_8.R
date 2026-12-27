# @figsize 8.6 7.8
# @mode scratch
suppressPackageStartupMessages({library(ggplot2); library(dplyr); library(tidyr); library(grid)})
suppressPackageStartupMessages({library(tidyverse); library(survival); library(survminer)})
lung_df <- as.data.frame(survival::lung)
lung_df$sex_f <- factor(ifelse(lung_df$sex == 1, "Male", "Female"), levels = c("Female", "Male"))
fit <- survfit(Surv(time, status) ~ sex_f, data = lung_df)
p_surv <- ggsurvplot(
  fit, data = lung_df,
  pval = FALSE, conf.int = TRUE, risk.table = TRUE,
  risk.table.col = "strata", risk.table.height = 0.22,
  risk.table.title = "At Risk", risk.table.y.text.col = TRUE,
  surv.median.line = "hv", surv.scale = "percent",
  linetype = c("solid", "solid"), palette = c("#A68A8A", "#2E3B4E"),
  size = 0.9, xlab = "Time (Days)", ylab = "Survival Probability",
  legend.title = "", legend.labs = c("Female", "Male"),
  break.time.by = 200, xlim = c(0, 900),
  ggtheme = theme_bw(base_size = 12) + theme(
    panel.grid.minor = element_blank(), panel.grid.major = element_line(color = "#E5E5E5"),
    panel.border = element_rect(color = "black", fill = NA),
    legend.position = c(0.80, 0.94), legend.background = element_blank(),
    axis.title = element_text(face = "bold", color = "black"),
    axis.text = element_text(color = "black")
  ),
  tables.theme = theme_cleantable(base_size = 11) + theme(plot.title = element_text(size = 11))
)
p_surv$plot <- p_surv$plot + guides(fill = "none")
print(p_surv)
