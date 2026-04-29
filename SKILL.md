---
name: cde-tracker-skill
description: 抓取国家药品监督管理局药品审评中心(CDE)受理品种目录数据。当用户需要查询CDE药品注册申报信息、药品审评进度、受理品种目录，或提到"CDE"、"药审中心"、"药品审批"、"受理号"、"药品注册"时使用此技能。支持输出JSON和格式化Excel表格。
argument-hint: "<输出目录路径 (可选)>"
---

# CDE 受理品种目录 数据采集

抓取 [国家药品监督管理局药品审评中心 (CDE)](https://www.cde.org.cn) 的"受理品种目录"公开数据，输出 JSON 和格式化 Excel 表格。

## 使用方式

```
/cde-tracker-skill [输出目录]
```

如果不指定输出目录，默认输出到当前工作目录。

## 执行流程

### 1. 环境检查

运行前确认：
- Python 3.9+ 已安装
- Chrome 浏览器已安装
- ChromeDriver 已安装且版本与 Chrome 匹配

安装 Python 依赖：
```bash
pip3 install -r scripts/requirements.txt
```

### 2. 运行采集

```bash
python3 scripts/scrape_cde.py --output-dir <输出目录>
```

脚本会自动：
1. 查找 ChromeDriver（环境变量 → PATH → webdriver-manager 缓存 → Homebrew）
2. 启动非 headless Chrome（CDE 有 WAF 防护，headless 会被拦截）
3. 打开 CDE 页面并等待 CloudWAF JS 挑战通过（约 20-30 秒）
4. 等待 LayUI 模板引擎渲染数据表格
5. 提取 tbody#acceptVarietyInfoTbody 中的 8 列数据
6. 输出 `cde_data.json` 和 `cde_data.xlsx`

### 3. 输出文件

| 文件 | 格式 | 说明 |
|------|------|------|
| `cde_data.json` | JSON 数组 | 结构化数据，每行 8 个字段 |
| `cde_data.xlsx` | Excel 表格 | 蓝底白字表头、自动列宽、首行冻结 |

### 4. 结果解读

将采集结果呈现给用户，包含：
- 本次采集到的记录数量
- 数据日期范围（承办日期列）
- 按药品类型/申请类型的简要分类统计
- 如有异常（0 条记录、字段缺失），参考 `references/troubleshooting.md` 排查

## 数据字段

| 字段 | 说明 | 示例 |
|------|------|------|
| 序号 | 行号 | 1 |
| 受理号 | CDE 受理编号，前缀代表申报类型 | JYHZ2600102 |
| 药品名称 | 药品通用名 | 塞利尼索片 |
| 药品类型 | 化药/中药/治疗用生物制品等 | 化药 |
| 申请类型 | 进口再注册/仿制/补充申请等 | 进口再注册 |
| 注册分类 | 注册分类编号 | 5.1 |
| 企业名称 | 申请人/生产企业（分号分隔） | Karyopharm Therapeutics Inc.;... |
| 承办日期 | 承办日期 (YYYY-MM-DD) | 2026-04-29 |

## 受理号前缀速查

| 前缀 | 含义 |
|------|------|
| JYHZ | 进口药品再注册 |
| CYHS | 化学药品仿制申请 |
| CYZB | 中药补充申请 |
| CYHB | 化学药品补充申请 |
| JYSB | 进口生物制品补充申请 |
| CXHS | 化学药品创新药申请 |
| CXSS | 生物制品创新药申请 |

## 配置

### 环境变量

在 `.env` 文件中配置（可选）：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `CHROMEDRIVER_PATH` | ChromeDriver 可执行文件路径 | 自动发现 |
| `CDE_WAF_TIMEOUT` | WAF 验证等待超时（秒） | 30 |
| `CDE_DATA_TIMEOUT` | 数据渲染等待超时（秒） | 15 |

### ChromeDriver 安装

```bash
# macOS (Homebrew)
brew install chromedriver

# 手动下载（需与 Chrome 版本匹配）
# https://googlechromelabs.github.io/chrome-for-testing/

# 或通过环境变量指定
export CHROMEDRIVER_PATH=/path/to/chromedriver
```

## 注意事项

- **必须使用非 headless Chrome** — CDE 部署了网宿 CloudWAF，所有 headless 方案均会被拦截
- 采集过程中会弹出 Chrome 窗口，这是正常现象，请勿关闭
- 每次运行抓取首页 10 条记录，如需全量数据请修改脚本添加分页循环
- 脚本兼容 Python 3.9+（不使用 `X | None` 语法）
- 如遇问题，参考 `references/troubleshooting.md`
