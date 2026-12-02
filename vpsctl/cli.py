"""命令行入口：python3 -m vpsctl <command>"""

from __future__ import annotations

import argparse
import sys

from .cert import check_certs
from .common import json_dumps, status_exit_code
from .disk import DEFAULT_FAIL as DISK_DEFAULT_FAIL
from .disk import DEFAULT_WARN as DISK_DEFAULT_WARN
from .disk import check_disk
from .docker_check import check_docker
from .doctor import run_doctor
from .memory import check_memory
from .ports import check_ports


def render_human(result: dict) -> str:
    """简易人类可读渲染：巡检项 + 状态 + 摘要。"""
    lines: list[str] = []
    status = result.get("status", "?")
    check = result.get("check", "?")
    lines.append(f"[{check}] 状态: {status.upper()}")
    if result.get("error"):
        lines.append(f"  错误: {result['error']}")

    if check == "disk":
        for m in result.get("mounts", []):
            lines.append(
                f"  {m['mount']:<20} {m['use_percent']:>5.1f}%  "
                f"({m['filesystem']})  {m['status'].upper()}"
            )
    elif check == "memory":
        lines.append(
            f"  内存: {result.get('mem_use_percent')}% 已用"
            f"（总计 {result.get('mem_total_kb', 0) // 1024} MB）"
        )
        lines.append(
            f"  Swap: {result.get('swap_use_percent')}% 已用"
            f"（总计 {result.get('swap_total_kb', 0) // 1024} MB）"
        )
    elif check == "docker":
        lines.append(
            f"  运行中 {result.get('running_count', 0)} / "
            f"已停止 {result.get('stopped_count', 0)} / "
            f"重启中 {result.get('restarting_count', 0)}"
        )
        for issue in result.get("issues", []):
            lines.append(f"  ⚠ {issue['name']}: {issue['reason']}")
    elif check == "cert":
        for item in result.get("hosts", []):
            if "error" in item:
                lines.append(f"  {item['host']}: 失败 - {item['error']}")
            else:
                lines.append(
                    f"  {item['host']}: 剩余 {item['days_left']} 天  "
                    f"{item['status'].upper()}"
                )
    elif check == "ports":
        for entry in result.get("listen", []):
            lines.append(
                f"  {entry['address']}:{entry['port']}"
                f"  ({entry['family']})"
            )
    elif check == "doctor":
        for sub in result.get("checks", []):
            lines.append(f"  {sub['check']:<10} {sub['status'].upper()}")
    return "\n".join(lines)


def print_result(result: dict, as_json: bool) -> None:
    """按 --json 选项决定输出格式。"""
    if as_json:
        print(json_dumps(result))
    else:
        print(render_human(result))


def parse_hosts(positional: list[str], csv: str | None) -> list[str]:
    """合并位置参数与 --hosts 逗号分隔列表，去重保序。"""
    hosts: list[str] = []
    for item in positional:
        hosts.append(item)
    if csv:
        hosts.extend(h.strip() for h in csv.split(",") if h.strip())
    seen: set[str] = set()
    unique: list[str] = []
    for h in hosts:
        if h not in seen:
            seen.add(h)
            unique.append(h)
    return unique


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vpsctl",
        description="零依赖 VPS 运维巡检 CLI 工具箱",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_json_flag(p: argparse.ArgumentParser) -> None:
        p.add_argument("--json", action="store_true", help="以 JSON 格式输出")

    p_disk = sub.add_parser("disk", help="磁盘使用率巡检")
    add_json_flag(p_disk)
    p_disk.add_argument("--warn", type=float, default=DISK_DEFAULT_WARN)
    p_disk.add_argument("--fail", type=float, default=DISK_DEFAULT_FAIL)

    p_mem = sub.add_parser("memory", help="内存与 swap 巡检")
    add_json_flag(p_mem)

    p_docker = sub.add_parser("docker", help="Docker 容器巡检")
    add_json_flag(p_docker)

    p_cert = sub.add_parser("cert", help="TLS 证书到期检查")
    add_json_flag(p_cert)
    p_cert.add_argument("hosts_pos", nargs="*", help="要检查的域名")
    p_cert.add_argument("--hosts", default=None, help="逗号分隔的域名列表")
    p_cert.add_argument("--warn-days", type=int, default=30)
    p_cert.add_argument("--fail-days", type=int, default=14)
    p_cert.add_argument("--timeout", type=int, default=10)

    p_ports = sub.add_parser("ports", help="端口监听清单")
    add_json_flag(p_ports)
    p_ports.add_argument(
        "--public-only",
        action="store_true",
        help="只显示非 127.0.0.1/::1 绑定",
    )

    p_doctor = sub.add_parser("doctor", help="一键巡检（disk/memory/docker/certs）")
    add_json_flag(p_doctor)
    p_doctor.add_argument("--hosts", default=None, help="逗号分隔的证书检查域名")
    p_doctor.add_argument("--disk-warn", type=float, default=DISK_DEFAULT_WARN)
    p_doctor.add_argument("--disk-fail", type=float, default=DISK_DEFAULT_FAIL)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "disk":
        result = check_disk(warn=args.warn, fail=args.fail)
    elif args.command == "memory":
        result = check_memory()
    elif args.command == "docker":
        result = check_docker()
    elif args.command == "cert":
        hosts = parse_hosts(args.hosts_pos, args.hosts)
        if not hosts:
            print("错误：请通过位置参数或 --hosts 提供至少一个域名", file=sys.stderr)
            return 2
        result = check_certs(
            hosts,
            timeout=args.timeout,
            warn_days=args.warn_days,
            fail_days=args.fail_days,
        )
    elif args.command == "ports":
        result = check_ports(public_only=args.public_only)
    elif args.command == "doctor":
        hosts = [h.strip() for h in args.hosts.split(",") if h.strip()] if args.hosts else []
        result = run_doctor(
            hosts=hosts,
            disk_warn=args.disk_warn,
            disk_fail=args.disk_fail,
        )
    else:  # pragma: no cover - argparse required=True 保证不会到达
        parser.error(f"未知命令 {args.command}")
        return 2

    print_result(result, args.json)
    return status_exit_code(result.get("status", "pass"))


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
