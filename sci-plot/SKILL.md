---
name: sci-plot
description: "Scientific plotting and publication-ready academic figure generation with journal color palettes. Covers all 208 numbered figures from the ggplot2 academic plotting textbook (R语言学术图表绘制, chapters 3-10) through tested Python recipes producing editable-text PDF and high-dpi PNG; profiles user datasets (CSV/TSV/Excel/JSON/DataFrame) to recommend suitable chart types with column mappings, reasons and color schemes and actually renders them with Markdown/JSON reports; recommends color combinations across NPG/AAAS/Lancet/ggsci, RColorBrewer, scico, MetBrewer, wesanderson, Okabe-Ito and 36 CNS literature color cards with hex previews and colorblind simulation. Use when the user asks to draw or redraw scientific figures, reproduce textbook figures by number or name (e.g. 图9.12, 火山图, 森林图, 热图, 桑基图, 生存曲线), get chart recommendations from a dataset (给数据推荐绘图/这张表能画什么图), get color matching or palette advice (配色/颜色搭配/色卡/CNS配色), export ggplot2 R scripts, or run the plotting MCP server."
---

# sci-plot 科研绘图与配色技能

## 概述

本 Skill 采用类似 Paper2Agent 的“领域资料 → 结构化工具 + 可检索知识库”构建方式：将《R语言学术图表绘制：用 ggplot2 绘制顶级期刊图表》（闫俊安等，第 3–10 章）的图表体系与顶刊配色方法转化为 **170 个实测可运行的 Python 绘图函数**、**数据画像自动推荐引擎**和 **期刊色板/36 套 CNS 文献色卡库**。主引擎为 Python（无需 R 环境即可使用），并附带可选的 R/ggplot2 脚本导出桥与 MCP stdio 服务接口。

**三项核心能力**：
1. **覆盖全书所有图**：图 3.1 至图 10.31 共 **208 个编号图**全部可按图号、图题或关键词调用出图（PDF 矢量可编辑文字 + PNG 300 dpi）。
2. **给数据推荐并画出来**：给定任意表格数据，自动分析字段类型与结构模式，给出**可画哪些图、列如何映射、为什么推荐、用什么颜色搭配**，并**真正实画出图**和生成报告。
3. **颜色搭配**：内置 **334 套官方/文献色板**（ggsci NPG/AAAS/Lancet、RColorBrewer、scico、MetBrewer、wesanderson、Okabe-Ito 等）与 **36 套 CNS 顶刊论文配色指南色卡**（含真实文献 citation、公众号原文链接），支持按分组数/数据类型/色盲安全筛选推荐、色卡预览图与色盲模拟指标检查。

---

## 0. 环境准备与路径约定

- **运行依赖**：Python 3.9+，`numpy`、`pandas`、`matplotlib`、`scipy`（Excel 输入需 `openpyxl`）。若当前环境缺包，使用当前环境的 pip / `py -3 -m pip install ...` 安装缺失依赖即可，无需安装 R。
- **路径约定**：下文中 `<SKILL_DIR>` 一律指**本 `SKILL.md` 所在的目录绝对路径**。执行脚本前先确认其真实绝对路径（不要凭记忆硬编码某个用户名或盘符）：
  - Python 包目录：`<SKILL_DIR>/scripts`（包名为 `sci_plot`）
  - 统一命令行入口：`<SKILL_DIR>/scripts/sci_plot_cli.py`
- **Python 导入方式**（每次独立脚本开头执行）：
  ```python
  import sys
  sys.path.insert(0, r"<SKILL_DIR>/scripts")  # 替换为真实绝对路径
  import sci_plot
  ```
- **字体与文字可编辑性**：所有绘图模块自动调用 `apply_style()`，显式注册系统可用的中文字体（Windows 优先 Microsoft YaHei，Linux 优先 Noto Sans CJK SC）放在字体列表首位并设置 `axes.unicode_minus=False`；PDF 导出固定 `pdf.fonttype=42`、`svg.fonttype='none'`，因此 **PDF 内中文、英文与数学上下标均为 Adobe Illustrator 可编辑文本对象**（不是转曲路径）。数学上下标统一用 `$...$`（如 `$R^2$`、`$\log_{10}$`）。

---

## 能力 1：绘制电子书中的所有图（208 图）

### 快速路由

- 用户说“画**图9.12**”“把**图7.8 和 图10.4**画出来” → 直接用图号调用。
- 用户说“画书里的**火山图**”“画**森林图/生存曲线/桑基图**” → 先用 `search_figures('火山图')` 或 `book --list` 找到对应图号（同名图型在书中有多个变体时，可列出匹配项让用户挑，或把前几个变体都画出来展示）。
- 完整 208 图号、图题、所属小节、原书页码（`PDF 页 = 印刷页 + 10`）、对应 `recipe_id`、原书 R 包与 geom → **按需查阅 `references/book-figures-index.md`**。

