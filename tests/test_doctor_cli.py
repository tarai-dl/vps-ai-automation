"""doctor 汇总与 CLI 入口测试。"""

import json
from unittest import mock

from vpsctl.cli import main, parse_hosts
from vpsctl.common import status_exit_code, worst_status
from vpsctl.doctor import run_doctor

from .conftest import DF_OUTPUT_NORMAL, DOCKER_OUTPUT_HEALTHY, make_runner


def test_worst_status():
    assert worst_status(["pass", "pass"]) == "pass"
    assert worst_status(["pass", "warn"]) == "warn"
    assert worst_status(["warn", "fail"]) == "fail"
    assert worst_status(["pass", "skip"]) == "pass"  # skip 不影响汇总
    assert worst_status([]) == "skip"


def test_status_exit_code():
    assert status_exit_code("pass") == 0
    assert status_exit_code("skip") == 0
    assert status_exit_code("warn") == 1
    assert status_exit_code("fail") == 1


def test_parse_hosts_merges_and_dedupes():
    hosts = parse_hosts(["a.com", "b.com"], "b.com,c.com, d.com")
    assert hosts == ["a.com", "b.com", "c.com", "d.com"]


def test_doctor_without_hosts_skips_cert():
    runner = make_runner(stdout=DF_OUTPUT_NORMAL)
    # runner 对 docker 命令返回健康输出
    def smart_runner(cmd, timeout=15):
        if cmd[0] == "docker":
            return make_runner(stdout=DOCKER_OUTPUT_HEALTHY)(cmd, timeout)
        return runner(cmd, timeout)

    result = run_doctor(hosts=[], runner=smart_runner)
    checks = {c["check"]: c for c in result["checks"]}
    assert set(checks) == {"disk", "memory", "docker", "cert"}
    assert checks["cert"]["status"] == "skip"
    # 其余均健康时整体为 pass
    assert result["status"] == "pass"


def test_doctor_propagates_fail():
    def bad_df_runner(cmd, timeout=15):
        if cmd[0] == "df":
            return make_runner(stdout="", returncode=1)(cmd, timeout)
        return make_runner(stdout=DOCKER_OUTPUT_HEALTHY)(cmd, timeout)

    result = run_doctor(hosts=[], runner=bad_df_runner)
    assert result["status"] == "fail"


def test_cli_doctor_json_output(capsys):
    fake_result = {"check": "doctor", "status": "pass", "checks": []}
    with mock.patch("vpsctl.cli.run_doctor", return_value=fake_result):
        code = main(["doctor", "--json"])
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "pass"


def test_cli_exit_code_on_warn(capsys):
    fake_result = {"check": "disk", "status": "warn", "mounts": []}
    with mock.patch("vpsctl.cli.check_disk", return_value=fake_result):
        code = main(["disk", "--json"])
    assert code == 1


def test_cli_exit_code_zero_on_pass(capsys):
    fake_result = {"check": "memory", "status": "pass"}
    with mock.patch("vpsctl.cli.check_memory", return_value=fake_result):
        code = main(["memory", "--json"])
    assert code == 0


def test_cli_cert_requires_hosts(capsys):
    code = main(["cert"])
    assert code == 2
    assert "错误" in capsys.readouterr().err


def test_cli_human_output(capsys):
    fake_result = {
        "check": "disk",
        "status": "pass",
        "mounts": [
            {
                "filesystem": "/dev/vda1",
                "total_kb": 100,
                "used_kb": 26,
                "available_kb": 74,
                "use_percent": 26.0,
                "mount": "/",
                "status": "pass",
            }
        ],
    }
    with mock.patch("vpsctl.cli.check_disk", return_value=fake_result):
        code = main(["disk"])
    assert code == 0
    out = capsys.readouterr().out
    assert "PASS" in out
    assert "/dev/vda1" in out
