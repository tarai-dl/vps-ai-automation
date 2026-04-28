# Quick Start

## Prerequisites

- VPS with Docker + Docker Compose installed
- Domain with Cloudflare DNS (optional, for SSL)
- GitHub personal access token (for repo cloning)

## One-Line Deploy

```bash
# Clone and run (Hermes Agent will handle the rest)
git clone https://github.com/tarai-dl/vps-ai-automation.git
cd vps-ai-automation
# TBD: actual deploy script
```

## Typical Workflows

### Deploy a new service (e.g. Open WebUI)

```
User: "Deploy Open WebUI on port 8080 with SSL"
↓
Hermes Agent → Planner: break down into tasks
↓
[1] Create docker-compose.yml
[2] Pull image (docker pull)
[3] Start container (docker up -d)
[4] Configure Nginx reverse proxy
[5] Request Let's Encrypt cert (if domain present)
[6] Verify service health
↓
Done: Open WebUI live at https://openwebui.yourdomain.com
```

### Auto-heal a crashed container

```
Uptime Kuma alert → Webhook → Hermes Agent
↓
Diagnose: "docker ps | grep <container>"
↓
Fix: "docker restart <container>" OR "docker network connect ..."
↓
Verify: "curl -f http://localhost:PORT/health"
↓
Report back to user (Weixin/Feishu)
```
