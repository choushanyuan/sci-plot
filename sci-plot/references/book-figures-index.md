# 电子书 208 幅编号图完整索引（图 3.1 – 图 10.31）

本索引覆盖《R语言学术图表绘制：用 ggplot2 绘制顶级期刊图表》第 3–10 章全部 **208 个编号插图**（已逐一核对图号连续无缺号），每张图均已绑定经过实跑验证的 Python 绘图配方函数 `recipe_id` 与预设参数 `preset_kwargs`。

原书页码与 PDF 页码严格满足：`PDF 页码 = 书印刷页码 + 10`（适用于文件名 `R语言学术图表绘制_xin_搜索版.pdf`，共 353 页）。

## 目录

- 第 3 章：ggplot2 与 tidyverse 快速入门（2 图，图 3.1–3.2）
- 第 4 章：ggplot2 图形语法与主题拼图（22 图，图 4.1–4.22）
- 第 5 章：学术配色与调色板（8 图，图 5.1–5.8）
- 第 6 章：基础图形系列（散点/折线/条形/箱线/饼图）（43 图，图 6.1–6.43）
- 第 7 章：统计检验、降维、生存与森林图（9 图，图 7.1–7.9）
- 第 8 章：文本字体、自定义图例、双Y轴、分面与嵌套热图（14 图，图 8.1–8.14）
- 第 9 章：期刊进阶图（火山/热图/云雨/桑基/层级/生信/表格等）（79 图，图 9.1–9.79）
- 第 10 章：个性化与复杂组合图（Mantel/网络/Circos/组合热图等）（31 图，图 10.1–10.31）

## 按图号/图名快速调用

### Python API

```python
import sys
sys.path.insert(0, r'<skill_dir>/scripts')  # 将 <skill_dir> 替换为本 Skill 的实际路径
from sci_plot import plot_book_figure, get_figure, search_figures

# 1) 按图号绘图（支持 '9.12' 或 '图9.12'）
plot_book_figure('图9.12', out='./out/fig9_12')   # 自动输出 fig9_12.pdf + fig9_12.png

# 2) 按图名或关键词查图（可模糊搜索）
hits = search_figures('火山图')   # 返回匹配的图号、图题、recipe_id 等列表
for h in hits:
    plot_book_figure(h['fig_id'], out=f"./out/Fig{h['fig_id'].replace('.', '_')}")

# 3) 替换成用户自己的数据（列名不同时通过 x/y/group 等显式传入）
plot_book_figure('图7.9', data='my_hr_table.csv', out='./out/my_forest')

# 4) 若希望图片内嵌书图标题（默认不加图题，符合期刊主图规范）
plot_book_figure('图9.12', with_title=True, out='./out/fig9_12_titled')
```

### 命令行 CLI

```bash
# 列出全部 208 图清单（可加 --chapter 9 只看某章）
python scripts/sci_plot_cli.py book --list

# 按图号、多个图号或图名关键词绘图
python scripts/sci_plot_cli.py book --query 9.12 --out ./out
python scripts/sci_plot_cli.py book --query 图9.12 图7.9 火山图 --palette CNS01 --out ./out

# 批量绘制整章或全部 208 图
python scripts/sci_plot_cli.py book --chapters 3,9 --out ./ch_3_9
python scripts/sci_plot_cli.py book --all --out ./all_208
```

**色板名友好别名**：CLI 与 `plot_recipe` / `plot_book_figure` 入口已自动规范化常见别名，如 `NPG` / `Nature` → `ggsci_npg`，`Science` → `ggsci_aaas`，`CNS01` / `配色1` → `cns_01`，`Okabe-Ito` → `okabe_ito`。

---

## 第 3 章 ggplot2 与 tidyverse 快速入门（图 3.1–3.2）

| 图号 | 图题 | 所属小节 | 印刷页 / PDF页 | 配方函数 recipe_id | 原书 R 包 / geom 参考 |
|---|---|---|---|---|---|
| 图3.1 | tidyverse包集合 | 3 | p.11 / PDF 21 | `tidyverse_diagram` | — |
| 图3.2 | 宽表转长表 | 3 | p.13 / PDF 23 | `wide_to_long_diagram` | — |

## 第 4 章 ggplot2 图形语法与主题拼图（图 4.1–4.22）

