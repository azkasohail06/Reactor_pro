"""Start the app:  python run.py   then open http://localhost:8000"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")

import uvicorn

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8001)
