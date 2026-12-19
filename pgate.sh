#!/bin/bash
# PCM-B0 pressure gate: run one command under nice -n 19 only while kern.memorystatus_vm_pressure_level < 2.
#   pgate.sh <log.tsv> <cmd> [args...]
# Waits (up to 30 min) for level < 2 before starting; while running, a level >= 2 pauses the job (SIGSTOP) and two
# consecutive readings < 2 resume it (SIGCONT). a file named by $STOP_FILE (optional) kills the job at once. Every reading goes to the log.
log="$1"; shift
lvl() { sysctl -n kern.memorystatus_vm_pressure_level; }
stamp() { date -u +%Y-%m-%dT%H:%M:%SZ; }
stop_present() { [ -n "${STOP_FILE:-}" ] && [ -e "$STOP_FILE" ]; }
stop_present && { echo "STOP present" >&2; exit 3; }
waited=0
while [ "$(lvl)" -ge 2 ]; do
  printf '%s\twait\t%s\n' "$(stamp)" "$(lvl)" >> "$log"
  sleep 10; waited=$((waited + 10))
  [ $waited -ge 1800 ] && { echo "pressure stayed >= 2 for 30 min: not started" >&2; exit 4; }
  stop_present && exit 3
done
nice -n 19 "$@" &
pid=$!
paused=0; good=0
while kill -0 $pid 2>/dev/null; do
  l=$(lvl)
  printf '%s\trun\t%s\t%s\n' "$(stamp)" "$l" "$paused" >> "$log"
  if stop_present; then kill -CONT $pid 2>/dev/null; kill $pid; wait $pid; exit 3; fi
  if [ "$l" -ge 2 ] && [ $paused -eq 0 ]; then kill -STOP $pid; paused=1; good=0
  elif [ "$l" -lt 2 ] && [ $paused -eq 1 ]; then good=$((good + 1)); [ $good -ge 2 ] && { kill -CONT $pid; paused=0; }
  fi
  sleep 2
done
wait $pid
