"""docker_check 模块测试。"""

from vpsctl.docker_check import (
    check_docker,
    classify_container,
    extract_exit_code,
    parse_docker_json_lines,
)

from .conftest import DOCKER_OUTPUT_HEALTHY, DOCKER_OUTPUT_ISSUES, make_runner


def test_parse_docker_json_lines():
    containers = parse_docker_json_lines(DOCKER_OUTPUT_HEALTHY)
    assert len(containers) == 3
    assert containers[0]["Names"] == "web"


def test_parse_docker_json_lines_tolerates_bad_lines():
    output = '{"Names":"ok","State":"running"}\nnot-json\n\n'
    containers = parse_docker_json_lines(output)
    assert len(containers) == 1


def test_extract_exit_code():
    assert extract_exit_code("Exited (1) 2 hours ago") == 1
    assert extract_exit_code("Exited (0) 2 days ago") == 0
    assert extract_exit_code("Exited (137) 5 minutes ago") == 137
    assert extract_exit_code("Up 3 days") is None


def test_classify_container_states():
    assert classify_container({"State": "running"})[0] == "pass"
    assert classify_container({"State": "restarting"})[0] == "warn"
    assert classify_container({"State": "dead"})[0] == "warn"
    # 正常退出 0 与手动停止 143 都不算问题
    assert classify_container({"State": "exited", "Status": "Exited (0) x"})[0] == "pass"
    assert classify_container({"State": "exited", "Status": "Exited (143) x"})[0] == "pass"
    # 异常退出为 warn
    assert classify_container({"State": "exited", "Status": "Exited (1) x"})[0] == "warn"


def test_check_docker_healthy():
    result = check_docker(runner=make_runner(stdout=DOCKER_OUTPUT_HEALTHY))
    assert result["status"] == "pass"
    assert result["running_count"] == 2
    assert result["stopped_count"] == 1
    assert result["restarting_count"] == 0
    assert result["issues"] == []


def test_check_docker_issues():
    result = check_docker(runner=make_runner(stdout=DOCKER_OUTPUT_ISSUES))
    assert result["status"] == "warn"
    assert result["restarting_count"] == 1
    names = {i["name"] for i in result["issues"]}
    assert "flaky" in names  # restarting
    assert "crashed" in names  # exit 1
    assert "stopped" not in names  # exit 143 属手动停止


def test_check_docker_missing_binary():
    def raising_runner(cmd, timeout=15):
        raise FileNotFoundError("docker")

    result = check_docker(runner=raising_runner)
    assert result["status"] == "skip"
    assert "docker" in result["error"]


def test_check_docker_nonzero_exit():
    result = check_docker(
        runner=make_runner(stdout="", stderr="permission denied", returncode=1)
    )
    assert result["status"] == "warn"
    assert "permission denied" in result["error"]
