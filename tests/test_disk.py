"""disk 模块测试。"""

from vpsctl.disk import classify_usage, check_disk, parse_df_p

from .conftest import DF_OUTPUT_NORMAL, DF_OUTPUT_WARN_FAIL, make_runner


def test_parse_df_p_basic():
    entries = parse_df_p(DF_OUTPUT_NORMAL)
    assert len(entries) == 3
    root = entries[1]
    assert root["mount"] == "/"
    assert root["use_percent"] == 26.0
    assert root["filesystem"] == "/dev/vda1"


def test_parse_df_p_empty():
    assert parse_df_p("") == []
    assert parse_df_p("Filesystem 1024-blocks Used Available Capacity Mounted on\n") == []


def test_parse_df_p_skips_malformed():
    output = DF_OUTPUT_NORMAL + "broken line\n"
    entries = parse_df_p(output)
    assert len(entries) == 3


def test_classify_usage_thresholds():
    assert classify_usage(50, 80, 90) == "pass"
    assert classify_usage(80, 80, 90) == "warn"
    assert classify_usage(90, 80, 90) == "fail"
    assert classify_usage(95, 80, 90) == "fail"


def test_check_disk_normal():
    result = check_disk(runner=make_runner(stdout=DF_OUTPUT_NORMAL))
    assert result["status"] == "pass"
    assert len(result["mounts"]) == 3
    assert all(m["status"] == "pass" for m in result["mounts"])


def test_check_disk_warn_and_fail():
    result = check_disk(runner=make_runner(stdout=DF_OUTPUT_WARN_FAIL))
    assert result["status"] == "fail"  # /data 92% 触发 fail
    by_mount = {m["mount"]: m for m in result["mounts"]}
    assert by_mount["/"]["status"] == "warn"
    assert by_mount["/data"]["status"] == "fail"


def test_check_disk_custom_thresholds():
    # 提高阈值后全部 pass
    result = check_disk(warn=95, fail=99, runner=make_runner(stdout=DF_OUTPUT_WARN_FAIL))
    assert result["status"] == "pass"


def test_check_disk_command_missing():
    def raising_runner(cmd, timeout=15):
        raise FileNotFoundError("df")

    result = check_disk(runner=raising_runner)
    assert result["status"] == "fail"
    assert "df" in result["error"]


def test_check_disk_nonzero_exit():
    result = check_disk(runner=make_runner(stdout="", returncode=1))
    assert result["status"] == "fail"
