"""
LeaveFlow Pro - Main Application Runner
Starts the FastAPI server with auto-reload and prints quick access links.
"""

import sys
import os

# Ensure UTF-8 console output
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure project root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn
from app.backend.database import init_db, seed_db

if __name__ == "__main__":
    print("=====================================================")
    print("       LeaveFlow Pro - Enterprise Workflow Engine   ")
    print("=====================================================")
    print("Initializing database and seeding demo personas...")
    init_db()
    seed_db()
    print("Server running at: http://127.0.0.1:8000")
    print("API Documentation: http://127.0.0.1:8000/docs")
    print("=====================================================")
    
    uvicorn.run("app.backend.main:app", host="127.0.0.1", port=8000, reload=False)