| 图号 | 图题 | 所属小节 | 印刷页 / PDF页 | 配方函数 recipe_id | 原书 R 包 / geom 参考 |
|---|---|---|---|---|---|
| 图4.1 | 灰色画布 | 4.2 几何对象 | p.38 / PDF 48 | `gray_canvas_plot` | — |
| 图4.2 | 几何对象 | 4.2 几何对象 | p.39 / PDF 49 | `geom_gallery` | — |
| 图4.3 | 美学映射 | 4.3 美学映射 | p.40 / PDF 50 | `aes_mapping_demo` | `geom_point`, `geom_spoke`, `geom_text` |
| 图4.4 | 几何对象多种映射 | 4.2 几何对象 | p.42 / PDF 52 | `aes_mapping_demo` | — |
| 图4.5 | 美学映射分类 | 4.3 美学映射 | p.42 / PDF 52 | `aes_taxonomy_diagram` | `geom_point`, `geom_spoke`, `geom_text` |
| 图4.6 | 比例尺 | 4.4 比例尺 | p.44 / PDF 54 | `scale_demo` | `geom_col`, `geom_point` |
| 图4.7 | 图形内部注释 | 4.6 标签与注释 | p.48 / PDF 58 | `label_annotation_demo` | `grid`<br>`geom_point` |
| 图4.8 | 图形外部注释 | 4.6 标签与注释 | p.49 / PDF 59 | `label_annotation_demo` | `grid`<br>`geom_point` |
| 图4.9 | 基础分面 | 4.7 分面 | p.51 / PDF 61 | `facet_demo` | `tidyverse`<br>`geom_point` |
| 图4.10 | 图例调整 | 4.8 图例 | p.53 / PDF 63 | `legend_demo` | `geom_point`, `geom_tile` |
| 图4.11 | 自定义多图例属性 | 4.8 图例 | p.54 / PDF 64 | `legend_demo` | `geom_point`, `geom_tile` |
| 图4.12 | 图例间距调整 | 4.8 图例 | p.55 / PDF 65 | `legend_demo` | `geom_point`, `geom_tile` |
| 图4.13 | 图例键样式 | 4.8 图例 | p.55 / PDF 65 | `legend_demo` | `geom_point`, `geom_tile` |
| 图4.14 | 修改图例形状 | 4.8 图例 | p.56 / PDF 66 | `legend_demo` | `geom_point`, `geom_tile` |
| 图4.15 | ggplot2常用的预设主题 | 4.9 主题 | p.56 / PDF 66 | `theme_gallery` | `tidyverse`<br>`geom_point` |
| 图4.16 | 主题设置项 | 4.9 主题 | p.57 / PDF 67 | `theme_elements_anatomy` | `tidyverse`<br>`geom_point` |
| 图4.17 | theme()函数实例 | 4.10 统计变换函数 | p.60 / PDF 70 | `theme_override_demo` | — |
| 图4.18 | 水平拼图 | 4.12 拼图 | p.63 / PDF 73 | `combo_patchwork` | `cowplot`, `patchwork`, `tidyverse`<br>`geom_point` |
| 图4.19 | 垂直拼图 | 4.12 拼图 | p.63 / PDF 73 | `combo_patchwork` | `cowplot`, `patchwork`, `tidyverse`<br>`geom_point` |
| 图4.20 | 嵌套拼图 | 4.12 拼图 | p.64 / PDF 74 | `combo_patchwork` | `cowplot`, `patchwork`, `tidyverse`<br>`geom_point` |
| 图4.21 | 添加注释标签 | 4.6 标签与注释 | p.64 / PDF 74 | `combo_patchwork` | `grid`<br>`geom_point` |
| 图4.22 | 内嵌子图 | 4.12 拼图 | p.65 / PDF 75 | `combo_patchwork` | `cowplot`, `patchwork`, `tidyverse`<br>`geom_point` |

## 第 5 章 学术配色与调色板（图 5.1–5.8）

| 图号 | 图题 | 所属小节 | 印刷页 / PDF页 | 配方函数 recipe_id | 原书 R 包 / geom 参考 |
|---|---|---|---|---|---|
| 图5.1 | RColorBrewer调色板的整体配色效果 | 5.2 RColorBrewer调色板 | p.67 / PDF 77 | `palette_overview` | `RColorBrewer`, `scales`, `tidyverse`<br>`geom_bar` |
| 图5.2 | RColorBrewer调色板案例 | 5.2 RColorBrewer调色板 | p.68 / PDF 78 | `palette_case` | `RColorBrewer`, `scales`, `tidyverse`<br>`geom_bar` |
| 图5.3 | scico调色板 | 5.4 scico调色板 | p.69 / PDF 79 | `palette_overview` | `scico`, `tidyverse`<br>`geom_raster` |
| 图5.4 | scico调色板案例 | 5.4 scico调色板 | p.70 / PDF 80 | `palette_case` | `scico`, `tidyverse`<br>`geom_raster` |
| 图5.5 | wesanderson调色板 | 5.5 wesanderson调色板 | p.70 / PDF 80 | `palette_overview` | `wesanderson` |
| 图5.6 | wesanderson调色板案例 | 5.5 wesanderson调色板 | p.71 / PDF 81 | `palette_case` | `wesanderson` |
| 图5.7 | MetBrewer调色板的配色风格 | 5.6 MetBrewer调色板 | p.72 / PDF 82 | `palette_overview` | `MetBrewer`, `tidyverse` |
| 图5.8 | MetBrewer调色板案例 | 5.6 MetBrewer调色板 | p.73 / PDF 83 | `palette_case` | `MetBrewer`, `tidyverse` |

## 第 6 章 基础图形系列（散点/折线/条形/箱线/饼图）（图 6.1–6.43）

