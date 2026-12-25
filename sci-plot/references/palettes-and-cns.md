# 颜色搭配指南与 36 套 CNS 顶刊文献色卡

## 目录

- 1. 配色基本原则与推荐工作流
- 2. 色板库家族与规模（334 套官方/文献色板）
- 3. 色盲模拟与可访问性指标
- 4. CNS 顶刊配色指南 36 套色卡全表（含出处与链接）

## 1. 配色基本原则与推荐工作流

- **离散分类数据（2–12 组）**：优先选顶刊期刊离散色板（NPG、AAAS、Lancet、NEJM）或 RColorBrewer 定性色板（Set1/Set2/Dark2/Paired），或下方 36 套 CNS 色卡的 `qualitative` 8 色。当分组数 `n` 小于色板总色数时，`common.get_qualitative_colors` 会自动执行 **CIELAB 空间 MaxMin 色距最大化选色**，挑出彼此最不容易混淆的 `n` 个颜色。
- **两组对比（实验组 vs 对照组）**：优先高对比冷暖双色（如 AAAS 靛蓝 `#3B4992` + 正红 `#EE0000`、Okabe-Ito 蓝 `#0072B2` + 橙 `#D55E00`、NPG 珊瑚红 `#E64B35` + 青 `#4DBBD5`）。避免红绿直接成对（红绿色盲极难区分）。
- **连续数值映射（表达量、密度、相关系数等）**：单向量纲用顺序色阶（如 `scico_batlow`、`Blues`、`viridis`）；有中性零点或正负方向（如相关系数 r、log2FC、Z-score）必须用**以 0 为中点的发散色阶**（首选经典红蓝 `RdBu_r` 或色盲安全的 `scico_vik`，切忌 rainbow 彩虹色阶造成视觉伪边界）。
- **细线条/折线图**：避免白底上对比度低的浅黄、浅粉；推荐 `Dark2`（深暗高饱和线色）或 NPG 深色系。
- **火山图 / 差异上下调**：默认沿用 Up=`#E64B35`（红）、Down=`#3C5488`（蓝）、NS=`#BFBFBF`（灰）的语义配色，组间重叠信息一目了然。

### Python 调用速查

```python
import sys; sys.path.insert(0, r'<skill_dir>/scripts')
from sci_plot import palettes as P

P.list_palettes(family='ggsci')                      # 列出某家族所有色板
P.get_colors(4, 'NPG')                              # 取 4 个 hex 离散色
P.get_colors(5, 'RdBu_r', kind='diverging')          # 取发散色阶
P.cns_cards(field_keyword='肿瘤')                    # 按领域/期刊检索 36 套 CNS 色卡
P.get_cns_card('cns_01')                             # 按 id 获取单套 CNS 卡详情
P.recommend_palettes(n_groups=4, data_type='categorical', colorblind_safe=False, top_k=5)
P.palette_metrics(['#E64B35', '#4DBBD5'])            # 返回 ΔE、色盲模拟最小 ΔE、对比度
P.simulate_colorblind(['#E64B35', '#4DBBD5'])        # Machado 2009 色盲视觉模拟
fig = P.draw_palette_card('cns_01', n=6)             # 画色卡（含 hex、色盲模拟带、出处）
fig = P.draw_cns_gallery(n_cols=4)                   # 画 36 套 CNS 色卡总览大图
```

### CLI 速查

```bash
python scripts/sci_plot_cli.py palette --n 4 --type categorical --save-cards --out ./cards
python scripts/sci_plot_cli.py palette --n 6 --colorblind --type categorical
python scripts/sci_plot_cli.py palette --card CNS01 --out ./cards
python scripts/sci_plot_cli.py palette --cns-gallery --out ./cards
python scripts/sci_plot_cli.py palette --cns --query Nature
python scripts/sci_plot_cli.py palette --list --family RColorBrewer
```

## 2. 色板库家族与规模

| 色板家族 family | 数量 | 内容与适用场景 |
|---|---|---|
| `ggsci` | 113 | 期刊官方主题色板：`ggsci_npg`（Nature）、`ggsci_aaas`（Science）、`ggsci_lancet`（柳叶刀）、`ggsci_nejm`（新英格兰）、`ggsci_jama`（JAMA）及 COSMIC 等 |
| `RColorBrewer` | 35 | 经典地图与统计色板：定性 Set1/Set2/Set3/Dark2/Paired、发散 RdBu/RdYlBu/Spectral、顺序 Blues/YlGnBu 等，含官方 `by_n` 分档配色与色盲友好标记 |
| `scico` | 60 | Crameri 科学均匀感知色板：`scico_batlow` 顺序、`scico_vik` / `scico_roma` 发散、分类 `scico_cat_*`；感知均匀、对色盲与黑白打印友好 |
| `MetBrewer` | 56 | 大都会博物馆艺术油画配色（如 Hiroshige、VanGogh1、Monet、Hokusai 等），适合海报、展示图与柔和多组分类 |
| `wesanderson` | 24 | Wes Anderson 电影色彩美学色板，色调柔和、故事感强 |
| `extra` | 10 | 含 `okabe_ito`（别名 `colorblind`）、Paul Tol 色盲安全色板等无障碍首选色板 |
| `cns_guides` | 36 | 来自公众号「CNS摸鱼办」对 Nature / Science / Cell 近年高分文章配色的解析（详见第 4 节） |
| `ggplot_hue` | 默认色轮 | ggplot2 默认 HCL 等亮度色轮（`ggplot_hue`），支持按任意 n 生成 |

## 3. 色盲模拟与可访问性指标

`palette_metrics(colors)` 返回以下量化指标（均可在推荐结果和色卡图上直接展示）：

- `min_pairwise_deltaE`：正常色觉下最小两两 CIE76 ΔE，越大越易区分（> 25 较安全，> 50 很鲜明）。
- `colorblind_min_deltaE`：对 deuteranopia（绿色盲）、protanopia（红色盲）、tritanopia（蓝色盲）三种视觉缺陷用 Machado 2009 linear-RGB 矩阵模拟后计算的最小两两 ΔE；若 ≥ 15 通常判为色盲友好。
- `white_bg_contrast_min`：最低 WCAG 相对亮度对比度（白底下细线/细字建议 ≥ 3.0，正文文字 ≥ 4.5）。
- `colorblind_friendly`：综合上述阈值的布尔判定。

## 4. CNS 顶刊配色指南 36 套色卡全表

