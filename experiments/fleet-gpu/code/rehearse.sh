#!/usr/bin/env bash
# Jobs 03 and 04 from end to end in a separate folder, on a few fit evenings. It proves the plumbing. Nothing it prints is used to choose anything.
. ~/lab/fleet-gpu/code/env.sh
set -eo pipefail; export FLEET_OUT=out-dry; Y=~/lab/fleet-gpu/out-dry; mkdir -p $Y; cp $O/{fit.npz,search_maps.npz,shortlist.json} $Y/
python - "$O" "$Y" <<'P'
import json,sys
c=json.load(open(sys.argv[1]+'/calendar.json')); f=c['fit']; c['select']=[f[1],f[20]]; c['judge']=[f[2],f[3],f[30]]; json.dump(c,open(sys.argv[2]+'/calendar.json','w'))
P
for x in select_exact select_gpu freeze; do nice -n 10 python -u $C/$x.py | tail -4; done
h=$(sha256sum < $Y/frozen.json | cut -c1-64)
nice -n 10 python -u $C/judge.py $h
nice -n 10 python -u $C/judge.py $h | grep '6 of 6 already complete'      # a second start repeats nothing
nice -n 10 python -u $C/verdict.py $h > $Y/verdict.log; echo "REHEARSAL OK"
