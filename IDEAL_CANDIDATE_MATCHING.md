# Ideal Candidate Matching System

This system allows you to find workers that match an ideal candidate profile by describing what you're looking for. It integrates with the vision pipeline to show actual recorded workflows and generated tasks.

## Features

### 1. Ideal Candidate Matching
- **Describe your ideal candidate**: Provide a description of the skills, experience, and work style you're looking for
- **Describe their workflow**: Explain what tasks they typically perform
- **Specify languages**: Select required programming languages
- **AI-powered matching**: Uses semantic similarity and language matching to find the best workers

### 2. Vision Pipeline Integration
- **Recorded workflows**: View actual recorded sessions showing how workers perform tasks
- **Generated tasks**: See task descriptions generated from vision analysis
- **Workflow visualization**: Browse through recorded frames and actions from expert sessions

### 3. Expert Profile Generation
- **Grok 4.1 powered**: Generate realistic expert profiles using Grok API
- **30 experts**: Create a diverse set of expert profiles with different specializations
- **Workflow data**: Each expert includes sample tasks and workflow descriptions

## Usage

### Generate Expert Profiles

First, generate 30 expert profiles using Grok:

```bash
# Make sure you have XAI_API_KEY or GROK_API_KEY set
export XAI_API_KEY="your-api-key"

# Generate experts
python generate_experts_with_grok.py
```

This creates `data/sample_pipeline.json` with 30 expert profiles.

### Find Workers Matching Ideal Candidate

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

3. **Navigate to Workers tab** and click **"Ideal Candidate"**

4. **Fill in the form**:
   - **Ideal Candidate Description**: e.g., "Senior Python developer with experience in data analysis and machine learning"
   - **Typical Workflow**: e.g., "Analyzes datasets, builds predictive models, writes clean Python code"
   - **Required Languages**: Select Python, JavaScript, etc.

5. **Click "Find Matching Workers"** to see ranked matches

### View Recorded Workflows

When viewing worker profiles:
- Click **"Recorded Workflows"** to see actual recorded sessions
- View task descriptions generated from vision pipeline analysis
- See frame counts and action counts for each workflow

## API Endpoints

### POST `/api/workers/match-ideal`

Match workers against an ideal candidate description.

**Request Body**:
```json
{
  "ideal_description": "Senior Python developer with ML experience",
  "ideal_workflow": "Builds predictive models and analyzes data",
  "ideal_languages": ["Python", "SQL"],
  "top_k": 10
}
```

**Response**:
```json
{
  "matches": [
    {
      "worker": {...},
      "similarity": 0.87,
      "language_match_score": 1.0,
      "match_score": 0.92
    }
  ],
  "total_matches": 15,
  "insights": "Grok AI insights about the matches..."
}
```

### GET `/api/workers/<worker_id>/workflows`

Get workflow details for a specific worker from vision pipeline.

**Response**:
```json
{
  "worker_id": "mbansal",
  "workflows": [
    {
      "trajectory_id": "traj_001",
      "task_description": "User filled out a contact form",
      "duration": 180.5,
      "num_actions": 12,
      "frames": ["data/session/frames/0001.png", ...],
      "actions": [...]
    }
  ],
  "sessions": [
    {
      "session": "mbansal_session_001",
      "frame_count": 115,
      "sample_frames": [...]
    }
  ],
  "total_workflows": 5
}
```

## How It Works

1. **Ideal Candidate Description**: You provide a text description of what you're looking for
2. **Semantic Matching**: The system creates an embedding of your description and compares it to worker embeddings
3. **Language Matching**: Checks which workers have the required programming languages
4. **Combined Score**: Combines semantic similarity (60%) and language match (40%)
5. **Workflow Integration**: Shows actual recorded workflows from the vision pipeline
6. **Grok Insights**: Uses Grok AI to provide insights about the matches

## Vision Pipeline Integration

The system integrates with the vision pipeline to show:
- **Recorded sessions**: Actual screenshots and actions captured while workers perform tasks
- **Task descriptions**: Natural language descriptions generated from vision analysis
- **Workflow patterns**: How workers actually spend their time
- **Performance metrics**: AHT, task counts, and efficiency trends

## Example Use Cases

1. **Hiring**: Find existing workers who match a job description
2. **Team Building**: Identify workers with similar skills and workflows
3. **Training**: Find experts who can mentor based on their recorded workflows
4. **Project Assignment**: Match workers to projects based on their actual work patterns

## Next Steps

- Record more sessions to build a richer database of worker workflows
- Process sessions through the vision pipeline to generate task descriptions
- Use ideal candidate matching to find the best workers for your needs
- Review recorded workflows to understand how experts actually work