以下 36 套色卡均来源于公众号 **「CNS摸鱼办」** 的《高分文章配色指南》系列推文对近年 *Nature / Science / Cell* 论文配色的拆解。每套色卡提供：
- **discrete（qualitative，8 色）**：从原图离散色提取并经 Lab 空间补色优化的 8 色离散序列（分组散点、箱线、条形、PCA 等直接取前 n 色或用 `get_colors(n, 'cns_XX')` 最优选色）；
- **双色（pair）**：文献原图核心双色对比；
- **发散色（diverging，5 色）**：适合热图、Z-score；
- **连续色（sequential，5 色）**：适合渐变密度或连续数值填充；
- **文献 citation 与公众号原文 URL**：方便写图注时注明配色灵感来源，或到原文查看完整案例。

> 快速调用示例：`P.get_colors(4, 'cns_01')` 取 `cns_01` 的 4 个最优离散色；`P.get_colors(5, 'cns_01', kind='diverging')` 取它的 5 色发散色。在绘图函数 `palette=` 参数里直接传 `'cns_01'`（或别名 `'CNS01'`）即可。

### 1. cns_01｜配色指南 1｜免疫 / T细胞耗竭（Nature (2025)）

- **研究领域**：免疫 / T细胞耗竭
- **风格特点**：蓝-粉柔和双色 + 薰衣草紫点缀，适合正负Z-score热图与多时间点分组
- **推荐用于**：热图, 气泡矩阵, 组间条形图, PCA, 山脊图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#3360A7` `#E284A6` `#8BC5D8` `#7E589E` `#7BBC8D` `#E2AC48` `#B27B7E` `#9B8580`
- **pair 双色**：`#5393C6` `#E390B0`
- **diverging 5 色**：`#2F5E8D` `#7890B2` `#FFFFFF` `#E992B1` `#D7588C`
- **sequential 5 色**：`#002B62` `#4A536C` `#7E7D78` `#B9AB6D` `#F9E03A`
- **文献出处**：[1] Wang, Y. et al. Proteotoxic stress response drives T cell exhaustion and immune evasion. Nature 647, 1025–1035 (2025).
- **公众号原文**：https://mp.weixin.qq.com/s/raoYzuNNWZaZzS8Ay1jrqA（CNS摸鱼办《【高分文章 配色指南】1》）

### 2. cns_02｜配色指南 2｜免疫 / CAR-T细胞治疗（Cell (2026)）

- **研究领域**：免疫 / CAR-T细胞治疗
- **风格特点**：正红-深蓝-柔粉对比鲜明，适合多组时间动态曲线与流式/密度分布
- **推荐用于**：折线置信带, 山脊密度, 点柱叠加, 流式密度 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#C32D38` `#2B6CB0` `#755DA7` `#EF8354` `#67B965` `#EA8F98` `#62A2D2` `#A095C0`
- **pair 双色**：`#3B75AF` `#D64A53`
- **diverging 5 色**：`#2B6CB0` `#7E9ACA` `#FFFFFF` `#E98B88` `#D34C52`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Bjelajac, J. R. et al. Cell-autonomous control of CAR signaling and receptor shedding via ADAM17-mediated proteolysis. Cell 189(13), 3883–3902.e23 (2026).
- **公众号原文**：https://mp.weixin.qq.com/s/PcpfBBbrXjaQdiuf8qUaAg（CNS摸鱼办《【高分文章 配色指南】2》）

### 3. cns_03｜配色指南 3｜肿瘤免疫 / CRISPR筛选（Cancer Cell (2024)）

- **研究领域**：肿瘤免疫 / CRISPR筛选
- **风格特点**：紫-青互补双色，两组处理对照辨识度极高，适配生存曲线与柱状差异展示
- **推荐用于**：两组比较箱线/小提琴, 生存曲线, 条形误差棒, 热图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#73459F` `#009091` `#EB9242` `#B0517D` `#2D4C82` `#84C8C9` `#B99FCE` `#F0BB6F`
- **pair 双色**：`#009091` `#73459F`
- **diverging 5 色**：`#4E6B97` `#899AB9` `#FFFFFF` `#F8B680` `#EB9242`
- **sequential 5 色**：`#3F1268` `#A79FCA` `#F8F5F1` `#F1A242` `#8D4307`
- **文献出处**：[1] Lin, C. P. et al. Multimodal stimulation screens reveal unique and shared genes limiting T cell fitness. Cancer Cell 42(4), 623–645.e10 (2024).
- **公众号原文**：https://mp.weixin.qq.com/s/kM3oWrom22vBmMi54prb-w（CNS摸鱼办《【高分文章 配色指南】3》）

### 4. cns_04｜配色指南 4｜单细胞 / 骨转移生态位（Cell (2025)）

- **研究领域**：单细胞 / 骨转移生态位
- **风格特点**：20+低饱和粉彩细胞色，色相分布均匀、大面积铺色不刺眼，适合细胞类型众多的嵌入图
- **推荐用于**：UMAP/tSNE多分类, 空间坐标散点, 比例堆叠, 点图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#E77F80` `#306DB0` `#79A778` `#9569C0` `#E5B85C` `#3E9084` `#ECA4D4` `#90A8E6`
- **pair 双色**：`#306DB0` `#E77F80`
- **diverging 5 色**：`#306DB0` `#7F9BCA` `#FFFFFF` `#EB8D87` `#D65051`
- **sequential 5 色**：`#471365` `#375A8C` `#20928C` `#58C765` `#ECE51B`
- **文献出处**：[1] Han, Y. et al. Tumors hijack macrophages for iron supply to promote bone metastasis and anemia. Cell 188(22), 6335–6354.e26 (2025).
- **公众号原文**：https://mp.weixin.qq.com/s/GbR4bmHyZN1tPttQbeX78A（CNS摸鱼办《【高分文章 配色指南】4》）

### 5. cns_05｜配色指南 5｜衰老代谢 / 多组学（iMeta (2025)）

- **研究领域**：衰老代谢 / 多组学
- **风格特点**：青绿-珊瑚上下调对比，辅以高辨识多色相组织色与红蓝模块色
- **推荐用于**：上下调条形图, 环形/径向柱, 富集网络, 模块热图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#248888` `#EA6F71` `#345F82` `#E9DA65` `#D973A3` `#80A6D3` `#A1CB9D` `#989A79`
- **pair 双色**：`#248888` `#EA6F71`
- **diverging 5 色**：`#345F82` `#7991AA` `#FFFFFF` `#F7A09E` `#EA6F71`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Zhang, F. et al. Integrative cross-tissue analysis unveils complement-immunoglobulin augmentation and dysbiosis-related fatty acid metabolic remodeling during mammalian aging. iMeta 4(3), e70027 (2025).
- **公众号原文**：https://mp.weixin.qq.com/s/4g26H-N7Lf7FHBbumNmQFQ（CNS摸鱼办《【高分文章 配色指南】5》）

