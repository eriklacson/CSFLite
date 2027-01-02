"""Container smoke check: builds the image and runs one step's demo against it (plan phase4-web-interface).

Usage: python tests/container/smoke.py <step>

Each step's demo runs in a fresh container from `docker-compose.yml`, under its own Compose project
name, and the container is removed afterwards. Only the standard library is used. A random secret key
and password are made for each run (decision 23), so no file holds a secret value.

The container's `/data` comes from a new temporary folder, not the repo's `./var`, so a run never touches
a developer's own data. A small override file swaps the mount. Everything else is the real compose file.

The commands in `docs/GETTING_STARTED.md` are the ones this script runs: `docker compose build`,
`docker compose run` (for `migrate`), `docker compose up`, `docker compose logs` and `docker compose down`.
Plan task T-86 checks that the guide uses no other Compose command.

This is a demo script that each step extends. It is not a locked test (CHK-0010 F-7).
"""

import csv
import html
import http.client
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import uuid
from http.cookies import SimpleCookie
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROJECT = "csflite-smoke"
SERVICE = "csflite"
HTTPS = {"X-Forwarded-Proto": "https"}
HSTS = "max-age=31536000"

# Set by main(): the temporary folder mounted at /data, and the override file that mounts it.
DATA_DIR = None
OVERRIDE = None


class SmokeFailure(Exception):
    pass


def check(condition, message):
    if not condition:
        raise SmokeFailure(message)
    print(f"  ok  {message}")


def compose(*args, env=None, check_rc=True, timeout=900):
    # An empty env file: a developer's own .env must not change the demo.
    files = ["-f", str(PROJECT_ROOT / "docker-compose.yml"), "-f", str(OVERRIDE)]
    cmd = ["docker", "compose", "--project-name", PROJECT, "--env-file", os.devnull, *files, *args]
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


def request(port, method, path, headers=None, body=None, host="localhost"):
    """One request over plain HTTP. Returns (status, headers as a list of pairs, body)."""
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request(method, path, body=body, headers={"Host": host, **(headers or {})})
        r = conn.getresponse()
        return r.status, r.getheaders(), r.read().decode("utf-8", "replace")
    finally:
        conn.close()


def header(headers, name):
    return next((v for k, v in headers if k.lower() == name.lower()), None)


