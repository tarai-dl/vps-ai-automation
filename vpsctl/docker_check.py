"""Docker 容器巡检：解析 `docker ps -a --format json` 逐行 JSON 输出。

docker 命令不存在时优雅降级为 skip 状态，不抛出异常。
"""

from __future__ import annotations

import json
import re
from typing import Callable

from .common import run_command, worst_status

# docker stop 默认发 SIGTERM，正常手动停止的退出码通常是 0 或 143
NORMAL_EXIT_CODES = {0, 143}


def parse_docker_json_lines(output: str) -> list[dict]:
    """解析逐行 JSON 输出，跳过无法解析的行。"""
    containers: list[dict] = []
    for line in output.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            containers.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return containers


def extract_exit_code(status_text: str) -> int | None:
    """从 Status 文本（如 "Exited (1) 2 hours ago"）中提取退出码。"""
    match = re.search(r"[Ee]xited\s*\((-?\d+)\)", status_text)
    if match:
        return int(match.group(1))
    return None


def classify_container(container: dict) -> tuple[str, str | None]:
    """判定单个容器的状态。

    返回 (状态, 原因)。restarting 与异常退出（非 0 且非手动停止）为 warn。
    """
    state = (container.get("State") or "").lower()
    status_text = container.get("Status") or ""

    if state == "running":
        return "pass", None
    if state == "restarting":
        return "warn", "容器处于 restarting 状态"
    if state == "dead":
        return "warn", "容器处于 dead 状态"
    if state == "exited":
        exit_code = extract_exit_code(status_text)
        if exit_code is not None and exit_code not in NORMAL_EXIT_CODES:
            return "warn", f"异常退出，exit code {exit_code}"
        return "pass", None  # 正常退出或手动停止
    # 其他状态（created/paused 等）视为正常
    return "pass", None


def check_docker(runner: Callable = run_command) -> dict:
    """执行 Docker 巡检，返回结构化报告。

    docker 命令不存在（FileNotFoundError）时返回 skip 状态。
    """
    result: dict = {
        "check": "docker",
        "status": "pass",
        "running": [],
        "stopped": [],
        "restarting": [],
        "issues": [],
    }
    try:
        proc = runner(["docker", "ps", "-a", "--format", "json"], timeout=20)
    except FileNotFoundError:
        result["status"] = "skip"
        result["error"] = "docker 命令不存在，跳过巡检"
        return result
    except Exception as exc:  # 超时等
        result["status"] = "warn"
        result["error"] = f"docker 执行失败: {exc}"
        return result

    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        result["status"] = "warn"
        result["error"] = f"docker 返回非零退出码 {proc.returncode}: {stderr}"
        return result

    containers = parse_docker_json_lines(proc.stdout)
    statuses: list[str] = []
    for container in containers:
        state = (container.get("State") or "").lower()
        name = container.get("Names") or container.get("Name") or "<unknown>"
        item_status, reason = classify_container(container)

        if state == "running":
            result["running"].append(name)
        elif state == "restarting":
            result["restarting"].append(name)
        else:
            result["stopped"].append(name)

        if item_status == "warn":
            result["issues"].append({"name": name, "reason": reason})
            statuses.append("warn")
        else:
            statuses.append("pass")

    result["total"] = len(containers)
    result["running_count"] = len(result["running"])
    result["stopped_count"] = len(result["stopped"])
    result["restarting_count"] = len(result["restarting"])
    result["status"] = worst_status(statuses)
    return result
