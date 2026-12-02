"""TLS 证书到期检查：用 ssl 标准库连接 443 端口获取证书 notAfter。"""

from __future__ import annotations

import datetime
import socket
import ssl
from typing import Callable

from .common import worst_status

# 默认阈值：剩余 < 30 天 warn，< 14 天 fail
DEFAULT_WARN_DAYS = 30
DEFAULT_FAIL_DAYS = 14
DEFAULT_PORT = 443
DEFAULT_TIMEOUT = 10


def default_connector(host: str, port: int, timeout: int) -> dict:
    """默认的证书获取边界：建立 TLS 连接并返回证书字典。

    单独抽出便于测试时注入 mock，避免依赖真实网络。
    """
    context = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=timeout) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            return tls.getpeercert()


def parse_not_after(cert: dict) -> datetime.datetime:
    """解析证书 notAfter 字段（形如 'Jun  1 12:00:00 2026 GMT'）。"""
    raw = cert.get("notAfter")
    if not raw:
        raise ValueError("证书缺少 notAfter 字段")
    dt = datetime.datetime.strptime(raw, "%b %d %H:%M:%S %Y %Z")
    return dt.replace(tzinfo=datetime.timezone.utc)


def check_single_host(
    host: str,
    port: int = DEFAULT_PORT,
    timeout: int = DEFAULT_TIMEOUT,
    warn_days: int = DEFAULT_WARN_DAYS,
    fail_days: int = DEFAULT_FAIL_DAYS,
    connector: Callable = default_connector,
    now: datetime.datetime | None = None,
) -> dict:
    """检查单个主机的证书有效期。

    连接失败记为 fail，不抛出异常，不中断其他主机的检查。
    """
    if now is None:
        now = datetime.datetime.now(datetime.timezone.utc)

    item: dict = {"host": host, "port": port, "status": "pass"}
    try:
        cert = connector(host, port, timeout)
        expiry = parse_not_after(cert)
    except Exception as exc:
        item["status"] = "fail"
        item["error"] = f"连接或解析失败: {exc}"
        return item

    remaining = expiry - now
    days_left = remaining.total_seconds() / 86400.0
    item["not_after"] = expiry.isoformat()
    item["days_left"] = round(days_left, 2)

    if days_left < fail_days:
        item["status"] = "fail"
    elif days_left < warn_days:
        item["status"] = "warn"
    return item


def check_certs(
    hosts: list[str],
    port: int = DEFAULT_PORT,
    timeout: int = DEFAULT_TIMEOUT,
    warn_days: int = DEFAULT_WARN_DAYS,
    fail_days: int = DEFAULT_FAIL_DAYS,
    connector: Callable = default_connector,
) -> dict:
    """批量检查多个主机的证书有效期。"""
    items = [
        check_single_host(
            host,
            port=port,
            timeout=timeout,
            warn_days=warn_days,
            fail_days=fail_days,
            connector=connector,
        )
        for host in hosts
    ]
    return {
        "check": "cert",
        "status": worst_status([i["status"] for i in items]),
        "warn_days": warn_days,
        "fail_days": fail_days,
        "hosts": items,
    }
