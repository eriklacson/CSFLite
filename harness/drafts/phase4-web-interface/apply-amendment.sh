#!/usr/bin/env bash
# Amendment 3. The architect runs this once, from anywhere in the repo. Then commit the result.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
D=harness/drafts/phase4-web-interface
git apply "$D/amendment-3.patch"
mv "$D/ADR-0016-phase4-plan-amendment-3.md" docs/specs/adr/
echo "| [0016](ADR-0016-phase4-plan-amendment-3.md) | Phase 4 plan amendment 3: T-84 name search and the examples test |" >> docs/specs/adr/README.md
python3 -I -c 'import sys; sys.path.insert(0, "harness/loop"); import planlib; planlib.write_sha("phase4-web-interface"); planlib.verify_sha("phase4-web-interface")'
rm "$D/amendment-3.patch" "$D/apply-amendment.sh"
rmdir "$D" 2>/dev/null || true
echo "Amendment 3 applied."
