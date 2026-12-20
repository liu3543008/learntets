# 文件路径：scripts/check_python.py
import subprocess
import sys
import json
import os


def ensure_tools():
    """确保检查工具已安装"""
    for pkg in ["flake8", "radon"]:
        try:
            __import__(pkg.replace("-", "_"))
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", pkg,
                            "--break-system-packages", "--quiet"])


def check_syntax(file_path: str) -> dict:
    """检查 Python 语法"""
    result = subprocess.run(
        [sys.executable, "-m", "py_compile", file_path],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        return {"passed": True, "errors": []}
    return {
        "passed": False,
        "errors": [result.stderr.strip()]
    }


def check_style(file_path: str) -> list:
    """运行 flake8 检查代码风格，返回问题列表"""
    result = subprocess.run(
        [sys.executable, "-m", "flake8", file_path,
         "--max-line-length=100",
         "--format=%(row)d:%(col)d %(code)s %(text)s"],
        capture_output=True, text=True
    )
    issues = []
    for line in result.stdout.strip().splitlines():
        parts = line.split(" ", 2)
        if len(parts) >= 3:
            loc, code, text = parts
            row, col = loc.split(":")
            issues.append({
                "line": int(row), "col": int(col),
                "code": code,     "message": text
            })
    return issues


def check_complexity(file_path: str) -> list:
    """用 radon 分析函数复杂度，返回复杂度高的函数"""
    result = subprocess.run(
        [sys.executable, "-m", "radon", "cc", file_path, "-s", "--json"],
        capture_output=True, text=True
    )
    try:
        data = json.loads(result.stdout)
        functions = data.get(file_path, [])
        # 只返回复杂度等级 C 以上（复杂度 > 10）的函数
        return [
            {"name": f["name"], "complexity": f["complexity"],
             "rank": f["rank"], "line": f["lineno"]}
            for f in functions
            if f.get("rank", "A") in ("C", "D", "E", "F")
        ]
    except Exception:
        return []


def review_python(file_path: str) -> dict:
    """执行完整的 Python 代码审查"""
    if not os.path.exists(file_path):
        return {"status": "error", "message": f"文件不存在：{file_path}"}

    ensure_tools()

    syntax = check_syntax(file_path)
    style = check_style(file_path) if syntax["passed"] else []
    complexity = check_complexity(file_path) if syntax["passed"] else []

    # 计算总体评级
    error_count = len([i for i in style if i["code"].startswith("E")])
    warning_count = len([i for i in style if i["code"].startswith("W")])

    if not syntax["passed"]:
        grade = "F"
    elif error_count > 10:
        grade = "C"
    elif error_count > 3:
        grade = "B"
    else:
        grade = "A"

    return {
        "status": "success",
        "file": os.path.basename(file_path),
        "grade": grade,
        "syntax_ok": syntax["passed"],
        "syntax_errors": syntax["errors"],
        "style_issues": style[:20],          # 最多展示 20 条
        "style_count": len(style),
        "error_count": error_count,
        "warning_count": warning_count,
        "complex_functions": complexity
    }


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print("用法：python check_python.py <目标文件路径>")
        sys.exit(1)

    result = review_python(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))
