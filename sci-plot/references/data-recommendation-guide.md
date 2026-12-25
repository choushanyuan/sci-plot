# 数据画像与自动推荐绘图指南（用户要求 2 详解）

## 目录

- 1. 支持的数据输入与输出产物
- 2. 标准工作流：推荐 + 实画出图
- 3. 自动识别的数据结构模式
- 4. 内置的统计合理性与禁忌规避规则
- 5. 常用列参数签名与手动指定方式
- 6. 用户交互进阶：部分指定与定制修改

## 1. 支持的数据输入与输出产物

**输入形式**：CSV（含中文逗号/制表符分隔自动识别）、TSV、TXT、Excel `.xlsx` / `.xls`（支持 `sheet` 参数指定表名或序号）、JSON、Parquet（若已装 pyarrow）、Python `pandas.DataFrame`、`dict`（列名 → 列表的字典）。

**输出产物**（保存在 `out_dir` 下）：
1. 每个推荐图型的 `<前缀>_<序号>_<recipe_id>.pdf` 与 `.png`（PDF 为 `pdf.fonttype=42` 矢量可编辑文字，PNG 默认 300 dpi，可另选 `svg`、`tif`）；
2. `recommendation_report.md`：中文可读报告，含数据画像、数据结构识别结论、每张图的**推荐理由、列映射、配色方案（含具体 hex 值）、配色理由、CNS 文献 citation 与公众号链接、对应书图参考、统计学注意事项、备选色板**，并嵌入 PNG 预览；文末附“该数据其它可选图型清单”；
3. `recommendation_report.json`：机器可读完整结果（`profile` 画像统计、`rendered_plots` 已实画图详情与文件路径、`all_suggested_types` 全部候选图型、`other_options` 未实画但适用的候选及 `recipe_kwargs`）。

## 2. 标准工作流：推荐 + 实画出图

### Python（推荐 Agent 优先使用）

```python
import sys
sys.path.insert(0, r'<skill_dir>/scripts')
from sci_plot import profile_data, suggest_plots, suggest_and_plot

# 方式 A：一步到位——画像 + 推荐 + 配色 + 实画出图 + 写报告（最常用）
rep = suggest_and_plot('my_experiment.xlsx', out_dir='./plot_suggestions',
                       top_k=6,                  # 最多实画多少张（宁缺毋滥，统计不适用会少于此数）
                       palette=None,             # 若用户指定色板如 'NPG' / 'CNS01' 则全局套用
                       colorblind_safe=False,    # True 时优先选 Okabe-Ito / Paul Tol 色盲安全色板
                       prefer='分布比较与相关性',  # 可选：用户偏好的图型方向提示（中文或英文关键词均可）
                       formats=('pdf', 'png'), dpi=300)
print(rep['rendered_plots'][0]['files'])   # {'pdf': ..., 'png': ...}

# 方式 B：只看推荐清单不实画（用户说“先别画，告诉我能画哪些图”时使用）
sugs = suggest_plots('my_data.csv', top_k=12)
for s in sugs:
    print(s['rank'], s['recipe_id'], s['title_zh'], s['reason'], s['column_mapping'], s['palette_colors'])
```

### CLI

```bash
python scripts/sci_plot_cli.py suggest --data my_data.xlsx --sheet 0 --out ./sug_out --top-k 6
python scripts/sci_plot_cli.py suggest --data my_data.csv --prefer '生存分析' --colorblind-safe
```

## 3. 自动识别的数据结构模式

引擎先对每个字段做画像（数据类型、缺失率、唯一值个数、极值、偏度、中英文列名语义识别），再识别以下高优先级结构并给出专门图型推荐：

