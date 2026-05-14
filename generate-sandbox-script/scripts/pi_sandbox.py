#!/usr/bin/env python3
"""
pi_sandbox.py — Create an OpenSandbox sandbox with project files, pi agent,
synced config, and SSH access.

Usage:
    python3 pi_sandbox.py [--workdir /path/to/project] [--image python:3.12-slim]
                          [--domain localhost:18982] [--api-key sandbox-api-key]
                          [--timeout 60] [--password sandbox]
"""

import argparse
import asyncio
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import timedelta
from io import BytesIO
from pathlib import Path

from opensandbox import Sandbox
from opensandbox.config import ConnectionConfig

# Directories to skip when copying project files
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", ".cache", ".mypy_cache", ".pytest_cache"}
SKIP_FILES = {".DS_Store", "Thumbs.db"}

# Pi config subdirectories to sync
PI_SYNC_DIRS = ["settings", "models", "auth", "extensions", "skills", "themes", "prompts"]


def parse_args():
    parser = argparse.ArgumentParser(description="Create a sandbox with SSH access")
    parser.add_argument("--image", default="python:3.12-slim", help="Docker image to use")
    parser.add_argument("--domain", default="localhost:18982", help="OpenSandbox server domain")
    parser.add_argument("--api-key", default="sandbox-api-key", help="API key for auth")
    parser.add_argument("--timeout", type=int, default=60, help="Sandbox timeout in minutes")
    parser.add_argument("--password", default="sandbox", help="SSH password")
    parser.add_argument("--workdir", default=None, help="Directory to copy into /workspace")
    parser.add_argument("--ssh-port", type=int, default=None, help="Host port for SSH forwarding (auto if not set)")
    return parser.parse_args()


def collect_files(workdir: str) -> bytes:
    """Collect files from workdir into a tar archive, skipping excluded paths."""
    buf = BytesIO()
    workdir_path = Path(workdir).resolve()

    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for root, dirs, files in os.walk(workdir_path):
            # Filter out skipped directories in-place
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

            for fname in files:
                if fname in SKIP_FILES:
                    continue
                fpath = Path(root) / fname
                arcname = str(fpath.relative_to(workdir_path))
                tar.add(fpath, arcname=arcname)

    return buf.getvalue()


def collect_pi_config() -> bytes | None:
    """Collect pi config from ~/.pi/ into a tar archive."""
    pi_dir = Path.home() / ".pi"
    if not pi_dir.is_dir():
        return None

    buf = BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for sub in PI_SYNC_DIRS:
            subdir = pi_dir / sub
            if subdir.exists():
                tar.add(subdir, arcname=sub)
            # Also copy top-level files (e.g., settings.toml)
        for item in pi_dir.iterdir():
            if item.is_file():
                tar.add(item, arcname=item.name)
            elif item.is_dir() and item.name not in PI_SYNC_DIRS:
                tar.add(item, arcname=item.name)

    return buf.getvalue()


async def install_ssh(sandbox: Sandbox, password: str):
    """Install and configure SSH server inside the sandbox."""
    print("  Installing SSH server...")

    # Install openssh-server and set password
    cmds = [
        # Update and install SSH
        "apt-get update && apt-get install -y openssh-server sudo",
        # Create SSH directory
        "mkdir -p /run/sshd",
        # Set root password
        f'echo "root:{password}" | chpasswd',
        # Allow root login
        "sed -i 's/^#PermitRootLogin.*/PermitRootLogin yes/' /etc/ssh/sshd_config",
        "sed -i 's/^#PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config",
        # Ensure PasswordAuthentication is set (in case the line wasn't commented)
        "grep -q '^PasswordAuthentication' /etc/ssh/sshd_config || echo 'PasswordAuthentication yes' >> /etc/ssh/sshd_config",
        "grep -q '^PermitRootLogin' /etc/ssh/sshd_config || echo 'PermitRootLogin yes' >> /etc/ssh/sshd_config",
    ]

    for cmd in cmds:
        result = await sandbox.commands.run(cmd)
        if result.exit_code != 0:
            print(f"    Warning: command failed (exit {result.exit_code}): {cmd[:60]}...")
            if result.logs.stdout:
                for log in result.logs.stdout:
                    text = log.text or ""
                    if text:
                        print(f"      {text[:200]}")

    # Start SSH daemon
    result = await sandbox.commands.run("/usr/sbin/sshd")
    if result.exit_code != 0:
        print("    Warning: sshd start returned non-zero (may already be running)")

    # Verify SSH is listening
    result = await sandbox.commands.run("ss -tlnp | grep :22 || netstat -tlnp 2>/dev/null | grep :22 || echo 'checking...'")
    print("  SSH server installed.")


