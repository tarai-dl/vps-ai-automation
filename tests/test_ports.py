"""ports 模块测试。"""

from vpsctl.ports import (
    check_ports,
    decode_ipv4,
    decode_ipv6,
    is_loopback,
    parse_proc_net_tcp,
)

from .conftest import PROC_NET_TCP, PROC_NET_TCP6


def test_decode_ipv4_little_endian():
    # 0100007F（小端）= 127.0.0.1
    assert decode_ipv4("0100007F") == "127.0.0.1"
    assert decode_ipv4("00000000") == "0.0.0.0"


def test_decode_ipv6():
    assert decode_ipv6("00000000000000000000000000000000") == "::"
    # ::1 的存储形式：最后一个 32 位字小端为 01000000
    assert decode_ipv6("00000000000000000000000001000000") == "::1"


def test_is_loopback():
    assert is_loopback("127.0.0.1")
    assert is_loopback("::1")
    assert not is_loopback("0.0.0.0")
    assert not is_loopback("::")
    assert not is_loopback("8.8.8.8")


def test_parse_proc_net_tcp_listen_only():
    entries = parse_proc_net_tcp(PROC_NET_TCP)
    # 样例中第三条为 ESTABLISHED (01)，应被过滤
    assert len(entries) == 2
    by_port = {e["port"]: e for e in entries}
    assert by_port[53]["address"] == "127.0.0.1"
    assert by_port[443]["address"] == "0.0.0.0"
    assert by_port[53]["public"] is False
    assert by_port[443]["public"] is True


def test_parse_proc_net_tcp6():
    entries = parse_proc_net_tcp(PROC_NET_TCP6, ipv6=True)
    assert len(entries) == 2
    by_port = {e["port"]: e for e in entries}
    assert by_port[53]["address"] == "::"
    assert by_port[53]["public"] is True  # 监听所有接口视为 public
    assert by_port[8080]["address"] == "::1"
    assert by_port[8080]["public"] is False


def test_check_ports_reads_files(tmp_path):
    tcp = tmp_path / "tcp"
    tcp6 = tmp_path / "tcp6"
    tcp.write_text(PROC_NET_TCP)
    tcp6.write_text(PROC_NET_TCP6)
    result = check_ports(tcp_path=str(tcp), tcp6_path=str(tcp6))
    assert result["status"] == "pass"
    assert result["count"] == 4
    ports = {e["port"] for e in result["listen"]}
    assert ports == {53, 443, 8080}


def test_check_ports_public_only(tmp_path):
    tcp = tmp_path / "tcp"
    tcp.write_text(PROC_NET_TCP)
    result = check_ports(
        public_only=True,
        tcp_path=str(tcp),
        tcp6_path=str(tmp_path / "nonexistent"),
    )
    assert result["count"] == 1
    assert result["listen"][0]["port"] == 443


def test_check_ports_missing_files_tolerated():
    result = check_ports(tcp_path="/nonexistent/tcp", tcp6_path="/nonexistent/tcp6")
    assert result["status"] == "pass"
    assert result["count"] == 0
