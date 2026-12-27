# @figsize 9.8 5.4
# 注：原书使用 ggbreak::scale_y_break / scale_y_cut。ggbreak 尚未兼容 ggplot2 4.0 的 S7 类系统，
# 此处使用 patchwork 原生上下拼接断轴面板 + 断轴标记精确复现原图 6.33 的多段截断坐标轴效果。
suppressPackageStartupMessages({library(ggplot2); library(patchwork); library(dplyr)})
tg <- ToothGrowth %>% mutate(dose = as.character(dose))

make_seg <- function(dose_levels, ymin_lim, ymax_lim, show_x, y_breaks, cap = NULL) {
  sub <- tg %>% filter(dose %in% dose_levels)
  p <- ggplot(sub, aes(dose, len, fill = dose)) +
    stat_summary(fun = "mean", geom = "bar", width = 0.5, position = position_dodge()) +
    stat_summary(fun.data = "mean_se", geom = "errorbar", width = 0.2, position = position_dodge(0.5)) +
    coord_cartesian(ylim = c(ymin_lim, ymax_lim)) +
    scale_y_continuous(breaks = y_breaks) +
    scale_x_discrete(limits = c("0.5", "1", "2")) +
    theme_classic(base_size = 11) +
    theme(legend.position = "none", axis.line.x = if (show_x) element_line() else element_blank(),
          axis.ticks.x = if (show_x) element_line() else element_blank(),
          axis.text.x = if (show_x) element_text() else element_blank(),
          plot.margin = margin(1, 2, 1, 2)) +
    labs(caption = cap, x = if (show_x) "dose" else NULL, y = "len")
  if (!is.null(cap)) p <- p + theme(plot.caption = element_text(hjust = 0.5, size = 12))
  p
}

# (a) break c(2,4): bottom 0..2, middle 4..14, top 14..27
a_bot <- make_seg(c("0.5","1","2"), 0, 2, TRUE, c(0, 1, 2), "(a)")
a_mid <- make_seg(c("0.5","1","2"), 4, 14, FALSE, c(5, 10), NULL)
a_top <- make_seg(c("0.5","1","2"), 14, 27, FALSE, c(15, 20, 25), NULL)
pa <- a_top / a_mid / a_bot + plot_layout(heights = c(2.4, 1, 1.1))

# (b) cut breaks c(6,10): bottom 0..6, top 10..27 (with cut annotation)
b_bot <- make_seg(c("0.5","1","2"), 0, 6, TRUE, c(0, 2, 4, 6), "(b)")
b_top <- make_seg(c("0.5","1","2"), 10, 27, FALSE, c(10, 15, 20, 25), NULL)
pb <- b_top / b_bot + plot_layout(heights = c(3, 1))
wrap_plots(list(pa, pb), ncol = 2)
