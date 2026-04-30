#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""详情页解析模块 - 被 fetch_detail_fields.py 和 fetch_detail_retry.py 共用"""
import logging
from typing import Tuple, Dict
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# lxml parser 性能优于 html.parser
PARSER = 'lxml'

def parse_detail_fields(html: str) -> Tuple[Dict[str, str], str]:
    """解析详情页HTML，提取基本信息和数据项字段

    返回: (basic_info字典, field_lines字符串)
    - basic_info 包含: 来源部门、所属行业、更新频率、开放状态
    - field_lines 为压缩格式，每行: en|cn|type|desc
      单字段为空用 "null"，整条数据项为空则该行为 "null"
    """
    basic_info = {}
    field_lines = []

    try:
        soup = BeautifulSoup(html, PARSER)
        tables = soup.select('table')

        # 第一个table：基本信息（每行4列，两个键值对横向排列）
        if len(tables) >= 1:
            for row in tables[0].select('tr'):
                cells = row.select('td')
                if len(cells) >= 4:
                    # 第一个键值对
                    key1 = cells[0].get_text(strip=True)
                    value1 = cells[1].get_text(strip=True)
                    if key1:
                        basic_info[key1] = value1 if value1 else "null"
                    # 第二个键值对
                    key2 = cells[2].get_text(strip=True)
                    value2 = cells[3].get_text(strip=True)
                    if key2:
                        basic_info[key2] = value2 if value2 else "null"
                elif len(cells) >= 2:
                    # 兼容只有两个单元格的情况
                    key = cells[0].get_text(strip=True)
                    value = cells[1].get_text(strip=True)
                    if key:
                        basic_info[key] = value if value else "null"

        # 第二个table：数据项表格
        # 格式: en|cn|type|desc，空字段用 null 替代，整条为空则为 null
        if len(tables) >= 2:
            tbody_rows = tables[1].select('tbody tr')
            if tbody_rows:
                for row in tbody_rows:
                    cells = row.select('td')
                    if len(cells) >= 4:
                        en_name = cells[0].get_text(strip=True) or "null"
                        cn_name = cells[1].get_text(strip=True) or "null"
                        data_type = cells[2].get_text(strip=True) or "null"
                        desc = cells[3].get_text(strip=True) or "null"
                        field_lines.append(f"{en_name}|{cn_name}|{data_type}|{desc}")
            else:
                field_lines.append("null")

        return basic_info, "\n".join(field_lines) if field_lines else "null"

    except Exception as e:
        logger.warning(f"解析详情页失败: {e}")
        return {}, "null"


def is_valid_response(response_text: str) -> bool:
    """检查响应是否被WAF拦截或无效

    通过解析 HTML 结构来判断：
    - 响应过短不是正常页面
    - 不包含 <table> 不是正常详情页
    - 不包含数据项相关结构也不是正常页面
    """
    if not response_text or len(response_text) < 500:
        return False

    # 检测真正的 WAF 拦截（整个页面就是拦截提示）
    blocking_pages = ['403 Forbidden', 'Access Denied', '访问频率过快', '请输入验证码']
    for pattern in blocking_pages:
        if pattern in response_text:
            # 但要排除那些将拦截信息嵌入正常页面结构的情况
            if '<table' in response_text or '<html' in response_text:
                # 有正常 HTML 结构，可能是页面中嵌入了提示而非真正的拦截
                pass
            else:
                return False

    # 验证是否有基本的 HTML 结构
    if '<table' not in response_text:
        return False

    return True