#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sci-plot unified command-line interface.

Usage examples:
  # 1. List book figures or chapters
  python sci_plot_cli.py book --list
  python sci_plot_cli.py book --list --chapter 9

  # 2. Draw book figure(s) by number / name / keyword
  python sci_plot_cli.py book --query 9.12 --out ./fig_out
  python sci_plot_cli.py book --query 图9.12 火山图 --palette CNS01 --out ./fig_out
  python sci_plot_cli.py book --chapters 3,9 --out ./ch_3_9 --formats pdf,png

  # 3. Draw by recipe function name or Chinese plot name
  python sci_plot_cli.py recipe --query 火山图 --data my_volcano.csv --x log2FC --y padj --out ./out_vol
  python sci_plot_cli.py recipe --query box_basic --data my.csv --x group --y value --palette NPG

  # 4. Smart data recommendation + ACTUAL rendering + Markdown/JSON report (Requirement 2)
  python sci_plot_cli.py suggest --data my_data.xlsx --sheet 0 --out ./suggest_out --top-k 6
  python sci_plot_cli.py suggest --data my_data.csv --prefer "分布与聚类" --colorblind-safe --out ./suggest_out

  # 5. Color palettes (Requirement 3)
  python sci_plot_cli.py palette --n 4 --type categorical
  python sci_plot_cli.py palette --n 6 --colorblind
  python sci_plot_cli.py palette --card CNS01 --out ./palette_cards
  python sci_plot_cli.py palette --cns-gallery --out ./palette_cards
  python sci_plot_cli.py palette --cns --query 肿瘤
  python sci_plot_cli.py palette --list

  # 6. Recipe / book figure parameter & metadata info
  python sci_plot_cli.py info --target volcano_plot
  python sci_plot_cli.py info --target 图9.12

  # 7. Export ggplot2 R bundle (data CSV + .R script), optional execution via Rscript
  python sci_plot_cli.py r-export --target box_basic --data my.csv --x group --y val --out ./r_out
  python sci_plot_cli.py r-export --target 9.12 --out ./r_book912 --run-r
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import numpy as np
import pandas as pd

from sci_plot import registry, book_map, palettes as P, plotter, profiler, r_bridge


def _parse_formats(s: str):
    return [x.strip() for x in str(s).split(",") if x.strip()]


def _load_data_arg(args):
    d = getattr(args, "data", None)
    if not d:
        return None
    sheet = getattr(args, "sheet", 0)
    try:
        sheet_v = int(sheet)
    except Exception:
        sheet_v = sheet
    from sci_plot import common as C
    return C.load_table(d, sheet=sheet_v)


def _collect_extra_kwargs(args) -> dict:
    kw = {}
    for k in ("x", "y", "group", "category", "value", "label"):
        v = getattr(args, k, None)
        if v:
            kw[k] = v
    pj = getattr(args, "params", None)
    if pj:
        pth = Path(pj)
        if pth.exists() and pth.is_file():
            kw.update(json.loads(pth.read_text(encoding="utf-8")))
        else:
            kw.update(json.loads(pj))
    return kw


