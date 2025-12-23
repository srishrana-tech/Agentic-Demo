#!/bin/bash
# ######################################################################
# # Bash Script (start_services.sh)
# # Starts a pre-existing virtual environment and runs services concurrently
# # using 'nohup' to keep them running in the background.
# ######################################################################
 
VENV_NAME="venv"
 
# Define log files for background processes
ORCH_LOG="logs/orchestrator.log"
SIM_LOG="logs/simulator.log"
API_LOG="logs/api_ws.log"
 
# Helper function to run a command using nohup and capture its PID
run_nohup_service() {
    local CMD=$1
    local VAR_NAME=$2
    local LOG_FILE=$3
    local SERVICE_NAME=$4
 
    echo "Starting ${SERVICE_NAME}..."
    # Ensure log directory exists
    mkdir -p "$(dirname "$LOG_FILE")"
 
    # Use 'nohup' to run the command, redirect stdout and stderr to the log file, and run in background (&)
    # The 'bash -c "exec $CMD"' pattern is used to ensure nohup correctly executes the whole command string
    nohup bash -c "exec $CMD" > "$LOG_FILE" 2>&1 &
    # Capture the PID ($! contains the PID of the last background command)
    local PID=$!
    eval "$VAR_NAME=$PID" # Assign PID to the variable name passed as argument
 
    echo "${SERVICE_NAME} started with PID: ${PID}. Logs written to ${LOG_FILE}"
}
 
echo "-------------------------------------------------------------------"
echo "1. Activating Virtual Environment"
echo "   (Assuming '${VENV_NAME}' is already built)"
echo "-------------------------------------------------------------------"
 
# Check if the activation script exists before sourcing
if [ ! -f "$VENV_NAME/bin/activate" ]; then
    echo "ERROR: Virtual environment directory '$VENV_NAME' or activation script not found."
    echo "Please ensure the venv is created before running this script."
    exit 1
fi
 
# Source the activation script
. "$VENV_NAME/bin/activate"
 
# Check if activation was successful
if [ $? -ne 0 ]; then
    echo "ERROR: Failed to activate virtual environment. Exiting."
    exit 1
fi
 
echo "-------------------------------------------------------------------"
echo "2. Installing dependencies (assuming requirements.txt exists)"
echo "-------------------------------------------------------------------"
# Ensure all required packages (like uvicorn) are installed
pip install -r requirements.txt
 
# --- Concurrent Service Startup using nohup ---
 
echo "-------------------------------------------------------------------"
echo "3. Running background_orchestrator.py"
echo "-------------------------------------------------------------------"
run_nohup_service "python background_orchestrator.py" ORCHESTRATOR_PID "$ORCH_LOG" "Background Orchestrator"
 
echo "-------------------------------------------------------------------"
# echo "4. Running ran_realtime_simulator.py"
echo "-------------------------------------------------------------------"
<<'END' 
run_nohup_service "python ran_realtime_simulator.py" SIMULATOR_PID "$SIM_LOG" "Realtime Simulator"
END
echo "-------------------------------------------------------------------"
echo "5. Starting API Server (Uvicorn) on http://0.0.0.0:9200"
echo "-------------------------------------------------------------------"
run_nohup_service "python -m uvicorn api_ws:app --host 0.0.0.0 --port 9200" API_PID "$API_LOG" "Uvicorn API Server"
 
echo "-------------------------------------------------------------------"
echo "All services have been launched in the background (via nohup)."
echo "Script complete. The terminal can now be safely closed."
echo ""
echo "PIDs (Use these to manually stop services with 'kill <PID>'):"
echo "Orchestrator: ${ORCHESTRATOR_PID}"
echo "Simulator: ${SIMULATOR_PID}"
echo "API Server: ${API_PID}"
echo "-------------------------------------------------------------------"
 
# The script does not automatically deactivate the venv or clean up, 
# as all processes are now fully detached.
 