| 图号 | 图题 | 所属小节 | 印刷页 / PDF页 | 配方函数 recipe_id | 原书 R 包 / geom 参考 |
|---|---|---|---|---|---|
| 图6.1 | 基础散点图 | 6.1.1 绘制基础散点图 | p.75 / PDF 85 | `scatter_base` | `tidyverse`<br>`geom_point` |
| 图6.2 | R语言中内置点的形状 | 6.1.2 散点图修改形状与颜色 | p.76 / PDF 86 | `point_shape_gallery` | `ggstar`<br>`geom_point` |
| 图6.3 | ggstar包内的形状 | 6.1.2 散点图修改形状与颜色 | p.76 / PDF 86 | `star_shape_gallery` | `ggstar`<br>`geom_point` |
| 图6.4 | 散点图修改形状 | 6.1.2 散点图修改形状与颜色 | p.77 / PDF 87 | `scatter_shapes` | `ggstar`<br>`geom_point` |
| 图6.5 | 散点图修改形状与颜色 | 6.1.2 散点图修改形状与颜色 | p.78 / PDF 88 | `scatter_shapes` | `ggstar`<br>`geom_point` |
| 图6.6 | 散点图属性映射 | 6.1.4 散点图添加文本标签 | p.79 / PDF 89 | `scatter_continuous_map` | `RColorBrewer`, `ggforce`, `ggrepel`, `ggtext`, `tidyverse`<br>`geom_mark_circle`, `geom_point`, `geom_text`, `geom_text_repel` |
| 图6.7 | 散点图添加文本标签 | 6.1.4 散点图添加文本标签 | p.80 / PDF 90 | `scatter_labels` | `RColorBrewer`, `ggforce`, `ggrepel`, `ggtext`, `tidyverse`<br>`geom_mark_circle`, `geom_point`, `geom_text`, `geom_text_repel` |
| 图6.8 | 散点图个性化添加文本标签 | 6.1.4 散点图添加文本标签 | p.81 / PDF 91 | `scatter_repel` | `RColorBrewer`, `ggforce`, `ggrepel`, `ggtext`, `tidyverse`<br>`geom_mark_circle`, `geom_point`, `geom_text`, `geom_text_repel` |
| 图6.9 | 对特定点进行标注 | 6.1.4 散点图添加文本标签 | p.82 / PDF 92 | `scatter_highlight_label` | `RColorBrewer`, `ggforce`, `ggrepel`, `ggtext`, `tidyverse`<br>`geom_mark_circle`, `geom_point`, `geom_text`, `geom_text_repel` |
| 图6.10 | 散点图添加特殊字符 | 6.1.5 散点图添加拟合线 | p.84 / PDF 94 | `scatter_math_text` | `geom_point`, `geom_smooth` |
| 图6.11 | 散点图添加拟合线 | 6.1.5 散点图添加拟合线 | p.85 / PDF 95 | `scatter_fit` | `geom_point`, `geom_smooth` |
| 图6.12 | 散点图添加模型系数 | 6.1.7 散点图添加置信区间 | p.87 / PDF 97 | `scatter_model_eq` | — |
| 图6.13 | 散点图添加置信区间 | 6.1.7 散点图添加置信区间 | p.87 / PDF 97 | `scatter_ci` | — |
| 图6.14 | 散点图进行区域缩放 | 6.1.8 散点图进行区域缩放 | p.88 / PDF 98 | `scatter_zoom` | — |
| 图6.15 | 极坐标散点图 | 6.1.9 绘制极坐标散点图 | p.89 / PDF 99 | `polar_scatter` | `tidyverse`<br>`geom_point` |
| 图6.16 | 簇状散点图 | 6.1.10 绘制簇状散点图 | p.89 / PDF 99 | `scatter_dodge` | — |
| 图6.17 | 蜂群点图 | 6.1.11 绘制蜂群点图 | p.90 / PDF 100 | `beeswarm_plot` | `ggbeeswarm`, `tidyverse` |
| 图6.18 | 误差线点图 | 6.1.12 绘制误差线点图 | p.91 / PDF 101 | `errorbar_point` | `ggbeeswarm`, `tidyverse` |
| 图6.19 | 散点矩阵图 | 6.1.13 绘制散点矩阵图 | p.92 / PDF 102 | `scatter_matrix` | `tidyverse` |
| 图6.20 | 基础折线图 | 6.2.1 绘制基础折线图 | p.93 / PDF 103 | `line_base` | `tidyverse` |
| 图6.21 | R语言中的线型 | 6.2.2 修改折线图线型 | p.93 / PDF 103 | `linetype_gallery` | `geom_line` |
| 图6.22 | 折线图修改线型 | 6.2.3 折线图添加文本 | p.94 / PDF 104 | `line_linetypes` | `geom_line` |
| 图6.23 | 折线图添加文本 | 6.2.3 折线图添加文本 | p.95 / PDF 105 | `line_text` | `geom_line` |
| 图6.24 | 常规折线与平滑曲线 | 6.2.5 折线图添加区间带 | p.96 / PDF 106 | `line_smooth` | `tidyverse`<br>`geom_line`, `geom_point`, `geom_ribbon`, `geom_xspline` |
| 图6.25 | 折线图添加区间带 | 6.2.5 折线图添加区间带 | p.97 / PDF 107 | `line_ribbon` | `tidyverse`<br>`geom_line`, `geom_point`, `geom_ribbon`, `geom_xspline` |
| 图6.26 | 折线图高亮展示数据 | 6.2.6 折线图高亮展示数据 | p.97 / PDF 107 | `line_highlight` | `geom_line` |
| 图6.27 | 基础条形图 | 6.3.1 绘制基础条形图 | p.99 / PDF 109 | `bar_basic` | `geom_text` |
| 图6.28 | 簇状条形图 | 6.3.2 绘制簇状条形图 | p.100 / PDF 110 | `bar_grouped` | `geom_bar` |
| 图6.29 | 分面条形图 | 6.3.3 绘制堆砌条形图 | p.101 / PDF 111 | `bar_facet` | `geom_errorbar` |
| 图6.30 | 堆砌条形图 | 6.3.4 绘制百分比堆砌条形图 | p.102 / PDF 112 | `bar_stacked` | `scales`<br>`geom_col` |
| 图6.31 | 百分比堆砌条形图 | 6.3.4 绘制百分比堆砌条形图 | p.103 / PDF 113 | `bar_percent` | `scales`<br>`geom_col` |
| 图6.32 | 条形图添加图案 | 6.3.5 条形图添加图案 | p.104 / PDF 114 | `bar_pattern` | `geom_col_pattern` |
| 图6.33 | 条形图截断坐标轴 | 6.3.6 条形图截断坐标轴 | p.105 / PDF 115 | `bar_broken_axis` | `geom_colpattern` |
| 图6.34 | 基础箱线图 | 6.4.1 绘制基础箱线图 | p.106 / PDF 116 | `box_basic` | — |
| 图6.35 | 箱线图添加槽口 | 6.4.2 箱线图添加槽口 | p.107 / PDF 117 | `box_notch` | `geom_boxplot` |
| 图6.36 | 簇状箱线图 | 6.4.3 绘制簇状箱线图 | p.108 / PDF 118 | `box_grouped` | `geom_boxplot`, `geom_jitter` |
| 图6.37 | 极坐标箱线图 | 6.4.4 绘制极坐标箱线图 | p.108 / PDF 118 | `box_polar` | — |
| 图6.38 | 箱线图添加均值 | 6.4.5 箱线图添加均值 | p.109 / PDF 119 | `box_mean` | — |
| 图6.39 | 小提琴图 | 6.4.6 绘制小提琴图 | p.110 / PDF 120 | `violin_basic` | `geom_boxplot`, `geom_text`, `geom_violin` |
| 图6.40 | 基础饼图 | 6.5.1 绘制基础饼图 | p.111 / PDF 121 | `pie_basic` | `tidyverse`<br>`geom_bar`, `geom_boxplot`, `geom_text` |
| 图6.41 | 分裂饼图 | 6.5.2 绘制甜甜圈图 | p.112 / PDF 122 | `pie_exploded` | — |
| 图6.42 | 甜甜圈图 | 6.5.2 绘制甜甜圈图 | p.113 / PDF 123 | `pie_donut` | — |
| 图6.43 | 3D饼图 | 6.5.3 绘制3D饼图 | p.113 / PDF 123 | `pie_3d` | `tidyverse` |

