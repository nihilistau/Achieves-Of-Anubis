import sys
import os
import uvicorn
import socket

def check_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

if __name__ == "__main__":
    # Ensure src is in python path
    src_path = os.path.join(os.path.dirname(__file__), '..', 'src')
    sys.path.append(src_path)
    
    print(f"Starting RaConstruct Backend on http://127.0.0.1:8000")
    print(f"Adding {src_path} to PYTHONPATH")
    
    # Check if port is in use
    if check_port(8000):
        print("WARNING: Port 8000 is already in use. The server might fail to start or conflict.")
    
    # Run Uvicorn
    # We use the string import format to enable reload if needed, 
    # but here we import programmatically to ensure path is correct.
    try:
        from backend.app import app
        uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
    except ImportError as e:
        print(f"Failed to import backend.app: {e}")
        print("Ensure you are running this from the project root or scripts folder.")
    except Exception as e:
        print(f"Server crashed: {e}")
