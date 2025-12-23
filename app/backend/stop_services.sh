#!/bin/bash
# ######################################################################
# # Bash Script (stop_services.sh)
# # Gracefully stops background services started by start_services.sh.
# #
# # It tries PID files first (if you add them), then falls back to
# # pattern-based matching with pgrep -f.
# ######################################################################
set -euo pipefail
 
# --- Config ---
RUN_DIR="run"                    # optional PID directory (if you add it)
API_PORT=9200                   # uvicorn port
# Patterns should be unique enough to match only your services
ORCH_PATTERN="background_orchestrator.py"
BACKFILL_PATTERN="backfill_incident.py"
SIM_PATTERN="ran_realtime_simulator.py"   # in case you enable it later
API_PATTERN="uvicorn api_ws:app"
 
# --- Helpers ---
stop_pid() {
  local pid="$1"
  local name="$2"
  if [[ -z "$pid" ]]; then
    echo "[$name] No PID provided."
    return 0
  fi
  if ! kill -0 "$pid" 2>/dev/null; then
    echo "[$name] PID $pid not running."
    return 0
  fi
 
  echo "[$name] Sending SIGTERM to PID $pid..."
  kill -TERM "$pid" 2>/dev/null || true
 
  # Wait up to 10 seconds for graceful exit
  for _ in $(seq 1 10); do
    if ! kill -0 "$pid" 2>/dev/null; then
      echo "[$name] PID $pid stopped gracefully."
      return 0
    fi
    sleep 1
  done
 
  echo "[$name] Still running; sending SIGKILL to PID $pid..."
  kill -KILL "$pid" 2>/dev/null || true
  echo "[$name] Kill issued."
}
 
stop_by_pidfile() {
  local file="$1"
  local name="$2"
  if [[ -f "$file" ]]; then
    local pid
    pid=$(cat "$file" 2>/dev/null || true)
    if [[ -n "${pid:-}" ]]; then
      stop_pid "$pid" "$name"
      rm -f "$file"
    else
      echo "[$name] PID file '$file' empty; skipping."
    fi
  else
    echo "[$name] PID file '$file' not found; will try pattern."
  fi
}
 
stop_by_pattern() {
  local pattern="$1"
  local name="$2"
  local pids
  pids=$(pgrep -f "$pattern" || true)
  if [[ -z "${pids:-}" ]]; then
    echo "[$name] No processes matched pattern '$pattern'."
    return 0
  fi
  echo "[$name] Found PIDs: $pids"
  for pid in $pids; do
    stop_pid "$pid" "$name"
  done
}
 
stop_by_port() {
  local port="$1"
  local name="$2"
  # lsof may not be installed by default; use fuser if needed
  if command -v lsof >/dev/null 2>&1; then
    local pids
    pids=$(lsof -t -i :"$port" || true)
    if [[ -n "${pids:-}" ]]; then
      echo "[$name] Found PIDs on port $port: $pids"
      for pid in $pids; do
        stop_pid "$pid" "$name(port:$port)"
      done
    else
      echo "[$name] No process bound to port $port."
    fi
  else
    # Fallback to fuser
    if command -v fuser >/dev/null 2>&1; then
      local pids
      pids=$(fuser "$port"/tcp 2>/dev/null || true)
      if [[ -n "${pids:-}" ]]; then
        echo "[$name] Found PIDs on port $port: $pids"
        for pid in $pids; do
          stop_pid "$pid" "$name(port:$port)"
        done
      else
        echo "[$name] No process bound to port $port."
      fi
    else
      echo "[$name] Neither lsof nor fuser available; skipping port-based stop."
    fi
  fi
}
 
echo "-------------------------------------------------------------------"
echo "Stopping services..."
echo "-------------------------------------------------------------------"
 
# 1) Try PID files (if you adopt the PID file patch below)
stop_by_pidfile "$RUN_DIR/orchestrator.pid" "Background Orchestrator"
stop_by_pidfile "$RUN_DIR/backfill_incident.pid" "Backfill Incident Service"
stop_by_pidfile "$RUN_DIR/simulator.pid" "Realtime Simulator"
stop_by_pidfile "$RUN_DIR/api_ws.pid" "Uvicorn API Server"
 
# 2) Fallback to pattern-based killing
stop_by_pattern "$ORCH_PATTERN" "Background Orchestrator"
stop_by_pattern "$BACKFILL_PATTERN" "Backfill Incident Service"
stop_by_pattern "$SIM_PATTERN" "Realtime Simulator"
stop_by_pattern "$API_PATTERN" "Uvicorn API Server"
 
# 3) Additionally ensure API port is free (if something eludes patterns)
stop_by_port "$API_PORT" "Uvicorn API Server"
 
echo "-------------------------------------------------------------------"
echo "All stop requests issued. Verify with 'pgrep -fl python' or 'lsof -i :$API_PORT'."
echo "-------------------------------------------------------------------"
 
