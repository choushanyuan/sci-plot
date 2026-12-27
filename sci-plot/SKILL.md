---
name: sci-plot
description: "双引擎（R 优先 / Python 兼容）科研绘图、学术配色与交互式科研组图工作台。内置《R语言学术图表绘制：用 ggplot2 绘制顶级期刊图表》208 个编号图（第 3-10 章）的自包含精修 R 脚本（ggplot2 为主，经 R 4.3 实测并与原图比对）及专属 Python 复刻引擎；支持自动检测用户环境优先用 R 绘图、无 R 时回退 Python；支持给数据（CSV/TSV/Excel/DataFrame）按结构自动推荐并画出各类适配图、推荐 NPG/AAAS/Lancet/ggsci/RColorBrewer/MetBrewer/Okabe-Ito 及 36 套 CNS 色卡，并整合 r-graph-gallery 与 python-graph-gallery 开源画廊示例。附带随 Skill 安装的交互式网页小程序 sci-plot Studio：实时切换色卡、字号、保存宽高，科研多面板组图（拖拽位置、单图独立尺寸/字号、A/a/1/罗马序号），导出文字可编辑的矢量 PDF 与 600 dpi PNG。当用户要求绘制或复现科研图/书图（如 图9.12、火山图、森林图、热图、桑基图、生存曲线、弦图）、给数据推荐并画出图、配色或颜色搭配、多图拼接组图、导出可编辑 PDF、R ggplot2 代码或启动绘图小程序时使用。"
---

# sci-plot 科研绘图与组图技能（V2：R 优先 · 双引擎 · Studio 小程序）

本 Skill 将《R语言学术图表绘制：用 ggplot2 绘制顶级期刊图表》（闫俊安等，第 3–10 章）的 208 个图、期刊配色方法以及 r-graph-gallery / python-graph-gallery 的开源绘图示例，转化为 **R 优先的双引擎绘图系统 + 交互式网页工作台（sci-plot Studio）**。

## 核心原则（必须遵守）

1. **R 优先，无 R 才用 Python**：
   - 所有绘图调用默认 `engine="auto"`：先检测用户机器是否安装了 R（PATH、环境变量 `RSCRIPT`/`R_HOME`、Windows 注册表、各盘符 `D:\R-*`、`C:\Program Files\R\R-*` 等安装目录，能自动找到装在 D 盘非标准路径下的 R）。
   - **检测到 R 时优先用 R / ggplot2 出图**；R 执行失败时透明回退到 Python 专属复刻引擎（并在结果中标注实际使用的引擎）。
   - 若未检测到 R，自动使用 Python matplotlib 引擎出图。
   - 用户明确指定 R 或 Python 时，传 `engine="r"` 或 `engine="python"` 强制指定。
2. **版权红线**：绝不把用户本地教材原书 PDF 或原书页面截图上传到公开仓库或分发；向用户展示结果时，只展示本 Skill 代码自研绘制的图。
3. **矢量与高清双交付**：默认同时生成**文字可编辑的矢量 PDF**（R `cairo_pdf` 或 Python `pdf.fonttype=42`，文字在 Illustrator 中可选中改字，不是路径轮廓）与 **600 dpi 高清 PNG**。

## 0. 环境与路径约定

下文中 `<SKILL_DIR>` 指**本 `SKILL.md` 所在的目录绝对路径**。

- **Python**：3.9+，依赖 `numpy, pandas, matplotlib, scipy`（读 Excel 需 `openpyxl`，拼图矢量嵌字与页面处理使用 `pymupdf`）。缺包时用 `pip install`（Windows 可用 `py -3 -m pip install ...`）安装。
- **R（推荐）**：R ≥ 4.1，核心包 `ggplot2, patchwork, dplyr, tidyr, scales`；复杂图按脚本内 `library(...)` 自动加载（运行时对脚本中引用到的 R 包按需加载，未预装的可选包缺失时会回退 Python 或在错误信息中提示安装包名）。
- **Python 导入方式**：
  ```python
  import sys
  sys.path.insert(0, r"<SKILL_DIR>/scripts")
  import sci_plot
  ```
- **Studio 运行时与 R 脚本**：`app/`（含 `server.py`、`engine_bridge.py`、`runtime/`、`web/`），精修 R 脚本位于 `scripts/r_scripts/fig_<章>_<图>.R` 及清单 `scripts/r_scripts/manifest.json`（含 `verified_r: "4.3.0"`、`figsize_in` 推荐画布比例）。

---

## 1. 一键交互式小程序：sci-plot Studio（随 Skill 一并安装）

Studio 是一个零重型依赖的本地网页工作台（后端 Python 标准库 HTTP 服务 + 前端原生 HTML/JS，随 Skill 文件夹自带，安装 Skill 即拥有）。

