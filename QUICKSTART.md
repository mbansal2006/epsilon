# Quick Start Guide: Tracking Employee Activity

## Step 1: Install Dependencies

```bash
pip install openai pillow mss pynput tqdm
```

## Step 2: Set Up API Key

Get your Grok API key from https://x.ai/ and set it:

```bash
export GROK_API_KEY="your-grok-api-key-here"
```

Or add it to your `~/.bashrc` or `~/.zshrc`:
```bash
echo 'export GROK_API_KEY="your-grok-api-key-here"' >> ~/.zshrc
source ~/.zshrc
```

## Step 3: Set User ID (for each employee)

Each employee should set their unique user ID:

```bash
# For employee John Doe
export USER_ID="john_doe"

# For employee Jane Smith
export USER_ID="jane_smith"
```

Or set it per-session:
```bash
USER_ID="john_doe" python record.py
```

## Step 4: Record a Work Session

On the employee's computer, run:

```bash
python record.py
```

**What happens:**
- Starts capturing screenshots at 4 FPS
- Records all mouse clicks and keyboard input
- Saves to `data/{USER_ID}_session_001/`

**To stop:** Press `Ctrl+C`

**Output:**
```
Recording new session → data/john_doe_session_001
User: john_doe
Recording... press Ctrl+C to stop.
^C
Stopping recording...
Saved 1200 frames → data/john_doe_session_001/frames
Saved actions → data/john_doe_session_001/actions.json
Saved metadata → data/john_doe_session_001/metadata.json
```

## Step 5: Process the Session

After recording (or at end of day), process all sessions:

```bash
python process_sessions.py \
    --data_dir data \
    --output_dir output \
    --grok_api_key $GROK_API_KEY
```

**What happens:**
1. Aligns frames with actions (fast, local)
2. Calls Grok API to semanticize each action (~$0.015 per frame)
3. Groups actions into trajectories
4. Generates task descriptions (~$0.015 per trajectory)
5. Aggregates by user

**Time:** Depends on number of frames (can take 30min-2hrs for full day)

**Output:**
```
STEP 1: Aligning frames with actions
Found 5 sessions
Processing john_doe_session_001...
  Aligned 1200 frame-action pairs
...

STEP 2: Semanticizing actions with Grok Vision API
Processing 1200 new pairs
...

STEP 3: Grouping actions into trajectories
Created 45 trajectories

STEP 4: Generating task descriptions
...

STEP 5: Aggregating tasks by user
Aggregated tasks for 2 users
Total tasks: 87
  john_doe: 45 tasks, 3.2 hours
  jane_smith: 42 tasks, 2.8 hours
```

## Step 6: View Results

### View summary of all users:
```bash
python analyze_user_tasks.py --user_tasks_file output/user_tasks.json
```

### View detailed tasks for a specific user:
```bash
python analyze_user_tasks.py \
    --user_tasks_file output/user_tasks.json \
    --user_id john_doe
```

### Analyze common task patterns:
```bash
python analyze_user_tasks.py \
    --user_tasks_file output/user_tasks.json \
    --patterns
```

### View time distribution:
```bash
python analyze_user_tasks.py \
    --user_tasks_file output/user_tasks.json \
    --time_distribution
```

## Complete Workflow Example

```bash
# 1. Set up (one time)
export GROK_API_KEY="your-key"
export USER_ID="john_doe"

# 2. Start work session
python record.py
# ... work for 2 hours ...
# Press Ctrl+C when done

# 3. Process session (can run at end of day)
python process_sessions.py --data_dir data --output_dir output

# 4. View what John did
python analyze_user_tasks.py --user_id john_doe
```

## Running for Multiple Employees

### Option 1: Each employee runs on their own machine

Each employee:
1. Sets their `USER_ID`
2. Runs `python record.py` during work
3. Processes at end of day (or you collect data and process centrally)

### Option 2: Centralized processing

1. Employees record locally (or you collect screenshots/actions)
2. Copy all `data/` directories to one machine
3. Process all at once:
   ```bash
   python process_sessions.py --data_dir data --output_dir output
   ```

## Daily Workflow

**Morning:**
```bash
# Employee starts recording
export USER_ID="john_doe"
python record.py
```

**End of Day:**
```bash
# Process all sessions from today
python process_sessions.py --data_dir data --output_dir output

# View summary
python analyze_user_tasks.py
```

## Troubleshooting

### "Grok API key required"
```bash
# Check if set
echo $GROK_API_KEY

# Set it
export GROK_API_KEY="your-key"
```

### "Permission denied" errors
```bash
# On macOS, grant screen recording permission:
# System Settings → Privacy & Security → Screen Recording
# Enable for Terminal/Python
```

### Processing is slow
- Normal! Each frame needs API call (~2-3 seconds per frame)
- For 8-hour day (~11,520 frames), expect 6-9 hours of processing
- Can resume if interrupted (uses checkpointing)

### Want to test with small sample first?
```bash
# Process just one session
python process_sessions.py --data_dir data --output_dir output

# Or limit frames (modify process_sessions.py to add --max_samples flag)
```

## Output Files Explained

- `data/{USER_ID}_session_XXX/` - Raw recordings
- `output/aligned_pairs.jsonl` - Frames matched to actions
- `output/semanticized_actions.jsonl` - Actions with UI labels
- `output/trajectories.jsonl` - Grouped action sequences  
- `output/trajectories_with_tasks.jsonl` - Trajectories + descriptions
- `output/user_tasks.json` - **⭐ Main file** - Per-user summaries

## Next Steps

1. Test with a short 5-minute session first
2. Set up `USER_ID` for each employee
3. Run `record.py` during work hours
4. Process sessions at end of day
5. Use `analyze_user_tasks.py` to view results

See `WORKFLOW.md` for more detailed configuration options.
