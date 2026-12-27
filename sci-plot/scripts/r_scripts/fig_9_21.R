# @figsize 9.4 6.8
suppressPackageStartupMessages({library(tidyverse); library(ggalluvial); library(scales)})
countries <- c("NAM", "NZL", "AUS", "PER", "CAN", "ZAF", "ARG", "MEX", "FRA", "CHL", "USA", "GBR")
c_w <- c(0.006, 0.005, 0.006, 0.008, 0.009, 0.009, 0.026, 0.042, 0.09, 0.20, 0.24, 0.065)
c_w <- c_w / sum(c_w)
names(c_w) <- countries
lfp_groups <- c("None", "Less", "Moderately", "Highly")
realms <- c("Arctic", "Temperate Australasia", "Temperate Southern Africa", "Southern Ocean",
            "Temperate Northern Pacific", "Temperate South America")
set.seed(21)
lfp_cats <- c("None", "Least", "Moderately", "Most", "Less", "Heavily")
rows <- list()
for (cn in countries) {
  # Share of each lfp_group within country; GBR/USA high None share to match big white middle band
  if (cn %in% c("GBR", "USA", "CHL")) {
    g_sh <- c(0.72, 0.08, 0.05, 0.15)
  } else {
    g_sh <- c(0.48, 0.10, 0.14, 0.28)
  }
  g_sh <- g_sh * runif(4, 0.9, 1.1); g_sh <- g_sh / sum(g_sh)
  for (gi in seq_along(lfp_groups)) {
    lg <- lfp_groups[gi]
    # Split into fine lfp_cat for fill colors
    cat_w <- c(None = 0.78, Less = 0.05, Moderately = 0.05, Most = 0.03, Least = 0.05, Heavily = 0.04)
    if (lg == "Highly") cat_w <- c(None = 0.25, Least = 0.12, Moderately = 0.16, Most = 0.28, Less = 0.11, Heavily = 0.08)
    if (lg == "Moderately") cat_w <- c(None = 0.45, Least = 0.12, Moderately = 0.25, Most = 0.05, Less = 0.08, Heavily = 0.05)
    if (lg == "Less") cat_w <- c(None = 0.55, Least = 0.25, Moderately = 0.08, Most = 0.02, Less = 0.08, Heavily = 0.02)
    cat_w <- cat_w / sum(cat_w)
    # Realm distribution
    if (cn %in% c("GBR", "FRA", "NAM", "CAN")) r_sh <- c(0.03, 0.05, 0.05, 0.22, 0.45, 0.20)
    else if (cn %in% c("CHL", "PER", "ARG", "MEX")) r_sh <- c(0.01, 0.06, 0.03, 0.02, 0.15, 0.73)
    else r_sh <- c(0.02, 0.40, 0.06, 0.28, 0.14, 0.10)
    r_sh <- r_sh * runif(6, 0.88, 1.12); r_sh <- r_sh / sum(r_sh)
    for (ci in seq_along(lfp_cats)) {
      cw <- cat_w[ci]
      if (cw <= 0.001) next
      for (ri in seq_along(realms)) {
        val <- c_w[cn] * g_sh[gi] * as.numeric(cw) * r_sh[ri]
        if (val > 0.00015) {
          rows[[length(rows) + 1]] <- data.frame(country = cn, lfp_group = lg, realm = realms[ri],
                                                 pct_area = val, lfp_cat = names(cw)[1], stringsAsFactors = FALSE)
        }
      }
    }
  }
}
# Fix lfp_cat label mapping: above loop used names(cw)[1] wrongly -> assign explicit category per flow
# Rebuild cleanly:
rows <- list()
for (cn in countries) {
  if (cn %in% c("GBR", "USA", "CHL")) g_sh <- c(0.72, 0.08, 0.05, 0.15) else g_sh <- c(0.48, 0.10, 0.14, 0.28)
  g_sh <- g_sh * runif(4, 0.9, 1.1); g_sh <- g_sh / sum(g_sh)
  for (gi in seq_along(lfp_groups)) {
    lg <- lfp_groups[gi]
    if (lg == "None") split_c <- c(None = 1.0)
    else if (lg == "Less") split_c <- c(Least = 0.55, Less = 0.45)
    else if (lg == "Moderately") split_c <- c(Moderately = 0.7, Most = 0.3)
    else split_c <- c(Heavily = 0.6, Most = 0.4)
    if (cn %in% c("GBR", "FRA", "NAM", "CAN")) r_sh <- c(0.03, 0.05, 0.05, 0.22, 0.45, 0.20)
    else if (cn %in% c("CHL", "PER", "ARG", "MEX")) r_sh <- c(0.01, 0.06, 0.03, 0.02, 0.15, 0.73)
    else r_sh <- c(0.02, 0.40, 0.06, 0.28, 0.14, 0.10)
    r_sh <- r_sh * runif(6, 0.88, 1.12); r_sh <- r_sh / sum(r_sh)
    for (k in seq_along(split_c)) {
      for (ri in seq_along(realms)) {
        val <- c_w[cn] * g_sh[gi] * split_c[k] * r_sh[ri]
        if (val > 0.00015) {
          rows[[length(rows) + 1]] <- data.frame(country = cn, lfp_group = lg, realm = realms[ri],
            pct_area = val, lfp_cat = names(split_c)[k], stringsAsFactors = FALSE)
        }
      }
    }
  }
}
df <- do.call(rbind, rows) %>%
  mutate(country = factor(country, levels = countries),
         lfp_group = factor(lfp_group, levels = lfp_groups),
         realm = factor(realm, levels = realms),
         lfp_cat = factor(lfp_cat, levels = c("None", "Least", "Moderately", "Most", "Less", "Heavily")))
