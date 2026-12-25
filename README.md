# sci-plot — 科研绘图与顶刊配色 Agent Skill

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue)](https://www.python.org/)
[![Matplotlib](https://img.shields.io/badge/Matplotlib-3.x-orange)](https://matplotlib.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Skill](https://img.shields.io/badge/Agent-Skill-purple)](#安装与使用)

一个面向 **AI Agent（豆包 / Claude / Cursor / Codex 等）与 Python 用户** 的科研绘图技能包：参考 **[Paper2Agent](https://github.com/jmiao24/Paper2Agent)** 的构建理念，把教材图表体系和顶刊配色方法封装成 **170 个实测可运行的 Python 绘图函数 + 数据画像推荐引擎 + 期刊色板库 + 结构化参考文档**。

## ✨ 三大核心能力

1. **覆盖教材全部 208 幅编号插图（图 3.1 – 图 10.31）**
   - 参考《R语言学术图表绘制：用 ggplot2 绘制顶级期刊图表》（闫俊安等）第 3–10 章图表体系，独立编写 Python 复现配方。
   - 支持按**图号**（如 `图9.12` / `9.12`）、**图题**或**关键词**（如 `火山图`、`生存曲线`、`森林图`）直接出图。
   - 支持换成用户自己的数据绘制对应版式（自动列映射 + 显式 `x`/`y`/`group` 指定）。
   - 默认导出 **矢量 PDF（`pdf.fonttype=42`，中文与数学公式均为可编辑文字对象，方便 AI 二次排版）+ 300 dpi PNG**。

2. **给数据 → 自动推荐可画的各类图并真正画出来**
   - 支持 CSV / TSV / Excel（含多 sheet）/ JSON / DataFrame。
   - 自动画像字段（数值/分类/二值/P 值/倍数变化/时间/效应量/CI 上下限/中英文列名语义）并识别 **16+ 种结构模式**：差异火山表、GWAS、森林/Cox 表、生存随访表、配对设计、集合 0/1 指示列、桑基/网络边表、层级嵌套、三元构成、宽表达矩阵、常规组间比较与连续 XY 等。
   - 为每个推荐给出：**推荐理由 + 精确列映射 + 配色方案（hex 与配色依据 + CNS 文献出处）+ 对应书图参考 + 统计注意事项**，并**实际渲染出图**、输出 `recommendation_report.md` 与 `recommendation_report.json`（附全部其它可选图型及一键调用参数）。
   - 内置统计底线规则：例如**绝不拿死亡状态去对生存时间做 t 检验**、不把置信区间上下限塞进 PCA、Top N 自动截取防标签爆炸、`P=0` 极值保护，候选图型不适用于数据时自动回退补位（宁缺毋滥）。

3. **颜色搭配与色卡工具箱**
   - **334 套官方/文献色板**：`ggsci`（NPG、AAAS、Lancet、NEJM、JAMA 等）、`RColorBrewer`（含官方 `by_n` 配色与色盲标记）、`scico`（感知均匀色板）、`MetBrewer`、`wesanderson`、`Okabe-Ito`（`colorblind`）等。
   - **36 套 CNS 文献色卡**：提取自公众号 **「CNS摸鱼办」**《高分文章配色指南》对近年 *Nature / Science / Cell* 论文配色的解析，含离散 8 色、双色 pair、5 色发散、5 色连续色阶，附完整文献出处与原文链接。
   - 按分组数与数据类型智能推荐、**CIELAB MaxMin 最优子集选色**、**Machado 2009 色盲视觉模拟**、CIE76 ΔE 色差与 WCAG 对比度指标检查，一键绘制带 hex 标注和色盲模拟色带的精美色卡。

## 🖼️ 效果预览

![CNS 36 套文献色卡总览](examples/cns_36_palette_gallery.png)

上图：36 套 CNS 顶刊论文配色总览（每套含离散色卡、双色搭配、渐变与发散色阶及文献出处）。

![精选教材图复现展示](examples/book_figures_showcase.jpg)

上图：部分教材图 Python 复现精选（火山图、多类别火山图、Kaplan-Meier 生存曲线、弦图、冲积图、曼哈顿图、聚类热图、环状热图、Mantel 相关组合图等）。

![数据智能推荐与配色示例](examples/data_recommendation_showcase.jpg)

上图：给一份包含中文列名的分组实验数据自动推荐配色并实画出的多张图（报告自动给出推荐理由、列映射与 hex 色卡）。

## 📦 仓库结构

```text
sci-plot/                         # GitHub 仓库根目录
├── README.md                     # 本说明（位于 Skill 目录之外）
├── LICENSE                       # MIT License
├── .gitignore
├── sci-plot/                     # 标准 Agent Skill 文件夹（符合 skill-creator 规范）
│   ├── SKILL.md                  # 触发描述 + 工作流指引（frontmatter 仅 name & description）
│   ├── scripts/
│   │   ├── sci_plot/             # Python 包：170 个配方、映射库、profiler、palettes、r_bridge
│   │   ├── sci_plot_cli.py       # 统一命令行入口（book / recipe / suggest / palette / info / r-export）
│   │   └── sci_plot_mcp.py       # 可选 MCP stdio 工具服务（需 pip install mcp）
│   ├── references/               # 渐进式加载参考文档（208 图索引、170 配方目录、36 色卡、推荐指南、R 桥接）
│   └── assets/data/              # 书图映射 JSON、334+ 色板 JSON、Whittaker 多边形数据
└── examples/                     # 精选渲染效果图、36 色卡总览与示例推荐报告
```

## 🚀 安装与使用

### 方式一：作为 Agent Skill 安装（推荐）

将仓库里的 **`sci-plot/` 子文件夹**复制到对应 Agent 的用户技能目录（例如豆包的 `.../agent_mode/workspace/.user_skills/sci-plot` 或 Claude/Codex 的 skills 目录），确保目录名为 `sci-plot` 且 `SKILL.md` 直接位于其下（不要多套一层 `sci-plot/sci-plot`）。

确认 Python 依赖（大多数环境已自带）：

```bash
pip install numpy pandas matplotlib scipy openpyxl
```

之后在对话中直接说：
- “画图9.12 和 图7.8，用 CNS01 配色”
- “帮我画一份火山图、冲积图和 Kaplan-Meier 生存曲线”
- “这份 Excel 数据能画什么图？帮我推荐几张并画出来”
- “给我推荐 4 组 Nature 风格的配色，并画色卡看看”

### 方式二：命令行 CLI 直接使用

```bash
# 查看 208 图清单
python sci-plot/scripts/sci_plot_cli.py book --list

# 按图号/关键词绘图
python sci-plot/scripts/sci_plot_cli.py book --query 9.12 图7.9 --out ./out --palette NPG

# 给定数据自动推荐并实画出图
python sci-plot/scripts/sci_plot_cli.py suggest --data your_data.csv --out ./suggest_out --top-k 6

# 配色推荐与色卡绘制
python sci-plot/scripts/sci_plot_cli.py palette --n 4 --type categorical --save-cards --out ./cards
python sci-plot/scripts/sci_plot_cli.py palette --card CNS01 --out ./cards
python sci-plot/scripts/sci_plot_cli.py palette --cns-gallery --out ./cards

# 导出 R / ggplot2 脚本（若有 Rscript 可加 --run-r 直接运行）
python sci-plot/scripts/sci_plot_cli.py r-export --target box_basic --data your_data.csv --x group --y value --out ./r_out
```

### 方式三：Python API 调用

```python
import sys
sys.path.insert(0, r"<path-to>/sci-plot/scripts")  # 指向包含 sci_plot 包的 scripts 目录
import sci_plot

# 1. 书图绘制
sci_plot.plot_book_figure("图9.12", out="./fig9_12")

# 2. 数据推荐 + 实画出图
rep = sci_plot.suggest_and_plot("your_data.xlsx", out_dir="./suggest", top_k=6)

# 3. 配色推荐与色卡图
recs = sci_plot.palettes.recommend_palettes(n_groups=4, data_type="categorical")
```

### 方式四：MCP 服务（可选）

```bash
pip install mcp
```

在 MCP 客户端配置中加入：

```json
{
  "mcpServers": {
    "sci-plot": {
      "command": "python",
      "args": ["<绝对路径>/sci-plot/scripts/sci_plot_mcp.py"]
    }
  }
}
```

## 🎨 R / ggplot2 桥接说明

本项目的**主绘图引擎是 Python**（因此在只有 Python、没有 R 的电脑上也能稳定画出全部 208 图并支持任意用户数据列映射）。

如果你希望在 **RStudio / ggplot2** 中运行原生 ggplot2 代码：
- 使用 `r-export`（或 `sci_plot.r_bridge`）导出 `plot_data.csv`（已统一成模板友好的英文标准列名）和干净的 `.R` 脚本；
- `.R` 脚本内颜色直接内嵌 hex 向量、语法兼容 `ggplot2 >= 3.3`，在 RStudio 中打开点 `Source` 即可运行；
- 若系统已安装 R 并加入 PATH，加 `--run-r` 可一键在本机调用 `Rscript` 输出原生 ggplot2 PDF；
- 若系统没有 R，会自动跳过执行并保留全部文件，不影响任何 Python 功能。

## 📖 关于教材与色卡来源及版权

- 本书图体系参考自 **闫俊安等《R语言学术图表绘制：用 ggplot2 绘制顶级期刊图表》**（第 3–10 章）。本项目中的 Python 绘图代码为**独立实现**，仓库内**不包含**原书 PDF、原书截图或整段原书文字代码；`references/book-figures-index.md` 仅记录图号、图题、页码、R 包名和 `geom_*` 名称等事实性索引以便对照阅读原书。
- 36 套 CNS 色卡的 hex 颜色组合整理自公开配色科普文章（公众号「CNS摸鱼办」），每套均附原始文献引用与推文链接，仅作学习交流，颜色组合本身不构成受著作权保护的表达。仓库内不包含抓取的公众号网页 HTML 或原始配图。

## License

MIT © 2026 choushanyuan
