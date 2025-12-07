#!/usr/bin/env python3
"""
Cross-platform startup script for Worker Management System
"""

import os
import sys
import subprocess
import time
import signal
import platform
from pathlib import Path

# Colors for terminal output
class Colors:
    GREEN = '\033[0;32m'
    BLUE = '\033[0;34m'
    YELLOW = '\033[1;33m'
    RED = '\033[0;31m'
    NC = '\033[0m'  # No Color

def print_colored(text, color):
    """Print colored text"""
    print(f"{color}{text}{Colors.NC}")

def check_command(cmd):
    """Check if a command is available"""
    try:
        subprocess.run([cmd, '--version'], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def run_command(cmd, cwd=None, background=False):
    """Run a command and return the process"""
    if isinstance(cmd, str):
        cmd = cmd.split()
    
    if background:
        if platform.system() == 'Windows':
            return subprocess.Popen(cmd, cwd=cwd, shell=True)
        else:
            return subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        return subprocess.run(cmd, cwd=cwd)

def main():
    script_dir = Path(__file__).parent.absolute()
    os.chdir(script_dir)
    
    print_colored("=" * 40, Colors.BLUE)
    print_colored("  Worker Management System Startup", Colors.BLUE)
    print_colored("=" * 40, Colors.BLUE)
    print()
    
    # Check dependencies
    print_colored("Checking dependencies...", Colors.YELLOW)
    
    if not check_command('python3') and not check_command('python'):
        print_colored("Error: Python is not installed", Colors.RED)
        sys.exit(1)
    
    python_cmd = 'python3' if check_command('python3') else 'python'
    
    if not check_command('node'):
        print_colored("Error: Node.js is not installed", Colors.RED)
        sys.exit(1)
    
    if not check_command('npm'):
        print_colored("Error: npm is not installed", Colors.RED)
        sys.exit(1)
    
    processes = []
    
    def cleanup():
        """Cleanup function to stop all processes"""
        print()
        print_colored("Shutting down servers...", Colors.YELLOW)
        for proc in processes:
            try:
                if platform.system() == 'Windows':
                    proc.terminate()
                else:
                    proc.send_signal(signal.SIGTERM)
                proc.wait(timeout=5)
            except:
                try:
                    proc.kill()
                except:
                    pass
        print_colored("All servers stopped", Colors.GREEN)
    
    # Register cleanup handler
    signal.signal(signal.SIGINT, lambda s, f: cleanup())
    signal.signal(signal.SIGTERM, lambda s, f: cleanup())
    
    # Setup backend
    print_colored("Setting up backend...", Colors.YELLOW)
    backend_dir = script_dir / 'backend'
    
    if not (backend_dir / 'app.py').exists():
        print_colored("Error: backend/app.py not found", Colors.RED)
        sys.exit(1)
    
    # Create virtual environment if it doesn't exist
    venv_dir = backend_dir / 'venv'
    if not venv_dir.exists():
        print_colored("Creating Python virtual environment...", Colors.YELLOW)
        run_command([python_cmd, '-m', 'venv', 'venv'], cwd=backend_dir)
    
    # Determine activation script
    if platform.system() == 'Windows':
        activate_script = venv_dir / 'Scripts' / 'activate.bat'
        pip_cmd = [str(venv_dir / 'Scripts' / 'python.exe'), '-m', 'pip']
        python_venv = str(venv_dir / 'Scripts' / 'python.exe')
    else:
        activate_script = venv_dir / 'bin' / 'activate'
        pip_cmd = [str(venv_dir / 'bin' / 'pip')]
        python_venv = str(venv_dir / 'bin' / 'python')
    
    # Install backend dependencies
    print_colored("Installing backend dependencies...", Colors.YELLOW)
    requirements_file = backend_dir / 'requirements.txt'
    if requirements_file.exists():
        run_command(pip_cmd + ['install', '-q', '-r', str(requirements_file)])
    
    # Start backend
    print_colored("Starting backend server on http://localhost:5001...", Colors.GREEN)
    backend_log = script_dir / 'backend.log'
    with open(backend_log, 'w') as log_file:
        backend_proc = subprocess.Popen(
            [python_venv, 'app.py'],
            cwd=backend_dir,
            stdout=log_file,
            stderr=subprocess.STDOUT
        )
    processes.append(backend_proc)
    time.sleep(2)
    
    if backend_proc.poll() is not None:
        print_colored("Error: Backend server failed to start. Check backend.log", Colors.RED)
        cleanup()
        sys.exit(1)
    
    print_colored(f"Backend server started (PID: {backend_proc.pid})", Colors.GREEN)
    print()
    
    # Setup frontend
    print_colored("Setting up frontend...", Colors.YELLOW)
    frontend_dir = script_dir / 'frontend'
    
    if not (frontend_dir / 'package.json').exists():
        print_colored("Error: frontend/package.json not found", Colors.RED)
        cleanup()
        sys.exit(1)
    
    # Install frontend dependencies if needed
    if not (frontend_dir / 'node_modules').exists():
        print_colored("Installing frontend dependencies (this may take a minute)...", Colors.YELLOW)
        run_command(['npm', 'install'], cwd=frontend_dir)
    
    # Start frontend
    print_colored("Starting frontend server on http://localhost:3002...", Colors.GREEN)
    frontend_log = script_dir / 'frontend.log'
    with open(frontend_log, 'w') as log_file:
        frontend_proc = subprocess.Popen(
            ['npm', 'run', 'dev'],
            cwd=frontend_dir,
            stdout=log_file,
            stderr=subprocess.STDOUT
        )
    processes.append(frontend_proc)
    time.sleep(3)
    
    if frontend_proc.poll() is not None:
        print_colored("Error: Frontend server failed to start. Check frontend.log", Colors.RED)
        cleanup()
        sys.exit(1)
    
    print_colored(f"Frontend server started (PID: {frontend_proc.pid})", Colors.GREEN)
    print()
    
    # Display status
    print_colored("=" * 40, Colors.BLUE)
    print_colored("✓ Both servers are running!", Colors.GREEN)
    print_colored("=" * 40, Colors.BLUE)
    print()
    print_colored("Backend API:  http://localhost:5001", Colors.YELLOW)
    print_colored("Frontend UI:  http://localhost:3002", Colors.YELLOW)
    print()
    print_colored("Logs:", Colors.YELLOW)
    print(f"  Backend:  tail -f {backend_log}")
    print(f"  Frontend: tail -f {frontend_log}")
    print()
    print_colored("Press Ctrl+C to stop both servers", Colors.YELLOW)
    print()
    
    # Wait for processes
    try:
        while True:
            time.sleep(1)
            # Check if processes are still running
            for proc in processes:
                if proc.poll() is not None:
                    print_colored(f"Process {proc.pid} exited unexpectedly", Colors.RED)
                    cleanup()
                    sys.exit(1)
    except KeyboardInterrupt:
        cleanup()

if __name__ == '__main__':
    main()