async def install_shells(sandbox: Sandbox):
    """Install bash and fish, set fish as the default shell."""
    print("  Installing shells (bash + fish)...")

    cmds = [
        # Ensure bash is installed (may already be present)
        "apt-get install -y bash",
        # Install fish shell
        "apt-get install -y fish",
        # Set fish as default shell for root
        'chsh -s /usr/bin/fish root',
    ]

    for cmd in cmds:
        result = await sandbox.commands.run(cmd)
        if result.exit_code != 0:
            print(f"    Warning: command failed (exit {result.exit_code}): {cmd[:60]}...")
            if result.logs.stdout:
                for log in result.logs.stdout:
                    text = log.text or ""
                    if text:
                        print(f"      {text[:200]}")

    # Verify fish is available
    result = await sandbox.commands.run("fish --version")
    if result.exit_code == 0 and result.logs.stdout:
        print(f"  Fish installed: {result.logs.stdout[0].text.strip()}")
    print("  Default shell set to fish.")


async def install_node_and_pi(sandbox: Sandbox):
    """Install Node.js, npm, and pi agent inside the sandbox."""
    print("  Installing Node.js and npm...")

    # Install curl, then Node.js
    result = await sandbox.commands.run("apt-get install -y curl ca-certificates")

    # Install Node.js 20.x
    result = await sandbox.commands.run("curl -fsSL https://deb.nodesource.com/setup_20.x | bash -")
    result = await sandbox.commands.run("apt-get install -y nodejs")

    print("  Installing pi agent...")
    result = await sandbox.commands.run("npm install -g @mariozechner/pi-coding-agent")
    if result.exit_code != 0:
        print("    Warning: pi agent install may have failed, checking...")
        result = await sandbox.commands.run("which pi || echo 'pi not found'")
        print(f"    {result.logs.stdout[0].text if result.logs.stdout else 'no output'}")
    else:
        print("  Pi agent installed.")


async def copy_files(sandbox: Sandbox, workdir: str):
    """Copy project files into /workspace in the sandbox."""
    print(f"  Copying project files from {workdir}...")

    tar_data = collect_files(workdir)
    if not tar_data:
        print("    No files to copy.")
        return

    # Write tar to a temp file in sandbox, then extract
    await sandbox.files.write_file("/tmp/workspace.tar.gz", tar_data)
    result = await sandbox.commands.run("mkdir -p /workspace && tar xzf /tmp/workspace.tar.gz -C /workspace && rm /tmp/workspace.tar.gz")
    if result.exit_code != 0:
        print(f"    Warning: file extraction had issues (exit {result.exit_code})")
    else:
        # Count files copied
        result = await sandbox.commands.run("find /workspace -type f | wc -l")
        count = result.logs.stdout[0].text.strip() if result.logs.stdout else "?"
        print(f"  Copied {count} files to /workspace")


