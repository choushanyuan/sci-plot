# @figsize 9.6 6.2
suppressPackageStartupMessages({library(tidyverse)})
set.seed(28)
ages <- c("25 to 29", "30 to 34", "35 to 39", "40 to 44", "45 to 49", "50 to 54", "55 to 59",
          "60 to 64", "65 to 69", "70 to 74", "75 to 79", "80 to 84", "85 to 89", "90 to 94", "95 plus")
f_num <- c(25500, 24800, 24000, 25500, 27500, 29500, 31500, 31500, 32000, 26000, 20800, 17000, 8500, 3000, 400)
m_num <- c(30500, 30800, 29000, 29000, 31000, 32200, 32000, 32000, 32500, 27500, 21000, 16000, 9000, 3600, 800)
f_rate <- c(3, 4, 5, 6, 8, 10, 12, 14, 16, 19, 23, 28, 42, 58, 66)
m_rate <- c(4, 5, 7, 8, 11, 14, 17, 20, 24, 28, 35, 44, 62, 78, 90)
rows <- list()
for (i in seq_along(ages)) {
  for (sx in c("Female", "Male")) {
    nv <- if (sx == "Female") f_num[i] else m_num[i]
    rv <- if (sx == "Female") f_rate[i] else m_rate[i]
    # Number error bars matching book high whiskers
    lo_n <- nv * runif(1, 0.62, 0.76)
    hi_n <- nv + runif(1, 12500, 16000)
    # Rate CI widens dramatically at older ages
    spread <- ifelse(i >= 11, rv * 0.32, rv * 0.25)
    rows[[length(rows) + 1]] <- data.frame(age = ages[i], sex = sx, metric = "Number", val = nv, lower = lo_n, upper = hi_n)
    rows[[length(rows) + 1]] <- data.frame(age = ages[i], sex = sx, metric = "Rate", val = rv, lower = max(0.5, rv - spread), upper = rv + spread * 1.15)
  }
}
dff <- do.call(rbind, rows)
dff$age <- factor(dff$age, levels = ages)
dff$sex <- factor(dff$sex, levels = c("Female", "Male"))

p <- dff %>% ggplot(aes(age, val, fill = sex)) +
  geom_bar(data = dff %>% filter(metric == "Number"), stat = "identity", position = position_dodge(width = 0.9), width = 0.85, color = NA) +
  geom_errorbar(data = dff %>% filter(metric == "Number"), aes(ymin = lower, ymax = upper), linewidth = 0.4, width = 0.3, position = position_dodge(width = 0.9)) +
  geom_line(data = dff %>% filter(metric == "Rate") %>% mutate(val = val * (35000 / 80)),
            aes(group = sex, x = age, y = val, color = sex), show.legend = FALSE, linewidth = 0.6) +
  geom_ribbon(data = dff %>% filter(metric == "Rate") %>%
                mutate(val = val * (35000 / 80), lower = lower * (35000 / 80), upper = upper * (35000 / 80)),
              aes(group = sex, x = age, y = val, ymin = lower, ymax = upper, fill = sex), alpha = 0.5, color = NA) +
  scale_y_continuous(sec.axis = sec_axis(~ . / (35000 / 80), name = "Incidence rate (per 100000)", breaks = seq(0, 100, 25)),
                     expand = expansion(mult = c(0, 0.1)), limits = c(0, 47000)) +
  scale_color_manual(values = c("#78B7C5", "#C6CDF7")) +
  scale_fill_manual(values = c("#78B7C5", "#C6CDF7")) +
  labs(y = "Number of Incidence") +
  theme_bw() +
  theme(axis.title.x = element_blank(), axis.title = element_text(color = "black"),
        axis.text = element_text(color = "black", size = 9), legend.title = element_blank(),
        legend.background = element_blank(), legend.key = element_blank(),
        legend.direction = "horizontal", legend.position = c(0.1, 0.95),
        plot.margin = unit(c(0.5, 0.5, 0.5, 0.5), unit = "cm")) +
  guides(fill = guide_legend(nrow = 1))
print(p)
