# @figsize 9.5 6.8

suppressPackageStartupMessages({library(tidyverse); library(ggsankeyfier); library(ggnewscale); library(ggplot2); library(ggplotify); library(grid)})
# Inline data matching book: Region -> Intertidal_zone flows
df <- data.frame(
  Region = c("Marine", "Soil", "Human", "Freshwater", "RefSeq"),
  name = rep("Intertidal_zone", 5),
  count = c(1.55, 0.478, 0.0662, 0.802, 0.162),
  stringsAsFactors = FALSE
)
df$Region <- factor(df$Region, levels = c("Marine", "Soil", "Human", "Freshwater", "RefSeq"))
dff <- pivot_stages_longer(df, stages_from = c("Region", "name"), values_from = "count")
mycolor <- c("Intertidal_zone" = "#02C874", "Marine" = "#C4A8FF", "Soil" = "#F7BF90",
             "Human" = "#FBEA50", "Freshwater" = "#4D94F0", "RefSeq" = "gray")

# Linear gradients per source region (from source node color to soft green on target)
make_grad <- function(c1, c2) {
  grid::linearGradient(colours = c(c1, c2), stops = c(0, 1),
                       x1 = 0, y1 = 0.5, x2 = 1, y2 = 0.5, group = FALSE)
}
# Edges use fill = node (on "from" connector, node is source Region; we only draw edges from "from" stage? Book drew both edges with patterns)
# To make left->right gradients cleanly, compute per-edge source colors via edge_id mapping:
pos_edge <- position_sankey(order = "descending", v_space = "auto", width = 0.05)
# Build explicit gradient polygons for edges is most robust across renderers:
p0 <- ggplot(data = dff, aes(x = stage, y = count, group = node, edge_id = edge_id, connector = connector)) +
  geom_sankeyedge(aes(fill = node), position = pos_edge, alpha = 0) +
  geom_sankeynode(aes(fill = node, color = node), position = position_sankey(order = "descending", v_space = "auto", width = 0.05)) +
  scale_fill_manual(values = mycolor, guide = "none") + scale_color_manual(values = mycolor, guide = "none")
d_edge <- ggplot2::layer_data(p0, 1)
# d_edge has x (min/max per edge segment), fill/source node info; build gradient polygons per source region on "from" segment
from_rows <- dff %>% filter(connector == "from")
from_rows$src_col <- mycolor[as.character(from_rows$node)]
# Match edge_id from d_edge
# Instead: draw source-colored gradient ribbons directly via geom_sankeyedge layers per Region using new_scale_fill or manual per-group linearGradient fills:
# ggsankeyfier supports list of grid gradients in scale_fill_manual! Use node-mapped named list of gradients:
grad_list <- list(
  "Marine" = make_grad(alpha(mycolor["Marine"], 0.99), alpha("#D8F3DC", 0.85)),
  "Freshwater" = make_grad(alpha(mycolor["Freshwater"], 0.99), alpha("#B7E4C7", 0.85)),
  "Soil" = make_grad(alpha(mycolor["Soil"], 0.99), alpha("#D8F3DC", 0.85)),
  "RefSeq" = make_grad(alpha(mycolor["RefSeq"], 0.99), alpha("#D8F3DC", 0.85)),
  "Human" = make_grad(alpha(mycolor["Human"], 0.99), alpha("#D8F3DC", 0.85)),
  "Intertidal_zone" = make_grad("#02C87499", "#02C87499")
)
# Since connector == "from" has node == source Region name for stage 1, and "to" has node == "Intertidal_zone",
# map fill in a way that uses source Region for from edges:
dff$edge_fill_group <- ifelse(dff$connector == "from", as.character(dff$node), "Intertidal_zone")

pos_e2 <- position_sankey(order = "descending", v_space = "auto", width = 0.05)
pos_n2 <- position_sankey(order = "descending", v_space = "auto", width = 0.05)
p <- ggplot(data = dff, aes(x = stage, y = count, group = node, edge_id = edge_id, connector = connector)) +
  geom_sankeyedge(aes(fill = edge_fill_group), position = pos_e2, color = NA, show.legend = FALSE) +
  scale_fill_manual(values = grad_list, breaks = NULL) +
  new_scale_fill() +
  geom_sankeynode(aes(fill = node, color = node), position = pos_n2, show.legend = FALSE) +
  scale_fill_manual(values = mycolor, breaks = NULL) + scale_color_manual(values = mycolor, breaks = NULL) +
  geom_text(data = dff %>% filter(connector == "from"), stat = "sankeynode", aes(label = node),
            position = position_sankey(order = "descending", v_space = "auto", width = 0.05, nudge_x = -0.06),
            angle = 90, hjust = 0.5, vjust = 0.5, cex = 3.2, color = "black") +
  geom_text(data = dff %>% filter(connector == "to"), stat = "sankeynode", aes(label = node),
            position = position_sankey(order = "descending", v_space = "auto", width = 0.05, nudge_x = -0.05),
            angle = 180, hjust = 0.5, vjust = 0.5, cex = 3.2, color = "black") +
  coord_cartesian(clip = "off") +
  theme_void() +
  theme(plot.margin = margin(0.3, 2.5, 0.3, 2.5, unit = "cm"), legend.position = "none",
        plot.background = element_rect(fill = "white", color = NA))
# Rotate 180 degrees as in book so Intertidal_zone is on left and Region on right; labels pre-rotated
p <- ggplotify::as.ggplot(p, angle = -180)
print(p)
