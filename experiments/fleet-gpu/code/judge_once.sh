#!/usr/bin/env bash
# Run on the box only after reviewing the transfer result. Pin supplied separately.
set -eo pipefail
cd ~/lab/fleet-gpu
test "$#" = 1
grep -q 'ALL DONE' ~/uber-data/gates-v1/switch.log
exec 9>>../cpu.lock
flock -n 9
test ! -e out/judge_manifest.json
test "$(sha256sum <out/frozen.json | cut -c1-64)" = "$1"
unset FLEET_OUT PYTHONOPTIMIZE
. code/env.sh
python - "$O" <<'PY'
import json,sys
from pathlib import Path
root=Path(sys.argv[1])
t,f=[json.loads((root/k).read_text()) for k in ('transfer.json','frozen.json')]
assert t['passed'] and t['selection']==f['selection'] and t['winner']==f['id'] and not f['rehearsal']
PY
/usr/bin/time -v nice -n 10 python -u "$C/judge.py" "$1"
nice -n 10 python -u "$C/verdict.py" "$1"
nice -n 10 python -u "$C/independent.py" "$O"
echo JUDGMENT_COMPLETE