### Python 调用

```python
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from sci_plot import plot_book_figure, search_figures

# 按图号（接受 '9.12' 或 '图9.12'）画图，自动输出 .pdf + .png
res = plot_book_figure("图9.12", out="/path/to/out/fig9_12")
print(res["files"])   # {'pdf': '.../fig9_12.pdf', 'png': '.../fig9_12.png'}

# 按关键词查找书中有哪些图
hits = search_figures("火山图")   # 每项含 fig_id, caption, recipe_id, book_page 等

# 批量画全部 208 图（或指定章节 chapters=[3, 9]）
from sci_plot import draw_all_book_figures
report = draw_all_book_figures("/path/to/all208", formats=("pdf", "png"), dpi=300)
```

### CLI 调用

```bash
# 查看全部图清单（可加 --chapter 9 过滤）
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --list

# 按图号或关键词画一张/多张（--palette 支持 NPG, CNS01, okabe_ito 等别名）
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --query 9.12 --out ./out
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --query 图9.12 森林图 --palette CNS01 --out ./out

# 批量画指定章或全部 208 图
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --chapters 3,9 --out ./out_3_9
python "<SKILL_DIR>/scripts/sci_plot_cli.py" book --all --out ./out_all208
```

**书图绘制要点**：
- **默认不在图内烧录“图X.Y 标题”**（符合期刊主图习惯）；用户明确要求带书图标题时传 `with_title=True`，自定义标题传 `title='自定义标题'`（`title=''` 强制无标题）。
- **用户想用自己的数据画某书图版式**：`plot_book_figure('图9.12', data='my.csv', out=...)`；若列名不是默认的 `x`/`y`，显式传入对应列参数（`x='logFC', y='padj'` 等，见 `references/data-recommendation-guide.md` 第 5 节签名表）。
- **按配方函数名或任意图型名直接画**：用 `sci_plot.plot_recipe('volcano_plot', data=..., x=..., y=..., out=...)`，或 CLI `recipe --query volcano_plot`。全部 170 个配方函数签名与对应书图见 `references/recipes-catalog.md`。

---

## 能力 2：给定数据 → 推荐可画的各类图 + 配色 → 真正画出来

用户上传 CSV / TSV / Excel / JSON 表格（或直接给 DataFrame / 列表数据）问“这数据能画什么图”“帮我画合适的图”“根据这份数据出几张图”时执行此工作流。

### 标准流程

1. **读取并画像**：`sci_plot.profile_data(data)` 识别每列类型、唯一值、极值与语义，识别 16+ 种结构模式（差异火山表、GWAS、森林/HR 表、生存随访表、配对测量、0/1 集合归属列、桑基/网络边表、层级列、三元比例、宽表达矩阵、普通分组分布与连续 XY 等）。
2. **生成推荐方案**：每项包含图型（`recipe_id` + 中文名）、推荐理由、列映射、配色方案（hex + 理由 + CNS 出处）、对应书图参考与统计注意事项。
3. **实画出图并生成报告**：`sci_plot.suggest_and_plot(...)` 将推荐结果**真正渲染为 PDF + PNG**（自动跳过在用户数据上不成立的候选并按分数回退补位；统计上真正合适的图少于 `top_k` 时**宁缺毋滥，绝不强行画不恰当的图**），并写出 `recommendation_report.md` 与 `recommendation_report.json`（含全部其它可选图型清单和一键调用参数）。
4. **交付与展示**：向用户展示画好的 PNG 图片（**在豆包环境中通过 `<RichMediaCard>` 展示生成的 PNG 文件绝对路径**；其它 Agent 环境按其图片交付规范展示），并用清晰列表总结：每张图推荐画什么、列是怎么对应的、配色用了哪套色卡（hex）以及要注意的统计前提；把 PDF 和 Markdown 报告路径告知用户方便下载与二次编辑。

### 代码与命令

```python
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from sci_plot import suggest_plots, suggest_and_plot

# A. 一步到位：推荐 + 配色 + 实画出图 + 报告（默认工作流）
rep = suggest_and_plot(
    "用户数据.xlsx",                # 支持路径、DataFrame 或 dict；Excel 多表时用 sheet 参数
    out_dir="/path/to/suggest_out",
    top_k=6,                        # 最多实画几张
    palette=None,                   # 用户指定色板时填 'NPG' / 'CNS01' / hex列表；None 为智能逐图配色
    colorblind_safe=False,          # True 时优先色盲安全配色（如 Okabe-Ito）
    prefer=None,                    # 用户偏好方向提示，如 '分布比较'、'聚类热图'、'生存'
)
for item in rep["rendered_plots"]:
    print(item["title_zh"], item["column_mapping"], item["palette"]["colors_hex"], item["files"])
# rep['report_markdown'] 与 rep['report_json'] 为报告路径

# B. 用户明确说“先别画，只告诉我能画哪些图”时，只推荐不实画：
plans = suggest_plots("用户数据.csv", top_k=10)
```

