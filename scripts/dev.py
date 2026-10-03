"""One-command development setup for Windows, macOS, and Linux. Python 3.12+ and Node 24 required."""

from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "services" / "api"
WEB = ROOT / "apps" / "web"
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def command(args, cwd=ROOT, **kwargs):
    return subprocess.run([str(a) for a in args], cwd=cwd, check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Install dependencies, migrate, and create local demo accounts",
    )
    parser.add_argument("--setup-only", action="store_true")
    args = parser.parse_args()
    if sys.version_info < (3, 12):
        raise SystemExit("Install Python 3.12 or later first.")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise SystemExit("Install Node.js 24 LTS, then reopen your terminal.")
    env = os.environ.copy()
    config = ROOT / ".env"
    if config.exists():
        for line in config.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, value = line.split("=", 1)
                env.setdefault(key.strip(), value.strip().strip("'\""))
    env.setdefault("ENVIRONMENT", "development")
    env.setdefault("WEB_ORIGIN", "http://localhost:3000")
    env.setdefault("COOKIE_SECURE", "false")
    env["QUEUE_MODE"] = "local"
    env["NEXT_TELEMETRY_DISABLED"] = "1"
    if env["ENVIRONMENT"] != "development":
        raise SystemExit(
            "This launcher is for local development. Use the deployment guide for production."
        )
    if args.setup or args.setup_only:
        if not PYTHON.exists():
            command([sys.executable, "-m", "venv", VENV])
        command(
            [PYTHON, "-m", "pip", "install", "-r", "requirements-dev.txt"], API, env=env
        )
        command([PYTHON, "-m", "alembic", "upgrade", "head"], API, env=env)
        command([PYTHON, "-m", "app.seed", "--demo"], API, env=env)
        command([npm, "ci"], WEB, env=env)
    if args.setup_only:
        return
    if not PYTHON.exists() or not (WEB / "node_modules").exists():
        raise SystemExit("Run python scripts/dev.py --setup first.")
    children = []
    try:
        # API is loopback-only in local mode. Next proxies same-origin requests to it.
        children.append(
            subprocess.Popen(
                [
                    str(PYTHON),
                    "-m",
                    "uvicorn",
                    "app.main:app",
                    "--no-access-log",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                ],
                cwd=API,
                env=env,
            )
        )
        for _ in range(40):
            try:
                urllib.request.urlopen("http://127.0.0.1:8000/api/health", timeout=1)
                break
            except Exception:
                if children[0].poll() is not None:
                    raise RuntimeError("API failed to start. Check the output above.")
                time.sleep(0.25)
        else:
            raise RuntimeError("API did not become ready.")
        children.append(
            subprocess.Popen([str(PYTHON), "-m", "app.worker"], cwd=API, env=env)
        )
        children.append(subprocess.Popen([npm, "run", "dev"], cwd=WEB, env=env))
        print(
            "\nOpen http://localhost:3000\nDemo: student@codearena.local / ArenaDemo!2026\nPress Ctrl+C to stop all services.\n",
            flush=True,
        )
        while all(p.poll() is None for p in children):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for child in reversed(children):
            if child.poll() is None:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill", "/PID", str(child.pid), "/T", "/F"],
                        capture_output=True,
                    )
                else:
                    child.terminate()
        for child in children:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()


if __name__ == "__main__":
    main()
