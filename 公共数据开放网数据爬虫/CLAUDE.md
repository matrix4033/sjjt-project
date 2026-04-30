# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

四川省公共数据开放网（scdata.net.cn）数据目录与数据服务爬虫项目。

## 环境配置

- **Python 环境**: conda work-env，位于 `/opt/anaconda3/envs/work-env`
- **激活命令**: `conda activate work-env`
- **依赖安装**: `/opt/anaconda3/envs/work-env/bin/pip install -r scripts/requirements.txt`

## 常用命令

```bash
# 激活环境
conda activate work-env

# 统一CLI入口
python scripts/cli.py --help

# 目录爬虫（三阶段架构）
python scripts/cli.py catalog                    # 全部阶段（列表→详情→合并）
python scripts/cli.py catalog --phase 1        # 仅列表页
python scripts/cli.py catalog --phase 2        # 仅详情页
python scripts/cli.py catalog --phase 3        # 仅合并
python scripts/cli.py catalog --start-page 50  # 从第50页继续

# API爬虫
python scripts/cli.py api

# 合并目录和API数据
python scripts/cli.py merge
```

## 架构说明

- **目标网站**: scdata.net.cn 启用 WAF 防护，高并发会全部失败
- **详情页抓取**: 单线程 1.5 秒间隔可稳定运行
- **断点续传**: 检查点文件自动保存，中断后可继续
- **数据项格式**: `en|cn|type|desc`，单字段为空用 "null"

### 三阶段目录爬虫

| 阶段 | 输出文件 | 说明 |
|------|----------|------|
| Phase 1 | 内存 + 检查点 | 列表页抓取（多线程10并发） |
| Phase 2 | data/catalog_detail.csv | 详情页抓取（单线程+重试） |
| Phase 3 | data/catalog_data.csv | 合并为最终数据 |

## 数据文件

| 文件 | 说明 |
|------|------|
| `data/catalog_data.csv` | 数据目录（含数据项、开放状态等） |
| `data/.detail_fetch_checkpoint.json` | 详情页抓取检查点 |

## 脚本文件

| 文件 | 说明 |
|------|------|
| `scripts/catalog_crawler.py` | 三阶段目录爬虫 |
| `scripts/api_crawler.py` | API接口爬虫 |
| `scripts/cli.py` | 统一CLI入口 |
| `scripts/parser.py` | 共享解析模块 |
