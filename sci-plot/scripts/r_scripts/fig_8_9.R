# @figsize 9.8 4.8
suppressPackageStartupMessages({library(tidyverse); library(ggtext); library(ggimage); library(ggpp); library(grid); library(patchwork)})
# Generate self-contained black human silhouette PNG in tempdir() (no external image dependency)
sil_path <- file.path(tempdir(), "human_silhouette_book.png")
grDevices::png(sil_path, width = 260, height = 650, bg = "transparent", type = "cairo")
par(mar = c(0, 0, 0, 0), xaxs = "i", yaxs = "i")
plot.new(); plot.window(c(0, 1), c(0, 1), asp = 1)
# Head
symbols(0.5, 0.90, circles = 0.09, inches = FALSE, add = TRUE, fg = NA, bg = "black")
# Torso + shoulders + legs polygon (y up)
px <- c(0.33, 0.67, 0.62, 0.59, 0.58, 0.56, 0.53, 0.51, 0.49, 0.47, 0.44, 0.41, 0.42, 0.38, 0.34)
py <- c(0.78, 0.78, 0.52, 0.35, 0.05, 0.05, 0.44, 0.47, 0.44, 0.05, 0.05, 0.35, 0.52, 0.60, 0.60)
# Cleaner silhouette body + legs + arms via simple polygons
polygon(c(0.34, 0.66, 0.63, 0.60, 0.58, 0.42, 0.40, 0.37), c(0.79, 0.79, 0.56, 0.45, 0.05, 0.05, 0.45, 0.56), col = "black", border = NA)
polygon(c(0.41, 0.59, 0.62, 0.56, 0.53, 0.47, 0.44, 0.38, 0.39), c(0.46, 0.46, 0.05, 0.05, 0.43, 0.43, 0.05, 0.05, 0.46), col = "black", border = NA)
polygon(c(0.33, 0.36, 0.34, 0.31), c(0.79, 0.79, 0.42, 0.42), col = "black", border = NA)
polygon(c(0.67, 0.64, 0.66, 0.69), c(0.79, 0.79, 0.42, 0.42), col = "black", border = NA)
dev.off()

genus <- tibble('Host genus' = c("Humans", "*Sus* (pigs)", "*Gallus* (chickens)", "*Bos* (cattle)", "*Anas* (ducks)", "Others", "Missing"),
                value = c(74, 9, 3, 1, 1, 9, 3))
genus$'Host genus' <- factor(genus$'Host genus', levels = genus$'Host genus')
col <- c("grey", "#E6A0C4", "#046C9A", "#FAD510", "#CB2314", "#74A089", "grey30")

pa <- ggplot(genus, aes(x = "", y = value, fill = `Host genus`)) +
  geom_bar(width = 1, stat = "identity", color = "black") +
  coord_polar("y") +
  geom_image(image = sil_path, x = 0, y = 0, size = 0.13) +
  scale_fill_manual(values = col) +
  theme(panel.background = element_blank(), plot.background = element_blank(),
        axis.text = element_blank(), axis.title = element_blank(), axis.ticks = element_blank(),
        legend.text = element_markdown(color = "black", size = 11),
        legend.title = element_text(color = "black", size = 12)) +
  labs(caption = "(a)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))

# (b) using ggpp geom_grob_npc with a rasterGrob of the same human silhouette (matching book's flavor.tb method)
human_img <- magick::image_read(sil_path)
flavo.tb <- tibble(x = 0.5, y = 0.5, width = 0.20, height = 0.55, grob = list(grid::rasterGrob(image = human_img)))
pb <- ggplot(genus, aes(x = "", y = value, fill = `Host genus`)) +
  geom_bar(width = 1, stat = "identity", color = "black") +
  coord_polar("y") +
  ggpp::geom_grob_npc(data = flavo.tb, aes(label = grob, npcx = x, npcy = y, vp.width = width, vp.height = height), inherit.aes = FALSE) +
  scale_fill_manual(values = col) +
  theme_void() + guides(fill = "none") +
  labs(caption = "(b)") + theme(plot.caption = element_text(hjust = 0.5, size = 12))
wrap_plots(list(pa, pb), ncol = 2)
