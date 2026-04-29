"""
CDE 受理品种目录 数据采集
======================

抓取 国家药品监督管理局药品审评中心 (cde.org.cn) 的"受理品种目录"首页数据。
目标表格: 受理品种目录，每页 10 条记录，8 列字段。

用法:
    python3 scrape_cde.py [--output-dir <目录>] [--pages <页数>]

注意事项:
  - CDE 部署了 CloudWAF（网宿），headless 模式会被屏蔽
  - 必须使用非 headless Chrome，等待 WAF JS 挑战通过（~20-30s）
  - 数据在 LayUI 模板引擎渲染的 tbody#acceptVarietyInfoTbody 中
"""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# ── .env 加载 ────────────────────────────────────────────────────

def load_dotenv() -> None:
    """加载 .env 文件中的环境变量（不覆盖已有变量）。"""
    script_dir = Path(__file__).resolve().parent.parent
    env_path = script_dir / ".env"
    if not env_path.exists():
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key not in os.environ:
                os.environ[key] = val

load_dotenv()

# ── 配置 ──────────────────────────────────────────────────────

URL = "https://www.cde.org.cn/main/xxgk/listpage/9f9c74c73e0f8f56a8bfbc646055026d"

WAF_WAIT_SECONDS = int(os.environ.get("CDE_WAF_TIMEOUT", "30"))
DATA_WAIT_SECONDS = int(os.environ.get("CDE_DATA_TIMEOUT", "15"))

COLUMNS = ["序号", "受理号", "药品名称", "药品类型",
           "申请类型", "注册分类", "企业名称", "承办日期"]


# ── ChromeDriver 发现 ─────────────────────────────────────────

def find_chromedriver() -> Optional[str]:
    """自动查找 chromedriver，返回可执行文件路径或 None。"""
    # 1. 环境变量
    env_path = os.environ.get("CHROMEDRIVER_PATH")
    if env_path and Path(env_path).is_file():
        return env_path

    # 2. 系统 PATH
    path = shutil.which("chromedriver")
    if path:
        return path

    # 3. webdriver-manager 缓存
    wdm_root = Path.home() / ".wdm" / "drivers" / "chromedriver"
    if wdm_root.exists():
        for driver_file in wdm_root.rglob("chromedriver*"):
            if driver_file.is_file() and os.access(driver_file, os.X_OK):
                return str(driver_file)

    # 4. Homebrew
    brew_paths = [
        Path("/opt/homebrew/bin/chromedriver"),
        Path("/usr/local/bin/chromedriver"),
    ]
    for p in brew_paths:
        if p.is_file():
            return str(p)

    return None


# ── 浏览器启动 ────────────────────────────────────────────────

def create_driver(chromedriver_path: Optional[str]) -> webdriver.Chrome:
    """创建非 headless Chrome WebDriver 实例。"""
    options = Options()

    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    # 注意: 不要开启 headless —— CDE 的 WAF 会检测并返回空页面

    if chromedriver_path:
        service = Service(executable_path=chromedriver_path)
    else:
        service = Service()

    return webdriver.Chrome(service=service, options=options)


# ── 数据提取 ──────────────────────────────────────────────────

def extract_table_data(driver: webdriver.Chrome) -> list[dict]:
    """从 tbody#acceptVarietyInfoTbody 的 <td> 元素逐格提取数据。"""
    return driver.execute_script("""
        const tbody = document.getElementById('acceptVarietyInfoTbody');
        if (!tbody) return [];

        const columns = ['序号', '受理号', '药品名称', '药品类型',
                         '申请类型', '注册分类', '企业名称', '承办日期'];
        const result = [];

        for (const tr of tbody.querySelectorAll('tr')) {
            const tds = tr.querySelectorAll('td');
            if (tds.length === 0) continue;

            const row = {};
            tds.forEach((td, index) => {
                if (index < columns.length) {
                    row[columns[index]] = td.textContent.trim();
                }
            });
            result.push(row);
        }
        return result;
    """)


# ── 分页操作 ──────────────────────────────────────────────────

def click_next_page(driver: webdriver.Chrome) -> bool:
    """点击 LayUI 分页的"下一页"按钮。返回 True 表示成功翻页。"""
    try:
        next_btn = driver.find_element(By.CSS_SELECTOR, ".layui-laypage-next")
        if "layui-laypage-disabled" in next_btn.get_attribute("class"):
            return False
        next_btn.click()
        time.sleep(3)
        return True
    except Exception:
        return False


def scrape_page(driver: webdriver.Chrome) -> list[dict]:
    """抓取当前页数据并等待渲染完成。"""
    try:
        WebDriverWait(driver, DATA_WAIT_SECONDS).until(
            lambda d: d.execute_script(
                "const tb = document.getElementById('acceptVarietyInfoTbody');"
                "const trs = tb ? tb.querySelectorAll('tr') : [];"
                "return trs.length > 0 && trs[0].querySelectorAll('td').length >= 5;"
            )
        )
    except Exception:
        print("  警告: 数据渲染超时，尝试继续...")
    return extract_table_data(driver)


# ── Excel 导出 ──────────────────────────────────────────────────