| 识别模式 | 触发特征（支持中英文列名识别） | 优先推荐图型 |
|---|---|---|
| 差异分析火山表 | 倍数变化列（`log2FC`/`log2FoldChange`/`logFC`/`倍数变化`）+ P 值/FDR 列（`padj`/`pvalue`/`FDR`/`P值`） | `volcano_plot`、多类别火山图 `multi_volcano`、Top 上下调正负条形图 `diverging_bar`、各功能类别上下调基因计数对比 `bar_grouped` |
| GWAS 关联表 | 染色体列 `chr` + 位置列 `pos`/`bp` + P 值列 | `manhattan_plot`（自动按染色体累积位置展开、Bonferroni 阈值线） |
| 森林 / Cox / Meta 表 | 效应列（`hr`/`OR`/`HR`/`风险比`）+ 置信区间上下限列（`lower`/`CI下限`/`lower95` / `upper`/`CI上限`） | `forest_plot`（log 轴参考线）、显著高亮森林图变体、`log(HR)` 效应方向棒棒糖图、`-log10(P)` 条形图 |
| 生存随访表 | 时间列（`time`/`OS月数`/`随访`/`生存时间`）+ 0/1 结局事件列（`status`/`死亡状态`/`event`/`结局`）+ 分组列 | `survival_km`（带 log-rank P 与风险人数表）、各组结局事件/删失构成比堆积图、各组观察随访时长描述性分布、全队列整体 KM 曲线 |
| 配对 / 重复测量表 | 个体 ID 列在两个组水平下重复出现（同一受试者前后两次测量） | `paired_boxplot`（受试者配对连线 + 配对 Wilcoxon 检验） |
| 集合成员归属表 | ≥ 2 个 0/1 指示列（`Set_Up` 等），或 `(成员, 集合名)` 两列长表 | 集合数 ≤ 3 时 `venn_plot` / `venn_hub`；≥ 4 时 `upset_plot` + 集合规模条形图 + 两两交集矩阵热图 + 元素归属广度分布图 |
| 流向 / 桑基边表 | 源列 `source`/`from` + 目标列 `target`/`to` + 非负权重列 `value`，且节点数 ≤ 30 | `sankey_plot`（普通与渐变流带两种变体）、`chord_plot` 弦图、`network_*` |
| 网络连接边表 | 源节点列 + 目标节点列（高基数节点或无流量权重，如 PPI/调控网络） | `network_nodelink` 节点链接网络图、`network_corr` 加权网络图 |
| 层级嵌套字段 | `L1, L2, L3` 或 ≥ 3 个基数递增的分类列 | `treemap_plot` 矩形树状图、`sunburst_plot` 多层旭日图 |
| 三组分构成表 | 3 个非负数值列且每行之和近似恒定（比例/百分比数据） | `ternary_plot` 三元相图 |
| 排名时间序列 | `rank`/`排名` 列 + 时间/轮次列 + 对象名称列 | `bump_plot` 排名凹凸图 |
| 临床随访游泳图 | 患者编号列 + 治疗持续时长列 `duration` | `swimmer_plot` 游泳图 |
| 配对长表分类字段 | 两个 2–12 水平的离散分类列 | `alluvial_plot` 冲积图、`mosaic_plot` 马赛克图、`bar_grouped` / `bar_percent` |
| 组间分布比较 | 分组列（2 组 / 3–12 组）+ 连续数值列 | 2 组：`ttest_plot`（Welch t + 显著性括号）、`box_signif`；≥ 3 组：`anova_plot`（ANOVA + Tukey HSD 字母标记）；通用：`violin_basic`、`raincloud_plot`、`box_grouped` |
| 连续 XY 关系 | ≥ 2 个连续数值测量列 | `scatter_fit`（线性拟合或 LOESS + 置信带）、`scatter_base`、`marginal_plot` 边际分布图、`bubble_plot`（第 3 个数值映射气泡大小）、`scatter_repel` 防重叠标签散点 |
| 多测量宽表（表达矩阵等） | ≥ 3 个均值尺度相近的数值测量列 | 自动 `melt` 宽转长绘制分组箱线图 `box_basic`、小提琴图 `violin_basic`；列间样本相关性热图 `corr_pval_heatmap`、PCA 降维图 `pca_plot`、双向聚类热图 `heatmap_cluster` |
| 单变量分布 | 任意非二值连续数值列 | `histogram_plot`（分组直方图）、`density_plot`（分组核密度曲线） |

## 4. 内置的统计合理性与禁忌规避规则

推荐引擎内置了审稿人级别的底线规则（在 `profiler.py` 中实现）：

- **生存分析禁忌**：识别出生存表后，**绝不会**把“死亡状态/结局事件”当成普通分组变量去对生存时间做 t 检验或方差分析（因生存时间与删失机制混杂）；提供的随访时长分布图会明确标注“仅为观察时间描述性展示，预后推断以 KM log-rank 检验为准”。
- **派生列防误用**：森林表的置信区间上下限、HR，火山表的 P 值列等不会被塞进普通 PCA、相关热图或 OLS 散点回归去“凑图”。
- **维度与标签爆炸保护**：画 `diverging_bar` 时自动只选取上下调各 Top 15（共 30 个）代表条目，避免上千个基因标签挤成一团；长度过大的相关/聚类热图自动截取前 14–20 个数值列或高方差前 30 行。
- **P=0 极值保护**：所有 `-log10(P)` 转换均用最小非零 P 值的一半替代精确 0（防止 `-log10(1e-300)=300` 拉爆坐标轴）；原始 P 值列若落在 `[0, 1]` 区间会自动转成 `-log10`。
- **映射自洽检查**：拒绝 `x == y`（自己对自己画检验箱线）的退化映射；`x/y` 参数自动通过 `plotter.adapt_kwargs_for_func` 适配到目标函数的真实形参名（如 `category`/`value` 或 `cat_cols`）。
- **候选回退与宁缺毋滥**：`suggest_and_plot` 按推荐分数从高到低尝试实画，若某候选在用户具体数据值上触发异常，会自动尝试下一个候选并在 JSON 的 `fallback_skipped` 中记录原因；若统计上真正合适的图型不足 `top_k` 个，如实输出实际画出的数量，绝不硬画不恰当的图。