async def copy_pi_config(sandbox: Sandbox):
    """Copy pi config from host into ~/.pi/ in the sandbox."""
    print("  Syncing pi config...")

    tar_data = collect_pi_config()
    if not tar_data:
        print("    No pi config found at ~/.pi/, skipping.")
        return

    await sandbox.files.write_file("/tmp/pi-config.tar.gz", tar_data)
    result = await sandbox.commands.run("mkdir -p /root/.pi && tar xzf /tmp/pi-config.tar.gz -C /root/.pi && rm /tmp/pi-config.tar.gz")
    if result.exit_code != 0:
        print(f"    Warning: pi config extraction had issues (exit {result.exit_code})")
    else:
        print("  Pi config synced.")


def find_sandbox_container_id(sandbox_id: str) -> str | None:
    """Find the Docker container ID for a sandbox by inspecting running containers."""
    try:
        # Try by opensandbox.io/id label
        result = subprocess.run(
            ["docker", "ps", "--filter", f"label=opensandbox.io/id={sandbox_id}", "--format", "{{.ID}}"],
            capture_output=True, text=True, timeout=10
        )
        container_id = result.stdout.strip()
        if container_id:
            return container_id

        # Fallback: look for containers with the sandbox ID in the name
        result = subprocess.run(
            ["docker", "ps", "--filter", f"name=sandbox-{sandbox_id[:8]}", "--format", "{{.ID}}"],
            capture_output=True, text=True, timeout=10
        )
        container_id = result.stdout.strip()
        if container_id:
            return container_id

        # Last fallback: most recent sandbox container
        result = subprocess.run(
            ["docker", "ps", "--filter", "name=sandbox-", "--format", "{{.ID}}", "--latest"],
            capture_output=True, text=True, timeout=10
        )
        container_id = result.stdout.strip()
        if container_id:
            return container_id

    except Exception as e:
        print(f"    Warning: could not find sandbox container: {e}")

    return None


def get_container_ip(container_id: str) -> str | None:
    """Get the Docker container's IP address."""
    try:
        result = subprocess.run(
            ["docker", "inspect", container_id, "--format", "{{.NetworkSettings.IPAddress}}"],
            capture_output=True, text=True, timeout=10
        )
        ip = result.stdout.strip()
        if ip and ip != "":
            return ip
    except Exception as e:
        print(f"    Warning: could not get container IP: {e}")

    return None


def setup_ssh_forwarder(sandbox_id: str, ssh_port: int | None = None) -> int | None:
    """Set up SSH port forwarding using a socat container."""
    print("  Setting up SSH port forwarding...")

    # Find the sandbox container
    container_id = find_sandbox_container_id(sandbox_id)
    if not container_id:
        print("    Could not find sandbox container for SSH forwarding.")
        print("    You can use 'docker exec -it <container-id> bash' for direct access.")
        return None

    # Get container IP
    sandbox_ip = get_container_ip(container_id)
    if not sandbox_ip:
        print("    Could not get sandbox container IP.")
        print("    You can use 'docker exec -it <container-id> bash' for direct access.")
        return None

    # Determine host port
    if ssh_port is None:
        # Find an available port
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("", 0))
        ssh_port = sock.getsockname()[1]
        sock.close()

    fwd_name = f"ssh-fwd-{container_id[:12]}"

    # Remove any existing forwarder with same name
    subprocess.run(["docker", "rm", "-f", fwd_name], capture_output=True)

    # Start the socat forwarder
    print(f"  Starting SSH forwarder on port {ssh_port}...")
    result = subprocess.run(
        [
            "docker", "run", "-d",
            "--name", fwd_name,
            "-p", f"{ssh_port}:2222",
            "alpine/socat",
            "TCP-LISTEN:2222,fork,reuseaddr",
            f"TCP:{sandbox_ip}:22"
        ],
        capture_output=True, text=True, timeout=15
    )

    if result.returncode != 0:
        print(f"    Failed to start SSH forwarder: {result.stderr}")
        return None

    # Wait a moment for socat to start
    time.sleep(1)

    # Verify forwarder is running
    result = subprocess.run(
        ["docker", "ps", "--filter", f"name={fwd_name}", "--format", "{{.Status}}"],
        capture_output=True, text=True, timeout=10
    )

    if "Up" in result.stdout:
        print(f"  SSH forwarder running (container: {fwd_name})")
        return ssh_port
    else:
        print(f"    Warning: forwarder may not be running properly")
        return ssh_port  # Return port anyway, might still work


