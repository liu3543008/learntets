"""项目统一测试入口：默认执行 tests 目录下的全部测试用例并生成运行日志。

用法：
    python main.py                              # 执行全部用例
    python main.py -m smoke                     # 只执行冒烟用例
    python main.py tests/test_item_type.py      # 执行指定测试文件
    python main.py --base-url http://host:port  # 切换被测环境
    python main.py --headless                   # 无界面模式（CI/服务器）

额外参数会原样传给 pytest，并支持 pytest/pytest-playwright 的命令行选项。
默认以有头模式运行，方便观察浏览器操作；测试结束后自动生成 Allure HTML 报告
（reports/allure-report/index.html），并将本次运行日志附加到各测试结果。
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
ALLURE_RESULTS_DIR = PROJECT_ROOT / "reports" / "allure-results"
ALLURE_REPORT_DIR = PROJECT_ROOT / "reports" / "allure-report"
LOG_DIR = PROJECT_ROOT / "reports" / "logs"
TEMP_DIR = PROJECT_ROOT / "reports" / "tmp"
CACHE_DIR = PROJECT_ROOT / "reports" / ".pytest_cache"


def _has_option(args: list[str], option: str) -> bool:
    """判断参数中是否已包含指定选项（兼容 --opt=value 和 --opt value 两种写法）"""
    return any(arg == option or arg.startswith(f"{option}=") for arg in args)


def _get_option_value(args: list[str], option: str) -> str | None:
    """读取 pytest 选项的最新取值（兼容 --opt=value 和 --opt value 两种写法）"""
    value = None
    for index, arg in enumerate(args):
        if arg == option and index + 1 < len(args):
            value = args[index + 1]
        elif arg.startswith(f"{option}="):
            value = arg.split("=", 1)[1]
    return value


def build_pytest_args(cli_args: list[str], headed: bool = True) -> list[str]:
    """组装 pytest 参数：补齐默认报告与失败产物配置，同时保留调用方的覆盖能力"""
    args = []
    if headed and not _has_option(cli_args, "--headed"):
        args.append("--headed")
    if not _has_option(cli_args, "--alluredir"):
        args.append(f"--alluredir={ALLURE_RESULTS_DIR}")
        # 默认每次运行只保留本次结果，生成的 HTML 报告不会混入历史用例
        args.append("--clean-alluredir")
    if not _has_option(cli_args, "--tracing"):
        args += ["--tracing", "retain-on-failure"]
    if not _has_option(cli_args, "--screenshot"):
        args += ["--screenshot", "only-on-failure"]
    if not _has_option(cli_args, "--video"):
        args += ["--video", "retain-on-failure"]
    # 缓存也放在 reports 下，避免受限进程对项目根目录下旧缓存目录无写权限
    args += ["-o", f"cache_dir={CACHE_DIR}"]
    return [*args, *cli_args]


def _create_log_file() -> Path:
    """为本次执行创建独立的日志文件，多次执行不会互相覆盖"""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = LOG_DIR / f"test_run_{timestamp}.log"
    serial = 1
    while log_path.exists():
        log_path = LOG_DIR / f"test_run_{timestamp}_{serial}.log"
        serial += 1
    return log_path


def _set_project_temp_dir(env: dict[str, str]) -> None:
    """将子进程临时目录固定到项目内，避免低权限进程无法写入系统临时目录"""
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    env["TMP"] = env["TEMP"] = str(TEMP_DIR)


def _attach_run_log(
    results_dir: Path,
    log_path: Path,
    result_files: list[Path],
) -> tuple[int, str | None]:
    """把本次运行日志作为 Allure 附件写入各测试结果，供 HTML 报告直接查看"""
    if not result_files:
        return 0, None
    attachment_source = results_dir / f"run-log-{log_path.stem}.txt"
    try:
        shutil.copyfile(log_path, attachment_source)
        for result_file in result_files:
            data = json.loads(result_file.read_text(encoding="utf-8"))
            data.setdefault("attachments", []).append(
                {
                    "name": "测试运行日志",
                    "source": attachment_source.name,
                    "type": "text/plain",
                }
            )
            result_file.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
    except (OSError, json.JSONDecodeError) as exc:
        return 0, str(exc)
    return len(result_files), None


def _generate_allure_report(
    results_dir: Path,
    report_dir: Path,
    env: dict[str, str],
) -> tuple[bool, str]:
    """调用 Allure CLI 将结果目录生成为可浏览的 HTML 报告"""
    allure_cli = shutil.which("allure")
    if not allure_cli:
        return False, "未找到 allure 命令，请安装 Allure Commandline 并加入 PATH"
    if not results_dir.is_dir():
        return False, f"Allure 结果目录不存在: {results_dir}"

    command = [
        allure_cli,
        "generate",
        str(results_dir),
        "-o",
        str(report_dir),
        "--clean",
    ]
    try:
        completed = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"Allure 报告生成失败: {exc}"

    output = "\n".join(
        part.strip() for part in (completed.stdout, completed.stderr) if part.strip()
    )
    if completed.returncode != 0:
        return False, output or f"allure generate 退出码: {completed.returncode}"
    if not (report_dir / "index.html").is_file():
        return False, "Allure 命令未生成 index.html"
    return True, output


def main(cli_args: list[str] | None = None) -> int:
    """执行测试，返回 pytest 退出码（0 表示测试执行成功）"""
    raw_args = list(sys.argv[1:] if cli_args is None else cli_args)
    # --headless 是 main 自己的开关（pytest-playwright 原生只提供 --headed）
    headless = "--headless" in raw_args
    forwarded_args = [arg for arg in raw_args if arg != "--headless"]
    if headless:
        forwarded_args = [arg for arg in forwarded_args if arg != "--headed"]
    args = build_pytest_args(forwarded_args, headed=not headless)
    # 固定到项目根目录，保证 pytest.ini、conftest.py 和相对路径在任何工作目录下都可正确定位
    os.chdir(PROJECT_ROOT)

    # 控制台遇到无法编码的字符时不中断执行
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")

    try:
        log_path = _create_log_file()
    except OSError as exc:
        print(f"无法创建测试日志: {exc}", file=sys.stderr)
        return 2
    command = [sys.executable, "-m", "pytest", *args]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
    try:
        _set_project_temp_dir(env)
    except OSError as exc:
        print(f"无法准备测试临时目录: {exc}", file=sys.stderr)
        return 2
    alluredir_value = _get_option_value(args, "--alluredir")
    results_dir = Path(alluredir_value) if alluredir_value else ALLURE_RESULTS_DIR
    if not results_dir.is_absolute():
        results_dir = PROJECT_ROOT / results_dir
    existing_result_names = (
        {path.name for path in results_dir.glob("*-result.json")}
        if results_dir.is_dir()
        else set()
    )
    started_at = datetime.now()
    exit_code = 2

    try:
        log_file = log_path.open("w", encoding="utf-8")
    except OSError as exc:
        print(f"无法打开测试日志: {exc}", file=sys.stderr)
        return 2

    with log_file as log:
        def write_log(text: str):
            log.write(text)
            log.flush()

        write_log("WMS Playwright 测试运行日志\n")
        write_log("=" * 80 + "\n")
        write_log(f"开始时间: {started_at:%Y-%m-%d %H:%M:%S}\n")
        write_log(f"项目目录: {PROJECT_ROOT}\n")
        write_log(f"执行命令: {subprocess.list2cmdline(command)}\n")
        write_log("-" * 80 + "\n")

        try:
            process = subprocess.Popen(
                command,
                cwd=PROJECT_ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
        except OSError as exc:
            write_log(f"无法启动 pytest: {exc}\n")
            print(f"无法启动 pytest: {exc}", file=sys.stderr)
            return 2

        print(f"测试开始，日志文件: {log_path}", flush=True)
        try:
            for line in process.stdout:
                print(line, end="", flush=True)
                write_log(line)
            exit_code = process.wait()
        except KeyboardInterrupt:
            process.terminate()
            exit_code = process.wait()
            message = "测试执行被用户中断。\n"
            print(message, end="", flush=True)
            write_log(message)

        finished_at = datetime.now()
        write_log("-" * 80 + "\n")
        write_log(f"结束时间: {finished_at:%Y-%m-%d %H:%M:%S}\n")
        write_log(f"耗时: {(finished_at - started_at).total_seconds():.2f} 秒\n")
        write_log(f"pytest 退出码: {exit_code}\n")
        write_log(f"pytest 结果: {'执行成功' if exit_code == 0 else '存在失败或中断'}\n")
        write_log("=" * 80 + "\n")

    current_results = (
        sorted(results_dir.glob("*-result.json")) if results_dir.is_dir() else []
    )
    new_results = [
        path for path in current_results if path.name not in existing_result_names
    ]
    attached_count, attach_error = _attach_run_log(results_dir, log_path, new_results)
    report_ok, report_detail = _generate_allure_report(
        results_dir, ALLURE_REPORT_DIR, env
    )
    final_exit_code = exit_code
    if exit_code == 0 and (not report_ok or attach_error):
        final_exit_code = 2

    report_lines = [
        "",
        "Allure HTML 报告",
        "=" * 80,
        f"生成结果: {'成功' if report_ok else '失败'}",
        f"报告入口: {ALLURE_REPORT_DIR / 'index.html'}",
    ]
    if attach_error:
        report_lines.append(f"日志附件: 失败（{attach_error}）")
    else:
        report_lines.append(f"日志附件: 已附加到 {attached_count} 个本次测试结果")
    if report_detail:
        report_lines.append("命令输出:")
        report_lines.append(report_detail)
    report_lines.append(f"最终退出码: {final_exit_code}")
    report_lines.append("=" * 80)
    with log_path.open("a", encoding="utf-8") as log:
        log.write("\n".join(report_lines) + "\n")

    if report_ok:
        print(f"Allure HTML 报告: {ALLURE_REPORT_DIR / 'index.html'}", flush=True)
        print("查看方式: allure open reports/allure-report", flush=True)
    else:
        print(f"Allure HTML 报告生成失败: {report_detail}", file=sys.stderr, flush=True)
    if attach_error:
        print(f"运行日志附加失败: {attach_error}", file=sys.stderr, flush=True)
    print(f"测试结束，最终退出码: {final_exit_code}，日志文件: {log_path}", flush=True)
    return final_exit_code


if __name__ == "__main__":
    sys.exit(main())
