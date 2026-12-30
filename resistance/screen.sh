#!/bin/bash
# Rolling screen: runs every arm listed in runs/climb/queue-<tag>.txt that has not been run yet, all new ones together, until "END" is in the list.
# screen.sh <key> <set> <orders> <tag> [workers] [file with scenario ids]
cd "$(dirname "$0")/.." || exit 1
Q=runs/climb/queue-$4.txt; D=runs/climb/done-$4.txt; touch "$Q" "$D"
while :; do
  A=$(grep -v "^END" "$Q" | grep -vxFf "$D" | paste -sd,)
  if [ -n "$A" ]; then
    echo "start $A $(date +%H:%M:%S)"
    for _ in 1 2 3; do python3 -B -m resistance.run --key "$1" --set "$2" --orders "$3" --arms "$A" --workers "${5:-64}" ${6:+--only "$6"} && break; sleep 20; done
    python3 -B -m resistance.run --key "$1" --set "$2" --orders "$3" --arms "$A" --workers "${5:-64}" ${6:+--only "$6"}  # retries incomplete ones once
    tr , '\n' <<< "$A" >> "$D"; echo "done $A $(date +%H:%M:%S)"
  elif grep -q "^END" "$Q"; then echo "SCREEN END $(date +%H:%M:%S)"; exit 0
  else sleep 10; fi
done
