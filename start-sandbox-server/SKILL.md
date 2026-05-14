---
name: start-sandbox-server
description: Start the OpenSandbox lifecycle server on port 18982 using Docker runtime. Use when the user wants to start, check, or stop the OpenSandbox server.
---

# Start OpenSandbox Server

Start the OpenSandbox lifecycle server on port 18982 with Docker runtime.

## Prerequisites

- Docker Engine running
- Python 3.10+ with `uv` available
- Config file at `~/.sandbox.toml` (already configured for port 18982)

## Start the Server

```bash
uvx opensandbox-server
```

This reads `~/.sandbox.toml` which is already configured with:
- `host = "127.0.0.1"`
- `port = 18982`
- `runtime.type = "docker"`
- `api_key = "sandbox-api-key"`

The server listens on `http://127.0.0.1:18982`.

### Verify It Is Running

```bash
curl http://127.0.0.1:18982/health
# → {"status": "healthy"}
```

API docs are available at:
- Swagger UI: http://127.0.0.1:18982/docs
- ReDoc: http://127.0.0.1:18982/redoc

### Background Mode

To run in the background:

```bash
nohup uvx opensandbox-server > /tmp/opensandbox-server.log 2>&1 &
echo $!
```

Or use `screen`/`tmux`:

```bash
screen -dmS opensandbox-server uvx opensandbox-server
```

## Stop the Server

Find and kill the running process:

```bash
pkill -f opensandbox_server.main
# or
lsof -ti:18982 | xargs kill
```

## Troubleshooting

### Port Already in Use

```bash
lsof -i:18982
lsof -ti:18982 | xargs kill
```

### Docker Not Running

```bash
docker info
# Start Docker Desktop if not running
```

### Config Issues

```bash
cat ~/.sandbox.toml
# Verify port = 18982 and runtime.type = "docker"
```

### Server Won't Start

Check logs:
```bash
uvx opensandbox-server 2>&1 | head -50
```

## Server Config Reference

The config at `~/.sandbox.toml` controls server behavior. Key settings:

| Key | Current Value | Description |
|-----|---------------|-------------|
| `server.host` | `127.0.0.1` | Bind address |
| `server.port` | `18982` | Listen port |
| `server.api_key` | `sandbox-api-key` | API key for auth |
| `runtime.type` | `docker` | Runtime backend |
| `runtime.execd_image` | `opensandbox/execd:v1.0.14` | Exec daemon image |
| `docker.network_mode` | `bridge` | Docker networking |

For full config reference, see [configuration.md](https://github.com/alibaba/OpenSandbox/blob/main/server/configuration.md).
