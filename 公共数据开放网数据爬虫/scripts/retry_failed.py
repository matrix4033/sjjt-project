#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重试抓取失败的详情页记录"""
import pandas as pd
import sys
import time
import random
import logging
from pathlib import Path

# 添加 scripts 到路径
sys.path.insert(0, str(Path(__file__).parent))

from catalog_crawler import UnifiedCrawler
from parser import parse_detail_fields, is_valid_response

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

DATA_FILE = Path(__file__).parent.parent / 'data' / 'catalog_detail.csv'

def main():
    # 读取当前数据
    df = pd.read_csv(DATA_FILE, encoding='utf-8-sig', low_memory=False)

    # 找出失败的记录
    failed_df = df[df['开放状态'].isna()].copy()
    total_failed = len(failed_df)
    print(f'需要重试的记录数: {total_failed}')

    if total_failed == 0:
        print('没有需要重试的记录')
        return

    # 初始化爬虫
    crawler = UnifiedCrawler()

    # 逐个重试
    success_count = 0
    fail_count = 0

    for idx, row in failed_df.iterrows():
        url = row['目录URL']
        if not url or not isinstance(url, str):
            fail_count += 1
            continue

        try:
            basic_info, field_lines = crawler.fetch_detail(url)

            if basic_info or field_lines != "null":
                # 更新 DataFrame
                df.at[idx, '开放状态'] = basic_info.get('开放状态', 'null')
                df.at[idx, '所属行业'] = basic_info.get('所属行业', 'null')
                df.at[idx, '更新频率'] = basic_info.get('更新频率', 'null')
                df.at[idx, '数据项'] = field_lines if field_lines != "null" else 'null'
                success_count += 1
            else:
                fail_count += 1

            # 每50条保存一次
            processed = success_count + fail_count
            if processed % 50 == 0:
                df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')
                print(f'进度: {processed}/{total_failed} | 成功: {success_count} | 失败: {fail_count}')

            # 间隔（WAF保护）
            time.sleep(1.5 + random.uniform(0, 1.0))

        except Exception as e:
            logger.warning(f'重试失败 {url}: {e}')
            fail_count += 1

    # 最终保存
    df.to_csv(DATA_FILE, index=False, encoding='utf-8-sig')

    print(f'\n重试完成!')
    print(f'成功: {success_count}')
    print(f'失败: {fail_count}')
    print(f'总计处理: {success_count + fail_count}')

    # 统计最终完整率
    df2 = pd.read_csv(DATA_FILE, encoding='utf-8-sig', low_memory=False)
    print(f'\n最终完整率:')
    print(f'开放状态: {df2["开放状态"].notna().sum()}/{len(df2)} ({df2["开放状态"].notna().sum()*100//len(df2)}%)')
    print(f'所属行业: {df2["所属行业"].notna().sum()}/{len(df2)} ({df2["所属行业"].notna().sum()*100//len(df2)}%)')
    print(f'更新频率: {df2["更新频率"].notna().sum()}/{len(df2)} ({df2["更新频率"].notna().sum()*100//len(df2)}%)')
    print(f'数据项: {df2["数据项"].notna().sum()}/{len(df2)} ({df2["数据项"].notna().sum()*100//len(df2)}%)')

if __name__ == '__main__':
    main()