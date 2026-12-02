"""cert 模块测试（全部使用 mock connector，不依赖真实网络）。"""

import datetime

from vpsctl.cert import check_certs, check_single_host, parse_not_after

NOW = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)


def make_cert(days_from_now: int) -> dict:
    """构造 notAfter 为当前时间 N 天后的假证书。"""
    expiry = NOW + datetime.timedelta(days=days_from_now)
    return {"notAfter": expiry.strftime("%b %d %H:%M:%S %Y GMT")}


def connector_for(cert: dict):
    def connector(host, port, timeout):
        return cert

    return connector


def test_parse_not_after():
    dt = parse_not_after({"notAfter": "Jun  1 12:00:00 2026 GMT"})
    assert dt.year == 2026
    assert dt.month == 6
    assert dt.tzinfo == datetime.timezone.utc


def test_parse_not_after_missing():
    import pytest

    with pytest.raises(ValueError):
        parse_not_after({})


def test_cert_valid_pass():
    item = check_single_host(
        "example.com",
        connector=connector_for(make_cert(90)),
        now=NOW,
    )
    assert item["status"] == "pass"
    assert 89 < item["days_left"] <= 90


def test_cert_warn_threshold():
    item = check_single_host(
        "example.com",
        connector=connector_for(make_cert(20)),
        now=NOW,
    )
    assert item["status"] == "warn"


def test_cert_fail_threshold():
    item = check_single_host(
        "example.com",
        connector=connector_for(make_cert(10)),
        now=NOW,
    )
    assert item["status"] == "fail"


def test_cert_expired_is_fail():
    item = check_single_host(
        "example.com",
        connector=connector_for(make_cert(-5)),
        now=NOW,
    )
    assert item["status"] == "fail"
    assert item["days_left"] < 0


def test_cert_connection_failure():
    def failing_connector(host, port, timeout):
        raise TimeoutError("connection timed out")

    item = check_single_host("bad.example.com", connector=failing_connector, now=NOW)
    assert item["status"] == "fail"
    assert "error" in item


def test_check_certs_batch_and_aggregation():
    real_now = datetime.datetime.now(datetime.timezone.utc)

    def cert_days(days: int) -> dict:
        # 批量检查走真实时间，证书有效期需相对当前时间构造
        expiry = real_now + datetime.timedelta(days=days)
        return {"notAfter": expiry.strftime("%b %d %H:%M:%S %Y GMT")}

    def mixed_connector(host, port, timeout):
        if host == "ok.example.com":
            return cert_days(90)
        if host == "warn.example.com":
            return cert_days(20)
        raise ConnectionRefusedError("refused")

    result = check_certs(
        ["ok.example.com", "warn.example.com", "dead.example.com"],
        connector=mixed_connector,
    )
    # 有 fail 项时整体为 fail，但不中断其他域名
    assert result["status"] == "fail"
    assert len(result["hosts"]) == 3
    by_host = {h["host"]: h for h in result["hosts"]}
    assert by_host["ok.example.com"]["status"] == "pass"
    assert by_host["warn.example.com"]["status"] == "warn"
    assert by_host["dead.example.com"]["status"] == "fail"
