# Recording Interface Integration

The recording interface has been integrated into the frontend, allowing users to record sessions, process them, and update expert embeddings through a simple web interface.

## Features

1. **User Input**: Enter a user name to start recording
2. **Recording**: Start/stop recording sessions with a simple button interface
3. **Automatic Processing**: After stopping recording, the system automatically:
   - Analyzes images for relevance (motion detection)
   - Generates semantic descriptions using vision + LLMs
   - Runs the full processing pipeline (alignment, trajectories, task descriptions)
   - Updates or creates expert embeddings

## Frontend Component

The recording interface is available as a new tab in the main application:

- **Location**: `frontend/components/RecordingInterface.tsx`
- **Tab Name**: "Recording" (with Video icon)
- **Features**:
  - User name input field
  - Start/Stop recording buttons
  - Real-time status display with progress bar
  - Processing pipeline visualization
  - Session history with reprocess option

## Backend API Endpoints

New endpoints added to `backend/app.py`:

### `POST /api/recording/start`
Start recording a new session for a user.

**Request:**
```json
{
  "user_id": "john_doe"
}
```

**Response:**
```json
{
  "status": "recording",
  "session_dir": "data/john_doe_session_001",
  "message": "Recording started",
  "pid": 12345
}
```

### `POST /api/recording/stop`
Stop recording and return the session directory.

**Request:**
```json
{
  "user_id": "john_doe"
}
```

**Response:**
```json
{
  "status": "stopped",
  "session_dir": "data/john_doe_session_001",
  "message": "Recording stopped"
}
```

### `POST /api/recording/process-images`
Process images to determine relevance and generate semantic descriptions.

**Request:**
```json
{
  "session_dir": "data/john_doe_session_001",
  "user_id": "john_doe"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Images processed successfully"
}
```

### `POST /api/recording/process-pipeline`
Run the full processing pipeline (alignment, trajectories, tasks).

**Request:**
```json
{
  "session_dir": "data/john_doe_session_001",
  "user_id": "john_doe"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Pipeline processed successfully"
}
```

### `POST /api/recording/update-embedding`
Update or create expert embedding for the user.

**Request:**
```json
{
  "session_dir": "data/john_doe_session_001",
  "user_id": "john_doe"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Embedding updated successfully",
  "user_data": {
    "user_id": "john_doe",
    "description": "Works on Python development.",
    "embedding": [...],
    "num_sessions": 1,
    "last_updated": "john_doe_session_001"
  }
}
```

### `GET /api/recording/sessions`
Get list of recent recording sessions.

**Response:**
```json
{
  "sessions": [
    {
      "session_dir": "data/john_doe_session_001",
      "user_id": "john_doe",
      "timestamp": 1234567890.123
    }
  ]
}
```

## Usage

1. **Start the Backend**:
   ```bash
   cd backend
   python app.py
   ```

2. **Start the Frontend**:
   ```bash
   cd frontend
   npm run dev
   ```

3. **Access the Recording Interface**:
   - Open the application in your browser
   - Click on the "Recording" tab
   - Enter a user name
   - Click "Start Recording"
   - Perform your work (the system will record screenshots and actions)
   - Click "Stop Recording & Process" when done
   - The system will automatically process everything

## Processing Pipeline

When you stop recording, the system automatically runs:

1. **Image Analysis** (Step 1):
   - Detects motion checkpoints to identify relevant frames
   - Uses `motion_velocity_detector.py` to flag important frames

2. **Semantic Description Generation** (Step 2):
   - Processes flagged frames with Grok Vision API
   - Generates natural language descriptions of user actions
   - Uses `generate_semantic_descriptions.py`

3. **Full Pipeline Processing** (Step 3):
   - Aligns frames with actions
   - Generates frame descriptions
   - Groups into trajectories
   - Generates task descriptions
   - Uses `process_sessions.py`

4. **Embedding Update** (Step 4):
   - Updates or creates user description
   - Generates embedding using OpenAI API
   - Uses `user_description_manager.py`

## Requirements

- Python backend dependencies (see `requirements.txt`)
- Node.js and npm for frontend
- Environment variables:
  - `GROK_API_KEY` or `XAI_API_KEY` (for vision processing)
  - `OPENAI_API_KEY` (for embeddings)

## Notes

- Recording runs as a subprocess, so it captures the entire screen
- The recording process can be stopped gracefully with SIGINT
- Session history shows the last 20 sessions
- You can reprocess existing sessions from the session history
- All processing happens asynchronously and shows progress in the UI
