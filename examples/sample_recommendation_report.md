# sci-plot 数据画像、图型推荐与配色报告

- **数据规模**：200 行 × 5 列
- **数值列（3）**：炎症因子IL6, 活性氧ROS, 细胞活力OD值
- **分类/分组候选列（2）**：处理组别 (4 水平), 取材批次 (2 水平)

## 一、自动识别的数据结构特征

- 常规通用表格结构（数值变量 + 分类变量/标识列），已按变量类型组合推荐适用图型。

## 二、实画出图结果（共成功绘制 6 幅）

> 所有 PDF 均采用 `pdf.fonttype=42` 导出，文字为 Adobe Illustrator 可编辑文本对象（非轮廓路径）；PNG 为 300 dpi 高清位图。

### 推荐 1：线性拟合散点图（OLS 回归线 + 方程 R²）（`scatter_fit`）

- **推荐理由**：包含两个连续数值变量 '炎症因子IL6' 和 '活性氧ROS'，适合绘制散点图并叠加最小二乘拟合线、95% 置信带与回归方程/R²，探索变量间的线性相关趋势。
- **列映射**：`x` → `炎症因子IL6`；`y` → `活性氧ROS`；`group` → `处理组别`
- **配色方案**：**cns_17**（categorical） → `#D5221E #E5A215 #40966F #3A7CC3`
  - 配色理由：4 个分组：推荐顶刊文献同款色卡 CNS_17（配色指南 17｜B细胞发育 / 肠道免疫｜领域：B细胞发育 / 肠道免疫，最小色盲模拟色差 ΔE=27.87，白底对比度合格）。
  - 文献出处：[1] Shen J, Liang W, Zhao R, et al. Cross-tissue multi-omics analyses reveal the gut microbiota&#39;s absence impacts organ morphology, immune homeostasis, bile acid and lipid metabolism[J]. iMeta, 2025, 4(1): e272.（[公众号配色解析](https://mp.weixin.qq.com/s/hjMbUyMWkKkpodDuV21Caw)）
  - 备选色板：`ggsci_lancet` (#00468B, #ED0000, #42B540, #FDAF91)；`colorblind` (#0072B2, #F0E442, #009E73, #D55E00)
- **书中对应图参考**：图6.11 散点图添加拟合线
- **注意与前提**：若关系非线性，可将 method 设为 'loess' 查看局部加权平滑曲线。
- **输出文件**：PDF: `rec_01_scatter_fit.pdf`，PNG: `rec_01_scatter_fit.png`

![线性拟合散点图（OLS 回归线 + 方程 R²）](rec_01_scatter_fit.png)

### 推荐 2：基础分组散点图（`scatter_base`）

- **推荐理由**：两个连续变量 '炎症因子IL6' 与 '活性氧ROS' 的基础散点关系（按 '处理组别' 着色区分组），不预设线性关系假设，最直观地呈现数据点分布、离群点与潜在非线性模式。
- **列映射**：`x` → `炎症因子IL6`；`y` → `活性氧ROS`；`group` → `处理组别`
- **配色方案**：**ggsci_lancet**（categorical） → `#00468B #ED0000 #42B540 #FDAF91`
  - 配色理由：4 个分组：医学顶刊蓝/红/金/青搭配，辨识度强且优雅（色盲模拟最小 ΔE=18.4）。
  - 备选色板：`colorblind` (#0072B2, #F0E442, #009E73, #D55E00)；`ggsci_nejm` (#BC3C29, #0072B5, #20854E, #FFDC91)
- **书中对应图参考**：图6.1 基础散点图
- **输出文件**：PDF: `rec_02_scatter_base.pdf`，PNG: `rec_02_scatter_base.png`

![基础分组散点图](rec_02_scatter_base.png)

### 推荐 3：单因素方差分析箱线图（Tukey HSD 字母标记）（`anova_plot`）

- **推荐理由**：分类变量 '处理组别' 有 4 个水平，数值变量 '炎症因子IL6' 适合进行单因素方差分析（ANOVA）并以 Tukey HSD 事后检验紧凑字母标记（CLD）展示组间两两差异。
- **列映射**：`x` → `处理组别`；`y` → `炎症因子IL6`
- **配色方案**：**ggsci_lancet**（categorical） → `#00468B #ED0000 #42B540 #FDAF91`
  - 配色理由：4 个分组：医学顶刊蓝/红/金/青搭配，辨识度强且优雅（色盲模拟最小 ΔE=18.4）。
  - 备选色板：`colorblind` (#0072B2, #F0E442, #009E73, #D55E00)；`ggsci_nejm` (#BC3C29, #0072B5, #20854E, #FFDC91)
- **注意与前提**：字母相同表示组间无显著差异（α=0.05），不同字母表示存在显著差异。
- **输出文件**：PDF: `rec_03_anova_plot.pdf`，PNG: `rec_03_anova_plot.png`

![单因素方差分析箱线图（Tukey HSD 字母标记）](rec_03_anova_plot.png)

### 推荐 4：小提琴图（核密度分布对比）（`violin_basic`）

- **推荐理由**：'处理组别' 的 4 个分组中 '炎症因子IL6' 分布形状可通过小提琴图直观比较（偏态、双峰、拖尾一目了然），每组样本量最小为 46，核密度估计较可靠。
- **列映射**：`x` → `处理组别`；`y` → `炎症因子IL6`
- **配色方案**：**cns_35**（categorical） → `#88BB9A #7D5FA2 #4B76BA #9DC956`
  - 配色理由：4 个分组：推荐顶刊文献同款色卡 CNS_35（配色指南 35｜细胞通讯 / 计算方法学｜领域：细胞通讯 / 计算方法学，最小色盲模拟色差 ΔE=7.52，白底对比度合格）。
  - 文献出处：[1] Vonficht D, Jopp-Saile L, Yousefian S, et al. Ultra-high-scale cytometry-based cellular interaction mapping [J]. Nat Methods, 2025, 22 (9): 1887–1899.（[公众号配色解析](https://mp.weixin.qq.com/s/FkLxWu_oqlIAqstPdy0cug)）
  - 备选色板：`ggsci_lancet` (#00468B, #ED0000, #42B540, #FDAF91)；`colorblind` (#0072B2, #F0E442, #009E73, #D55E00)
- **书中对应图参考**：图6.39 小提琴图
- **注意与前提**：小提琴图对极小样本（n<5）的核密度形状仅供参考。
- **输出文件**：PDF: `rec_04_violin_basic.pdf`，PNG: `rec_04_violin_basic.png`

![小提琴图（核密度分布对比）](rec_04_violin_basic.png)

### 推荐 5：主成分分析 PCA 降维散点图（`pca_plot`）

- **推荐理由**：数据含 3 个数值特征维度和 200 个观测样本，PCA 通过 SVD 提取最大方差方向投影到 PC1–PC2 平面，展示样本间整体相似性及分组分离趋势。
- **列映射**：`group` → `处理组别`；`features` → `['炎症因子IL6', '活性氧ROS', '细胞活力OD值']`
- **配色方案**：**ggsci_lancet**（categorical） → `#00468B #ED0000 #42B540 #FDAF91`
  - 配色理由：4 个分组：医学顶刊蓝/红/金/青搭配，辨识度强且优雅（色盲模拟最小 ΔE=18.4）。
  - 备选色板：`colorblind` (#0072B2, #F0E442, #009E73, #D55E00)；`ggsci_nejm` (#BC3C29, #0072B5, #20854E, #FFDC91)
- **书中对应图参考**：图7.5 PCA分析
- **注意与前提**：自动对每个特征做均值中心化和标准差标准化（scale=True），图中标注 PC1/PC2 方差解释率与 95% 置信椭圆。
- **输出文件**：PDF: `rec_05_pca_plot.pdf`，PNG: `rec_05_pca_plot.png`

![主成分分析 PCA 降维散点图](rec_05_pca_plot.png)

### 推荐 6：相关性矩阵热图（含显著性星号）（`corr_pval_heatmap`）

- **推荐理由**：数据包含 3 个数值变量列，计算列间 Spearman/Pearson 相关系数矩阵并用发散色阶热图展示，标注显著性星号，可快速识别共线性或模块关联。
- **数据预处理**：已选取前 3 个连续数值列的原始观测数据用于计算 Spearman 相关系数与精确 P 值。
- **列映射**：`variables` → `['炎症因子IL6', '活性氧ROS', '细胞活力OD值']`
- **配色方案**：**RdBu_r**（diverging） → `#053061 #3783BB #A7D0E4 #F7F6F6 #F7B799 #C94741 #67001F`
  - 配色理由：红-白-蓝经典双向发散色阶（RdBu_r 反转版：深蓝代表负向/下调，纯白代表中性 0，深红代表正向/上调），色盲友好且与期刊相关热图惯例一致。
  - 文献出处：ColorBrewer 2.0 (Harrower & Brewer, 2003)
  - 备选色板：`scico_vik` (#01256C, #116496, #7DB0C9, #EBE5E1)；`RdBu` (#67001F, #C94741, #F7B799, #F7F6F6)
- **书中对应图参考**：图9.51 组内相关性热图添加P值
- **注意与前提**：对相关系数矩阵自动进行红蓝发散配色（蓝负红正）。
- **输出文件**：PDF: `rec_06_corr_pval_heatmap.pdf`，PNG: `rec_06_corr_pval_heatmap.png`

![相关性矩阵热图（含显著性星号）](rec_06_corr_pval_heatmap.png)