## 第 7 章 统计检验、降维、生存与森林图（图 7.1–7.9）

| 图号 | 图题 | 所属小节 | 印刷页 / PDF页 | 配方函数 recipe_id | 原书 R 包 / geom 参考 |
|---|---|---|---|---|---|
| 图7.1 | 独立样本t检验 | 7.1 t检验 | p.116 / PDF 126 | `ttest_plot` | `rstatix`, `tidyverse` |
| 图7.2 | 多组独立样本t检验 | 7.1 t检验 | p.117 / PDF 127 | `ttest_plot` | `rstatix`, `tidyverse` |
| 图7.3 | 秩和检验 | 7.2 Wilcoxon检验 | p.118 / PDF 128 | `wilcoxon_plot` | `ggpubr`, `rstatix`, `tidyverse`<br>`geom_boxplot` |
| 图7.4 | 单因素方差分析 | 7.3 方差分析 | p.119 / PDF 129 | `anova_panel` | `tidyverse`<br>`geom_boxplot`, `geom_jitter`, `geom_text` |
| 图7.5 | PCA分析 | 7.4 PCA分析 | p.121 / PDF 131 | `pca_plot` | `RColorBrewer`, `factoextra`, `tidyverse` |
| 图7.6 | PCoA分析 | 7.5 PCoA分析 | p.125 / PDF 135 | `pcoa_plot` | `vegan`<br>`geom_boxplot`, `geom_point`, `geom_text`, `geom_vline` |
| 图7.7 | NMDS分析 | 7.6 NMDS分析 | p.128 / PDF 138 | `nmds_plot` | `vegan`<br>`geom_point`, `geom_text` |
| 图7.8 | Kaplan-Meier曲线 | 7.7 生存分析 | p.130 / PDF 140 | `survival_km` | `ggh4x`, `survival`, `tidyverse`<br>`geom_errorbarh`, `geom_point`, `geom_rect`, `geom_text` |
| 图7.9 | 森林图 | 7.7 生存分析 | p.132 / PDF 142 | `forest_plot` | `ggh4x`, `survival`, `tidyverse`<br>`geom_errorbarh`, `geom_point`, `geom_rect`, `geom_text` |

## 第 8 章 文本字体、自定义图例、双Y轴、分面与嵌套热图（图 8.1–8.14）

| 图号 | 图题 | 所属小节 | 印刷页 / PDF页 | 配方函数 recipe_id | 原书 R 包 / geom 参考 |
|---|---|---|---|---|---|
| 图8.1 | ggplot2中统一文本 | 8.2 图例构建 | p.134 / PDF 144 | `text_font_demo` | `ComplexHeatmap`, `tidyverse`<br>`geom_point`, `geom_text` |
| 图8.2 | 中文字符显示 | 8.2 图例构建 | p.134 / PDF 144 | `text_font_demo` | `ComplexHeatmap`, `tidyverse`<br>`geom_point`, `geom_text` |
| 图8.3 | 自定义绘制图例 | 8.3 双Y轴设置 | p.136 / PDF 146 | `custom_legend_plot` | `ggtext`, `tidyverse`<br>`geom_errorbar`, `geom_hline`, `geom_line`, `geom_point`, `geom_ribbon` |
| 图8.4 | 双Y轴图 | 8.3 双Y轴设置 | p.136 / PDF 146 | `dual_axis_plot` | `ggtext`, `tidyverse`<br>`geom_errorbar`, `geom_hline`, `geom_line`, `geom_point`, `geom_ribbon` |
| 图8.5 | 定义分面背景颜色 | 8.4 分面增强 | p.139 / PDF 149 | `facet_enhance` | `MetBrewer`, `ggh4x`, `tidyverse`<br>`geom_tile` |
| 图8.6 | 分面面板尺寸调整 | 8.4 分面增强 | p.139 / PDF 149 | `facet_enhance` | `MetBrewer`, `ggh4x`, `tidyverse`<br>`geom_tile` |
| 图8.7 | 分面嵌套注释 | 8.4 分面增强 | p.141 / PDF 151 | `facet_enhance` | `MetBrewer`, `ggh4x`, `tidyverse`<br>`geom_tile` |
| 图8.8 | 分面多层注释 | 8.4 分面增强 | p.142 / PDF 152 | `facet_enhance` | `MetBrewer`, `ggh4x`, `tidyverse`<br>`geom_tile` |
| 图8.9 | 嵌入图像 | 8.5 外部图像嵌入 | p.144 / PDF 154 | `image_embed_plot` | `ggtext`, `tidyverse`<br>`geom_bar` |
| 图8.10 | 渐变色箱线图 | 8.6 渐变色 | p.146 / PDF 156 | `gradient_box` | `MetBrewer`, `ggtext`, `grid`, `tidyverse`<br>`geom_bar`, `geom_boxplot`, `geom_grob_npc`, `geom_rect` |
| 图8.11 | 图形外部添加渐变色 | 8.6 渐变色 | p.149 / PDF 159 | `external_gradient_plot` | `MetBrewer`, `ggtext`, `grid`, `tidyverse`<br>`geom_bar`, `geom_boxplot`, `geom_grob_npc`, `geom_rect` |
| 图8.12 | 嵌套线段注释热图 | 8.7 嵌套与分组的艺术 | p.151 / PDF 161 | `nested_heatmap` | `RColorBrewer`, `ggforce`, `ggtext`, `tidyverse`<br>`geom_shape`, `geom_tile` |
| 图8.13 | 嵌套色块注释热图 | 8.7 嵌套与分组的艺术 | p.152 / PDF 162 | `nested_heatmap` | `RColorBrewer`, `ggforce`, `ggtext`, `tidyverse`<br>`geom_shape`, `geom_tile` |
| 图8.14 | 图例分组热图 | 8.7 嵌套与分组的艺术 | p.154 / PDF 164 | `nested_heatmap` | `RColorBrewer`, `ggforce`, `ggtext`, `tidyverse`<br>`geom_shape`, `geom_tile` |

## 第 9 章 期刊进阶图（火山/热图/云雨/桑基/层级/生信/表格等）（图 9.1–9.79）

