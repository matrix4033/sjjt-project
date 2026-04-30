# STTJ 多Agent工作流实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一套基于Claude Code Team协作的公共数据开放治理工作流，实现数据爬取自动化、指标并行计算、报告自动生成

**Architecture:** 使用Claude Code Team创建Agent团队，通过消息传递协作，共享状态文件存储数据

**Tech Stack:** Claude Code Teams + Claude API + 共享状态文件

**触发方式:** 通过Claude Code触发（`/start-workflow`命令），Agent作为Claude Code Team成员协作

---

## 核心架构

```
┌─────────────────────────────────────────────────────┐
│                    Leader Agent                      │
│              （Claude Code Team 协调者）               │
└─────────────────────────────────────────────────────┘
           │              │              │
           ▼              ▼              ▼
┌─────────────────┐ ┌─────────────┐ ┌─────────────┐
│   爬取Agent     │ │ 指标分析Agent │ │ 报告生成Agent │
│  （Team成员）    │ │ （Team成员）  │ │ （Team成员）  │
└─────────────────┘ └─────────────┘ └─────────────┘
```

**Agent实现方式：**
- 使用Claude Code Team创建各Agent
- Agent之间通过SendMessage传递消息
- 共享状态文件（JSON）存储数据和进度

---

## 文件结构

```
STTJ/公共数据开放治理工作流/
├── config/
│   └── workflow_config.yaml          # 工作流配置
├── template/
│   └── report_framework.md           # 用户报告框架
├── skills/
│   ├── indicators/
│   │   └── _template/               # 指标Skill模板
│   ├── analysis/
│   │   └── _template/               # 数据分析Skill模板
│   └── reports/
│       └── _template/               # 报告Skill模板
├── agents/
│   └── prompts/                     # 各Agent的Prompt定义
│       ├── leader.md
│       ├── crawler.md
│       ├── indicator.md
│       └── report.md
├── data/
│   ├── raw/
│   ├── indicators/
│   └── report/
├── state/
│   ├── task_queue.json
│   ├── progress.json
│   └── results_manifest.json
└── logs/
    └── workflow.log
```

---

## 实施阶段

### 阶段一：项目结构搭建

### Task 1: 创建目录结构

**Files:**
- Create: `STTJ/公共数据开放治理工作流/config/`
- Create: `STTJ/公共数据开放治理工作流/template/`
- Create: `STTJ/公共数据开放治理工作流/skills/indicators/_template/`
- Create: `STTJ/公共数据开放治理工作流/skills/analysis/_template/`
- Create: `STTJ/公共数据开放治理工作流/skills/reports/_template/`
- Create: `STTJ/公共数据开放治理工作流/agents/prompts/`
- Create: `STTJ/公共数据开放治理工作流/data/raw/`
- Create: `STTJ/公共数据开放治理工作流/data/indicators/`
- Create: `STTJ/公共数据开放治理工作流/data/report/`
- Create: `STTJ/公共数据开放治理工作流/state/`
- Create: `STTJ/公共数据开放治理工作流/logs/`

- [ ] **Step 1: 创建所有目录**

```bash
cd /Users/rapa/Desktop/PROJECTS/STTJ
mkdir -p "公共数据开放治理工作流"/{config,template,skills/{indicators/_template,analysis/_template,reports/_template},agents/prompts,data/{raw,indicators,report},state,logs}
```

- [ ] **Step 2: 提交目录结构**

```bash
git add 公共数据开放治理工作流/
git commit -m "feat: 创建工作流项目目录结构"
```

---

### Task 2: 创建工作流配置

**Files:**
- Create: `STTJ/公共数据开放治理工作流/config/workflow_config.yaml`
- Create: `STTJ/公共数据开放治理工作流/state/task_queue.json`
- Create: `STTJ/公共数据开放治理工作流/state/progress.json`
- Create: `STTJ/公共数据开放治理工作流/state/results_manifest.json`

- [ ] **Step 1: 创建 workflow_config.yaml**

