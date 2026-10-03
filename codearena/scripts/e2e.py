"""Run real browser journeys against a disposable local database. Build the web app first."""

from pathlib import Path
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "services" / "api"
WEB = ROOT / "apps" / "web"


def ready(url, process):
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError("A service exited before startup completed.")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("Service startup timed out: " + url)


def main():
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    for port in (3000, 8000):
        with socket.socket() as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit(
                    f"Port {port} is already in use. Stop the local app before running this isolated test."
                )
    with tempfile.TemporaryDirectory(prefix="codearena-e2e-") as tmp:
        env = os.environ.copy()
        env.update(
            DATABASE_URL="sqlite:///" + str(Path(tmp) / "e2e.db"),
            ENVIRONMENT="development",
            WEB_ORIGIN="http://localhost:3000",
            COOKIE_SECURE="false",
            QUEUE_MODE="local",
            JUDGE0_URL="",
            OPENAI_API_KEY="",
            AI_MODEL="",
            NEXT_TELEMETRY_DISABLED="1",
            API_INTERNAL_URL="http://127.0.0.1:8000",
        )
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=API,
            env=env,
            check=True,
        )
        subprocess.run(
            [sys.executable, "-m", "app.seed", "--demo"], cwd=API, env=env, check=True
        )
        processes = []
        handles = []
        try:
            for label, args, cwd in [
                (
                    "api",
                    [
                        sys.executable,
                        "-m",
                        "uvicorn",
                        "app.main:app",
                        "--no-access-log",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        "8000",
                    ],
                    API,
                ),
                ("worker", [sys.executable, "-m", "app.worker"], API),
                ("web", [npm, "run", "start"], WEB),
            ]:
                handle = open(Path(tmp) / (label + ".log"), "w+", encoding="utf-8")
                handles.append(handle)
                processes.append(
                    subprocess.Popen(
                        args, cwd=cwd, env=env, stdout=handle, stderr=subprocess.STDOUT
                    )
                )
            ready("http://127.0.0.1:8000/api/health", processes[0])
            ready("http://localhost:3000/login", processes[2])
            result = subprocess.run(
                [npm, "run", "test:e2e", "--", *sys.argv[1:]], cwd=WEB, env=env
            )
            if result.returncode == 0 and env.get("CAPTURE_SCREENSHOTS") == "1":
                subprocess.run(
                    [shutil.which("node"), "scripts/capture.mjs"],
                    cwd=WEB,
                    env=env,
                    check=True,
                )
            if result.returncode:
                for handle in handles:
                    handle.flush()
                    handle.seek(0)
                    print(handle.read()[-3000:])
            return result.returncode
        finally:
            for process in reversed(processes):
                if os.name == "nt" and process.poll() is None:
                    subprocess.run(
                        ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                        capture_output=True,
                    )
                elif process.poll() is None:
                    process.terminate()
            for process in processes:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
            for handle in handles:
                handle.close()


if __name__ == "__main__":
    raise SystemExit(main())
