# @figsize 7.6 6.8
# @mode scratch
suppressPackageStartupMessages({library(corrplot); library(datasets); library(magrittr)})
data(mtcars)
res1 <- cor.mtest(mtcars, conf.level = 0.95)
cor(mtcars) %>% corrplot(type = "lower", order = "hclust", tl.srt = 0, tl.col = "black", tl.cex = 1,
                         p.mat = res1$p, insig = "label_sig", sig.level = c(0.001, 0.01, 0.05),
                         pch.cex = 1.1, pch.col = "white", cl.ratio = 0.2, number.cex = 0.8)