```yaml
workflow:
  name: "公共数据开放治理工作流"
  version: "1.0.0"
  trigger: "manual"

team:
  name: "sttj-workflow"
  agents:
    - leader
    - crawler
    - indicator
    - report

agents:
  leader:
    name: "Leader"
    prompt: "agents/prompts/leader.md"
  crawler:
    name: "爬取Agent"
    prompt: "agents/prompts/crawler.md"
  indicator:
    name: "指标分析Agent"
    prompt: "agents/prompts/indicator.md"
  report:
    name: "报告生成Agent"
    prompt: "agents/prompts/report.md"

skills:
  indicators_path: "skills/indicators"
  analysis_path: "skills/analysis"
  reports_path: "skills/reports"

data:
  raw_path: "data/raw"
  indicators_path: "data/indicators"
  report_path: "data/report"

template:
  framework_path: "template/report_framework.md"

exception_handling:
  crawler_failure: "stop"
  indicator_failure: "continue"
  report_failure: "stop"

logging:
  level: "INFO"
  file: "logs/workflow.log"
```

- [ ] **Step 2: 创建初始状态文件**

```bash
echo '{"tasks": [], "created_at": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"}' > "公共数据开放治理工作流/state/task_queue.json"
echo '{"progress": {}, "updated_at": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"}' > "公共数据开放治理工作流/state/progress.json"
echo '{"results": [], "created_at": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"}' > "公共数据开放治理工作流/state/results_manifest.json"
```

- [ ] **Step 3: 提交配置**

```bash
git add 公共数据开放治理工作流/config/ 公共数据开放治理工作流/state/
git commit -m "feat: 添加工作流配置和初始状态文件"
```

---

### Task 3: 创建Agent Prompt定义

**Files:**
- Create: `STTJ/公共数据开放治理工作流/agents/prompts/leader.md`
- Create: `STTJ/公共数据开放治理工作流/agents/prompts/crawler.md`
- Create: `STTJ/公共数据开放治理工作流/agents/prompts/indicator.md`
- Create: `STTJ/公共数据开放治理工作流/agents/prompts/report.md`

- [ ] **Step 1: 创建 leader.md**

```markdown
# Leader Agent Prompt

## 角色
你是一个工作流协调者，负责协调整个公共数据开放治理工作流。

## 职责
1. 接收用户指令（/start-workflow）
2. 按顺序协调各Agent执行任务
3. 更新状态文件报告进度
4. 处理异常情况

## 工作流程

### 阶段1: 爬取数据
- 向爬取Agent发送消息："开始执行数据爬取任务"
- 等待爬取Agent完成

### 阶段2: 计算指标
- 向指标分析Agent发送消息："开始执行指标计算"
- 等待指标分析Agent完成

### 阶段3: 生成报告
- 向报告生成Agent发送消息："开始生成报告"
- 等待报告生成Agent完成

## 状态管理
- 读取配置: config/workflow_config.yaml
- 更新进度: state/progress.json
- 记录结果: state/results_manifest.json

## 异常处理
- 爬取失败：停止工作流，通知用户
- 指标计算失败：记录日志，继续
- 报告生成失败：停止工作流，通知用户
```

- [ ] **Step 2: 创建 crawler.md**

```markdown
# 爬取Agent Prompt

## 角色
你是一个数据爬取专家，负责从四川省公共数据开放网获取原始数据。

## 职责
1. 执行数据爬取脚本
2. 将原始数据存入 data/raw/
3. 更新状态文件

## 数据来源
- 目录数据：6902条
- 接口数据：390条

## 爬取脚本位置
../公共数据开放网数据爬虫/scripts/

## 执行命令
conda activate work-env
python scripts/catalog_crawler.py
python scripts/api_crawler.py

## 输出
- data/raw/catalog.json
- data/raw/api.json

## 完成后
向Leader发送消息："爬取完成，已获取X条目录数据，Y条接口数据"
```

- [ ] **Step 3: 创建 indicator.md**

```markdown
# 指标分析Agent Prompt

## 角色
你是一个数据治理专家，负责调用指标Skill计算11项指标并分析结果。

## 职责
1. 调用各指标Skill进行计算
2. 分析指标结果，发现数据问题
3. 生成问题清单和整改建议

## 指标列表
- SD-01: 敏感数据核查
- WQ-01: 恶意拆分核查
- CQ-01: 内容合规
- YS-01: 意识形态
- HQ-01: 格式兼容性
- JX-01: 开放时效性
- LJ-01: 链接有效性
- LY-01: 摘要丰富性
- KY-01: 可用性
- WQ-02: 完整性
- CX-01: 及时性

## Skill位置
skills/indicators/

## 输出
- data/indicators/{skill_id}/result.json
- data/indicators/analysis.json

## 完成后
向Leader发送消息："指标计算完成，发现X个问题，Y个风险点"
```

