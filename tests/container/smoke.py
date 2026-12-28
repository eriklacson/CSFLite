"""Container smoke check: builds the image and runs one step's demo against it (plan phase4-web-interface).

Usage: python tests/container/smoke.py <step>

Each step's demo runs in a fresh container from `docker-compose.yml`, under its own Compose project
name, and the container is removed afterwards. Only the standard library is used. A random secret key
is made for each run (decision 23), so no file holds a key value.

This is a demo script that each step extends. It is not a locked test (CHK-0010 F-7).
"""

import http.client
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROJECT = "csflite-smoke"
SERVICE = "csflite"


class SmokeFailure(Exception):
    pass


def check(condition, message):
    if not condition:
        raise SmokeFailure(message)
    print(f"  ok  {message}")


def compose(*args, env=None, check_rc=True, timeout=900):
    # An empty env file: a developer's own .env must not change the demo.
    cmd = ["docker", "compose", "--project-name", PROJECT, "--env-file", os.devnull, *args]
    full_env = {k: v for k, v in os.environ.items() if not k.startswith("CSFLITE_") and k != "PORT"}
    full_env.update(env or {})
    r = subprocess.run(  # noqa: S603
        cmd, cwd=PROJECT_ROOT, env=full_env, capture_output=True, text=True, timeout=timeout
    )
    if check_rc and r.returncode != 0:
        raise SmokeFailure(f"{' '.join(cmd)} failed ({r.returncode})\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r


def get(port, path, host="localhost"):
    """GET over plain HTTP from this machine. http.client ignores proxy settings."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", path, headers={"Host": host})
        r = conn.getresponse()
        return r.status, r.read().decode("utf-8", "replace")
    finally:
        conn.close()


def wait_healthy(env, seconds=90):
    deadline = time.monotonic() + seconds
    status = "unknown"
    while time.monotonic() < deadline:
        r = compose("ps", "--all", "--format", "json", env=env, check_rc=False)
        rows = [json.loads(line) for line in r.stdout.splitlines() if line.strip().startswith("{")]
        status = rows[0].get("Health", "") if rows else "no container"
        if status == "healthy":
            return status
        if rows and rows[0].get("State") == "exited":
            break
        time.sleep(2)
    logs = compose("logs", "--no-color", env=env, check_rc=False).stdout[-2000:]
    raise SmokeFailure(f"container did not become healthy (last status: {status})\n{logs}")


def run_container(env):
    compose("up", "--build", "--detach", env=env)
    try:
        wait_healthy(env)
    except SmokeFailure:
        compose("down", "--volumes", "--remove-orphans", env=env, check_rc=False)
        raise


def stop(env):
    compose("down", "--volumes", "--remove-orphans", env=env, check_rc=False)


def check_image_and_logs(env):
    r = compose("exec", "-T", SERVICE, "test", "-e", "/app/csflite/settings_test.py", env=env, check_rc=False)
    check(r.returncode == 1, "the test-only settings are not in the image")
    cid = compose("ps", "-q", SERVICE, env=env).stdout.strip()
    logs = subprocess.run(  # noqa: S603
        ["docker", "logs", cid], capture_output=True, text=True, timeout=60  # noqa: S607
    )
    check("Listening at" in logs.stdout, "Gunicorn logs to stdout")
    check(logs.stderr.strip() == "", "nothing is logged to stderr")
    check("control" not in logs.stdout.lower(), "Gunicorn's control socket is off")


def step_2():
    key = secrets.token_urlsafe(50)

    print("step 2: default port")
    env = {"CSFLITE_SECRET_KEY": key}
    run_container(env)
    try:
        print("  ok  the container is healthy on the default port")
        status, body = get(8000, "/")
        check(status == 200 and "CSFLite is running" in body, "/ shows the placeholder on localhost:8000")
        for host in ("localhost", "127.0.0.1"):
            status, body = get(8000, "/healthz", host=host)
            check(status == 200 and body.strip() == "ok", f"/healthz returns ok with Host {host}")
        status, _ = get(8000, "/healthz", host="evil.example")
        check(status == 400, "an unknown host gets 400")
        uid = compose("exec", "-T", SERVICE, "id", "-u", env=env).stdout.strip()
        check(uid not in ("", "0"), f"the app runs as a non-root user (uid {uid})")
        r = compose("exec", "-T", SERVICE, "sh", "-c", "command -v poetry", env=env, check_rc=False)
        check(r.returncode != 0, "Poetry is not in the image")
        check_image_and_logs(env)
    finally:
        stop(env)

    print("step 2: PORT=9000")
    env = {"CSFLITE_SECRET_KEY": key, "PORT": "9000"}
    run_container(env)
    try:
        status, body = get(9000, "/healthz")
        check(status == 200 and body.strip() == "ok", "with PORT=9000 the app answers on port 9000")
    finally:
        stop(env)

    print("step 2: no secret key")
    r = compose("run", "--rm", "--no-deps", SERVICE, env={}, check_rc=False, timeout=120)
    output = r.stdout + r.stderr
    check(r.returncode != 0, "without CSFLITE_SECRET_KEY the container exits")
    check("CSFLITE_SECRET_KEY is not set" in output, "the error names CSFLITE_SECRET_KEY")
    stop({})


STEPS = {"2": step_2}


def main(argv):
    if len(argv) != 2 or argv[1] not in STEPS:
        print(f"usage: smoke.py <step>, step one of {', '.join(STEPS)}", file=sys.stderr)
        return 2
    try:
        STEPS[argv[1]]()
    except SmokeFailure as e:
        print(f"FAIL {e}", file=sys.stderr)
        return 1
    print(f"PASS smoke step {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
