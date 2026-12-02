"""vpsctl —— 零依赖 VPS 运维巡检 CLI 工具箱。

仅使用 Python 标准库实现，支持 Python 3.10+。
所有巡检函数不直接执行外部命令，而是通过可注入的 runner / connector
边界进行交互，便于单元测试 mock。
"""

__version__ = "0.1.0"