### 6. cns_06｜配色指南 6｜神经科学 / 多巴胺与乙酰胆碱（Nature (2023)）

- **研究领域**：神经科学 / 多巴胺与乙酰胆碱
- **风格特点**：青绿-藕紫双主色配浅蓝/浅粉丝带，低饱和冷调，适合叠加多条生理信号轨迹
- **推荐用于**：时间轨迹曲线, 光电生理trace, 区间带, 分组柱 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#3ABAAA` `#B07AA1` `#4D6CB4` `#9BD8A6` `#6DB7C9` `#969AAF` `#668B99` `#8FA9AA`
- **pair 双色**：`#44BD9D` `#B96A8C`
- **diverging 5 色**：`#433B97` `#8577BA` `#FFFFFF` `#88D1C6` `#3ABAAA`
- **sequential 5 色**：`#06051A` `#5C167F` `#BA3878` `#FB835F` `#FCF0B2`
- **文献出处**：[1] Chantranupong, L. et al. Dopamine and glutamate regulate striatal acetylcholine in decision-making. Nature 621(7979), 577-585 (2023).
- **公众号原文**：https://mp.weixin.qq.com/s/oWVzM-3iyWYUiIqNsvBiKA（CNS摸鱼办《【高分文章 配色指南】6》）

### 7. cns_07｜配色指南 7｜空间转录组 / 阿尔茨海默Aβ（空间转录组专题 (Nature)）

- **研究领域**：空间转录组 / 阿尔茨海默Aβ
- **风格特点**：玫粉-灰紫-浅蓝柔和轨迹色 + 经典红蓝火山色；注：该帖正文末尾文献号引用与配图主题不一致，配图实为阿尔茨海默空间组学研究
- **推荐用于**：火山图, UpSet交集, LOESS轨迹, 富集棒棒糖 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#E17FB7` `#F5A95A` `#6ABD46` `#6699CC` `#B37BD5` `#F67469` `#20B3AA` `#B19892`
- **pair 双色**：`#6699CC` `#E17FB7`
- **diverging 5 色**：`#3F77B7` `#86A2CF` `#FFFFFF` `#F37D70` `#DC2B31`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Chantranupong L, Beron C C, Zimmer J A, et al. Dopamine and glutamate regulate striatal acetylcholine in decision-making[J]. Nature, 2023, 621(7979): 577-585.
- **公众号原文**：https://mp.weixin.qq.com/s/odIN0Yr6BZ6qK7tVH7_THA（CNS摸鱼办《【高分文章 配色指南】7》）

### 8. cns_08｜配色指南 8｜肠道氧化还原 / 多组学机制（STTT (2025)）

- **研究领域**：肠道氧化还原 / 多组学机制
- **风格特点**：经典蓝-白-红相关性发散色，辅以灰蓝/淡紫中性色，严谨清爽
- **推荐用于**：相关性热图, 重复一致性散点, 堆叠条, 机制示意 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#5277C8` `#D07B81` `#769F92` `#D5BD7A` `#908FBF` `#B43F47` `#ABBBD3` `#B890A4`
- **pair 双色**：`#55688D` `#B43F47`
- **diverging 5 色**：`#5278C4` `#91A3D8` `#FFFFFF` `#EE7E79` `#D6303D`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Xiao X, Hu M, Gao L, et al. Low-input redoxomics facilitates global identification of metabolic regulators of oxidative stress in the gut[J]. Signal Transduction and Targeted Therapy, 2025, 10: 8.
- **公众号原文**：https://mp.weixin.qq.com/s/-F6n2dzfKy-rxhcKVHwCLA（CNS摸鱼办《【高分文章 配色指南】8》）

### 9. cns_09｜配色指南 9｜发育生物学 / 脑类器官五年图谱（Nature (2026)）

- **研究领域**：发育生物学 / 脑类器官五年图谱
- **风格特点**：紫-橙暖冷发散气泡色 + 灰蓝/蓝紫/烟粉三类对比色，适合长时程发育阶段比较
- **推荐用于**：气泡热图, 多分类UMAP, 分组柱/箱线, 发育时间序列 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#70A7CB` `#EEA563` `#59B363` `#DE6EA6` `#C894DA` `#EA8691` `#BC9086` `#A19990`
- **pair 双色**：`#70A7CB` `#EA8691`
- **diverging 5 色**：`#6A3D9A` `#9D7BBC` `#FFFFFF` `#F9BD72` `#EB9D23`
- **sequential 5 色**：`#974907` `#F7AC52` `#F4F4F6` `#9D94C2` `#380B5C`
- **文献出处**：[1] Faravelli I, Antón-Bolaños N, Wu A, et al. Human brain organoids record the passage of time over multiple years[J]. Nature, 2026, 657: 713-723.
- **公众号原文**：https://mp.weixin.qq.com/s/CHPuk2Zx1eXDfuC5CCWIyw（CNS摸鱼办《【高分文章 配色指南】9》）

### 10. cns_10｜配色指南 10｜肿瘤转移 / 结直肠癌单细胞与空间（Nature (2025)）

- **研究领域**：肿瘤转移 / 结直肠癌单细胞与空间
- **风格特点**：深海军蓝、紫、洋红、正红、青、绿等高饱和深色组合，密集热图与20+亚型边界清晰
- **推荐用于**：高区分度细胞亚型, 空间聚类热图, 比例堆叠条, 临床亚组对比 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#223760` `#8C3A81` `#E01A34` `#E0A03D` `#018A42` `#0070A8` `#D45597` `#5A8F29`
- **pair 双色**：`#0070A8` `#E01A34`
- **diverging 5 色**：`#0070A8` `#749DC5` `#FFFFFF` `#F3926C` `#DE5A25`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Moorman A, Benitez E K, Cambuli F, et al. Progressive plasticity during colorectal cancer metastasis[J]. Nature, 2025, 637(8047): 947-954.
- **公众号原文**：https://mp.weixin.qq.com/s/qNaptn99s8AXJ-_dWolorg（CNS摸鱼办《【高分文章 配色指南】10》）

### 11. cns_11｜配色指南 11｜肿瘤微环境 / CAF与激酶谱（Nature (2025)）

