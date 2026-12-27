# @figsize 4.2 3.4
# 图4.1 灰色画布：ggplot() 创建初始灰色空白画布（保留 ggplot2 默认灰色底与白色网格线）
suppressPackageStartupMessages(library(ggplot2))
p <- ggplot() + theme(axis.text = element_blank(), axis.ticks = element_blank(), axis.title = element_blank())
print(p)