def export_to_excel(records: list[dict], output_path: Path) -> None:
    """将记录导出为格式清晰的 Excel 表格。"""
    wb = Workbook()
    ws = wb.active
    ws.title = "受理品种目录"

    header_font = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    cell_font = Font(name="微软雅黑", size=10)
    cell_alignment = Alignment(vertical="center")
    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for col_idx, col_name in enumerate(COLUMNS, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = thin_border

    for row_idx, record in enumerate(records, 2):
        for col_idx, col_name in enumerate(COLUMNS, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=record.get(col_name, ""))
            cell.font = cell_font
            cell.alignment = cell_alignment
            cell.border = thin_border

    for col_idx, col_name in enumerate(COLUMNS, 1):
        max_width = len(col_name) * 2
        for row_idx in range(2, len(records) + 2):
            cell_value = ws.cell(row=row_idx, column=col_idx).value or ""
            cell_width = len(str(cell_value)) * 1.3
            max_width = max(max_width, cell_width)
        col_letter = get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = min(max_width + 2, 60)

    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 28

    wb.save(output_path)
    print(f"Excel 表格已保存 → {output_path}")


# ── 打印结果 ──────────────────────────────────────────────────

def print_table(records: list[dict]) -> None:
    """在终端打印结果表格。"""
    widths = [4, 16, 30, 16, 12, 8, 40, 12]
    sep = "=" * (sum(w + 1 for w in widths))
    print(f"\n{sep}")
    for h, w in zip(COLUMNS, widths):
        print(f"{h:<{w}}", end=" ")
    print(f"\n{sep}")
    for r in records:
        for h, w in zip(COLUMNS, widths):
            print(f"{r.get(h, ''):<{w}}", end=" ")
        print()
    print(sep)


# ── 主流程 ────────────────────────────────────────────────────

def scrape(output_dir: str = ".", pages: int = 1) -> list[dict]:
    """执行数据采集，返回记录列表。同时保存 JSON 和 Excel 文件。

    Args:
        output_dir: 输出目录路径
        pages: 抓取页数（每页 10 条），1 表示仅首页

    Returns:
        采集到的记录列表
    """
    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    chromedriver_path = find_chromedriver()

    if not chromedriver_path:
        print("错误: 找不到 chromedriver")
        print("")
        print("解决方法:")
        print("  1. brew install chromedriver  (Homebrew)")
        print("  2. 手动下载: https://googlechromelabs.github.io/chrome-for-testing/")
        print("  3. 设置环境变量: CHROMEDRIVER_PATH=/path/to/chromedriver")
        sys.exit(1)

    print(f"ChromeDriver: {chromedriver_path}")
    print("正在启动浏览器（非 headless 模式）...")
    driver = create_driver(chromedriver_path)
    all_records: list[dict] = []

    try:
        print(f"正在打开: {URL}")
        driver.get(URL)

        # 等待 WAF JS 挑战通过
        print("等待 WAF JavaScript 挑战通过...")
        start_time = time.time()
        while time.time() - start_time < WAF_WAIT_SECONDS:
            try:
                tbody = driver.find_element(By.ID, "acceptVarietyInfoTbody")
                rows = tbody.find_elements(By.TAG_NAME, "tr")
                if rows:
                    elapsed = time.time() - start_time
                    print(f"  页面就绪（用时 {elapsed:.0f}s, 找到 {len(rows)} 行）")
                    break
            except Exception:
                pass
            time.sleep(1)

        # 逐页采集
        for page_num in range(1, pages + 1):
            if page_num > 1:
                print(f"\n正在翻到第 {page_num} 页...")
                if not click_next_page(driver):
                    print(f"  无法翻页，第 {page_num} 页不存在，停止采集。")
                    break

            print(f"提取第 {page_num} 页数据...")
            records = scrape_page(driver)

            if not records:
                print(f"  警告: 第 {page_num} 页未提取到数据")
                if page_num == 1:
                    print("可能原因:")
                    print("  1. WAF 验证未通过")
                    print("  2. 网络延迟——增大 CDE_WAF_TIMEOUT")
                    print("  3. 页面结构变动")
                    driver.save_screenshot(str(out_dir / "cde_debug.png"))
                    print("  已保存调试截图到 cde_debug.png")
                break

            # 重新编号（多页场景下序号连续）
            offset = len(all_records)
            for i, r in enumerate(records):
                all_records.append(r)

        if not all_records:
            print("错误: 未提取到任何数据。")
            sys.exit(1)

        # 保存 JSON
        json_path = out_dir / "cde_data.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(all_records, f, ensure_ascii=False, indent=2)
        print(f"JSON 数据已保存 → {json_path}")

        # 保存 Excel
        xlsx_path = out_dir / "cde_data.xlsx"
        export_to_excel(all_records, xlsx_path)

        # 打印结果
        print_table(all_records)
        print(f"\n成功提取 {len(all_records)} 条记录（{pages} 页）")

        return all_records

    finally:
        driver.quit()
        print("浏览器已关闭。")


# ── CLI 入口 ──────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="CDE 受理品种目录 数据采集"
    )
    parser.add_argument(
        "--output-dir", "-o",
        default=".",
        help="输出目录（默认: 当前目录）"
    )
    parser.add_argument(
        "--pages", "-p",
        type=int,
        default=1,
        help="抓取页数，每页 10 条（默认: 1）"
    )
    args = parser.parse_args()
    scrape(output_dir=args.output_dir, pages=args.pages)


if __name__ == "__main__":
    main()
