#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
四川省公共数据开放网 - 统一爬虫CLI

用法:
    python scrape.py catalog          # 目录爬虫（列表页+详情页）
    python scrape.py catalog --phase 1  # 仅列表页
    python scrape.py catalog --phase 2  # 仅详情页
    python scrape.py catalog --phase 3  # 仅合并
    python scrape.py api              # API接口爬虫
    python scrape.py merge            # 合并目录+API数据
"""

import sys
import argparse

# ============ 子命令导入 ============
from catalog_crawler import UnifiedCrawler
from api_crawler import UnifiedAPICrawler


# ============ 子命令: catalog ============
def cmd_catalog(args):
    """目录爬虫子命令"""
    crawler = UnifiedCrawler(output_path=args.output)

    if args.phase == 1:
        # Phase 1: 仅列表页
        crawler.crawl_phase1(args.start_page, args.end_page)
    elif args.phase == 2:
        # Phase 2: 仅详情页
        crawler.crawl_phase2()
    elif args.phase == 3:
        # Phase 3: 仅合并
        crawler.merge()
    else:
        # 全部阶段
        crawler.crawl_all(args.start_page, args.end_page)


# ============ 子命令: api ============
def cmd_api(args):
    """API爬虫子命令"""
    crawler = UnifiedAPICrawler(output_path=args.output)

    if args.no_resume:
        import json
        from pathlib import Path
        cp = Path(crawler.checkpoint_path)
        if cp.exists():
            cp.unlink()

    items = crawler.crawl()
    crawler.print_stats()

    if items:
        crawler.save_to_csv(items)
    else:
        print("未获取到任何数据")
        sys.exit(1)


# ============ 子命令: merge ============
def cmd_merge(args):
    """合并目录和API数据"""
    from pathlib import Path
    import csv
    import json

    project_root = Path(__file__).parent.parent
    data_dir = project_root / "data"

    catalog_csv = data_dir / "unified_data.csv"
    api_csv = data_dir / "api_unified.csv"
    merge_output = data_dir / "merged_data.csv"

    catalog_rows = []
    api_rows = []

    # 读取目录数据
    if catalog_csv.exists():
        with open(catalog_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            catalog_rows = list(reader)
        print(f"读取目录数据: {len(catalog_rows)} 条")
    else:
        print(f"目录数据不存在: {catalog_csv}")
        print("请先运行: python scrape.py catalog")

    # 读取API数据
    if api_csv.exists():
        with open(api_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            api_rows = list(reader)
        print(f"读取API数据: {len(api_rows)} 条")
    else:
        print(f"API数据不存在: {api_csv}")
        print("请先运行: python scrape.py api")

    # 合并
    if catalog_rows and api_rows:
        # 统一格式
        merged = []

        # 目录数据（标注类型）
        for row in catalog_rows:
            merged.append({
                "数据类型": "目录",
                "名称": row.get("目录名称", ""),
                "来源部门": row.get("来源部门", ""),
                "领域": row.get("重点领域", ""),
                "数据量": row.get("数据量", ""),
                "开放状态": row.get("开放状态", ""),
                "所属行业": row.get("所属行业", ""),
                "发布时间": row.get("发布时间", ""),
                "最后更新时间": row.get("最后更新时间", ""),
                "更新频率": row.get("更新频率", ""),
                "开放条件": row.get("开放条件", ""),
                "描述": row.get("描述", ""),
                "数据项": row.get("数据项", ""),
                "可获取的方式": row.get("可获取的方式", ""),
                "下载量": row.get("下载量", ""),
                "浏览量": row.get("浏览量", ""),
                "URL": row.get("目录URL", ""),
            })

        # API数据
        for row in api_rows:
            merged.append({
                "数据类型": "API接口",
                "名称": row.get("接口名称", ""),
                "来源部门": row.get("来源部门", ""),
                "领域": row.get("领域", ""),
                "数据量": "",
                "开放状态": "",
                "所属行业": "",
                "发布时间": row.get("发布时间", ""),
                "最后更新时间": row.get("更新时间", ""),
                "更新频率": "",
                "开放条件": row.get("开放条件", ""),
                "描述": "",
                "数据项": "",
                "可获取的方式": "API接口",
                "下载量": "",
                "浏览量": row.get("浏览量", ""),
                "URL": "",
            })

        # 保存
        merge_fields = [
            "数据类型", "名称", "来源部门", "领域", "数据量", "开放状态",
            "所属行业", "发布时间", "最后更新时间", "更新频率", "开放条件",
            "描述", "数据项", "可获取的方式", "下载量", "浏览量", "URL",
        ]

        with open(merge_output, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=merge_fields)
            writer.writeheader()
            writer.writerows(merged)

        print(f"合并完成: {len(merged)} 条 -> {merge_output}")

    elif catalog_rows:
        print("仅目录数据可用")
    elif api_rows:
        print("仅API数据可用")


# ============ 主入口 ============
def main():
    parser = argparse.ArgumentParser(
        description="四川省公共数据开放网 - 统一爬虫CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python scrape.py catalog           # 全量爬取目录
  python scrape.py catalog --phase 1  # 仅列表页
  python scrape.py catalog --phase 2  # 仅详情页
  python scrape.py catalog --phase 3  # 仅合并
  python scrape.py api             # 爬取API接口
  python scrape.py merge            # 合并数据
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # catalog 子命令
    parser_catalog = subparsers.add_parser("catalog", help="爬取数据目录")
    parser_catalog.add_argument("--phase", type=int, default=0,
                                help="阶段: 1=列表页, 2=详情页, 3=合并, 0=全部")
    parser_catalog.add_argument("--start-page", type=int, default=1, help="起始页码")
    parser_catalog.add_argument("--end-page", type=int, default=691, help="结束页码")
    parser_catalog.add_argument("--output", "-o", type=str, default=None, help="输出文件路径")
    parser_catalog.add_argument("--no-resume", action="store_true", help="禁用断点续传")
    parser_catalog.add_argument("--log", type=str, default=None, help="日志文件路径")

    # api 子命令
    parser_api = subparsers.add_parser("api", help="爬取API接口")
    parser_api.add_argument("--output", "-o", type=str, default=None, help="输出文件路径")
    parser_api.add_argument("--no-resume", action="store_true", help="禁用断点续传")
    parser_api.add_argument("--log", type=str, default=None, help="日志文件路径")

    # merge 子命令
    subparsers.add_parser("merge", help="合并目录和API数据")

    args = parser.parse_args()

    if args.command == "catalog":
        cmd_catalog(args)
    elif args.command == "api":
        cmd_api(args)
    elif args.command == "merge":
        cmd_merge(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
