# @figsize 10.2 7.4
suppressPackageStartupMessages(library(ggplot2))
library(grid)
get_leg_grob <- function(p) {
  g <- ggplot2::ggplotGrob(p)
  nm <- g$layout$name
  idx <- which(grepl("^guide-box", nm))
  if (length(idx) == 0) return(grid::nullGrob())
  g$grobs[[idx[1]]]
}
mk_p <- function(layer, aes_type = "color") {
  df <- data.frame(x = c(1, 2, 3, 1, 2, 3, 1, 2, 3), y = c(1, 2, 3, 2, 2.5, 1.5, 2.8, 1.2, 2.2),
                   grp = factor(c(rep("setosa", 3), rep("versicolor", 3), rep("virginica", 3)), levels = c("setosa", "versicolor", "virginica")))
  if (aes_type == "fill") {
    ggplot(df, aes(x, y, fill = grp, group = grp)) + layer + scale_fill_manual(values = c("#F8766D", "#00BA38", "#619CFF")) + labs(fill = NULL)
  } else {
    ggplot(df, aes(x, y, color = grp, group = grp)) + layer + scale_color_manual(values = c("#F8766D", "#00BA38", "#619CFF")) + labs(color = NULL)
  }
}
df <- data.frame(x = c(1, 2, 3, 1, 2, 3, 1, 2, 3), y = c(1, 2, 3, 2, 2.5, 1.5, 2.8, 1.2, 2.2),
                 grp = factor(c(rep("setosa", 3), rep("versicolor", 3), rep("virginica", 3)), levels = c("setosa", "versicolor", "virginica")))
p_objs <- list(
  mk_p(geom_line(linewidth = 1.2), "color") + guides(color = guide_legend(title = NULL, nrow = 3)),
  ggplot(data.frame(grp = factor(c("setosa", "versicolor", "virginica")), y = 1:3), aes(grp, y, fill = grp)) + geom_boxplot(width = 0.6, outlier.shape = NA, alpha = 0.35) + scale_fill_manual(values = c("#F8766D", "#00BA38", "#619CFF")) + labs(fill = NULL) + guides(fill = guide_legend(title = NULL)),
  mk_p(geom_pointrange(aes(ymin = y - 0.4, ymax = y + 0.4), key_glyph = "pointrange"), "color") + guides(color = guide_legend(title = NULL)),
  mk_p(geom_linerange(aes(ymin = y - 0.8, ymax = y + 0.8), key_glyph = "vpath"), "color") + guides(color = guide_legend(title = NULL, override.aes = list(linewidth = 1.5))),
  mk_p(geom_tile(aes(fill = grp), width = 0.7, height = 0.6, key_glyph = "rect"), "fill") + guides(fill = guide_legend(title = NULL)),
  mk_p(geom_crossbar(aes(ymin = y - 0.3, ymax = y + 0.3, fatten = 1), key_glyph = "crossbar"), "color") + guides(color = guide_legend(title = NULL, override.aes = list(fill = "white"))),
  mk_p(geom_label(aes(label = "a"), key_glyph = "label"), "color") + guides(color = guide_legend(title = NULL, override.aes = list(fill = "white", label.size = 0.2, size = 3))),
  mk_p(geom_polygon(aes(fill = grp, group = grp), key_glyph = "polygon"), "fill") + guides(fill = guide_legend(title = NULL)),
  mk_p(geom_smooth(aes(color = grp), method = "loess", se = FALSE, key_glyph = "smooth", formula = y ~ x), "color") + guides(color = guide_legend(title = NULL)),
  mk_p(geom_point(key_glyph = "point", size = 3), "color") + guides(color = guide_legend(title = NULL)),
  ggplot(data.frame(y = rep(1:3, each = 5), grp = rep(c("setosa", "versicolor", "virginica"), each = 5)), aes(y, fill = grp, group = grp)) + geom_dotplot(binwidth = 0.5, dotsize = 0.6, key_glyph = "dotplot") + scale_fill_manual(values = c("#F8766D", "#00BA38", "#619CFF")) + guides(fill = guide_legend(title = NULL)),
  mk_p(geom_abline(slope = 1, intercept = 1, key_glyph = "abline"), "color") + guides(color = guide_legend(title = NULL, override.aes = list(linewidth = 1.2)))
)
leg_list <- lapply(p_objs, get_leg_grob)
titles <- c("timeseries", "boxplot", "pointrange", "vpath", "rect", "crossbar", "label", "polygon", "smooth", "point", "dotplot", "abline")
grid.newpage()
pushViewport(viewport(layout = grid.layout(nrow = 3, ncol = 4)))
for (i in seq_len(12)) {
  r <- (i - 1) %/% 4 + 1
  cc <- (i - 1) %% 4 + 1
  pushViewport(viewport(layout.pos.row = r, layout.pos.col = cc))
  grid.text(titles[i], x = 0.08, y = 0.86, just = "left", gp = gpar(fontsize = 12, fontface = "bold"))
  pushViewport(viewport(x = 0.5, y = 0.40, width = 0.85, height = 0.64, just = c("centre", "centre")))
  grid.draw(leg_list[[i]])
  popViewport(2)
}
popViewport()
