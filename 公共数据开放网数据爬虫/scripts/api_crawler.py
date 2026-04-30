#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
四川省公共数据开放网 - API接口爬虫

整合 crawl_api.py 逻辑，输出统一格式。

使用方法:
    python unified_api_crawler.py
    python unified_api_crawler.py --no-resume
"""

import csv
import json
import time
import logging
import sys
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

# ============ 配置 ============
BASE_URL = "https://www.scdata.net.cn/oportal"
API_LIST_URL = f"{BASE_URL}/api/"

REQUEST_TIMEOUT = 30
MAX_RETRIES = 3
RETRY_DELAY = 2
REQUEST_INTERVAL = 1.5

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": API_LIST_URL,
}

# 输出字段（7个）
API_FIELDS = [
    "接口名称",
    "来源部门",
    "领域",
    "发布时间",
    "更新时间",
    "开放条件",
    "浏览量",
]

# 领域列表
FIELDS_LIST = [
    "教育文化", "生活服务", "地理空间", "社保就业", "公共安全", "安全生产",
    "医疗卫生", "市场监管", "社会救助", "交通运输", "气象服务", "城建住房",
    "商贸流通", "财税金融", "法律服务", "机构团体", "工业农业", "生态环境",
    "能源资源", "科技创新", "信用服务", "企业数据",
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


# ============ API爬虫类 ============
class UnifiedAPICrawler:
    """API接口爬虫（整合版）"""

    def __init__(
        self,
        output_path: Optional[str] = None,
        checkpoint_path: Optional[str] = None,
    ):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

        project_root = Path(__file__).parent.parent
        data_dir = project_root / "data"
        data_dir.mkdir(exist_ok=True)

        self.output_path = output_path or str(data_dir / "api_unified.csv")
        self.checkpoint_path = checkpoint_path or str(data_dir / ".api_checkpoint.json")

        self.stats = {
            "total": 0,
            "success": 0,
            "failed": 0,
        }

    # ------ 网络请求 ------
    def _fetch_json(self, url: str, params: dict) -> Optional[dict]:
        """带重试的 JSON 请求"""
        for attempt in range(MAX_RETRIES):
            try:
                response = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                if attempt < MAX_RETRIES - 1:
                    wait = RETRY_DELAY * (attempt + 1)
                    logging.warning(f"JSON请求失败 (尝试 {attempt + 1}/{MAX_RETRIES}): {e}, 等待 {wait}s")
                    time.sleep(wait)
                else:
                    logging.error(f"JSON请求失败 {MAX_RETRIES} 次: {url}")
        return None

    def _fetch_html(self, url: str, params: dict) -> Optional[str]:
        """带重试的 HTML 请求"""
        for attempt in range(MAX_RETRIES):
            try:
                response = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                response.encoding = "utf-8"
                return response.text
            except Exception as e:
                if attempt < MAX_RETRIES - 1:
                    wait = RETRY_DELAY * (attempt + 1)
                    logging.warning(f"HTML请求失败 (尝试 {attempt + 1}/{MAX_RETRIES}): {e}, 等待 {wait}s")
                    time.sleep(wait)
                else:
                    logging.error(f"HTML请求失败 {MAX_RETRIES} 次: {url}")
        return None

    # ------ 解析方法 ------
    def parse_api_item(self, item: dict) -> dict:
        """解析单条API数据（JSON格式）"""
        return {
            "接口名称": item.get("title", ""),
            "来源部门": item.get("department", ""),
            "领域": item.get("field", ""),
            "发布时间": item.get("publishTime", ""),
            "更新时间": item.get("updateTime", ""),
            "开放条件": item.get("openCondition", ""),
            "浏览量": str(item.get("accessCount", item.get("access_count", 0))),
        }

    def parse_api_list_response(self, data: dict) -> tuple:
        """解析API列表响应"""
        if not data:
            return [], 0

        items = []
        total = 0

        if isinstance(data, dict):
            for key in ["data", "list", "result", "records"]:
                if key in data and isinstance(data[key], list):
                    items = data[key]
                    break
            total = data.get("total", data.get("totalElements", len(items)))

        elif isinstance(data, list):
            items = data
            total = len(items)

        return items, total

    def parse_html_api_list(self, html: str) -> list:
        """从HTML解析API列表"""
        items = []
        soup = BeautifulSoup(html, "lxml")
        cards = soup.select(".bottom-content > ul > li")

        for card in cards:
            item = {
                "title": "",
                "department": "",
                "field": "",
                "publishTime": "",
                "updateTime": "",
                "openCondition": "",
                "accessCount": 0,
            }

            # 接口名称
            title_elem = card.select_one(".cata-title > a")
            if title_elem:
                item["title"] = title_elem.get_text(strip=True)

            # 信息字段
            info_spans = card.select(".cata-information .information span")
            for span in info_spans:
                text = span.get_text(strip=True)
                next_span = span.find_next_sibling("span", class_=True)
                if not next_span:
                    continue

                if "来源部门" in text:
                    item["department"] = next_span.get_text(strip=True)
                elif "领域" in text:
                    item["field"] = next_span.get_text(strip=True)
                elif "发布时间" in text:
                    item["publishTime"] = next_span.get_text(strip=True)
                elif "更新时间" in text:
                    item["updateTime"] = next_span.get_text(strip=True)
                elif "开放条件" in text:
                    item["openCondition"] = next_span.get_text(strip=True)

            # 浏览量
            view_elem = card.select_one(".visit-number")
            if view_elem:
                import re
                match = re.search(r"([\d,]+)次", view_elem.get_text())
                if match:
                    item["accessCount"] = match.group(1).replace(",", "")

            if item.get("title"):
                items.append(item)

        return items

    # ------ 检查点 ------
    def load_checkpoint(self) -> dict:
        """加载检查点"""
        cp = Path(self.checkpoint_path)
        if cp.exists():
            try:
                with open(cp, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return {}

    def save_checkpoint(self, checkpoint: dict):
        """保存检查点"""
        try:
            with open(self.checkpoint_path, "w", encoding="utf-8") as f:
                json.dump(checkpoint, f, ensure_ascii=False, indent=2)
        except IOError as e:
            logging.warning(f"保存检查点失败: {e}")

    # ------ 主爬取逻辑 ------
    def crawl(self) -> list:
        """执行爬取（三种策略）"""
        logging.info("=" * 60)
        logging.info("开始爬取API接口...")
        logging.info(f"目标URL: {API_LIST_URL}")
        logging.info("=" * 60)

        # 加载检查点
        checkpoint = self.load_checkpoint()
        all_apis = checkpoint.get("apis", [])

        # 已处理URL集合（用于去重）
        seen = {api["接口名称"] for api in all_apis if api.get("接口名称")}
        if seen:
            logging.info(f"从断点恢复，已有 {len(all_apis)} 条数据")

        strategy_used = False

        # 策略1: JSON API 分页
        logging.info("[策略1] JSON API 分页...")
        page = checkpoint.get("strategy1_page", 1)
        total_known = 0
        strategy1_done = checkpoint.get("strategy1_done", False)

        while not strategy1_done:
            params = {"page": page, "size": 50}
            data = self._fetch_json(API_LIST_URL, params)

            if data:
                items, total = self.parse_api_list_response(data)
                if items:
                    total_known = total
                    for raw_item in items:
                        parsed = self.parse_api_item(raw_item)
                        name = parsed["接口名称"]
                        if name and name not in seen:
                            seen.add(name)
                            all_apis.append(parsed)
                            self.stats["success"] += 1

                    logging.info(f"  第 {page} 页: {len(items)} 条 (累计: {len(all_apis)})")
                    self.save_checkpoint({
                        "strategy1_page": page + 1,
                        "strategy1_done": len(items) < 50 or (total > 0 and page * 50 >= total),
                        "apis": all_apis,
                    })

                    if len(items) < 50 or (total > 0 and page * 50 >= total):
                        strategy1_done = True
                        break
                    page += 1
                    time.sleep(REQUEST_INTERVAL)
                else:
                    logging.info("  JSON API 未返回数据")
                    break
            else:
                logging.info("  JSON API 请求失败")
                break

        # 策略2: HTML解析
        if len(all_apis) < 100:
            logging.info("[策略2] HTML解析...")
            checkpoint2 = self.load_checkpoint()
            page = checkpoint2.get("strategy2_page", 1)
            headers_no_accept = dict(self.session.headers)
            headers_no_accept.pop("Accept", None)
            session2 = requests.Session()
            session2.headers.update(headers_no_accept)

            strategy2_done = checkpoint2.get("strategy2_done", False)

            while not strategy2_done:
                params = {"page": page} if page > 1 else {}
                try:
                    response = session2.get(API_LIST_URL, params=params, timeout=REQUEST_TIMEOUT)
                    response.raise_for_status()
                    response.encoding = "utf-8"
                    html = response.text
                except Exception as e:
                    logging.warning(f"  HTML请求失败: {e}")
                    break

                items = self.parse_html_api_list(html)
                if not items:
                    logging.info(f"  第 {page} 页无数据，停止")
                    strategy2_done = True
                    break

                for raw_item in items:
                    name = raw_item.get("title", "")
                    if name and name not in seen:
                        seen.add(name)
                        parsed = self.parse_api_item(raw_item)
                        all_apis.append(parsed)
                        self.stats["success"] += 1

                logging.info(f"  第 {page} 页: {len(items)} 条 (累计: {len(all_apis)})")
                self.save_checkpoint({
                    "strategy2_page": page + 1,
                    "strategy2_done": False,
                    "apis": all_apis,
                })

                page += 1
                time.sleep(REQUEST_INTERVAL)
        else:
            logging.info(f"[策略2] 跳过（已有 {len(all_apis)} 条数据）")

        # 策略3: 按领域分批爬取
        if len(all_apis) < 200:
            logging.info("[策略3] 按领域分批爬取...")
            headers_json = dict(self.session.headers)
            headers_json["Accept"] = "application/json, text/plain, */*"
            session3 = requests.Session()
            session3.headers.update(headers_json)

            checkpoint3 = self.load_checkpoint()
            field_index = checkpoint3.get("strategy3_field_index", 0)
            strategy3_done = checkpoint3.get("strategy3_done", False)

            while not strategy3_done and field_index < len(FIELDS_LIST):
                field = FIELDS_LIST[field_index]
                page = checkpoint3.get("strategy3_page", 1)
                found_this_field = False

                while True:
                    params = {"page": page, "size": 50, "field": field}
                    data = self._fetch_json(API_LIST_URL, params)

                    if not data:
                        break

                    items, _ = self.parse_api_list_response(data)
                    if not items:
                        break

                    found_this_field = True
                    for raw_item in items:
                        parsed = self.parse_api_item(raw_item)
                        name = parsed["接口名称"]
                        if name and name not in seen:
                            seen.add(name)
                            all_apis.append(parsed)
                            self.stats["success"] += 1

                    logging.info(f"  领域[{field}] 第 {page} 页: {len(items)} 条")
                    self.save_checkpoint({
                        "strategy3_field_index": field_index,
                        "strategy3_page": page + 1,
                        "strategy3_done": False,
                        "apis": all_apis,
                    })

                    if len(items) < 50:
                        break
                    page += 1
                    time.sleep(REQUEST_INTERVAL)

                if not found_this_field:
                    logging.info(f"  领域[{field}]: 无数据")

                field_index += 1
                time.sleep(REQUEST_INTERVAL)

            self.save_checkpoint({
                "strategy3_field_index": field_index,
                "strategy3_page": 1,
                "strategy3_done": True,
                "apis": all_apis,
            })
        else:
            logging.info(f"[策略3] 跳过（已有 {len(all_apis)} 条数据）")

        # 清除检查点
        cp = Path(self.checkpoint_path)
        if cp.exists():
            cp.unlink()
            logging.info("检查点已清除")

        self.stats["total"] = len(all_apis)
        return all_apis

    # ------ 输出 ------
    def save_to_csv(self, items: list):
        """保存数据到 CSV"""
        if not items:
            logging.warning("没有数据需要保存")
            return

        with open(self.output_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=API_FIELDS)
            writer.writeheader()
            writer.writerows(items)

        logging.info(f"数据已保存到: {self.output_path}")
        logging.info(f"共 {len(items)} 条记录")

    def print_stats(self):
        """打印统计信息"""
        logging.info("=" * 60)
        logging.info("API爬取统计:")
        logging.info(f"  总记录数: {self.stats['total']}")
        logging.info("=" * 60)


# ============ 主入口 ============
def main():
    import argparse
    parser = argparse.ArgumentParser(description="四川省公共数据开放网 - API接口爬虫")
    parser.add_argument("--output", "-o", type=str, default=None, help="输出 CSV 文件路径")
    parser.add_argument("--no-resume", action="store_true", help="禁用断点续传")
    parser.add_argument("--log", type=str, default=None, help="日志文件路径")
    args = parser.parse_args()

    logger = setup_logging(args.log)
    logging.info("四川省公共数据开放网 - API接口爬虫")

    crawler = UnifiedAPICrawler(output_path=args.output)

    if args.no_resume:
        cp = Path(crawler.checkpoint_path)
        if cp.exists():
            cp.unlink()
        logging.info("断点续传已禁用")

    items = crawler.crawl()
    crawler.print_stats()

    if items:
        crawler.save_to_csv(items)
        logging.info("爬取完成！")
    else:
        logging.error("未获取到任何数据")
        sys.exit(1)


if __name__ == "__main__":
    main()
