---
name: generate-sandbox-script
description: Create an OpenSandbox sandbox with the current directory (or user-specified directory) copied in, pi agent installed, host config synced, and SSH access for interactive use. Use when the user wants an interactive sandbox environment with SSH.
user-invocable: true
argument-hint: "[directory-path]"
---

# Sandbox with SSH Access

Create a sandbox with project files, pi agent, synced config, and SSH access.

## Quick Start

Run the setup script (use `PYTHONUNBUFFERED=1` so output appears in real time):

```bash
PYTHONUNBUFFERED=1 python3 ~/.pi/agent/skills/generate-sandbox-script/scripts/pi_sandbox.py
```

With a specific directory to copy:

```bash
PYTHONUNBUFFERED=1 python3 ~/.pi/agent/skills/generate-sandbox-script/scripts/pi_sandbox.py --workdir /path/to/project
```

Full options:

```bash
PYTHONUNBUFFERED=1 python3 ~/.pi/agent/skills/generate-sandbox-script/scripts/pi_sandbox.py \
  --image python:3.12-slim \
  --domain localhost:18982 \
  --api-key sandbox-api-key \
  --timeout 60 \
  --password sandbox \
  --ssh-port 22222 \
  --workdir /path/to/project
```

> **Note:** Always prefix with `PYTHONUNBUFFERED=1` — without it, Python buffers stdout and you won't see progress output until the script finishes or errors.

Or use the shell helper:

```bash
~/.pi/agent/skills/generate-sandbox-script/scripts/sandbox-ssh.sh [directory]
```

## What the Script Does

1. **Creates a sandbox** from the specified Docker image via the OpenSandbox server on port 18982
2. **Installs** npm, Node.js, pi agent, and SSH server inside the sandbox
3. **Copies pi config** from `~/.pi/` on the host (settings, models, auth, extensions, skills, themes, prompts)
4. **Copies project files** from `--workdir` (defaults to current directory) into `/workspace` in the sandbox (skips `.git`, `node_modules`, `__pycache__`, `.venv`, etc.)
5. **Sets up SSH port forwarding** via a socat container (the OpenSandbox server only maps ports 8080 and 44772, so port 22 is forwarded through a separate container)
6. **Prints SSH credentials** and keeps the sandbox alive until Ctrl+C

## SSH Connection

After the script outputs credentials, connect with:

```bash
ssh root@127.0.0.1 -p <ssh-port>
# password: <shown-password>
```

If you get a "REMOTE HOST IDENTIFICATION HAS CHANGED" warning (from a previous sandbox on the same port), clear the old key:

```bash
ssh-keygen -R "[127.0.0.1]:<ssh-port>"
```

Inside the sandbox:
- Project files are at `/workspace`
- Pi agent is installed globally (`pi` command available)
- Pi config is synced from host at `~/.pi/`

## Alternative Access

If SSH forwarding fails, use `docker exec` directly:

```bash
docker exec -it <container-id> bash
```

The container ID is printed by the script (e.g., `fee24703b0c7`).

## Prerequisites

- OpenSandbox server running on port 18982 (use `start-sandbox-server` skill)
- Docker running
- Python 3.10+ with `opensandbox` SDK installed
- `alpine/socat` Docker image (pulled automatically on first run)

## Cleanup

```bash
# Stop the SSH forwarder
docker rm -f ssh-fwd-<container-id-first-12-chars>

# Kill the sandbox via API
# (or let it expire after the timeout)
```

## Troubleshooting

### Server Not Running

```bash
curl http://localhost:18982/health
# If fails, start the server first (see start-sandbox-server skill)
```

### SSH Connection Refused

The OpenSandbox server does **not** expose port 22 directly. The script creates a separate socat container to forward a host port to the sandbox's SSH. Check:

```bash
# Check the forwarder is running
docker ps | grep ssh-fwd

# Check the sandbox container is running
docker ps | grep sandbox-

# Check socat is listening inside the forwarder
docker exec ssh-fwd-<id> ps aux
```

If the forwarder crashed, restart it manually:

```bash
# Get sandbox container IP
SANDBOX_IP=$(docker inspect <container-id> --format '{{.NetworkSettings.IPAddress}}')

# Restart forwarder
docker run -d --name ssh-fwd-manual -p 22222:2222 alpine/socat \
  TCP-LISTEN:2222,fork,reuseaddr TCP:${SANDBOX_IP}:22
```

### SSH Host Key Mismatch

Each new sandbox generates new SSH keys. If you reuse a port, clear the old key:

```bash
ssh-keygen -R "[127.0.0.1]:<port>"
```

### Pi Config Not Found

The script looks for `~/.pi/`. If it doesn't exist, config sync is skipped (pi still works with defaults).

### SDK Not Installed

Install the SDK from the [Python SDK repo](https://github.com/alibaba/OpenSandbox/tree/main/sdks/sandbox/python):

```bash
pip install opensandbox
```

### socat Image Not Available

```bash
docker pull alpine/socat
```

### SSH Forwarder Can't Find Sandbox Container

The script discovers the sandbox container using the Docker label `opensandbox.io/id`. If the forwarder reports "Could not find sandbox container", verify the label:

```bash
# Check labels on the sandbox container
docker inspect <container-id> --format '{{json .Config.Labels}}'
# Should contain: "opensandbox.io/id": "<sandbox-id>"

# Manually get the container IP
SANDBOX_IP=$(docker inspect <container-id> --format '{{.NetworkSettings.IPAddress}}')
echo $SANDBOX_IP
```

### No Output from Script (Hangs Silently)

Python buffers stdout when not writing to a terminal. Always run with:

```bash
PYTHONUNBUFFERED=1 python3 ~/.pi/agent/skills/generate-sandbox-script/scripts/pi_sandbox.py ...
```

### Orphaned Containers from Failed Runs

If the script is killed mid-run (timeout, Ctrl+C), leftover containers may remain:

```bash
# List orphaned forwarders
docker ps -a | grep ssh-fwd

# Clean them up
docker rm -f ssh-fwd-*

# List all sandbox containers (including stopped)
docker ps -a --filter 'name=sandbox-'

# Remove specific orphaned sandbox
docker rm -f <container-id>
```

## Known Limitations

- **Port 22 is not exposed by the OpenSandbox server** — SSH requires a separate socat forwarder container
- **`--network host` doesn't work on macOS** — Docker Desktop runs in a VM, so the forwarder uses bridge networking with the sandbox container's IP
- **Each sandbox run creates a new forwarder container** — clean up with `docker rm -f ssh-fwd-*` when done
- **Killing the script mid-run leaves orphaned containers** — clean up with `docker rm -f ssh-fwd-*` and any stopped `sandbox-*` containers
- **Python output is buffered by default** — always use `PYTHONUNBUFFERED=1` prefix to see real-time progress

## Script Location

Python script: `~/.pi/agent/skills/generate-sandbox-script/scripts/pi_sandbox.py`
Shell helper: `~/.pi/agent/skills/generate-sandbox-script/scripts/sandbox-ssh.sh`
