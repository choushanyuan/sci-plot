# sci-plot · R 优先双引擎科研绘图与组图工作台

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![R](https://img.shields.io/badge/R-%E2%89%A54.1%20%E4%BC%98%E5%85%88-276DC3?logo=r&logoColor=white)
![Release](https://img.shields.io/badge/version-v2.0.0-brightgreen)

**sci-plot** 是一个面向科研工作者与生信/生统研究的绘图 Skill 与本地交互式工作台，灵感与架构参考 [Paper2Agent](https://github.com/jmiao24/Paper2Agent)（“领域资料 → 可执行工具 + 可检索知识库”）。

它整合了《R语言学术图表绘制：用 ggplot2 绘制顶级期刊图表》的 **208 个编号图体系**、[r-graph-gallery.com](https://r-graph-gallery.com/)（含 [streamgraph](https://r-graph-gallery.com/streamgraph.html) 等全站图型）与 [python-graph-gallery.com](https://python-graph-gallery.com/) 的 **261 个开源绘图示例**，并附带一个随 Skill 一并安装、开箱即用的网页小程序 **sci-plot Studio**。

---

## 核心特性

1. **R 优先、Python 兜底的双引擎策略**
   - 启动绘图时首先自动检测用户机器是否安装了 R（自动查找 PATH、`R_HOME`、Windows 注册表、D 盘/C 盘等非标准安装目录如 `D:\R-*\R-*\bin\Rscript.exe`）。
   - **有 R 优先用 R（ggplot2 等原生绘图栈）绘图**；无 R 环境或 R 执行失败时自动回退 Python matplotlib 精修复刻引擎。也支持用户强制指定 R 或 Python。
2. **教材 208 个图全部可画，逐图精修与三方比对**
   - 每个图均内置**自包含、可独立运行的精修 R 脚本**（`sci-plot/scripts/r_scripts/fig_*.R`，经本机 **R 4.3.0** 实跑验证），并与原书原图逐图比对修正代码出入。
   - 同时为每个图提供独立的 **Python 复刻覆盖引擎**（`scripts/sci_plot/book_overrides*.py`），在无 R 环境下尽可能忠实还原原书版式、结构与配色。
3. **给数据自动推荐并画出全部适配图 + 实时交互调色**
   - 上传 CSV / TSV / Excel 数据后自动分析数据结构画像，检索当前数据可绘制的各类图并**默认全部自动画出来**（每张图标注 `R` 或 `Python` 引擎徽标）。
   - 实时点击切换 **CNS / NPG / AAAS / Lancet / JAMA / Okabe-Ito / RColorBrewer / Viridis / 艺术大师色板**等 64+ 色卡，拖动**字号滑块**，修改保存**宽度与高度**（英寸或期刊 mm 预设），图实时变化。
4. **科研组图面板**
   - 多面板自由**拖拽移动**、**右下角手柄缩放**；每个子图独立修改宽、高、字号与色卡。
   - 左上角序号支持 **`A, B, C`**、**`a, b, c`**、**`1, 2, 3`**、**`I, II, III`** 及无序号，支持自定义括号前后缀（如 `(A)`）、序号字号与加粗。
   - 一键导出**文字可编辑的矢量 PDF**（序号与图内文字均为可选中的矢量文本对象，可在 Adobe Illustrator 继续编辑）与 **600 dpi 高清 PNG**。
5. **高级案例图墙与配色库**
   - 精选 15 个顶刊风格高级案例内置在 Studio 中展示，点击秒开预览，改色卡/字号实时调用本机 R 重绘。
   - 内置 **334+ 套色板**与 **36 套 CNS 文献配色卡**（含色盲模拟与色差指标检查），并提供完整配色建议。

---

## 一、高级案例精选（15 例，均为本 Skill 内置 R 脚本实跑生成）

以下示例均来自本仓库内置的精修 R 脚本在本机 **R 4.3.0** 实跑输出（矢量 PDF 也一并存放在 [`examples/featured_15/`](examples/featured_15/) 中，可直接下载检验可编辑文字）：

<table>
  <tr>
    <td align="center"><a href="examples/featured_15/featured_01_10_1.png"><img src="examples/featured_15/featured_01_10_1.png" width="100%"/></a><br/><b>1. 个性化误差点图</b>（图 10.1）<br/><sub>通路分组散点 + 误差棒 + 多层显著性括号</sub></td>
    <td align="center"><a href="examples/featured_15/featured_02_10_4.png"><img src="examples/featured_15/featured_02_10_4.png" width="100%"/></a><br/><b>2. 多组别火山图</b>（图 10.4）<br/><sub>18 亚群火山云团 + Marker 尖峰基因标注</sub></td>
    <td align="center"><a href="examples/featured_15/featured_03_10_5.png"><img src="examples/featured_15/featured_03_10_5.png" width="100%"/></a><br/><b>3. 曼哈顿图</b>（图 10.5）<br/><sub>多染色体交替峰图 + 双阈值线与位点标签</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="examples/featured_15/featured_04_10_8.png"><img src="examples/featured_15/featured_04_10_8.png" width="100%"/></a><br/><b>4. 游泳图</b>（图 10.8）<br/><sub>临床随访 Swimmer 图 + 状态色与事件符号</sub></td>
    <td align="center"><a href="examples/featured_15/featured_05_10_10.png"><img src="examples/featured_15/featured_05_10_10.png" width="100%"/></a><br/><b>5. 个性化面积图</b>（图 10.10）<br/><sub>MDA 反向横条 + 动态山脊逐行对齐</sub></td>
    <td align="center"><a href="examples/featured_15/featured_06_9_39.png"><img src="examples/featured_15/featured_06_9_39.png" width="100%"/></a><br/><b>6. 维恩点图 UpSet</b>（图 9.39）<br/><sub>集合交集规模柱 + 点线矩阵 + Set Size</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="examples/featured_15/featured_07_10_11.png"><img src="examples/featured_15/featured_07_10_11.png" width="100%"/></a><br/><b>7. 多组别方差分析图</b>（图 10.11）<br/><sub>9 基因 × 4 处理 ANOVA + Tukey 字母标注</sub></td>
    <td align="center"><a href="examples/featured_15/featured_08_10_15.png"><img src="examples/featured_15/featured_08_10_15.png" width="100%"/></a><br/><b>8. 融合基因 Circos</b>（图 10.15）<br/><sub>染色体 Barcode 环 + 融合弧线 + 引线标签</sub></td>
    <td align="center"><a href="examples/featured_15/featured_09_10_16.png"><img src="examples/featured_15/featured_09_10_16.png" width="100%"/></a><br/><b>9. Circos 基因热图</b>（图 10.16）<br/><sub>多轨道表达色块环 + 外圈基因名 + 中心色阶</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="examples/featured_15/featured_10_10_17.png"><img src="examples/featured_15/featured_10_10_17.png" width="100%"/></a><br/><b>10. 基因互作 Circos</b>（图 10.17）<br/><sub>细胞互作弓形箭头弧 + 细胞类型色环</sub></td>
    <td align="center"><a href="examples/featured_15/featured_11_10_21.png"><img src="examples/featured_15/featured_11_10_21.png" width="100%"/></a><br/><b>11. 模块互作网络图</b>（图 10.21）<br/><sub>多分子类型相关网络 + Correlation 色阶</sub></td>
    <td align="center"><a href="examples/featured_15/featured_12_10_26.png"><img src="examples/featured_15/featured_12_10_26.png" width="100%"/></a><br/><b>12. Mantel 检验复合热图</b>（图 10.26）<br/><sub>Mantel r/p 曲线网络 + Spearman 下三角热图</sub></td>
  </tr>
  <tr>
    <td align="center"><a href="examples/featured_15/featured_13_10_29.png"><img src="examples/featured_15/featured_13_10_29.png" width="100%"/></a><br/><b>13. 多分组相关性热图</b>（图 10.29）<br/><sub>生物学分组注释 + 相关系数方块矩阵</sub></td>
    <td align="center"><a href="examples/featured_15/featured_14_10_30.png"><img src="examples/featured_15/featured_14_10_30.png" width="100%"/></a><br/><b>14. 综合类热图</b>（图 10.30）<br/><sub>聚类树 + 通路数黑柱 + 代谢功能点阵热图</sub></td>
    <td align="center"><a href="examples/featured_15/featured_15_10_31.png"><img src="examples/featured_15/featured_15_10_31.png" width="100%"/></a><br/><b>15. 个性化极坐标热图</b>（图 10.31）<br/><sub>4 分离扇块极坐标偏相关热图 + 外弧色带</sub></td>
  </tr>
</table>

---

## 二、功能演示（动图 + 高清视频）

> 想直接观看完整高清演示视频？点击下载 / 播放 MP4：
> **[▶ 下载完整演示视频 demo_full_showcase.mp4（52 秒 · 1280×800）](https://github.com/choushanyuan/sci-plot/releases/download/v2.0.0/demo_full_showcase.mp4)** ｜ [前往 v2.0.0 Release 页](https://github.com/choushanyuan/sci-plot/releases/tag/v2.0.0)

### 1. 给数据自动画全候选图 + 点击切色卡 + 改字号/宽高 + 导出 PDF & 600 dpi PNG

上传或加载数据后自动推荐并绘制所有匹配图型；随后点击切换 `AAAS`、`Lancet`、`Okabe-Ito` 等色卡（优先调用 R 引擎实时重绘），调节字号滑块至 17.5 pt、修改画布为 8×6 in 并一键保存矢量 PDF 与高清 PNG 到桌面：

![数据智能绘图与实时调色导出](examples/media/demo_data_palette_export.gif)

### 2. 科研组图：2×2 面板拖拽、缩放、单图改字号、切换序号并导出矢量图

在画布上直接拖动子图移动位置、拖动右下角手柄改变尺寸；在右侧单独修改该子图字号；序号在 `a, b` → `1, 2` → `I, II` → `(A), (B)` 之间实时切换，最后导出带矢量文字序号的 PDF 与 600 dpi PNG：

![科研组图排版与导出](examples/media/demo_compose.gif)

### 3. 15 高级案例封面墙秒开切换 + 实时 R 引擎重绘导出

左侧封面图墙点击任意高级案例立即预览，切换色卡与字号时后台调用本机 R 实时重绘并导出矢量 PDF 与 600 dpi PNG：

![高级案例展示与实时重绘](examples/media/demo_featured_gallery.gif)

---

## 三、安装与启动

### 1. 作为 Skill 安装（豆包 / Claude Code 等支持 Skill 的 Agent）

将仓库中的内层目录 `sci-plot/`（含 `SKILL.md` 的那个目录）复制到 Agent 的用户技能目录即可，**小程序会随 Skill 一并安装**：

```bash
# 1) 克隆仓库
git clone https://github.com/choushanyuan/sci-plot.git

# 2) 把内层 sci-plot 文件夹复制到技能目录（Windows PowerShell 示例）：
#    目标路径：<workspace>/.user_skills/sci-plot
#    Linux/macOS 示例：~/.claude/skills/sci-plot 或对应 Agent 的 skills 目录
```

安装 Python 基础依赖（Skill 自带的 Studio 后端只依赖 Python 标准库与常用科学计算库）：

```bash
pip install numpy pandas matplotlib scipy pymupdf openpyxl pillow
```

> **R 环境**：可选但强烈推荐。只要你的电脑安装了 R（无论装在 C 盘、D 盘还是其他盘，`Rscript.exe` 会被自动探测），绘图就会自动 **R 优先**；没装 R 则自动用 Python 绘图，无需额外配置。

### 2. 启动交互式绘图小程序（sci-plot Studio）

- **Windows 一键双击**：进入 `sci-plot/` 目录，双击 **`启动绘图工作台.bat`**（自动启动并打开浏览器）。
- **命令行启动（Windows / macOS / Linux 通用）**：

```bash
cd sci-plot/sci-plot        # 进入含 start_studio.py 的内层目录
python start_studio.py      # 默认端口 8765，自动打开浏览器
# 或指定端口、不自动开浏览器：
python start_studio.py --port 8766 --no-browser
```

启动后浏览器访问 `http://127.0.0.1:8765`，即可看到三个主标签页：**数据智能绘图**、**科研组图**、**高级案例与图库**。

---

## 四、在代码或命令行中直接调用

### 1. R 优先出教材书图（Python 包接口，内部自动 R 优先、失败回退 Python）

```python
import sys
sys.path.insert(0, r"<path-to-skill>/scripts")   # 指向内层 sci-plot/scripts

from sci_plot import plot_book_figure, plot_recipe, search_figures, palettes as P
from sci_plot import dual_engine as DE

# 查看本机引擎检测结果（能否找到你的 Rscript）
print(DE.detect_r_environment()["message"])

# 画教材图 10.4（默认 engine='auto'：有 R 优先用内置精修 R 脚本绘制，无 R 走 Python 专属复刻）
res = plot_book_figure("图10.4", out="./out/fig10_4", engine="auto")
print(res["files"])

# 给真实用户数据画指定图型（默认优先 R / ggplot2）
r = plot_recipe("violin_box", data="your_data.csv", x="Group", y="Expression", palette="Lancet", out="./out/violin")

# 配色推荐
print(P.get_colors(5, "NPG"), P.get_colors(5, "CNS01"))
```

### 2. 直接运行内置精修 R 脚本

`sci-plot/scripts/r_scripts/` 下的每个 `fig_X_Y.R` 都是**自包含数据、可直接 `source` 运行**的 ggplot2 / R 绘图脚本（脚本首行 `# @figsize W H` 给出了推荐画布尺寸）：

```r
# 在 RStudio 或 Rscript 中运行（例如 图 10.4 多组别火山图）
source("sci-plot/scripts/r_scripts/fig_10_4.R")
```

### 3. 命令行（CLI）

```bash
# 查看全部 208 书图清单 / 按图号或关键词出图
python scripts/sci_plot_cli.py book --list
python scripts/sci_plot_cli.py book --query 图9.12 火山图 --palette CNS01 --out ./out

# 给数据推荐并实画出图与报告
python scripts/sci_plot_cli.py suggest --data your_data.xlsx --out ./suggest_out --top-k 6

# 配色卡
python scripts/sci_plot_cli.py palette --n 4 --type categorical --save-cards --out ./palette_out
```

---

## 五、补充画廊整合说明

本 Skill 额外整合了两份广泛使用的开源科研绘图参考画廊作为教材外的图型扩充：

- **[R Graph Gallery](https://r-graph-gallery.com/)**（包含用户指定的 [Streamgraph 流图](https://r-graph-gallery.com/streamgraph.html) 以及全站分类图型：violin、density、ridgeline、lollipop、dumbbell、bubble、heatmap、circos、network、chord、sankey、treemap、map、3D、interactive 等）；
- **[Python Graph Gallery](https://python-graph-gallery.com/)**（matplotlib / seaborn / plotly 同族图型代码示例）。

共收录 **261 个示例**到 `sci-plot/assets/gallery/gallery_index.json`（含图型分类、R 或 Python 绘图代码、来源链接与配套公开示例数据集），在 Studio 的 **高级案例与图库 → 画廊补充** 中可按图型族检索并直接执行出图。

---

## 六、目录结构与版权说明

```text
sci-plot/
├── README.md                  # 本文件（GitHub 项目主页）
├── LICENSE                    # MIT License
├── examples/
│   ├── featured_15/           # 15 张高级案例自研复现封面 PNG + 矢量 PDF
│   └── media/                 # 演示 GIF 与完整 MP4 视频
└── sci-plot/                  # Skill 主体（安装时复制此目录到技能目录）
    ├── SKILL.md               # Skill 说明与触发规则
    ├── start_studio.py        # Studio 小程序启动入口
    ├── 启动绘图工作台.bat       # Windows 双击启动脚本
    ├── app/                   # Studio 后端、R 运行时与前端页面
    ├── assets/                # 书图配套自研数据、画廊索引/示例数据、15 封面
    ├── references/            # 208 图索引、配方目录、配色指南等参考文档
    └── scripts/               # sci_plot Python 包、r_scripts 精修 R 脚本、CLI 与 MCP
```

**版权与数据边界**：
- 本仓库**不包含原书扫描图或原书页面截图**；所有展示图均为本 Skill 内置代码自研绘制输出，仅用于学术绘图技术交流与教学演示。
- 教材《R语言学术图表绘制：用 ggplot2 绘制顶级期刊图表》版权归原著作者与出版社所有；r-graph-gallery 与 python-graph-gallery 的相关示例代码版权归各自原作者所有（遵循其开源许可），仓库内保留来源 URL 以便溯源。
- 请勿将本工具用于商业盗版分发或上传未公开敏感数据到第三方平台。
