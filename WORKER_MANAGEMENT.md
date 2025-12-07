# Worker Management System

A frontend system for managing workers, tracking Average Handle Time (AHT), and matching workers by skills using vision model insights.

## Features

### 1. Worker Profiles
- **Automatic AHT Calculation**: AHT is calculated from actual session data and task completion times
- **Continual Improvement**: AHT becomes more accurate as more session data is collected
- **Task Lists**: View all tasks completed by each worker with durations and action counts
- **Skillset Descriptions**: Worker descriptions generated from vision model feeds with embeddings

### 2. Filtering & Matching
- **Language Filtering**: Filter workers by required programming languages
- **Task Count Filter**: Set minimum number of completed tasks
- **AHT Filter**: Set maximum acceptable Average Handle Time
- **Match Scoring**: Workers are scored based on language match, AHT, and task completion

### 3. Similarity Matching
- **Cosine Similarity**: Find workers with similar skillsets using embedding cosine similarity
- **Skillset Matching**: Match workers based on their work patterns and descriptions

## Backend API Endpoints

### GET `/api/workers`
Get all workers with their profiles, AHT, and task lists.

**Query Parameters:**
- `sort_by`: Sort by `aht` (default) or `tasks`

**Response:**
```json
{
  "workers": [
    {
      "user_id": "mbansal",
      "name": "mbansal",
      "description": "Works on User session with 73 frames.",
      "aht": 6.25,
      "num_sessions": 1,
      "num_tasks": 1,
      "total_duration": 6.25,
      "languages": ["Python", "JavaScript"],
      "tasks": [...],
      "last_updated": "aggregated_mbansal"
    }
  ],
  "total": 1
}
```

### GET `/api/workers/<worker_id>`
Get a specific worker's profile.

### POST `/api/workers/match`
Match workers based on criteria.

**Request Body:**
```json
{
  "languages": ["Python", "JavaScript"],
  "min_tasks": 1,
  "max_aht": 300,  // in seconds
  "top_k": 10
}
```

**Response:**
```json
{
  "matches": [
    {
      "worker": {...},
      "language_match_score": 1.0,
      "match_score": 0.95
    }
  ],
  "total_matches": 5
}
```

### POST `/api/workers/similar`
Find workers similar to a given worker using cosine similarity.

**Request Body:**
```json
{
  "worker_id": "mbansal",
  "top_k": 5
}
```

**Response:**
```json
{
  "target_worker": {...},
  "similar_workers": [
    {
      "worker": {...},
      "similarity": 0.87
    }
  ]
}
```

## AHT Calculation

Average Handle Time (AHT) is calculated as:

```
AHT = Total Task Duration / Number of Completed Tasks
```

- AHT is calculated from actual task durations in session data
- As more sessions are processed, AHT becomes more accurate
- AHT is displayed in seconds, minutes, or hours based on magnitude

## Data Sources

The system uses two main data files:

1. **`output/user_descriptions.json`**: Worker descriptions and embeddings generated from vision model feeds
2. **`output/user_tasks.json`**: Task lists with durations and metadata

## Frontend Components

### WorkerMatcher
Main component with two views:
- **Search & Filter**: Filter workers by languages, task count, and AHT
- **Similarity Matching**: Find similar workers using cosine similarity

### WorkerCard
Displays worker profile with:
- Worker information and description
- Skills/languages
- AHT with trend indicators (improving/declining/stable)
- Task count and session count
- Recent task list

### WorkerSimilarity
Component for finding similar workers based on embeddings.

## Usage

1. **Start the backend**:
   ```bash
   cd backend
   python app.py
   ```

2. **Start the frontend**:
   ```bash
   cd frontend
   npm run dev
   ```

3. **Navigate to Workers tab** in the frontend

4. **Filter workers** by:
   - Required programming languages
   - Minimum tasks completed
   - Maximum AHT

5. **Find similar workers** by selecting a worker and using similarity matching

## Future Enhancements

- Real-time AHT updates as new sessions are processed
- More sophisticated language extraction from descriptions
- Task type categorization
- Performance trends over time
- Worker comparison tools
