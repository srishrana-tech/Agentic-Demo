#!/bin/bash

# --- Configuration ---
PID_FILE="program_pids.txt"
LOGS_DIR="logs"

# Ensure the logs directory exists
mkdir -p "$LOGS_DIR"

# Clear the old PID file
> "$PID_FILE"
echo "--- Starting Services ---"

# ----------------------------------------------------
# 1. Start orchestrator.py
# ----------------------------------------------------
echo "Starting orchestrator.py..."
nohup python background_orchestrator.py > "$LOGS_DIR/orchestrator.log" 2>&1 &
ORCH_PID=$!
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to start orchestrator.py. Exiting."
    exit 1
fi
echo "$ORCH_PID" >> "$PID_FILE"
echo "orchestrator.py started with PID: $ORCH_PID"

# ----------------------------------------------------
# 2. Start Uvicorn API/WS
# ----------------------------------------------------
echo "Starting Uvicorn API (Port 8000)..."
nohup python -m uvicorn api_ws:app --host 0.0.0.0 --port 9200 > uvicorn.log 2>&1 &
UVICORN_PID=$!
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to start Uvicorn. Exiting."
    # Optional: You might want to stop the already running orchestrator here
    # kill "$ORCH_PID"
    exit 1
fi
echo "$UVICORN_PID" >> "$PID_FILE"
echo "Uvicorn started with PID: $UVICORN_PID"

# ----------------------------------------------------
# 3. Start backfill_incident.py
# ----------------------------------------------------
echo "Starting backfill_incident.py..."
nohup python backfill_incident.py > "$LOGS_DIR/backfill_incident.log" 2>&1 &
BACKFILL_PID=$!
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to start backfill_incident.py. Exiting."
    # Optional: Stop all previously started programs
    # kill "$ORCH_PID" "$UVICORN_PID"
    exit 1
fi
echo "$BACKFILL_PID" >> "$PID_FILE"
echo "backfill_incident.py started with PID: $BACKFILL_PID"

# ----------------------------------------------------
# Final Status
# ----------------------------------------------------
echo "--- All services started successfully ---"
echo "PIDs are stored in: $PID_FILE"
echo "Logs are located in the '$LOGS_DIR' directory and 'uvicorn.log'"
echo ""
echo "To stop the programs, run: kill \$(cat $PID_FILE)"

# Exit successfully
exit 0
