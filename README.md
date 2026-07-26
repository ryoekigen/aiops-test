# Linux Inspection Agent

部署在被巡检 Linux 服务器上的轻量 Agent。它执行固定的只读检查，将采集结果交给小米 MiMo 分析，并通过 FastAPI 返回巡检报告。

## 巡检内容

- CPU 使用率、核心数和系统负载
- 内存总量、可用量和使用率
- 根分区容量和使用率
- 启动时间与运行时长
- `systemctl --failed` 异常服务
- 到小米 MiMo API 的 TCP 连通性

Agent 不接受任意 Shell 命令，也不会让模型执行命令。模型只分析已经采集的结构化数据。

## API

- `GET /health`：Agent 存活检查，不需要 Token
- `GET /inspect/raw`：只采集原始数据，不调用模型
- `POST /inspect`：采集数据并调用小米模型生成中文报告

巡检接口必须携带：

```http
X-Agent-Token: your-agent-token
```

## Linux 本地运行

要求 Python 3.11+：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
cp .env.example .env
```

编辑 `.env`：

```dotenv
MIMO_API_KEY=sk-your-real-key
AGENT_API_TOKEN=replace-with-a-long-random-token
```

生成安全的 Agent Token：

```bash
openssl rand -hex 32
```

启动：

```bash
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

测试：

```bash
curl http://127.0.0.1:8000/health

curl -H "X-Agent-Token: your-agent-token" \
  http://127.0.0.1:8000/inspect/raw

curl -X POST \
  -H "X-Agent-Token: your-agent-token" \
  http://127.0.0.1:8000/inspect
```

`/inspect/raw` 成功说明 Agent 能读取服务器状态；`/inspect` 返回 `model_called: true` 和 `analysis`，说明服务器调用小米模型成功。

## GitHub Actions 自动部署

推送到 `main` 后，[deploy.yml](.github/workflows/deploy.yml) 会：

1. 在 Ubuntu Runner 上安装依赖并运行测试。
2. 在 Runner 构建 Linux wheels，并通过 SSH 上传代码、依赖和运行时 `.env`。
3. 在 `/opt/linux-inspection-agent` 创建虚拟环境。
4. 安装并重启 `linux-inspection-agent.service`。

在 GitHub 仓库的 `Settings → Secrets and variables → Actions` 中配置：

| Secret | 内容 |
| --- | --- |
| `SERVER_HOST` | Linux 服务器 IP 或域名 |
| `SERVER_USER` | SSH 用户；需要免密码 sudo 权限 |
| `SERVER_PORT` | SSH 端口；可不填，默认 22 |
| `SERVER_SSH_KEY` | SSH 私钥全文 |
| `SERVER_KNOWN_HOSTS` | 预先核验过的服务器 SSH 主机指纹 |
| `MIMO_API_KEY` | 小米 MiMo API Key |
| `AGENT_API_TOKEN` | 调用巡检接口的随机 Token |

可在可信终端生成 `SERVER_KNOWN_HOSTS` 的内容，并与服务器管理员提供的指纹核对：

```bash
ssh-keyscan -p 22 your-server.example.com
```

服务器需预装 `python3`、`python3-venv`、`systemd`，并允许 GitHub Runner 通过 SSH 连接。Python 依赖由 Runner 预先下载，服务器安装时不访问 PyPI。生产环境建议只在内网开放 8000 端口，或在前面配置 HTTPS 反向代理。

## 自动化测试

测试不会调用真实模型，也不会消耗额度：

```bash
.venv/bin/python -m pytest -q
```
