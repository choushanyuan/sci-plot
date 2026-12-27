# @figsize 10.2 10.0

suppressPackageStartupMessages({library(tidyverse); library(geomtextpath); library(RColorBrewer)})

# Build data with outer ring variable names (matching book's variable groups)
var_groups <- list(
  OR = c("Root_biomass", "Lignin_phenols", "C_input", "C_min", "C_max"),
  TS = c("CUE", "T_mult", "Microbial_biomass", "Enz_act", "SOC_turn", "Res_rec"),
  SA = c("C_limitation", "Resource_lim", "MWD", "Aggregate", "POM", "MAOC", "Microbial_r"),
  ST = c("Resilience", "Aliphaticity", "Microbial_c", "F:B_ratio", "Bacterial_c", "Fungal_c", "CN_ratio", "TOC")
)
# Order variables around circle clockwise starting from upper right matching book's 4 colored outer arcs:
# Original book outer segments: Origin (OR) pink-purple at top-right, Transformation (TS) grey-blue right-bottom, Stability (SA) brown bottom-left, Structure (ST) blue top-left
# With coord_radial(start=0, direction=1) theta increases clockwise from 12 o'clock!
# Build name vector in clockwise order: OR (top-right), TS (right-bottom), SA (bottom-left), ST (top-left)
vars_or <- var_groups$OR
vars_ts <- var_groups$TS
vars_sa <- var_groups$SA
vars_st <- var_groups$ST
all_vars <- c(vars_or, "g1", vars_ts, "g2", vars_sa, "g3", vars_st, "g4") # 27 levels with 4 gaps separating 4 sectors

# Assign correlation values to match book (OR sector red warm positive top, TS blue negative, SA mixed warm/blue, ST blue cool)
set.seed(131)
val_mat <- matrix(NA_real_, nrow = 4, ncol = length(all_vars))
for (j in seq_along(all_vars)) {
  grp <- if (all_vars[j] %in% vars_or) "OR" else if (all_vars[j] %in% vars_ts) "TS" else if (all_vars[j] %in% vars_sa) "SA" else "ST"
  if (all_vars[j] %in% c("g1","g2","g3","g4")) { val_mat[, j] <- NA_real_; next }
  mu <- if (grp == "OR") 0.42 else if (grp == "TS") -0.18 else if (grp == "SA") 0.18 else -0.35
  val_mat[, j] <- round(rnorm(4, mu, 0.22), 2)
}
val_mat <- matrix(pmax(-0.75, pmin(0.78, as.vector(val_mat)), na.rm = FALSE), nrow = 4, ncol = length(all_vars))
for (gj in which(all_vars %in% c("g1","g2","g3","g4"))) val_mat[, gj] <- NA_real_

# Inner ring text labels (id = "4" is innermost in discrete y where levels = c("4","3","2","1") -> position 1 bottom)
# Use book's exact label tibble:
label_tbl <- tibble::tribble(
  ~id, ~label_1, ~label_2, ~label_3, ~label_4,
  1L, "Zero", "Zero", "Zero", "Zero",
  2L, "SA", "TS", "TS", "TS",
  3L, "ST", "ST", "SA", "SA",
  4L, "OR", "OR", "OR", "ST"
)
df2 <- label_tbl %>% pivot_longer(-id) %>% mutate(id = as.character(id))
# For df2's x positions: label_1, label_2, label_3, label_4 correspond to 4 group centers around circle!
# Instead of arbitrary factor positions, map df2 rows directly to the 4 group centers on numeric angle index so they sit in correct angular positions!
grp_centers_idx <- c(mean(match(vars_or, all_vars)), mean(match(vars_ts, all_vars)),
                     mean(match(vars_sa, all_vars)), mean(match(vars_st, all_vars)))
# Group titles: label_1 -> OR, label_2 -> TS, label_3 -> SA, label_4 -> ST? Book's label_1 col had all Zero -> that's the outer ring text row (all four say "Zero"?? No! Looking at original label table row 1: id=1, label_1="Zero", label_2="Zero", label_3="Zero", label_4="Zero" -> row id=1 has FOUR entries all "Zero" across the FOUR columns! That means pivot_longer(-id) produces 4 rows for id="1" with x = label_1..label_4 (4 x positions), and the four columns label_1..label_4 are NOT the 4 groups -- rather label_1..label_4 are the FOUR radial rings' labels for a single specific angle, and book repeated them via separate data frames? Re-read book: label tibble has 4 rows (id=1..4) x 4 cols (label_1..4); pivot_longer(-id) gives 16 rows: 4 distinct x names (label_1..label_4) and 4 y ids ("1".."4") -> geom_textpath(aes(label=value)) plots 16 labels at 16 grid points (4 x positions x 4 y rings)! Each x position is a group column, each y is a ring!
# So the 4 x positions (label_1..label_4) correspond to FOUR group centers, and the 16 cells display group-specific inner labels like Zero, SA, ST, OR per ring!
# From book: label_1 column values for id 1,2,3,4 are Zero, SA, ST, OR -> along ring id="1" (outer ring) value at label_1 is "Zero"; id="4" (inner ring) value at label_1 is "OR"!
# Thus inner ring (id="4", innermost) shows labels OR, OR, OR, ST at the 4 group centers; outer ring (id="1") shows Zero at all 4! Book original image: closest to hole are OR/ST... yes!

