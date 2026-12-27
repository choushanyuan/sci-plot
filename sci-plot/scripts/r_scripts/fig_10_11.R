# @figsize 11.4 7.8
suppressPackageStartupMessages({library(tidyverse); library(multcompView); library(ggthemes)})
set.seed(111)
gene_ids <- c("HvOSCA1.1", "HvOSCA1.3_2", "HvOSCA1.4", "HvOSCA2.1_1", "HvOSCA2.1_2",
              "HvOSCA2.2", "HvOSCA2.4", "HvOSCA3.1", "HvOSCA4.1")
cond_treat <- c("ABA", "Cold", "PEG", "Salt")
tps <- c("Moc", "06h", "12h", "24h")
col_nms <- as.vector(outer(cond_treat, tps, function(g, t) paste0(g, "_", t)))

# Wide matrix 27 rows (9 genes x 3 reps) x 16 treatment columns with distinct expression profiles per gene
wide_rows <- list()
prof_templates <- list(
  matrix(c(1.0,0.9,0.6,0.4, 1.0,2.1,0.9,0.5, 1.0,0.8,2.3,2.2, 1.0,1.7,0.6,1.0), nrow=4, byrow=TRUE), # placeholder replaced below
  NULL
)
# Explicit 9 x (4 groups x 4 times) mean table inspired by book Fig 10.11
mean_tab <- array(1, dim = c(9, 4, 4)) # [gene, treat(ABA,Cold,PEG,Salt), time(Moc,06h,12h,24h)]
# Gene 1 HvOSCA1.1
mean_tab[1,,] <- matrix(c(1.0,0.9,0.6,0.5,  1.0,2.2,0.9,0.5,  1.0,0.8,2.2,2.1,  1.0,1.7,0.6,1.0), nrow=4, byrow=TRUE)
# Gene 2 HvOSCA1.3_2
mean_tab[2,,] <- matrix(c(1.0,1.1,0.9,1.2,  1.0,1.2,2.0,1.3,  1.0,2.3,1.6,1.2,  1.0,1.1,2.1,1.0), nrow=4, byrow=TRUE)
# Gene 3 HvOSCA1.4
mean_tab[3,,] <- matrix(c(1.0,1.3,0.2,0.2,  1.0,1.1,1.2,0.8,  1.0,1.0,0.6,3.6,  1.0,2.7,0.5,1.1), nrow=4, byrow=TRUE)
# Gene 4 HvOSCA2.1_1
mean_tab[4,,] <- matrix(c(1.0,2.3,2.8,2.1,  1.0,3.1,2.8,1.5,  1.0,0.6,0.6,0.9,  0.7,0.5,0.8,2.0), nrow=4, byrow=TRUE)
# Gene 5 HvOSCA2.1_2
mean_tab[5,,] <- matrix(c(1.0,1.5,0.9,0.9,  1.0,1.7,1.0,0.9,  1.0,1.1,0.7,1.2,  1.0,1.4,1.6,1.3), nrow=4, byrow=TRUE)
# Gene 6 HvOSCA2.2
mean_tab[6,,] <- matrix(c(1.0,0.9,0.6,0.7,  1.0,1.5,0.5,0.2,  1.0,0.4,0.4,0.6,  0.9,1.0,0.4,0.5), nrow=4, byrow=TRUE)
# Gene 7 HvOSCA2.4
mean_tab[7,,] <- matrix(c(1.0,1.5,0.7,0.8,  1.0,0.9,0.8,0.7,  1.0,1.6,1.7,1.8,  1.0,1.3,3.2,1.1), nrow=4, byrow=TRUE)
# Gene 8 HvOSCA3.1
mean_tab[8,,] <- matrix(c(1.0,2.2,0.7,1.6,  1.0,2.8,0.8,1.8,  1.0,1.2,1.3,1.4,  1.0,1.3,4.8,2.8), nrow=4, byrow=TRUE)
# Gene 9 HvOSCA4.1
mean_tab[9,,] <- matrix(c(1.0,1.1,1.3,1.5,  1.0,3.8,1.1,0.4,  1.0,1.0,0.8,1.1,  1.0,1.0,0.9,1.1), nrow=4, byrow=TRUE)

