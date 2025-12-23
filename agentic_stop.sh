#!/bin/bash

LOGFILE="/home/ec2-user/AgenticOSS/app/backend/logs/daily_task.log"
echo "========== Agentic OSS Shutdown: $(date) ==========" >> "$LOGFILE"

log_step() {
    if [ $1 -eq 0 ]; then
        echo "[INFO] $(date) - $2" >> "$LOGFILE"
    else
        echo "[ERROR] $(date) - $3" >> "$LOGFILE"
        exit 1
    fi
}

echo "[INFO] $(date) - Stopping backend services..." >> "$LOGFILE"

pkill -f "uvicorn api_ws:app"
log_step $? "Stopped uvicorn api_ws" "Failed to stop uvicorn api_ws"

pkill -f "uvicorn api.main:app"
log_step $? "Stopped uvicorn api.main" "Failed to stop uvicorn api.main"

pkill -f "background_orchestrator.py"
log_step $? "Stopped background_orchestrator.py" "Failed to stop background_orchestrator.py"

pkill -f "backfill_incident.py"
log_step $? "Stopped backfill_incident.py" "Failed to stop backfill_incident.py"

pkill -f "http.server 9550"
log_step $? "Stopped Python HTTP server on port 9550" "Failed to stop HTTP server"

pkill -f "npm run dev"
log_step $? "Stopped frontend dev server" "Failed to stop frontend dev server"

echo "[INFO] $(date) - Agentic OSS services stopped successfully." >> "$LOGFILE"
echo "Agentic OSS stopped successfully."
