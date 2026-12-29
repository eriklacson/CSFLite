"""Every Response write goes through `Response.save()` (INV-4 mechanism, CHK-0018 F-2, architect 2026-12-29).

`save()` runs `full_clean()`, so the lookup check and the notes limit hold. Queryset `update()`, `bulk_create()`
and `bulk_update()` skip it. This test reads the application code under `csflite/` and fails if any of them
writes Responses. Migrations are skipped: they change the schema, not the rows.
"""

import ast
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BULK = {"bulk_create", "bulk_update"}


def skipping_writes(source, name="<code>"):
    """Calls in `source` that write Responses without `save()`: `file:line: code`."""
    tree = ast.parse(source)
    found = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        method = node.func.attr
        target = ast.get_source_segment(source, node.func.value) or ""
        on_responses = "Response" in target or "responses" in target
        if method in BULK or (method == "update" and on_responses):
            found.append(f"{name}:{node.lineno}: {ast.get_source_segment(source, node)}")
    return found


def test_the_scan_finds_writes_that_skip_save():
    sample = (
        "Response.objects.filter(pk=1).update(response='No')\n"
        "assessment.responses.update(notes='')\n"
        "Response.objects.bulk_create(rows)\n"
        "Anything.objects.bulk_update(rows, ['notes'])\n"
        "context.update(extra)\n"
    )

    assert len(skipping_writes(sample)) == 4


def test_application_code_writes_responses_only_through_save():
    found = []
    for path in sorted((PROJECT_ROOT / "csflite").rglob("*.py")):
        if "migrations" in path.parts:
            continue
        found += skipping_writes(path.read_text(encoding="utf-8"), str(path.relative_to(PROJECT_ROOT)))

    assert found == [], "Responses must be written through save() (INV-4):\n" + "\n".join(found)
