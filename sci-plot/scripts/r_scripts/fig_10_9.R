# @figsize 9.6 4.0

suppressPackageStartupMessages({library(tidyverse); library(ggforce); library(RColorBrewer)})
orders15 <- c("Burkholderiales", "Rhizobiales", "Pseudomonadales", "Micrococcales", "Tistrellales",
              "Sphingomonadales", "Gemmatimonadales", "Solirubrobacterales", "Propionibacteriales",
              "Bacillales", "Xanthomonadales", "Streptomycetales", "Gaieliales", "Flavobacteriales", "Others")
# Others is last level -> gets rev(Paired)(15)[15] = #A6CEE3 (light blue) -> place large Others wedge on left half circle
p_wide <- expand.grid(Treatments = c("Bulk soil", "Rhizosphere"), Compartments = c("Control", "100 mM", "200 mM", "300 mM"),
                      Time_points = c("Day 1", "Day 7", "Day 14"), stringsAsFactors = FALSE, check.names = FALSE)
set.seed(109)
rows_l <- list()
for (i in seq_len(nrow(p_wide))) {
  # Others share 0.46..0.58, others share remaining proportionally to Dirichlet-ish weights
  others_share <- runif(1, 0.46, 0.58)
  rest_w <- rgamma(14, shape = 1.4, rate = 1) + 0.3
  vals_vec <- (1 - others_share) * rest_w / sum(rest_w)
  vals_vec <- c(vals_vec, others_share)
  vals_vec <- vals_vec / sum(vals_vec)
  for (j in seq_along(orders15)) {
    rows_l[[length(rows_l)+1]] <- data.frame(Treatments = p_wide$Treatments[i], Compartments = p_wide$Compartments[i],
      Time_points = p_wide$Time_points[i], Order = orders15[j], value = vals_vec[j], stringsAsFactors = FALSE)
  }
}
dfl <- bind_rows(rows_l)
dfl$Treatments <- factor(dfl$Treatments, levels = c("Bulk soil", "Rhizosphere"))
dfl$Compartments <- factor(dfl$Compartments, levels = c("Control", "100 mM", "200 mM", "300 mM"))
dfl$Time_points <- factor(dfl$Time_points, levels = c("Day 1", "Day 7", "Day 14"))
dfl$Order <- factor(dfl$Order, levels = orders15)
# Put Others at the end of each cell's angular sequence and start at pi/2 going counter-clockwise so Others covers left semicircle!
dfl <- dfl %>% arrange(Treatments, Compartments, Time_points, Order)
dfl <- dfl %>% mutate(group_id = paste(Treatments, Compartments, Time_points, sep = "_")) %>%
  group_by(group_id) %>%
  mutate(prop = value / sum(value),
         # start from pi/2 and go counter-clockwise
         end_ang = pi/2 + cumsum(prop) * 2 * pi,
         start_ang = lag(end_ang, default = pi/2),
         x0 = as.numeric(Compartments), y0 = as.numeric(Time_points)) %>%
  ungroup()

fill_pal <- rev(colorRampPalette(brewer.pal(12, "Paired"))(15))
# Ensure 'Others' (15th) is soft light blue #7FB3D5 close to book's blue-gray large wedge
fill_pal[15] <- "#7CA8C4"

p <- ggplot() +
  geom_arc_bar(data = dfl, aes(x0 = x0, y0 = y0, r0 = 0.27, r = 0.47, start = start_ang, end = end_ang, fill = Order),
               color = NA) +
  geom_tile(data = dfl %>% distinct(Treatments, Compartments, Time_points, x0, y0),
            aes(x = x0, y = y0), width = 1, height = 1, fill = NA, color = "black", linewidth = 0.4) +
  scale_fill_manual(values = fill_pal, name = "Order") +
  facet_wrap(~ Treatments, nrow = 1) +
  scale_x_continuous(breaks = 1:4, labels = c("Control", "100 mM", "200 mM", "300 mM"), expand = c(0, 0), limits = c(0.5, 4.5)) +
  scale_y_continuous(breaks = 1:3, labels = c("Day 1", "Day 7", "Day 14"), expand = c(0, 0), limits = c(0.5, 3.5)) +
  coord_fixed() +
  theme_test(base_size = 10) +
  theme(legend.key.height = unit(0.38, "cm"), legend.key.width = unit(0.38, "cm"),
        legend.text = element_text(color = "black", size = 7.5),
        axis.text = element_text(color = "black", size = 8.5, face = "bold"),
        axis.title = element_blank(),
        strip.background = element_rect(fill = "grey75", color = "black"),
        strip.text = element_text(color = "black", face = "bold", size = 10),
        panel.spacing.x = unit(0.4, "lines"),
        plot.background = element_rect(fill = "white", color = NA))
print(p)