def cmd_book(args) -> int:
    if args.list:
        if args.chapter:
            chs = [int(x) for x in str(args.chapter).split(",") if x.strip()]
        else:
            chs = None
        figs = book_map.load_book_figures()
        ch_meta = {c["chapter"]: c["title"] for c in book_map.list_chapters()}
        cur_ch = None
        for fid in sorted(figs.keys(), key=lambda x: (int(x.split(".")[0]), int(x.split(".")[1]))):
            if chs is not None and figs[fid]["chapter"] not in chs:
                continue
            c = figs[fid]["chapter"]
            if c != cur_ch:
                cur_ch = c
                print(f"\n第 {c} 章：{ch_meta.get(c, '')}")
            r = figs[fid]
            print(f"  图{fid:<5} | {r['caption']:<28} | recipe={r['recipe_id']:<24} | 书页 {r['book_page']} (PDF {r['pdf_page']})")
        return 0

    out_dir = Path(args.out or "./sci_plot_book_out")
    out_dir.mkdir(parents=True, exist_ok=True)
    formats = _parse_formats(args.formats)
    data = _load_data_arg(args)
    extra_kw = _collect_extra_kwargs(args)
    # remove plot_book_figure duplicate kwargs keys like 'palette'
    results = []

    if args.all or args.chapters:
        ch_list = None
        if args.chapters:
            ch_list = [int(x) for x in str(args.chapters).split(",") if x.strip()]
        print(f"[sci-plot] Batch drawing book figures (chapters={ch_list or 'all 208'}) -> {out_dir}")
        res = plotter.draw_all_book_figures(str(out_dir), chapters=ch_list, formats=formats, dpi=args.dpi,
                                            palette=args.palette, stop_on_error=False, verbose=True)
        print(f"完成：{res['n_ok']}/{res['n_total']} 成功，失败 {len(res['failures'])}。")
        if res["failures"]:
            for f in res["failures"]:
                print("  FAIL:", f)
        manifest_path = out_dir / "manifest.json"
        manifest_path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Manifest:", manifest_path)
        return 0 if not res["failures"] else 1

    if not args.query:
        print("请提供 --query（如图号 9.12 / 图9.12 / 关键词 火山图）或 --list / --all / --chapters。")
        return 2

    fig_keys_to_draw = []
    for q in args.query:
        try:
            r = book_map.get_figure(q)
            fig_keys_to_draw.append(r["fig_id"])
        except Exception:
            hits = book_map.search_figures(q, limit=getattr(args, "max_matches", 5))
            # search_figures return signature check: list of dicts or list of (fid, ...)
            for h in hits:
                if isinstance(h, dict):
                    fid = h.get("fig_id")
                elif isinstance(h, (list, tuple)):
                    fid = str(h[0]).replace("图", "")
                else:
                    fid = str(h).replace("图", "")
                if fid and fid not in fig_keys_to_draw:
                    fig_keys_to_draw.append(fid)
            if not hits:
                print(f"未找到匹配 '{q}' 的书图，可用 `python sci_plot_cli.py book --list` 查看全部 208 图。")

    n_ok = 0
    for fid in fig_keys_to_draw:
        stem = out_dir / f"Fig{fid.replace('.', '_')}_{book_map.get_figure(fid)['recipe_id']}"
        try:
            r = plotter.plot_book_figure(fid, data=data, out=str(stem), formats=formats, dpi=args.dpi,
                                         palette=args.palette, with_title=args.with_title, close=True, **extra_kw)
            n_ok += 1
            print(f"[OK] 图{fid} ({book_map.get_figure(fid)['caption']}) -> {list(r['files'].values())}")
        except Exception as e:
            print(f"[FAIL] 图{fid}: {type(e).__name__}: {e}")
    print(f"共成功绘制 {n_ok}/{len(fig_keys_to_draw)} 幅书图，输出目录：{out_dir.resolve()}")
    return 0 if n_ok == len(fig_keys_to_draw) else 1


def cmd_recipe(args) -> int:
    out_dir = Path(args.out or "./sci_plot_recipe_out")
    out_dir.mkdir(parents=True, exist_ok=True)
    formats = _parse_formats(args.formats)
    data = _load_data_arg(args)
    kw = _collect_extra_kwargs(args)

    rid = registry.resolve_recipe_id(args.query)
    if not rid:
        hits = registry.keyword_route(args.query)
        if hits:
            rid = hits[0] if isinstance(hits[0], str) else (hits[0].get('recipe_id') or hits[0].get('name'))
    if not rid:
        print(f"未找到配方 '{args.query}'，可用 `python sci_plot_cli.py recipe --list` 查看全部配方。")
        return 2
    stem = out_dir / rid
    r = plotter.plot_recipe(rid, data=data, out=str(stem), formats=formats, dpi=args.dpi,
                            palette=args.palette, title=args.title, close=True, **kw)
    print(f"[OK] {rid} -> {list(r['files'].values())}")
    print(f"实际使用参数: {json.dumps(r['applied_kwargs'], ensure_ascii=False, default=str)}")
    return 0


def cmd_suggest(args) -> int:
    df = _load_data_arg(args)
    out_dir = Path(args.out or "./sci_plot_suggest_out")
    print(f"[sci-plot] 正在分析数据并推荐绘图：{df.shape[0]} 行 x {df.shape[1]} 列 ...")
    rep = profiler.suggest_and_plot(
        df, str(out_dir), top_k=args.top_k, palette=args.palette,
        colorblind_safe=args.colorblind_safe, prefer=args.prefer,
        formats=_parse_formats(args.formats), dpi=args.dpi,
    )
    print(f"\n成功实画 {rep['n_rendered']}/{args.top_k} 张推荐图（其余统计上不适用候选已自动剔除）。")
    for it in rep["rendered_plots"]:
        pal = it["palette"]
        print(f"  {it['render_index']}. {it['title_zh']} [{it['recipe_id']}] | 配色 {pal['name']} {pal['colors_hex'][:4]}")
    print(f"完整候选图型清单共 {len(rep['all_suggested_types'])} 类。")
    print(f"Markdown 报告: {rep['report_markdown']}")
    print(f"JSON 报告: {rep['report_json']}")
    return 0