for (gi in 1:9) {
  for (rep_i in 1:3) {
    vals <- sapply(1:4, function(ti) sapply(1:4, function(tpj) max(0.02, rnorm(1, mean_tab[gi, ti, tpj], mean_tab[gi, ti, tpj]*0.07))))
    row_v <- as.numeric(vals) # column-major! vals[ti, tpj] -> need row-major by cond_treat then tps
    row_v <- as.vector(t(vals)) # row-major: treat 1 four times, treat 2 four times ...
    names(row_v) <- col_nms
    wide_rows[[length(wide_rows)+1]] <- data.frame(geneID = gene_ids[gi], as.list(row_v), check.names = FALSE)
  }
}
df_raw <- bind_rows(wide_rows)
df <- df_raw %>% pivot_longer(-geneID) %>%
  separate(col = name, into = c("group", "name"), sep = "_")


suppressPackageStartupMessages(library(patchwork))
aov_data <- data.frame()
gene_ids_plot <- paste0("Hv", gene_ids)
for (gi in seq_along(gene_ids)) {
  sub_raw <- df[df$geneID == gene_ids[gi], ]
  p_list_g <- split(sub_raw, sub_raw$group)
  for (i in seq_along(p_list_g)) {
    dat <- p_list_g[[i]] %>% dplyr::select(geneID, group, name, value)
    fit <- aov(value ~ name, data = dat)
    tukey <- TukeyHSD(fit)
    cld <- multcompLetters4(fit, tukey)
    summary_df <- dat %>% group_by(name) %>%
      summarise(value_mean = mean(value), sd = sd(value), .groups = "drop")
    letter_vec <- cld[[1]]
    letters_df <- data.frame(name = names(letter_vec), Tukey = as.character(letter_vec), stringsAsFactors = FALSE)
    summary_df <- summary_df %>% left_join(letters_df, by = "name") %>% mutate(geneID = gene_ids[gi], group = as.character(dat$group[1]))
    aov_data <- bind_rows(aov_data, summary_df)
  }
}
aov_data$name <- factor(aov_data$name, levels = c("Moc", "06h", "12h", "24h"))
aov_data$group <- factor(aov_data$group, levels = c("ABA", "Cold", "PEG", "Salt"))
fill_cols <- c("Moc" = "#6EA3D2", "06h" = "#2F4A40", "12h" = "#E8C832", "24h" = "#275D8C")
plist_gg <- lapply(seq_along(gene_ids), function(gi) {
  sub_a <- aov_data %>% filter(geneID == gene_ids[gi])
  sub_a$geneID <- factor(paste0("Hv", gene_ids[gi]), levels = gene_ids_plot)
  p <- ggplot(sub_a, aes(group, value_mean, fill = name)) +
    geom_bar(stat = "identity", position = position_dodge(0.9), width = 0.86, color = "black", linewidth = 0.25) +
    geom_errorbar(aes(ymax = value_mean + sd, ymin = value_mean - sd),
                  position = position_dodge(0.9), linewidth = 0.45, width = 0.38, color = "black") +
    geom_text(aes(label = Tukey, y = value_mean + sd), size = 2.6, color = "black", vjust = -0.45,
              position = position_dodge(0.9)) +
    scale_fill_manual(values = fill_cols) +
    scale_y_continuous(expand = expansion(mult = c(0, 0.16))) +
    facet_wrap(~ geneID, nrow = 1) +
    labs(x = NULL, y = if (gi %% 3 == 1) "Relative abundance" else NULL) +
    theme_test(base_size = 10) +
    theme(axis.title.x = element_blank(), axis.title.y = element_text(color = "black", size = 8, face = "bold"),
          panel.grid.major = element_line(linewidth = 0.2, color = "#ECECEC"),
          panel.grid.minor = element_blank(),
          strip.background = element_rect(fill = "white", color = "black", linewidth = 0.6),
          strip.text = element_text(face = "bold", size = 8, color = "black"),
          axis.text = element_text(color = "black", size = 7.5),
          plot.margin = margin(0.12, 0.12, 0.12, 0.12, "cm"),
          plot.background = element_rect(fill = "white", color = NA))
  if (gi == 1) {
    p <- p + guides(fill = guide_legend(title = NULL, ncol = 1, byrow = TRUE)) +
      theme(legend.position = "inside", legend.position.inside = c(0.17, 0.80),
            legend.key.size = unit(0.30, "cm"), legend.text = element_text(size = 6.8, color = "black"),
            legend.spacing.y = unit(0.02, "cm"), legend.margin = margin(2, 3, 2, 3),
            legend.background = element_rect(fill = "white", color = NA))
  } else {
    p <- p + theme(legend.position = "none")
  }
  p
})
out <- wrap_plots(plist_gg, nrow = 3, ncol = 3) +
  plot_annotation(theme = theme(plot.background = element_rect(fill = "white", color = NA)))
print(out)