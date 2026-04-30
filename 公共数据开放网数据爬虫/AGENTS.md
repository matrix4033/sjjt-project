<!-- Parent: ../AGENTS.md -->
<!-- Generated: 2026-04-04 | Updated: 2026-04-05 -->

# 公共数据开放网数据爬虫

## 项目目的

四川省公共开放数据网（scdata.net.cn）数据目录与数据服务爬虫项目。

## 项目状态

| 模块 | 状态 | 说明 |
|------|------|------|
| 目录爬虫 | ✅ 完成 | 三阶段架构，已整合 |
| API爬虫 | ✅ 完成 | 已整合 |
| 统一CLI | ✅ 完成 | cli.py 统一入口 |
| 反爬处理 | ✅ 已解决 | 单线程慢速抓取可稳定运行 |

## 文件结构

```
├── AGENTS.md              # 项目文档
├── CLAUDE.md              # Claude Code 指导文件
├── scripts/
│   ├── catalog_crawler.py  # 三阶段目录爬虫
│   ├── api_crawler.py      # API接口爬虫
│   ├── cli.py              # 统一CLI入口
│   ├── parser.py           # 共享解析模块
│   ├── README.md
│   └── requirements.txt
└── data/
    ├── catalog_data.csv             # 最终数据
    └── .detail_fetch_checkpoint.json # 详情页检查点
```

## 运行命令

```bash
# 环境：conda activate work-env

# 统一CLI入口
python scripts/cli.py --help

# 目录爬虫
python scripts/cli.py catalog                    # 全部阶段
python scripts/cli.py catalog --phase 1        # 仅列表页
python scripts/cli.py catalog --phase 2        # 仅详情页
python scripts/cli.py catalog --phase 3        # 仅合并
python scripts/cli.py catalog --start-page 50  # 从第50页继续

# API爬虫
python scripts/cli.py api

# 合并数据
python scripts/cli.py merge
```

## 技术说明

- **三阶段架构**：Phase1(列表) → Phase2(详情) → Phase3(合并)
- **并发限制**：网站启用WAF防护，单线程1.5秒间隔可稳定运行
- **数据项格式**：`en|cn|type|desc`，单字段为空用 "null"
- **断点续传**：检查点文件自动保存，中断后可继续

## AI 代理工作指南

### 在此目录工作
- 导航到具体子项目进行详细工作
- Python 环境：conda work-env，位于 `/opt/anaconda3/envs/work-env`
- 使用中文进行沟通

### 项目上下文
- 公共数据开放网数据爬虫：✅ 已完成
- 公共数据开放治理指标体系：🔄 开发中
- 公共数据开放治理月度报告：📋 待开发

<!-- MANUAL: -->
