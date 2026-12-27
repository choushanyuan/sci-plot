# @figsize 8.8 7.8
suppressPackageStartupMessages({library(tidyverse); library(ggstream)})
age_labels <- paste0(c("20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54",
                       "55-59", "60-64", "65-69", "70-74", "75-79", "80-84", "85-89", "90-94", "95+"), " years")
rei_lvls <- c("Alcohol use", "Behavioral risks", "Drug use", "High body-mass index",
              "High fasting plasma glucose", "Metabolic risks", "Smoking", "Tobacco")
# Age profile peaking at 65-69 years
prof <- c(0.03, 0.05, 0.09, 0.16, 0.28, 0.45, 0.68, 0.92, 1.12, 1.25, 1.05, 0.78, 0.50, 0.28, 0.13, 0.05)
rei_prop <- c(0.08, 0.10, 0.06, 0.20, 0.16, 0.12, 0.14, 0.14)
rows <- list()
for (sx in c("Female", "Male")) {
  scale_s <- if (sx == "Female") 0.36 else 0.85
  for (k in seq_along(age_labels)) {
    for (j in seq_along(rei_lvls)) {
      val <- prof[k] * rei_prop[j] * scale_s * runif(1, 0.85, 1.15)
      rows[[length(rows) + 1]] <- data.frame(sort = k, age = age_labels[k], val = val, rei = rei_lvls[j], sex = sx, stringsAsFactors = FALSE)
    }
  }
}
df <- do.call(rbind, rows)
df$rei <- factor(df$rei, levels = rev(rei_lvls))
p <- ggplot(df, aes(sort, val, fill = rei)) +
  geom_stream(extra_span = 0.01, true_range = "both") +
  scale_x_continuous(limits = c(1, 16), expand = c(0, 0), breaks = seq(1, 16, 1), labels = age_labels) +
  facet_wrap(vars(sex), nrow = 1, scale = "free_x") +
  scale_fill_manual(values = rev(c("#ef8a47", "#f7aa58", "#ffd06f", "#ffe6b7", "#aadce0", "#72bcd5", "#528fad", "#376795"))) +
  coord_flip() +
  theme(axis.title = element_blank(), axis.line.x = element_blank(),
        axis.ticks.y = element_blank(), strip.background = element_rect(fill = NA),
        strip.text = element_text(face = "bold", size = 11), axis.text.y = element_text(color = "black", size = 8.5),
        panel.spacing.x = unit(0.5, "cm"), plot.margin = unit(c(0.5, 0.5, 0.5, 0.5), "cm"),
        legend.title = element_text(size = 9), legend.text = element_text(size = 8))
print(p)
