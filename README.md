# VPS AI Automation

基于 **OpenClaw + Hermes Agent** 构建的 VPS 自动化运维与 AI 原生工作流系统。

## 核心能力

- **多服务一键部署**：Open WebUI / CPA / Glance / n8n 等，自动配置 HTTPS/SSL
- **监控自愈**：集成 Uptime Kuma，容器故障自动 `docker network connect` 恢复
- **灰度发布工具链**：自动前置灰云 → 统一签发证书 → 切回橙云
- **内容自动化**：公众号文章抓取 → fastfish 格式化 → 自动发布全流程
- **API 变现**：RapidAPI 上架自有 API，自动化收入管道
- **事件驱动**：Webhook 订阅 + 长期记忆 + 多 Agent 并行协作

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