- **研究领域**：肿瘤微环境 / CAF与激酶谱
- **风格特点**：紫红-青绿-芥末金-珊瑚四主色，兼具学术感与活力，适合树状分支与多类别占比
- **推荐用于**：剂量反应曲线, 系统发育树/径向树, 环形扇形图, 多类堆叠 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#8E3B62` `#2F7E7A` `#B5A044` `#BD5D61` `#6385B5` `#7CC284` `#AE79C1` `#B398A4`
- **pair 双色**：`#2F7E7A` `#BD5D61`
- **diverging 5 色**：`#2F4E60` `#718592` `#FFFFFF` `#C76D63` `#9D1C20`
- **sequential 5 色**：`#471365` `#375A8C` `#20928C` `#58C765` `#ECE51B`
- **文献出处**：[1] Heide J, Bilecz A J, Patnaik S, et al. NNMT inhibition in cancer-associated fibroblasts restores antitumour immunity[J]. Nature, 2025, 645(8082): 1051-1059.
- **公众号原文**：https://mp.weixin.qq.com/s/cKXRFKV3sjVrSekXy2HhUg（CNS摸鱼办《【高分文章 配色指南】11》）

### 12. cns_12｜配色指南 12｜消化道肿瘤 / 胃黏膜肠化生（Nature (2024)）

- **研究领域**：消化道肿瘤 / 胃黏膜肠化生
- **风格特点**：灰粉-藕紫-灰绿三层环色 + 蓝黄对比，气质温和沉稳，适合解剖/组织层级图
- **推荐用于**：多层环图/旭日, 气泡点图, 组织病理配色, 箱线图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#BE8081` `#83628F` `#578777` `#D6B84C` `#E0795F` `#D8ADC7` `#B08C73` `#88664E`
- **pair 双色**：`#83628F` `#578777`
- **diverging 5 色**：`#276A8A` `#7599B0` `#FFFFFF` `#F0A692` `#E0795F`
- **sequential 5 色**：`#974907` `#F7AC52` `#F4F4F6` `#9D94C2` `#380B5C`
- **文献出处**：[1] Oliver A J, Huang N, Bartolome-Casado R, et al. Single-cell integration reveals metaplasia in inflammatory gut diseases[J]. Nature, 2024, 635(8039): 699-707.
- **公众号原文**：https://mp.weixin.qq.com/s/9M141BMvA2lkhGiZOV-2xA（CNS摸鱼办《【高分文章 配色指南】12》）

### 13. cns_13｜配色指南 13｜发育 / 人胚胎毛囊皮肤类器官（Nature (2020)）

- **研究领域**：发育 / 人胚胎毛囊皮肤类器官
- **风格特点**：藏青-深炭黑-青蓝-珊瑚-芥末深色系高对比骨架，多组堆叠久看不腻
- **推荐用于**：多阶段堆叠条, 表达热图, 分组条形, 深色强调 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#222855` `#2792AE` `#E5717F` `#F1AC44` `#288F45` `#7CC7CB` `#812748` `#8898A5`
- **pair 双色**：`#2792AE` `#E5717F`
- **diverging 5 色**：`#2792AE` `#7EB5C9` `#FFFFFF` `#F2A1A8` `#E5717F`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Lee J, Rabbani C C, Gao H, et al. Hair-bearing human skin generated entirely from pluripotent stem cells[J]. Nature, 2020, 582(7812): 399-404.
- **公众号原文**：https://mp.weixin.qq.com/s/8MprAq0vM0jcdK2XiHspig（CNS摸鱼办《【高分文章 配色指南】13》）

### 14. cns_14｜配色指南 14｜黑色素瘤 / 单细胞RCN生态（Cancer Discovery (2022)）

- **研究领域**：黑色素瘤 / 单细胞RCN生态
- **风格特点**：深紫罗兰主色 + 青蓝/玫粉/薄荷强调色，适合突出特定细胞群与患者异质性
- **推荐用于**：单群高亮UMAP, 渐变表达热图, 小饼图矩阵, 分组箱线 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#5F2F92` `#1778A3` `#ED1B72` `#2CA292` `#E87153` `#9BCB3C` `#7A6FC9` `#C38F2C`
- **pair 双色**：`#5F2F92` `#2CA292`
- **diverging 5 色**：`#1778A3` `#76A3C1` `#FFFFFF` `#DB746B` `#BA202A`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Nirmal J A, Maliga Z, Vallius T, et al. The Spatial Landscape of Progression and Immunoediting in Primary Melanoma at Single-Cell Resolution[J]. Cancer Discovery, 2022, 12(6): 1518-1541.
- **公众号原文**：https://mp.weixin.qq.com/s/UkYy8KowBJ1fq1AhAWlZQw（CNS摸鱼办《【高分文章 配色指南】14》）

### 15. cns_15｜配色指南 15｜食管癌 / Treg免疫抑制（Molecular Cancer (2025)）

- **研究领域**：食管癌 / Treg免疫抑制
- **风格特点**：正蓝-草绿-橙黄-砖红-深紫经典五色 + 蓝白红发散，适合多组并列显著性比较
- **推荐用于**：多组箱线(5组), 免疫比例堆叠, marker点图, 相关热图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#E64B34` `#4CBAD4` `#04A087` `#3C5487` `#F49B80` `#8591B4` `#81B6AD` `#A4815D`
- **pair 双色**：`#3C5487` `#E64B34`
- **diverging 5 色**：`#3C5487` `#7E89AE` `#FFFFFF` `#F98B74` `#E64B34`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Wu H X, Chen Y K, Wang Y N, et al. Dissecting small cell carcinoma of the esophagus ecosystem by single-cell transcriptomic analysis[J]. Molecular Cancer, 2025, 24(1): 142.
- **公众号原文**：https://mp.weixin.qq.com/s/4QIW29IMwpV_4codDVcMrA（CNS摸鱼办《【高分文章 配色指南】15》）

### 16. cns_16｜配色指南 16｜胆管癌 / 髓系免疫与生存（J Hematol Oncol (2025)）

