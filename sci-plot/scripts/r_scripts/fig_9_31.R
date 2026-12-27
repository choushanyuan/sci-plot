# @figsize 9.4 6.6
suppressPackageStartupMessages({library(tidyverse); library(scales); library(MetBrewer)})

make_fishery_df <- function(seed = 29) {
  set.seed(seed)
  ents <- c("Bangladesh", "China", "Egypt", "India", "Indonesia", "Japan", "Norway", "Philippines", "South Korea", "Vietnam")
  years <- 1960:2012
  cats <- c("cephalopods", "crustaceans", "demersal_fish", "freshwater_fish", "marine_fish", "pelagic_fish")
  out_list <- list()
  for (e in ents) {
    n_y <- length(years)
    t <- (years - 1960) / 52
    if (e == "China") {
      base <- c(0.3, 0.4, 0.8, 4.0, 1.2, 1.8) * 1e6
      grow <- c(4.5, 24, 6.0, 46, 8.5, 8.5) * 1e6
      mat_e <- sapply(1:6, function(k) base[k] + grow[k] * (t^(1.2 + 0.08 * k)) + runif(n_y, -0.08, 0.08) * grow[k])
    } else if (e == "Japan") {
      peak <- exp(-((years - 1985) / 18)^2)
      mat_e <- sapply(1:6, function(k) (0.6 + 1.8 * peak) * c(0.45, 0.06, 2.6, 0.04, 3.2, 3.6)[k] * 1e6 * (1 + runif(n_y, -0.12, 0.12)))
    } else {
      scales <- switch(e,
        Bangladesh = c(0.08, 0.04, 0.05, 0.4, 0.08, 0.18),
        Egypt = c(0.02, 0.08, 0.02, 0.5, 0.05, 0.08),
        India = c(0.12, 0.35, 1.1, 0.6, 2.4, 1.4),
        Indonesia = c(0.25, 0.35, 1.2, 1.4, 2.8, 1.5),
        Norway = c(0.01, 0.01, 2.2, 0.02, 2.6, 0.8),
        Philippines = c(0.06, 0.12, 0.8, 0.5, 1.6, 0.9),
        "South Korea" = c(0.15, 0.12, 0.9, 0.04, 1.8, 1.1),
        Vietnam = c(0.05, 0.2, 0.15, 1.8, 0.4, 0.5))
      scales <- as.numeric(scales)
      mult <- (0.55 + 1.1 * t^0.9) * 1e6
      mat_e <- sapply(1:6, function(k) scales[k] * mult * (1 + 0.14 * sin(years / 2.5 + k) + runif(n_y, -0.1, 0.1)))
    }
    colnames(mat_e) <- cats
    out_list[[e]] <- data.frame(entity = e, year = years, mat_e, check.names = FALSE)
  }
  do.call(rbind, out_list)
}

df <- make_fishery_df(29)
df$entity <- factor(df$entity, levels = sort(unique(df$entity)))
df_pct <- df %>% tidyr::pivot_longer(-c(entity, year)) %>%
  dplyr::group_by(name, year) %>%
  dplyr::mutate(total_value = sum(value), pct = value / total_value) %>%
  dplyr::ungroup() %>%
  dplyr::arrange(name, year, entity) %>%
  dplyr::group_by(name, year) %>%
  dplyr::mutate(y_upper = cumsum(pct), y_lower = y_upper - pct) %>%
  dplyr::ungroup() %>%
  dplyr::arrange(name, entity, year)

p <- ggplot(df_pct, aes(x = year, group = entity)) +
  geom_ribbon(aes(ymin = y_lower, ymax = y_upper, fill = entity), color = NA) +
  facet_wrap(. ~ name, ncol = 3) +
  scale_x_continuous(expand = c(0, 0)) +
  scale_y_continuous(limits = c(0, 1), breaks = seq(0, 1, by = 0.25),
                     labels = function(x) ifelse(x == 0, "0", sprintf("%.2f", x)), expand = c(0, 0)) +
  scale_fill_manual(values = c("#BD3106", "#D2610C", "#E18A0E", "#EAAA0A", "#DDB505", "#6B7B12", "#A0B590", "#A9C0C5", "#7991AF", "#454B87")) +
  labs(x = NULL, y = NULL) + theme_classic() +
  theme(strip.background = element_blank(), strip.text = element_text(face = "bold", size = 9)) +
  guides(fill = guide_legend(ncol = 1))
print(p)
