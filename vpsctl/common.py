"""公共基础设施：状态定义、外部命令执行边界、JSON 输出。"""

from __future__ import annotations

import json
import subprocess
from typing import Any, Callable, Sequence

# 巡检状态级别，严重程度由低到高
STATUS_ORDER = ["pass", "warn", "fail", "skip"]

# 汇总时忽略 skip（除非全部为 skip）
_AGGREGATABLE = ("pass", "warn", "fail")


def worst_status(statuses: Sequence[str]) -> str:
    """取若干状态中最严重的一个；忽略 skip，除非没有任何有效状态。"""
    effective = [s for s in statuses if s in _AGGREGATABLE]
    if not effective:
        return "skip"
    if "fail" in effective:
        return "fail"
    if "warn" in effective:
        return "warn"
    return "pass"


# 外部命令执行函数的签名校验（用于类型标注）
RunnerResult = subprocess.CompletedProcess
RunnerType = Callable[..., subprocess.CompletedProcess]


def run_command(cmd: list[str], timeout: int = 15) -> subprocess.CompletedProcess:
    """默认的外部命令执行边界。

    单独抽出这个函数，是为了让调用方可以通过参数注入 mock 实现，
    测试时无需真实执行 docker/df 等命令。
    """
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def json_dumps(data: Any) -> str:
    """统一的 JSON 序列化：UTF-8 中文不转义、缩进两格。"""
    return json.dumps(data, ensure_ascii=False, indent=2)


def status_exit_code(status: str) -> int:
    """巡检结果到退出码的映射：fail 或 warn 返回 1，其余返回 0。"""
    return 1 if status in ("fail", "warn") else 0
