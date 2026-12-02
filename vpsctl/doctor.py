"""一键巡检：汇总 disk/memory/docker/certs 检查结果为总报告。"""

from __future__ import annotations

from typing import Callable

from .cert import check_certs
from .common import run_command, worst_status
from .disk import check_disk
from .docker_check import check_docker
from .memory import check_memory


def run_doctor(
    hosts: list[str] | None = None,
    disk_warn: float = 80.0,
    disk_fail: float = 90.0,
    cert_connector: Callable | None = None,
    runner: Callable = run_command,
) -> dict:
    """执行一键巡检，返回汇总报告。

    - 未提供 hosts 时证书检查记为 skip
    - 汇总状态取各检查中最严重的一级（skip 不计入）
    """
    checks: list[dict] = []

    checks.append(check_disk(warn=disk_warn, fail=disk_fail, runner=runner))
    checks.append(check_memory())
    checks.append(check_docker(runner=runner))

    if hosts:
        kwargs = {"connector": cert_connector} if cert_connector else {}
        checks.append(check_certs(hosts, **kwargs))
    else:
        checks.append(
            {
                "check": "cert",
                "status": "skip",
                "error": "未提供 --hosts，跳过证书检查",
                "hosts": [],
            }
        )

    return {
        "check": "doctor",
        "status": worst_status([c["status"] for c in checks]),
        "checks": checks,
    }
