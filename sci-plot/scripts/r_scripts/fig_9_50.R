# @figsize 11.6 6.4
# @mode scratch
suppressPackageStartupMessages({library(corrplot); library(datasets); library(graphics)})
data(mtcars)
par(mfrow = c(1, 2), mar = c(1, 1, 2, 2), oma = c(1, 1, 1, 1))
corrplot(cor(mtcars), method = "circle", order = "hclust", type = "full", tl.srt = 90, tl.col = "black",
         addCoef.col = "black", number.cex = 0.65, tl.cex = 0.9, cl.ratio = 0.14)
corrplot(cor(mtcars), method = "circle", order = "hclust", type = "lower", tl.srt = 0, tl.col = "black",
         addCoef.col = "black", number.cex = 0.65, tl.cex = 0.9, cl.ratio = 0.14)