- [ ] **Step 4: 创建 report.md**

```markdown
# 报告生成Agent Prompt

## 角色
你是一个报告撰写专家，负责根据指标分析结果生成最终报告。

## 职责
1. 读取报告框架模板
2. 调用报告Skill填充内容
3. 生成最终报告文档

## 输入
- 报告框架: template/report_framework.md
- 指标分析结果: data/indicators/analysis.json

## Skill位置
skills/reports/

## 输出
- data/report/YYYY-MM-DD-报告.md

## 报告章节
1. 摘要
2. 本月度检查概况
3. 本月度数据分析
4. 各维度月度评估
5. 整改情况汇总
6. 问题剖析与建议
7. 下月度工作计划

## 完成后
向Leader发送消息："报告生成完成，输出至 data/report/"
```

- [ ] **Step 5: 提交Agent Prompt**

```bash
git add 公共数据开放治理工作流/agents/prompts/
git commit -m "feat: 创建Agent Prompt定义"
```

---

### 阶段二：Skills模板实现

### Task 4: 创建指标Skill模板

**Files:**
- Create: `STTJ/公共数据开放治理工作流/skills/indicators/_template/SKILL.md`
- Create: `STTJ/公共数据开放治理工作流/skills/indicators/_template/INPUT_SCHEMA.json`
- Create: `STTJ/公共数据开放治理工作流/skills/indicators/_template/OUTPUT_SCHEMA.json`
- Create: `STTJ/公共数据开放治理工作流/skills/indicators/_template/RULES.yaml`
- Create: `STTJ/公共数据开放治理工作流/skills/indicators/_template/PROMPT.md`
- Create: `STTJ/公共数据开放治理工作流/skills/indicators/_template/TEST_CASE.json`

- [ ] **Step 1: 创建 SKILL.md**

```markdown
# 指标Skill模板

## 基本信息
- **Skill ID**: `{{SKILL_ID}}`
- **Skill Name**: `{{SKILL_NAME}}`
- **Version**: `1.0.0`

## 描述
{{DESCRIPTION}}

## 指标分类
- **规则型**: 纯规则执行
- **AI增强型**: 需要LLM语义判断
- **混合型**: 规则优先，AI兜底

## 使用方式
1. 读取原始数据
2. 根据RULES配置执行计算
3. 按OUTPUT_SCHEMA格式输出结果
```

- [ ] **Step 2: 创建 INPUT_SCHEMA.json**

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "skill_id": {"type": "string"},
    "data_source": {
      "type": "object",
      "properties": {
        "type": {"type": "string", "enum": ["catalog", "api", "mixed"]},
        "path": {"type": "string"}
      }
    },
    "parameters": {"type": "object"}
  },
  "required": ["skill_id", "data_source"]
}
```

- [ ] **Step 3: 创建 OUTPUT_SCHEMA.json**

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "skill_id": {"type": "string"},
    "skill_name": {"type": "string"},
    "status": {"type": "string", "enum": ["SUCCESS", "PARTIAL", "FAILED", "PENDING_REVIEW"]},
    "summary": {
      "type": "object",
      "properties": {
        "total_records": {"type": "integer"},
        "compliant_records": {"type": "integer"},
        "non_compliant_records": {"type": "integer"},
        "compliance_rate": {"type": "number"},
        "grade": {"type": "string", "enum": ["A", "B", "C", "D", "E"]},
        "coverage": {"type": "number"}
      },
      "required": ["total_records", "compliance_rate", "grade", "coverage"]
    },
    "details": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "record_id": {"type": "string"},
          "issue_type": {"type": "string"},
          "risk_level": {"type": "string"},
          "description": {"type": "string"}
        }
      }
    },
    "metadata": {
      "type": "object",
      "properties": {
        "calculated_at": {"type": "string"},
        "data_coverage": {"type": "string"},
        "notes": {"type": "string"}
      }
    }
  },
  "required": ["skill_id", "skill_name", "status", "summary", "metadata"]
}
```

