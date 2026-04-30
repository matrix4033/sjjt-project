# 爬虫使用说明

## 环境要求

- Python 3.x
- conda 环境: `/opt/anaconda3/envs/envs/work-env`
- 依赖包: `requests`, `beautifulsoup4`, `pandas`, `lxml`

## 依赖安装

```bash
conda activate work-env
cd /Users/rapa/Desktop/PROJECTS/STTJ/开放数据治理/scripts
pip install -r requirements.txt
```

## 脚本说明

| 脚本 | 功能 | 输出文件 |
|------|------|---------|
| `crawl_api.py` | 数据服务（API接口）爬虫 | `data/api_list.csv` |
| `crawl_catalog.py` | 数据目录爬虫 | `data/catalog_data.csv` |

---

## 数据目录爬虫 (crawl_catalog.py)

爬取 https://www.scdata.net.cn/oportal/catalog/ 的所有数据目录信息。

### 基本用法

```bash
# 激活环境
conda activate work-env
cd /Users/rapa/Desktop/PROJECTS/STTJ/开放数据治理/scripts

# 全量爬取（仅列表页元数据，约 691 页，预计 30-40 分钟）
python crawl_catalog.py

# 开启详情页抓取（获取数据项信息，耗时长，预计 6-8 小时）
python crawl_catalog.py --detail

# 从指定页码继续爬取
python crawl_catalog.py --start-page 100

# 指定输出路径
python crawl_catalog.py --output /path/to/output.csv
```

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-o, --output` | 输出 CSV 文件路径 | `data/catalog_data.csv` |
| `-d, --detail` | 开启详情页抓取（获取数据项信息） | 关闭 |
| `--start-page` | 起始页码 | 1 |
| `--end-page` | 结束页码 | 691 |
| `--no-resume` | 禁用断点续传，强制从第1页重新爬取 | - |
| `--log` | 日志文件路径 | 仅输出到终端 |

### 断点续传

爬虫每爬取 10 页自动保存断点文件 (`data/.catalog_checkpoint.json`)。中断后重新运行脚本会自动从上次位置继续，无需额外操作。如需强制从头开始，请使用 `--no-resume` 参数。

### 数据字段说明（共 19 列）

| 字段 | 说明 | 来源 |
|------|------|------|
| 目录名称 | 数据目录的名称 | 列表页 |
| 来源部门 | 提供该目录的政府部门 | 列表页 |
| 重点领域 | 所属领域分类（教育文化、医疗卫生等） | 列表页 |
| 数据量 | 数据记录数量 | 列表页 |
| 开放状态 | 开放/未开放状态 | 详情页 |
| 所属行业 | 数据所属行业分类（如 P.教育） | 详情页 |
| 发布时间 | 目录首次发布时间 | 列表页 |
| 最后更新时间 | 最近一次更新时间 | 列表页 |
| 更新频率 | 更新周期（如实时、每日） | 详情页 |
| 开放条件 | 访问数据的条件（无条件/有条件） | 列表页 |
| 描述 | 目录详细描述 | 列表页 |
| 英文信息项名 | 数据字段英文名，多个以 `\|` 分隔 | 详情页 |
| 中文信息项名 | 数据字段中文名，多个以 `\|` 分隔 | 详情页 |
| 数据类型 | 数据字段类型（如字符串型C），多个以 `\|` 分隔 | 详情页 |
| 数据项描述 | 数据字段描述，多个以 `\|` 分隔 | 详情页 |
| 可获取的方式 | xls、xml、json、csv、rdf 等格式 | 列表页 |
| 下载量 | 数据下载次数 | 列表页 |
| 浏览量 | 页面浏览次数 | 列表页 |
| 目录URL | 目录详情页链接 | 列表页 |

> 注：不使用 `--detail` 参数时，开放状态、所属行业、更新频率、数据项相关字段为空。

### 配置参数（脚本内可修改）

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `REQUEST_DELAY` | 请求间隔（秒） | 2.5 |
| `REQUEST_TIMEOUT` | 请求超时（秒） | 30 |
| `RETRY_TIMES` | 最大重试次数 | 3 |
| `RETRY_DELAY` | 重试间隔（秒） | 5 |

---

## 数据服务爬虫 (crawl_api.py)

爬取 https://www.scdata.net.cn/oportal/api/ 的所有数据接口信息。

```bash
# 爬取所有 API 接口列表
python crawl_api.py
```

### 数据字段说明

| 字段 | 说明 |
|------|------|
| 接口名称 | 数据接口的名称 |
| 来源部门 | 提供该接口的政府部门 |
| 领域 | 数据所属领域 |
| 发布时间 | 接口首次发布时间 |
| 更新时间 | 接口最近更新时间 |
| 开放条件 | 访问该接口的条件限制 |
| 浏览量 | 页面浏览次数 |

---

## 注意事项

1. **环境激活**: 运行前必须先激活 conda 环境 `conda activate work-env`
2. **依赖安装**: 首次运行需执行 `pip install -r requirements.txt`
3. **请求频率**: 已内置请求间隔（2.5秒/页），不建议修改，避免对目标网站造成压力
4. **数据备份**: 重新运行爬虫会覆盖旧数据，如需保留请提前备份
5. **字符编码**: 输出 CSV 使用 UTF-8-sig 编码，可用 Excel 直接打开
6. **断点续传**: 中断后重新运行会自动继续，可使用 `--no-resume` 强制重新开始
7. **详情页抓取**: `--detail` 参数会显著增加爬取时间（约 6910 条 × 3 秒/条 = 6 小时），默认关闭