## 5. 常用列参数签名与手动指定方式

当用户明确指定“用 A 列做横轴、B 列做纵轴、C 列分组画某某图”时，**直接用 `plot_recipe` 按指定列映射绘图**，不要用自动推荐覆盖用户意图：

```python
from sci_plot import plot_recipe
plot_recipe('violin_basic', data='my.csv', x='Treatment', y='Expression', out='./violin_plot')
```

| 目标函数 / 图型类别 | 关键列参数名 | 示例 |
|---|---|---|
| 箱线 / 小提琴 / 条形 / 云雨 / 散点拟合 / 折线 | `x`（分类/横轴列名），`y`（数值列名），`group`（第二分组列名） | `plot_recipe('bar_grouped', data=df, x='Group', group='Time', y='Value')` |
| `density_plot` | 单组传 `x=数值列`；分组密度传 `group=分组列, y=数值列`（注意分组模式读 `y`） | `plot_recipe('density_plot', data=df, y='Score', group='Batch')` |
| `histogram_plot` | `x=数值列`，可选 `group=分组列` | `plot_recipe('histogram_plot', data=df, x='Age', group='Sex')` |
| `volcano_plot` | `x=log2FC列名`，`y=p值列名`（在 [0,1] 内自动 -log10），`label=基因名列名` | `plot_recipe('volcano_plot', data=df, x='logFC', y='FDR', label='symbol')` |
| `multi_volcano` | `x=log2FC列名`，`group=功能类别列名`（P 列自动识别 padj/pvalue 等） | `plot_recipe('multi_volcano', data=df, x='logFC', group='Pathway')` |
| `forest_plot` | `label=变量名列`，`hr=效应列`，`lower=下限列`，`upper=上限列`，`pvalue=P列` | `plot_recipe('forest_plot', data=df, label='Var', hr='HR', lower='L95', upper='U95')` |
| `manhattan_plot` | `chr_col=染色体列`，`pos_col=位置列`，`p_col=P值列`，可选 `label=SNP列` | `plot_recipe('manhattan_plot', data=df, chr_col='CHR', pos_col='BP', p_col='P')` |
| `survival_km` | `time_col=时间列`，`event_col=事件列`，`group=分组列` | `plot_recipe('survival_km', data=df, time_col='time', event_col='status', group='arm')` |
| `pca_plot` / `pcoa_plot` / `nmds_plot` | `group=分组列`，`feature_cols=[数值特征列1, ...]`（行=样本，列=特征） | `plot_recipe('pca_plot', data=df, group='Group', feature_cols=cols)` |
| `pie_basic` / `pie_donut` / `waffle_plot` | `category=分类列`，`value=数值列` | `plot_recipe('pie_donut', data=df, category='Type', value='Count')` |
| `bubble_plot` | `x`, `y`, `size`（气泡大小列名），可选 `group` | `plot_recipe('bubble_plot', data=df, x='a', y='b', size='c')` |
| `area_plot` | `x`, `y`, `group`，加 `mode`（`'timeseries'`/`'stacked'`/`'percent'`/`'facet'`/`'line_area'`） | `plot_recipe('area_plot', data=df, x='t', y='v', group='g', mode='percent')` |
| `venn_plot` / `upset_plot` | 直接传含 2+ 个 0/1 列的 `data=df`（或两列 `(item, set)` 长表），无需额外参数 | `plot_recipe('upset_plot', data=df_sets)` |
| `alluvial_plot` | `cat_cols=[分类列1, 分类列2, ...]`（或 `n_axes=3` 用内置示例） | `plot_recipe('alluvial_plot', data=df, cat_cols=['S1','S2','S3'])` |

## 6. 用户交互进阶：部分指定与定制修改

- **只给部分信息**：用户说“比较这两组的表达量”但没指列名时，先运行 `suggest_plots` 取排名最高且含 `x/y` 的推荐结果作为默认列映射，用一句话告诉用户“我默认选用 X 列和 Y 列来比较”，同时直接画出图供用户确认；若列不对，按用户指正的列名重新绘制。
- **调色板指定**：`suggest_and_plot(..., palette='NPG')` 或 `plot_recipe(..., palette='cns_03')` 可全局指定色板；也可在 Python 中传 `palette=['#E64B35', '#3C5488', ...]` 自定义 hex 列表。
- **修改图内文字与样式**：通过 `title=` 传入自定义标题（默认配方会带简洁英文/功能标题，`title=''` 设为空标题）；其它图型特有参数（如火山图 `fc_cut`、`p_cut`、`top_labels`；热图 `z_score` 等）作为关键字参数直接传给 `plot_recipe(..., **kwargs)`。