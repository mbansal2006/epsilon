# PowerShell script for Windows users

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Worker Management System Startup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Get the directory where the script is located
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $SCRIPT_DIR

# Check if Python is available
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Python is not installed" -ForegroundColor Red
    exit 1
}

# Check if Node.js is available
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Node.js is not installed" -ForegroundColor Red
    exit 1
}

# Check if npm is available
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "Error: npm is not installed" -ForegroundColor Red
    exit 1
}

# Function to cleanup background processes
function Cleanup {
    Write-Host ""
    Write-Host "Shutting down servers..." -ForegroundColor Yellow
    if ($backendProcess) {
        Stop-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
        Write-Host "Backend server stopped" -ForegroundColor Green
    }
    if ($frontendProcess) {
        Stop-Process -Id $frontendProcess.Id -ErrorAction SilentlyContinue
        Write-Host "Frontend server stopped" -ForegroundColor Green
    }
}

# Set up cleanup on script exit
Register-EngineEvent PowerShell.Exiting -Action { Cleanup } | Out-Null

# Check backend dependencies
Write-Host "Checking backend dependencies..." -ForegroundColor Yellow
Set-Location backend

if (-not (Test-Path "requirements.txt")) {
    Write-Host "Error: backend/requirements.txt not found" -ForegroundColor Red
    exit 1
}

# Check if virtual environment exists, create if not
if (-not (Test-Path "venv")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
& .\venv\Scripts\Activate.ps1

# Install/update dependencies
Write-Host "Installing backend dependencies..." -ForegroundColor Yellow
pip install -q -r requirements.txt

# Check if Flask app exists
if (-not (Test-Path "app.py")) {
    Write-Host "Error: backend/app.py not found" -ForegroundColor Red
    exit 1
}

# Start backend server
Write-Host "Starting backend server on http://localhost:5000..." -ForegroundColor Green
$backendProcess = Start-Process python -ArgumentList "app.py" -PassThru -NoNewWindow -RedirectStandardOutput "..\backend.log" -RedirectStandardError "..\backend_error.log"

# Wait a moment for backend to start
Start-Sleep -Seconds 2

# Check if backend started successfully
if ($backendProcess.HasExited) {
    Write-Host "Error: Backend server failed to start. Check backend.log for details." -ForegroundColor Red
    exit 1
}

Write-Host "Backend server started (PID: $($backendProcess.Id))" -ForegroundColor Green
Write-Host ""

# Check frontend dependencies
Write-Host "Checking frontend dependencies..." -ForegroundColor Yellow
Set-Location ..\frontend

if (-not (Test-Path "package.json")) {
    Write-Host "Error: frontend/package.json not found" -ForegroundColor Red
    exit 1
}

# Install frontend dependencies if node_modules doesn't exist
if (-not (Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies (this may take a minute)..." -ForegroundColor Yellow
    npm install
}

# Start frontend server
Write-Host "Starting frontend server on http://localhost:3002..." -ForegroundColor Green
$frontendProcess = Start-Process npm -ArgumentList "run", "dev" -PassThru -NoNewWindow -RedirectStandardOutput "..\frontend.log" -RedirectStandardError "..\frontend_error.log"

# Wait a moment for frontend to start
Start-Sleep -Seconds 3

# Check if frontend started successfully
if ($frontendProcess.HasExited) {
    Write-Host "Error: Frontend server failed to start. Check frontend.log for details." -ForegroundColor Red
    Stop-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
    exit 1
}

Write-Host "Frontend server started (PID: $($frontendProcess.Id))" -ForegroundColor Green
Write-Host ""

# Display status
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "✓ Both servers are running!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Backend API:  http://localhost:5000" -ForegroundColor Yellow
Write-Host "Frontend UI:  http://localhost:3002" -ForegroundColor Yellow
Write-Host ""
Write-Host "Logs:" -ForegroundColor Yellow
Write-Host "  Backend:  Get-Content backend.log -Wait" -ForegroundColor Gray
Write-Host "  Frontend: Get-Content frontend.log -Wait" -ForegroundColor Gray
Write-Host ""
Write-Host "Press Ctrl+C to stop both servers" -ForegroundColor Yellow
Write-Host ""

# Wait for processes
try {
    Wait-Process -Id $backendProcess.Id, $frontendProcess.Id
} catch {
    Cleanup
}