```bash
python "<SKILL_DIR>/scripts/sci_plot_cli.py" suggest --data 用户数据.xlsx --sheet 0 --out ./suggest_out --top-k 6
python "<SKILL_DIR>/scripts/sci_plot_cli.py" suggest --data 数据.csv --colorblind-safe --prefer "分布与聚类"
```

### 重要边界规则（必须遵守）

- **尊重用户的明确指定**：如果用户已经明确说了“用 A 列对 B 列画小提琴图，按 C 分组”，直接用 `plot_recipe` 按指定列参数画（见 `references/data-recommendation-guide.md` 第 5 节参数名表），不要拿自动推荐替换用户指定图型。
- **遵守统计禁忌**：推荐引擎已内置保护（例如绝不拿“死亡状态”去对生存时间做 t 检验；不拿置信区间上下限做 PCA），向用户解释推荐理由时也应如实说明统计前提，不把关联说成因果、不把描述性分布说成组间预后差异。
- **常见坑**：`density_plot` 分组模式传 `y=数值列, group=分组列`；`multi_volcano` 若 P 列名特殊可先确保 `padj` 列存在；韦恩图只适用于 2–3 集合，≥ 4 集合用 `upset_plot`（推荐引擎已自动分流）。

---

## 能力 3：给出颜色搭配（色板库 + 36 套 CNS 色卡 + 色盲检查）

用户问“给我推荐配色”“这几组数据用什么颜色好看”“来个 CNS 风格的色卡”“把这套色板画出来看看”时：

### Python 接口

```python
import sys
sys.path.insert(0, r"<SKILL_DIR>/scripts")
from sci_plot import palettes as P

# 1) 按分组数 + 数据类型推荐配色（返回颜色 hex、理由、色盲 ΔE 指标、出处链接等）
recs = P.recommend_palettes(n_groups=4, data_type="categorical", colorblind_safe=False, top_k=5)
# data_type 可选: 'categorical'（多组离散）、'pair'（两组对比）、'sequential'（顺序连续）、'diverging'（发散/正负）

# 2) 直接取某个色板的 n 个颜色（自动处理 CIELAB MaxMin 最优子集，n 小于色板总长时选区分度最大的组合）
hex_list = P.get_colors(4, "NPG")
cns_hex = P.get_colors(5, "cns_01")                    # 也可用别名 'CNS01'
div_hex = P.get_colors(5, "RdBu_r", kind="diverging")   # 发散色阶

# 3) 检索 36 套 CNS 顶刊色卡（支持按领域如 '肿瘤'/'免疫'，或期刊 'Nature'/'Cell' 检索）
cards = P.cns_cards(field_keyword="肿瘤")              # 不带参数返回全部 36 套
card1 = P.get_cns_card("cns_01")                      # 单套详情（qualitative/pair/diverging/sequential + citation + url）

# 4) 画色卡图（主色卡 + hex 标注 + 色盲模拟色带 + 质量指标）与 36 套总览图
fig_card = P.draw_palette_card("cns_01", n=6)
fig_gallery = P.draw_cns_gallery(n_cols=4)

# 5) 色盲模拟与色差指标（Machado 2009 模拟 + WCAG 对比度）
m = P.palette_metrics(["#E64B35", "#4DBBD5"])
cb_sim = P.simulate_colorblind(["#E64B35", "#4DBBD5"]) # 返回 deuter / protan / tritan 模拟色值
```

### CLI 命令

```bash
# 推荐 n 组配色（可加 --colorblind 只看色盲安全，--type pair/sequential/diverging）
python "<SKILL_DIR>/scripts/sci_plot_cli.py" palette --n 4 --type categorical --save-cards --out ./palette_out

# 画指定色板的详情色卡（含 hex 和色盲模拟色带）
python "<SKILL_DIR>/scripts/sci_plot_cli.py" palette --card CNS01 --out ./palette_out

# 画 36 套 CNS 色卡总览图
python "<SKILL_DIR>/scripts/sci_plot_cli.py" palette --cns-gallery --out ./palette_out

# 查询 CNS 色卡信息 / 列出全部色板
python "<SKILL_DIR>/scripts/sci_plot_cli.py" palette --cns --query Nature
python "<SKILL_DIR>/scripts/sci_plot_cli.py" palette --list --family ggsci
```

### 配色建议要点

