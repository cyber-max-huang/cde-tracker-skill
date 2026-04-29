# 故障排查

## 问题 1：提取到 0 条数据

可能原因：

- **WAF 验证未通过** — 查看浏览器窗口中是否显示了正常的 CDE 页面（有表格），还是一直白屏/验证码封面
- **网络慢** — 在 `.env` 中增大 `CDE_WAF_TIMEOUT`（默认 30s）
- **页面结构变动** — 查看 `cde_debug.png` 调试截图，检查 `tbody#acceptVarietyInfoTbody` 是否存在

## 问题 2：Chrome 窗口没有出现

确认脚本中没有开启 headless 模式。CDE 的 CloudWAF 会检测 headless 特征并返回空白页面。非 headless Chrome 是唯一可行的方案。

## 问题 3：ChromeDriver 版本不匹配

Chrome 版本更新后，ChromeDriver 可能过旧，报错：

> `session not created: This version of ChromeDriver only supports Chrome version XXX`

解决：
```bash
# macOS — 重新安装
brew upgrade chromedriver

# 或手动下载匹配版本
# https://googlechromelabs.github.io/chrome-for-testing/
```

查看 Chrome 版本：
```bash
# macOS
/Applications/Google\ Chrome.app/Contents/MacOS/Google\ Chrome --version

# 指定 ChromeDriver 路径
export CHROMEDRIVER_PATH=/path/to/chromedriver
```

## 问题 4：urllib3 NotOpenSSLWarning

非阻塞警告，忽略即可。原因是 macOS 的 LibreSSL 与 urllib3 v2 不完全兼容。

## 问题 5：Python 3.9 兼容性

脚本兼容 Python 3.9+（使用 `Optional` 而非 `X | None` 语法）。

## 问题 6：macOS 权限问题

首次运行时，macOS 可能阻止 chromedriver 运行：
```bash
# 允许运行
xattr -d com.apple.quarantine $(which chromedriver)
```