### 启动方式

- **Windows 双击**：双击 `<SKILL_DIR>/启动绘图工作台.bat`，自动启动服务并打开浏览器（默认 `http://127.0.0.1:8765`）。
- **命令行（跨平台，推荐 Agent 后台启动）**：
  ```bash
  # Windows: py -3 "<SKILL_DIR>/start_studio.py"        （启动并自动开浏览器）
  # Linux / macOS: python3 "<SKILL_DIR>/start_studio.py"
  python "<SKILL_DIR>/start_studio.py" --port 8765 --no-browser   # 后台启动不自动弹浏览器，再把 URL 发给用户
  ```
  启动后用户在本机浏览器访问 `http://127.0.0.1:8765`。若 8765 端口被占用，换 `--port 8766` 等端口即可。

### 三大功能页

1. **数据智能绘图（给数据 → 推荐并画出所有适配图）**
   - 左侧点击上传 CSV / TSV / TXT / Excel，或选择内置演示数据（如鸢尾花分组、差异表达火山、时间序列流图等），系统自动分析数据画像、检索当前数据结构可绘制的图型并**默认全选自动批量画出来**（带 `R` / `Python` 引擎徽标，流式上墙）。
   - 左栏可勾选/取消勾选候选图型（或点「全选」「仅高分」），点击「▶ 绘制所有勾选的图」重新筛选。
   - 右侧**配色卡实时切换**面板：64+ 精选色卡（分类 `CNS` / `期刊` / `色盲友好` / `Brewer`，支持关键词搜索），点击任意色卡，上方大图与已画好的图实时换色；下方可拖动**字号滑块**、输入**保存宽度和高度（英寸，附 mm 换算与期刊单栏/双栏/整版预设）**，实时重绘并一键导出 PDF + 600 dpi PNG（默认保存到系统桌面，也可指定文件夹）。

2. **科研组图（多面板自由排版与导出）**
   - 点「+ 添加子图」从不同数据或图型添加，或点「一键演示 2×2 组图」快速体验。
   - 画布上直接**拖动卡片移动位置**、**拖动右下角手柄改该图尺寸**；右侧面板可对选中子图单独设置**宽度、高度、X/Y 坐标、字号、独立色卡、自定义序号文字**。
   - 左上角**面板序号**：支持 `A, B, C`（大写）、`a, b, c`（小写）、`1, 2, 3`（数字）、`I, II, III`（罗马数字）或无序号，支持自定义前缀/后缀（如 `(A)`）、序号字号与加粗。
   - 点击「⊞ 合成并导出 PDF + 600 dpi PNG」：后端用 PyMuPDF 将各子图的矢量 PDF 以 Form XObject 嵌入画布并以矢量文本对象写入序号，导出的 PDF **文字可编辑**，PNG 为严格 600 dpi 像素尺寸。

