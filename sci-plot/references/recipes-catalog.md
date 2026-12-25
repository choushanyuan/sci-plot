# sci-plot 170 个绘图配方函数目录与参数签名

本 Skill 内置 **170 个公开绘图函数**（分布于 `scripts/sci_plot/recipes_*.py` 六个模块中）。其中 **165 个**直接支撑电子书 208 幅编号图的绘制，另外 5 个通用图函数（如 `density_plot`、`histogram_plot`、`anova_plot` 等）主要用于用户数据的智能推荐与扩展绘图。

查询单个函数最新参数签名与说明：

```python
import sys; sys.path.insert(0, r'<skill_dir>/scripts')
from sci_plot import recipe_info, registry
print(recipe_info('volcano_plot'))  # {'recipe_id', 'module', 'family', 'summary', 'params', 'has_var_kw'}
# 中英文关键词路由到 recipe_id：
print(registry.keyword_route('火山图'))
```

## 目录

- 基础几何与 ggplot2 系统 (Ch4–6, 8)（65 个函数）
- 进阶分布、面积、条形与云雨图 (Ch9)（33 个函数）
- 第10章个性化与复杂组合图 (Ch10)（24 个函数）
- 桑基、层级、词云、生信示意与表格雷达 (Ch3, 6, 9)（20 个函数）
- 统计检验、降维生存与集合图 (Ch7, 9)（16 个函数）
- 热图与相关性热图系列 (Ch9)（12 个函数）

## 基础几何与 ggplot2 系统 (Ch4–6, 8)（65 个）

