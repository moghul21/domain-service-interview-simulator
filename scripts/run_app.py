import subprocess
import sys
import os
import time

def main():
    print("🚀 Starting Domain Service Interview Simulator...")
    
    # 1. Run seed script first to ensure tables & ChromaDB are created and populated
    print("\n--- Seeding Database ---")
    try:
        subprocess.run([sys.executable, "-m", "scripts.seed"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Seeding failed: {e}")
        # Continue anyway, tables might already exist
        
    print("\n--- Launching FastAPI Backend ---")
    # Start backend (exposing on port 8000)
    backend_proc = subprocess.Popen([
        sys.executable, "-m", "uvicorn", "backend.main:app", 
        "--host", "0.0.0.0", "--port", "8000"
    ])
    
    # Wait briefly for FastAPI to bind to port
    time.sleep(2)
    
    print("\n--- Launching Streamlit Frontend ---")
    # Start frontend (exposing on port 8501)
    frontend_proc = subprocess.Popen([
        sys.executable, "-m", "streamlit", "run", "frontend/app.py",
        "--server.port", "8501", "--server.address", "0.0.0.0"
    ])
    
    # Keep main script alive and monitor subprocesses
    try:
        while True:
            # Check if any process has terminated unexpectedly
            backend_status = backend_proc.poll()
            frontend_status = frontend_proc.poll()
            
            if backend_status is not None:
                print(f"❌ Backend exited with status {backend_status}")
                frontend_proc.terminate()
                sys.exit(backend_status)
                
            if frontend_status is not None:
                print(f"❌ Frontend exited with status {frontend_status}")
                backend_proc.terminate()
                sys.exit(frontend_status)
                
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 Stopping services...")
        backend_proc.terminate()
        frontend_proc.terminate()
        print("✅ Services stopped successfully.")

if __name__ == "__main__":
    main()