- 画色卡图给用户看时，把 PNG 一并展示出来（比只发一串 hex 直观得多），并附上每套色卡的 hex 列表、适用图型说明、色盲友好情况以及文献出处（`citation` 和公众号原文链接）。
- **CNS 色卡说明**：`cns_01`–`cns_36` 提取自公众号「CNS摸鱼办」《高分文章配色指南》对近年 Nature / Science / Cell 论文的配色拆解，36 篇原文链接全部保存在 `palettes.json` 中（无需重新爬取网页）。
- 色板库家族说明、334 套色板分类与 **36 套 CNS 色卡完整 hex/文献/链接清单** → 查阅 `references/palettes-and-cns.md`。

---

## 可选扩展：R/ggplot2 脚本导出与 MCP 工具服务

### R/ggplot2 桥接（用户需要 R 代码或在 RStudio 里复现时）

```bash
# 导出 plot_data.csv（标准英文列名，与用户原列的映射见脚本注释）+ 自包含 .R 脚本
python "<SKILL_DIR>/scripts/sci_plot_cli.py" r-export --target box_basic --data my.csv --x Group --y Value --out ./r_bundle
python "<SKILL_DIR>/scripts/sci_plot_cli.py" r-export --target 图9.12 --out ./r_book912

# 若系统装有 Rscript，加 --run-r 直接用原生 ggplot2 生成 PDF
python "<SKILL_DIR>/scripts/sci_plot_cli.py" r-export --target volcano_plot --out ./r_vol --run-r
```

- 脚本内颜色已写成 hex 向量（不强制安装 ggsci/RColorBrewer），语法兼容 `ggplot2 >= 3.3`；`.R` 和 `.csv` 放同一文件夹后在 RStudio 点 `Source` 即可运行。
- **本机没有 `Rscript` 时自动优雅降级**：照常生成 `.R` 和 `.csv` 并给出中文提示，不报错、不影响任何 Python 功能。
- 详细支持模板清单、原书 R 包/geom 索引与版权边界说明 → 查阅 `references/r-ggplot2-bridge.md`。

### MCP 服务（可选，供支持 MCP 的客户端挂载）

`scripts/sci_plot_mcp.py` 提供 stdio MCP server（暴露书图绘制、配方绘图、数据推荐实画、配色推荐、画色卡 5 个工具）。需先 `pip install mcp`；未安装 `mcp` 包时运行它会打印安装提示并退出，不影响 Skill 其它功能。配置示例：

```json
{
  "mcpServers": {
    "sci-plot": {
      "command": "python",
      "args": ["<SKILL_DIR>/scripts/sci_plot_mcp.py"]
    }
  }
}
```

---

## 通用质量规则与参考资料索引

1. **先跑通再交付**：每次生成图后确认 PDF/PNG 文件真实存在且非 0 字节；向用户交付时展示 PNG 预览，并给出可编辑矢量 PDF（方便用户在 Adobe Illustrator 中改字排版）。
2. **不改动用户原数据**：`plot_recipe` 与 `suggest_and_plot` 内部已对用户 DataFrame 做 `.copy()` 保护；写中间汇总表（如 Top N 子集、宽转长结果）时写入输出子目录，绝不覆盖用户输入文件。
3. **复杂改图先确认方案**：用户要求调整已有图件的配色/版式且涉及多处定制时，先用 3–5 行简明列出修改要点，确认或直接按最小必要原则修改；保持用户指定的图例位置、分组顺序和坐标轴范围，不擅自删除用户指定的元素。
4. **版权与数据安全**：本 Skill 为独立编写的软件工具；不要把用户本地源书 PDF、公众号抓取 HTML 或用户未公开的实验数据上传到公开仓库或第三方网络。
5. **参考资料索引（按需读取，不要一次性全读）**：
   - `references/book-figures-index.md`：208 幅书图完整索引（图号/图题/小节/页码/recipe_id/原书 R 包与 geom），以及按图号/关键词批量调用方法。**画书图找不到图号或需定位原书页码时读**。
   - `references/recipes-catalog.md`：170 个绘图函数的参数列表、功能说明与对应书图编号。**需要手动调用或调整某个配方的具体参数名时读**。
   - `references/data-recommendation-guide.md`：数据推荐引擎识别的数据结构表、统计禁忌规则、`plot_recipe` 各图型精确列参数签名表与手动覆盖方法。**用户指定列名/图型或自动推荐不符合预期时读**。
   - `references/palettes-and-cns.md`：334 套色板家族指南、色盲 ΔE 指标解释、36 套 CNS 色卡完整 hex/pair/diverging/sequential 色阶与文献出处链接。**做配色方案或需要引用色卡来源时读**。
   - `references/r-ggplot2-bridge.md`：R 桥接工作机制、支持原生 ggplot2 模板清单、无 R 环境降级说明与版权说明。**用户要 R 代码/ggplot2 脚本或问与原书 R 代码的关系时读**。
