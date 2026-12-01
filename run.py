#!/usr/bin/env python3
"""
DocMind.AI — One-Command Full Stack Runner
Launches FastAPI backend (port 8000) and React Vite frontend (port 3000) concurrently.
"""

import os
import sys
import time
import signal
import subprocess
import threading
from urllib.request import urlopen

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")

# ANSI color codes
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
MAGENTA = "\033[95m"
BOLD = "\033[1m"
RESET = "\033[0m"

processes = []


def find_python():
    """Locate the best python executable in the environment."""
    candidates = [
        os.path.join(ROOT_DIR, ".venv", "bin", "python"),
        sys.executable,
        "/opt/anaconda3/bin/python",
        "python3",
        "python",
    ]
    for c in candidates:
        if os.path.exists(c) and os.access(c, os.X_OK):
            return c
    return "python3"


def stream_logs(process, prefix, color):
    """Stream subprocess logs with a color-coded prefix."""
    try:
        for line in iter(process.stdout.readline, ""):
            if not line:
                break
            print(f"{color}[{prefix}]{RESET} {line.rstrip()}")
    except Exception:
        pass


def check_health(url, timeout=1):
    """Check if a URL is responding with 200 OK."""
    try:
        with urlopen(url, timeout=timeout) as response:
            return response.status in (200, 304)
    except Exception:
        return False


def shutdown_processes(signum=None, frame=None):
    """Gracefully terminate all running subprocesses."""
    print(f"\n{YELLOW}{BOLD}Shutting down DocMind.AI services...{RESET}")
    for p in processes:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
    print(f"{GREEN}All services stopped cleanly. Goodbye!{RESET}")
    sys.exit(0)


def main():
    signal.signal(signal.SIGINT, shutdown_processes)
    signal.signal(signal.SIGTERM, shutdown_processes)

    print(f"\n{CYAN}{BOLD}======================================================{RESET}")
    print(f"{CYAN}{BOLD}       🧠 DocMind.AI — Starting Full Stack App       {RESET}")
    print(f"{CYAN}{BOLD}======================================================{RESET}\n")

    py_bin = find_python()
    print(f"{GREEN}✓ Python Binary:{RESET} {py_bin}")
    print(f"{GREEN}✓ Project Root:{RESET} {ROOT_DIR}\n")

    # 1. Start FastAPI Backend
    print(f"{YELLOW}⏳ Starting FastAPI backend on http://localhost:8000...{RESET}")
    backend_cmd = [
        py_bin,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "0.0.0.0",
        "--port",
        "8000",
        "--reload",
    ]
    backend_proc = subprocess.Popen(
        backend_cmd,
        cwd=ROOT_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    processes.append(backend_proc)
    threading.Thread(
        target=stream_logs,
        args=(backend_proc, "BACKEND", CYAN),
        daemon=True,
    ).start()

    # 2. Start Vite Frontend
    print(f"{YELLOW}⏳ Starting React Vite frontend on http://localhost:3000...{RESET}")
    frontend_cmd = ["npm", "run", "dev"]
    frontend_proc = subprocess.Popen(
        frontend_cmd,
        cwd=FRONTEND_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    processes.append(frontend_proc)
    threading.Thread(
        target=stream_logs,
        args=(frontend_proc, "FRONTEND", MAGENTA),
        daemon=True,
    ).start()

    # Wait for services to be ready
    print(f"\n{YELLOW}Checking service health...{RESET}")
    backend_ready = False
    frontend_ready = False

    for _ in range(30):
        if not backend_ready and check_health("http://localhost:8000/api/v1/health"):
            backend_ready = True
            print(f"{GREEN}✓ Backend is READY at http://localhost:8000{RESET}")
        if not frontend_ready and check_health("http://localhost:3000"):
            frontend_ready = True
            print(f"{GREEN}✓ Frontend is READY at http://localhost:3000{RESET}")
        if backend_ready and frontend_ready:
            break
        time.sleep(1)

    print(f"\n{GREEN}{BOLD}======================================================{RESET}")
    print(f"{GREEN}{BOLD}  🚀 DocMind.AI is now LIVE!                         {RESET}")
    print(f"{GREEN}{BOLD}  👉 Web App:       http://localhost:3000            {RESET}")
    print(f"{GREEN}{BOLD}  👉 Backend API:   http://localhost:8000            {RESET}")
    print(f"{GREEN}{BOLD}  👉 Swagger Docs:  http://localhost:8000/docs       {RESET}")
    print(f"{GREEN}{BOLD}======================================================{RESET}")
    print(f"{YELLOW}Press Ctrl+C to stop all servers.{RESET}\n")

    # Keep main thread alive
    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
