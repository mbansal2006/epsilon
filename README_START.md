# Quick Start Guide

## Starting the Application

### macOS/Linux

Simply run:
```bash
./start.sh
```

This will:
1. Check for Python, Node.js, and npm
2. Create/activate Python virtual environment
3. Install backend dependencies
4. Start the Flask backend server (port 5000)
5. Install frontend dependencies (if needed)
6. Start the Next.js frontend server (port 3001)

### Windows

Run in PowerShell:
```powershell
.\start.ps1
```

### Manual Start

If you prefer to start servers manually:

**Terminal 1 - Backend:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Accessing the Application

- **Frontend UI**: http://localhost:3001
- **Backend API**: http://localhost:5000

## Stopping the Application

Press `Ctrl+C` in the terminal running `start.sh` or `start.ps1`.

The script will automatically stop both servers.

## Viewing Logs

Logs are saved to:
- `backend.log` - Backend server logs
- `frontend.log` - Frontend server logs

View logs in real-time:
```bash
# Backend
tail -f backend.log

# Frontend
tail -f frontend.log
```

## Troubleshooting

### Port Already in Use

If port 5000 or 3000 is already in use:

**Backend (change port 5000):**
Edit `backend/app.py` and change:
```python
app.run(debug=True, port=5000)
```
to:
```python
app.run(debug=True, port=5001)  # or another port
```

**Frontend (change port 3001):**
Edit `frontend/package.json` and change the dev script:
```json
"dev": "next dev -p 3002"
```

### Python Dependencies Issues

If backend fails to start:
```bash
cd backend
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Node Dependencies Issues

If frontend fails to start:
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Missing Data Files

Make sure these files exist:
- `output/user_descriptions.json`
- `output/user_tasks.json`

If they don't exist, run your data processing scripts first to generate them.
