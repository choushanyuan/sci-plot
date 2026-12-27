# @figsize 10.4 8.2

suppressPackageStartupMessages({library(tidyverse); library(ggpattern); library(ggnewscale); library(grid); library(scales)})

# Build 27 NSCLC patients' treatment trajectories matching book Fig 10.8 structure
# type levels: CR (dark green), PR (mid green), SD (pale blue), Tumour shrinkage (skyblue), PD (grey), NE (post RT), POST-EoT
# Events levels: Ongoing treatment (pch 23 diamond), Progression of disease (pch 4 cross), RT (pch 24 triangle)
set.seed(108)
pat_n <- 27
traj <- list()
# Build segments per patient (start -> week with type)
patient_defs <- list(
  list(seg = list(c(0, 6, "Tumour shrinkage"), c(6, 45, "PR")), events = list(c(45, "RT"))),
  list(seg = list(c(0, 22, "Tumour shrinkage"), c(22, 78, "PR")), events = list(c(78, "Ongoing treatment"))),
  list(seg = list(c(0, 30, "Tumour shrinkage"), c(30, 72, "CR")), events = list()),
  list(seg = list(c(0, 14, "SD"), c(14, 28, "PR"), c(28, 31, "PD")), events = list(c(31, "Progression of disease"))),
  list(seg = list(c(0, 8, "Tumour shrinkage"), c(8, 24, "SD"), c(24, 27, "PD")), events = list(c(27, "Progression of disease"))),
  list(seg = list(c(0, 7, "Tumour shrinkage"), c(7, 20, "SD")), events = list(c(20, "Progression of disease"))),
  list(seg = list(c(0, 6, "SD"), c(6, 16, "PD")), events = list(c(9, "RT"), c(16, "Progression of disease")), hatch = c(12, 16)),
  list(seg = list(c(0, 7, "Tumour shrinkage"), c(7, 18, "SD")), events = list(c(18, "Progression of disease"))),
  list(seg = list(c(0, 5, "SD"), c(5, 14, "PD")), events = list(c(14, "Progression of disease"))),
  list(seg = list(c(0, 5, "SD"), c(5, 13, "SD")), events = list(c(13, "Progression of disease"))),
  list(seg = list(c(0, 6, "Tumour shrinkage"), c(6, 20, "SD")), events = list(c(20, "Progression of disease"))),
  list(seg = list(c(0, 4, "SD")), events = list(c(9, "Progression of disease")))
)
for (i in 13:27) {
  end_w <- sample(5:14, 1)
  patient_defs[[i]] <- list(seg = list(c(0, end_w, "Tumour shrinkage")), events = list(c(end_w, "Progression of disease")))
}
# Shuffle order of rows 4..26 slightly to resemble varied lengths in book (long bars top, shorter mixed middle/bottom)
df_list <- list()
for (pid in seq_along(patient_defs)) {
  pd <- patient_defs[[pid]]
  for (s in pd$seg) {
    df_list[[length(df_list)+1]] <- data.frame(id = pid, start = as.numeric(s[1]), week = as.numeric(s[2]), type = s[3],
      Location = NA_real_, Events = NA_character_, stringsAsFactors = FALSE)
  }
  for (ev in pd$events) {
    df_list[[length(df_list)+1]] <- data.frame(id = pid, start = NA_real_, week = NA_real_, type = NA_character_,
      Location = as.numeric(ev[1]), Events = ev[2], stringsAsFactors = FALSE)
  }
}
df <- bind_rows(df_list)
df$type <- factor(df$type, levels = c("CR", "PR", "SD", "Tumour shrinkage", "PD", "NE (post RT)", "POST-EoT"))
df$Events <- factor(df$Events, levels = c("Ongoing treatment", "Progression of disease", "RT"))

# Shaded pattern segments (NE post RT & POST-EoT): patient 1 has NE 45->78 and POST-EoT 78->96; patient 7 has NE 12->16
df2 <- data.frame(
  id = c(1, 1, 7), start = c(45, 78, 12), week = c(78, 96, 16),
  type = factor(c("NE (post RT)", "POST-EoT", "NE (post RT)"), levels = levels(df$type)),
  ymin = c(0.68, 0.68, 6.68), ymax = c(1.32, 1.32, 7.32), stringsAsFactors = FALSE
)
text_top <- data.frame(x = c(26, 52, 78), y = c(0.2, 0.2, 0.2), text = c("6 months", "12 months", "18 months"))

p <- ggplot() +
  geom_vline(xintercept = c(26, 52, 78), linewidth = 1.2, color = "grey85") +
  geom_rect(data = df %>% select(id, start, week, type) %>% filter(!is.na(type), !type %in% c("NE (post RT)", "POST-EoT")) %>% drop_na(),
            aes(xmin = start, xmax = week, ymin = id - 0.32, ymax = id + 0.32, fill = type), color = NA) +
  scale_fill_manual(values = c("CR" = "#1E4620", "PR" = "#4F9455", "SD" = "#B7E4F9", "Tumour shrinkage" = "#8CCFE8", "PD" = "#8C8C8C"),
                    breaks = c("CR", "PR", "SD", "Tumour shrinkage", "PD")) +
  geom_rect_pattern(data = df2,
                    aes(xmin = start, ymin = ymin, xmax = week, ymax = ymax, pattern_fill = type),
                    pattern = "stripe", pattern_color = "#333333", fill = "white",
                    pattern_density = 0.55, pattern_spacing = 0.012, pattern_size = 0.45) +
  scale_pattern_fill_manual(values = c("NE (post RT)" = "#2D5A35", "POST-EoT" = "#B7E4F9"),
                            breaks = c("NE (post RT)", "POST-EoT"), guide = guide_legend(order = 1, title = NULL, override.aes = list(fill = c("#2D5A35", "#B7E4F9")))) +
  geom_point(data = df %>% select(id, Location, Events) %>% drop_na(),
             aes(x = Location, y = id, shape = Events), size = 2.3, color = "black", stroke = 1.1, fill = "black") +
  scale_shape_manual(values = c(23, 4, 24), guide = guide_legend(order = 3, title = NULL, override.aes = list(size = 2.5))) +
  scale_x_continuous(expand = c(0, 0), limits = c(0, 96), breaks = seq(0, 96, by = 8)) +
  scale_y_reverse(expand = expansion(mult = c(0.03, 0.04))) +
  labs(y = "NSCLC", x = "Time on study (weeks)") +
  coord_cartesian(clip = "off") +
  guides(fill = guide_legend(order = 2, title = NULL, override.aes = list(color = NA))) +
  geom_text(data = text_top, aes(x = x, y = -0.3, label = text), inherit.aes = FALSE,
            size = 3.8, fontface = "bold", color = "black", vjust = 0) +
  theme_classic() +
  theme(axis.ticks = element_blank(),
        axis.text.x = element_text(color = "black", face = "bold", size = 10),
        axis.text.y = element_blank(),
        axis.title = element_text(color = "black", size = 11, face = "bold"),
        legend.position = c(0.83, 0.36), legend.box = "vertical", legend.spacing.y = unit(0.12, "cm"),
        legend.background = element_rect(fill = "white", color = NA),
        panel.grid.major.x = element_line(color = "grey88"), panel.grid.minor = element_blank(),
        panel.background = element_rect(fill = "white", color = NA),
        axis.line = element_line(color = "black", linewidth = 0.9),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.5, 0.5, 0.5, 0.5, unit = "cm"))
print(p)
