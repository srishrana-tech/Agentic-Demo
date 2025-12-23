#!/bin/bash

# Define log file
LOGFILE="/home/ec2-user/AgenticOSS/app/backend/logs/daily_task.log"

echo "Stopping Agentic OSS services at $(date)" >> "$LOGFILE" 2>&1

# Kill uvicorn processes
pkill -f "uvicorn api_ws:app"
pkill -f "uvicorn api.main:app"

# Kill Python background scripts
pkill -f "background_orchestrator.py"
pkill -f "backfill_incident.py"

# Kill Python HTTP server
pkill -f "http.server 9550"

# Kill npm dev server
pkill -f "npm run dev"

echo "All Agentic OSS services stopped at $(date)" >> "$LOGFILE" 2>&1
echo "-----------------------------"
