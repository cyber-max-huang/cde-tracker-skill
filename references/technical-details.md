# CDE 页面技术细节

## 页面加载流程

```
用户访问 URL
    │
    ▼
CloudWAF 拦截（HTTP 202）
    │
    ▼
浏览器执行 JS 挑战（加密计算，~1-3s）
    │
    ▼
WAF 验证通过，返回真实页面
    │
    ▼
LayUI 模板引擎渲染表格（异步 AJAX，~1-2s）
    │
    ▼
tbody#acceptVarietyInfoTbody 出现数据行
```

## DOM 结构

数据表格位于 `div.tableDataBox > table.layui-table.txt-center` 内：

```html
<tbody id="acceptVarietyInfoTbody">
  <tr>
    <td>1</td>              <!-- 序号 -->
    <td>JYHZ2600102</td>    <!-- 受理号 -->
    <td>塞利尼索片</td>      <!-- 药品名称 -->
    <td>化药</td>            <!-- 药品类型 -->
    <td>进口再注册</td>       <!-- 申请类型 -->
    <td>5.1</td>             <!-- 注册分类 -->
    <td>Karyopharm Therapeutics Inc.;...</td>  <!-- 企业名称 -->
    <td>2026-04-29</td>      <!-- 承办日期 -->
  </tr>
  ...
</tbody>
```

## 反爬机制

CDE 由 **网宿 CloudWAF** 防护，具备以下检测能力：

| 检测维度 | 特征 | 绕过方式 |
|----------|------|----------|
| `navigator.webdriver` | Headless Chrome 暴露此属性 | `--disable-blink-features=AutomationControlled` |
| `window.chrome` | 检测 Chrome 对象完整性 | 非 headless 模式自然通过 |
| `window.outerWidth/outerHeight` | 检测窗口尺寸 | `--window-size=1920,1080` |
| Canvas fingerprinting | JS 挑战 + 加密签名 | 非 headless Chrome 自然通过 |

**关键原则：不要使用 headless 模式。** 测试过的所有 headless 绕过方案（CDP 注入、undetected-chromedriver）在此 WAF 上均失败。

## 数据提取策略

**不要解析 body text。** 表格字段间距不固定，正则/分词会错位。

```python
# ✅ 正确：从 <td> 逐格提取
records = driver.execute_script("""
    const tbody = document.getElementById('acceptVarietyInfoTbody');
    return Array.from(tbody.querySelectorAll('tr')).map(tr =>
        Array.from(tr.querySelectorAll('td')).map(td => td.textContent.trim())
    );
""")

# ❌ 错误：从 body text 正则解析（字段粘连）
text = driver.find_element(By.TAG_NAME, "body").text
```

## 受理号前缀

| 前缀 | 含义 |
|------|------|
| JYHZ | 进口药品再注册 |
| CYHS | 化学药品仿制申请 |
| CYZB | 中药补充申请 |
| CYHB | 化学药品补充申请 |
| JYSB | 进口生物制品补充申请 |
| CXHS | 化学药品创新药申请 |
| CXSS | 生物制品创新药申请 |

## 分页扩展

如需抓取全部记录，可使用分页循环。页面使用 LayUI 分页组件：

```python
from selenium.webdriver.common.by import By
import time

while True:
    records = scrape_page(driver)
    all_records.extend(records)

    next_btn = driver.find_element(By.CSS_SELECTOR, ".layui-laypage-next")
    if "layui-laypage-disabled" in next_btn.get_attribute("class"):
        break
    next_btn.click()
    time.sleep(3)
```

本技能已内置分页支持，通过 `--pages` 参数指定页数即可。