| recipe_id | 功能说明 | 参数列表（不含 **params） | 对应书中图例 |
|---|---|---|---|
| `aes_mapping_demo` | — | `variant` | 图4.3 美学映射、图4.4 几何对象多种映射 |
| `bar_basic` | — | `x`, `y`, `group`, `ax` | 图6.27 基础条形图 |
| `bar_broken_axis` | ggbreak-style truncated y-axis showing bars spanning an explicit break range. | `x`, `y`, `ax` | 图6.33 条形图截断坐标轴 |
| `bar_facet` | Faceted bar charts (facet_wrap) with top strips. | `x`, `y`, `group`, `ax` | 图6.29 分面条形图 |
| `bar_grouped` | — | `x`, `y`, `group`, `ax` | 图6.28 簇状条形图 |
| `bar_pattern` | ggpattern-style bars with hatch patterns mapped to groups. | `x`, `y`, `group`, `ax` | 图6.32 条形图添加图案 |
| `bar_percent` | — | `x`, `y`, `group`, `ax` | 图6.31 百分比堆砌条形图 |
| `bar_stacked` | — | `x`, `y`, `group`, `ax` | 图6.30 堆砌条形图 |
| `beeswarm_plot` | — | `x`, `y`, `group`, `ax` | 图6.17 蜂群点图 |
| `box_basic` | — | `x`, `y`, `ax`, `variant` | 图6.34 基础箱线图 |
| `box_grouped` | — | `x`, `y`, `group`, `ax` | 图6.36 簇状箱线图 |
| `box_mean` | — | `x`, `y`, `ax` | 图6.38 箱线图添加均值 |
| `box_notch` | — | `x`, `y`, `ax` | 图6.35 箱线图添加槽口 |
| `box_polar` | coord_polar() boxplot equivalent: boxplots as quartile polygons on polar axes. | `x`, `y`, `ax` | 图6.37 极坐标箱线图 |
| `combo_patchwork` | patchwork-style panel composition (horizontal, vertical, nested, tags, inset). | `variant` | 图4.18 水平拼图、图4.19 垂直拼图、图4.20 嵌套拼图、图4.21 添加注释标签 等 5 图 |
| `custom_legend_plot` | 图8.3 自定义绘制图例 (ComplexHeatmap/grid Legend grob style custom legend blocks). | （仅 data/palette/title 等） | 图8.3 自定义绘制图例 |
| `density_plot` | — | `x`, `y`, `group`, `ax` | 通用扩展图（数据推荐引擎使用） |
| `dual_axis_plot` | 图8.4 双Y轴图 / 图9.21 双Y轴柱状图 (sec.axis). | `x`, `y`, `ax`, `variant` | 图8.4 双Y轴图、图9.28 双Y轴柱状图 |
| `errorbar_point` | Mean +/- SE or SD point-range plot (with optional mean connecting lines & raw jitter). | `x`, `y`, `group`, `ax` | 图6.18 误差线点图 |
| `external_gradient_plot` | 图8.11 图形外部添加渐变色: external gradient band outside panel with scale labels. | （仅 data/palette/title 等） | 图8.11 图形外部添加渐变色 |
| `facet_demo` | — | `x`, `y`, `group`, `variant` | 图4.9 基础分面 |
| `facet_enhance` | — | `variant` | 图8.5 定义分面背景颜色、图8.6 分面面板尺寸调整、图8.7 分面嵌套注释、图8.8 分面多层注释 |
| `geom_gallery` | 图4.2 几何对象: panel overview of common ggplot2 geoms. | （仅 data/palette/title 等） | 图4.2 几何对象 |
| `gradient_box` | 图8.10 渐变色箱线图: gradient-filled boxes clipped to IQR rectangles. | `x`, `y` | 图8.10 渐变色箱线图 |
| `histogram_plot` | — | `x`, `group`, `ax` | 通用扩展图（数据推荐引擎使用） |
| `image_embed_plot` | ggimage-style bars/points with embedded images. | `x`, `y`, `image` | 图8.9 嵌入图像、图9.15 条形图叠加图像元素 |
| `label_annotation_demo` | — | `variant` | 图4.7 图形内部注释、图4.8 图形外部注释 |
| `legend_demo` | — | `variant` | 图4.10 图例调整、图4.11 自定义多图例属性、图4.12 图例间距调整、图4.13 图例键样式 等 5 图 |
| `line_base` | — | `x`, `y`, `group`, `ax` | 图6.20 基础折线图 |
| `line_highlight` | gghighlight-style: gray context lines with highlighted groups colored and end-labeled. | `x`, `y`, `group`, `ax` | 图6.26 折线图高亮展示数据 |
| `line_linetypes` | — | `x`, `y`, `group`, `ax` | 图6.22 折线图修改线型 |
| `line_ribbon` | — | `x`, `y`, `group`, `ax` | 图6.25 折线图添加区间带 |
| `line_smooth` | — | `x`, `y`, `group`, `ax` | 图6.24 常规折线与平滑曲线 |
| `line_text` | — | `x`, `y`, `group`, `ax`, `variant` | 图6.23 折线图添加文本 |
| `linetype_gallery` | — | （仅 data/palette/title 等） | 图6.21 R语言中的线型 |
| `nested_heatmap` | 图8.12 嵌套线段注释热图, 图8.13 嵌套色块注释热图, 图8.14 图例分组热图. | `row`, `col`, `value`, `variant` | 图8.12 嵌套线段注释热图、图8.13 嵌套色块注释热图、图8.14 图例分组热图 |
| `palette_case` | — | `family` | 图5.2 RColorBrewer调色板案例、图5.4 scico调色板案例、图5.6 wesanderson调色板案例、图5.8 MetBrewer调色板案例 |
| `palette_overview` | 图5.1 RColorBrewer整体配色, 图5.3 scico, 图5.5 wesanderson, 图5.7 MetBrewer. | `family` | 图5.1 RColorBrewer调色板的整体配色效果、图5.3 scico调色板、图5.5 wesanderson调色板、图5.7 MetBrewer调色板的配色风格 |
| `pie_3d` | plotrix::pie3D-style 3D pie: smooth shaded side ribbon + crisp top faces (vector-clean). | `category`, `value`, `ax` | 图6.43 3D饼图 |
| `pie_basic` | — | `category`, `value`, `ax` | 图6.40 基础饼图 |
| `pie_donut` | — | `category`, `value`, `ax` | 图6.42 甜甜圈图 |
| `pie_exploded` | — | `category`, `value`, `ax` | 图6.41 分裂饼图 |
| `point_shape_gallery` | ggplot2 pch shape reference (circles, squares, triangles, stars, cross shapes). | `variant` | 图6.2 R语言中内置点的形状 |
| `polar_scatter` | — | `x`, `y`, `group`, `ax` | 图6.15 极坐标散点图 |
| `position_adjust_demo` | — | （仅 data/palette/title 等） | 通用扩展图（数据推荐引擎使用） |
| `scale_demo` | — | `variant` | 图4.6 比例尺 |
| `scatter_base` | — | `x`, `y`, `group`, `ax` | 图6.1 基础散点图 |
| `scatter_ci` | — | `x`, `y`, `ax` | 图6.13 散点图添加置信区间 |
| `scatter_continuous_map` | — | `x`, `y`, `color`, `size`, `ax` | 图6.6 散点图属性映射 |
| `scatter_dodge` | — | `x`, `y`, `group`, `ax` | 图6.16 簇状散点图 |
| `scatter_fit` | — | `x`, `y`, `group`, `ax` | 图6.11 散点图添加拟合线 |
| `scatter_highlight_label` | — | `x`, `y`, `label`, `group`, `ax` | 图6.9 对特定点进行标注 |
| `scatter_labels` | — | `x`, `y`, `label`, `group`, `ax` | 图6.7 散点图添加文本标签 |
| `scatter_math_text` | — | `x`, `y`, `ax` | 图6.10 散点图添加特殊字符 |
| `scatter_matrix` | GGally::ggpairs equivalent: diagonal density, lower scatter, upper correlation. | `group`, `ax` | 图6.19 散点矩阵图 |
| `scatter_model_eq` | — | `x`, `y`, `group`, `ax` | 图6.12 散点图添加模型系数 |
| `scatter_repel` | — | `x`, `y`, `label`, `ax` | 图6.8 散点图个性化添加文本标签 |
| `scatter_shapes` | — | `x`, `y`, `group`, `ax`, `variant` | 图6.4 散点图修改形状、图6.5 散点图修改形状与颜色 |
| `scatter_zoom` | — | `x`, `y`, `group`, `ax` | 图6.14 散点图进行区域缩放 |
| `stat_transform_demo` | — | （仅 data/palette/title 等） | 通用扩展图（数据推荐引擎使用） |
| `text_font_demo` | — | `variant` | 图8.1 ggplot2中统一文本、图8.2 中文字符显示 |
| `theme_elements_anatomy` | 图4.16 主题设置项: labeled anatomy of ggplot2 theme() elements. | （仅 data/palette/title 等） | 图4.16 主题设置项 |
| `theme_gallery` | — | （仅 data/palette/title 等） | 图4.15 ggplot2常用的预设主题 |
| `theme_override_demo` | — | （仅 data/palette/title 等） | 图4.17 theme()函数实例 |
| `violin_basic` | — | `x`, `y`, `ax` | 图6.39 小提琴图 |