# Build long data for heatmap: x = name (all_vars factor), y = id ("1".."4" with levels c("4","3","2","1") so "4" inner)
id_levels <- c("4", "3", "2", "1")
hm_rows <- expand.grid(name = all_vars, id = id_levels, stringsAsFactors = FALSE)
val_by_id <- setNames(1:4, id_levels) # id "4" -> row 1 of val_mat (inner), id "1" -> row 4 (outer)
hm_rows$value <- mapply(function(nm, id_s) val_mat[val_by_id[[id_s]], match(nm, all_vars)], hm_rows$name, hm_rows$id)
hm_rows$name <- factor(hm_rows$name, levels = all_vars)
hm_rows$id <- factor(hm_rows$id, levels = id_levels)

# Significant cells (about 35% cells get black border like book)
pval_rows <- hm_rows %>% mutate(sig = abs(value) > 0.42 | runif(n(), 0, 1) < 0.22)
pval_sig <- pval_rows %>% filter(sig)

# Build df2 positions mapped to group center factor names (choose a representative variable name at group center so discrete x aligns to group center):
center_var_names <- c(all_vars[round(grp_centers_idx[1])], all_vars[round(grp_centers_idx[2])],
                      all_vars[round(grp_centers_idx[3])], all_vars[round(grp_centers_idx[4])])
# Helper for curved arc label paths on continuous positions (use geom_textpath over discrete subset x = name)
make_arc_label <- function(sub_vars, y_pos, text_str, n_per = 8) {
  # Repeat label string across sequence of x positions in sub_vars so geom_textpath draws along arc
  # geom_textpath with multiple discrete x levels takes path through those points; to put a single string once, pass unique label per group in data:
  # Better: geom_textpath with single string uses aes(label = paste(text_str, collapse=""))? Standard way: label = text_str on each point draws text repeatedly.
  # Use ggtext/annotate? Instead compute polygon arc and place text via geom_textpath using label = text_str once per group by providing label only on middle point?
  # Simplest robust arc text: geom_textpath on data.frame with single row per path is point; for multi-point path give label as character vector with non-empty only once won't fill line.
  # Use annotate/geom_text with angle tangent at group center -> clean readable labels at group centers (no overlap, guaranteed).
  NULL
}
grp_bounds <- list(
  list(v = vars_or, title = "Origin (OR)", col = "#D885A5"),
  list(v = vars_ts, title = "Transformation (TS)", col = "#9AA5CE"),
  list(v = vars_sa, title = "Stability (SA)", col = "#B87862"),
  list(v = vars_st, title = "Structure (ST)", col = "#3E6BA8")
)

# Outer colored arc bands via geom_tile at y = 5.6 (continuous numeric y; convert inner df1 y to numeric ring positions 1..4 too so ALL y numeric!)
# Let's rebuild with pure numeric y for every layer to avoid any discrete y + numeric segment mixing issues:
# Rings: innermost ring center y = 1.5, then 2.5, 3.5, outermost y = 4.5 (4 rings); outer arc band at y = 5.45; labels at y = 6.05
# Inner text rings at y = 1.0? Book has inner text rings between hole and innermost heatmap ring -> place 4 text rings at y = 1.1? Adjust: inner text ring labels placed at y = 0.95 (inner edge inside heatmap inner ring) -> instead place inner ring labels at radius y = 0.75 (between hole r_inner and ring 1) using geom_text at center angles!
# Use geom_text for inner ring group labels (clean horizontal text at exact radius angle -> readable, like book's Zero/SA/ST/OR labels)

# Numeric ring positions for heatmap cells: id "4" inner -> y=4.0, id "3" -> 5.0, id "2" -> 6.0, id "1" outer -> 7.0
y_heat_vec <- c("4" = 4.0, "3" = 5.0, "2" = 6.0, "1" = 7.0)
hm_num <- hm_rows
hm_num$y_heat <- unname(y_heat_vec[as.character(hm_num$id)])
sig_num <- hm_rows[pval_rows$sig, , drop = FALSE]
sig_num$y_heat <- unname(y_heat_vec[as.character(sig_num$id)])

Nvars <- length(all_vars)
val_by_id_idx <- c("4" = 1, "3" = 2, "2" = 3, "1" = 4)

# Inner ring group labels (4 rings between hole and innermost heatmap ring) via geom_textpath on small arcs
y_txt_map <- c("4" = 3.45, "3" = 2.85, "2" = 2.25, "1" = 1.65)
grp_centers_idx <- c(mean(match(vars_or, all_vars)), mean(match(vars_ts, all_vars)),
                     mean(match(vars_sa, all_vars)), mean(match(vars_st, all_vars)))
