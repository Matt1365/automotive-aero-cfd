#!/bin/bash
# Status of every run in ~/run/a1: progress, last Cd, done or running
for d in ~/run/a1/*/; do
  n=$(basename "$d")
  log=$(ls -t "$d"/log.foamRun* 2>/dev/null | head -1)
  end=$(awk '/^endTime/{gsub(";","");print $2;exit}' "$d/system/controlDict" 2>/dev/null)
  it=$(grep "^Time =" "$log" 2>/dev/null | tail -1 | awk '{gsub("s","",$3);print $3}')
  cd_=$(grep -E "^\s+Cd\s+=" "$log" 2>/dev/null | tail -1 | awk '{print $3}')
  if grep -q "^End" "$log" 2>/dev/null; then s=done; else s=running; fi
  echo "$n  ${it:-0}/$end  Cd=${cd_:--}  $s"
done
echo "---"
cat ~/run/a1b_failed.txt 2>/dev/null
date
