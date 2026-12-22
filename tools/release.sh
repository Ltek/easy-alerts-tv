#!/usr/bin/env bash
# Release Easy Alerts TV: set the version, test, commit as LTek, tag.
#   tools/release.sh <version> "summary"      (CHANGELOG.md must already start with "## v<version>")
# The push is separate and needs the user's go:  git push origin main <version>
set -euo pipefail
V="${1:?version, e.g. 2026.12.22.1}"; MSG="${2:-}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
grep -m1 '^## v' CHANGELOG.md | grep -qx "## v$V" || { echo "CHANGELOG.md's newest entry must be '## v$V'"; exit 1; }
git rev-parse -q --verify "refs/tags/$V" >/dev/null && { echo "tag $V exists"; exit 1; }
grep -qiE '^(current build|version):' README.md && { echo "README carries a build number"; exit 1; }
python3 - "$V" <<'PY'
import json, re, sys
v = sys.argv[1]
p = "custom_components/easy_alerts_tv/manifest.json"; m = json.load(open(p)); m["version"] = v
open(p, "w").write(json.dumps(m, indent=2) + "\n")
p = "custom_components/easy_alerts_tv/const.py"; s = open(p).read()
open(p, "w").write(re.sub(r'VERSION: Final = "[0-9.]+"', f'VERSION: Final = "{v}"', s))
for f in ("easy-alerts-tv-panel.js", "easy-alerts-tv-test-card.js", "easy-alerts-tv-tab.js"):
    p = f"custom_components/easy_alerts_tv/frontend/{f}"; s = open(p).read()
    s = re.sub(r"^// Version: v[0-9.]+", f"// Version: v{v}", s, flags=re.M)
    open(p, "w").write(re.sub(r'^const TVT_VERSION = "[0-9.]+";', f'const TVT_VERSION = "{v}";', s, flags=re.M))
PY
for f in custom_components/easy_alerts_tv/frontend/*.js; do node --check "$f"; done
grep -q "^const TVT_VERSION = \"$V\";" custom_components/easy_alerts_tv/frontend/easy-alerts-tv-test-card.js || { echo "test card version isn't $V"; exit 1; }
"${PY:-$HOME/.venvs/easy-alert-popups/bin/python}" -m pytest -q -p no:logging
git add -A
git -c user.name=LTek -c user.email=1626802+Ltek@users.noreply.github.com commit -q -m "v$V${MSG:+: $MSG}"
git tag "$V"
echo "RELEASED easy-alerts-tv v$V: push with  git -C $ROOT push origin main $V"