- **研究领域**：胆管癌 / 髓系免疫与生存
- **风格特点**：白→玫红→深红顺序表达色 + 红蓝生存曲线对比，明快干净，适合marker强度展示
- **推荐用于**：红白顺序热图, 生存KM曲线, 彩色小饼图, 梯度UMAP | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#3578AB` `#DE3C3A` `#F57D32` `#76B046` `#5A358D` `#96C3D6` `#F6C54D` `#E97883`
- **pair 双色**：`#3578AB` `#DE3C3A`
- **diverging 5 色**：`#3578AB` `#80A3C7` `#FFFFFF` `#F38477` `#DE3C3A`
- **sequential 5 色**：`#FFEDE5` `#FCB296` `#FA6648` `#CE1A1E` `#75030F`
- **文献出处**：[1] Lu C, Wang X, Liu E, et al. Deciphering cholangiocarcinoma heterogeneity and specific progenitor cell niche of extrahepatic cholangiocarcinoma at single-cell resolution[J]. Journal of Hematology & Oncology, 2025, 18(1): 66.
- **公众号原文**：https://mp.weixin.qq.com/s/SahybkVTnM3Bv1pi3lrfdg（CNS摸鱼办《【高分文章 配色指南】16》）

### 17. cns_17｜配色指南 17｜B细胞发育 / 肠道免疫（iMeta (2025)）

- **研究领域**：B细胞发育 / 肠道免疫
- **风格特点**：高饱和多色相发育阶段色轮 + 深紫灰/浅紫配对色，兼顾多类区分与成对对照
- **推荐用于**：多阶段分类(15+色), 环状弦图, 配对柱/小提琴, 组织气泡图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#D5221E` `#E5A215` `#40966F` `#3A7CC3` `#7E57C2` `#E66067` `#75C669` `#DB7127`
- **pair 双色**：`#7869AE` `#8195AD`
- **diverging 5 色**：`#465590` `#848AB4` `#FFFFFF` `#EF7964` `#D5221E`
- **sequential 5 色**：`#13266F` `#216AAD` `#46B8C3` `#C2E7B4` `#FBFDD0`
- **文献出处**：[1] Shen J, Liang W, Zhao R, et al. Cross-tissue multi-omics analyses reveal the gut microbiota&#39;s absence impacts organ morphology, immune homeostasis, bile acid and lipid metabolism[J]. iMeta, 2025, 4(1): e272.
- **公众号原文**：https://mp.weixin.qq.com/s/hjMbUyMWkKkpodDuV21Caw（CNS摸鱼办《【高分文章 配色指南】17》）

### 18. cns_18｜配色指南 18｜肺癌 / 免疫细胞图谱（STTT (2022)）

- **研究领域**：肺癌 / 免疫细胞图谱
- **风格特点**：白→浅粉→绯红粉红单色热图色阶 + 黄绿/青/洋红/紫高亮分类色
- **推荐用于**：大规模marker热图, 免疫细胞堆积条, 明亮UMAP, 流程示意 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#487DBD` `#45A094` `#F37B22` `#E9756A` `#E8AC43` `#6AA124` `#8E44AD` `#9C6F72`
- **pair 双色**：`#487DBD` `#E9756A`
- **diverging 5 色**：`#3A76B4` `#84A1CD` `#FFFFFF` `#F7806A` `#E13126`
- **sequential 5 色**：`#F1EDF5` `#D1B1D6` `#E060AD` `#D0145A` `#720027`
- **文献出处**：[1] Wang C, Yu Q, Song T, et al. The heterogeneous immune landscape between lung adenocarcinoma and squamous carcinoma revealed by single-cell RNA sequencing[J]. Signal Transduction and Targeted Therapy, 2022, 7(1): 289.
- **公众号原文**：https://mp.weixin.qq.com/s/t_dCzbKcbA1xmUaQZtwRpA（CNS摸鱼办《【高分文章 配色指南】18》）

### 19. cns_19｜配色指南 19｜神经科学 / 人鼠脑细胞图谱（Cell (2023)）

- **研究领域**：神经科学 / 人鼠脑细胞图谱
- **风格特点**：品红-深紫-靛蓝-青绿的冷暖交织多色 + magma式紫品红金热图色阶，极具CNS视觉辨识度
- **推荐用于**：跨物种热图, 轨迹表达, 脑细胞分类, 梯度点图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#974DA2` `#DD2D6D` `#377DB8` `#4DAF4A` `#E95941` `#665FA3` `#2A9D8F` `#D99B26`
- **pair 双色**：`#377DB8` `#DD2D6D`
- **diverging 5 色**：`#377DB8` `#84A6D0` `#FFFFFF` `#F9957C` `#E85D40`
- **sequential 5 色**：`#06051A` `#5C167F` `#BA3878` `#FB835F` `#FCF0B2`
- **文献出处**：[1] Li Z, Zhang M, Lee J, et al. Tracking cell-type-specific temporal dynamics in human and mouse brains[J]. Cell, 2023, 186(20): 4345-4364.e24.
- **公众号原文**：https://mp.weixin.qq.com/s/vGLjoFVzt_pp-_fY8DlQ4A（CNS摸鱼办《【高分文章 配色指南】19》）

### 20. cns_20｜配色指南 20｜空间表观多组学 / 类器官谱系疤痕（Nature Methods (2022)）

- **研究领域**：空间表观多组学 / 类器官谱系疤痕
- **风格特点**：天蓝(snATAC) vs 玫粉(snRNA)双模态专属配色，冷暖差异大且色盲可辨
- **推荐用于**：多模态配对比较, 空间spot着色, 双模态UMAP, 分组箱线 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#3086C2` `#E5689E` `#2B8982` `#F4AA51` `#8A5E9C` `#E44D43` `#DDA6B4` `#C38F8E`
- **pair 双色**：`#3086C2` `#E5689E`
- **diverging 5 色**：`#3186B9` `#82ADD0` `#FFFFFF` `#F68C7E` `#E44D43`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] He Z, Maynard A, Jain A, et al. Lineage recording in human cerebral organoids[J]. Nature Methods, 2022, 19(1): 90-99.
- **公众号原文**：https://mp.weixin.qq.com/s/T9obqB0OROHU0kJOf4GCmg（CNS摸鱼办《【高分文章 配色指南】20》）

### 21. cns_21｜配色指南 21｜神经退行 / 阿尔茨海默认知韧性（Cell (2025)）

- **研究领域**：神经退行 / 阿尔茨海默认知韧性
- **风格特点**：玫粉4级深浅单色梯度（极适合Braak分期/疾病严重程度有序分类）+ 天蓝对照
- **推荐用于**：同色系顺序梯度(分期), 性别双色, 比例饼图, 相关矩阵 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#D44B79` `#2F98C5` `#9178D3` `#F6A85D` `#9EDA7A` `#B1182C` `#8ECDF0` `#E29BBB`
- **pair 双色**：`#2F98C5` `#E29BBB`
- **diverging 5 色**：`#2F98C5` `#84B9D8` `#FFFFFF` `#E88BA3` `#D44B79`
- **sequential 5 色**：`#FEEEEB` `#FCBCBD` `#F564A0` `#B10580` `#54006D`
- **文献出处**：[1] Liu Z, Zhang S, James B T, et al. Single-cell multiregion epigenomic rewiring in Alzheimer&#39;s disease progression and cognitive resilience[J]. Cell, 2025, 188(18): 4980-5002.e25.
- **公众号原文**：https://mp.weixin.qq.com/s/27Pk67PzyOxhBgKdboPizA（CNS摸鱼办《【高分文章 配色指南】21》）

