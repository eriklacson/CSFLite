#!/usr/bin/env bash
# Amendment 4. The architect runs this once, from anywhere in the repo. Then commit the result.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
D=harness/drafts/phase4-web-interface
git apply "$D/amendment-4.patch"
mv "$D/ADR-0017-phase4-plan-amendment-4.md" docs/specs/adr/
echo "| [0017](ADR-0017-phase4-plan-amendment-4.md) | Phase 4 plan amendment 4: the T-85 file list |" >> docs/specs/adr/README.md
python3 -I -c 'import sys; sys.path.insert(0, "harness/loop"); import planlib; planlib.write_sha("phase4-web-interface"); planlib.verify_sha("phase4-web-interface")'
rm "$D/amendment-4.patch" "$D/apply-amendment.sh"
rmdir "$D" 2>/dev/null || true
echo "Amendment 4 applied."
