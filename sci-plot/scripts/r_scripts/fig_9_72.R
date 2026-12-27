# @figsize 8.6 8.4

suppressPackageStartupMessages({library(tidyverse); library(ggforce)})
# Plasmid 6129 bp circular map: colored backbone arcs with arrowheads + outer callout labels
# Angles in degrees (0 = right, increasing counter-clockwise; ggplot geom_arc_bar uses radians, 0 at right CCW)
segs <- tribble(
  ~label, ~a_start, ~a_end, ~col,
  "araBAD promoter", 95, 78, "#5BAE9B",
  "pBAD", 76, 22, "#6FB89E",
  "6xHis / tag", 20, -18, "#83BFA3",
  "cat promoter", -20, -58, "#4EA48D",
  "cat", -60, -105, "#3D8E7D",
  "rrnB T1 terminator", -107, -142, "#7AB7A2",
  "T2 terminator", -144, -178, "#A7CBB9",
  "AmpR", -180, -228, "#79B8A6",
  "pBR322ori", -230, -266, "#D9B38C"
)
# Convert start/end deg to radians (a_start > a_end clockwise; geom_arc_bar expects start<end CCW)
seg_df <- segs %>% mutate(a1 = a_end * pi / 180, a2 = a_start * pi / 180, id = row_number())

# Generate arrow tip triangles at a1 end of each arc (pointing along decreasing angle direction)
tip_rows <- lapply(seq_len(nrow(seg_df)), function(i) {
  th <- seg_df$a1[i]; r_in <- 3.35; r_out <- 4.15
  # Arrow direction is clockwise (decreasing theta), tip at angle th - 3 deg
  tip_th <- th - 3.5 * pi/180
  base_th <- th + 2.5 * pi/180
  p1 <- c(r_in - 0.18, NA); # build manually below
  data.frame(
    x = c((r_out+0.05) * cos(tip_th), r_out*cos(base_th), r_in*cos(base_th)),
    y = c((r_out+0.05) * sin(tip_th), r_out*sin(base_th), r_in*sin(base_th)),
    grp = i, col = seg_df$col[i]
  )
})
tip_df <- bind_rows(tip_rows)

# Outer labels positioned around circle at specific angles with leader lines
labels <- tribble(
  ~txt, ~ang_deg, ~side,
  "pBAD Forward", 72, "L",
  "araBAD promoter", 88, "R",
  "6xHis", 32, "R",
  "pBAD Reverse", 14, "R",
  "rrnB T1 terminator", -22, "R",
  "T2 terminator", -38, "R",
  "AmpR promoter", -62, "R",
  "F1ori-R", -95, "R",
  "CAT-R", -128, "R",
  "cat promoter", -150, "R",
  "L4440", -172, "R",
  "pBR322ori-F", 165, "L",
  "pBRRevBam", 145, "L",
  "cat gene", 118, "L"
)
# Adjust positions into a clean non-overlapping ring around circumference
labels <- tribble(
  ~txt, ~ang_deg,
  "pBAD Forward", 88,
  "araBAD promoter", 74,
  "6xHis", 58,
  "pBAD Reverse", 42,
  "rrnB T1 terminator", 26,
  "T2 terminator", 11,
  "AmpR promoter", -5,
  "F1ori-R", -21,
  "CAT-R", -37,
  "cat promoter", -53,
  "L4440", -69,
  "pBR322ori-F", 195,
  "pBRRevBam", 176,
  "cat gene", 116
)
labels <- labels %>% mutate(
  rad = ang_deg * pi/180,
  r0 = 4.25, r1 = 5.45,
  x0 = r0*cos(rad), y0 = r0*sin(rad),
  x1 = r1*cos(rad), y1 = r1*sin(rad),
  hj = ifelse(cos(rad) >= 0, 0, 1)
)

p <- ggplot() +
  geom_circle(aes(x0 = 0, y0 = 0, r = 4.2), color = "grey60", linewidth = 0.8) +
  geom_circle(aes(x0 = 0, y0 = 0, r = 3.3), color = "grey60", linewidth = 0.8) +
  geom_arc_bar(data = seg_df, aes(x0 = 0, y0 = 0, r0 = 3.3, r = 4.2, start = a1, end = a2, fill = col),
               color = NA, show.legend = FALSE) +
  geom_polygon(data = tip_df, aes(x = x, y = y, group = grp, fill = col), color = NA, show.legend = FALSE) +
  # Backbone ticks every 10 deg
  annotate("segment", x = 4.2*cos(seq(0, 2*pi, length.out=37)), y = 4.2*sin(seq(0, 2*pi, length.out=37)),
           xend = 4.35*cos(seq(0, 2*pi, length.out=37)), yend = 4.35*sin(seq(0, 2*pi, length.out=37)), color = "grey50", linewidth = 0.4) +
  geom_segment(data = labels, aes(x = x0, y = y0, xend = x1*0.98, yend = y1*0.98),
               arrow = arrow(length = unit(0.08, "cm"), type = "open"), color = "black", linewidth = 0.45) +
  geom_label(data = labels %>% mutate(xl = x1*1.02 + ifelse(hj == 0, 0.15, -0.15), yl = y1*1.02),
             aes(x = xl, y = yl, label = txt, hjust = hj),
             fill = "white", color = "black", size = 2.7, label.size = 0.3, label.padding = unit(0.16, "lines"), label.r = unit(0.08, "lines")) +
  annotate("text", x = 0, y = 0.3, label = "Plasmid Name", fontface = "bold", size = 4.5, color = "black") +
  annotate("text", x = 0, y = -0.3, label = "6129 bp", size = 4.0, color = "black") +
  scale_fill_identity() +
  coord_fixed(xlim = c(-8.2, 8.2), ylim = c(-6.6, 6.6)) +
  theme_void() + theme(plot.background = element_rect(fill = "white", color = NA))
print(p)
