"""端口监听清单：解析 /proc/net/tcp 与 /proc/net/tcp6。

内核以十六进制记录地址与端口（小端序），需要转换为可读格式。
"""

from __future__ import annotations

import ipaddress

# TCP 状态码：0A 即 LISTEN
TCP_STATE_LISTEN = "0A"


def decode_ipv4(hex_addr: str) -> str:
    """转换 IPv4 十六进制地址（小端）为点分十进制。"""
    raw = bytes.fromhex(hex_addr)
    return str(ipaddress.IPv4Address(raw[::-1]))


def decode_ipv6(hex_addr: str) -> str:
    """转换 IPv6 十六进制地址为压缩格式。

    /proc/net/tcp6 中按 4 个 32 位小端字存储，需要逐字翻转字节序。
    """
    chunks = [hex_addr[i : i + 8] for i in range(0, 32, 8)]
    raw = b"".join(bytes.fromhex(chunk)[::-1] for chunk in chunks)
    return str(ipaddress.IPv6Address(raw))


def is_loopback(address: str) -> bool:
    """判断地址是否为回环地址（127.0.0.1 / ::1）。"""
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return False


def parse_proc_net_tcp(text: str, ipv6: bool = False) -> list[dict]:
    """解析 /proc/net/tcp 文件内容，返回 LISTEN 状态的端口清单。"""
    decode = decode_ipv6 if ipv6 else decode_ipv4
    entries: list[dict] = []
    lines = text.strip().splitlines()
    for line in lines[1:]:  # 跳过表头
        parts = line.split()
        if len(parts) < 4:
            continue
        local = parts[1]
        state = parts[3]
        if state != TCP_STATE_LISTEN:
            continue
        if ":" not in local:
            continue
        hex_addr, hex_port = local.rsplit(":", 1)
        try:
            address = decode(hex_addr)
            port = int(hex_port, 16)
        except (ValueError, TypeError):
            continue
        entries.append(
            {
                "address": address,
                "port": port,
                "family": "ipv6" if ipv6 else "ipv4",
                "public": not is_loopback(address),
            }
        )
    return entries


def check_ports(
    public_only: bool = False,
    tcp_path: str = "/proc/net/tcp",
    tcp6_path: str = "/proc/net/tcp6",
) -> dict:
    """执行端口巡检，返回 LISTEN 端口清单。

    文件不存在（如非 Linux 环境）时跳过对应协议族，不视为错误。
    """
    entries: list[dict] = []
    for path, ipv6 in ((tcp_path, False), (tcp6_path, True)):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                entries.extend(parse_proc_net_tcp(fh.read(), ipv6=ipv6))
        except OSError:
            continue  # 容器/非 Linux 环境下文件可能不存在，忽略

    if public_only:
        entries = [e for e in entries if e["public"]]

    # 按端口排序，去重（同一端口可能同时监听 v4/v6，不算重复）
    entries.sort(key=lambda e: (e["port"], e["address"]))
    return {
        "check": "ports",
        "status": "pass",
        "count": len(entries),
        "listen": entries,
    }