| 图号 | 图题 | 所属小节 | 印刷页 / PDF页 | 配方函数 recipe_id | 原书 R 包 / geom 参考 |
|---|---|---|---|---|---|
| 图9.1 | 气泡图 | 9.1 气泡图 | p.155 / PDF 165 | `bubble_plot` | `MetBrewer`, `ggcirclepack`, `ggpubr`, `tidyverse`<br>`geom_point` |
| 图9.2 | 堆砌气泡图 | 9.1 气泡图 | p.157 / PDF 167 | `packed_bubble` | `MetBrewer`, `ggcirclepack`, `ggpubr`, `tidyverse`<br>`geom_point` |
| 图9.3 | 散点图添加边际分布 | 9.2 边际分布图 | p.158 / PDF 168 | `marginal_plot` | `tidyverse`<br>`geom_errorbar`, `geom_point`, `geom_ribbon` |
| 图9.4 | 多类别拟合曲线散点图 | 9.3 密度散点图 | p.161 / PDF 171 | `multi_fit_scatter` | `MetBrewer`, `tidyverse` |
| 图9.5 | 密度散点图 | 9.3 密度散点图 | p.162 / PDF 172 | `density_scatter` | `MetBrewer`, `tidyverse` |
| 图9.6 | 轨迹点图 | 9.4 轨迹点图 | p.164 / PDF 174 | `trajectory_plot` | `ggforce`, `ggh4x`, `scales`, `tidyverse`<br>`geom_link`, `geom_path`, `geom_point`, `geom_text`, `geom_vline` |
| 图9.7 | 时间趋势变化散点图 | 9.5 棒棒糖图 | p.165 / PDF 175 | `time_trend_scatter` | `MetBrewer`, `ggh4x`, `tidyverse`<br>`geom_point`, `geom_segment` |
| 图9.8 | 正负分布棒棒糖图 | 9.5 棒棒糖图 | p.167 / PDF 177 | `lollipop_plot` | `MetBrewer`, `ggh4x`, `tidyverse`<br>`geom_point`, `geom_segment` |
| 图9.9 | 基础哑铃图 | 9.6 哑铃图 | p.168 / PDF 178 | `dumbbell_plot` | `ggstar`, `tidyverse` |
| 图9.10 | 凹凸图 | 9.7 凹凸图 | p.169 / PDF 179 | `bump_plot` | `ggbump`, `tidyverse`<br>`geom_point` |
| 图9.11 | 三元气泡图 | 9.1 气泡图 | p.171 / PDF 181 | `ternary_plot` | `MetBrewer`, `ggcirclepack`, `ggpubr`, `tidyverse`<br>`geom_point` |
| 图9.12 | 火山图 | 9.9 火山图 | p.174 / PDF 184 | `volcano_plot` | `ggrepel`, `ggtext`, `tidyverse`<br>`geom_abline`, `geom_hline`, `geom_point`, `geom_text_repel`, `geom_vline` |
| 图9.13 | 双变量火山图 | 9.9 火山图 | p.174 / PDF 184 | `bivariate_quadrant` | `ggrepel`, `ggtext`, `tidyverse`<br>`geom_abline`, `geom_hline`, `geom_point`, `geom_text_repel`, `geom_vline` |
| 图9.14 | 正负分布条形图 | 9.10 正负分布条形图 | p.177 / PDF 187 | `diverging_bar` | `ggh4x`, `tidyverse`<br>`geom_col`, `geom_vline` |
| 图9.15 | 条形图叠加图像元素 | 9.11 条形图叠加图像元素 | p.178 / PDF 188 | `image_embed_plot` | — |
| 图9.16 | 径向条形图 | 9.12 径向条形图 | p.179 / PDF 189 | `radial_bar` | `geom_image`, `geom_text` |
| 图9.17 | 柱状图叠加散点 | 9.13 柱状图叠加散点 | p.181 / PDF 191 | `bar_scatter` | `ggpubr`, `rstatix`, `tidyverse`<br>`geom_text` |
| 图9.18 | 配对连线柱状图 | 9.13 柱状图叠加散点 | p.182 / PDF 192 | `paired_bar_connect` | `ggpubr`, `rstatix`, `tidyverse`<br>`geom_text` |
| 图9.19 | 金字塔图 | 9.14 金字塔图 | p.184 / PDF 194 | `population_pyramid` | `geom_col`, `geom_hline`, `geom_line` |
| 图9.20 | 冲积图 | 9.15 冲积图 | p.185 / PDF 195 | `alluvial_plot` | `ggalluvial`, `scales`, `tidyverse`<br>`geom_alluvium`, `geom_stratum` |
| 图9.21 | 多阶段分类冲积图 | 9.15 冲积图 | p.187 / PDF 197 | `alluvial_plot` | `ggalluvial`, `scales`, `tidyverse`<br>`geom_alluvium`, `geom_stratum` |
| 图9.22 | 聚类堆砌柱状图 | 9.16 聚类堆砌柱状图 | p.189 / PDF 199 | `clustered_stacked_bar` | `MetBrewer`, `tidyverse`<br>`geom_tippoint` |
| 图9.23 | 多重注释堆砌柱状图 | 9.17 多重注释柱状图 | p.191 / PDF 201 | `annotated_stacked_bar` | `MetBrewer`, `ggchicklet`, `scales`, `tidyverse` |
| 图9.24 | 圆角分段柱状图 | 9.18 环状柱状图 | p.192 / PDF 202 | `rounded_stacked_bar` | `ggtext`, `tidyverse`<br>`geom_point`, `geom_textpath` |
| 图9.25 | 环状柱状图 | 9.18 环状柱状图 | p.194 / PDF 204 | `ring_bar` | `ggtext`, `tidyverse`<br>`geom_point`, `geom_textpath` |
| 图9.26 | 南丁格尔图 | 9.19 南丁格尔图 | p.195 / PDF 205 | `nightingale` | `tidyverse`<br>`geom_col` |
| 图9.27 | 柱状图添加拟合曲线与回归方程 | 9.20 柱状图添加拟合曲线与回归方程 | p.196 / PDF 206 | `bar_fit_eq` | `geom_col`, `geom_smooth`, `geom_text`, `geom_textpath`, `geom_xspline` |
| 图9.28 | 双Y轴柱状图 | 9.21 双Y轴柱状图 | p.198 / PDF 208 | `dual_axis_plot` | `tidyverse`<br>`geom_bar`, `geom_errorbar` |
| 图9.29 | 基础堆砌面积图 | 9.22 面积图 | p.199 / PDF 209 | `area_plot` | `MetBrewer`, `ggh4x`, `scales`, `tidyverse`<br>`geom_area`, `geom_line`, `geom_stream` |
| 图9.30 | 分面堆砌面积图 | 9.22 面积图 | p.199 / PDF 209 | `area_plot` | `MetBrewer`, `ggh4x`, `scales`, `tidyverse`<br>`geom_area`, `geom_line`, `geom_stream` |
| 图9.31 | 百分比堆砌面积图 | 9.22 面积图 | p.200 / PDF 210 | `area_plot` | `MetBrewer`, `ggh4x`, `scales`, `tidyverse`<br>`geom_area`, `geom_line`, `geom_stream` |
| 图9.32 | 时间序列面积图 | 9.22 面积图 | p.201 / PDF 211 | `area_plot` | `MetBrewer`, `ggh4x`, `scales`, `tidyverse`<br>`geom_area`, `geom_line`, `geom_stream` |
| 图9.33 | 折线面积图 | 9.22 面积图 | p.203 / PDF 213 | `area_plot` | `MetBrewer`, `ggh4x`, `scales`, `tidyverse`<br>`geom_area`, `geom_line`, `geom_stream` |
| 图9.34 | 地平线图 | 9.23 地平线图 | p.204 / PDF 214 | `horizon_plot` | `geom_horizon` |
| 图9.35 | 山脊图 | 9.24 山脊图 | p.205 / PDF 215 | `ridgeline_plot` | `tidyverse`<br>`geom_density_ridges` |
| 图9.36 | 基础维恩图 | 9.25 维恩图 | p.206 / PDF 216 | `venn_plot` | `UpSetR`, `tidyverse` |
| 图9.37 | 维恩图展示hub基因 | 9.25 维恩图 | p.208 / PDF 218 | `venn_hub` | `UpSetR`, `tidyverse` |
| 图9.38 | 实际比例维恩图 | 9.25 维恩图 | p.209 / PDF 219 | `venn_proportional` | `UpSetR`, `tidyverse` |
| 图9.39 | 维恩点图 | 9.25 维恩图 | p.209 / PDF 219 | `upset_plot` | `UpSetR`, `tidyverse` |
| 图9.40 | 基础热图 | 9.26 热图系列 | p.212 / PDF 222 | `heatmap_basic` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.41 | 注释热图 | 9.26 热图系列 | p.213 / PDF 223 | `heatmap_annotated` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.42 | 多层注释热图 | 9.26 热图系列 | p.213 / PDF 223 | `heatmap_multi_annot` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.43 | 聚类热图 | 9.26 热图系列 | p.216 / PDF 226 | `heatmap_cluster` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.44 | pheatmap版热图 | 9.26 热图系列 | p.217 / PDF 227 | `heatmap_cluster` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.45 | tidyheatmaps版热图 | 9.26 热图系列 | p.218 / PDF 228 | `heatmap_tidy` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.46 | 气泡热图 | 9.26 热图系列 | p.219 / PDF 229 | `bubble_heatmap` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.47 | 3D热图 | 9.26 热图系列 | p.220 / PDF 230 | `heatmap_3d` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.48 | 环状热图 | 9.26 热图系列 | p.221 / PDF 231 | `ring_heatmap` | `ComplexHeatmap`, `MetBrewer`, `RColorBrewer`, `ape`, `corrplot`<br>`geom_text`, `geom_textpath`, `geom_tile` |
| 图9.49 | 进阶版环状热图 | 9.27 组内相关性热图 | p.223 / PDF 233 | `ring_heatmap_advanced` | `corrplot`, `tidyverse` |
| 图9.50 | 组内相关性热图 | 9.27 组内相关性热图 | p.224 / PDF 234 | `corr_circle_heatmap` | `corrplot`, `tidyverse` |
| 图9.51 | 组内相关性热图添加P值 | 9.27 组内相关性热图 | p.224 / PDF 234 | `corr_pval_heatmap` | `corrplot`, `tidyverse` |
| 图9.52 | 饼状热图 | 9.28 箱线图进阶 | p.225 / PDF 235 | `corr_pie_heatmap` | `corrplot`, `ggh4x`, `tidyverse`<br>`geom_boxplot`, `geom_half_point_panel`, `geom_line`, `geom_point`, `geom_smooth` |
| 图9.53 | 箱线图添加显著性 | 9.28 箱线图进阶 | p.227 / PDF 237 | `box_signif` | `corrplot`, `ggh4x`, `tidyverse`<br>`geom_boxplot`, `geom_half_point_panel`, `geom_line`, `geom_point`, `geom_smooth` |
| 图9.54 | 全能型箱线图 | 9.28 箱线图进阶 | p.229 / PDF 239 | `super_boxplot` | `corrplot`, `ggh4x`, `tidyverse`<br>`geom_boxplot`, `geom_half_point_panel`, `geom_line`, `geom_point`, `geom_smooth` |
| 图9.55 | 半侧箱线图 | 9.28 箱线图进阶 | p.231 / PDF 241 | `half_boxplot` | `corrplot`, `ggh4x`, `tidyverse`<br>`geom_boxplot`, `geom_half_point_panel`, `geom_line`, `geom_point`, `geom_smooth` |
| 图9.56 | 分面小提琴图 | 9.29 小提琴图进阶 | p.233 / PDF 243 | `violin_facet` | `ggh4x`, `ggpubr`, `tidyverse`<br>`geom_boxplot`, `geom_vlolln` |
| 图9.57 | 分裂小提琴图 | 9.29 小提琴图进阶 | p.234 / PDF 244 | `split_violin` | `ggh4x`, `ggpubr`, `tidyverse`<br>`geom_boxplot`, `geom_vlolln` |
| 图9.58 | 云雨图 | 9.30 云雨图 | p.236 / PDF 246 | `raincloud_plot` | `geom_boxplot`, `geom_dots`, `geom_half_point`, `geom_half_violin`, `geom_line` |
| 图9.59 | 配对连线云雨图 | 9.30 云雨图 | p.238 / PDF 248 | `paired_raincloud` | `geom_boxplot`, `geom_dots`, `geom_half_point`, `geom_half_violin`, `geom_line` |
| 图9.60 | 基础桑基图 | 9.31 桑基图 | p.241 / PDF 251 | `sankey_plot` | `ggsankeyfier`, `tidyverse`<br>`geom_aankeyedge`, `geom_sankeyedge`, `geom_sankeynode`, `geom_text` |
| 图9.61 | 渐变色桑基图 | 9.31 桑基图 | p.241 / PDF 251 | `sankey_plot` | `ggsankeyfier`, `tidyverse`<br>`geom_aankeyedge`, `geom_sankeyedge`, `geom_sankeynode`, `geom_text` |
| 图9.62 | 多层级桑基图 | 9.31 桑基图 | p.246 / PDF 256 | `sankey_plot` | `ggsankeyfier`, `tidyverse`<br>`geom_aankeyedge`, `geom_sankeyedge`, `geom_sankeynode`, `geom_text` |
| 图9.63 | 矩形树状图 | 9.32 矩形树状图 | p.247 / PDF 257 | `treemap_plot` | `tidyverse`<br>`geom_treemap`, `geom_treemap_subgroup_text`, `geom_treemap_text` |
| 图9.64 | Voronoi图 | 9.33 Voronoi图 | p.248 / PDF 258 | `voronoi_plot` | `ggsci`, `tidyverse` |
| 图9.65 | 马赛克图 | 9.34 马赛克图 | p.249 / PDF 259 | `mosaic_plot` | `geom_polygon` |
| 图9.66 | 旭日图 | 9.35 旭日图 | p.251 / PDF 261 | `sunburst_plot` | `ggmosaic`, `ggsci`, `tidyverse`<br>`geom_mosaic`, `geom_textpath` |
| 图9.67 | 基础华夫图 | 9.36 华夫图 | p.253 / PDF 263 | `waffle_plot` | `ggbrick`, `scales`, `tidyverse`, `waffle`<br>`geom_waffle` |
| 图9.68 | 砖块风格华夫图 | 9.36 华夫图 | p.254 / PDF 264 | `waffle_plot` | `ggbrick`, `scales`, `tidyverse`, `waffle`<br>`geom_waffle` |
| 图9.69 | 基础词云图 | 9.37 词云图 | p.255 / PDF 265 | `wordcloud_plot` | `ggwordcloud`, `tidyverse`, `wordcloud2`<br>`geom_brick` |
| 图9.70 | 特殊形状词云图 | 9.37 词云图 | p.256 / PDF 266 | `wordcloud_plot` | `ggwordcloud`, `tidyverse`, `wordcloud2`<br>`geom_brick` |
| 图9.71 | 基因结构图 | 9.38 基因结构图 | p.257 / PDF 267 | `gene_structure` | `gggenes`, `tidyverse` |
| 图9.72 | 质粒图谱 | 9.39 流程图 | p.257 / PDF 267 | `plasmid_map` | `patchwork`, `plasmapR`, `tidyverse` |
| 图9.73 | 流程图 | 9.39 流程图 | p.259 / PDF 269 | `flowchart_plot` | `patchwork`, `plasmapR`, `tidyverse` |
| 图9.74 | Whittaker生物群系图 | 9.41 表格图 | p.260 / PDF 270 | `whittaker_plot` | `gt`, `patchwork`, `tidyverse`<br>`geom_point` |
| 图9.75 | 基础表格图 | 9.41 表格图 | p.261 / PDF 271 | `table_plot` | `gt`, `patchwork`, `tidyverse`<br>`geom_point` |
| 图9.76 | 复杂表格图 | 9.41 表格图 | p.261 / PDF 271 | `table_plot` | `gt`, `patchwork`, `tidyverse`<br>`geom_point` |
| 图9.77 | 扩展表格图 | 9.41 表格图 | p.263 / PDF 273 | `table_plot` | `gt`, `patchwork`, `tidyverse`<br>`geom_point` |
| 图9.78 | 雷达图 | 9.42 雷达图 | p.264 / PDF 274 | `radar_plot` | `MetBrewer`, `gt`, `gtExtras`, `patchwork`, `scales` |
| 图9.79 | 批量绘制雷达图 | 9.42 雷达图 | p.265 / PDF 275 | `radar_batch` | `MetBrewer`, `gt`, `gtExtras`, `patchwork`, `scales` |