## 进阶分布、面积、条形与云雨图 (Ch9)（33 个）

| recipe_id | 功能说明 | 参数列表（不含 **params） | 对应书中图例 |
|---|---|---|---|
| `alluvial_plot` | 图9.20 冲积图 & 图9.21 多阶段分类冲积图: smooth Bezier alluvial flows between categorical axes. | `cat_cols` | 图9.20 冲积图、图9.21 多阶段分类冲积图 |
| `annotated_stacked_bar` | 图9.23 多重注释堆砌柱状图: stacked composition bars + multi-track group annotation strips on top. | （仅 data/palette/title 等） | 图9.23 多重注释堆砌柱状图 |
| `area_plot` | Chapter 9.22 area charts: stacked, faceted, percent, time-series gradient, line_area. | `x`, `y`, `group`, `mode` | 图9.29 基础堆砌面积图、图9.30 分面堆砌面积图、图9.31 百分比堆砌面积图、图9.32 时间序列面积图 等 5 图 |
| `bar_fit_eq` | 图9.27 柱状图添加拟合曲线与回归方程: mean bars + fitted line (lm/loess) + equation & R² box. | `x`, `y` | 图9.27 柱状图添加拟合曲线与回归方程 |
| `bar_scatter` | 图9.17 柱状图叠加散点: bar mean + error bars + overlaid jittered raw points + significance brackets. | `x`, `y`, `group` | 图9.17 柱状图叠加散点 |
| `box_signif` | 图9.53 箱线图添加显著性: boxplot + jitter + real statistical comparison brackets. | `x`, `y`, `group` | 图9.53 箱线图添加显著性 |
| `bubble_plot` | — | `x`, `y`, `size`, `group`, `ax` | 图9.1 气泡图 |
| `bump_plot` | 图9.10 凹凸图: smooth Bezier rank trajectories across time points (ggbump / geom_sigmoid style). | `x`, `group`, `value` | 图9.10 凹凸图 |
| `clustered_stacked_bar` | 图9.22 聚类堆砌柱状图: left dendrogram clustering bars by composition + right ordered stacked bars. | `group`, `category`, `value` | 图9.22 聚类堆砌柱状图 |
| `density_scatter` | 图9.5 密度散点图: scatter points colored by local 2D KDE density (single-cell CNS classic). | `x`, `y` | 图9.5 密度散点图 |
| `diverging_bar` | 图9.14 正负分布条形图: horizontal diverging bars from 0 (positive right, negative left). | `x`, `y` | 图9.14 正负分布条形图 |
| `dumbbell_plot` | 基础哑铃图 (图9.9): two conditions per category connected by horizontal segment + endpoint dots. | `x`, `y`, `group`, `ax` | 图9.9 基础哑铃图 |
| `half_boxplot` | 图9.55 半侧箱线图: half-width box on left side of slot + jittered strip points on right side. | `x`, `y` | 图9.55 半侧箱线图 |
| `horizon_plot` | 图9.34 地平线图 (ggstream geom_horizon style): multi-band horizon slices mirrored above baseline. | `x`, `y`, `group` | 图9.34 地平线图 |
| `lollipop_plot` | 棒棒糖图 (图9.8 正负分布棒棒糖图; also positive-only & group-colored). | `x`, `y`, `group`, `ax` | 图9.8 正负分布棒棒糖图 |
| `marginal_plot` | 图9.3 散点图添加边际分布: scatter + top & right marginal density/histogram. | `x`, `y`, `group` | 图9.3 散点图添加边际分布 |
| `multi_fit_scatter` | 图9.4 多类别拟合曲线散点图: scatter colored by group with per-group fitted lines + R² labels. | `x`, `y`, `group` | 图9.4 多类别拟合曲线散点图 |
| `nightingale` | 图9.26 南丁格尔图 (Coxcomb / Nightingale rose chart: equal-angle sectors with radius proportional to value). | `x`, `y`, `group` | 图9.26 南丁格尔图 |
| `packed_bubble` | 图9.2 堆砌气泡图: packed non-overlapping circles, area ∝ pop/size, continuous fill via MetBrewer Hiroshige. | `group`, `value`, `size` | 图9.2 堆砌气泡图 |
| `paired_bar_connect` | 图9.18 配对连线柱状图: condition mean bars + paired subject lines connecting across conditions. | `x`, `y`, `group` | 图9.18 配对连线柱状图 |
| `paired_raincloud` | 图9.59 配对连线云雨图: raincloud with paired lines connecting each subject across 2 conditions. | `x`, `y` | 图9.59 配对连线云雨图 |
| `population_pyramid` | 图9.19 金字塔图: population pyramid with two opposing horizontal bars. | `age_col`, `group`, `value` | 图9.19 金字塔图 |
| `radial_bar` | 图9.16 径向条形图: bars radiating outward from inner circle with arc labels and value labels. | `x`, `y`, `group` | 图9.16 径向条形图 |
| `raincloud_plot` | 图9.58 云雨图: cloud (half-violin) + narrow box + rain (jittered points) per category. | `x`, `y`, `show_mean_line` | 图9.58 云雨图 |
| `ridgeline_plot` | 图9.35 山脊图 (ggridges geom_density_ridges style): overlapping KDE filled ridges. | `x`, `group` | 图9.35 山脊图 |
| `ring_bar` | 图9.25 环状柱状图: polar sector bars (geom_col + coord_polar) with textpath arc labels outside. | `x`, `y`, `group` | 图9.25 环状柱状图 |
| `rounded_stacked_bar` | 图9.24 圆角分段柱状图 (ggchicklet geom_chicklet equivalent with rounded FancyBboxPatch segments). | `x`, `y`, `group` | 图9.24 圆角分段柱状图 |
| `split_violin` | 图9.57 分裂小提琴图: two groups share one half each per x category (geom_split_violin). | `x`, `y`, `group` | 图9.57 分裂小提琴图 |
| `super_boxplot` | 图9.54 全能型箱线图: violin + boxplot + mean ± SD + raw jitter + outlier points + mean connecting line. | `x`, `y` | 图9.54 全能型箱线图 |
| `ternary_plot` | 图9.11 三元气泡图 / 三元相图: ternary coordinates with grid, rotated axis labels & ticks. | `x`, `y`, `z`, `group`, `size` | 图9.11 三元气泡图 |
| `time_trend_scatter` | 图9.7 时间趋势变化散点图: time scatter colored by group/time with trend curves. | `x`, `y`, `group` | 图9.7 时间趋势变化散点图 |
| `trajectory_plot` | 图9.6 轨迹点图: ordered trajectory with colored path segments, points and direction arrows. | `x`, `y`, `group` | 图9.6 轨迹点图 |
| `violin_facet` | 图9.56 分面小提琴图: faceted violins by group (facet) or by subgroup x group grid. | `x`, `y`, `group` | 图9.56 分面小提琴图 |

