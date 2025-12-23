#!/bin/bash

# Define log file
LOGFILE="/home/ec2-user/AgenticOSS/app/backend/logs/daily_task.log"

log_info() {
    echo "[INFO] $(date) - $1" >> "$LOGFILE"
}

log_error() {
    echo "[ERROR] $(date) - $1" >> "$LOGFILE"
}

run_command() {
    eval "$1" >> "$LOGFILE" 2>&1
    if [ $? -eq 0 ]; then
        log_info "$2"
    else
        log_error "Failed to $2"
        exit 1
    fi
}

log_info "Agentic OSS startup initiated"

# Start backend services
log_info "Changing directory to backend"
cd /home/ec2-user/AgenticOSS/app/backend || { log_error "Failed to change directory to backend"; exit 1; }

log_info "Activating virtual environment"
source venv/bin/activate || { log_error "Failed to activate virtual environment"; exit 1; }

run_command "nohup uvicorn api_ws:app --host 0.0.0.0 --port 9200 > /dev/null 2>&1 &" "start api_ws on port 9200"
run_command "nohup uvicorn api.main:app --host 0.0.0.0 --port 9320 > /dev/null 2>&1 &" "start api.main on port 9320"
run_command "nohup python background_orchestrator.py > /dev/null 2>&1 &" "start background_orchestrator.py"
run_command "nohup python backfill_incident.py > /dev/null 2>&1 &" "start backfill_incident.py"

# Start sim_frontend HTTP server
log_info "Changing directory to sim_frontend"
cd /home/ec2-user/AgenticOSS/app/backend/sim_frontend || { log_error "Failed to change directory to sim_frontend"; exit 1; }
run_command "nohup python -m http.server 9550 --bind 0.0.0.0 > /dev/null 2>&1 &" "start Python HTTP server on port 9550"

# Start frontend dev server
log_info "Changing directory to frontend"
cd /home/ec2-user/AgenticOSS/app/frontend || { log_error "Failed to change directory to frontend"; exit 1; }

log_info "Initializing NVM"
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh" || { log_error "Failed to initialize NVM"; exit 1; }

run_command "nvm use 20" "use Node version 20"
run_command "nohup npm run dev > /dev/null 2>&1 &" "start frontend dev server"

log_info "Agentic OSS services started successfully"
echo "Agentic OSS started successfully."
