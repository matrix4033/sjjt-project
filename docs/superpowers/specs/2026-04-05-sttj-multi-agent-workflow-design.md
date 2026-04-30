# STTJ 多Agent工作流设计

> 文档版本：v2.0
> 创建日期：2026-04-05
> 状态：已确认

---

## 一、设计目标

构建一套基于多Agent协作的公共数据开放治理工作流，实现：
- 数据爬取自动化
- 指标并行计算
- 报告自动生成
- 全流程可监控、可干预

---

## 二、核心架构

### 2.1 Agent团队组成

```
┌─────────────────────────────────────────────────────┐
│                    Leader Agent                      │
│              （协调整个工作流进程）                    │
└─────────────────────────────────────────────────────┘
           │              │              │
           ▼              ▼              ▼
┌─────────────────┐ ┌─────────────┐ ┌─────────────┐
│   爬取Agent     │ │ 指标分析Agent │ │ 报告生成Agent │
│  （数据获取）     │ │ 调用指标Skill │ │ 调用报告Skill │
└─────────────────┘ └─────────────┘ └─────────────┘
```

### 2.2 Agent职责定义

| Agent | 职责 | 输入 | 输出 |
|-------|------|------|------|
| Leader | 协调全流程，任务分配，进度监控内置 | 用户指令 | 任务分配、进度汇报 |
| 爬取Agent | 获取原始数据 | - | 原始数据文件 |
| 指标分析Agent | 调用指标Skill，分析指标结果 | 原始数据 | 指标分析报告 |
| 报告生成Agent | 调用报告Skill，生成最终报告 | 分析报告+模板 | 最终报告文档 |

### 2.3 Skills层（核心业务逻辑封装）

```
Skills/
├── indicators/
│   ├── _template/           # 指标Skill通用模板
│   │   ├── SKILL.md
│   │   ├── INPUT_SCHEMA.json
│   │   ├── OUTPUT_SCHEMA.json
│   │   ├── RULES.yaml
│   │   ├── PROMPT.md
│   │   └── TEST_CASE.json
│   ├── SD-01/             # 各指标Skill
│   ├── WQ-01/
│   └── ...
├── analysis/
│   ├── _template/          # 数据分析Skill通用模板
│   └── ...
└── reports/
    ├── _template/          # 报告Skill通用模板
    └── ...
```

---

## 三、工作流执行流程

### 3.1 触发方式

- **手动触发**：用户输入 `/start-workflow`
- **报告框架路径**：`template/report_framework.md`

### 3.2 执行顺序

```
1. 用户触发
   └── /start-workflow

2. Leader协调
   ├── 爬取Agent → 获取原始数据
   ├── 指标分析Agent → 调用指标Skill×N → 计算指标 + 分析问题
   └── 报告生成Agent → 调用报告Skill → 按框架生成报告

3. 用户审阅
   └── 可打回重写
```

---

## 四、通用Skill模板

### 4.1 指标Skill统一输出格式

所有指标Skill遵循统一输出Schema：

```json
{
  "skill_id": "SD-01",
  "skill_name": "敏感数据核查",
  "status": "SUCCESS|PARTIAL|FAILED|PENDING_REVIEW",
  "summary": {
    "total_records": 2300,
    "compliant_records": 2185,
    "non_compliant_records": 115,
    "compliance_rate": 95.0,
    "grade": "A",
    "coverage": 33.3
  },
  "details": [
    {
      "record_id": "xxx",
      "issue_type": "未脱敏",
      "risk_level": "高",
      "description": "..."
    }
  ],
  "metadata": {
    "calculated_at": "2026-04-05T10:00:00",
    "data_coverage": "33.3%",
    "notes": "66.7%记录数据项为空"
  }
}
```

### 4.2 指标Skill模板结构

```
indicators/_template/
├── SKILL.md              # Skill定义（名称、描述、版本）
├── INPUT_SCHEMA.json     # 输入数据格式定义
├── OUTPUT_SCHEMA.json   # 输出结果格式定义（统一格式）
├── RULES.yaml           # 业务规则配置（阈值、脱敏词表等）
├── PROMPT.md            # 分析用Prompt（可选，用于AI增强型）
└── TEST_CASE.json       # 测试用例
```

### 4.3 报告Skill模板结构

```
reports/_template/
├── SKILL.md              # Skill定义
├── INPUT_SCHEMA.json     # 接收的指标结果格式
├── OUTPUT_SCHEMA.json    # 输出的报告内容格式
├── TEMPLATE.md          # 报告框架模板
├── MAPPING.yaml         # 指标→章节映射配置
└── FORMATTING.yaml      # 格式美化规则
```

### 4.4 数据分析Skill模板结构

```
analysis/_template/
├── SKILL.md
├── INPUT_SCHEMA.json     # 接收多指标结果
├── OUTPUT_SCHEMA.json    # 输出分析洞察
├── RULES.yaml           # 分析规则（趋势、阈值告警等）
└── PROMPT.md            # 分析用Prompt
```

---

## 五、异常处理策略

| 环节 | 失败处理 |
|------|---------|
| 爬取失败 | 停止工作流，等待人工介入 |
| 指标计算 | 无超时限制，完成后继续 |
| 报告生成 | 失败即停止，等待人工介入 |

---

## 六、数据存储结构

```
STTJ/公共数据开放治理工作流/
├── config/
│   └── workflow_config.yaml      # 工作流配置
├── template/
│   └── report_framework.md      # 用户提供的报告框架
├── data/
│   ├── raw/                     # 爬取原始数据
│   ├── indicators/              # 各指标计算结果（统一格式）
│   └── report/                  # 报告草稿
├── state/
│   ├── task_queue.json          # 任务队列
│   ├── progress.json            # 各环节进度
│   └── results_manifest.json   # 结果清单
└── logs/
    └── workflow.log             # 执行日志
```

---

## 七、关键设计原则

1. **Skills与Agent解耦**：核心业务逻辑封装为Skill，Agent负责调用，不关心具体实现
2. **统一输出格式**：所有指标Skill使用统一的输出Schema，便于报告Skill消费
3. **模板驱动**：报告框架由用户提供，Agent负责数据填充和格式美化
4. **辅助功能由Agent直控**：数据加载、Schema校验、报告导出、通知等由Agent直接控制，无需独立Skill

---

## 八、下一步

- [ ] 定义各指标Skill的输入输出格式
- [ ] 补充维度→指标映射矩阵
- [ ] 补充指标→报告章节映射配置
- [ ] 实现Leader Agent的协调逻辑
- [ ] 实现各指标Skill
- [ ] 实现报告Skill

---

*本文档由多轮圆桌评审迭代生成，v2.0版本已确认*