### 22. cns_22｜配色指南 22｜脑类器官 / 跨数据集整合图谱（Nature (2024)）

- **研究领域**：脑类器官 / 跨数据集整合图谱
- **风格特点**：珊瑚橙-天蓝-灰橄榄-薰衣草柔和撞色，大量细胞分群叠加时视觉柔和
- **推荐用于**：温和多分类UMAP, 双向/矩阵图, 比例堆叠, 年龄渐变 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#4292C7` `#F0674C` `#5AAE90` `#7977B9` `#E7B341` `#CA8477` `#ED9CDC` `#96C956`
- **pair 双色**：`#4292C7` `#F0674C`
- **diverging 5 色**：`#4292C7` `#8BB5DA` `#FFFFFF` `#FD9C85` `#F0674C`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] He Z, Dony L, Fleck J S, et al. An integrated transcriptomic cell atlas of human neural organoids[J]. Nature, 2024, 635(8039): 690-600.
- **公众号原文**：https://mp.weixin.qq.com/s/1UJziZh5iaA5Czr7hp0szw（CNS摸鱼办《【高分文章 配色指南】22》）

### 23. cns_23｜配色指南 23｜全脑图谱 / 小鼠空间转录组（Nature (2023)）

- **研究领域**：全脑图谱 / 小鼠空间转录组
- **风格特点**：品红/明黄/草绿/青紫鲜明点色 + 白→橙→砖红顺序色阶，小面积标签极醒目
- **推荐用于**：脑区着色, 橙红顺序热图, 少量强对比分类(4-6色), 轨迹富集 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#C01CB3` `#D5C81B` `#1AA599` `#406FAA` `#EE8438` `#7EAFC3` `#EC6961` `#5B4B8A`
- **pair 双色**：`#406FAA` `#C01CB3`
- **diverging 5 色**：`#385B71` `#798E9E` `#FFFFFF` `#E29296` `#CC5B66`
- **sequential 5 色**：`#FFF8BB` `#FED06C` `#FD883B` `#E51E1D` `#8D0026`
- **文献出处**：[1] Zhang M, Pan X, Jung W, et al. Molecularly defined and spatially resolved cell atlas of the whole mouse brain[J]. Nature, 2023, 624(7991): 343-354.
- **公众号原文**：https://mp.weixin.qq.com/s/UC5uvh8jGlXZPn4_7FBMww（CNS摸鱼办《【高分文章 配色指南】23》）

### 24. cns_24｜配色指南 24｜免疫发育 / 粒细胞与髓系分化（Nat Immunol (2020)）

- **研究领域**：免疫发育 / 粒细胞与髓系分化
- **风格特点**：青绿-珊瑚-朱红饼图三色 + 白→蓝紫顺序点图色阶，适合连续分化程度映射
- **推荐用于**：分化轨迹散点, 蓝紫顺序点图, 饼图, 配对箱线 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#1A9C78` `#E46C49` `#DC0000` `#0272B4` `#8491B4` `#92D2C1` `#F2987D` `#37479C`
- **pair 双色**：`#1A9C78` `#E46C49`
- **diverging 5 色**：`#0272B4` `#779ECD` `#FFFFFF` `#F67456` `#DC0000`
- **sequential 5 色**：`#EEF6FA` `#B7CEE3` `#8C93C4` `#88449E` `#580356`
- **文献出处**：[1] Xie X, Shi Q, Wu P, et al. Single-cell transcriptome profiling reveals neutrophil heterogeneity in homeostasis and infection[J]. Nature Immunology, 2020, 21(9): 1119-1133.
- **公众号原文**：https://mp.weixin.qq.com/s/ifSX9d-RZ2wVg7UzXHRTpg（CNS摸鱼办《【高分文章 配色指南】24》）

### 25. cns_25｜配色指南 25｜心脏发育 / 空间转录组与核转录组（Nat Genet (2025)）

- **研究领域**：心脏发育 / 空间转录组与核转录组
- **风格特点**：蓝紫-洋红-靛蓝-青绿空间聚类色 + 深红蓝白点图发散色，适合空间切片叠加展示
- **推荐用于**：空间聚类与基因映射, marker气泡点图, viridis热图, 跨模态对照 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#2B62A8` `#9B3D8A` `#DB62C4` `#72B9D1` `#74752C` `#E496D3` `#DA7261` `#AB7179`
- **pair 双色**：`#2B62A8` `#DB62C4`
- **diverging 5 色**：`#2B62A8` `#7C93C5` `#FFFFFF` `#D76D5B` `#B10B13`
- **sequential 5 色**：`#471365` `#375A8C` `#20928C` `#58C765` `#ECE51B`
- **文献出处**：[1] Lázár E, Mauron R, Andrusivová Z, et al. Spatiotemporal gene expression and cellular dynamics of the developing human heart[J]. Nature Genetics, 2025, 57(11): 2756-2771.
- **公众号原文**：https://mp.weixin.qq.com/s/aDJLGLE1o26lubfYsvkahQ（CNS摸鱼办《【高分文章 配色指南】25》）

### 26. cns_26｜配色指南 26｜心脏发育 / 21三体多组学（Nature (2026)）

- **研究领域**：心脏发育 / 21三体多组学
- **风格特点**：松石绿-亮橙-珊瑚-明黄高辨识明亮四色 + 经典红蓝开放度/表达热图色
- **推荐用于**：明亮阶段UMAP, ATAC/RNA红蓝热图, 跨模态聚类, 发育对照 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#00A29D` `#F39C12` `#EC533B` `#D1E53D` `#52B288` `#476A9E` `#CC2F84` `#F2C14E`
- **pair 双色**：`#00A29D` `#F39C12`
- **diverging 5 色**：`#505898` `#8B8CBA` `#FFFFFF` `#EE7A6A` `#D42728`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Cranley J, Kanemaru K, Bayraktar S, et al. Dynamics of human cardiogenesis and its disruption in trisomy 21[J]. Nature, 2026, 658(8138): 1260-1271.
- **公众号原文**：https://mp.weixin.qq.com/s/NNG0zE0yW21PtJ13y1xHog（CNS摸鱼办《【高分文章 配色指南】26》）

