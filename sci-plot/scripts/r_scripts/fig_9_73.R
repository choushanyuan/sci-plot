# @figsize 9.4 4.2

suppressPackageStartupMessages({library(tidyverse); library(ggflowchart); library(patchwork); library(grid)})
data1 <- data.frame(from = c("NA", "NA"), to = c("Stroma rich", "LumU"), stringsAsFactors = FALSE)
node_data <- data.frame(name = c("NA", "Stroma rich", "LumU"), type = c("Type 1", "Type 2", "Type 3"), stringsAsFactors = FALSE)
p1 <- ggflowchart(data1, node_data, fill = type, color = NA, text_colour = "white") +
  scale_fill_manual(values = c("Type 1" = "grey40", "Type 2" = "#C18748", "Type 3" = "#F98400")) +
  theme(legend.position = "none", plot.margin = unit(c(0.5, 0.5, 0.5, 1), "cm")) +
  annotate("text", x = 0, y = 1.4, label = "Ureter", size = 3.5, color = "black") +
  annotate("text", x = 0, y = 1.7, label = "WCM031", size = 4.2, color = "black", fontface = "bold") +
  annotate("text", x = -1.25, y = 1.0, label = "pUTUC", size = 3.3, color = "black") +
  annotate("text", x = -1.25, y = 0.0, label = "mUTUC", size = 3.3, color = "black") +
  annotate("text", x = -0.5, y = -0.55, label = "Liver \n(M1)", size = 3.2, color = "black") +
  annotate("text", x = 0.5, y = -0.55, label = "Liver \n(M2)", size = 3.2, color = "black") +
  coord_cartesian(xlim = c(-1.6, 1.8), ylim = c(-1.2, 2.2), clip = "off")

data2 <- data.frame(from = c("LumP", "LumP"), to = c("LumP ", "LumP  "), stringsAsFactors = FALSE)
node_data2 <- data.frame(name = c("LumP", "LumP ", "LumP  "), type = c("Type 1", "Type 1", "Type 1"), stringsAsFactors = FALSE)
p2 <- ggflowchart(data2, node_data2, fill = type, color = NA, text_colour = "white") +
  scale_fill_manual(values = c("Type 1" = "#7294D4")) +
  theme(legend.position = "none", plot.margin = unit(c(0.5, 0.5, 0.5, 1), "cm")) +
  annotate("text", x = 0, y = 1.4, label = "Renal pelvis", size = 3.5, color = "black") +
  annotate("text", x = 0, y = 1.7, label = "WCM068", size = 4.2, color = "black", fontface = "bold") +
  annotate("text", x = -1.25, y = 1.0, label = "pUTUC", size = 3.3, color = "black") +
  annotate("text", x = -1.25, y = 0.0, label = "mUTUC", size = 3.3, color = "black") +
  annotate("text", x = -0.5, y = -0.55, label = "Adrenal gland \n(M1)", size = 3.0, color = "black") +
  annotate("text", x = 0.6, y = -0.55, label = "Peritoneum \n(M2)", size = 3.0, color = "black") +
  coord_cartesian(xlim = c(-1.6, 1.8), ylim = c(-1.2, 2.2), clip = "off")

out <- patchwork::wrap_plots(list(p1, p2), ncol = 2)
print(out)
