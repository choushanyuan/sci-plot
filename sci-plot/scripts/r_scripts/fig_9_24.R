# @figsize 8.8 6.6
suppressPackageStartupMessages({library(tidyverse); library(ggchicklet); library(scales); library(MetBrewer)})
set.seed(24)
phyla <- c("Proteobacteria", "Bacteroidetes", "Cyanobacteria", "Actinobacteria", "Firmicutes",
           "Planctomycetes", "Chlamydiae", "PhylaUnknown", "others", "Verrucomicrobia",
           "Fusobacteria", "Spirochaetae", "Lentisphaerae")
rows <- list()
for (k in 1:24) {
  smp <- paste0("RW_", k)
  p1 <- runif(1, 36, 50)
  p2 <- runif(1, 40, 52)
  p3 <- 100 - p1 - p2
  vals <- c(p1, p2, p3, rep(0.2, 10)); names(vals) <- phyla
  for (nm in phyla) rows[[length(rows) + 1]] <- data.frame(Type = "Rearing Water", Samples = smp, Taxa = nm, number = vals[[nm]] / 100)
}
df <- do.call(rbind, rows)
df$Taxa <- factor(df$Taxa, levels = unique(df$Taxa))
p <- df %>% ggplot(aes(Samples, number, fill = Taxa)) +
  geom_chicklet(width = 0.75) +
  scale_fill_manual(values = met.brewer("Redon", 13)) +
  labs(x = NULL, y = "Percent Phyla Abundance", fill = "Phylum") +
  scale_y_continuous(expand = c(0, 0), labels = scales::percent, limits = c(0, 1.05)) +
  theme(axis.text.x = element_blank(), axis.ticks.x = element_blank(), legend.key = element_blank(),
        legend.key.width = unit(0.6, "cm"), legend.key.height = unit(0.4, "cm"),
        panel.grid.major = element_blank(), panel.grid.minor = element_blank(), panel.background = element_blank(),
        legend.text = element_text(size = 7.5))
print(p)
