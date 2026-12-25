#!/bin/bash
# Usage: render_all.sh <python> <workdir>. Resumable: finished frames are skipped.
PY=$1; O=$2/final; cd "$(dirname "$0")"; mkdir -p $O
$PY s1_console.py --frames 48-119 --w 1920 --spp 10 --out $O/s1 > $O/s1.log 2>&1
$PY world_race.py --frames 120-335 --w 1600 --spp 8 --out $O/race > $O/race.log 2>&1
$PY world_sci.py --frames 336-428 --w 1600 --spp 8 --out $O/sci > $O/sci.log 2>&1
$PY tex.py $2/screens $O/race $O/sci
TEX=$2/screens $PY studio.py --frames 408-719 --w 1920 --spp 10 --out $O/studio > $O/studio.log 2>&1
