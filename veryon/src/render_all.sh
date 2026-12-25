#!/bin/bash
# render_all.sh OUT SCALE SAMPLES STEP - resumable: finished frames are skipped, so just run it again
O=$1; SC=${2:-100}; SM=${3:-0}; ST=${4:-1}; H=$(dirname $(readlink -f $0))
J="5:652:839 1a:20:83 1b:84:143 4a:456:519 4b:520:651 3a:288:329 3b:330:365 3c:366:400 3d:401:455 2a:144:205 2b:206:237 2c:238:287"
[ -n "$JOBS" ] && J="$JOBS"
echo $J | tr ' ' '\n' | xargs -P ${P:-2} -I{} bash -c 'IFS=: read s a b <<< "{}"; python3 '$H'/scenes.py $s $a $b '$ST' '$O' '$SC' '$SM' 2>&1 | grep -E "^frame|^set|Error"'
echo ALL DONE
