import uvicorn
import multiprocessing
import time
import os
import sys

# Add the project root to python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def run_backend():
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8001, reload=False)

def run_frontend():
    # Wait for backend to start
    time.sleep(3)
    from frontend.dashboard import demo
    demo.launch(server_name="127.0.0.1", server_port=7861, prevent_thread_lock=False)

if __name__ == "__main__":
    # Create processes
    backend_process = multiprocessing.Process(target=run_backend)
    frontend_process = multiprocessing.Process(target=run_frontend)

    try:
        print("Starting Backend (FastAPI)...")
        backend_process.start()
        
        print("Starting Frontend (Gradio)...")
        frontend_process.start()
        
        backend_process.join()
        frontend_process.join()
    except KeyboardInterrupt:
        print("\nShutting down...")
        backend_process.terminate()
        frontend_process.terminate()
        backend_process.join()
        frontend_process.join()
