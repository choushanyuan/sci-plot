# @figsize 10.2 7.6

suppressPackageStartupMessages({library(tidyverse); library(ggsankeyfier)})
left_nodes <- c("IT", "L4 IT", "VIP", "PVALB", "L6 CT", "LAMP5", "SST", "Oligodendrocyte", "Astrocyte",
                "L6b", "L5/6 IT Car3", "L5/6 NP", "OPC", "Microglia", "PAX6", "L5 ET", "Endothelial", "Pericyte")
right_nodes <- c("Upper-layer intratelencephalic", "Deep-layer intratelencephalic", "CGE interneuron",
                 "MGE interneuron", "Miscellaneous", "Deep-layer corticothalamic and 6b",
                 "Committed oligodendrocyte precursor", "Astrocyte", "LAMP5-LHX6 and Chandelier",
                 "Deep-layer near-projecting", "Oligodendrocyte precursor", "Microglia", "Oligodendrocyte", "Vascular")
edges <- list(
  c("IT", "Upper-layer intratelencephalic", 920), c("IT", "Deep-layer intratelencephalic", 380), c("IT", "Miscellaneous", 85),
  c("L4 IT", "Upper-layer intratelencephalic", 320), c("L4 IT", "Deep-layer intratelencephalic", 210), c("L4 IT", "Miscellaneous", 50),
  c("VIP", "CGE interneuron", 240), c("VIP", "MGE interneuron", 35),
  c("PVALB", "MGE interneuron", 255), c("PVALB", "CGE interneuron", 65),
  c("L6 CT", "Deep-layer corticothalamic and 6b", 230), c("L6 CT", "Deep-layer intratelencephalic", 45),
  c("LAMP5", "MGE interneuron", 170), c("LAMP5", "LAMP5-LHX6 and Chandelier", 85), c("LAMP5", "CGE interneuron", 35),
  c("SST", "MGE interneuron", 185), c("SST", "LAMP5-LHX6 and Chandelier", 25),
  c("Oligodendrocyte", "Oligodendrocyte", 105), c("Oligodendrocyte", "Oligodendrocyte precursor", 32), c("Oligodendrocyte", "Committed oligodendrocyte precursor", 28),
  c("Astrocyte", "Astrocyte", 110), c("Astrocyte", "Miscellaneous", 22),
  c("L6b", "Deep-layer corticothalamic and 6b", 95), c("L6b", "Deep-layer intratelencephalic", 30),
  c("L5/6 IT Car3", "Deep-layer near-projecting", 80), c("L5/6 IT Car3", "Upper-layer intratelencephalic", 25),
  c("L5/6 NP", "Deep-layer near-projecting", 75),
  c("OPC", "Oligodendrocyte precursor", 82), c("OPC", "Committed oligodendrocyte precursor", 28),
  c("Microglia", "Microglia", 78), c("PAX6", "MGE interneuron", 52), c("PAX6", "CGE interneuron", 20),
  c("L5 ET", "Deep-layer near-projecting", 50), c("L5 ET", "Upper-layer intratelencephalic", 18),
  c("Endothelial", "Vascular", 48), c("Pericyte", "Vascular", 35)
)
wide_df <- do.call(rbind, lapply(edges, function(e) data.frame(subclass_label = e[1], predict = e[2], count = as.numeric(e[3]), stringsAsFactors = FALSE)))
wide_df$subclass_label <- factor(wide_df$subclass_label, levels = left_nodes)
wide_df$predict <- factor(wide_df$predict, levels = right_nodes)
df <- pivot_stages_longer(wide_df, stages_from = c("subclass_label", "predict"), values_from = "count")
node_pal <- c("#B85C18", "#A66324", "#1B8CD4", "#5EB5E6", "#3E4C28", "#2F6B40", "#1B9BC4",
              "#1D3F30", "#E06666", "#1A1A1A", "#6E7D6A", "#3A3A3A", "#1E5E58", "#173E2C", "#222222",
              "#454545", "#8E5B48", "#B8B8B8", "#4E3B54", "#4E3B68", "#1D4ED8", "#2B7FD9", "#A6325D",
              "#6D6E75", "#D36B73", "#E573A6", "#8A2D3B", "#7A1F2B", "#2B4A7A")
names(node_pal) <- unique(df$node)
pos_edge <- position_sankey(width = 0.035, order = "ascending", v_space = "auto")
pos_node <- position_sankey(width = 0.035, order = "ascending", v_space = "auto")
pos_lbl_l <- position_sankey(width = 0.035, order = "ascending", v_space = "auto", nudge_x = -0.05)
pos_lbl_r <- position_sankey(width = 0.035, order = "ascending", v_space = "auto", nudge_x = 0.05)
p <- ggplot(data = df %>% filter(count > 0), aes(x = stage, y = count, group = node, edge_id = edge_id, connector = connector)) +
  geom_sankeyedge(aes(fill = node), position = pos_edge, alpha = 0.30, color = NA, show.legend = FALSE) +
  geom_sankeynode(aes(fill = node, color = node), position = pos_node, show.legend = FALSE) +
  geom_text(data = df %>% filter(connector == "from"), stat = "sankeynode", aes(label = node),
            position = pos_lbl_l, hjust = 1, cex = 2.8, color = "black") +
  geom_text(data = df %>% filter(connector == "to"), stat = "sankeynode", aes(label = node),
            position = pos_lbl_r, hjust = 0, cex = 2.8, color = "black") +
  scale_fill_manual(values = node_pal) + scale_color_manual(values = node_pal) +
  coord_cartesian(clip = "off") +
  theme_void() +
  theme(plot.margin = margin(0, 3.2, 0, 3.0, unit = "cm"), legend.position = "none", plot.background = element_rect(fill = "white", color = NA))
print(p)
