# CDE Tracker Skill

抓取 [国家药品监督管理局药品审评中心 (CDE)](https://www.cde.org.cn) 的"受理品种目录"公开数据，输出 JSON 和格式化 Excel 表格。

## 安装

### 方式 1：通过 npx 安装（推荐）

```bash
npx cde-tracker-skill
```

首次运行会自动安装依赖。

### 方式 2：作为 Claude Code / OpenClaw Skill 安装

将 `.skill` 文件拖入 Claude Code 的 skills 目录，或通过 skill 管理面板导入。

```bash
# 手动安装到 Claude Code
cp cde-tracker-skill.skill ~/.claude/skills/
```

### 方式 3：直接使用 Python 脚本

```bash
# 1. 安装依赖
pip3 install -r scripts/requirements.txt

# 2. 运行
python3 scripts/scrape_cde.py --output-dir ./output
```

## 环境要求

| 组件 | 版本/说明 |
|------|-----------|
| Python | 3.9 或更高 |
| Chrome | 建议最新稳定版 |
| ChromeDriver | 必须与 Chrome 主版本号严格一致 |
| Selenium | 4.x |
| openpyxl | 3.x |

## ChromeDriver 配置

```bash
# macOS (Homebrew)
brew install chromedriver

# 手动下载（需与 Chrome 版本匹配）
# https://googlechromelabs.github.io/chrome-for-testing/

# 或通过环境变量指定
export CHROMEDRIVER_PATH=/path/to/chromedriver
```

## 环境变量

复制 `.env.example` 为 `.env` 并修改：

```bash
cp .env.example .env
```

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `CHROMEDRIVER_PATH` | ChromeDriver 可执行文件路径 | 自动发现 |
| `CDE_WAF_TIMEOUT` | WAF 验证等待超时（秒） | 30 |
| `CDE_DATA_TIMEOUT` | 数据渲染等待超时（秒） | 15 |

## 使用示例

### 基础用法：抓取首页

```bash
python3 scripts/scrape_cde.py
```

输出文件:
- `cde_data.json` — 结构化数据
- `cde_data.xlsx` — 格式化 Excel 表格

### 指定输出目录

```bash
python3 scripts/scrape_cde.py --output-dir ~/Desktop/cde_data
```

### 抓取多页

```bash
# 抓取前 3 页（共 30 条记录）
python3 scripts/scrape_cde.py --pages 3
```

## 输出示例

### JSON

```json
[
  {
    "序号": "1",
    "受理号": "JYHZ2600102",
    "药品名称": "塞利尼索片",
    "药品类型": "化药",
    "申请类型": "进口再注册",
    "注册分类": "5.1",
    "企业名称": "Karyopharm Therapeutics Inc.;Catalent CTS, LLC;",
    "承办日期": "2026-04-29"
  }
]
```

### Excel

生成的 Excel 表格具有以下格式:
- 蓝底白字加粗表头
- 自动适配列宽
- 首行冻结（滚动时表头固定）
- 全表格细线边框

## 数据字段

| 字段 | 说明 | 示例 |
|------|------|------|
| 序号 | 行号 | 1 |
| 受理号 | CDE 受理编号 | JYHZ2600102 |
| 药品名称 | 药品通用名 | 塞利尼索片 |
| 药品类型 | 化药/中药/生物制品 | 化药 |
| 申请类型 | 进口再注册/仿制/补充申请等 | 进口再注册 |
| 注册分类 | 注册分类编号 | 5.1 |
| 企业名称 | 申请人/生产企业（分号分隔） | Karyopharm Therapeutics Inc.;... |
| 承办日期 | 承办日期 YYYY-MM-DD | 2026-04-29 |

## 技术原理

CDE 网站由**网宿 CloudWAF** 防护，headless 模式会被拦截。本工具使用非 headless Chrome，等待 WAF JS 挑战通过后，通过 JavaScript 枚举 `tbody#acceptVarietyInfoTbody` 的 `<td>` 元素逐格提取数据。

详细技术文档见:
- `SKILL.md` — Skill 执行指令
- `references/technical-details.md` — DOM 结构、反爬机制
- `references/troubleshooting.md` — 故障排查

## 注意事项

- **必须使用非 headless Chrome** — 采集过程中会弹出 Chrome 窗口，这是正常现象，请勿关闭
- 每次运行默认抓取首页 10 条记录，通过 `--pages` 参数可指定更多页数
- 脚本兼容 Python 3.9+

## 许可

MIT