## 第10章个性化与复杂组合图 (Ch10)（24 个）

| recipe_id | 功能说明 | 参数列表（不含 **params） | 对应书中图例 |
|---|---|---|---|
| `advanced_raincloud` | 图10.7 云雨进阶: multi-band layered density clouds (quantile-shaded) + mini boxplot + mean diamond + rain. | `x`, `y` | 图10.7 云雨图进阶 |
| `anova_group_plot` | 图10.11 方差分析分组图: multi-group mean±SE errorbar points + Tukey letters + 2-tier nested bottom group brackets. | `x`, `y` | 图10.11 多组别方差分析图 |
| `between_corr_heatmap` | 图10.27 组间相关性热图 (non-symmetric m×n): colored blocks + centered stars + threshold caption & group strips. | `group` | 图10.27 组间相关性热图 |
| `chord_plot` | 图10.12 弦图 (circlize chordDiagram): basic, custom_text (styled labels), custom (MetBrewer/NPG + outer track + legend). | `group`, `variant` | 图10.12 基础和弦图、图10.13 和弦图自定义文本、图10.14 个性化和弦图 |
| `circos_plot` | 图10.15-10.17 Circos 圈图 (circlize): fusion (rings+links), heatmap (multi-track circular heatmap), links (chord links). | `mode` | 图10.15 融合基因的Circos图、图10.16 Circos基因热图、图10.17 基因互作Circos图 |
| `combo_sankey` | 图10.24 桑基图与条形图组合: Sankey + side-aligned summary bar charts on left (stage 0) & right (last stage). | `source`, `target`, `value` | 图10.24 组合桑基图 |
| `composite_tree_dot_bar` | 图10.30 组合树图-气泡矩阵-堆积条形图: dendrogram + italic row names / aligned bubble matrix (color=group,size=val) / aligned stacked bars. | `x` | 图10.30 综合类热图 |
| `custom_area_strips` | 图10.10 个性化面积图: narrow multi-row facet area bands (free_y), thin line, vertical dashed separators, RIGHT strip labels. | `x`, `y`, `group`, `ncol` | 图10.10 个性化面积图 |
| `custom_dumbbell` | 图10.3 个性化哑铃图: alternating group background bands, Δ change labels, colored/arrow connectors. | `x`, `group`, `value` | 图10.3 个性化哑铃图 |
| `custom_errorbar` | 图10.1 个性化误差点图 (Dunnett vs control + jitter + 轴外 +AA/-AA 分组注释) & 图10.2 分组型误差点图. | `x`, `y`, `group`, `variant` | 图10.1 个性化误差点图、图10.2 分组型误差点图 |
| `diagonal_heat_tri` | 图10.28 对角分割双热图 (ggDoubleHeat): per cell split by diagonal into p (lower-left) & r (upper-right) triangles + r in center. | （仅 data/palette/title 等） | 图10.28 对角线热图 |
| `discrete_heatmap` | 图10.25 离散型热图 (p331 original code layout): binned categorical tiles + black grid + group separators + | `thresholds` | 图10.25 离散型热图 |
| `mantel_plot` | 图10.26 Mantel检验复合热图 (linkET exact layout & legend semantics). | `env_cols`, `comm_groups`, `n_perm` | 图10.26 Mantel检验复合热图 |
| `multi_group_corr_plot` | 图10.29 多组相关性方块图: white black-bordered cells + colored squares (size∝/R/, color∝R) + | （仅 data/palette/title 等） | 图10.29 多分组相关性热图 |
| `nested_circles_plot` | 图10.23 嵌套圆形图 (packcircles nested): parent circles enclosing non-overlapping inner child circles. | `level_cols`, `value` | 图10.23 嵌套圆形图 |
| `network_clustered` | 图10.22 聚类网络图 (ggraph convex hull clusters): communities + smooth padded convex hulls. | （仅 data/palette/title 等） | 图10.22 聚类网络图 |
| `network_corr` | 图10.19 相关性网络图: edges colored by r sign (red positive, blue negative), width∝/r/, nodes colored by module. | `threshold` | 图10.19 多基因相关性网络图 |
| `network_ego` | 图10.18 自我中心网络 (Ego network): central hub gene + radial partners, color=r sign, width=/r/. | `center` | 图10.18 单基因相关性网络图 |
| `network_module` | 图10.21 模块网络图: big module nodes sized by gene count + inter-module link width∝strength + right member lists. | （仅 data/palette/title 等） | 图10.21 模块互作网络图 |
| `network_nodelink` | 图10.20 节点链接网络图 (ggraph): edge_style in {'line', 'arc', 'diagonal'} corresponding to geom_edge_link/arc/diagonal. | `edge_style` | 图10.20 节点链接图 |
| `paired_boxplot` | 图10.6 配对箱线图: boxplot + per-subject connecting lines + paired Wilcoxon / t-test brackets. | `x`, `y`, `subject` | 图10.6 配对箱线图 |
| `polar_heatmap` | 图10.31 个性化极坐标热图 (PDF p344 semi-circular multi-ring heatmap): | `start_ang`, `end_ang` | 图10.31 个性化极坐标热图 |
| `scatter_pie_plot` | 图10.9 散点饼图: pie charts anchored at (x, y) rendered as TRUE circles in screen space (no ellipse distortion!). | `x`, `y`, `cat_col`, `value_col`, `radius` | 图10.9 散点饼图 |
| `swimmer_plot` | 图10.8 游泳图 (Swimmer plot): treatment bars per patient + response/progression/censoring events + reference lines. | （仅 data/palette/title 等） | 图10.8 游泳图 |

