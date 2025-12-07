# Employee Activity Tracking Workflow

This system tracks what employees are doing by:
1. Recording screenshots and actions while they work
2. Using Grok Vision API to semanticize actions
3. Grouping actions into logical trajectories
4. Generating task descriptions for each trajectory
5. Aggregating tasks per user

## Quick Start

### 1. Set Up Environment

```bash
# Set Grok API key
export GROK_API_KEY="your-api-key-here"

# Set user ID for recording (optional, defaults to $USER)
export USER_ID="employee123"
```

### 2. Record a Session

```bash
# Start recording (press Ctrl+C to stop)
python record.py
```

This creates:
- `data/{USER_ID}_session_001/frames/` - Screenshots (4 FPS)
- `data/{USER_ID}_session_001/actions.json` - Raw mouse/keyboard events
- `data/{USER_ID}_session_001/metadata.json` - Session metadata

### 3. Process Sessions

```bash
# Process all sessions and generate task descriptions
python process_sessions.py \
    --data_dir data \
    --output_dir output \
    --grok_api_key $GROK_API_KEY
```

This runs the complete pipeline:
1. **Alignment**: Aligns frames with actions
2. **Semanticization**: Uses Grok Vision API to identify UI elements
3. **Trajectory Grouping**: Groups actions into logical sequences
4. **Task Description**: Generates descriptions like "User filled out a contact form"
5. **Aggregation**: Creates per-user task lists

### 4. Analyze Results

```bash
# View summary of all users
python analyze_user_tasks.py --user_tasks_file output/user_tasks.json

# View detailed tasks for a specific user
python analyze_user_tasks.py --user_id employee123

# Analyze common task patterns
python analyze_user_tasks.py --patterns

# View time distribution
python analyze_user_tasks.py --time_distribution
```

## Output Files

After processing, you'll have:

- `output/aligned_pairs.jsonl` - Frames aligned with raw actions
- `output/semanticized_actions.jsonl` - Actions with semantic labels
- `output/trajectories.jsonl` - Grouped action sequences
- `output/trajectories_with_tasks.jsonl` - Trajectories with task descriptions
- `output/user_tasks.json` - **Main file**: Per-user task summaries

## Example Output

`output/user_tasks.json`:
```json
{
  "users": {
    "employee123": {
      "user_id": "employee123",
      "num_tasks": 15,
      "total_duration_hours": 2.5,
      "tasks": [
        {
          "trajectory_id": "traj_000001",
          "task_description": "User filled out a contact form and submitted it",
          "duration": 180.5,
          "num_actions": 12,
          "start_time": 1234567890.0,
          "end_time": 1234568070.5
        },
        ...
      ]
    }
  }
}
```

## Pipeline Steps

### Step 1: Alignment (Fast)
Groups raw events (click+release → CLICK, key sequences → TYPE) and matches frames to actions.

### Step 2: Semanticization (API Calls)
For each frame-action pair, calls Grok Vision API to identify:
- What UI element was clicked/typed
- Bounding box coordinates
- Semantic role (submit_button, email_field, etc.)
- User intent (submit_form, enter_email, etc.)

**Cost**: ~$0.01-0.02 per frame (Grok Vision API pricing)

### Step 3: Trajectory Grouping (Fast)
Groups semanticized actions into logical sequences:
- Splits when gap > 30 seconds (configurable)
- Splits when intent changes dramatically (e.g., form → browsing)

### Step 4: Task Description (API Calls)
For each trajectory, calls Grok Vision API with representative screenshots to generate a natural language description.

**Cost**: ~$0.01-0.02 per trajectory

### Step 5: Aggregation (Fast)
Groups trajectories by user and creates summary statistics.

## Resuming Processing

The pipeline supports checkpointing and resume:

```bash
# If interrupted, rerun - it will skip already processed items
python process_sessions.py --data_dir data --output_dir output
```

## Configuration

### Trajectory Grouping

```bash
# Adjust gap threshold (default: 30 seconds)
python process_sessions.py --max_gap_seconds 60

# Adjust minimum trajectory length (default: 2 actions)
python process_sessions.py --min_trajectory_length 3
```

### Skipping Steps

```bash
# Skip alignment (if already done)
python process_sessions.py --skip_alignment

# Skip semanticization (if already done)
python process_sessions.py --skip_semanticization

# Skip grouping (if already done)
python process_sessions.py --skip_grouping

# Skip task descriptions (if already done)
python process_sessions.py --skip_task_descriptions
```

## Privacy & Security

- Screenshots are stored locally
- Only semanticized data (no screenshots) is sent to Grok API
- User IDs are configurable (defaults to system username)
- All data stored locally in `data/` and `output/` directories

## Cost Estimation

For a typical 8-hour workday:
- ~11,520 frames (4 FPS × 8 hours × 3600 seconds)
- ~100-200 trajectories (depending on activity)

**Semanticization**: 11,520 frames × $0.015 = **~$173**
**Task Descriptions**: 150 trajectories × $0.015 = **~$2.25**
**Total**: **~$175 per day per employee**

## Troubleshooting

### Grok API Errors
- Check API key: `echo $GROK_API_KEY`
- Check API quota/limits
- Retry failed items: pipeline automatically retries with exponential backoff

### Missing Frames
- Ensure frames directory exists
- Check file permissions
- Verify frame paths in aligned pairs

### Trajectory Grouping Issues
- Adjust `--max_gap_seconds` if trajectories are too long/short
- Adjust `--min_trajectory_length` to filter out noise
