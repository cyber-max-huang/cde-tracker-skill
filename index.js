#!/usr/bin/env node

/**
 * CDE Tracker Skill — Node.js 入口
 *
 * 检查环境依赖并调用 Python 采集脚本。
 * 用法:
 *   npx cde-tracker-skill [--output-dir <dir>] [--pages <n>]
 *   node index.js [--output-dir <dir>] [--pages <n>]
 */

const { execSync, spawn } = require("child_process");
const path = require("path");
const fs = require("fs");

const SCRIPT_DIR = path.join(__dirname, "scripts");
const PYTHON_SCRIPT = path.join(SCRIPT_DIR, "scrape_cde.py");
const REQUIREMENTS = path.join(SCRIPT_DIR, "requirements.txt");

function findPython() {
  const candidates = ["python3", "python"];
  for (const cmd of candidates) {
    try {
      execSync(`${cmd} --version`, { stdio: "pipe" });
      return cmd;
    } catch (_) {
      continue;
    }
  }
  return null;
}

function ensureDependencies(pythonCmd) {
  console.log("检查 Python 依赖...");
  try {
    execSync(
      `${pythonCmd} -c "import selenium; import openpyxl"`,
      { stdio: "pipe" }
    );
    console.log("  依赖已就绪");
  } catch (_) {
    console.log("  正在安装依赖...");
    execSync(`${pythonCmd} -m pip install -r "${REQUIREMENTS}"`, {
      stdio: "inherit",
    });
  }
}

function main() {
  const pythonCmd = findPython();
  if (!pythonCmd) {
    console.error("错误: 未找到 Python 3。请安装 Python 3.9 或更高版本。");
    console.error("  macOS: brew install python@3");
    console.error("  或访问: https://www.python.org/downloads/");
    process.exit(1);
  }

  ensureDependencies(pythonCmd);

  // 传递所有命令行参数到 Python 脚本
  const args = process.argv.slice(2);
  const child = spawn(pythonCmd, [PYTHON_SCRIPT, ...args], {
    stdio: "inherit",
    cwd: __dirname,
  });

  child.on("exit", (code) => {
    process.exit(code || 0);
  });
}

main();