## 桑基、层级、词云、生信示意与表格雷达 (Ch3, 6, 9)（20 个）

| recipe_id | 功能说明 | 参数列表（不含 **params） | 对应书中图例 |
|---|---|---|---|
| `aes_taxonomy_diagram` | 图4.5 美学映射分类: structured tree diagram of ggplot2 aes() aesthetics. | （仅 data/palette/title 等） | 图4.5 美学映射分类 |
| `anova_panel` | 图7.4 单因素方差分析: side-by-side (a) TukeyHSD and (b) Duncan multiple range test panels. | `x`, `y` | 图7.4 单因素方差分析 |
| `flowchart_plot` | 图9.39 / 9.73 流程图 (ggflowchart / CONSORT): layered flowchart with outer-lane exclusion branches. | `source`, `target`, `label` | 图9.73 流程图 |
| `gene_structure` | 图9.38 基因结构图 (gggenes geom_gene_arrow): directional gene arrows per genomic molecule/locus. | `molecule`, `gene` | 图9.71 基因结构图 |
| `gray_canvas_plot` | 图4.1 灰色画布: ggplot2 default blank grey panel with white major & minor grids. | （仅 data/palette/title 等） | 图4.1 灰色画布 |
| `mosaic_plot` | 图9.34 马赛克图 (ggmosaic / vcd style): widths ∝ marginal count, heights ∝ conditional proportions. | `x`, `group` | 图9.65 马赛克图 |
| `plasmid_map` | 图9.72 质粒图谱 (plasmapR): circular plasmid map with directional CDS wedges, bp scale & center label. | （仅 data/palette/title 等） | 图9.72 质粒图谱 |
| `radar_batch` | 图9.79 批量绘制雷达图 (ggradar): grid of normalized 0-1 radar plots, one per sample/group. | `group`, `feature_cols` | 图9.79 批量绘制雷达图 |
| `radar_plot` | 图9.78 雷达图: multi-group radar with polygon gridlines. | `group`, `feature_cols` | 图9.78 雷达图 |
| `sankey_plot` | Chapter 9.60-9.62 Sankey diagrams. | `source`, `target`, `value`, `group`, `gradient`, `max_stages` | 图9.60 基础桑基图、图9.61 渐变色桑基图、图9.62 多层级桑基图 |
| `star_shape_gallery` | 图6.3 ggstar包内的形状: star polygon gallery (3-8 pointed stars, inner-radius ratios & outlines). | （仅 data/palette/title 等） | 图6.3 ggstar包内的形状 |
| `sunburst_plot` | 图9.35 旭日图: multi-level sunburst via exact concentric Wedge rings. | `level_cols`, `value` | 图9.66 旭日图 |
| `table_plot` | 图9.75 基础表格图, 图9.76 复杂表格图, 图9.77 扩展表格图 (gt + gtExtras: highlights, mini bars, color rows). | `variant`, `subtitle`, `footnote` | 图9.75 基础表格图、图9.76 复杂表格图、图9.77 扩展表格图 |
| `tidyverse_diagram` | 图3.1 tidyverse包集合: honeycomb hexagons with package names & mini white glyph icons. | （仅 data/palette/title 等） | 图3.1 tidyverse包集合 |
| `treemap_plot` | 图9.32 矩形树状图: squarified treemap with optional parent-group boxes and labels. | `label`, `value`, `group` | 图9.63 矩形树状图 |
| `voronoi_plot` | 图9.33 Voronoi图: Voronoi tessellation around group mean (x,y) centroids with raw points overlaid. | `x`, `y`, `group` | 图9.64 Voronoi图 |
| `waffle_plot` | 图9.67 基础华夫图 & 图9.68 砖块风格华夫图 (ggbrick staggered rows). | `category`, `value`, `brick` | 图9.67 基础华夫图、图9.68 砖块风格华夫图 |
| `whittaker_plot` | 图9.40 / 9.74 Whittaker 生物群系图 (plotbiomes): exact Ricklefs biome polygons + optional sample points. | `x`, `y`, `group` | 图9.74 Whittaker生物群系图 |
| `wide_to_long_diagram` | 图3.2 宽表转长表 (pivot_longer) schematic with color-coded columns & arrows. | （仅 data/palette/title 等） | 图3.2 宽表转长表 |
| `wordcloud_plot` | 图9.69 基础词云图 & 图9.70 特殊形状词云图 (heart/star/circle mask). | `word`, `freq`, `mask_shape` | 图9.69 基础词云图、图9.70 特殊形状词云图 |

