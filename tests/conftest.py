"""测试公共 fixture：构造可注入的 mock runner / 样例数据。"""

import subprocess

import pytest

# —— df -P 样例输出 ——
DF_OUTPUT_NORMAL = """Filesystem     1024-blocks     Used Available Capacity Mounted on
udev              8096400        0   8096400       0% /dev
/dev/vda1        51475068 12952320  38522748      26% /
tmpfs             8123420        0   8123420       0% /dev/shm
"""

DF_OUTPUT_WARN_FAIL = """Filesystem     1024-blocks     Used Available Capacity Mounted on
/dev/vda1        51475068 43267057   8208011      85% /
/dev/vdb1       102400000 94208000   8192000      92% /data
"""

# —— /proc/meminfo 样例 ——
MEMINFO_NORMAL = """MemTotal:       16246840 kB
MemFree:         8096400 kB
MemAvailable:   12000000 kB
Buffers:          500000 kB
Cached:          2000000 kB
SwapTotal:       2097148 kB
SwapFree:        2097148 kB
"""

MEMINFO_SWAP_HIGH = """MemTotal:       16246840 kB
MemFree:         8096400 kB
MemAvailable:   12000000 kB
SwapTotal:       2097148 kB
SwapFree:         500000 kB
"""

# —— docker ps -a --format json 样例 ——
DOCKER_OUTPUT_HEALTHY = (
    '{"Names":"web","State":"running","Status":"Up 3 days"}\n'
    '{"Names":"db","State":"running","Status":"Up 3 days"}\n'
    '{"Names":"old-job","State":"exited","Status":"Exited (0) 2 days ago"}\n'
)

DOCKER_OUTPUT_ISSUES = (
    '{"Names":"flaky","State":"restarting","Status":"Restarting (1) 5s ago"}\n'
    '{"Names":"web","State":"running","Status":"Up 3 days"}\n'
    '{"Names":"crashed","State":"exited","Status":"Exited (1) 2 hours ago"}\n'
    '{"Names":"stopped","State":"exited","Status":"Exited (143) 1 day ago"}\n'
)

# —— /proc/net/tcp 样例 ——
# 0100007F:0035 = 127.0.0.1:53（小端十六进制）
# 00000000:01BB = 0.0.0.0:443
PROC_NET_TCP = """  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode
   0: 0100007F:0035 00000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 12345 1 0000000000000000 100 0 0 10 0
   1: 00000000:01BB 00000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 12346 1 0000000000000000 100 0 0 10 0
   2: 0100007F:0C38 0100007F:0050 01 00000000:00000000 00:00000000 00000000     0        0 12347 1 0000000000000000 100 0 0 10 0
"""

# —— /proc/net/tcp6 样例 ——
# 32 个零 = ::，端口 0035 (53)；全零地址非回环
# 00000000000000000000000001000000 翻转后 = ::1，端口 1F90 (8080)
PROC_NET_TCP6 = """  sl  local_address                         remote_address                        st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode
   0: 00000000000000000000000000000000:0035 00000000000000000000000000000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 22345 1 0000000000000000 100 0 0 10 0
   1: 00000000000000000000000001000000:1F90 00000000000000000000000000000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 22346 1 0000000000000000 100 0 0 10 0
"""


def make_runner(stdout: str = "", stderr: str = "", returncode: int = 0):
    """构造可注入的 mock 命令执行器。"""

    def runner(cmd, timeout=15):
        return subprocess.CompletedProcess(
            args=cmd, returncode=returncode, stdout=stdout, stderr=stderr
        )

    return runner


@pytest.fixture
def runner_factory():
    return make_runner