def cmd_palette(args) -> int:
    out_dir = Path(args.out or "./sci_plot_palette_out")
    formats = _parse_formats(args.formats)

    if args.list:
        fams = P.list_palettes(family=args.family, colorblind_only=args.colorblind_only)
        # list_palettes return type: list of dicts or strings
        for f in fams:
            if isinstance(f, dict):
                print(f"  {f.get('name', f)} | family={f.get('family', '')} | type={f.get('type', '')} | cb={f.get('colorblind_friendly', '')}")
            else:
                print(" ", f)
        return 0

    if args.card:
        out_dir.mkdir(parents=True, exist_ok=True)
        fig = P.draw_palette_card(args.card, n=args.n, kind=args.kind_card)
        stem = out_dir / f"card_{str(args.card).replace('.', '_')}"
        from sci_plot import common as C
        paths = C.save_figure(fig, str(stem), dpi=args.dpi, formats=formats, close=True)
        print(f"[OK] 色卡详情图已保存到: {stem} (.{','.join(formats)})")
        return 0

    if args.cns_gallery:
        out_dir.mkdir(parents=True, exist_ok=True)
        fig = P.draw_cns_gallery(n_cols=args.ncols)
        from sci_plot import common as C
        C.save_figure(fig, str(out_dir / "CNS_36_palette_gallery"), dpi=args.dpi, formats=formats, close=True)
        print(f"[OK] 36 套 CNS 色卡总览图已保存到: {out_dir / 'CNS_36_palette_gallery'}")
        return 0

    if args.cns:
        res = P.get_cns_card(args.query) if args.query else P.cns_cards()
        print(json.dumps(res, ensure_ascii=False, indent=2, default=str))
        return 0

    # recommend
    dt = args.type
    recs = P.recommend_palettes(n_groups=args.n, data_type=dt, colorblind_safe=args.colorblind,
                                style=args.style, top_k=args.top_k)
    out_data = {"n_groups": args.n, "type": dt, "colorblind_safe": args.colorblind, "recommendations": recs}
    print(json.dumps(out_data, ensure_ascii=False, indent=2, default=str))
    if args.save_cards:
        out_dir.mkdir(parents=True, exist_ok=True)
        from sci_plot import common as C
        for i, r in enumerate(recs, 1):
            pname = r["name"]
            fig = P.draw_palette_card(pname, n=args.n, kind=dt)
            C.save_figure(fig, str(out_dir / f"rec_{i}_{pname}"), dpi=args.dpi, formats=formats, close=True)
        print(f"[OK] 推荐色板卡片图已保存到 {out_dir.resolve()}")
    return 0


def cmd_info(args) -> int:
    import inspect
    t = args.target
    # Try book figure first if looks like figure
    is_fig = t.startswith("图") or bool(__import__("re").match(r"^\d{1,2}\.\d{1,2}$", t))
    if is_fig:
        r = book_map.get_figure(t)
        print(json.dumps(r, ensure_ascii=False, indent=2, default=str))
        info = registry.recipe_info(r["recipe_id"])
        print("\n配方参数签名：")
        print(f"  签名: {info.get('signature', '')}")
    else:
        rid = registry.resolve_recipe_id(t) or t
        info = registry.recipe_info(rid)
        print(json.dumps(info, ensure_ascii=False, indent=2, default=str))
        figs = book_map.load_book_figures()
        bks = [f"图{k} {v['caption']}" for k, v in figs.items() if v["recipe_id"] == rid]
        if bks:
            print("\n对应书中图例：")
            for b in bks[:8]:
                print("  " + b)
    return 0