pal <- c("Most" = "#002673", "Heavily" = "#0084A8", "Moderately" = "#73B2FF", "Less" = "#EC846E",
         "Least" = "#CA0220", "None" = "gray90")
# Aggregate flows explicitly and compute exact cumulative positions (in percent 0..100)
df_w <- df %>% mutate(pct_area = as.numeric(pct_area) * ifelse(max(df$pct_area) < 2, 100, 1))
if (max(df_w$pct_area) <= 2.0) df_w$pct_area <- df_w$pct_area * 100
# Normalize totals per stage to 100
s0_tot <- df_w %>% group_by(country) %>% summarise(v = sum(pct_area), .groups = "drop") %>% mutate(pct = v / sum(v) * 100)
s1_tot <- df_w %>% group_by(lfp_group) %>% summarise(v = sum(pct_area), .groups = "drop") %>% mutate(pct = v / sum(v) * 100)
s2_tot <- df_w %>% group_by(realm) %>% summarise(v = sum(pct_area), .groups = "drop") %>% mutate(pct = v / sum(v) * 100)

# Build intervals (bottom-to-top order: reverse factor levels so first level at bottom? Keep GBR at bottom)
s0_levs <- rev(levels(df_w$country))
s0_y <- cumsum(c(0, s0_tot$pct[match(s0_levs, as.character(s0_tot$country))]))
names(s0_y) <- NULL
s0_rng <- data.frame(stratum = s0_levs, ymin = s0_y[-length(s0_y)], ymax = s0_y[-1], stringsAsFactors = FALSE)

s1_levs <- c("Highly", "Moderately", "Less", "None") # bottom to top as in book (None big white middle-top)
s1_levs <- intersect(s1_levs, as.character(s1_tot$lfp_group))
s1_y <- cumsum(c(0, s1_tot$pct[match(s1_levs, as.character(s1_tot$lfp_group))]))
s1_rng <- data.frame(stratum = s1_levs, ymin = s1_y[-length(s1_y)], ymax = s1_y[-1], stringsAsFactors = FALSE)

s2_levs <- rev(levels(df_w$realm))
s2_y <- cumsum(c(0, s2_tot$pct[match(s2_levs, as.character(s2_tot$realm))]))
s2_rng <- data.frame(stratum = s2_levs, ymin = s2_y[-length(s2_y)], ymax = s2_y[-1], stringsAsFactors = FALSE)

# Subflows 0 -> 1 keyed by (country, lfp_group, lfp_cat)
fl01 <- df_w %>% group_by(country, lfp_group, lfp_cat) %>% summarise(val = sum(pct_area), .groups = "drop")
tot01 <- fl01 %>% group_by(country) %>% mutate(tot_c = sum(val)) %>% ungroup()
# scale val to percent of total 100
scale_k <- 100 / sum(fl01$val)
fl01$val <- fl01$val * scale_k
# For each country, order subflows by lfp_group order in s1_levs then lfp_cat to align source & target
fl01 <- fl01 %>% arrange(match(country, s0_levs), match(lfp_group, s1_levs), lfp_cat) %>%
  group_by(country) %>% mutate(src_y0 = sum(val[seq_len(cur_group_id()) == cur_group_id()][-length(val)])) # avoid complex dplyr
src_acc <- numeric(nrow(fl01)); dst_acc <- numeric(nrow(fl01))
for (s in s0_levs) {
  idx <- which(fl01$country == s)
  base_s <- s0_rng$ymin[match(s, s0_rng$stratum)]
  src_acc[idx] <- base_s + cumsum(c(0, fl01$val[idx[-length(idx)]]))
}
for (g in s1_levs) {
  idx <- which(fl01$lfp_group == g)
  base_g <- s1_rng$ymin[match(g, s1_rng$stratum)]
  dst_acc[idx] <- base_g + cumsum(c(0, fl01$val[idx[-length(idx)]]))
}
fl01$src_y0 <- src_acc; fl01$dst_y0 <- dst_acc

