# @figsize 9.4 6.6
suppressPackageStartupMessages({library(tidyverse); library(RColorBrewer); library(corrplot)})
set.seed(46)
vars16 <- c("android", "bf", "bmi", "bw", "cho", "fat", "fatmass", "ffm_bw", "fiber", "kcal", "PA", "pro", "sat", "sodium", "sugar", "vaf")
rows <- list()
for (fi in 1:8) {
  for (v in vars16) {
    # Mix strong and weak spearman correlations so many dark large bubbles with white stars
    r <- sample(c(rnorm(1, -0.35, 0.12), rnorm(1, 0.22, 0.10)), 1, prob = c(0.72, 0.28))
    r <- max(-0.5, min(0.35, r))
    lp <- if (abs(r) > 0.25) runif(1, 2.2, 4.2) else runif(1, 0.2, 1.8)
    pv <- 10^(-lp)
    padj <- min(1, pv * 1.4)
    rows[[length(rows) + 1]] <- data.frame(Factor = paste0("Factor", fi), Variable = v, Spearman = r,
                                           pvalue = pv, `p.adj` = padj, check.names = FALSE)
  }
}
df <- do.call(rbind, rows) %>%
  mutate(p_signif = as.character(symnum(`p.adj`, cutpoints = c(0, 0.001, 0.01, 0.05, 1),
                                        symbols = c("***", "**", "*", ""))))
df$Factor <- factor(df$Factor, levels = unique(df$Factor) %>% rev())
df$Variable <- factor(df$Variable, levels = vars16)
p <- ggplot(data = df, aes(Variable, Factor, color = Spearman, size = -log10(pvalue))) +
  geom_tile(color = "black", linewidth = 0.35, fill = "white", show.legend = FALSE) +
  geom_point(shape = 19) +
  geom_text(aes(label = p_signif), color = "white", vjust = 0.75, hjust = 0.5, show.legend = FALSE, size = 2.6) +
  scale_color_gradientn(colors = corrplot::COL2('PRGn')) +
  scale_size_continuous(range = c(0.6, 6.5), breaks = c(1, 2, 3)) +
  guides(size = guide_legend(position = "top", order = 2, title = "-log10(pvalue)",
                             theme = theme(legend.title.position = "top", legend.text.position = "bottom"),
                             override.aes = list(color = "black")),
         color = guide_colorbar(position = "top", order = 1, title = "Spearman",
                                keywidth = unit(4.5, "cm"), keyheight = unit(0.4, "cm"),
                                theme = theme(legend.title.position = "top", legend.text.position = "bottom"))) +
  labs(x = NULL, y = NULL) +
  theme_bw() +
  theme(axis.text.x = element_text(color = "black", angle = 45, vjust = 1, hjust = 1, size = 9),
        axis.text.y = element_text(color = "black", size = 9),
        axis.ticks = element_blank(), panel.grid = element_blank(),
        panel.background = element_blank(), plot.background = element_blank(),
        legend.background = element_blank(), legend.title = element_text(hjust = 0.5, face = "bold", size = 10),
        legend.text = element_text(size = 8),
        legend.box = "horizontal", legend.box.spacing = unit(0.5, "cm"),
        plot.margin = margin(0.5, 0.5, 0.5, 0.5, "cm")) +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0))
print(p)
