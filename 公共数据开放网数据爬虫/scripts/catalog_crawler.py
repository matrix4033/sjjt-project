#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
四川省公共数据开放网 - 统一目录爬虫（三阶段架构）

阶段说明:
    Phase 1: 列表页 → data/catalog_list.csv（多线程快速抓取）
    Phase 2: 详情页 → data/catalog_detail.csv（单线程 + 重试机制）
    Phase 3: 合并   → data/unified_data.csv

使用方法:
    python unified_crawler.py              # 全部阶段
    python unified_crawler.py --phase 1    # 仅列表页
    python unified_crawler.py --phase 2    # 仅详情页
    python unified_crawler.py --phase 3    # 仅合并
"""

import csv
import json
import re
import time
import random
import argparse
import logging
import sys
from pathlib import Path
from typing import Optional, Dict, List
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from bs4 import BeautifulSoup

from parser import parse_detail_fields, is_valid_response

# ============ 配置 ============
BASE_URL = "https://www.scdata.net.cn/oportal/catalog/"
MAX_PAGE = 1000

REQUEST_TIMEOUT = 30
RETRY_TIMES = 3
RETRY_DELAY = 2
REQUEST_INTERVAL = 1.5

# 列表页并发数
LIST_WORKERS = 3

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://www.scdata.net.cn/oportal/",
}

# 输出字段（16个）
UNIFIED_FIELDS = [
    "目录名称", "来源部门", "重点领域", "数据量", "开放状态", "所属行业",
    "发布时间", "最后更新时间", "更新频率", "开放条件", "描述", "数据项",
    "可获取的方式", "下载量", "浏览量", "目录URL",
]


# ============ 日志配置 ============
def setup_logging(log_file: Optional[str] = None) -> logging.Logger:
    """配置日志"""
    log_format = "%(asctime)s [%(levelname)s] %(message)s"
    handlers = [logging.StreamHandler(sys.stdout)]
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(level=logging.INFO, format=log_format, handlers=handlers)
    return logging.getLogger(__name__)


# ============ 统一爬虫类 ============
class UnifiedCrawler:
    """统一目录爬虫（三阶段架构）"""

    def __init__(
        self,
        output_path: Optional[str] = None,
    ):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

        project_root = Path(__file__).parent.parent
        data_dir = project_root / "data"
        data_dir.mkdir(exist_ok=True)

        self.output_path = output_path or str(data_dir / "unified_data.csv")
        self.checkpoint_list = str(data_dir / ".catalog_list_checkpoint.json")
        self.checkpoint_detail = str(data_dir / ".catalog_detail_checkpoint.json")
        self.checkpoint_merge = str(data_dir / ".catalog_merge_checkpoint.json")

        self.stats = {
            "total_pages": 0,
            "total_items": 0,
            "success_items": 0,
            "failed_pages": 0,
            "failed_details": 0,
        }

    # ------ 网络请求 ------
    def _fetch_with_retry(self, url: str) -> Optional[requests.Response]:
        """带重试的 HTTP GET 请求"""
        for attempt in range(RETRY_TIMES):
            try:
                response = self.session.get(url, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                response.encoding = "utf-8"
                return response
            except Exception as e:
                if attempt < RETRY_TIMES - 1:
                    wait = RETRY_DELAY * (attempt + 1)
                    logging.warning(f"请求失败 (尝试 {attempt + 1}/{RETRY_TIMES}): {e}, 等待 {wait}s")
                    time.sleep(wait)
                else:
                    logging.error(f"请求失败 {RETRY_TIMES} 次: {url}")
        return None

    def fetch_page(self, page: int) -> Optional[BeautifulSoup]:
        """获取列表页 HTML"""
        url = f"{BASE_URL}?page={page}"
        response = self._fetch_with_retry(url)
        if response:
            return BeautifulSoup(response.text, "lxml")
        self.stats["failed_pages"] += 1
        return None

    def fetch_detail(self, url: str) -> tuple:
        """获取详情页，返回 (basic_info, field_lines)"""
        response = self._fetch_with_retry(url)
        if not response:
            self.stats["failed_details"] += 1
            return {}, "null"

        if not is_valid_response(response.text):
            logging.warning(f"详情页响应无效（可能被WAF拦截）: {url}")
            self.stats["failed_details"] += 1
            return {}, "null"

        basic_info, field_lines = parse_detail_fields(response.text)
        return basic_info, field_lines

    # ------ 列表页解析 ------
    def parse_item(self, li_element: BeautifulSoup) -> Optional[dict]:
        """解析列表页单个条目"""
        if not li_element.select_one(".cata-title"):
            return None

        item = {f: "" for f in UNIFIED_FIELDS}

        # 目录名称 + URL
        title_elem = li_element.select_one(".cata-title a")
        if title_elem:
            item["目录名称"] = title_elem.get_text(strip=True)
            href = title_elem.get("href", "")
            if href:
                item["目录URL"] = f"https://www.scdata.net.cn{href}"

        # 描述
        desc_elem = li_element.select_one(".describe")
        if desc_elem:
            desc_text = desc_elem.get_text(strip=True)
            if desc_text.startswith("描述："):
                desc_text = desc_text[3:]
            item["描述"] = desc_text

        # 信息字段
        info_div = li_element.select_one(".cata-information")
        if info_div:
            for info_child in info_div.select(".information"):
                spans = info_child.select("span")
                if len(spans) >= 2:
                    label = spans[0].get_text(strip=True)
                    value = spans[1].get_text(strip=True)
                    if "来源部门" in label:
                        item["来源部门"] = value
                    elif "重点领域" in label:
                        item["重点领域"] = value
                    elif "发布时间" in label:
                        item["发布时间"] = value
                    elif "更新时间" in label:
                        item["最后更新时间"] = value
                    elif "开放条件" in label:
                        item["开放条件"] = value

        # 数据量
        other_div = li_element.select_one(".other")
        if other_div:
            match = re.search(r"数据量：\s*([\d,]+)", other_div.get_text())
            if match:
                item["数据量"] = match.group(1).replace(",", "")

        # 浏览量
        visit_elem = li_element.select_one(".visit-number")
        if visit_elem:
            match = re.search(r"([\d,]+)次", visit_elem.get_text())
            if match:
                item["浏览量"] = match.group(1).replace(",", "")

        # 下载量
        download_elem = li_element.select_one(".download-number")
        if download_elem:
            match = re.search(r"([\d,]+)次", download_elem.get_text())
            if match:
                item["下载量"] = match.group(1).replace(",", "")

        # 可获取的方式
        file_type_div = li_element.select_one(".file-type")
        if file_type_div:
            formats = [li.get_text(strip=True) for li in file_type_div.select("ul li") if li.get_text(strip=True)]
            if formats:
                item["可获取的方式"] = ", ".join(formats)

        return item

    # ------ Phase 1: 列表页爬取（多线程） ------
    def crawl_phase1(self, start_page: int = 1, end_page: int = MAX_PAGE) -> List[dict]:
        """Phase 1: 多线程爬取列表页"""
        logging.info("=" * 60)
        logging.info("Phase 1: 爬取列表页（多线程）")
        logging.info(f"页码范围: {start_page} - {end_page}, 并发数: {LIST_WORKERS}")
        logging.info("=" * 60)

        # 加载检查点
        checkpoint = self._load_checkpoint(self.checkpoint_list)
        done_pages = set(checkpoint.get("done_pages", []))
        all_items = checkpoint.get("items", [])

        start_page = max(start_page, max(done_pages) + 1 if done_pages else 1)
        if done_pages:
            logging.info(f"从断点恢复，从第 {start_page} 页继续，已完成 {len(done_pages)} 页")

        # 待爬取页码
        pages_to_crawl = [p for p in range(start_page, end_page + 1) if p not in done_pages]
        logging.info(f"待爬取: {len(pages_to_crawl)} 页")

        if not pages_to_crawl:
            logging.info("列表页已全部完成")
            return all_items

        # 多线程爬取
        def fetch_single_page(page: int) -> tuple:
            soup = self.fetch_page(page)
            if not soup:
                return page, []
            items = soup.select(".bottom-content ul > li")
            results = []
            for li in items:
                parsed = self.parse_item(li)
                if parsed and parsed.get("目录名称"):
                    results.append(parsed)
            return page, results

        # 使用字典存储计数器以支持线程安全
        counter = {"processed": 0}
        lock = __import__('threading').Lock()

        def process_page(page: int):
            page_results = fetch_single_page(page)
            with lock:
                done_pages.add(page)
                counter["processed"] += 1
                processed = counter["processed"]

                if page_results[1]:
                    all_items.extend(page_results[1])
                    self.stats["total_items"] += len(page_results[1])

                self.stats["total_pages"] += 1

                # 每10页保存一次检查点
                if processed % 10 == 0:
                    self._save_checkpoint(self.checkpoint_list, {
                        "done_pages": sorted(list(done_pages)),
                        "items": all_items,
                    })
                    logging.info(f"进度: {processed}/{len(pages_to_crawl)} 页, 累计: {len(all_items)} 条")

            # 每个线程间隔（错开避免同时请求）
            time.sleep(REQUEST_INTERVAL + random.uniform(0, 0.5))

        with ThreadPoolExecutor(max_workers=LIST_WORKERS) as executor:
            futures = {executor.submit(process_page, page): page for page in pages_to_crawl}
            for future in as_completed(futures):
                future.result()  # 等待完成

        # 最终保存到 CSV（供 Phase 2 使用）
        list_csv = Path(__file__).parent.parent / "data" / "catalog_list.csv"
        with open(list_csv, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=UNIFIED_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(all_items)
        logging.info(f"Phase 1 CSV 已保存: {list_csv}")

        # 清除检查点
        if Path(self.checkpoint_list).exists():
            Path(self.checkpoint_list).unlink()
            logging.info("Phase 1 检查点已清除")

        logging.info(f"Phase 1 完成: {len(all_items)} 条记录")
        return all_items

    # ------ Phase 2: 详情页爬取（多线程+重试） ------
    # WAF保护：最多3线程，间隔3秒
    def crawl_phase2(self) -> List[dict]:
        """Phase 2: 多线程爬取详情页"""
        workers = 3
        interval = 3.0
        logging.info("=" * 60)
        logging.info("Phase 2: 爬取详情页（%d线程 + 重试）" % workers)
        logging.info("=" * 60)

        # 读取列表页数据
        list_csv = Path(__file__).parent.parent / "data" / "catalog_list.csv"
        if not list_csv.exists():
            logging.error(f"列表页数据不存在: {list_csv}")
            logging.error("请先运行 Phase 1: python catalog_crawler.py --phase 1")
            return []

        with open(list_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            items = list(reader)

        logging.info(f"读取列表数据: {len(items)} 条")

        # 加载检查点
        checkpoint = self._load_checkpoint(self.checkpoint_detail)
        done_urls = set(checkpoint.get("done_urls", []))
        success_count = checkpoint.get("success_count", 0)

        if done_urls:
            logging.info(f"从断点恢复，已处理 {len(done_urls)} 条")

        # 待处理
        pending = [(i, item) for i, item in enumerate(items)
                   if item.get("目录URL") and item["目录URL"] not in done_urls]
        logging.info(f"待处理: {len(pending)} 条")

        if not pending:
            logging.info("详情页已全部完成")
            return items

        # 线程安全状态
        counter = {"done": 0, "success": success_count}
        lock = __import__('threading').Lock()

        def process_detail(item):
            detail_url = item.get("目录URL", "")
            if not detail_url:
                return

            basic_info, field_lines = self.fetch_detail(detail_url)

            with lock:
                # 补充详情页字段
                if basic_info:
                    item["来源部门"] = basic_info.get("来源部门") or item.get("来源部门", "")
                    item["开放状态"] = basic_info.get("开放状态") or item.get("开放状态", "")
                    item["所属行业"] = basic_info.get("所属行业") or item.get("所属行业", "")
                    item["更新频率"] = basic_info.get("更新频率") or item.get("更新频率", "")

                item["数据项"] = field_lines

                if field_lines and field_lines != "null":
                    counter["success"] += 1
                    self.stats["success_items"] += 1

                counter["done"] += 1
                done_urls.add(detail_url)

                # 每100条保存检查点和CSV（防止崩溃丢失数据）
                if counter["done"] % 100 == 0:
                    self._save_checkpoint(self.checkpoint_detail, {
                        "done_urls": list(done_urls),
                        "success_count": counter["success"],
                    })
                    detail_csv = Path(__file__).parent.parent / "data" / "catalog_detail.csv"
                    with open(detail_csv, "w", newline="", encoding="utf-8-sig") as f:
                        writer = csv.DictWriter(f, fieldnames=UNIFIED_FIELDS, extrasaction="ignore")
                        writer.writeheader()
                        writer.writerows(items)
                    pct = counter["done"] * 100 // len(pending)
                    logging.info(f"进度: {counter['done']}/{len(pending)} ({pct}%) | 成功: {counter['success']}")

            # 间隔（WAF保护，每个线程独立）
            time.sleep(interval + random.uniform(0, 1.0))

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(process_detail, item): item for _, item in pending}
            for future in as_completed(futures):
                future.result()

        # 保存详情页数据
        detail_csv = Path(__file__).parent.parent / "data" / "catalog_detail.csv"
        with open(detail_csv, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=UNIFIED_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(items)

        # 清除检查点
        if Path(self.checkpoint_detail).exists():
            Path(self.checkpoint_detail).unlink()
            logging.info("Phase 2 检查点已清除")

        logging.info(f"Phase 2 完成: {len(items)} 条记录")
        return items

    # ------ Phase 3: 合并 ------
    def merge(self) -> List[dict]:
        """Phase 3: 合并为统一CSV"""
        logging.info("=" * 60)
        logging.info("Phase 3: 合并数据")
        logging.info("=" * 60)

        detail_csv = Path(__file__).parent.parent / "data" / "catalog_detail.csv"
        if not detail_csv.exists():
            logging.error(f"详情页数据不存在: {detail_csv}")
            logging.error("请先运行 Phase 1 和 Phase 2")
            return []

        with open(detail_csv, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            items = list(reader)

        # 保存到统一CSV
        with open(self.output_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=UNIFIED_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(items)

        # 清除合并检查点
        if Path(self.checkpoint_merge).exists():
            Path(self.checkpoint_merge).unlink()

        logging.info(f"Phase 3 完成: {len(items)} 条记录 -> {self.output_path}")
        return items

    # ------ 全部阶段 ------
    def crawl_all(self, start_page: int = 1, end_page: int = MAX_PAGE):
        """执行全部阶段"""
        # Phase 1
        items = self.crawl_phase1(start_page, end_page)

        if not items:
            return

        # Phase 2
        self.crawl_phase2()

        # Phase 3
        self.merge()
        self.print_stats()

    # ------ 检查点工具 ------
    def _load_checkpoint(self, path: str) -> dict:
        """加载检查点"""
        cp = Path(path)
        if cp.exists():
            try:
                with open(cp, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {}

    def _save_checkpoint(self, path: str, data: dict):
        """保存检查点"""
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except IOError as e:
            logging.warning(f"保存检查点失败: {e}")

    # ------ 输出 ------
    def save_to_csv(self, items: List[dict]):
        """保存数据到 CSV"""
        if not items:
            logging.warning("没有数据需要保存")
            return

        with open(self.output_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=UNIFIED_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(items)

        logging.info(f"数据已保存到: {self.output_path}")
        logging.info(f"共 {len(items)} 条记录")

    def print_stats(self):
        """打印统计信息"""
        logging.info("=" * 60)
        logging.info("爬取统计:")
        logging.info(f"  成功页数: {self.stats['total_pages']}")
        logging.info(f"  总记录数: {self.stats['total_items']}")
        logging.info(f"  详情页成功: {self.stats['success_items']}")
        logging.info(f"  失败页数: {self.stats['failed_pages']}")
        logging.info(f"  详情页失败: {self.stats['failed_details']}")
        logging.info("=" * 60)


# ============ 主入口 ============
def main():
    parser = argparse.ArgumentParser(
        description="四川省公共数据开放网 - 统一目录爬虫"
    )
    parser.add_argument("--phase", type=int, default=0,
                       help="阶段: 1=列表页, 2=详情页, 3=合并, 0=全部")
    parser.add_argument("--start-page", type=int, default=1, help="起始页码")
    parser.add_argument("--end-page", type=int, default=MAX_PAGE, help=f"结束页码（默认 {MAX_PAGE}）")
    parser.add_argument("--output", "-o", type=str, default=None, help="输出文件路径")
    parser.add_argument("--no-resume", action="store_true", help="禁用断点续传")
    parser.add_argument("--log", type=str, default=None, help="日志文件路径")
    args = parser.parse_args()

    setup_logging(args.log)
    logging.info("四川省公共数据开放网 - 统一目录爬虫")
    logging.info(f"目标URL: {BASE_URL}")

    # 清除检查点
    if args.no_resume:
        for cp in [
            Path(__file__).parent.parent / "data" / ".catalog_list_checkpoint.json",
            Path(__file__).parent.parent / "data" / ".catalog_detail_checkpoint.json",
        ]:
            if cp.exists():
                cp.unlink()
        logging.info("断点续传已禁用")

    crawler = UnifiedCrawler(output_path=args.output)

    if args.phase == 1:
        crawler.crawl_phase1(args.start_page, args.end_page)
    elif args.phase == 2:
        crawler.crawl_phase2()
    elif args.phase == 3:
        crawler.merge()
    else:
        crawler.crawl_all(args.start_page, args.end_page)


if __name__ == "__main__":
    main()
