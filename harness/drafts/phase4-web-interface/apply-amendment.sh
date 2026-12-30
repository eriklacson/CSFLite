#!/usr/bin/env bash
# Run by the architect only. Applies plan amendment 2 (ADR-0015), then removes this draft folder.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
P=phase4-web-interface
cp harness/drafts/$P/$P.plan.md harness/drafts/$P/$P.check.sh harness/plans/$P/
cp harness/drafts/$P/ADR-0015-phase4-plan-amendment-2.md docs/specs/adr/
python3 - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, "harness/loop")
import planlib
planlib.write_sha("phase4-web-interface")
readme = Path("docs/specs/adr/README.md")
lines = readme.read_text(encoding="utf-8").splitlines(keepends=True)
i = next(i for i, line in enumerate(lines) if "ADR-0014-phase4" in line)
lines.insert(i + 1, "| [0015](ADR-0015-phase4-plan-amendment-2.md) | Phase 4 plan amendment 2: T-60 check accepts a test folder |\n")
readme.write_text("".join(lines), encoding="utf-8")
PY
git rm -rqf harness/drafts/$P
git add harness/plans/$P docs/specs/adr
git commit -m "Phase 4 plan amendment 2 (ADR-0015): T-60's check accepts a test folder"
git push
