"""memory 模块测试。"""

from vpsctl.memory import check_memory, parse_meminfo, percent

from .conftest import MEMINFO_NORMAL, MEMINFO_SWAP_HIGH


def test_parse_meminfo_fields():
    info = parse_meminfo(MEMINFO_NORMAL)
    assert info["MemTotal"] == 16246840
    assert info["MemAvailable"] == 12000000
    assert info["SwapTotal"] == 2097148


def test_parse_meminfo_ignores_garbage():
    info = parse_meminfo("not-a-field line\n\nMemTotal: 100 kB\n")
    assert info == {"MemTotal": 100}


def test_percent_zero_total():
    assert percent(10, 0) == 0.0
    assert percent(50, 100) == 50.0


def test_check_memory_normal(tmp_path):
    f = tmp_path / "meminfo"
    f.write_text(MEMINFO_NORMAL)
    result = check_memory(meminfo_path=str(f))
    assert result["status"] == "pass"
    assert result["mem_total_kb"] == 16246840
    assert result["swap_use_percent"] == 0.0
    # 内存使用率 = (16246840 - 12000000) / 16246840 ≈ 26.14%
    assert 20 < result["mem_use_percent"] < 30


def test_check_memory_swap_warn(tmp_path):
    f = tmp_path / "meminfo"
    f.write_text(MEMINFO_SWAP_HIGH)
    result = check_memory(meminfo_path=str(f))
    # swap 使用 (2097148-500000)/2097148 ≈ 76.2% > 50%
    assert result["status"] == "warn"
    assert result["swap_use_percent"] > 50
    assert any("swap" in w for w in result["warnings"])


def test_check_memory_missing_file():
    result = check_memory(meminfo_path="/nonexistent/meminfo")
    assert result["status"] == "fail"
    assert "error" in result
