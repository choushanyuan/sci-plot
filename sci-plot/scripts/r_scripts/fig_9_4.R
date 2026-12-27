# @figsize 8.2 7.2
suppressPackageStartupMessages({library(tidyverse); library(palmerpenguins); library(ggpmisc)})
p <- ggplot(penguins, aes(flipper_length_mm, bill_length_mm, color = species)) +
  geom_point(aes(size = body_mass_g, color = species), alpha = 0.5) +
  stat_poly_line(formula = y ~ x, linetype = 2, se = TRUE) +
  geom_ribbon(aes(ymin = after_stat(ymin), ymax = after_stat(ymax)), alpha = 0.1,
              stat = "smooth", method = "lm", linetype = 2) +
  stat_poly_eq(formula = y ~ x, use_label(c("eq", "adj.R2", "p"), sep = "*\"; \"*"),
               size = 3, label.x = "right", label.y = "bottom", rr.digits = 3) +
  stat_poly_line(formula = y ~ x, linetype = 2, color = "black", se = FALSE) +
  stat_poly_eq(formula = y ~ x, aes(flipper_length_mm, bill_length_mm,
               label = paste(after_stat(eq.label), after_stat(adj.rr.label), after_stat(p.value.label), sep = "*\"; \"*")),
               label.x = "center", label.y = "top", size = 3, rr.digits = 3,
               inherit.aes = FALSE, geom = "text") +
  scale_color_manual(values = c("Adelie" = "#7294D4", "Chinstrap" = "#F98400", "Gentoo" = "#00A08A")) +
  annotate(geom = "text", x = 205, y = 39, label = "Adelie", size = 4, color = "#7294D4") +
  annotate(geom = "text", x = 185, y = 50, label = "Chinstrap", size = 4, color = "#F98400") +
  annotate(geom = "text", x = 228, y = 45, label = "Gentoo", size = 4, color = "#00A08A") +
  labs(x = "Flipper length (mm)\n", y = "Bill length (mm)") +
  guides(colour = "none", size = "none") +
  theme_test()
print(p)