def multipart(form, files):
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in form.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    for name, (filename, content) in files.items():
        head = f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
        parts.append(f"{head}Content-Type: application/octet-stream\r\n\r\n".encode() + content + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


class Browser:
    """Keeps cookies between requests, as a browser behind the operator's TLS proxy would."""

    def __init__(self, port):
        self.port = port
        self.cookies = SimpleCookie()
        self.last_cookies = SimpleCookie()

    def send(self, method, path, form=None, https=True, files=None):
        """`files` is {field name: (file name, bytes)}. With it, the form is sent as multipart."""
        headers = dict(HTTPS) if https else {}
        if self.cookies:
            headers["Cookie"] = "; ".join(f"{k}={m.value}" for k, m in self.cookies.items())
        body = None
        if form is not None:
            form = {"csrfmiddlewaretoken": self.cookies["csrftoken"].value, **form}
            if files is None:
                body = urllib.parse.urlencode(form)
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            else:
                body, headers["Content-Type"] = multipart(form, files)
            headers["Origin"] = "https://localhost" if https else "http://localhost"
        status, got, text = request(self.port, method, path, headers, body)
        self.last_cookies = SimpleCookie()
        for k, v in got:
            if k.lower() == "set-cookie":
                self.last_cookies.load(v)
        for name, morsel in self.last_cookies.items():
            if morsel.value:
                self.cookies[name] = morsel.value
            elif name in self.cookies:
                del self.cookies[name]
        return status, got, text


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


def container_logs(env):
    cid = compose("ps", "-q", "--all", SERVICE, env=env).stdout.strip()
    r = subprocess.run(["docker", "logs", cid], capture_output=True, text=True, timeout=60)  # noqa: S603, S607
    return r.stdout + r.stderr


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
        # Since step 5, / reads the database, and this run has no migrations. The Scope screen does not.
        status, body = get(8000, "/assessments/new")
        check(status == 200 and "Step 01 — Scope" in body, "the Scope screen opens on localhost:8000")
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


def refuses_to_start(env, name, what):
    r = compose("run", "--rm", "--no-deps", SERVICE, env=env, check_rc=False, timeout=120)
    output = r.stdout + r.stderr
    check(r.returncode != 0, f"{what}: the container exits")
    check(name in output and "ImproperlyConfigured" in output, f"{what}: the error names {name}")
    for value in env.values():
        if value.startswith("canary-"):
            check(value not in output, f"{what}: the error does not show the password")
    stop({})
    return output


def step_3():
    key = secrets.token_urlsafe(50)
    password = f"canary-{secrets.token_hex(16)}"
    db = DATA_DIR / "csflite.db"

    print("step 3: local mode, before migrations")
    env = {"CSFLITE_SECRET_KEY": key}
    run_container(env)
    try:
        status, _, body = request(8000, "GET", "/assessments/new")
        check(status == 200 and "Step 01 — Scope" in body, "local mode: pages open with no login")
        for path in ("/login", "/logout"):
            status, _, _ = request(8000, "GET", path)
            check(status == 404, f"local mode: {path} returns 404")
        status, headers, _ = request(8000, "GET", "/assessments/new", HTTPS)
        check(status == 200, "local mode: no HTTPS redirect")
        check(header(headers, "Strict-Transport-Security") is None, "local mode: no HSTS")
        check(not db.exists(), "starting the app does not create the database")
    finally:
        stop(env)

    print("step 3: migrations")
    r = compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    check(db.is_file(), "migrate creates csflite.db in the mounted data folder")
    check("Applying sessions" in r.stdout, "migrate creates the session table")
    stop({})

    print("step 3: startup guards")
    refuses_to_start({"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true"}, "CSFLITE_PASSWORD", "public, no password")
    refuses_to_start(
        {"CSFLITE_SECRET_KEY": key, "CSFLITE_ALLOWED_HOSTS": "csflite.example.com", "CSFLITE_PASSWORD": password},
        "CSFLITE_ALLOWED_HOSTS",
        "other hosts without public mode",
    )
    refuses_to_start(
        {"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true", "CSFLITE_PASSWORD": password, "CSFLITE_DEBUG": "true"},
        "CSFLITE_DEBUG",
        "debug in public mode",
    )

    print("step 3: public mode")
    env = {"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true", "CSFLITE_PASSWORD": password}
    run_container(env)
    browser = Browser(8000)
    try:
        print("  ok  the container is healthy in public mode")
        status, headers, _ = request(8000, "GET", "/")
        check(status == 301 and header(headers, "Location") == "https://localhost/", "plain HTTP redirects to HTTPS")
        status, headers, body = request(8000, "GET", "/healthz")
        check(status == 200 and body.strip() == "ok", "/healthz answers over plain HTTP with no login")
        check(header(headers, "Strict-Transport-Security") is None, "plain /healthz carries no HSTS")

        status, headers, _ = browser.send("GET", "/")
        check(status == 302 and header(headers, "Location") == "/login", "a page with no session goes to /login")
        check(header(headers, "Strict-Transport-Security") == HSTS, f"HTTPS responses carry HSTS {HSTS}")
        status, _, body = browser.send("GET", "/login")
        check(status == 200 and 'type="password"' in body, "/login shows the password form")
        check(browser.last_cookies["csrftoken"]["secure"], "the CSRF cookie is Secure")

        status, _, body = browser.send("POST", "/login", {"password": "wrong"})
        check(status == 200 and "Wrong password." in body, "a wrong password shows an error")
        status, headers, _ = browser.send("GET", "/")
        check(status == 302, "a wrong password does not sign in")

        status, headers, _ = browser.send("POST", "/login", {"password": password})
        check(status == 302 and header(headers, "Location") == "/", "the right password signs in")
        session = browser.last_cookies["sessionid"]
        check(session["secure"] and session["httponly"], "the session cookie is Secure and HttpOnly")
        check(session["samesite"] == "Lax", "the session cookie is SameSite=Lax")
        status, _, body = browser.send("GET", "/")
        check(status == 200 and "CSFLite is running" in body, "signed in, / opens")
    finally:
        logs = container_logs(env)
        stop(env)
    check("login failed" in logs, "a wrong password is logged as login failed")
    check(password not in logs, "the password never appears in the logs")

    print("step 3: restart")
    run_container(env)
    try:
        status, _, body = browser.send("GET", "/")
        check(status == 200 and "CSFLite is running" in body, "after a restart you are still signed in")
        status, headers, _ = browser.send("POST", "/logout", {})
        check(status == 302 and header(headers, "Location") == "/login", "logout returns you to /login")
        status, headers, _ = browser.send("GET", "/")
        check(status == 302 and header(headers, "Location") == "/login", "after logout, pages need the login again")
    finally:
        stop(env)


def lookup_rows():
    with open(PROJECT_ROOT / "data" / "csf_lookup.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def step_4():
    key = secrets.token_urlsafe(50)
    password = f"canary-{secrets.token_hex(16)}"
    rows = lookup_rows()
    functions = list(dict.fromkeys(r["csf_function"] for r in rows))

    print("step 4: a bad lookup file stops the app")
    shutil.copyfile(PROJECT_ROOT / "data" / "csf_lookup.csv", DATA_DIR / "other.csv")
    lines = (DATA_DIR / "other.csv").read_text(encoding="utf-8").splitlines(keepends=True)
    (DATA_DIR / "broken.csv").write_text("".join(lines[:-1]), encoding="utf-8")
    for path, what in (
        ("/data/missing.csv", "a missing lookup file"),
        ("/data/broken.csv", "a lookup file with 24 rows"),
    ):
        output = refuses_to_start({"CSFLITE_SECRET_KEY": key, "CSFLITE_CSF_LOOKUP": path}, "CSFLITE_CSF_LOOKUP", what)
        check(path in output, f"{what}: the error names {path}")

    print("step 4: the operator points the setting at another file")
    env = {"CSFLITE_SECRET_KEY": key, "CSFLITE_CSF_LOOKUP": "/data/other.csv"}
    run_container(env)
    try:
        status, body = get(8000, "/assessments/new")
        check(
            status == 200 and "25 questions · 6 screens" in body, "with CSFLITE_CSF_LOOKUP=/data/other.csv the app runs"
        )
    finally:
        stop(env)

    print("step 4: local mode, the mock screens")
    env = {"CSFLITE_SECRET_KEY": key}
    # Since step 5, IDs are looked up, so the demo needs the tables and one real assessment.
    compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    stop({})
    run_container(env)
    try:
        aid = create_assessment(Browser(8000), "Example Org")
        # Since step 6, the section screens save answers, so only the Results screen is still a mock.
        sections = [f"/assessments/{aid}/section/{n}" for n in range(1, 7)]
        mocked = [f"/assessments/{aid}/results"]
        screens = ["/assessments/new", *sections, *mocked]
        status, body = get(8000, "/")
        check(status == 200 and 'href="/assessments/new"' in body, "/ links to the Scope screen")
        status, body = get(8000, "/assessments/new")
        check(status == 200 and "Step 01 — Scope" in body, "/assessments/new shows Step 01 — Scope")
        check("25 questions · 6 screens" in body, "the Scope screen shows 25 questions · 6 screens")
        status, headers, css = request(8000, "GET", "/static/assessments/styles.css")
        check(status == 200 and "text/css" in (header(headers, "Content-Type") or ""), "the stylesheet is served")
        check("fonts.googleapis" not in css, "the stylesheet loads no Google Fonts")
        for n, fn in enumerate(functions, 1):
            status, body = get(8000, f"/assessments/{aid}/section/{n}")
            ids = [r["csf_subcategory_id"] for r in rows if r["csf_function"] == fn]
            check(
                status == 200 and fn in body and all(i in body for i in ids),
                f"section {n} shows {fn} and its {len(ids)} questions",
            )
        am01 = next(r for r in rows if r["csf_subcategory_id"] == "ID.AM-01")
        _, body = get(8000, f"/assessments/{aid}/section/2")
        check(html.escape(am01["question"]) in body, "ID.AM-01 shows the lookup's question")
        status, _ = get(8000, f"/assessments/{aid}/section/7")
        check(status == 404, "section 7 is a 404")
        status, body = get(8000, f"/assessments/{aid}/results")
        # Since step 7 the Results screen is real. Its export buttons and banner go in step 8.
        check(status == 200 and "This assessment is not finished." in body, "with no answers, Results is not finished")
        for path in screens:
            _, body = get(8000, path)
            check(not re.search(r"(?i)support\.js|_ds_bundle\.js|react", body), f"{path} loads no prototype script")
    finally:
        stop(env)

    print("step 4: public mode")
    env = {"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true", "CSFLITE_PASSWORD": password}
    run_container(env)
    browser = Browser(8000)
    try:
        for path in screens:
            status, headers, _ = browser.send("GET", path)
            check(status == 302 and header(headers, "Location") == "/login", f"public mode: {path} needs the login")
        status, _, _ = browser.send("GET", "/static/assessments/styles.css")
        check(status == 200, "public mode: the stylesheet loads without a login (INV-17)")
        browser.send("GET", "/login")
        status, _, body = browser.send("POST", "/login", {"password": password})
        check(status == 302, f"public mode: sign in (status {status})")
        for path in screens:
            status, _, body = browser.send("GET", path)
            check(status == 200, f"public mode, signed in: {path} opens")
    finally:
        stop(env)


def create_assessment(browser, name):
    """Submit the Scope screen in local mode. Returns the new assessment's ID from the redirect."""
    browser.send("GET", "/assessments/new", https=False)
    status, headers, _ = browser.send("POST", "/assessments/new", {"organization": name}, https=False)
    location = header(headers, "Location") or ""
    found = re.fullmatch(r"/assessments/([0-9a-f-]{36})/section/1", location)
    check(status == 302 and found is not None, f"the Scope screen creates an assessment (status {status})")
    return found.group(1)


def step_5():
    key = secrets.token_urlsafe(50)
    password = f"canary-{secrets.token_hex(16)}"
    canary = f"canary-{secrets.token_hex(8)}@test"
    rows = lookup_rows()
    functions = list(dict.fromkeys(r["csf_function"] for r in rows))
    env = {"CSFLITE_SECRET_KEY": key}

    print("step 5: migrations")
    r = compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    check("Applying assessments.0001_initial" in r.stdout, "migrate creates the assessment table")
    stop({})

    print("step 5: local mode, real assessments")
    run_container(env)
    browser = Browser(8000)
    try:
        status, body = get(8000, "/")
        check(status == 200 and "No assessments yet" in body, "/ lists assessments, and it starts empty")
        _, body = get(8000, "/assessments/new")
        check('name="organization"' in body and "Acme Health Systems" not in body, "the Scope screen asks for a name")
        browser.send("GET", "/assessments/new", https=False)
        status, _, body = browser.send("POST", "/assessments/new", {"organization": "  "}, https=False)
        check(status == 200 and "Enter the organization name." in body, "a blank name is rejected")
        aid = create_assessment(browser, canary)
        _, body = get(8000, "/")
        check(canary in body and f"/assessments/{aid}/section/1" in body, "/ lists the new assessment")
        for n, fn in enumerate(functions, 1):
            status, body = get(8000, f"/assessments/{aid}/section/{n}")
            ids = [r["csf_subcategory_id"] for r in rows if r["csf_function"] == fn]
            check(
                status == 200 and canary in body and all(i in body for i in ids),
                f"section {n} shows {fn} and its {len(ids)} lookup rows",
            )
        status, _ = get(8000, f"/assessments/{aid}/section/7")
        check(status == 404, "section 7 is a 404")
        status, _ = get(8000, f"/assessments/{aid}/results")
        check(status == 200, "the Results screen opens for the assessment")
        for path in (f"/assessments/{uuid.uuid4()}/section/1", f"/assessments/{uuid.uuid4()}/results"):
            status, _ = get(8000, path)
            check(status == 404, f"an unknown assessment ID gets a 404 ({path.split('/')[3]})")
    finally:
        logs = container_logs(env)
        stop(env)
    check(canary not in logs, "the organization name never appears in the logs")

    print("step 5: restart")
    run_container(env)
    try:
        status, body = get(8000, "/")
        check(status == 200 and canary in body, "after a restart the assessment is still listed")
        status, _ = get(8000, f"/assessments/{aid}/section/1")
        check(status == 200, "after a restart its section screens still open")
    finally:
        stop(env)

    print("step 5: public mode")
    env = {"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true", "CSFLITE_PASSWORD": password}
    run_container(env)
    browser = Browser(8000)
    try:
        for path in ("/", "/assessments/new", f"/assessments/{aid}/section/1", f"/assessments/{aid}/results"):
            status, headers, _ = browser.send("GET", path)
            check(status == 302 and header(headers, "Location") == "/login", f"public mode: {path} needs the login")
        browser.send("GET", "/login")
        browser.send("POST", "/login", {"password": password})
        status, _, body = browser.send("GET", "/")
        check(status == 200 and canary in body, "public mode, signed in: / lists the assessment")
    finally:
        stop(env)


def step_6():
    key = secrets.token_urlsafe(50)
    password = f"canary-{secrets.token_hex(16)}"
    canary = f"canary-{secrets.token_hex(8)}@test"
    rows = lookup_rows()
    functions = list(dict.fromkeys(r["csf_function"] for r in rows))
    first = [r["csf_subcategory_id"] for r in rows if r["csf_function"] == functions[0]]
    second = [r["csf_subcategory_id"] for r in rows if r["csf_function"] == functions[1]]
    total = len(rows)
    env = {"CSFLITE_SECRET_KEY": key}

    def checked(body, sid):
        for tag in re.findall(r"<input[^>]*>", body):
            if f'name="{sid}"' in tag and re.search(r"\bchecked\b", tag):
                return re.search(r'value="([^"]*)"', tag).group(1)
        return None

    print("step 6: migrations")
    r = compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    check("Applying assessments.0002_response" in r.stdout, "migrate creates the response table")
    stop({})

    print("step 6: local mode, saving answers")
    run_container(env)
    browser = Browser(8000)
    try:
        aid = create_assessment(browser, "Example Org")
        section1 = f"/assessments/{aid}/section/1"
        status, _, body = browser.send("GET", section1, https=False)
        check(status == 200 and re.search(r'<form[^>]*method="post"', body), "section 1 is a form that posts")
        check(f"0 of {total} answered" in body, f"section 1 shows 0 of {total} answered")

        blank = {sid: "Partial" for sid in first[1:]}
        blank[f"notes-{first[1]}"] = canary
        status, _, body = browser.send("POST", section1, blank, https=False)
        check(status == 200 and "Answer this question." in body, "Next with a blank answer is blocked with an error")
        check(all(checked(body, sid) == "Partial" for sid in first[1:]), "the other answers stay")
        check(checked(body, first[0]) is None, "the blank answer is not defaulted")
        check(canary in body, "the typed note stays")

        answers = {sid: ("Yes", "Partial", "No")[i % 3] for i, sid in enumerate(first)}
        answers[f"notes-{first[0]}"] = canary
        status, headers, _ = browser.send("POST", section1, answers, https=False)
        check(
            status == 302 and header(headers, "Location") == f"/assessments/{aid}/section/2",
            "a full section saves and opens section 2",
        )
        _, body = get(8000, "/")
        check(f"{len(first)} of {total} answered" in body, f"the list shows {len(first)} of {total} answered")
        check("In progress" in body, "the list shows the assessment in progress")
    finally:
        logs = container_logs(env)
        stop(env)
    check(canary not in logs, "the notes never appear in the logs")
    check(not re.search(r"\bPartial\b", logs), "the response values never appear in the logs")

    print("step 6: restart")
    run_container(env)
    try:
        _, body = get(8000, section1)
        check(all(checked(body, sid) == answers[sid] for sid in first), "after a restart the answers are still there")
        check(canary in body, "after a restart the notes are still there")
        _, body = get(8000, "/")
        check(f"{len(first)} of {total} answered" in body, "after a restart the list still shows the progress")
    finally:
        stop(env)

    print("step 6: public mode")
    env = {"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true", "CSFLITE_PASSWORD": password}
    run_container(env)
    browser = Browser(8000)
    try:
        section2 = f"/assessments/{aid}/section/2"
        browser.send("GET", "/login")
        status, headers, _ = browser.send("POST", section2, {sid: "Yes" for sid in second})
        check(status in (302, 403), f"public mode: a section POST with no session is refused (status {status})")
        browser.send("POST", "/login", {"password": password})
        _, _, body = browser.send("GET", section2)
        check(all(checked(body, sid) is None for sid in second), "public mode: the refused POST saved nothing")
        status, headers, _ = browser.send("POST", section2, {sid: "Yes" for sid in second})
        check(
            status == 302 and header(headers, "Location") == f"/assessments/{aid}/section/3",
            "public mode, signed in: section 2 saves",
        )
        _, _, body = browser.send("GET", "/")
        check(f"{len(first) + len(second)} of {total} answered" in body, "public mode: the list shows the progress")
    finally:
        stop(env)


def text_of(body):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body)).split())