# Subflows 1 -> 2
fl12 <- df_w %>% group_by(lfp_group, realm, lfp_cat) %>% summarise(val = sum(pct_area), .groups = "drop")
fl12$val <- fl12$val * scale_k
fl12 <- fl12 %>% arrange(match(lfp_group, s1_levs), match(realm, s2_levs), lfp_cat)
s_acc <- numeric(nrow(fl12)); d_acc <- numeric(nrow(fl12))
for (g in s1_levs) {
  idx <- which(fl12$lfp_group == g)
  base_g <- s1_rng$ymin[match(g, s1_rng$stratum)]
  # Proportional source positions within group: allocate group interval sequentially by target realm order
  s_acc[idx] <- base_g + cumsum(c(0, fl12$val[idx[-length(idx)]]))
}
for (r in s2_levs) {
  idx <- which(fl12$realm == r)
  base_r <- s2_rng$ymin[match(r, s2_rng$stratum)]
  d_acc[idx] <- base_r + cumsum(c(0, fl12$val[idx[-length(idx)]]))
}
fl12$src_y0 <- s_acc; fl12$dst_y0 <- d_acc

make_ribbons <- function(tbl, xa, xb) {
  lst <- list()
  k <- 0
  for (i in seq_len(nrow(tbl))) {
    y0a <- tbl$src_y0[i]; y0b <- y0a + tbl$val[i]
    y1a <- tbl$dst_y0[i]; y1b <- y1a + tbl$val[i]
    if (tbl$val[i] < 1e-4) next
    ts <- seq(0, 1, length.out = 24)
    ease <- 0.5 - 0.5 * cos(pi * ts)
    xs <- xa + (xb - xa) * ts
    yt <- y0b + (y1b - y0b) * ease
    yb <- y0a + (y1a - y0a) * ease
    k <- k + 1
    lst[[k]] <- data.frame(x = c(xs, rev(xs)), y = c(yt, rev(yb)), lfp_cat = as.character(tbl$lfp_cat[i]),
                           gid = paste0("r", k), stringsAsFactors = FALSE)
  }
  do.call(rbind, lst)
}
w_b <- 0.42
rib1 <- make_ribbons(fl01, 1 + w_b/2, 2 - w_b/2)
rib2 <- make_ribbons(fl12, 2 + w_b/2, 3 - w_b/2)
ribs <- bind_rows(rib1, rib2)
pal <- c("Most" = "#002673", "Heavily" = "#0084A8", "Moderately" = "#73B2FF", "Less" = "#EC846E", "Least" = "#CA0220", "None" = "#E6E6E6")

all_strata <- bind_rows(
  s0_rng %>% mutate(x = 1),
  s1_rng %>% mutate(x = 2),
  s2_rng %>% mutate(x = 3)
)
all_strata$lab <- sapply(all_strata$stratum, function(s) if (nchar(s) > 10) paste0(substr(s, 1, 7), "\n", substr(s, 8, nchar(s))) else s)

p <- ggplot() +
  geom_polygon(data = ribs %>% filter(lfp_cat != "None"), aes(x = x, y = y, group = gid, fill = lfp_cat), color = NA, alpha = 0.92) +
  geom_polygon(data = ribs %>% filter(lfp_cat == "None"), aes(x = x, y = y, group = gid), fill = "#ECECEC", color = "#BFBFBF", linewidth = 0.15, alpha = 0.75) +
  geom_rect(data = all_strata, aes(xmin = x - w_b/2, xmax = x + w_b/2, ymin = ymin, ymax = ymax), fill = "white", color = "black", linewidth = 0.3) +
  geom_text(data = all_strata, aes(x = x, y = (ymin + ymax)/2, label = all_strata$lab), size = 2.4, color = "black", lineheight = 0.85) +
  scale_fill_manual(values = pal, limits = c("None", "Least", "Moderately", "Most", "Less", "Heavily"), drop = FALSE) +
  scale_x_continuous(breaks = 1:3, labels = c("Country (ISO3)", "LFP Category", "Realm"), limits = c(0.4, 3.6), expand = c(0, 0)) +
  scale_y_continuous(breaks = seq(0, 100, 10), labels = function(x) paste0(x, "%"), limits = c(0, 101), expand = c(0, 0)) +
  labs(y = "% Area with kelp", fill = "LFP score") +
  theme_classic(base_size = 11) +
  theme(legend.position = "left", axis.line = element_blank(), axis.ticks = element_blank(),
        axis.text = element_text(color = "black"), axis.title.x = element_blank(),
        legend.text = element_text(size = 9), legend.title = element_text(size = 10, face = "bold")) +
  guides(fill = guide_legend(nrow = 6, override.aes = list(alpha = 1)))
print(p)
