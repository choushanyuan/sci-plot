# R / ggplot2 桥接与原书代码参考说明

## 1. 为什么默认用 Python 主引擎

原书以 R `ggplot2` 语法讲解学术图表。为了在不同用户机器（尤其是仅安装 Python、未安装 R 的 Windows 笔记本）上都能**开箱即用、稳定画出全部 208 幅图**，本 Skill 采用：
- **Python/matplotlib 主引擎（默认路径）**：170 个独立编写的 Python 绘图函数完整覆盖 208 个编号图，所有图均已实跑验证生成矢量 PDF（文字 `fonttype=42` 可编辑，非路径轮廓）与 300 dpi PNG，并支持任意用户数据列名映射与统计检验计算。
- **可选 R/ggplot2 桥接（进阶扩展路径）**：当用户需要“原生 ggplot2 代码/脚本”去 RStudio 里复现或继续修改时，用本桥接导出整洁绘图数据 CSV 与语法干净的 ggplot2 脚本；若本机装有 `Rscript` 可一键直接生成原生 ggplot2 PDF。

## 2. R 桥接如何工作（CSV + 干净 ggplot2 模板）

R 桥接不会直接执行未经清洗的 OCR 代码（PDF 提取的文字代码常存在全角括号、`l` 与 `1`、`l0` 与 `10` 混淆等识别错误），而是采用**“Python 解析列映射 → 导出标准列名 CSV → 注入干净 ggplot2 模板”**的三步机制：

1. 读取目标图（支持书图图号如 `'9.12'` 或配方函数名如 `'box_basic'`）的参数与预设 `preset_kwargs`；
2. 将用户传入的数据（`data=`）或内置演示数据按列映射抽取出来，**把关键列统一命名为模板期望的标准英文列名**（如 `x, y, group, label, hr, lower, upper` 等），以带 BOM 的 `UTF-8-SIG` 编码写入 `plot_data.csv`（避免 R 在 Windows 上读取中文列名乱码），并在注释中记录原始列名映射；
3. 生成自包含的 `r` 脚本（如 `volcano_plot.R`），使用 `ggplot2` 标准语法（兼容 `ggplot2 >= 3.3`，统一用 `size=` 而非 `linewidth=`），颜色直接内嵌为 hex 向量 `pal <- c(...)`（**无需额外安装 ggsci/RColorBrewer 等配色包即可配色**），自动定位同目录 CSV，运行后通过 `ggsave(..., plot = last_plot())` 保存 `<recipe_id>_ggplot2.pdf`。

### 使用方式

```python
import sys; sys.path.insert(0, r'<skill_dir>/scripts')
from sci_plot import r_bridge

# 导出脚本与数据（不自动运行）
bundle = r_bridge.export_ggplot2_bundle('图7.9', out_dir='./r_out_forest', data='my_cox_table.csv')
print(bundle['r_script_path'], bundle['csv_path'])

# 导出并在本机有 Rscript 时自动运行（无 R 时自动优雅跳过）
res = r_bridge.export_and_optionally_run('box_basic', data='my.csv', out_dir='./r_box', run_r=True,
                                          kwargs={'x': 'Group', 'y': 'Value'})
print(res['r_execution'])
```

CLI 对应命令：

```bash
python scripts/sci_plot_cli.py r-export --target box_basic --data my.csv --x Group --y Value --out ./r_out
python scripts/sci_plot_cli.py r-export --target 9.12 --out ./r_book912 --run-r
```

生成的 `.R` 文件在 **RStudio** 中打开后点击 `Source`（或 `Ctrl+Shift+S`）即可直接运行（脚本会自动查找同目录的 `plot_data.csv`）。

## 3. 支持与测试过的 ggplot2 原生模板清单

以下图型具有专属编写的 ggplot2 模板（已在真实 Rscript 环境中实测可生成 PDF）：

| 类别 | 专属模板 recipe_id 列表 |
|---|---|
| 箱线与分布检验 | `box_basic`, `box_signif`, `ttest_plot`（需 `ggpubr`，未装时自动跳过该层提示安装）, `anova_plot`, `violin_basic`, `raincloud_plot` |
| 散点与关系 | `scatter_base`, `scatter_fit`, `line_base` |
| 条形与构成 | `bar_basic`, `bar_grouped`, `diverging_bar`, `lollipop_plot`, `pie_basic`, `pie_donut` |
| 分布曲线 | `histogram_plot`, `density_plot` |
| 组学与临床专项 | `volcano_plot`, `manhattan_plot`, `forest_plot` |
| 矩阵与多变量 | `heatmap_basic`, `pca_plot`（base R `prcomp`）, `corr_pval_heatmap`（需 `reshape2`，脚本自动安装） |

对于不在上表中的其余 140 多个复杂组合图（如弦图、桑基、曼哈顿进阶、网络图等），`export_ggplot2_bundle` 会**自动回退到通用 ggplot2 模板**，并在 R 脚本顶部注释中附上该图在原书中使用的 **R packages** 和 **geoms** 名称，方便用户参考原书对应章节定制；复杂图建议优先使用本 Skill 的 Python 主引擎直接出图（已覆盖全部 208 图）。

## 4. 无 R 环境的行为（优雅降级）

`r_bridge.r_available()` 通过 `shutil.which('Rscript')` 检测。若返回 `False`（例如用户的 Windows 本机未装 R）：
- 所有 Python 绘图、数据推荐、配色功能**完全不受影响**；
- `export_and_optionally_run` 正常导出 `.R` 和 `.csv` 文件，`r_execution['executed']` 为 `False`，`message` 字段给出友好中文说明，告知用户可去 RStudio 运行脚本，或使用已生成好的 Python 版 PDF/PNG；
- **绝不报错中断整个任务，也绝不主动在系统里安装 R**。

## 5. 原书 R 包与 geom 参考及版权说明

本 Skill 的 `assets/data/book_figures.json` 与 `references/book-figures-index.md` 中记录了每一幅书图对应的 `packages`（如 `tidyverse`、`ggrepel`、`ggpubr`、`ComplexHeatmap` 等）和 `geoms`（如 `geom_point`、`geom_hline`、`stat_compare_means` 等）事实性索引信息，页码对应精确到原书印刷页和 PDF 页。

**版权边界**：本仓库是独立编写的软件工具（Python 绘图引擎 + 色板元数据 + 数据推荐逻辑），**不包含也不分发原书 PDF、原书插图截图或整段原书代码文本**，也不分发公众号文章 HTML 或原始配图图片。CNS 色卡的颜色数值搭配（hex 色码本身不受著作权保护）提取自公开的配色科普解析文章，并完整标注了文献出处与原文链接，方便学术溯源。