def coverage_on(body):
    found = re.search(r'data-figure="coverage"[^>]*>([^<]*)<', body)
    return found.group(1) if found else None


def answer_all(browser, aid, rows, answers):
    """Submit every section in order. Returns the last redirect."""
    functions = list(dict.fromkeys(r["csf_function"] for r in rows))
    for n, fn in enumerate(functions, 1):
        data = {r["csf_subcategory_id"]: answers[r["csf_subcategory_id"]] for r in rows if r["csf_function"] == fn}
        status, headers, _ = browser.send("POST", f"/assessments/{aid}/section/{n}", data, https=False)
        check(status == 302, f"section {n} saves (status {status})")
    return header(headers, "Location")


def step_7():
    key = secrets.token_urlsafe(50)
    rows = lookup_rows()
    with open(PROJECT_ROOT / "tests" / "fixtures" / "golden" / "governance_checklist.csv", encoding="utf-8") as f:
        golden = {r["csf_subcategory_id"]: r["response"] for r in csv.DictReader(f)}
    weight = {r["csf_subcategory_id"]: float(r["weight"]) for r in rows}
    score = {sid: {"Yes": 1.0, "Partial": 0.5, "No": 0.0}[answer] for sid, answer in golden.items()}
    expected = f"{int(sum(score[s] * weight[s] for s in golden) / sum(weight.values()) * 100 + 0.5)}%"

    # The same 25 rows with one weight changed, standing in for an edit and a rebuild.
    target = next(sid for sid in golden if golden[sid] == "No")
    with open(DATA_DIR / "reweighted.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows({**r, "weight": "20" if r["csf_subcategory_id"] == target else r["weight"]} for r in rows)

    env = {"CSFLITE_SECRET_KEY": key}
    print("step 7: migrations")
    r = compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    check("Applying assessments.0004_result" in r.stdout, "migrate creates the result table")
    stop({})

    print("step 7: local mode, results")
    run_container(env)
    browser = Browser(8000)
    try:
        blank = create_assessment(browser, "Blank Org")
        last = len({r["csf_function"] for r in rows})
        data = {r["csf_subcategory_id"]: "Yes" for r in rows if r["csf_function"] == rows[-1]["csf_function"]}
        browser.send("POST", f"/assessments/{blank}/section/{last}", data, https=False)
        _, body = get(8000, f"/assessments/{blank}/results")
        check(
            "This assessment is not finished." in body and f"/assessments/{blank}/section/1" in body,
            "with blanks, Results is not finished and links to the first one",
        )

        old = create_assessment(browser, "Old Org")
        location = answer_all(browser, old, rows, golden)
        check(location == f"/assessments/{old}/results", "finishing opens Results")
        _, old_body = get(8000, f"/assessments/{old}/results")
        check(coverage_on(old_body) == expected, f"coverage is {expected}")
        text = text_of(old_body)
        check("High — control absent" in text and "Coverage by group" in text, "severity counts and groups show")
        check(old_body.count("data-group=") == last, f"there are {last} CSF groups")
        check(old_body.count("data-cell=") == len(rows), f"the heatmap has {len(rows)} cells")
        _, body = get(8000, "/")
        check("Completed" in body, "the list shows the assessment as completed")
    finally:
        stop(env)

    print("step 7: a changed weight")
    env = {"CSFLITE_SECRET_KEY": key, "CSFLITE_CSF_LOOKUP": "/data/reweighted.csv"}
    run_container(env)
    browser = Browser(8000)
    try:
        _, body = get(8000, f"/assessments/{old}/results")
        check(coverage_on(body) == expected, "after a restart with a new weight, the old result is unchanged")
        new = create_assessment(browser, "New Org")
        answer_all(browser, new, rows, golden)
        _, body = get(8000, f"/assessments/{new}/results")
        check(coverage_on(body) not in (None, expected), f"a new assessment uses the new weight ({coverage_on(body)})")
    finally:
        stop(env)


def step_8():
    key = secrets.token_urlsafe(50)
    password = f"canary-{secrets.token_hex(16)}"
    rows = lookup_rows()
    fixtures = PROJECT_ROOT / "tests" / "fixtures" / "golden"
    with open(fixtures / "governance_checklist.csv", encoding="utf-8") as f:
        golden = {r["csf_subcategory_id"]: r["response"] for r in csv.DictReader(f)}
    names = ["governance_assessment.csv", "governance_heatmap.csv"]
    env = {"CSFLITE_SECRET_KEY": key}

    def diff_exports(browser, aid, https):
        for name in names:
            status, headers, body = browser.send("GET", f"/assessments/{aid}/export/{name}", https=https)
            check(
                status == 200 and header(headers, "Content-Disposition") == f'attachment; filename="{name}"',
                f"{name} downloads under its own name",
            )
            check(body.encode("utf-8") == (fixtures / name).read_bytes(), f"{name} is the same as the fixture")

    print("step 8: migrations")
    compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    stop({})

    print("step 8: local mode, exports")
    run_container(env)
    browser = Browser(8000)
    try:
        aid = create_assessment(browser, "Golden Org")
        status, _, _ = browser.send("GET", f"/assessments/{aid}/export/{names[0]}", https=False)
        check(status == 404, "an unfinished assessment has nothing to export")
        answer_all(browser, aid, rows, golden)
        _, body = get(8000, f"/assessments/{aid}/results")
        for name in names:
            check(f'href="/assessments/{aid}/export/{name}"' in body, f"Results links to {name}")
        check("Prototype content" not in body, "the Prototype content banner is gone")
        diff_exports(browser, aid, https=False)
    finally:
        stop(env)

    print("step 8: public mode")
    env = {"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true", "CSFLITE_PASSWORD": password}
    run_container(env)
    browser = Browser(8000)
    try:
        for name in names:
            status, headers, _ = browser.send("GET", f"/assessments/{aid}/export/{name}")
            check(status == 302 and header(headers, "Location") == "/login", f"public mode: {name} needs the login")
        browser.send("GET", "/login")
        browser.send("POST", "/login", {"password": password})
        diff_exports(browser, aid, https=True)
    finally:
        stop(env)


def step_9():
    key = secrets.token_urlsafe(50)
    password = f"canary-{secrets.token_hex(16)}"
    canary = f"canary-{secrets.token_hex(8)}"
    rows = lookup_rows()
    fixtures = PROJECT_ROOT / "tests" / "fixtures" / "golden"
    with open(fixtures / "governance_checklist.csv", encoding="utf-8") as f:
        golden = {r["csf_subcategory_id"]: r["response"] for r in csv.DictReader(f)}
    sid = rows[0]["csf_subcategory_id"]
    pdf = b"%PDF-1.4 smoke evidence\n"
    env = {"CSFLITE_SECRET_KEY": key}

    def stored():
        return sorted(p for p in (DATA_DIR / "evidence").rglob("*") if p.is_file())

    def attach(browser, aid, name, content):
        status, _, body = browser.send(
            "POST",
            f"/assessments/{aid}/section/1",
            {"attach": sid},
            https=False,
            files={f"file-{sid}": (name, content)},
        )
        check(status == 200, f"attach answers with the section screen (status {status})")
        return body

    print("step 9: migrations")
    compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    stop({})

    print("step 9: local mode, attach, download, reject, remove")
    run_container(env)
    browser = Browser(8000)
    try:
        aid = create_assessment(browser, "Evidence Org")
        browser.send("GET", f"/assessments/{aid}/section/1", https=False)
        body = attach(browser, aid, f"{canary}.pdf", pdf)
        check(f"{canary}.pdf" in body, "the file appears on the section screen")
        link = re.search(rf'href="(/assessments/{aid}/evidence/[0-9a-f-]{{36}})"', body).group(1)
        files = stored()
        check(
            len(files) == 1
            and re.fullmatch(rf"{aid}/[0-9a-f]{{32}}\.pdf", str(files[0].relative_to(DATA_DIR / "evidence"))),
            "it is on disk as <assessment id>/<random name>.pdf",
        )
        status, headers, got = browser.send("GET", link, https=False)
        check(status == 200 and got.encode() == pdf, "it downloads with the same content")
        check(
            header(headers, "Content-Disposition") == f'attachment; filename="{canary}.pdf"',
            "it downloads as an attachment under its original name",
        )
        for name, content, why in (
            ("page.html", b"<script></script>", "This file type is not allowed."),
            ("big.pdf", b"x" * 26_214_401, "The file is larger than 25 MB."),
        ):
            check(why in attach(browser, aid, name, content), f"{name} is rejected")
        check(len(stored()) == 1, "rejected files are not stored")

        answer_all(browser, aid, rows, golden)
        for name in ("governance_assessment.csv", "governance_heatmap.csv"):
            _, _, text = browser.send("GET", f"/assessments/{aid}/export/{name}", https=False)
            check(text.encode() == (fixtures / name).read_bytes(), f"with evidence, {name} is the same as the fixture")
        check(canary not in container_logs(env), "the original filename is not in the logs")
    finally:
        stop(env)

    print("step 9: public mode, then remove")
    public = {"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true", "CSFLITE_PASSWORD": password}
    run_container(public)
    browser = Browser(8000)
    try:
        status, headers, _ = browser.send("GET", link)
        check(status == 302 and header(headers, "Location") == "/login", "public mode: a download needs the login")
    finally:
        stop(public)

    run_container(env)
    browser = Browser(8000)
    try:
        browser.send("GET", f"/assessments/{aid}/section/1", https=False)
        status, _, body = browser.send("POST", f"{link}/delete", {}, https=False)
        check(status == 200 and link not in body, "Remove takes the file off the list")
        check(stored() == [], "Remove deletes the file from disk")
    finally:
        stop(env)


def step_10():
    key = secrets.token_urlsafe(50)
    canary = f"canary-{secrets.token_hex(8)}"
    fixtures = PROJECT_ROOT / "tests" / "fixtures" / "golden"
    golden = (fixtures / "governance_checklist.csv").read_bytes()
    head, *lines = golden.splitlines(keepends=True)
    sid = lines[0].split(b",")[1].decode()
    env = {"CSFLITE_SECRET_KEY": key}

    def upload(browser, content):
        return browser.send(
            "POST",
            "/assessments/import",
            {"organization": f"{canary}-org"},
            https=False,
            files={"file": ("checklist.csv", content)},
        )

    print("step 10: migrations")
    compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    stop({})

    print("step 10: import the golden checklist, then four bad files")
    run_container(env)
    browser = Browser(8000)
    try:
        status, _, _ = browser.send("GET", "/assessments/import", https=False)
        check(status == 200, f"the import page opens (status {status})")
        status, headers, _ = upload(browser, golden)
        location = header(headers, "Location") or ""
        found = re.fullmatch(r"/assessments/([0-9a-f-]{36})/results", location)
        check(status == 302 and found is not None, f"the import lands on the Results screen (status {status})")
        for name in ("governance_assessment.csv", "governance_heatmap.csv"):
            _, _, text = browser.send("GET", f"/assessments/{found[1]}/export/{name}", https=False)
            check(text.encode() == (fixtures / name).read_bytes(), f"{name} is the same as the fixture")

        before = browser.send("GET", "/", https=False)[2]
        unknown = b"".join([head, lines[0].replace(sid.encode(), b"ZZ.ZZ-99"), *lines[1:]])
        lowercase = b"".join([head, lines[0].replace(b",Partial", b",yes"), *lines[1:]])
        for content, what, texts in (
            (b"".join([head, *lines[1:]]), "a missing row", (f"Missing subcategories: {sid}.",)),
            (golden.rstrip() + b"\n" + lines[0], "a repeated row", (f"Repeated subcategories: {sid}.",)),
            (lowercase, "yes in lowercase", (f"Response must be exactly Yes, Partial or No: {sid}.",)),
            (unknown, "an unknown ID", ("Subcategory not found in CSF lookup: ZZ.ZZ-99",)),
        ):
            status, _, body = upload(browser, content)
            check(status == 200 and all(t in body for t in texts), f"{what} is rejected by name")
        check(browser.send("GET", "/", https=False)[2] == before, "the assessment list did not change")
        check(canary not in container_logs(env), "the organization name is not in the logs")
    finally:
        stop(env)


def step_e2e():
    """Every section, evidence, results and exports in one fresh container, then public mode (T-80)."""
    key = secrets.token_urlsafe(50)
    password = f"canary-{secrets.token_hex(16)}"
    canary = f"canary-{secrets.token_hex(8)}"
    rows = lookup_rows()
    functions = list(dict.fromkeys(r["csf_function"] for r in rows))
    fixtures = PROJECT_ROOT / "tests" / "fixtures" / "golden"
    with open(fixtures / "governance_checklist.csv", encoding="utf-8") as f:
        golden = {r["csf_subcategory_id"]: r["response"] for r in csv.DictReader(f)}
    sid = rows[0]["csf_subcategory_id"]
    pdf = b"%PDF-1.4 smoke evidence\n"
    env = {"CSFLITE_SECRET_KEY": key}
    db = DATA_DIR / "csflite.db"

    def diff_exports(browser, aid, https):
        for name in ("governance_assessment.csv", "governance_heatmap.csv"):
            _, _, text = browser.send("GET", f"/assessments/{aid}/export/{name}", https=https)
            check(text.encode() == (fixtures / name).read_bytes(), f"{name} is the same as the fixture")

    print("e2e: migrations")
    compose("run", "--rm", "--no-deps", SERVICE, "python", "manage.py", "migrate", env=env, timeout=300)
    stop({})

    print("e2e: local mode, a whole assessment")
    run_container(env)
    browser = Browser(8000)
    try:
        check_image_and_logs(env)
        uid = compose("exec", "-T", SERVICE, "id", "-u", env=env).stdout.strip()
        check(uid not in ("", "0"), f"the app runs as a non-root user (uid {uid})")
        aid = create_assessment(browser, f"{canary}-org")
        for n, fn in enumerate(functions, 1):
            status, _, _ = browser.send("GET", f"/assessments/{aid}/section/{n}", https=False)
            check(status == 200, f"the {fn} section opens")
        status, _, body = browser.send(
            "POST",
            f"/assessments/{aid}/section/1",
            {"attach": sid},
            https=False,
            files={f"file-{sid}": (f"{canary}.pdf", pdf)},
        )
        found = re.search(rf'href="(/assessments/{aid}/evidence/[0-9a-f-]{{36}})"', body)
        check(status == 200 and found is not None, "the evidence file is attached")
        link = found[1]
        location = answer_all(browser, aid, rows, golden)
        check(location == f"/assessments/{aid}/results", "the last section lands on the Results screen")
        status, _, body = browser.send("GET", location, https=False)
        check(status == 200 and coverage_on(body) is not None, "Results shows the coverage figure")
        _, _, got = browser.send("GET", link, https=False)
        check(got.encode() == pdf, "the evidence file downloads with the same content")
        diff_exports(browser, aid, https=False)

        print("e2e: a forced error")
        aside = db.with_suffix(".aside")
        db.rename(aside)  # SQLite then opens a new, empty database, so the next query fails.
        try:
            status, _, body = browser.send("GET", "/", https=False)
            check(status == 500 and "Something went wrong." in body, "a forced error shows the plain page")
            check("Traceback" not in body and "no such table" not in body, "the page has no stack trace or detail")
            status, body = get(8000, "/healthz")
            check(status == 200 and body.strip() == "ok", "/healthz still answers ok")
        finally:
            db.unlink(missing_ok=True)
            aside.rename(db)
        logs = container_logs(env)
        check("no such table" in logs, "the error is in the container log")
        check(canary not in logs, "the organization name and filename are not in the logs")
    finally:
        stop(env)

    print("e2e: public mode, login and logout")
    public = {"CSFLITE_SECRET_KEY": key, "CSFLITE_PUBLIC": "true", "CSFLITE_PASSWORD": password}
    run_container(public)
    browser = Browser(8000)
    try:
        results = f"/assessments/{aid}/results"
        status, headers, _ = browser.send("GET", results)
        check(status == 302 and header(headers, "Location") == "/login", "Results needs the login")
        browser.send("GET", "/login")
        status, _, _ = browser.send("POST", "/login", {"password": password})
        check(status == 302, "the password signs in")
        status, _, body = browser.send("GET", results)
        check(status == 200 and coverage_on(body) is not None, "signed in, Results opens")
        diff_exports(browser, aid, https=True)
        status, headers, _ = browser.send("POST", "/logout", {})
        check(status == 302 and header(headers, "Location") == "/login", "logout returns to /login")
        status, headers, _ = browser.send("GET", results)
        check(status == 302 and header(headers, "Location") == "/login", "after logout, Results needs the login")
        check(password not in container_logs(public), "the password is not in the logs")
    finally:
        stop(public)


STEPS = {
    "2": step_2,
    "3": step_3,
    "4": step_4,
    "5": step_5,
    "6": step_6,
    "7": step_7,
    "8": step_8,
    "9": step_9,
    "10": step_10,
    "e2e": step_e2e,
}


def prepare_data_dir(root):
    """A fresh /data for this run. The container's user (uid 10001) must be able to write it."""
    global DATA_DIR, OVERRIDE
    DATA_DIR = Path(root) / "var"
    DATA_DIR.mkdir()
    # A throwaway folder that only this run uses. The container runs as another user, so it needs write
    # access. Without the sticky bit, this script can still delete the files the container writes there.
    DATA_DIR.chmod(0o777)  # noqa: S103
    OVERRIDE = Path(root) / "compose.smoke.yml"
    OVERRIDE.write_text(
        "services:\n  csflite:\n    volumes:\n      - " + json.dumps(f"{DATA_DIR}:/data") + "\n", encoding="utf-8"
    )


def empty_data_dir():
    """Delete what the container wrote. It writes /data as uid 10001, so this user cannot delete its
    subfolders, such as evidence/. A container running as root can."""
    find = ("find", "/data", "-mindepth", "1", "-delete")
    compose("run", "--rm", "--no-deps", "--user", "0", SERVICE, *find, env={}, check_rc=False, timeout=120)
    stop({})


def main(argv):
    if len(argv) != 2 or argv[1] not in STEPS:
        print(f"usage: smoke.py <step>, step one of {', '.join(STEPS)}", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="csflite-smoke-") as root:
        prepare_data_dir(root)
        try:
            STEPS[argv[1]]()
        except SmokeFailure as e:
            print(f"FAIL {e}", file=sys.stderr)
            return 1
        finally:
            empty_data_dir()
    print(f"PASS smoke step {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