## 第 10 章 个性化与复杂组合图（Mantel/网络/Circos/组合热图等）（图 10.1–10.31）

| 图号 | 图题 | 所属小节 | 印刷页 / PDF页 | 配方函数 recipe_id | 原书 R 包 / geom 参考 |
|---|---|---|---|---|---|
| 图10.1 | 个性化误差点图 | 10.1 个性化误差点图 | p.266 / PDF 276 | `custom_errorbar` | `Hmisc`, `broom`, `ggpubr`, `grid`, `tidyverse`<br>`geom_hline`, `geom_jitter`, `geom_segment` |
| 图10.2 | 分组型误差点图 | 10.1 个性化误差点图 | p.269 / PDF 279 | `custom_errorbar` | `Hmisc`, `broom`, `ggpubr`, `grid`, `tidyverse`<br>`geom_hline`, `geom_jitter`, `geom_segment` |
| 图10.3 | 个性化哑铃图 | 10.2 个性化哑铃图 | p.272 / PDF 282 | `custom_dumbbell` | `ggforce`, `tidyverse`<br>`geom_1ink`, `geom_point`, `geom_text`, `geom_textaes` |
| 图10.4 | 多组别火山图 | 10.3 多组别火山图 | p.274 / PDF 284 | `multi_volcano` | `geom_jitter`, `geom_rect`, `geom_text_repel` |
| 图10.5 | 曼哈顿图 | 10.4 曼哈顿图 | p.277 / PDF 287 | `manhattan_plot` | `geom_hline`, `geom_point`, `geom_text` |
| 图10.6 | 配对箱线图 | 10.5 配对箱线图进阶 | p.279 / PDF 289 | `paired_boxplot` | `geom_boxplot`, `geom_line` |
| 图10.7 | 云雨图进阶 | 10.6 云雨图进阶 | p.282 / PDF 292 | `advanced_raincloud` | `geom_boxplot`, `geom_half_violin`, `geom_jitter` |
| 图10.8 | 游泳图 | 10.7 游泳图 | p.285 / PDF 295 | `swimmer_plot` | `geom_point`, `geom_rect`, `geom_text`, `geom_vline` |
| 图10.9 | 散点饼图 | 10.8 散点饼图 | p.288 / PDF 298 | `scatter_pie_plot` | `RColorBrewer`, `scales`, `tidyverse` |
| 图10.10 | 个性化面积图 | 10.9 个性化面积图 | p.290 / PDF 300 | `custom_area_strips` | `ggh4x`<br>`geom_col`, `geom_line`, `geom_tile` |
| 图10.11 | 多组别方差分析图 | 10.10 多组别方差分析图 | p.292 / PDF 302 | `anova_group_plot` | `ggh4x`<br>`geom_errorbar` |
| 图10.12 | 基础和弦图 | 10.11 和弦图 | p.295 / PDF 305 | `chord_plot` | `geom_text` |
| 图10.13 | 和弦图自定义文本 | 10.11 和弦图 | p.297 / PDF 307 | `chord_plot` | `geom_text` |
| 图10.14 | 个性化和弦图 | 10.11 和弦图 | p.299 / PDF 309 | `chord_plot` | `geom_text` |
| 图10.15 | 融合基因的Circos图 | 10.12 Circos图 | p.299 / PDF 309 | `circos_plot` | `circlize`, `tidyverse` |
| 图10.16 | Circos基因热图 | 10.12 Circos图 | p.302 / PDF 312 | `circos_plot` | `circlize`, `tidyverse` |
| 图10.17 | 基因互作Circos图 | 10.12 Circos图 | p.303 / PDF 313 | `circos_plot` | `circlize`, `tidyverse` |
| 图10.18 | 单基因相关性网络图 | 10.13 网络图系列 | p.305 / PDF 315 | `network_ego` | `Hmisc`, `corrplot`, `ggraph`, `igraph`, `tidyverse`<br>`geom_edge_arc`, `geom_edge_diagonal`, `geom_edge_link`, `geom_node_point`, `geom_node_text` |
| 图10.19 | 多基因相关性网络图 | 10.13 网络图系列 | p.307 / PDF 317 | `network_corr` | `Hmisc`, `corrplot`, `ggraph`, `igraph`, `tidyverse`<br>`geom_edge_arc`, `geom_edge_diagonal`, `geom_edge_link`, `geom_node_point`, `geom_node_text` |
| 图10.20 | 节点链接图 | 10.13 网络图系列 | p.309 / PDF 319 | `network_nodelink` | `Hmisc`, `corrplot`, `ggraph`, `igraph`, `tidyverse`<br>`geom_edge_arc`, `geom_edge_diagonal`, `geom_edge_link`, `geom_node_point`, `geom_node_text` |
| 图10.21 | 模块互作网络图 | 10.13 网络图系列 | p.311 / PDF 321 | `network_module` | `Hmisc`, `corrplot`, `ggraph`, `igraph`, `tidyverse`<br>`geom_edge_arc`, `geom_edge_diagonal`, `geom_edge_link`, `geom_node_point`, `geom_node_text` |
| 图10.22 | 聚类网络图 | 10.13 网络图系列 | p.311 / PDF 321 | `network_clustered` | `Hmisc`, `corrplot`, `ggraph`, `igraph`, `tidyverse`<br>`geom_edge_arc`, `geom_edge_diagonal`, `geom_edge_link`, `geom_node_point`, `geom_node_text` |
| 图10.23 | 嵌套圆形图 | 10.14 嵌套圆形图 | p.312 / PDF 322 | `nested_circles_plot` | `MetBrewer`, `ggforce`<br>`geom_edge_link`, `geom_mark_ellipse`, `geom_ngde_circle`, `geom_node_cirole`, `geom_node_text` |
| 图10.24 | 组合桑基图 | 10.15 组合桑基图 | p.316 / PDF 326 | `combo_sankey` | `RColorBrewer`, `ggsankeyfier`, `patchwork`, `tidyverse`<br>`geom_sankeynode`, `geom_text` |
| 图10.25 | 离散型热图 | 10.16 离散型热图 | p.318 / PDF 328 | `discrete_heatmap` | `patchwork`, `tidyverse`<br>`geom_segment`, `geom_text`, `geom_tile` |
| 图10.26 | Mantel检验复合热图 | 10.17 Mantel检验复合热图 | p.321 / PDF 331 | `mantel_plot` | `vegan`<br>`geom_aouple`, `geom_tile` |
| 图10.27 | 组间相关性热图 | 10.18 组间相关性热图 | p.323 / PDF 333 | `between_corr_heatmap` | `geom_point`, `geom_text`, `geom_tile` |
| 图10.28 | 对角线热图 | 10.19 对角线热图 | p.325 / PDF 335 | `diagonal_heat_tri` | — |
| 图10.29 | 多分组相关性热图 | 10.20 多分组相关性热图 | p.327 / PDF 337 | `multi_group_corr_plot` | `ggDoubleHeat`, `grid`, `tidyverse`<br>`geom_point`, `geom_text`, `geom_tile` |
| 图10.30 | 综合类热图 | 10.21 综合类热图 | p.330 / PDF 340 | `composite_tree_dot_bar` | `ComplexHeatmap`, `grid`, `patchwork`, `tidyverse`<br>`geom_col`, `geom_tiplab` |
| 图10.31 | 个性化极坐标热图 | 10.22 个性化极坐标热图 | p.336 / PDF 346 | `polar_heatmap` | `RColorBrewer`, `tidyverse`<br>`geom_segment`, `geom_textpath`, `geom_tile` |
