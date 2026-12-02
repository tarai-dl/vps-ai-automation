# VPS AI Automation

基于 **OpenClaw + Hermes Agent** 构建的 VPS 自动化运维与 AI 原生工作流系统。

## 核心能力

- **多服务一键部署**：Open WebUI / CPA / Glance / n8n 等，自动配置 HTTPS/SSL
- **监控自愈**：集成 Uptime Kuma，容器故障自动 `docker network connect` 恢复
- **灰度发布工具链**：自动前置灰云 → 统一签发证书 → 切回橙云
- **内容自动化**：公众号文章抓取 → fastfish 格式化 → 自动发布全流程
- **API 变现**：RapidAPI 上架自有 API，自动化收入管道
- **事件驱动**：Webhook 订阅 + 长期记忆 + 多 Agent 并行协作

## 开源组件

### vpsctl —— 零依赖 VPS 运维巡检 CLI 工具箱

本仓库首个开源组件，纯 Python 标准库实现（Python 3.10+），无任何第三方运行时依赖。
专为 Agent 自动化巡检场景设计：所有子命令支持 `--json` 结构化输出，可直接被 AI 流水线消费。

```bash
python3 -m vpsctl doctor --json          # 一键巡检（disk/memory/docker/certs 汇总）
python3 -m vpsctl disk --warn 80 --fail 90   # 磁盘使用率巡检，阈值可调
python3 -m vpsctl memory                 # 内存与 swap 巡检
python3 -m vpsctl docker --json          # Docker 容器状态巡检（无 docker 时优雅降级 skip）
python3 -m vpsctl cert example.com --hosts a.com,b.com   # TLS 证书到期检查
python3 -m vpsctl ports --public-only    # 端口监听清单（可过滤回环绑定）
```

退出码语义：存在 warn/fail 项返回 `1`，全部健康返回 `0`，可直接用于 cron 告警脚本与 Agent 自愈流水线。

测试：`python3 -m pytest tests/`（49 个测试，fixture + mock，不依赖真实 docker/网络）。

## 技术栈

- **Agent 框架**：OpenClaw (网关/技能), Hermes Agent (orchestration)
- **模型**：Claude 系列 / GPT 系列 / DeepSeek 系列 / StepFun Step 系列
- **工具链**：40+ MCP 工具 + VPS 原生工具 (Docker, Nginx, MySQL, Redis, R2, etc.)
- **每日 Token 消耗**：数百万级别（长链推理 + 多 Agent 协作）

## 架构分层

1. **网关层**：请求路由、安全校验、RapidAPI 变现、Webhook 订阅
2. **工具层**：MCP 协议工具 + VPS 原生 shell 命令封装
3. **业务层**：任务规划、长期记忆、验证闭环

## 典型场景

| 场景 | 人工耗时 | 自动化耗时 |
|------|---------|-----------|
| 新服务部署 + SSL | 2-3 小时 | 5-10 分钟 |
| 容器故障恢复 | 手动检查 10-30 分钟 | 自动检测 30 秒内 |
| 公众号文章发布 | 30-45 分钟 | 3-5 分钟 |

## 运行模式

- **多 Agent 并行**：部署、监控、发布等任务并发执行
- **长链推理闭环**：搜索 → 验证 → 执行 → 验证（拒绝采样）
- **事件驱动**：Uptime Kuma 告警 → 自动诊断 → 修复流水线

---

*本项目为个人 VPS 自动化实践，代码未完全开源，但可通过演示验证能力。*
