# @figsize 8.2 9.8
suppressPackageStartupMessages(library(tidyverse))
row_groups <- list(
  list(g = "richness", lbls = c("Protist_richness", "Fungi_richness", "Bacteria_richness"), ccol = "#4A452A"),
  list(g = "Bacterial phyla", lbls = c("Verrucomicrobia", "Planctomycetes", "Nitrospirae", "Gemmatimonadetes",
    "Gammaproteobacteria", "Firmicutes", "Deltaproteobacteria", "Chloroflexi", "Chlamydiae",
    "Betaproteobacteria", "Bacteroidetes", "Alphaproteobacteria", "Actinobacteria", "Acidobacteria"), ccol = "#9C8D58"),
  list(g = "Fungal phyla", lbls = c("Mortierellomycota", "Basidiomycota", "Ascomycota"), ccol = "#3CB2EC"),
  list(g = "Fungal guilds", lbls = c("Saprotroph", "Pathogen", "AM_Fungi"), ccol = "#12618D"),
  list(g = "Protistan lineages", lbls = c("Ochrophyta", "Lobosa", "Conosa", "Ciliophora", "Cercozoa"), ccol = "#9C8D58"),
  list(g = "Protistan trophic groups", lbls = c("Phototroph", "Parasite", "Consumer"), ccol = "#3CB2EC")
)
# Sub-group richness into 3 singleton groups as in book's time=c(1,1,1,...) with outer label "richness":
# Keep group key for nesting identical per outer group EXCEPT richness 3 singleton groups all labeled "richness"
row_tbl_list <- list()
for (rg in row_groups) {
  if (rg$g == "richness") {
    for (lb in rg$lbls) {
      row_tbl_list[[length(row_tbl_list)+1]] <- data.frame(ID = lb, group = paste0("richness_", lb), group_disp = "richness", stringsAsFactors = FALSE)
    }
  } else {
    row_tbl_list[[length(row_tbl_list)+1]] <- data.frame(ID = rg$lbls, group = rg$g, group_disp = rg$g, stringsAsFactors = FALSE)
  }
}
row_tbl <- bind_rows(row_tbl_list)
x_cols <- c("Bacterial", "F:B ratio", "Fungi", "Microbial", "ER", "GPP", "HR", "NEE", "SR")
x_group_map <- c(rep("Biomass", 4), rep("Carbon flux", 5))

# Build data in top-to-bottom row order then factor with rev levels so first row is on top
df_grid <- expand.grid(ID = row_tbl$ID, name = x_cols, stringsAsFactors = FALSE)
# expand.grid ID varies fastest -> reorder explicitly:
df_grid <- as.data.frame(expand.grid(name = x_cols, ID = row_tbl$ID, stringsAsFactors = FALSE))[, c("ID", "name")]
df_grid <- df_grid %>% left_join(row_tbl, by = "ID")
set.seed(129)
df_grid$Rvalue <- runif(nrow(df_grid), -0.22, 0.34)
df_grid$Pvalue <- runif(nrow(df_grid), 0.0005, 0.4)
df_grid$p_signif <- dplyr::case_when(df_grid$Pvalue < 0.001 ~ "***", df_grid$Pvalue < 0.01 ~ "**", df_grid$Pvalue < 0.05 ~ "*", TRUE ~ "")
# Inject strong positive patterns like book (top-left, middle-right dark blue squares with ***)
df_grid$Rvalue[sample(1:nrow(df_grid), 45)] <- runif(45, 0.18, 0.33)
df_grid$p_signif[df_grid$Rvalue > 0.24] <- "***"

# Construct x labels with group concatenation for nested guide: interaction(name, group2)

row_lbls <- row_tbl$ID
n_row <- length(row_lbls)
# y = n_row for top row down to 1 for bottom row
y_top_first <- n_row:1
# Group y centers and bounds
grp_info <- list()
start_i <- 1
for (rg in row_groups) {
  m <- length(rg$lbls)
  # rows start_i .. (start_i+m-1) correspond to y values n_row - start_i + 1 down to n_row - start_i - m + 2
  y_hi <- n_row - start_i + 1.5 - 1
  # simpler: index i (1-based top-to-bottom) -> y = n_row + 1 - i
  y_top_edge <- (n_row + 1 - start_i) + 0.5
  y_bot_edge <- (n_row + 1 - (start_i + m - 1)) - 0.5
  y_cent <- (y_top_edge + y_bot_edge) / 2
  grp_info[[length(grp_info)+1]] <- data.frame(g = rg$g, ycent = y_cent, ytop = y_top_edge, ybot = y_bot_edge, ccol = rg$ccol, stringsAsFactors = FALSE)
  start_i <- start_i + m
}
grp_df <- bind_rows(grp_info)

set.seed(129)
df_grid <- expand.grid(j = 1:9, i = 1:n_row)
df_grid$ID <- row_lbls[df_grid$i]
df_grid$name <- factor(x_cols[df_grid$j], levels = x_cols)
df_grid$y <- n_row + 1 - df_grid$i
df_grid$x <- df_grid$j
df_grid$Rvalue <- runif(nrow(df_grid), -0.22, 0.34)
df_grid$Pvalue <- runif(nrow(df_grid), 0.0005, 0.4)
df_grid$p_signif <- dplyr::case_when(df_grid$Pvalue < 0.001 ~ "***", df_grid$Pvalue < 0.01 ~ "**", df_grid$Pvalue < 0.05 ~ "*", TRUE ~ "")
strong_idx <- sample(1:nrow(df_grid), 55)
df_grid$Rvalue[strong_idx] <- runif(55, 0.18, 0.34)
df_grid$p_signif[df_grid$Rvalue > 0.24] <- "***"



