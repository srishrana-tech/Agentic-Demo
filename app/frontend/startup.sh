#!/bin/bash

# Load nvm and select Node.js version 20
. ~/.nvm/nvm.sh || { echo "Error: nvm source failed. Check nvm installation."; exit 1; }
nvm use 20 || { echo "Error: Failed to use Node version 20. Do you have it installed? (nvm install 20)"; exit 1; }

# Install dependencies
npm install || { echo "Error: npm install failed."; exit 1; }

# Build the frontend
npm run build || { echo "Error: npm run build failed."; exit 1; }

# Start serving the built files using pm2
pm2 serve dist 9080 --spa --name nbfrontend || { echo "Error: pm2 serve failed."; exit 1; }

echo "Frontend (nbfrontend) started and serving on port 9080."