## 统计检验、降维生存与集合图 (Ch7, 9)（16 个）

| recipe_id | 功能说明 | 参数列表（不含 **params） | 对应书中图例 |
|---|---|---|---|
| `anova_plot` | One-way ANOVA post-hoc: Tukey HSD (scipy.stats.tukey_hsd) or Duncan multiple range test. | `x`, `y`, `ax`, `variant` | 通用扩展图（数据推荐引擎使用） |
| `bivariate_quadrant` | 图9.13 双变量火山图: condition A logFC vs condition B logFC with threshold lines & diagonal. | `x`, `y`, `group`, `label` | 图9.13 双变量火山图 |
| `forest_plot` | Forest plot for Cox regression / meta-analysis (HR + 95% CI on log x scale, right text columns). | `label`, `hr`, `lower`, `upper`, `pvalue` | 图7.9 森林图 |
| `manhattan_plot` | GWAS Manhattan plot: cumulative genomic positions, alternating chromosome colors, Bonferroni line. | `chr_col`, `pos_col`, `p_col`, `label` | 图10.5 曼哈顿图 |
| `multi_volcano` | 图10.4 多组别火山图: volcano colored by functional/pathway category group with shaded zones. | `x`, `y`, `label`, `group` | 图10.4 多组别火山图 |
| `nmds_plot` | Non-metric multidimensional scaling on Bray-Curtis distance (pure numpy SMACOF + PAVA). | `group`, `feature_cols` | 图7.7 NMDS分析 |
| `pca_plot` | PCA via SVD on standardized numeric features; PC1 vs PC2 with explained variance %. | `group`, `feature_cols` | 图7.5 PCA分析 |
| `pcoa_plot` | PCoA (classical metric MDS) on Bray-Curtis distance of non-negative features. | `group`, `feature_cols` | 图7.6 PCoA分析 |
| `survival_km` | Kaplan-Meier survival curves with 95% CI ribbons, censor marks, log-rank P and number-at-risk table. | `time_col`, `event_col`, `group` | 图7.8 Kaplan-Meier曲线 |
| `ttest_plot` | Independent-samples t-test: two-group or multi-group with pairwise significance brackets. | `x`, `y`, `ax`, `variant` | 图7.1 独立样本t检验、图7.2 多组独立样本t检验 |
| `upset_plot` | 图9.39 维恩点图 (UpSet plot): intersection bars + membership dot matrix + set-size bars. | `max_intersections` | 图9.39 维恩点图 |
| `venn_hub` | 图9.37 Hub gene Venn: print representative member gene names in each region with vertical de-overlap. | `sets`, `set_names` | 图9.37 维恩图展示hub基因 |
| `venn_plot` | Basic 2- or 3-set Venn diagram with intersection counts. | `sets`, `set_names` | 图9.36 基础维恩图 |
| `venn_proportional` | 图9.38 Area-proportional Venn (eulerr style): exact 2-set circle-area solver via brentq. | `sets`, `set_names` | 图9.38 实际比例维恩图 |
| `volcano_plot` | Differential expression volcano plot (log2FC vs -log10(pvalue or padj)). | `x`, `y`, `label`, `group` | 图9.12 火山图 |
| `wilcoxon_plot` | Wilcoxon rank-sum (unpaired Mann-Whitney) or Wilcoxon signed-rank (paired=True). | `x`, `y`, `ax` | 图7.3 秩和检验 |