### 27. cns_27｜配色指南 27｜免疫图谱 / 人扁桃体细胞亚群（Immunity (2024)）

- **研究领域**：免疫图谱 / 人扁桃体细胞亚群
- **风格特点**：深青蓝-酒红-军绿-鲑橙-藏青经典Immunity深色调，白底与组织切片底上都清晰
- **推荐用于**：免疫亚群多分类(5-12色), marker点图, 组间箱线, 空间切片 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#025366` `#D53128` `#3C8D4E` `#EB962B` `#2D4784` `#8E44AD` `#398FA0` `#A52C61`
- **pair 双色**：`#025366` `#D53128`
- **diverging 5 色**：`#1456A0` `#748AC0` `#FFFFFF` `#F57676` `#DF073A`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Massoni-Badosa R, Aguilar-Fernández S, Nieto J C, et al. An atlas of cells in the human tonsil[J]. Immunity, 2024, 57(2): 379-399.e18.
- **公众号原文**：https://mp.weixin.qq.com/s/NpKfZ2_-_0UHkS-y3gRfgw（CNS摸鱼办《【高分文章 配色指南】27》）

### 28. cns_28｜配色指南 28｜跨物种表达图谱 / 牛多组织单细胞（Nat Genet (2025)）

- **研究领域**：跨物种表达图谱 / 牛多组织单细胞
- **风格特点**：雾蓝-珊瑚粉-薄荷绿-淡紫-鹅黄低饱和箱线色 + 正红强调，适合多面板矩阵式组图
- **推荐用于**：多组织箱线, 通路富集热图, 配受体点图, GSEA条形 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#63A992` `#BC3D2A` `#72C5E4` `#B5598C` `#E28726` `#D6CF6D` `#7893B0` `#8D6CAB`
- **pair 双色**：`#0073B4` `#BC3D2A`
- **diverging 5 色**：`#0073B4` `#779FCD` `#FFFFFF` `#DB806C` `#BC3D2A`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Han B, Li H, Zhang W, et al. A multi-tissue single-cell expression atlas in cattle[J]. Nature Genetics, 2025, 57(10): 2546-2561.
- **公众号原文**：https://mp.weixin.qq.com/s/fTawnOo4NJjHzbJj17Hrnw（CNS摸鱼办《【高分文章 配色指南】28》）

### 29. cns_29｜配色指南 29｜乳腺癌化疗 / 空间生态型网络（Nature (2026)）

- **研究领域**：乳腺癌化疗 / 空间生态型网络
- **风格特点**：柔黄-雾蓝-淡紫生态型节点色 + 玫红/青绿互作连线色，网络图层级分明
- **推荐用于**：生态型网络图, niche空间着色, 节点分类网络, 分组箱线 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#D9CF47` `#488DD1` `#AA76B7` `#53B967` `#E15A98` `#7E2991` `#66B7CB` `#DD953E`
- **pair 双色**：`#488DD1` `#E15A98`
- **diverging 5 色**：`#478ECD` `#8EB2DE` `#FFFFFF` `#E77669` `#CA2027`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Yan Y, Lin Y, Kumar T, et al. Ecotypes of triple-negative breast cancer in response to chemotherapy[J]. Nature, 2026, 654(8120): 1088-1097.
- **公众号原文**：https://mp.weixin.qq.com/s/PSzicrE1k9KkuhQkFeIjQg（CNS摸鱼办《【高分文章 配色指南】29》）

### 30. cns_30｜配色指南 30｜外泌体 / 乳腺癌标志物（Cancer Res (2024)）

- **研究领域**：外泌体 / 乳腺癌标志物
- **风格特点**：珊瑚红-钴蓝经典差异双色 + 深红/湖青混淆矩阵对比色，直接可用不需调色
- **推荐用于**：火山图, 通路旭日圆环, ROC曲线, 混淆矩阵 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#F2414F` `#268AF7` `#DD8F4D` `#AB3A90` `#00C2D1` `#63C56B` `#828BC4` `#B5260E`
- **pair 双色**：`#268AF7` `#F2414F`
- **diverging 5 色**：`#268AF7` `#8BAFFB` `#FFFFFF` `#FF8986` `#F2414F`
- **sequential 5 色**：`#FFEDE5` `#FCB296` `#FA6648` `#CE1A1E` `#75030F`
- **文献出处**：[1] Xu G, Huang R, Wumaier R, et al. Proteomic Profiling of Serum Extracellular Vesicles Identifies Diagnostic Signatures and Therapeutic Targets in Breast Cancer[J]. Cancer Research, 2024, 84(19): 3267-3285.
- **公众号原文**：https://mp.weixin.qq.com/s/tlqRBAai2ie0tHBdF4i2Lg（CNS摸鱼办《【高分文章 配色指南】30 外泌体》）

### 31. cns_31｜配色指南 31｜母胎界面 / 胎盘蜕膜单细胞与表观（Nature (2026)）

- **研究领域**：母胎界面 / 胎盘蜕膜单细胞与表观
- **风格特点**：藕粉-湖青-橄榄绿-深藏青多主色 + 玫粉/紫红点缀，适合来源/时期配对叙事
- **推荐用于**：母胎来源双色/三色, 调控网络, 来源堆叠条, 分组箱线 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#C94F6D` `#33A2A4` `#9BA645` `#4282AA` `#5B369C` `#EE95C1` `#4A8E23` `#E0BA00`
- **pair 双色**：`#33A2A4` `#C94F6D`
- **diverging 5 色**：`#4282AA` `#86AAC6` `#FFFFFF` `#F47C67` `#DC2A22`
- **sequential 5 色**：`#471365` `#375A8C` `#20928C` `#58C765` `#ECE51B`
- **文献出处**：[1] Wang C, Zhou Y, Wang Y, et al. Single-cell spatiotemporal dissection of the human maternal-fetal interface[J]. Nature, 2026, 653(8113): 167-179.
- **公众号原文**：https://mp.weixin.qq.com/s/JBgJNs8Z6qPyxs0AYY1_Rw（CNS摸鱼办《【高分文章 配色指南】31》）

### 32. cns_32｜配色指南 32｜心血管 / 心脏损伤与修复时程（Nat Cardiovasc Res (2025)）

