#!/bin/bash
 
# Define log file

LOGFILE="/home/ec2-user/AgenticOSS/app/backend/logs/daily_task.log"
 
# Example task: echo current date and time

echo "Task started at $(date)"
 
# Add your actual task here
echo "Backend Service started at $(date)" >> "$LOGFILE" 2>&1

cd /home/ec2-user/AgenticOSS/app/backend
source venv/bin/activate
nohup uvicorn api_ws:app --host 0.0.0.0 --port 9200 &
nohup uvicorn api.main:app --host 0.0.0.0 --port 9320 &

nohup python background_orchestrator.py &
nohup python backfill_incident.py &

cd /home/ec2-user/AgenticOSS/app/backend/sim_frontend
nohup python -m http.server 9550 --bind 0.0.0.0 &

echo "Frontend Service started at $(date)" >> "$LOGFILE" 2>&1

# Load NVM
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && \. "$NVM_DIR/nvm.sh"
 
cd /home/ec2-user/AgenticOSS/app/frontend
nvm use 20
nohup npm run dev &
# For example, run a Python script

# /usr/bin/python3 /home/yourusername/scripts/my_script.py >> "$LOGFILE" 2>&1
 
echo "Agentic OSS Enabled : $(date)" 

echo "-----------------------------" 
 
# cd app/backend
# source venv/bin/activate
# nohup  
# nohup uvicorn api.main:app --host 127.0.0.1 --port 9320 &
 
# nohup python background_orchestrator.py &
# nohup python backfill_incident.py &
 
# cd sim_frontend
# nohup python -m http.server 9550 --bind 127.0.0.1 &