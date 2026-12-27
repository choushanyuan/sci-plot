# @figsize 9.2 6.4
suppressPackageStartupMessages({library(tidyverse); library(ggtext); library(ggprism); library(MetBrewer)})
ages <- paste0(c("20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54",
                 "55-59", "60-64", "65-69", "70-74", "75-79", "80-84", "85-89", "90-94", "95+"), " years")
reis <- c("Alcohol use", "Behavioral risks", "Drug use", "High body-mass index",
          "High fasting plasma glucose", "Metabolic risks", "Smoking", "Tobacco")
set.seed(5)
age_w <- c(0.08, 0.11, 0.18, 0.30, 0.45, 0.68, 0.92, 1.25, 1.55, 1.80, 1.65, 1.30, 0.88, 0.50, 0.24, 0.12)
rei_w <- c(0.05, 0.04, 0.03, 0.14, 0.18, 0.28, 0.14, 0.14)
mat_m <- outer(age_w, rei_w) * 0.95
mat_f <- mat_m * runif(16 * 8, 0.85, 1.15)
rows <- list()
for (i in seq_along(ages)) {
  for (j in seq_along(reis)) {
    rows[[length(rows) + 1]] <- data.frame(age = ages[i], rei = reis[j], sex = "Male", val = mat_m[i, j])
    rows[[length(rows) + 1]] <- data.frame(age = ages[i], rei = reis[j], sex = "Female", val = mat_f[i, j])
  }
}
df <- do.call(rbind, rows) %>%
  mutate(val = case_when(sex == "Male" ~ val, TRUE ~ -val))
df$age <- factor(df$age, levels = ages)
df$rei <- factor(df$rei, levels = reis)

p <- ggplot() +
  geom_col(data = df, aes(x = age, y = val, fill = rei), width = 0.92) +
  scale_fill_manual(values = met.brewer("Monet", 8)) +
  scale_y_continuous(guide = "prism_minor", expand = c(0, 0), limits = c(-2, 2), breaks = seq(-2, 2, 0.5)) +
  geom_hline(yintercept = 0, linetype = 2, color = "white") +
  labs(y = "DALYs (millions)", x = NULL) + coord_flip() +
  theme(axis.text.y = element_text(size = 7.5, margin = margin(r = 1)),
        axis.text.x = element_text(size = 8, margin = margin(t = 8)),
        axis.title.x = element_text(size = 11, margin = margin(t = 8), face = "bold"),
        plot.margin = unit(c(0.3, 0.3, 0.3, 0.3), units = "cm"),
        panel.background = element_blank(), prism.ticks.length.y = unit(2, "pt"),
        prism.ticks.length.x = unit(-5, "pt"), axis.line = element_line(color = "black"),
        axis.ticks.length.x = unit(-0.2, "cm"), legend.key = element_blank(),
        legend.background = element_blank(), legend.title = element_blank(),
        legend.spacing.x = unit(0.1, "cm"), legend.key.width = unit(0.4, "cm"),
        legend.key.height = unit(0.4, "cm"), legend.position = c(0.001, 1.02),
        legend.justification = c(0, 1), legend.text = element_text(size = 6.5), legend.direction = "vertical", legend.box.spacing = unit(0, "pt")) +
  annotate(geom = "text", x = 16, y = 0.55, label = "Males", size = 4, fontface = "bold") +
  annotate(geom = "text", x = 16, y = -0.55, label = "Females", size = 4, fontface = "bold")
print(p)