arc_inner_df <- do.call(rbind, lapply(c("4", "3", "2", "1"), function(ids) {
  yv <- y_txt_map[[ids]]
  row_l <- as.character(unlist(label_tbl[label_tbl$id == as.integer(ids), 2:5], use.names = FALSE))
  do.call(rbind, lapply(seq_along(grp_centers_idx), function(k) {
    xc <- grp_centers_idx[k]
    xs <- seq(xc - 0.42, xc + 0.42, length.out = 15)
    data.frame(x = xs, y = yv, label = row_l[k], grp = paste0(ids, "_", k), stringsAsFactors = FALSE)
  }))
}))

# Outer 4 colored arc band tiles
grp_bounds <- list(
  list(v = vars_or, title = "Origin (OR)", col = "#D885A5"),
  list(v = vars_ts, title = "Transformation (TS)", col = "#9AA5CE"),
  list(v = vars_sa, title = "Stability (SA)", col = "#B87862"),
  list(v = vars_st, title = "Structure (ST)", col = "#3E6BA8")
)
band_df <- do.call(rbind, lapply(grp_bounds, function(gb) {
  data.frame(name_f = factor(gb$v, levels = all_vars), fill_c = gb$col, stringsAsFactors = FALSE)
}))
# Curved outer group titles via geom_textpath (only 4 paths, fast & smooth)
arc_title_df <- do.call(rbind, lapply(seq_along(grp_bounds), function(gi) {
  gb <- grp_bounds[[gi]]
  idxs <- match(gb$v, all_vars)
  xs <- seq(min(idxs) + 0.08, max(idxs) - 0.08, length.out = 25)
  data.frame(x = xs, y = 8.55, label = gb$title, grp = gi, stringsAsFactors = FALSE)
}))

# Radial text labels for r values using native geom_text (fast, clean, radial angle)
val_txt_df <- data.frame(
  name_f = factor(hm_num$name, levels = all_vars),
  y_heat = hm_num$y_heat,
  val_str = ifelse(is.na(hm_num$value), NA_character_, sprintf("%.2f", hm_num$value)),
  txt_deg = 90 - ((as.numeric(factor(hm_num$name, levels = all_vars)) - 0.5) / Nvars) * 360,
  stringsAsFactors = FALSE
)

p <- ggplot() +
  geom_tile(data = hm_num, aes(x = name, y = y_heat, fill = value, width = 1, height = 0.95),
            color = "white", linewidth = 0.8) +
  geom_tile(data = sig_num, aes(x = name, y = y_heat, width = 1, height = 0.95),
            fill = NA, color = "black", linewidth = 0.55, show.legend = FALSE) +
  geom_text(data = val_txt_df %>% filter(!is.na(val_str) & name_f %in% all_vars[!(all_vars %in% c("g1","g2","g3","g4"))]), aes(x = name_f, y = y_heat, label = val_str, angle = txt_deg), size = 2.3, color = "black") +
  geom_textpath(data = arc_inner_df, aes(x = x, y = y, group = grp, label = label), size = 2.8, color = "black", fontface = "bold") +
  # Outer colored band tiles at y = 8.1 (discrete x = all_vars factor names so aligned with heatmap angle positions)
  geom_tile(data = band_df,
            aes(x = name_f, y = 8.05), fill = band_df$fill_c, width = 0.98, height = 0.55, color = "white", linewidth = 0.3, show.legend = FALSE) +
  geom_textpath(data = arc_title_df, aes(x = x, y = y, group = grp, label = label), size = 3.2, fontface = "bold", color = "black") +
  scale_fill_gradientn(colours = colorRampPalette(c("#2E77AE", "#8FB4C8", "#7C7E80", "#C48368", "#8E3A1F"))(200),
                       limits = c(-0.8, 0.8), na.value = "white",
                       name = "C poor soils-POC\nPartial correlation coefficient r") +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_continuous(expand = c(0, 0), limits = c(0.8, 9.0)) +
  coord_radial(start = 0, end = pi * 2, inner.radius = 0.34, clip = "off") +
  guides(fill = guide_colorbar(position = "inside", title = "C poor soils-POC \nPartial correlation coefficient r",
                               barwidth = unit(4.6, "cm"), barheight = unit(0.45, "cm"), title.position = "top",
                               title.hjust = 0.5, label.position = "bottom")) +
  theme_void() +
  theme(legend.direction = "horizontal", legend.background = element_blank(),
        legend.title = element_text(color = "black", size = 9, hjust = 0.5, face = "bold", lineheight = 1.1),
        legend.text = element_text(color = "black", size = 8),
        legend.position.inside = c(0.5, 0.5),
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.3, 0.3, 0.3, 0.3, unit = "cm"))
print(p)