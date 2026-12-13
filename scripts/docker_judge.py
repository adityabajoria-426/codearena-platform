"""Opt-in development worker for trusted local exercises. Never mount Docker in the API."""

import json
from pathlib import Path
import subprocess
import sys
import uuid

HERE = Path(__file__).resolve().parent
IMAGE = "codearena-local-judge:1"
LANGUAGES = {"python": 71, "cpp": 54, "java": 62}


def worker_command(env, python, enabled):
    env["CODEARENA_LOCAL_JUDGE"] = "0"
    if not enabled:
        return [str(python), "-m", "app.worker"]
    if env["ENVIRONMENT"] != "development" or env["QUEUE_MODE"] != "local":
        raise SystemExit("The Docker runner requires local development mode.")
    # Only the runner and Dockerfile are in the build context.
    try:
        subprocess.run(
            ["docker", "build", "-t", IMAGE, str(HERE / "judge_image")], check=True
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        raise SystemExit(
            "Start Docker with Linux containers and check the image build above."
        ) from exc
    env.update(
        CODEARENA_LOCAL_JUDGE="1",
        JUDGE0_URL="",
        JUDGE0_LANGUAGE_IDS=json.dumps(LANGUAGES),
    )
    return [str(python), str(HERE / "docker_judge.py")]


class DockerJudge:
    def run(self, source, language_id, case, version):
        from app.judge import JudgeUnavailable, normalized, preview

        language = next((k for k, v in LANGUAGES.items() if v == language_id), None)
        if not language:
            raise JudgeUnavailable("Unsupported local language")
        job = dict(
            language=language,
            source=source,
            stdin=case["stdin"],
            time=version.time_limit,
            memory=version.memory_limit,
        )
        name = "arena-" + uuid.uuid4().hex
        # One case per container. No source in argv, logs, bind mounts or environment.
        command = [
            "docker",
            "run",
            "--pull=never",
            "--rm",
            "--name",
            name,
            "--interactive",
            "--log-driver=none",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--user=65534:65534",
            "--memory=512m",
            "--memory-swap=512m",
            "--pids-limit=64",
            "--cpus=1",
            "--ulimit=cpu=9:10",
            "--ulimit=nproc=60:60",
            "--ulimit=core=0:0",
            "--tmpfs=/tmp:rw,exec,nosuid,nodev,size=32m",
            IMAGE,
        ]
        try:
            process = subprocess.run(
                command,
                input=json.dumps(job).encode(),
                stdout=subprocess.PIPE,
                check=True,
                timeout=40,
            )
            result = json.loads(process.stdout)
            output = result["stdout"]
            verdict = result["verdict"]
            if verdict == "OK":
                verdict = (
                    "ACCEPTED"
                    if normalized(output) == normalized(case["expected"])
                    else "WRONG_ANSWER"
                )
            elif verdict not in {
                "RUNTIME_ERROR",
                "TIME_LIMIT_EXCEEDED",
                "COMPILATION_ERROR",
            }:
                raise ValueError("Invalid local verdict")
            return dict(
                verdict=verdict,
                stdout=preview(output),
                error=preview(result["error"]),
                runtime_ms=int(result["runtime_ms"]),
                memory_kb=0,
            )
        except subprocess.TimeoutExpired as exc:
            subprocess.run(["docker", "kill", name], capture_output=True, timeout=10)
            raise JudgeUnavailable("Local container did not respond") from exc
        except (
            OSError,
            subprocess.SubprocessError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            raise JudgeUnavailable("Check the local Docker runner") from exc


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent / "services" / "api"))
    from app.config import settings
    from app.worker import main

    settings.validate()
    if not settings.local_judge:
        raise SystemExit(
            "Use python scripts/dev.py --local-judge to start the local runner."
        )
    main(adapter=DockerJudge())