def cmd_r_export(args) -> int:
    out_dir = Path(args.out or "./sci_plot_r_bundle")
    kw = _collect_extra_kwargs(args)
    res = r_bridge.export_and_optionally_run(args.target, data=_load_data_arg(args), out_dir=str(out_dir),
                                             palette=args.palette, run_r=args.run_r, kwargs=kw)
    print(f"CSV 数据: {res['csv_path']}")
    print(f"R 脚本:   {res['r_script_path']}")
    print(f"列映射说明: {res['column_notes']}")
    if res["book_reference"]:
        br = res["book_reference"]
        print(f"原书参考: 图{br['fig_id']} {br['caption']}（书第 {br['book_page']} 页），R 包: {br['packages']}，geom: {br['geoms']}")
    rex = res["r_execution"]
    print(f"Rscript 可用: {res['r_available']} | 是否执行 R: {rex.get('executed')}")
    if rex.get("message"):
        print("说明:", rex["message"])
    if rex.get("stderr") and not rex.get("executed"):
        print("R stderr 摘要:\n", rex["stderr"][:800])
    return 0 if (not rex.get("executed") and rex.get("reason") in ("no_rscript", "not_requested_or_no_r")) or rex.get("executed") else 1


def cmd_recipe_list(args) -> int:
    infos = registry.all_recipe_info()
    if isinstance(infos, dict):
        items = list(infos.values())
    else:
        items = infos
    if args.keyword:
        items = [it for it in items if args.keyword.lower() in json.dumps(it, ensure_ascii=False).lower()]
    for it in items:
        if isinstance(it, dict):
            print(f"{it.get('name', it.get('recipe_id', '')):28s} | family={it.get('family', ''):14s} | {str(it.get('summary', ''))[:80]}")
        else:
            print(it)
    print(f"共 {len(items)} 个绘图配方函数。")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sci_plot_cli.py", description="sci-plot 科研绘图与配色命令行工具")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # book
    pb = sub.add_parser("book", help="按图号/图名绘制书中 208 幅图")
    pb.add_argument("--query", nargs="+", help="图号（9.12 / 图9.12）、图名或关键词，可多个")
    pb.add_argument("--list", action="store_true", help="列出书图清单")
    pb.add_argument("--chapter", type=str, help="配合 --list 仅列指定章（如 3 或 3,9）")
    pb.add_argument("--all", action="store_true", help="绘制全部 208 张书图")
    pb.add_argument("--chapters", type=str, help="批量绘制指定章（逗号分隔，如 3,5,9）")
    pb.add_argument("--data", type=str, help="可选：用外部数据替换演示数据")
    pb.add_argument("--sheet", default=0, help="Excel sheet 名或序号")
    pb.add_argument("--palette", type=str, help="色板名，如 NPG、CNS01、okabe_ito")
    pb.add_argument("--out", type=str, help="输出目录")
    pb.add_argument("--formats", default="pdf,png", help="输出格式，逗号分隔：pdf,png,svg,tif")
    pb.add_argument("--dpi", type=int, default=300, help="PNG 分辨率")
    pb.add_argument("--with-title", action="store_true", help="在图上绘制书图标题（默认不加标题，符合期刊习惯）")
    pb.add_argument("--x", type=str); pb.add_argument("--y", type=str); pb.add_argument("--group", type=str)
    pb.add_argument("--category", type=str); pb.add_argument("--value", type=str); pb.add_argument("--label", type=str)
    pb.add_argument("--params", type=str, help="额外参数 JSON 字符串或 JSON 文件路径")
    pb.set_defaults(func=cmd_book)

    # recipe
    pr = sub.add_parser("recipe", help="按绘图配方函数名或中文图型名绘制")
    pr.add_argument("--query", type=str, help="recipe_id（如 volcano_plot）或中文（如 火山图）")
    pr.add_argument("--list", action="store_true", help="列出全部 170 个配方函数")
    pr.add_argument("--keyword", type=str, help="配合 --list 按关键词过滤")
    pr.add_argument("--data", type=str, help="外部数据文件路径（csv/tsv/xlsx/json 等）")
    pr.add_argument("--sheet", default=0)
    pr.add_argument("--x", type=str); pr.add_argument("--y", type=str); pr.add_argument("--group", type=str)
    pr.add_argument("--category", type=str); pr.add_argument("--value", type=str); pr.add_argument("--label", type=str)
    pr.add_argument("--palette", type=str); pr.add_argument("--title", type=str)
    pr.add_argument("--params", type=str, help="额外参数 JSON 字符串或文件路径")
    pr.add_argument("--out", type=str); pr.add_argument("--formats", default="pdf,png"); pr.add_argument("--dpi", type=int, default=300)
    def _recipe_entry(a):
        if a.list:
            return cmd_recipe_list(a)
        if not a.query:
            print("请提供 --query 或 --list")
            return 2
        return cmd_recipe(a)
    pr.set_defaults(func=_recipe_entry)

    # suggest
    ps = sub.add_parser("suggest", help="给定数据自动推荐各类图型、配色并实画出图 + 生成报告")
    ps.add_argument("--data", required=True, help="数据文件路径（csv/tsv/xlsx/json 等）")
    ps.add_argument("--sheet", default=0, help="Excel sheet 名或序号（默认 0）")
    ps.add_argument("--out", default="./sci_plot_suggest_out", help="输出目录")
    ps.add_argument("--top-k", type=int, default=6, help="最多实画的推荐图数量（默认 6）")
    ps.add_argument("--palette", type=str, help="强制统一使用指定色板")
    ps.add_argument("--colorblind-safe", action="store_true", help="优先选择色盲友好色板")
    ps.add_argument("--prefer", type=str, help="偏好提示（如 '比较两组差异'、'看聚类热图'、'生存分析'）")
    ps.add_argument("--formats", default="pdf,png"); ps.add_argument("--dpi", type=int, default=300)
    ps.set_defaults(func=cmd_suggest)

    # palette
    pp = sub.add_parser("palette", help="颜色搭配推荐、色卡图绘制与色盲模拟检查")
    pp.add_argument("--list", action="store_true", help="列出官方色板库全部色板")
    pp.add_argument("--family", type=str, help="色板家族筛选（如 RColorBrewer、ggsci、MetBrewer、wesanderson、scico）")
    pp.add_argument("--colorblind-only", action="store_true", help="仅列出色盲友好色板")
    pp.add_argument("--n", type=int, default=4, help="分组数量（默认 4）")
    pp.add_argument("--type", default="categorical", choices=["categorical", "pair", "sequential", "diverging"], help="配色类型")
    pp.add_argument("--style", type=str, help="风格偏好（如 nature/science/lancet/cns/莫兰迪等）")
    pp.add_argument("--colorblind", action="store_true", help="仅推荐色盲安全配色")
    pp.add_argument("--top-k", type=int, default=5, help="返回推荐色板数量")
    pp.add_argument("--card", type=str, help="绘制指定色板的详情色卡（含 hex 标注与色盲模拟色带）")
    pp.add_argument("--kind-card", default="qualitative", help="色卡类型 qualitative/pair/sequential/diverging")
    pp.add_argument("--cns-gallery", action="store_true", help="绘制 36 套 CNS 文献色卡总览图")
    pp.add_argument("--cns", action="store_true", help="查询 36 套 CNS 色卡详情（可配合 --query）")
    pp.add_argument("--query", type=str, help="CNS 色卡检索词（如 肿瘤、Nature、免疫）")
    pp.add_argument("--save-cards", action="store_true", help="把推荐结果画成色卡图片保存")
    pp.add_argument("--ncols", type=int, default=4, help="色卡总览每行卡片数")
    pp.add_argument("--out", type=str); pp.add_argument("--formats", default="pdf,png"); pp.add_argument("--dpi", type=int, default=300)
    pp.set_defaults(func=cmd_palette)

    # info
    pi = sub.add_parser("info", help="查看配方参数签名或书图元数据")
    pi.add_argument("--target", required=True, help="recipe_id 或书图号（如 volcano_plot 或 9.12）")
    pi.set_defaults(func=cmd_info)

    # r-export
    pe = sub.add_parser("r-export", help="导出 ggplot2 R 脚本 + 标准列名数据 CSV（可选本机 Rscript 执行）")
    pe.add_argument("--target", required=True, help="recipe_id 或书图号（如 box_basic 或 9.12）")
    pe.add_argument("--data", type=str, help="可选外部数据文件")
    pe.add_argument("--sheet", default=0)
    pe.add_argument("--x", type=str); pe.add_argument("--y", type=str); pe.add_argument("--group", type=str)
    pe.add_argument("--category", type=str); pe.add_argument("--value", type=str); pe.add_argument("--label", type=str)
    pe.add_argument("--palette", type=str); pe.add_argument("--out", type=str)
    pe.add_argument("--params", type=str)
    pe.add_argument("--run-r", action="store_true", help="若系统有 Rscript 则自动运行生成原生 ggplot2 PDF")
    pe.set_defaults(func=cmd_r_export)

    args = ap.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
