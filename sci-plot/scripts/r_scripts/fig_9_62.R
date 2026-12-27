# @figsize 11.5 7.8
suppressPackageStartupMessages({library(tidyverse); library(ggsankeyfier)})
continents <- c("North America", "Europe", "Asia", "Australia", "South America", "Antarctica",
                "Africa", "Pacific Ocean", "Atlantic Ocean", "Arctic Ocean", "Indian Ocean")
lctypes <- c("forest", "grassland", "cropland", "aquatic", "desert", "woodland",
             "shrubland", "tundra", "wetland", "urban", "mangrove")
habitats <- c("soil", "shoot", "root", "rhizosphere", "deadwood", "air",
              "sediment", "litter", "lichen", "water", "topsoil", "dust")
set.seed(7)
base_rows <- list()
for (ct in continents) {
  for (lc in lctypes) {
    for (hb in sample(habitats, 3)) {
      w <- sample(1:14, 1)
      base_rows[[length(base_rows) + 1]] <- data.frame(Global = "Global", Continent = ct,
        LandCoverType = lc, Habitat = hb, count = w, stringsAsFactors = FALSE)
    }
  }
}
df_base <- bind_rows(base_rows)
agg1 <- df_base %>% group_by(Global, Continent) %>% summarise(count = sum(count), .groups = "drop") %>%
  pivot_stages_longer(stages_from = c("Global", "Continent"), values_from = "count")
agg2 <- df_base %>% group_by(Continent, LandCoverType) %>% summarise(count = sum(count), .groups = "drop") %>%
  pivot_stages_longer(stages_from = c("Continent", "LandCoverType"), values_from = "count")
agg3 <- df_base %>% group_by(LandCoverType, Habitat) %>% summarise(count = sum(count), .groups = "drop") %>%
  pivot_stages_longer(stages_from = c("LandCoverType", "Habitat"), values_from = "count")
# Use distinct edge IDs across stages and explicit numeric x positions for 4 levels
# ggsankeyfier relies on factor stage ordering; combine with explicit levels in exact column order
comb <- bind_rows(agg1, agg2, agg3)
comb$stage <- factor(as.character(comb$stage), levels = c("Global", "Continent", "LandCoverType", "Habitat"))
# Unique group+edge ids per stage pair so ribbons don't merge across different stage pairs
comb$edge_id <- paste(comb$stage, comb$edge_id, sep = "_")
pos_all <- position_sankey(width = 0.05, order = "ascending", v_space = "auto")
p <- ggplot(comb, aes(x = stage, y = count, group = node, edge_id = edge_id, connector = connector)) +
  geom_sankeyedge(aes(fill = node), position = pos_all, alpha = 0.45, color = NA, show.legend = FALSE) +
  geom_sankeynode(aes(fill = node, color = node), position = pos_all, show.legend = FALSE) +
  geom_text(stat = "sankeynode", aes(label = node), position = position_sankey(width = 0.05, order = "ascending", v_space = "auto"),
            size = 2.2, color = "black", hjust = 0.5, vjust = 1.2) +
  scale_x_discrete(position = "top", limits = c("Global", "Continent", "LandCoverType", "Habitat")) +
  theme_void() +
  theme(axis.text.x = element_text(color = "#3B9AB2", face = "bold", size = 13, margin = margin(b = 6)),
        legend.position = "none", plot.background = element_rect(fill = "white", color = NA))
print(p)