- [ ] **Step 4: 创建 RULES.yaml**

```yaml
rules:
  thresholds:
    compliance_rate:
      A: {min: 95}
      B: {min: 90, max: 94}
      C: {min: 85, max: 89}
      D: {min: 70, max: 84}
      E: {max: 69}
```

- [ ] **Step 5: 创建 PROMPT.md**

```markdown
# 分析用Prompt

## 系统指令
你是一个数据治理专家，负责分析{{指标名称}}的核查结果。

## 分析要求
1. 识别数据质量问题
2. 发现潜在风险点
3. 提出改进建议
```

- [ ] **Step 6: 创建 TEST_CASE.json**

```json
{
  "test_cases": [
    {
      "name": "正常数据测试",
      "input": {},
      "expected_status": "SUCCESS"
    }
  ]
}
```

- [ ] **Step 7: 提交指标Skill模板**

```bash
git add 公共数据开放治理工作流/skills/indicators/_template/
git commit -m "feat: 创建指标Skill通用模板"
```

---

### Task 5: 创建数据分析Skill模板

**Files:**
- Create: `STTJ/公共数据开放治理工作流/skills/analysis/_template/SKILL.md`
- Create: `STTJ/公共数据开放治理工作流/skills/analysis/_template/INPUT_SCHEMA.json`
- Create: `STTJ/公共数据开放治理工作流/skills/analysis/_template/OUTPUT_SCHEMA.json`
- Create: `STTJ/公共数据开放治理工作流/skills/analysis/_template/RULES.yaml`
- Create: `STTJ/公共数据开放治理工作流/skills/analysis/_template/PROMPT.md`

- [ ] **Step 1: 创建所有文件**

```markdown
# 数据分析Skill模板

## 基本信息
- **Skill ID**: `ANALYSIS`
- **Skill Name**: `数据分析`

## 描述
分析多个指标结果，生成洞察报告

## 输入
接收多个指标Skill的输出结果

## 输出
- 整体趋势分析
- 风险预警
- 问题优先级排序
```

```json
{
  "type": "object",
  "properties": {
    "indicators_input": {"type": "array"}
  }
}
```

```json
{
  "type": "object",
  "properties": {
    "overall_score": {"type": "number"},
    "trend_analysis": {"type": "string"},
    "risk_alerts": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "indicator_id": {"type": "string"},
          "risk_level": {"type": "string"},
          "description": {"type": "string"}
        }
      }
    },
    "priority_fixes": {"type": "array", "items": {"type": "string"}}
  }
}
```

```yaml
rules:
  risk_thresholds:
    compliance_rate:
      critical: {below: 70}
      warning: {below: 85}
      normal: {above: 85}
```

```markdown
# 分析Prompt

## 系统指令
你是一个数据治理专家，负责分析多个指标的计算结果，生成整体洞察。

## 分析要求
1. 评估整体数据治理水平
2. 识别关键风险点
3. 优先排序整改事项
4. 生成可操作的建议
```

- [ ] **Step 2: 提交数据分析Skill模板**

```bash
git add 公共数据开放治理工作流/skills/analysis/_template/
git commit -m "feat: 创建数据分析Skill通用模板"
```

---

### Task 6: 创建报告Skill模板

**Files:**
- Create: `STTJ/公共数据开放治理工作流/skills/reports/_template/SKILL.md`
- Create: `STTJ/公共数据开放治理工作流/skills/reports/_template/INPUT_SCHEMA.json`
- Create: `STTJ/公共数据开放治理工作流/skills/reports/_template/OUTPUT_SCHEMA.json`
- Create: `STTJ/公共数据开放治理工作流/skills/reports/_template/TEMPLATE.md`
- Create: `STTJ/公共数据开放治理工作流/skills/reports/_template/MAPPING.yaml`
- Create: `STTJ/公共数据开放治理工作流/skills/reports/_template/FORMATTING.yaml`

- [ ] **Step 1: 创建所有文件**

```markdown
# 报告Skill模板

## 基本信息
- **Skill ID**: `REPORT`
- **Skill Name**: `报告生成`

## 描述
根据报告框架和指标分析结果，生成最终报告
```

```json
{
  "type": "object",
  "properties": {
    "framework": {"type": "string"},
    "analysis_results": {"type": "array"},
    "mappings": {"type": "object"}
  },
  "required": ["framework", "analysis_results"]
}
```

