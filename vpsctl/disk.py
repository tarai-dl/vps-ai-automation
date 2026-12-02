"""磁盘巡检：解析 df -P 输出，报告各挂载点使用率。"""

from __future__ import annotations

from typing import Callable

from .common import run_command, worst_status

# 默认阈值：使用率 >= 80% 记 warn，>= 90% 记 fail
DEFAULT_WARN = 80.0
DEFAULT_FAIL = 90.0


def parse_df_p(output: str) -> list[dict]:
    """解析 POSIX 格式的 `df -P` 输出。

    输出列为：Filesystem 1024-blocks Used Available Capacity Mounted on
    挂载点可能包含空格，因此从行尾逆序解析。
    """
    entries: list[dict] = []
    lines = output.strip().splitlines()
    for line in lines[1:]:  # 跳过表头
        parts = line.split()
        if len(parts) < 6:
            continue
        # 容量百分比字段形如 "42%"
        capacity_raw = parts[-2]
        mount = parts[-1]
        if not capacity_raw.endswith("%"):
            continue
        try:
            use_percent = float(capacity_raw.rstrip("%"))
            total_kb = int(parts[1])
            used_kb = int(parts[2])
            available_kb = int(parts[3])
        except ValueError:
            continue
        entries.append(
            {
                "filesystem": parts[0],
                "total_kb": total_kb,
                "used_kb": used_kb,
                "available_kb": available_kb,
                "use_percent": use_percent,
                "mount": mount,
            }
        )
    return entries


def classify_usage(use_percent: float, warn: float, fail: float) -> str:
    """按阈值判定单个挂载点状态。"""
    if use_percent >= fail:
        return "fail"
    if use_percent >= warn:
        return "warn"
    return "pass"


def check_disk(
    warn: float = DEFAULT_WARN,
    fail: float = DEFAULT_FAIL,
    runner: Callable = run_command,
) -> dict:
    """执行磁盘巡检，返回结构化报告。

    runner 为可注入的命令执行边界（默认真实执行 df -P）。
    df 命令失败时整体状态为 fail，但不抛出异常。
    """
    result = {
        "check": "disk",
        "status": "pass",
        "warn_threshold": warn,
        "fail_threshold": fail,
        "mounts": [],
    }
    try:
        proc = runner(["df", "-P"], timeout=15)
    except FileNotFoundError:
        result["status"] = "fail"
        result["error"] = "df 命令不存在"
        return result
    except Exception as exc:  # 超时等
        result["status"] = "fail"
        result["error"] = f"df 执行失败: {exc}"
        return result

    if proc.returncode != 0:
        result["status"] = "fail"
        result["error"] = f"df 返回非零退出码 {proc.returncode}"
        return result

    mounts = parse_df_p(proc.stdout)
    for entry in mounts:
        entry["status"] = classify_usage(entry["use_percent"], warn, fail)
    result["mounts"] = mounts
    result["status"] = worst_status([m["status"] for m in mounts])
    return result
