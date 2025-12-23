#!/usr/bin/env python3
"""
Run the Enhanced Churn Prediction API
"""

import uvicorn
import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    print("🚀 Starting Enhanced Churn Prediction API...")
    print("📊 Loading customer data and initializing agents...")
    print("🌐 API will be available at: http://localhost:8000")
    print("📖 API Documentation: http://localhost:8000/docs")
    print("=" * 60)
    
    uvicorn.run(
        "enhanced_churn_api:app", 
        host="0.0.0.0", 
        port=8000, 
        reload=True,
        log_level="info"
    )