cum_sz <- cumsum(sapply(row_groups, function(z) length(z$lbls)))
bound_y <- (n_row + 0.5) - cum_sz[-length(cum_sz)]
sep_y_vals <- c(0.5, bound_y, n_row + 0.5)

set.seed(129)
df_grid <- expand.grid(j = 1:9, i = 1:n_row)
df_grid$ID <- row_lbls[df_grid$i]
df_grid$name <- factor(x_cols[df_grid$j], levels = x_cols)
df_grid$y <- n_row + 1 - df_grid$i
df_grid$x <- df_grid$j
is_pos <- runif(nrow(df_grid), 0, 1) < 0.80
df_grid$Rvalue <- ifelse(is_pos, runif(nrow(df_grid), 0.03, 0.33), runif(nrow(df_grid), -0.18, -0.01))
df_grid$Pvalue <- runif(nrow(df_grid), 0.0005, 0.4)
df_grid$p_signif <- dplyr::case_when(df_grid$Pvalue < 0.001 ~ "***", df_grid$Pvalue < 0.01 ~ "**", df_grid$Pvalue < 0.05 ~ "*", TRUE ~ "")
df_grid$p_signif[abs(df_grid$Rvalue) > 0.24] <- "***"

p <- ggplot(df_grid, aes(x = x, y = y)) +
  geom_tile(width = 1, height = 1, fill = "white", color = "black", linewidth = 0.35) +
  geom_point(aes(size = abs(Rvalue), color = Rvalue), shape = 15, stroke = 0) +
  geom_text(aes(label = p_signif), color = "white", size = 2.7, vjust = 0.72, fontface = "bold") +
  scale_color_gradientn(colours = RColorBrewer::brewer.pal(11, "RdBu"), limits = c(-0.22, 0.34), name = NULL,
                        breaks = c(-0.2, 0.0, 0.3), na.value = "grey85",
                        guide = guide_colorbar(barwidth = unit(0.38, "cm"), barheight = unit(4.8, "cm"))) +
  scale_size_continuous(range = c(1.3, 7.0), guide = "none") +
  # Row names inside panel left of x=0.5
  geom_text(data = data.frame(x = rep(0.32, n_row), y = y_top_first, txt = row_lbls),
            aes(x = x, y = y, label = txt), hjust = 1, size = 2.45, color = "black") +
  # Vertical divider between group labels and row names
  annotate("segment", x = -2.45, xend = -2.45, y = 0.5, yend = 31.5, color = "black", linewidth = 0.4) +
  # Group labels (rotated 90 deg) on far-left column
  geom_text(data = data.frame(gx = rep(-2.80, 5), yy = grp_df$ycent[1:5], gl = as.character(grp_df$g[1:5])),
            aes(x = gx, y = yy, label = gl), angle = 90, size = 2.05, fontface = "italic", color = grp_df$ccol[1:5], show.legend = FALSE) +
  geom_text(data = data.frame(gx = c(-2.70, -3.10), yy = c(grp_df$ycent[6], grp_df$ycent[6]), gl = c("Protistan", "trophic groups")),
            aes(x = gx, y = yy, label = gl), angle = 90, size = 1.65, fontface = "italic", color = grp_df$ccol[6]) +
  # Horizontal black separator lines across both group column and heatmap
  geom_segment(data = data.frame(yv = sep_y_vals), aes(x = -3.35, xend = 9.5, y = yv, yend = yv), color = "black", linewidth = 0.5) +
  # Bottom & top outer heatmap borders
  geom_segment(aes(x = 0.5, xend = 9.5, y = 0.5, yend = 0.5), color = "black", linewidth = 0.45) +
  geom_segment(aes(x = 0.5, xend = 9.5, y = 31.5, yend = 31.5), color = "black", linewidth = 0.45) +
  # Top rotated column names (just above cells, below bracket)
  annotate("text", x = 1:9, y = 31.62, label = x_cols, angle = 50, hjust = 0, vjust = 0, size = 2.8, color = "black") +
  # Top bracket lines & group labels
  annotate("segment", x = c(0.55, 0.55, 4.45, 4.55, 4.55, 9.45),
           xend = c(4.45, 0.55, 4.45, 9.45, 4.55, 9.45),
           y = c(34.35, 34.05, 34.35, 34.35, 34.05, 34.35),
           yend = c(34.35, 34.35, 34.35, 34.35, 34.35, 34.35), color = "grey55", linewidth = 0.45) +
  annotate("text", x = 2.5, y = 35.45, label = "Biomass", size = 3.2, color = "#4E7A8C", fontface = "bold") +
  annotate("text", x = 7.0, y = 35.45, label = "Carbon flux", size = 3.2, color = "#8C6D5A", fontface = "bold") +
  scale_x_continuous(limits = c(-3.5, 9.5), expand = c(0, 0)) +
  scale_y_continuous(limits = c(0.5, 36.4), expand = c(0, 0)) +
  theme_void() +
  theme(legend.position = "right",
        plot.background = element_rect(fill = "white", color = NA),
        plot.margin = margin(0.4, 0.4, 0.4, 0.4, "cm")) +
  coord_fixed(ratio = 0.95, xlim = c(-3.55, 9.5), ylim = c(0.5, 36.4), clip = "off")
print(p)