async def keep_alive(sandbox: Sandbox, timeout_minutes: int):
    """Keep the sandbox alive by periodically renewing its timeout."""
    try:
        while True:
            await asyncio.sleep(60)  # Check every minute
            # Renew for another timeout_minutes
            await sandbox.renew(timedelta(minutes=timeout_minutes))
    except asyncio.CancelledError:
        pass
    except KeyboardInterrupt:
        pass


async def main():
    args = parse_args()

    workdir = args.workdir or os.getcwd()
    if not os.path.isdir(workdir):
        print(f"Error: '{workdir}' is not a valid directory.")
        sys.exit(1)

    print(f"Creating sandbox with:")
    print(f"  Image:    {args.image}")
    print(f"  Server:   {args.domain}")
    print(f"  Workdir:  {workdir}")
    print(f"  Timeout:  {args.timeout} minutes")
    print(f"  Password: {args.password}")
    print()

    # Check server is running
    import httpx
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"http://{args.domain}/health", timeout=5)
            if resp.status_code != 200:
                print(f"Error: Server health check failed (status {resp.status_code})")
                sys.exit(1)
        except Exception as e:
            print(f"Error: Cannot reach server at http://{args.domain}/health: {e}")
            print("Start the server first (use the start-server skill).")
            sys.exit(1)

    print("Server is running.")
    print()

    # Create connection config
    config = ConnectionConfig(
        api_key=args.api_key,
        domain=args.domain,
        protocol="http",
        use_server_proxy=True,
    )

    # Create sandbox
    print("Creating sandbox...")
    try:
        sandbox = await Sandbox.create(
            args.image,
            timeout=timedelta(minutes=args.timeout),
            ready_timeout=timedelta(seconds=60),
            resource={"cpu": "1", "memory": "2Gi"},
            connection_config=config,
        )
        print(f"Sandbox created: {sandbox.id}")
        print()
    except Exception as e:
        print(f"Error creating sandbox: {e}")
        sys.exit(1)

    try:
        # Install SSH server
        await install_ssh(sandbox, args.password)

        # Install shells (bash + fish, set fish as default)
        await install_shells(sandbox)

        # Install Node.js and pi agent
        await install_node_and_pi(sandbox)

        # Copy project files
        await copy_files(sandbox, workdir)

        # Copy pi config
        await copy_pi_config(sandbox)

        # Set up SSH forwarding
        ssh_port = setup_ssh_forwarder(sandbox.id, args.ssh_port)

        print()
        print("=" * 60)
        print("SANDBOX READY")
        print("=" * 60)
        print(f"  Sandbox ID:  {sandbox.id}")
        print(f"  Workdir:     /workspace")
        print(f"  Pi config:   ~/.pi/")

        if ssh_port:
            print()
            print(f"  SSH Access:")
            print(f"    ssh root@127.0.0.1 -p {ssh_port}")
            print(f"    password: {args.password}")
            print()
            print("  If you get a 'REMOTE HOST IDENTIFICATION HAS CHANGED' warning:")
            print(f"    ssh-keygen -R '[127.0.0.1]:{ssh_port}'")
        else:
            print()
            print("  SSH forwarding not available.")
            container_id = find_sandbox_container_id(sandbox.id)
            if container_id:
                print(f"  Use direct access: docker exec -it {container_id[:12]} bash")

        print()
        print("  Press Ctrl+C to stop (sandbox remains alive until timeout).")
        print("=" * 60)

        # Keep alive
        await keep_alive(sandbox, args.timeout)

    except KeyboardInterrupt:
        print("\nStopping... (sandbox remains alive)")
    finally:
        # Close local resources (sandbox stays alive on server)
        await sandbox.close()


if __name__ == "__main__":
    asyncio.run(main())