3. **高级案例与图库**
   - **精选高级图例**：15 个顶刊风格高级案例封面墙（个性化误差点图、多组别火山图、曼哈顿图、游泳图、山脊面积图、UpSet 维恩点图、多组 ANOVA、融合基因 Circos、Circos 基因热图、基因互作 Circos、模块互作网络、Mantel 复合热图、多分组相关热图、综合树状点阵热图、极坐标热图）。点击封面秒开预览；修改底部色卡/字号/宽高即实时调用本机 R 重绘；可直接导出 PDF + 600 dpi PNG。
   - **教材 208 图**：按章节筛选或关键词搜索全部 208 个编号图，点击即用 R（优先）或 Python 引擎绘制。
   - **画廊补充**：整合自 [r-graph-gallery.com](https://r-graph-gallery.com/)（含 `streamgraph` 等）与 [python-graph-gallery.com](https://python-graph-gallery.com/) 的 **261 个开源示例**，支持按图型族筛选、关键词搜索，点击即用对应 R 或 Python 代码出图。

> Agent 可以代用户做程序化检查或批量操作：Studio 提供 HTTP JSON API（`/api/status`、`/api/palettes`、`/api/showcase`、`/api/book_figures`、`/api/gallery`、`/api/load_demo`、`/api/upload`、`/api/render_one`、`/api/render_batch`、`/api/compose`）。例如 `POST /api/render_one` 传 `{"source": {"type": "book", "fid": "10.1"}, "palette": "NPG", "font_size": 12, "width": 10, "height": 6.2, "engine": "auto"}`。

---

## 2. 能力 1：绘制电子书中的全部 208 个图（R 优先，Python 精修兜底）

### 方式 A：Agent 直接用 R 脚本出图（R 存在时最贴近教材原版 ggplot2）

教材每个图都有独立的自包含 R 脚本 `<SKILL_DIR>/scripts/r_scripts/fig_<X>_<Y>.R`（内置模拟数据，脚本首行 `# @figsize W H` 标注推荐画布比例），并附专属 Python 复刻函数（`scripts/sci_plot/book_overrides*.py`）。

在 Agent 终端里推荐直接用 `dual_engine`（自动处理 R 环境检测、R 优先、失败回退 Python）：

```python
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from sci_plot import dual_engine as DE, plot_book_figure, search_figures

# 查看本机引擎检测结果
env = DE.detect_r_environment()
print(env["message"])  # 如：检测到本机 R 4.3.0（D:\R-4.1.2\R-4.3.0\bin\Rscript.exe），默认优先使用 R 引擎绘图。

# 统一高层 Python 接口（默认 engine='auto' 自动 R 优先、无 R 或失败时回退 Python）：
r = plot_book_figure("图10.4", out="/path/to/out/fig10_4", engine="auto")  # engine 可传 'auto' / 'r' / 'python'
print(r["files"])

# 若需直接跑内置精修 R 脚本并用 Rscript 出图（返回 dict 含 ok, pdf, png, engine_used）：
if env["r_available"]:
    rr = DE.render_book_figure_r("10.4")

# 按关键词查图号
print(search_figures("火山图")[:3])
```

若用户希望直接执行 `scripts/r_scripts/fig_10_4.R` 得到原生 PDF，也可直接调用 Rscript（注意部分精修脚本依赖 ggplot2、patchwork、ggrepel、circlize、linkET、ComplexHeatmap、MetBrewer 等常见包）：

```bash
"D:\R-4.1.2\R-4.3.0\bin\Rscript.exe" -e "pdf('out_10_4.pdf', width=11, height=6.8); source('fig_10_4.R'); dev.off()"
```

### 方式 B：通过 `sci_plot` Python 接口 / CLI（自动双引擎）

```python
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from sci_plot import plot_book_figure, draw_all_book_figures, plot_recipe

# 按图号或关键词（接受 '9.12' 或 '图9.12'）
res = plot_book_figure("图9.12", out="/path/to/out/fig9_12", palette="NPG", engine="auto")

# 批量画指定章或全部 208 图
rep = draw_all_book_figures("/path/to/all208", formats=("pdf", "png"), dpi=300)

# 按配方函数名画
res2 = plot_recipe("volcano_plot", data="my_data.csv", out="/path/to/vol", engine="auto")
```

CLI 命令：
```bash
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --list
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --query 图9.12 森林图 --palette CNS01 --out ./out
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --chapters 3,9 --out ./out_3_9
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --all --out ./out_all208
```

**书图要点**：
- 默认不在图内烧录“图 X.Y”标题（符合期刊习惯）；用户明确要求时传 `with_title=True` 或 `title='自定义标题'`。
- 208 图号、图题、原书页码、对应 `recipe_id`、R 包与 geom 全表见 `references/book-figures-index.md`（按需查阅，不要一次性全读）。

---

## 3. 能力 2：给定数据 → 推荐并画出适合的各类图（优先 R）

当用户上传数据或给 DataFrame 问“能画什么图 / 帮我画图”时，优先推荐用 **Studio（见第 1 节）**，让用户可以实时调色卡、字号、尺寸与拼图；若用户在对话中要求直接出图，执行以下 Python 工作流（`plot_recipe` 默认 R 优先、失败回退 Python）：

```python
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from sci_plot import suggest_plots, suggest_and_plot, plot_recipe

# A. 推荐 + 配色 + 实画出图 + Markdown/JSON 报告（默认 engine='auto' 即 R 优先）
rep = suggest_and_plot(
    "用户数据.xlsx",                # 支持 CSV/TSV/Excel 路径、DataFrame 或 dict
    out_dir="/path/to/suggest_out",
    top_k=6,                        # 最多实画几张
    palette=None,                   # 用户指定色板如 'NPG' / 'CNS01'；None 为智能逐图配色
    colorblind_safe=False,
    # 内部 plot_recipe 默认 engine='auto'（R 优先，无 R 时自动 Python）
)
for item in rep["rendered_plots"]:
    print(item["title_zh"], item["column_mapping"], item.get("files"))

# B. 只推荐不实画
plans = suggest_plots("用户数据.csv", top_k=10)

# C. 用户明确指定“用 A 列对 B 列画箱线图，按 C 分组”时直接 plot_recipe，不要用自动推荐覆盖用户指定
r = plot_recipe("box_jitter", data="用户数据.csv", x="Group", y="Value", out="/path/to/box", engine="auto")
```

```bash
python "<SKILL_DIR>/scripts/sci_plot_cli.py" suggest --data 用户数据.xlsx --out ./suggest_out --top-k 6
```

**边界规则**：
- 遵守统计前提与禁忌（如不把死亡状态当连续变量做 t 检验、韦恩图 2–3 组、≥4 组用 UpSet 等）；不把关联表述为因果。
- 画完图后向用户交付 PNG 预览（在豆包环境用 `<RichMediaCard>` 展示本地绝对路径），并附上矢量 PDF 与报告路径。
- 列参数映射详情见 `references/data-recommendation-guide.md` 与 `references/recipes-catalog.md`。

---

## 4. 能力 3：颜色搭配（334+ 色板、36 套 CNS 色卡、色盲检查）

用户问“配色 / 颜色搭配 / CNS 色卡 / 色盲友好配色”时：

```python
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from sci_plot import palettes as P

recs = P.recommend_palettes(n_groups=4, data_type="categorical", colorblind_safe=False, top_k=5)
hex_list = P.get_colors(4, "NPG")          # NPG, AAAS, Lancet, JAMA, NEJM, Okabe-Ito, Set2, RdBu_r ...
cns_hex = P.get_colors(5, "CNS01")         # 36 套 CNS 顶刊文献色卡（cns_01..cns_36）
cards = P.cns_cards(field_keyword="肿瘤")  # 检索 CNS 文献配色
m = P.palette_metrics(["#E64B35", "#4DBBD5"])  # 色差 ΔE / 对比度
cb = P.simulate_colorblind(["#E64B35", "#4DBBD5"])  # 色盲模拟
fig = P.draw_palette_card("cns_01", n=6)   # 画色卡图
fig_all = P.draw_cns_gallery(n_cols=4)     # 36 套总览
```

CLI：`python "<SKILL_DIR>/scripts/sci_plot_cli.py" palette --n 4 --type categorical --save-cards --out ./palette_out`（更多参数见 `references/palettes-and-cns.md`）。

交付配色建议时，把色卡 PNG 展示给用户，并列出 hex 值、适用场景（离散分组/两组对比/连续顺序/正负发散）、色盲友好性与出处说明。

---

## 5. 画廊补充代码资源（r-graph-gallery / python-graph-gallery）

- 索引文件：`<SKILL_DIR>/assets/gallery/gallery_index.json`（261 项，含标题、图型族、`family`、`slug`、R 或 Python 代码字符串、来源 URL、数据 CSV 路径）。
- 数据目录：`<SKILL_DIR>/assets/gallery/data/`（从开源仓库缓存的示例 CSV）。
- 当用户给出 R Graph Gallery 或 Python Graph Gallery 链接（如 `https://r-graph-gallery.com/streamgraph.html`）或问某种画廊图型时：
  1. 先在 `gallery_index.json` 中按 `slug` / `family` / `title` 检索匹配项；
  2. 提取其中的 `code`（或 R 代码片段），在 Studio 中以 `{"type": "r_code", "code": ...}` 或 `{"type": "py_code", "code": ...}` 渲染（R 代码优先走 R），或用 Python `exec` 本地运行 matplotlib 代码；
  3. 若在 Studio 画廊补充页展示，直接点击条目即可实时执行 R / Python 画廊代码并导出 PDF 与 PNG。
- 在线网页新增代码若本地索引未收录，可用浏览器工具读取网页源码块后执行；不要向用户声称无法运行的第三方依赖代码已实跑成功（画廊代码在执行后若缺特定第三方包，可 `pip install` 对应 Python 包或用 R 安装相应 R 包后重试）。

---

## 6. 可选：导出 R/ggplot2 脚本包与 MCP 服务

```bash
# 导出标准化 CSV + 自包含 .R 脚本（若本机有 Rscript 加 --run-r 可直接跑原生 ggplot2 出 PDF）
python "<SKILL_DIR>/scripts/sci_plot_cli.py" r-export --target box_basic --data my.csv --x Group --y Value --out ./r_bundle
python "<SKILL_DIR>/scripts/sci_plot_cli.py" r-export --target 图9.12 --out ./r_book912 --run-r
```

MCP stdio server：`scripts/sci_plot_mcp.py`（需 `pip install mcp`），配置见原有用法：
`{"mcpServers": {"sci-plot": {"command": "python", "args": ["<SKILL_DIR>/scripts/sci_plot_mcp.py"]}}}`。

---

## 参考资料索引（按需读取）

- `references/book-figures-index.md`：208 幅书图索引（图号/图题/小节/页码/recipe_id/R 包与 geom）。
- `references/recipes-catalog.md`：170 个绘图配方函数签名、功能说明与对应书图。
- `references/data-recommendation-guide.md`：数据画像结构表、列参数映射、统计禁忌与手动覆盖方法。
- `references/palettes-and-cns.md`：色板家族指南、色盲指标解释、36 套 CNS 色卡 hex 与文献出处。
- `references/r-ggplot2-bridge.md`：R 桥接模板、无 R 降级逻辑与版权边界说明。
