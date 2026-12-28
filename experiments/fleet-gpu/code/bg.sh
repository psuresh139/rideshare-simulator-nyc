#!/usr/bin/env bash
# Run a command line detached from the ssh session: bg.sh LOG 'commands'
. ~/lab/fleet-gpu/code/env.sh
L=$O/$1.log; shift; export C O
setsid nohup nice -n 19 bash -c "$*" > $L 2>&1 < /dev/null & disown