- **研究领域**：心血管 / 心脏损伤与修复时程
- **风格特点**：鹅黄→橙黄→朱红→玫红时间进程色阶（P0→P7→P14→P21天然有序）+ 柔粉/淡绿模型对照
- **推荐用于**：时间顺序色阶, 损伤模型UMAP, 同心环图, 时间柱 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#D7D13F` `#F1AF4F` `#E1663B` `#D61343` `#7764AF` `#E193C4` `#4475B4` `#019A86`
- **pair 双色**：`#4475B4` `#E83249`
- **diverging 5 色**：`#4475B4` `#88A0CD` `#FFFFFF` `#EE767C` `#D61343`
- **sequential 5 色**：`#FFF8BB` `#FED06C` `#FD883B` `#E51E1D` `#8D0026`
- **文献出处**：[1] Chan AS, Greiner J, Marschhäuser L, et al. Spatiotemporal dynamics of the cardioimmune niche during lesion repair[J]. Nature Cardiovascular Research, 2025, 4(11): 1550-1572.
- **公众号原文**：https://mp.weixin.qq.com/s/kMLg6jeGHGiSPgD8zDOK2Q（CNS摸鱼办《【高分文章 配色指南】33》）

### 33. cns_33｜配色指南 33｜心脏发育 / 出生后心脏空间多组学（Nat Cardiovasc Res (2026)）

- **研究领域**：心脏发育 / 出生后心脏空间多组学
- **风格特点**：明黄-洋红-青蓝-朱红-橄榄高饱和环图色轮，嵌套多层仍易分辨
- **推荐用于**：多层甜甜圈/旭日, 明亮发育分类, 嵌套环注释, 空间UMAP | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#F6A941` `#E24D7F` `#43B8C3` `#675196` `#60CA62` `#F28672` `#0C82B3` `#B39772`
- **pair 双色**：`#43B8C3` `#E24D7F`
- **diverging 5 色**：`#0C82B3` `#79AACC` `#FFFFFF` `#F28DA8` `#E24D7F`
- **sequential 5 色**：`#2A0593` `#8808A6` `#CD4A76` `#F79143` `#F4ED27`
- **文献出处**：[1] Wang H, Dong Y, Yi Y, et al. Spatially guided in vivo single-cell functional genomics of postnatal heart[J]. Nature Cardiovascular Research, 2026, 5(9): 848-868.
- **公众号原文**：https://mp.weixin.qq.com/s/os2WLBJaXiFq28AIbDDTVQ（CNS摸鱼办《【高分文章 配色指南】32》）

### 34. cns_34｜配色指南 34｜肿瘤分型 / 心脏黏液瘤多组学（STTT (2024)）

- **研究领域**：肿瘤分型 / 心脏黏液瘤多组学
- **风格特点**：豆绿-雾粉-灰蓝-薰衣草紫-淡黄低饱和7色分型色板，多亚型并列极度舒适
- **推荐用于**：分子分型(6-8亚型), 通路富集矩阵, 拟时序山脊, 轨迹热图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#7AAD61` `#CD7C81` `#5796B9` `#AE7BBA` `#EBD57F` `#9CD6C2` `#406194` `#B4918D`
- **pair 双色**：`#406194` `#E65F46`
- **diverging 5 色**：`#4C7FB0` `#8BA8CA` `#FFFFFF` `#D695A5` `#BD607B`
- **sequential 5 色**：`#3A54A4` `#9FD0E4` `#FFFCBA` `#F99355` `#B30D26`
- **文献出处**：[1] Jiang ZD, Kang QL, Qian H, et al. Revealing the crucial roles of suppressive immune microenvironment in cardiac myxoma progression [J]. Signal Transduct Target Ther, 2024, 9: 193.
- **公众号原文**：https://mp.weixin.qq.com/s/is7i1o7zJ4ANpUuVh5C6vQ（CNS摸鱼办《【高分文章 配色指南】35》）

### 35. cns_35｜配色指南 35｜细胞通讯 / 计算方法学（Nat Methods (2025)）

- **研究领域**：细胞通讯 / 计算方法学
- **风格特点**：苔绿-深紫-湖蓝-芥末-砖粉多主色 + 绿-青-蓝紫渐变和弦带，适合密集连线图
- **推荐用于**：细胞通讯和弦图, 互作网络圈图, 配受体气泡, 差异倍数点图 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#88BB9A` `#7D5FA2` `#4B76BA` `#9DC956` `#BF5367` `#F2911A` `#C26FB2` `#B58375`
- **pair 双色**：`#88BB9A` `#7D5FA2`
- **diverging 5 色**：`#264996` `#7781B9` `#FFFFFF` `#D98D97` `#BF5367`
- **sequential 5 色**：`#124984` `#81BAD8` `#F8F4F2` `#E8896C` `#7C0722`
- **文献出处**：[1] Vonficht D, Jopp-Saile L, Yousefian S, et al. Ultra-high-scale cytometry-based cellular interaction mapping [J]. Nat Methods, 2025, 22 (9): 1887–1899.
- **公众号原文**：https://mp.weixin.qq.com/s/FkLxWu_oqlIAqstPdy0cug（CNS摸鱼办《【高分文章 配色指南】36》）

### 36. cns_36｜配色指南 36｜代谢 / 肥胖脂肪生态位通讯（Nature (2025)）

- **研究领域**：代谢 / 肥胖脂肪生态位通讯
- **风格特点**：酒红→奶白点图梯度 + 明黄→青绿→墨蓝顺序矩阵梯度，两套互补色阶可同图共存
- **推荐用于**：niche丰度矩阵, 酒红单色系点图, 细胞通讯网络, 生态位着色 | **色盲友好**：否（推荐配色可通过 `colorblind_safe=True` 或色盲检查辅助使用）
- **discrete 8 色**：`#E69F00` `#CC79A7` `#0072B2` `#019E74` `#EF5700` `#3E4B89` `#58B9CF` `#91D646`
- **pair 双色**：`#0072B2` `#E69F00`
- **diverging 5 色**：`#0072B2` `#769ECC` `#FFFFFF` `#E78580` `#CF4347`
- **sequential 5 色**：`#471365` `#375A8C` `#20928C` `#58C765` `#ECE51B`
- **文献出处**：[1] Miranda A M A, McAllan L, Mazzei G, et al. Selective remodelling of the adipose niche in obesity and weight loss[J]. Nature, 2025, 644(8077): 769-779.
- **公众号原文**：https://mp.weixin.qq.com/s/X2sI1OpzWjK_usRygq9DZg（CNS摸鱼办《【高分文章 配色指南】37》）