## 热图与相关性热图系列 (Ch9)（12 个）

| recipe_id | 功能说明 | 参数列表（不含 **params） | 对应书中图例 |
|---|---|---|---|
| `bubble_heatmap` | Bubble/dot heatmap: bubble area mapped to magnitude/value (and color mapped to value). | `row`, `col`, `value`, `size_col` | 图9.46 气泡热图 |
| `corr_circle_heatmap` | 图9.50 组内相关性热图: corrplot(method='circle', order='hclust') style. | `row`, `col` | 图9.50 组内相关性热图 |
| `corr_pie_heatmap` | 图9.52 饼状热图: corrplot(method='pie') — sector angle proportional to /r/. | `row`, `col` | 图9.52 饼状热图 |
| `corr_pval_heatmap` | 图9.51 组内相关性热图添加P值: tiles colored by r + real p-value significance stars. | `row`, `col` | 图9.51 组内相关性热图添加P值 |
| `heatmap_3d` | 图9.47 3D热图 (ComplexHeatmap::Heatmap3D style oblique 3D extruded tiles in 2D vector patches). | `row`, `col`, `value` | 图9.47 3D热图 |
| `heatmap_annotated` | Heatmap + one top column-annotation track + one left row-annotation track. | `row`, `col`, `value`, `col_groups`, `row_groups`, `z_score`, `show_values` | 图9.41 注释热图 |
| `heatmap_basic` | — | `row`, `col`, `value`, `z_score`, `show_values`, `vmin`, `vmax` | 图9.40 基础热图 |
| `heatmap_cluster` | Hierarchical clustered heatmap with dendrograms and top/left annotation color bars. | `row`, `col`, `value`, `z_score`, `variant`, `cut_row`, `cut_col`, `cluster_rows`, `cluster_cols` | 图9.43 聚类热图、图9.44 pheatmap版热图 |
| `heatmap_multi_annot` | Heatmap + 2 top column-annotation tracks + 2 left row-annotation tracks. | `row`, `col`, `value`, `z_score` | 图9.42 多层注释热图 |
| `heatmap_tidy` | tidyheatmaps-style clean tidy heatmap with row/col group colors and clean scaled legend. | `row`, `col`, `value` | 图9.45 tidyheatmaps版热图 |
| `ring_heatmap` | 图9.48 环状热图: concentric rings × angular sectors with crisp white gaps, outer group ring & colorbar. | `row`, `col`, `value`, `z_score` | 图9.48 环状热图 |
| `ring_heatmap_advanced` | 图9.49 进阶版环状热图: inner discrete category ring + outer group color ring + outer sector bars + radial labels. | （仅 data/palette/title 等） | 图9.49 进阶版环状热图 |
