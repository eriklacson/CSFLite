#!/usr/bin/env bash
# Check script for plan phase4-web-interface.
# Usage: check.sh T-1 ... T-90, or check.sh gate-baseline | gate-docs (used by the gate).
# Exit 0 only if the named check passes.
set -u
TASK="${1:-}"
cd "$(git rev-parse --show-toplevel)" || exit 2

python3 -I - "$TASK" <<'PY'
import ast, csv, glob, html, json, os, re, subprocess, sys, tomllib, uuid
from pathlib import Path

task = sys.argv[1]
PLAN = "phase4-web-interface"
PROTO_CSS = "docs/specs/phase-4/ux/_ds/industry-1a6a2978-c340-43c3-a61b-e37dc5114868/styles.css"
APP_CSS = "csflite/assessments/static/assessments/styles.css"
MOCK = "csflite/assessments/mock.py"
PIECES = ["MOCK_SCOPE", "MOCK_FORMS", "MOCK_RESULTS", "MOCK_EXPORTS"]
FUNCTIONS = ["Govern", "Identify", "Protect", "Detect", "Respond", "Recover"]
BANNER = "Prototype content"
SETTINGS = "csflite.settings_test"
DOCS = {  # file -> tasks allowed to change it ("Files this plan changes outside code")
    "docs/specs/standards.md": {"T-1", "T-2", "T-4", "T-10", "T-20", "T-29", "T-39", "T-48", "T-62", "T-76", "T-79", "T-89"},
    "docs/specs/standards-gaps.md": {"T-1", "T-2", "T-10", "T-29", "T-39", "T-48", "T-62", "T-76", "T-18", "T-85"},
    "docs/specs/phase-4/web-interface-scope.md": {"T-1"},
    "docs/specs/phase-4/phase-4-web-interface.md": {"T-1"},
    "docs/specs/architecture.md": {"T-5", "T-10", "T-15", "T-18", "T-20", "T-62"},
    "docs/specs/schema.md": {"T-39"},
    "docs/specs/adr/ADR-0009-tenant-ready-data-model.md": {"T-39"},
    "docs/specs/adr/ADR-0013-phase4-build-decisions.md": {"T-1"},
    "docs/specs/adr/README.md": {"T-1"},
    "docs/specs/adr/ADR-0014-phase4-plan-amendment-1.md": {"T-1"},  # amendment 1
    "docs/specs/adr/ADR-0015-phase4-plan-amendment-2.md": {"T-1"},  # amendment 2
    "docs/specs/adr/ADR-0016-phase4-plan-amendment-3.md": {"T-1"},  # amendment 3
    "docs/specs/adr/ADR-0017-phase4-plan-amendment-4.md": {"T-1"},  # amendment 4
    "docs/development_roadmap.md": {"T-18"},
    "docs/specs/csflite-spec-brief.md": {"T-85"},
    "docs/GETTING_STARTED.md": {"T-86"},
    "docs/CONTRIBUTING.md": {"T-87"},
    "README.md": {"T-87"},
    "AGENTS.md": {"T-79", "T-88"},
}


# --- helpers ---------------------------------------------------------------------------------


def fail(msg):
    print(f"FAIL {task}: {msg}")
    sys.exit(1)


def ok():
    print(f"PASS {task}")
    sys.exit(0)


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        fail(f"{path} not found")


