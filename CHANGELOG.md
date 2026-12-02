# Changelog

本项目所有重要变更都会记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [0.1.0] - 2026-12-02

### 新增

- 首个开源组件 **vpsctl**：零依赖 VPS 运维巡检 CLI 工具箱，纯 Python 标准库实现（Python 3.10+），入口为 `python3 -m vpsctl <command>`
- `doctor` 子命令：一键巡检，汇总 disk/memory/docker/certs 结果为 pass/warn/fail 总报告，有问题时退出码 1
- `disk` 子命令：解析 `df -P` 输出报告各挂载点使用率，默认 warn ≥ 80%、fail ≥ 90%，支持 `--warn`/`--fail` 覆盖
- `memory` 子命令：解析 `/proc/meminfo`，报告 MemTotal/MemAvailable/SwapTotal/SwapFree 与使用率，swap 使用率 > 50% 记 warn
- `docker` 子命令：解析 `docker ps -a --format json` 逐行 JSON，报告运行中/已停止/restarting 容器；restarting 与异常退出（非 0 且非手动停止）记 warn；docker 不存在时优雅降级为 skip
- `cert` 子命令：用 ssl 标准库检查 TLS 证书 notAfter，默认 < 30 天 warn、< 14 天 fail；单域名连接失败不中断其余域名
- `ports` 子命令：解析 `/proc/net/tcp` 与 `/proc/net/tcp6` 的十六进制地址/端口，列出 LISTEN 端口，支持 `--public-only` 过滤回环绑定
- 所有子命令支持 `--json` 结构化输出，便于 Agent 流水线消费
- `pyproject.toml`：项目元数据与 pytest 配置
- `tests/`：49 个 pytest 测试，fixture + mock 实现，不依赖真实 docker 与网络