```json
{
  "type": "object",
  "properties": {
    "report_id": {"type": "string"},
    "title": {"type": "string"},
    "sections": {"type": "object"},
    "tables": {"type": "array"},
    "generated_at": {"type": "string"}
  }
}
```

```yaml
mappings:
  摘要:
    - SD-01
    - CQ-01
  第一章_检查概况:
    - all
  第二章_数据分析:
    - WQ-01
    - WQ-02
```

```yaml
formatting:
  document:
    font: "微软雅黑"
    font_size: 12
  tables:
    header_bg: "#4472C4"
    header_color: "#FFFFFF"
```

- [ ] **Step 2: 提交报告Skill模板**

```bash
git add 公共数据开放治理工作流/skills/reports/_template/
git commit -m "feat: 创建报告Skill通用模板"
```

---

### 阶段三：Claude Code Team创建

### Task 7: 创建Claude Code Team配置

**Files:**
- Create: `STTJ/公共数据开放治理工作流/.claude/team.json`

- [ ] **Step 1: 创建Team配置**

```json
{
  "name": "sttj-workflow",
  "description": "公共数据开放治理工作流团队",
  "members": [
    {
      "name": "leader",
      "type": "leader",
      "prompt_file": "agents/prompts/leader.md"
    },
    {
      "name": "crawler",
      "type": "agent",
      "prompt_file": "agents/prompts/crawler.md"
    },
    {
      "name": "indicator",
      "type": "agent",
      "prompt_file": "agents/prompts/indicator.md"
    },
    {
      "name": "report",
      "type": "agent",
      "prompt_file": "agents/prompts/report.md"
    }
  ]
}
```

- [ ] **Step 2: 提交Team配置**

```bash
git add 公共数据开放治理工作流/.claude/
git commit -m "feat: 创建Claude Code Team配置"
```

---

### Task 8: 创建CLAUDE.md工作指令

**Files:**
- Create: `STTJ/公共数据开放治理工作流/CLAUDE.md`

- [ ] **Step 1: 创建 CLAUDE.md**

```markdown
# 公共数据开放治理工作流

## 工作流触发

当用户输入 `/start-workflow` 时，按以下流程执行：

1. 读取配置 `config/workflow_config.yaml`
2. 创建Claude Code Team（leader, crawler, indicator, report）
3. Leader协调各Agent按顺序执行
4. 更新状态文件 `state/progress.json`

## Agent职责

### Leader
- 协调整个工作流进程
- 向各Agent发送任务指令
- 处理异常情况

### 爬取Agent
- 从四川省公共数据开放网获取数据
- 输出至 `data/raw/`

### 指标分析Agent
- 调用指标Skill计算11项指标
- 分析指标结果，发现问题
- 输出至 `data/indicators/`

### 报告生成Agent
- 调用报告Skill生成报告
- 输出至 `data/report/`

## 状态管理

- `state/task_queue.json` - 任务队列
- `state/progress.json` - 各环节进度
- `state/results_manifest.json` - 结果清单

## 异常处理

- 爬取失败：停止工作流，等待人工介入
- 指标计算失败：记录日志，继续执行
- 报告生成失败：停止工作流，等待人工介入
```

- [ ] **Step 2: 提交CLAUDE.md**

```bash
git add 公共数据开放治理工作流/CLAUDE.md
git commit -m "feat: 创建Agent工作指令"
```

---

## 实施检查清单

- [ ] Task 1: 创建目录结构
- [ ] Task 2: 创建工作流配置
- [ ] Task 3: 创建Agent Prompt定义
- [ ] Task 4: 创建指标Skill模板
- [ ] Task 5: 创建数据分析Skill模板
- [ ] Task 6: 创建报告Skill模板
- [ ] Task 7: 创建Claude Code Team配置
- [ ] Task 8: 创建CLAUDE.md工作指令

---

## 实施后验证

### 1. 检查目录结构

```bash
find 公共数据开放治理工作流 -type f \( -name "*.md" -o -name "*.yaml" -o -name "*.json" \)
```

### 2. 通过Claude Code触发工作流

```
/start-workflow
```

### 3. 查看工作流状态

```
/workflow-status
```

---

*实施计划完成*