def run(*cmd, env=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run(list(cmd), capture_output=True, text=True, env=e)  # noqa: S603


def poetry(*cmd, env=None):
    return run("poetry", "run", *cmd, env=env)


def need(text, pat, what):
    if not re.search(pat, text, re.M):
        fail(what)


def refuse(text, pat, what):
    if re.search(pat, text, re.M):
        fail(what)


def row(path, rid):
    """The table row whose first cell is rid."""
    for line in read(path).splitlines():
        if re.match(rf"^\|\s*{re.escape(rid)}\s*\|", line):
            return line
    fail(f"{path} has no row {rid}")


def section(text, start_pat):
    lines = text.splitlines()
    start = next((i for i, l in enumerate(lines) if re.match(start_pat, l)), None)
    if start is None:
        return ""
    level = len(lines[start]) - len(lines[start].lstrip("#"))
    end = next((i for i in range(start + 1, len(lines))
                if lines[i].startswith("#") and len(lines[i]) - len(lines[i].lstrip("#")) <= level), len(lines))
    return "\n".join(lines[start:end])


def base():
    """The approval commit: the oldest commit that added this plan's approval hash (CHK-0010 F-14).
    It stays fixed while each step merges. Before approval, fall back to the merge base with origin/master."""
    r = run("git", "log", "--diff-filter=A", "--format=%H", "--", f"harness/plans/{PLAN}/{PLAN}.approved.sha")
    commits = r.stdout.split()
    if commits:
        return commits[-1]
    r = run("git", "merge-base", "HEAD", "origin/master")
    if r.returncode != 0:
        fail("cannot find the approval commit or a merge base with origin/master")
    return r.stdout.strip()


def changed_docs():
    """Changed docs and root docs since the merge base, staged, unstaged and committed. New CHK records excluded."""
    b = base()
    names = set()
    for args in (("diff", "--name-only", b), ("diff", "--name-only", "--cached"), ("diff", "--name-only")):
        names |= set(run("git", *args, "--", "docs", "README.md", "AGENTS.md").stdout.split())
    names |= set(run("git", "ls-files", "--others", "--exclude-standard", "--", "docs").stdout.split())
    return {n for n in names if not re.match(r"docs/specs/checks/CHK-\d{4}-.+\.md$", n)}


def docs_only(tasks):
    allowed = {f for f, ts in DOCS.items() if ts & tasks}
    extra = sorted(changed_docs() - allowed)
    if extra:
        fail("docs changed outside the plan's list: " + ", ".join(extra))


def tests_fail(*files):
    """Each file exists, and pytest collects it and reports failures (exit 1)."""
    for f in files:
        if not Path(f).is_file():
            fail(f"{f} not found")
        r = poetry("pytest", "-p", "no:cacheprovider", f)
        if r.returncode != 1:
            fail(f"{f}: pytest exit {r.returncode}, expected 1 (tests collected and failing)\n{r.stdout[-1500:]}")


def tests_pass(*files):
    for f in files:
        if not Path(f).exists():
            fail(f"{f} not found")
    r = poetry("pytest", "-p", "no:cacheprovider", *files)
    if r.returncode != 0:
        fail(f"pytest exit {r.returncode}\n{r.stdout[-2000:]}")


def pyproject():
    return tomllib.loads(read("pyproject.toml"))


def exact_pin(name, version=None):
    p = pyproject()["tool"]["poetry"]
    groups = [p.get("dependencies", {})] + [g.get("dependencies", {}) for g in p.get("group", {}).values()]
    for g in groups:
        for k, v in g.items():
            if k.lower() == name.lower():
                v = v["version"] if isinstance(v, dict) else v
                if not re.fullmatch(r"=?=?\d+(\.\d+)+", v):
                    fail(f"{name} is pinned as '{v}', not an exact version")
                if version and v.lstrip("=") != version:
                    fail(f"{name} is {v}, expected {version}")
                return
    fail(f"{name} not in pyproject.toml")


def lock_ok():
    r = run("poetry", "check", "--lock")
    if r.returncode != 0:
        fail("poetry check --lock failed\n" + r.stdout + r.stderr)


def migrations_clean():
    r = poetry("python", "manage.py", "makemigrations", "--check", "--dry-run", f"--settings={SETTINGS}")
    if r.returncode != 0:
        fail("missing migrations\n" + r.stdout[-1000:])


def smoke(step):
    r = poetry("python", "tests/container/smoke.py", str(step))
    print(r.stdout[-3000:])
    if r.returncode != 0:
        fail(f"smoke.py {step} exit {r.returncode}\n{r.stderr[-1500:]}")


def env_listed(*names):
    tests_pass("tests/web/test_env_example.py")
    t = read(".env.example")
    for n in names:
        need(t, rf"^{n}=", f".env.example does not list {n}")


def mock_names():
    if not Path(MOCK).is_file():
        return {}
    tree = ast.parse(read(MOCK))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out[t.id] = node.value
    return out


def mock_left(*gone):
    """The named pieces are gone from mock.py; every later piece is still there."""
    names = mock_names()
    for g in gone:
        if g in names:
            fail(f"{g} is still in {MOCK}")
    later = PIECES[max(PIECES.index(g) for g in gone) + 1:]
    for p in later:
        if p not in names:
            fail(f"{p} was removed early; it belongs to a later step")


def code_names(name):
    """No module under csflite/ imports or names the given mock piece."""
    r = run("git", "grep", "--untracked", "-n", "-I", name, "--", "csflite")
    hits = [l for l in r.stdout.splitlines() if not l.startswith(MOCK + ":")]
    if hits:
        fail(f"{name} is still used:\n  " + "\n  ".join(hits[:10]))


def lookup_rows():
    with open("data/csf_lookup.csv", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def django_get(*paths, env=None):
    """GET each path with Django's test client under the test settings. Returns {path: (status, body)}."""
    code = (
        "import django, json, sys\n"
        "django.setup()\n"
        "from django.test import Client\n"
        "from django.test.utils import setup_test_environment\n"
        "setup_test_environment()\n"
        "c = Client()\n"
        "out = {}\n"
        "for p in sys.argv[1:]:\n"
        "    r = c.get(p)\n"
        "    out[p] = [r.status_code, r.content.decode('utf-8', 'replace') if not r.streaming else '']\n"
        "print(json.dumps(out))\n"
    )
    r = poetry("python", "-c", code, *paths, env=dict({"DJANGO_SETTINGS_MODULE": SETTINGS}, **(env or {})))
    if r.returncode != 0:
        fail("test client failed\n" + r.stderr[-1500:])
    return {k: tuple(v) for k, v in json.loads(r.stdout.strip().splitlines()[-1]).items()}


def page(path, status=200):
    s, body = django_get(path)[path]
    if s != status:
        fail(f"GET {path} returned {s}, expected {status}")
    return body


def no_prototype_script(body, path):
    refuse(body, r"(?i)support\.js|_ds_bundle\.js|react", f"{path} loads the prototype's JavaScript runtime (CO-16)")


def baseline():
    m = re.search(r"\b([0-9a-f]{7,40})\b", row("docs/specs/standards.md", "CO-4"))
    return m.group(1) if m else None


def helpers_unchanged(commit):
    if run("git", "cat-file", "-e", f"{commit}^{{commit}}").returncode != 0:
        fail(f"{commit} is not a commit")
    if run("git", "diff", "--quiet", commit, "--", "tools/assess_helpers.py").returncode != 0:
        fail(f"tools/assess_helpers.py differs from {commit}")


def files_gone(*paths):
    for p in paths:
        if Path(p).exists():
            fail(f"{p} still exists")


def no_key_value(*paths):
    """No file assigns a string literal as the secret key (decision 23)."""
    pat = r"""(?i)(SECRET_KEY|CSFLITE_SECRET_KEY)["']?\s*[:=,]\s*["'][^"'\s]{4,}["']"""
    for p in paths:
        if re.search(pat, read(p)):
            fail(f"{p} holds a secret key value")


def docs_upto(n):
    """Only files listed for tasks up to T-n have changed."""
    docs_only({f"T-{i}" for i in range(1, n + 1)})


def record(n, gaps=(), ois=(), frows=()):
    """A "Record decisions" task: each gap and architecture item is RESOLVED, each F-row is specified."""
    for g in gaps:
        need(row("docs/specs/standards-gaps.md", g), r"RESOLVED", f"{g} not marked RESOLVED in standards-gaps.md")
    for o in ois:
        need(row("docs/specs/architecture.md", o), r"RESOLVED", f"{o} not marked RESOLVED in architecture.md")
    for f in frows:
        refuse(row("docs/specs/standards.md", f), r"UNSPECIFIED", f"{f} is still UNSPECIFIED in standards.md")
    docs_upto(n)


def mentions(path, pat, what):
    need(read(path), pat, f"{path} has no {what}")


def workflows():
    return "\n".join(read(p) for p in glob.glob(".github/workflows/*.y*ml"))


# --- gate checks -------------------------------------------------------------------------------

if task == "gate-baseline":
    helpers_unchanged(baseline() or base())
    ok()

if task == "gate-docs":
    docs_only(set().union(*DOCS.values()))
    ok()


# --- step 1: housekeeping ------------------------------------------------------------------------

if task == "T-1":
    s = "docs/specs/standards.md"
    co2 = row(s, "CO-2")
    need(co2, r"csflite/", "CO-2 does not name csflite/")
    need(co2, r"manage\.py", "CO-2 does not name manage.py")
    refuse(co2, r"UNSPECIFIED", "CO-2 is still UNSPECIFIED")
    need(row(s, "CO-10"), r"tests/web/", "CO-10 does not name tests/web/")
    need(row(s, "CO-3"), r"report_helpers\.py", "CO-3 has no note on tools/report_helpers.py")
    g8 = row("docs/specs/standards-gaps.md", "G-8")
    need(g8, r"(?i)partly resolved", "G-8 not marked partly resolved")
    need(g8, r"(?i)naming", "G-8 does not keep the naming rules open")
    sc = "docs/specs/phase-4/web-interface-scope.md"
    need(row(sc, "SC-1"), r"tests/web/", "SC-1 does not point at tests/web/")
    need(row(sc, "SC-2"), r"tests/web/", "SC-2 does not point at tests/web/")
    if run("bash", "harness/loop/scope-check.sh", sc).returncode != 0:
        fail("the scope no longer passes scope-check.sh")
    d = read("docs/specs/phase-4/phase-4-web-interface.md")
    need(section(d, r"## 13\."), r"^\| `/logout` \|", "design §13 has no /logout row")
    s14 = section(d, r"## 14\.")
    need(s14, r"(?i)notes", "design §14 has no rule for the notes column")
    need(s14, r"csf_lookup\.csv", "design §14 does not say names come from csf_lookup.csv")
    s15 = section(d, r"## 15\.")
    need(s15, r"`input/`", "design §15 does not name input/")
    need(s15, r"`output/`", "design §15 does not name output/")
    need(row(s, "INV-9"), r"tests/web/test_web_golden_pipeline\.py", "INV-9 does not name the web parity test")
    a = read("docs/specs/adr/ADR-0013-phase4-build-decisions.md")
    need(a, r"^# ADR-0013:", "ADR-0013 has no title line")
    need(section(a, r"## Status"), r"^Accepted\s*$", "ADR-0013 status is not Accepted")
    for h in ("## Date", "## Context", "## Decision", "## Consequences"):
        need(a, "^" + re.escape(h), f"ADR-0013 missing {h}")
    for pat, what in ((r"csflite/", "the layout"), (r"tests/web/", "the web test paths"), (r"SC-1", "the SC-1 change"),
                      (r"SC-2", "the SC-2 change"), (r"/logout", "/logout"), (r"pytest-django", "pytest-django"),
                      (r"report_helpers", "report_helpers.py"), (r"(?i)unformatted", "raw, unformatted values")):
        need(section(a, r"## Decision"), pat, f"ADR-0013's decision does not cover {what}")
    need(read("docs/specs/adr/README.md"), r"\[0013\]\(ADR-0013-", "ADR index does not list ADR-0013")
    docs_only({"T-1"})
    ok()

if task == "T-2":
    c = baseline()
    if not c:
        fail("CO-4 names no baseline commit")
    g9 = row("docs/specs/standards-gaps.md", "G-9")
    need(g9, re.escape(c), "G-9 does not name the same commit as CO-4")
    need(g9, r"RESOLVED", "G-9 not marked RESOLVED")
    helpers_unchanged(c)
    docs_only({"T-1", "T-2"})
    ok()

if task == "T-3":
    t = read("tests/test_csf_lookup_data.py")
    need(t, r"cswp29", "no test reads the CSWP 29 fixture")
    tests_fail("tests/test_csf_lookup_data.py")
    ok()

if task == "T-4":
    f = "tests/fixtures/cswp29/subcategory_ids.csv"
    head = "\n".join(read(f).splitlines()[:5])
    need(head, r"CSWP 29", "the fixture does not name NIST CSWP 29 as its source")
    need(head, r"\d{4}-\d{2}-\d{2}", "the fixture has no retrieval date")
    tests_pass("tests/test_csf_lookup_data.py")
    need(row("docs/specs/standards.md", "INV-27"), re.escape(f), "INV-27 does not name the fixture")
    ok()

if task == "T-5":
    exact_pin("django", "5.2.20")
    exact_pin("pytest-django")
    lock_ok()
    need(read("docs/specs/architecture.md"), r"pytest-django", "architecture.md §3 does not list pytest-django")
    ok()

if task == "T-6":
    tests_fail("tests/web/test_startup.py")
    ok()

if task == "T-7":
    for p in ("manage.py", "csflite/settings.py", "csflite/urls.py", "csflite/wsgi.py",
              "csflite/settings_test.py", "csflite/assessments/apps.py"):
        if not Path(p).is_file():
            fail(f"{p} not found")
    if not any(p.get("include") == "csflite" for p in pyproject()["tool"]["poetry"].get("packages", [])):
        fail("csflite is not in packages")
    r = poetry("python", "manage.py", "check", f"--settings={SETTINGS}")
    if r.returncode != 0:
        fail("manage.py check failed\n" + r.stderr[-1000:])
    tests_pass("tests/web/test_startup.py")
    no_key_value("csflite/settings.py", "csflite/settings_test.py")
    need(read("csflite/settings_test.py"), r"secrets\.token_", "test settings do not generate a random key")
    ok()

if task == "T-8":
    tests_fail("tests/web/test_env_example.py")
    ok()

if task == "T-9":
    env_listed("CSFLITE_SECRET_KEY", "CSFLITE_DEBUG")
    ok()


# --- step 2: empty scaffold ----------------------------------------------------------------------

if task == "T-10":
    record(10, gaps=("G-10",), ois=("OI-13",))
    need(row("docs/specs/standards.md", "INV-17"), r"/healthz", "INV-17 does not exempt /healthz")
    ok()

if task == "T-11":
    tests_fail("tests/web/test_config.py", "tests/web/test_health.py", "tests/web/test_compose.py")
    mentions("tests/web/test_config.py", r"canary", "canary log test for the secret key")
    ok()

if task == "T-12":
    tests_pass("tests/web/test_config.py")
    ok()

if task == "T-13":
    tests_pass("tests/web/test_health.py")
    need(page("/"), r"(?i)CSFLite is running", "/ does not show the placeholder")
    ok()

if task == "T-14":
    exact_pin("gunicorn", "26.2.0")
    lock_ok()
    ok()

if task == "T-15":
    d = read("Dockerfile")
    need(d, r"^FROM python:3\.12\.15-slim", "Dockerfile does not start FROM python:3.12.15-slim")
    if len(re.findall(r"^FROM ", d, re.M)) < 2:
        fail("Dockerfile is not multi-stage")
    need(d, r"(?i)poetry==\d+\.\d+\.\d+|POETRY_VERSION=\"?\d+\.\d+\.\d+", "Dockerfile does not pin Poetry")
    need(d, r"^USER (?!root\b|0\b)\S+", "Dockerfile does not switch to a non-root user")
    need(d, r"^HEALTHCHECK .*healthcheck", "Dockerfile HEALTHCHECK does not run csflite/healthcheck.py")
    hc = read("csflite/healthcheck.py")
    need(hc, r"/healthz", "healthcheck.py does not call /healthz")
    need(hc, r"CSFLITE_ALLOWED_HOSTS", "healthcheck.py does not take its host from CSFLITE_ALLOWED_HOSTS (G-10)")
    crow = next((l for l in section(read("docs/specs/architecture.md"), r"## 3\.").splitlines()
                 if l.startswith("| Container |")), "")
    need(crow, r"CONFIRMED", "architecture.md §3 container row is not CONFIRMED")
    di = read(".dockerignore")
    for p in ("var", ".env", ".venv", ".git"):
        need(di, rf"^/?{re.escape(p)}/?$", f".dockerignore does not exclude {p}")
    r = run("docker", "build", "-q", "-t", "csflite:check", ".")
    if r.returncode != 0:
        fail("docker build failed\n" + r.stderr[-1500:])
    ok()

if task == "T-16":
    tests_pass("tests/web/test_compose.py")
    ok()

if task == "T-17":
    smoke(2)
    no_key_value("tests/container/smoke.py")
    need(read("tests/container/smoke.py"), r"secrets\.token_", "smoke.py does not generate a random key")
    w = workflows()
    need(w, r"docker (compose )?build|docker/build-push-action", "no CI job builds the image")
    need(w, r"tests/container/smoke\.py", "no CI job runs the smoke script")
    ok()

if task == "T-18":
    w = workflows()
    need(w, r"(?i)poetry(==|@| )v?\d+\.\d+\.\d+|POETRY_VERSION:?\s*[\"']?\d+\.\d+\.\d+", "CI does not pin Poetry to an exact version")
    arch = section(read("docs/specs/architecture.md"), r"## 3\.")
    for tool in ("osv-scanner", "gitleaks"):
        lines = [l for l in w.splitlines() if tool in l.lower()]
        if not lines:
            fail(f"CI has no {tool} job")
        if any("latest" in l.lower() for l in lines):
            fail(f"CI uses {tool} at latest (CO-12)")
        vers = {v for l in lines for v in re.findall(r"v?(\d+\.\d+\.\d+)", l)}
        if not vers:
            fail(f"CI does not pin {tool} to an exact version")
        tool_row = next((l for l in arch.splitlines() if tool in l and l.startswith("|")), "")
        if not tool_row:
            fail(f"architecture.md §3 does not list {tool}")
        missing = sorted(v for v in vers if v not in tool_row)
        if missing:
            fail(f"architecture.md §3 does not record {tool} version(s) " + ", ".join(missing))
    refuse(arch, r"Poetry is not pinned", "architecture.md §3 CI row still says Poetry is not pinned")
    need(row("docs/specs/standards-gaps.md", "G-15"), r"RESOLVED", "G-15 not marked RESOLVED")
    need(row("docs/development_roadmap.md", "TD-3"), r"(?i)closed|resolved", "TD-3 not closed in the roadmap")
    ok()

if task == "T-19":
    env_listed("PORT")
    ok()


# --- step 3: database and authentication ---------------------------------------------------------

if task == "T-20":
    record(20, ois=("OI-3", "OI-4", "OI-5"), frows=("F-12",))
    ok()

if task == "T-21":
    tests_fail("tests/web/test_guards.py", "tests/web/test_database.py", "tests/web/test_login.py",
               "tests/web/test_logout.py", "tests/web/test_compose_data.py", "tests/web/test_https.py")
    mentions("tests/web/test_login.py", r"canary", "canary log test for the password")
    ok()

if task == "T-22":
    tests_pass("tests/web/test_guards.py", "tests/web/test_database.py")
    ok()

if task == "T-23":
    tests_pass("tests/web/test_login.py")
    ok()

if task == "T-24":
    tests_pass("tests/web/test_logout.py")
    ok()

if task == "T-25":
    tests_pass("tests/web/test_https.py")
    ok()

if task == "T-26":
    tests_pass("tests/web/test_compose_data.py")
    ok()

if task == "T-27":
    smoke(3)
    ok()

if task == "T-28":
    env_listed("CSFLITE_PUBLIC", "CSFLITE_PASSWORD", "CSFLITE_ALLOWED_HOSTS")
    ok()


# --- step 4: mock UX from the prototype ----------------------------------------------------------

if task == "T-29":
    record(29, gaps=("G-18",), frows=("F-9",))
    need(read("docs/specs/standards-gaps.md"), r"(?m)^\|.*CHK-0007.*RESOLVED", "CHK-0007 #4 not recorded as a resolved gap")
    ok()

if task == "T-30":
    tests_fail("tests/web/test_lookup.py")
    ok()

if task == "T-31":
    tests_pass("tests/web/test_lookup.py")
    ok()

if task == "T-32":
    env_listed("CSFLITE_CSF_LOOKUP")
    ok()

if task == "T-33":
    exact_pin("whitenoise", "6.12.0")
    lock_ok()
    want = [l for l in read(PROTO_CSS).splitlines() if not re.match(r"\s*@import url\(['\"]?https://fonts\.googleapis", l)]
    if read(APP_CSS).splitlines() != want:
        fail(f"{APP_CSS} must match the prototype's stylesheet without its Google Fonts @import line")
    r = run("git", "grep", "--untracked", "-n", "-I", "-E", r"fonts\.(googleapis|gstatic)\.com", "--", "csflite")
    if r.stdout.strip():
        fail("csflite/ loads Google Fonts:\n" + r.stdout[:600])
    code = ("import django\ndjango.setup()\nfrom django.contrib.staticfiles import finders\n"
            "print(bool(finders.find('assessments/styles.css')))\n")
    r = poetry("python", "-c", code, env={"DJANGO_SETTINGS_MODULE": SETTINGS})
    if r.stdout.strip().splitlines()[-1:] != ["True"]:
        fail("Django's static finder does not find assessments/styles.css\n" + r.stderr[-800:])
    need(read("csflite/settings.py"), r"whitenoise", "settings do not use WhiteNoise")
    ok()

if task == "T-34":
    names = mock_names()
    for p in PIECES:
        if p not in names:
            fail(f"{MOCK} has no {p}")
    if "MOCK_QUESTIONS" in names:
        fail("mock.py holds MOCK_QUESTIONS; questions come from csf_lookup.csv (CHK-0010 F-4)")
    ids = [r["csf_subcategory_id"] for r in lookup_rows()]
    found = [i for i in ids if i in read(MOCK)]
    if found:
        fail("mock.py holds reference data: " + ", ".join(found[:5]))
    ok()

if task == "T-35":
    body = page("/assessments/new")
    for text in ("Step 01 — Scope", "25 questions · 6 screens", BANNER, *FUNCTIONS):
        if text not in body:
            fail(f"/assessments/new does not show '{text}'")
    no_prototype_script(body, "/assessments/new")
    home = page("/")
    need(home, r'href="/assessments/new"', "the placeholder page does not link to /assessments/new")
    no_prototype_script(home, "/")
    ok()

if task == "T-36":
    aid = uuid.uuid4()
    rows = lookup_rows()
    for n, fn in enumerate(FUNCTIONS, 1):
        path = f"/assessments/{aid}/section/{n}"
        body = page(path)
        for r in rows:
            if r["csf_function"] == fn:
                for key in ("csf_subcategory_id", "csf_subcategory_name", "question"):
                    if html.escape(r[key]) not in body:
                        fail(f"{path} does not show the lookup's {key} for {r['csf_subcategory_id']}")
        for text in ("Yes", "Partial", "No", BANNER):
            if text not in body:
                fail(f"{path} does not show '{text}'")
        refuse(body, r'(?i)method=["\']?post', f"{path} has a POST form; mock forms are inert")
        no_prototype_script(body, path)
    page(f"/assessments/{aid}/section/7", status=404)
    ok()

if task == "T-37":
    path = f"/assessments/{uuid.uuid4()}/results"
    body = page(path)
    for text in (BANNER, "—"):
        if text not in body:
            fail(f"{path} does not show '{text}'")
    need(body, r"(?i)coverage", f"{path} has no coverage heading")
    need(body, r"(?i)heatmap", f"{path} has no heatmap")
    need(body, r"governance_assessment\.csv", f"{path} has no governance_assessment.csv button")
    need(body, r"governance_heatmap\.csv", f"{path} has no governance_heatmap.csv button")
    need(body, r"disabled", f"{path} export buttons are not disabled")
    refuse(body, r'href="[^"]*/export/', f"{path} links to an export while it is mocked")
    no_prototype_script(body, path)
    ok()

if task == "T-38":
    smoke(4)
    ok()


# --- step 5: assessments -------------------------------------------------------------------------

if task == "T-39":
    record(39, gaps=("G-22", "G-12", "G-1"))
    ok()

if task == "T-40":
    tests_fail("tests/web/test_assessment_model.py", "tests/web/test_assessment_pages.py")
    mentions("tests/web/test_assessment_pages.py", r"canary", "canary log test for the organization name")
    mentions("tests/web/test_assessment_pages.py", r"CSFLITE_PUBLIC", "public-mode no-session test")
    ok()

if task == "T-41":
    tests_pass("tests/web/test_assessment_model.py")
    migrations_clean()
    ok()

if task == "T-42":
    tests_pass("tests/web/test_assessment_pages.py")
    mock_left("MOCK_SCOPE")
    code_names("MOCK_SCOPE")
    ok()

if task == "T-43":
    smoke(5)
    ok()


# --- step 6: saving answers ----------------------------------------------------------------------

if task == "T-44":
    tests_fail("tests/web/test_response_model.py", "tests/web/test_answers.py")
    mentions("tests/web/test_answers.py", r"canary", "canary log test for notes")
    mentions("tests/web/test_answers.py", r"CSFLITE_PUBLIC", "public-mode no-session test")
    ok()

if task == "T-45":
    tests_pass("tests/web/test_response_model.py")
    migrations_clean()
    ok()

if task == "T-46":
    tests_pass("tests/web/test_answers.py")
    mock_left("MOCK_SCOPE", "MOCK_FORMS")
    code_names("MOCK_FORMS")
    ok()

if task == "T-47":
    smoke(6)
    ok()


# --- step 7: results -----------------------------------------------------------------------------

if task == "T-48":
    record(48, gaps=("G-3", "G-19"), frows=("F-11",))
    ok()

if task == "T-49":
    tests_fail("tests/web/test_digest.py", "tests/web/test_result_model.py", "tests/web/test_scoring_call.py",
               "tests/test_report_helpers.py", "tests/web/test_results_page.py", "tests/web/test_reweighting.py")
    mentions("tests/web/test_result_model.py", r"\.delete\(", "cascade delete test (INV-22)")
    mentions("tests/web/test_results_page.py", r"CSFLITE_PUBLIC", "public-mode no-session test")
    ok()

if task == "T-50":
    tests_pass("tests/web/test_digest.py")
    ok()

if task == "T-51":
    tests_pass("tests/web/test_result_model.py")
    migrations_clean()
    ok()

if task == "T-52":
    tests_pass("tests/web/test_scoring_call.py")
    ok()

if task == "T-53":
    if not Path("tools/report_helpers.py").is_file():
        fail("tools/report_helpers.py not found")
    tests_pass("tests/test_report_helpers.py")
    ok()

if task == "T-54":
    tests_pass("tests/web/test_results_page.py")
    mock_left("MOCK_SCOPE", "MOCK_FORMS", "MOCK_RESULTS")
    code_names("MOCK_RESULTS")
    ok()

if task == "T-55":
    tests_pass("tests/web/test_reweighting.py")
    ok()

if task == "T-56":
    smoke(7)
    ok()


# --- step 8: exports and the parity gate ---------------------------------------------------------

if task == "T-57":
    tests_fail("tests/web/test_exports.py", "tests/web/test_web_golden_pipeline.py")
    mentions("tests/web/test_exports.py", r"CSFLITE_PUBLIC", "public-mode no-session test")
    ok()

if task == "T-58":
    tests_pass("tests/web/test_exports.py")
    if "MOCK_EXPORTS" in mock_names():
        fail(f"MOCK_EXPORTS is still in {MOCK}")
    code_names("MOCK_EXPORTS")
    ok()

if task == "T-59":
    tests_pass("tests/web/test_web_golden_pipeline.py")
    ok()

if task == "T-60":
    files_gone(MOCK)
    for pat in ("mock", BANNER):
        r = run("git", "grep", "--untracked", "-n", "-I", "-i", pat, "--", "csflite")
        if r.stdout.strip():
            fail(f"csflite/ still names '{pat}':\n" + r.stdout[:1000])
    tests_pass("tests/web")
    ok()

if task == "T-61":
    smoke(8)
    ok()


# --- step 9: evidence files ---------------------------------------------------------------------

if task == "T-62":
    record(62, gaps=("G-2", "G-11"), ois=("OI-6",))
    ok()

if task == "T-63":
    tests_fail("tests/web/test_evidence_storage.py", "tests/web/test_evidence_upload.py",
               "tests/web/test_evidence_download.py", "tests/web/test_evidence_remove.py",
               "tests/web/test_evidence_parity.py")
    mentions("tests/web/test_evidence_upload.py", r"canary", "canary log test for the original filename")
    for p in ("tests/web/test_evidence_upload.py", "tests/web/test_evidence_download.py",
              "tests/web/test_evidence_remove.py"):
        mentions(p, r"CSFLITE_PUBLIC", "public-mode no-session test")
    ok()

if task == "T-64":
    tests_pass("tests/web/test_evidence_storage.py")
    migrations_clean()
    ok()

if task == "T-65":
    tests_pass("tests/web/test_evidence_upload.py")
    ok()

if task == "T-66":
    tests_pass("tests/web/test_evidence_download.py")
    ok()

if task == "T-67":
    tests_pass("tests/web/test_evidence_remove.py")
    ok()

if task == "T-68":
    tests_pass("tests/web/test_evidence_parity.py")
    ok()

if task == "T-69":
    smoke(9)
    ok()

if task == "T-70":
    env_listed("CSFLITE_MEDIA_ROOT")
    ok()


# --- step 10: CSV import -------------------------------------------------------------------------

if task == "T-71":
    tests_fail("tests/web/test_import_form.py", "tests/web/test_import_save.py", "tests/web/test_web_import.py")
    mentions("tests/web/test_import_form.py", r"CSFLITE_PUBLIC", "public-mode no-session test")
    mentions("tests/web/test_import_save.py", r"canary", "canary log test for the organization name and notes")
    ok()

if task == "T-72":
    tests_pass("tests/web/test_import_form.py")
    ok()

if task == "T-73":
    tests_pass("tests/web/test_import_save.py")
    ok()

if task == "T-74":
    tests_pass("tests/web/test_web_import.py")
    ok()

if task == "T-75":
    smoke(10)
    ok()


# --- step 11: error page, CI guards, end-to-end -----------------------------------------------------

if task == "T-76":
    record(76, gaps=("G-17",), frows=("F-4",))
    ok()

if task == "T-77":
    tests_fail("tests/web/test_errors.py")
    ok()

if task == "T-78":
    tests_pass("tests/web/test_errors.py")
    ok()

if task == "T-79":
    pp = read("pyproject.toml")
    need(pp, r"banned-api", "Ruff has no banned-api rules")
    need(pp, r'"boto3"', "Ruff does not ban boto3 (CO-17)")
    need(pp, r'"tools\.governance_check"', "Ruff does not ban CLI imports (CO-19)")
    if run("poetry", "run", "ruff", "check", ".").returncode != 0:
        fail("ruff check fails")
    r = poetry("python", "tests/ci/check_rules.py", "all")
    if r.returncode != 0:
        fail("check_rules.py all fails\n" + r.stdout[-1500:])
    need(workflows(), r"tests/ci/check_rules\.py", "CI does not run check_rules.py")
    need(row("docs/specs/standards.md", "CO-11"), r"TID251|banned-api", "CO-11 does not name the new Ruff rules")
    need(section(read("AGENTS.md"), r"## Commands"), r"TID251|banned-api", "AGENTS.md Commands does not name the new Ruff rules")
    ok()

if task == "T-80":
    smoke("e2e")
    ok()


# --- step 12: retire the CLI ---------------------------------------------------------------------

if task == "T-81":
    files_gone("tools/governance_check.py", "tests/test_governance_check.py", "config/path_config.json",
               "input", "output")
    tests_pass("tests/web/test_web_golden_pipeline.py", "tests/web/test_evidence_parity.py",
               "tests/web/test_web_import.py")
    ok()

if task == "T-82":
    r = run("git", "grep", "--untracked", "-n", "get_paths", "--", "tools", "tests", "csflite")
    if r.stdout.strip():
        fail("get_paths is still named:\n" + r.stdout[:800])
    r = poetry("pytest", "-p", "no:cacheprovider")
    if r.returncode != 0:
        fail("full test suite fails\n" + r.stdout[-1500:])
    ok()

if task == "T-83":
    refuse(read("pyproject.toml"), r'"tools\.governance_check"', "the CO-19 Ruff ban is still there")
    if run("poetry", "run", "ruff", "check", ".").returncode != 0:
        fail("ruff check fails")
    ok()

if task == "T-84":
    r = run("git", "grep", "--untracked", "-n", "-E", r"governance_check\b|path_config|get_paths", "--",
            "*.py", "*.toml", "*.yml", "*.yaml", "*.json", "*.cfg", "*.ini", "Dockerfile", ":!harness")
    if r.stdout.strip():
        fail("code, test or config still names the CLI:\n" + r.stdout[:1000])
    c = baseline()
    if not c:
        fail("CO-4 names no baseline commit")
    helpers_unchanged(c)
    ok()


# --- step 13: docs -------------------------------------------------------------------------------

CLI = r"governance_check\.py|path_config\.json|poetry run python tools/"

if task == "T-85":
    b = read("docs/specs/csflite-spec-brief.md")
    for n in ("2", "4", "5", "6", "7"):
        s = section(b, rf"## {n}\.")
        if not s:
            fail(f"brief §{n} not found")
        refuse(s, CLI, f"brief §{n} still describes the CLI")
    refuse(section(b, r"## 3\."), r"path_config\.json", "brief §3 still has the path configuration contract")
    need(row("docs/specs/standards-gaps.md", "G-5"), r"RESOLVED", "G-5 not marked RESOLVED")
    docs_only(set().union(*DOCS.values()))  # amendment 4
    ok()

if task == "T-86":
    g = read("docs/GETTING_STARTED.md")
    for pat, what in ((r"\.env", ".env"), (r"docker compose up", "docker compose up"), (r"migrate", "migrate"),
                      (r"CSFLITE_PUBLIC", "public mode"), (r"TLS", "the TLS proxy")):
        need(g, pat, f"GETTING_STARTED does not cover {what}")
    refuse(g, CLI, "GETTING_STARTED still tells the reader to run the CLI")
    sm = read("tests/container/smoke.py")
    for cmd in re.findall(r"docker compose [a-z]+", g):
        if cmd not in sm:
            fail(f"GETTING_STARTED uses '{cmd}', which smoke.py does not")
    ok()

if task == "T-87":
    for p in ("README.md", "docs/CONTRIBUTING.md"):
        refuse(read(p), CLI, f"{p} still tells the reader to run the CLI")
    ok()

if task == "T-88":
    a = section(read("AGENTS.md"), r"## Architecture")
    refuse(a, CLI, "AGENTS.md Architecture still describes the CLI")
    need(a, r"csflite/", "AGENTS.md Architecture does not describe the csflite/ layout")
    need(a, r"tests/web/", "AGENTS.md Architecture does not name tests/web/")
    ok()

if task == "T-89":
    s = "docs/specs/standards.md"
    need(row(s, "CO-19"), r"(?i)retired", "CO-19 not marked retired")
    ids = re.findall(r"^\| ((?:CO|INV)-\d+) ", read(f"harness/plans/{PLAN}/{PLAN}.plan.md"), re.M)
    left = [i for i in dict.fromkeys(ids)
            if i not in ("CO-19", "INV-24") and re.search(r"\|\s*unbuilt\s*\|", row(s, i))]
    if left:
        fail("rows still unbuilt: " + ", ".join(left))
    old7 = section(run("git", "show", f"{base()}:docs/specs/standards.md").stdout, r"## 7\.")
    if section(read(s), r"## 7\.") == old7:
        fail("standards.md §7 counts were not updated")
    ok()

if task == "T-90":
    docs_only(set().union(*DOCS.values()))
    ok()

fail(f"unknown task '{task}'")
PY
