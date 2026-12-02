"""内存巡检：解析 /proc/meminfo，报告内存与 swap 使用情况。"""

from __future__ import annotations

# swap 使用率超过该值记为 warn
SWAP_WARN_PERCENT = 50.0
# 内存使用率超过该值记为 warn
MEM_WARN_PERCENT = 90.0


def parse_meminfo(text: str) -> dict[str, int]:
    """解析 /proc/meminfo 内容，返回 {字段名: kB 数值}。

    行格式示例：`MemTotal:       16384 kB`；无单位的行也兼容。
    """
    info: dict[str, int] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, _, rest = line.partition(":")
        parts = rest.split()
        if not parts:
            continue
        try:
            info[key.strip()] = int(parts[0])
        except ValueError:
            continue
    return info


def percent(used: int, total: int) -> float:
    """计算使用率百分比，total 为 0 时返回 0。"""
    if total <= 0:
        return 0.0
    return round(used * 100.0 / total, 2)


def check_memory(meminfo_path: str = "/proc/meminfo") -> dict:
    """执行内存巡检，返回结构化报告。"""
    result: dict = {
        "check": "memory",
        "status": "pass",
    }
    try:
        with open(meminfo_path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        result["status"] = "fail"
        result["error"] = f"无法读取 {meminfo_path}: {exc}"
        return result

    info = parse_meminfo(text)
    mem_total = info.get("MemTotal", 0)
    mem_available = info.get("MemAvailable", 0)
    swap_total = info.get("SwapTotal", 0)
    swap_free = info.get("SwapFree", 0)

    mem_used = max(mem_total - mem_available, 0)
    swap_used = max(swap_total - swap_free, 0)
    mem_percent = percent(mem_used, mem_total)
    swap_percent = percent(swap_used, swap_total)

    result.update(
        {
            "mem_total_kb": mem_total,
            "mem_available_kb": mem_available,
            "mem_used_kb": mem_used,
            "mem_use_percent": mem_percent,
            "swap_total_kb": swap_total,
            "swap_free_kb": swap_free,
            "swap_used_kb": swap_used,
            "swap_use_percent": swap_percent,
        }
    )

    warnings: list[str] = []
    if swap_percent > SWAP_WARN_PERCENT:
        warnings.append(f"swap 使用率 {swap_percent}% 超过 {SWAP_WARN_PERCENT}%")
    if mem_percent > MEM_WARN_PERCENT:
        warnings.append(f"内存使用率 {mem_percent}% 超过 {MEM_WARN_PERCENT}%")
    if warnings:
        result["status"] = "warn"
        result["warnings"] = warnings
    return result
