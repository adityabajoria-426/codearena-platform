"""Runs only inside a disposable, offline development container."""

import json
import math
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tempfile
import time

JVM = [
    "-XX:+UseSerialGC",
    "-XX:ActiveProcessorCount=1",
    "-XX:ReservedCodeCacheSize=32m",
    "-XX:MaxMetaspaceSize=96m",
    "-Xms8m",
    "-Xmx96m",
    "-Xss512k",
]
LANGUAGES = {
    "python": ("main.py", None, ["python3", "-I", "-B", "main.py"]),
    "cpp": ("main.cpp", ["g++", "-std=c++17", "main.cpp", "-o", "main"], ["./main"]),
    "java": (
        "Main.java",
        ["javac", "-proc:none", *["-J" + arg for arg in JVM], "Main.java"],
        ["java", *JVM, "Main"],
    ),
}


def execute(job):
    language = job["language"]
    filename, compiler, command = LANGUAGES[language]
    Path(filename).write_text(job["source"], encoding="utf-8")
    for compiling, args in [(True, compiler), (False, command)]:
        if not args:
            continue
        cpu = 8 if compiling else max(1, min(8, math.ceil(job["time"])))
        # Java reserves additional virtual address space for the VM. Its heap is capped separately.
        memory_kb = (
            1536 * 1024
            if language == "java"
            else 512 * 1024
            if compiling
            else job["memory"]
        )
        file_size = 8 * 1024**2 if compiling else 65536

        def limits():
            resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
            resource.setrlimit(resource.RLIMIT_FSIZE, (file_size, file_size))
            resource.setrlimit(resource.RLIMIT_AS, (memory_kb * 1024,) * 2)

        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            started = time.monotonic()
            try:
                process = subprocess.run(
                    args,
                    input=b"" if compiling else job["stdin"].encode(),
                    stdout=out,
                    stderr=err,
                    timeout=cpu * 3,
                    preexec_fn=limits,
                )
                status = process.returncode
            except subprocess.TimeoutExpired:
                status = -signal.SIGXCPU
            elapsed = round((time.monotonic() - started) * 1000)
            if compiling and status == 0:
                continue
            out.seek(0)
            err.seek(0)
            stdout = out.read(65537).decode(errors="replace")
            error = err.read(16000).decode(errors="replace")
            if compiling:
                verdict = "COMPILATION_ERROR"
                error = error or stdout or "Compilation failed."
                stdout = ""
            elif status == -signal.SIGXCPU:
                verdict, error = (
                    "TIME_LIMIT_EXCEEDED",
                    "The program exceeded the time limit.",
                )
            elif status or len(stdout.encode()) >= 65536:
                verdict = "RUNTIME_ERROR"
                error = error or (
                    "Output limit reached."
                    if len(stdout.encode()) >= 65536
                    else f"Program exited with status {status}."
                )
            else:
                verdict = "OK"
            return dict(verdict=verdict, stdout=stdout, error=error, runtime_ms=elapsed)


if __name__ == "__main__":
    print(json.dumps(execute(json.load(sys.stdin))))
