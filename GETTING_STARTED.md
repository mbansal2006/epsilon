# Getting Started with Epsilon

A complete guide to start tracking UI interactions and generating semantic task descriptions using Grok Vision API.

## Prerequisites

- Python 3.8+
- Grok API key from [x.ai](https://x.ai/)
- macOS, Linux, or Windows (screen recording permissions required)

## Step 1: Install Dependencies

```bash
# Install required packages
pip install -r requirements.txt
```

**Key dependencies:**
- `xai-sdk` - For Grok API access
- `mss` - For screenshot capture
- `pynput` - For mouse/keyboard event capture
- `pillow` - For image processing
- `tqdm` - For progress bars

## Step 2: Set Up API Keys

Get your Grok API key from https://x.ai/ and set it as an environment variable:

```bash
# Set Grok API key
export GROK_API_KEY="your-grok-api-key-here"
```

**For permanent setup**, add to your shell config:
```bash
# For zsh (macOS default)
echo 'export GROK_API_KEY="your-grok-api-key-here"' >> ~/.zshrc
source ~/.zshrc

# For bash
echo 'export GROK_API_KEY="your-grok-api-key-here"' >> ~/.bashrc
source ~/.bashrc
```

**Optional:** Create a `.env` file in the project root:
```bash
GROK_API_KEY=your-grok-api-key-here
```

## Step 3: Set User ID (Optional)

If tracking multiple users, set a unique user ID:

```bash
export USER_ID="john_doe"
```

If not set, it defaults to your system username (`$USER`).

## Step 4: Record a Session

Start recording screenshots and user interactions:

```bash
python record.py
```

**What happens:**
- Captures screenshots at 4 FPS (every 0.25 seconds)
- Records all mouse clicks and keyboard input
- Saves to `data/{USER_ID}_session_001/`

**To stop:** Press `Ctrl+C`

**Output structure:**
```
data/
└── {USER_ID}_session_001/
    ├── frames/
    │   ├── 0000.png
    │   ├── 0001.png
    │   └── ...
    ├── actions.json          # Raw mouse/keyboard events
    └── metadata.json         # Session metadata
```

**Note:** On macOS, you may need to grant screen recording permissions:
- System Settings → Privacy & Security → Screen Recording
- Enable for Terminal/Python

## Step 5: Process the Session

Process recorded sessions to generate semantic task descriptions:

```bash
python process_sessions.py \
    --data_dir data \
    --output_dir output
```

**What the pipeline does:**

1. **Alignment** (fast, local)
   - Groups click+release pairs into CLICK actions
   - Groups key sequences into TYPE actions
   - Matches frames to actions by timestamp

2. **Semanticization** (API calls, ~$0.015 per frame)
   - Uses `grok-2-vision-1212` to identify UI elements
   - Extracts bounding boxes, roles, and intents
   - Output: `output/semanticized_actions.jsonl`

3. **Trajectory Grouping** (fast, local)
   - Groups actions into logical sequences
   - Splits on time gaps (>30s) or intent changes
   - Output: `output/trajectories.jsonl`

4. **Task Description** (API calls, ~$0.015 per trajectory)
   - Uses `grok-2-vision-1212` to generate descriptions
   - Output: `output/trajectories_with_tasks.jsonl`

5. **Aggregation** (fast, local)
   - Groups trajectories by user
   - Creates summary statistics
   - Output: `output/user_tasks.json` ⭐

**Processing time:** 
- ~2-3 seconds per frame for semanticization
- For an 8-hour day (~11,520 frames): ~6-9 hours
- Pipeline supports checkpointing - can resume if interrupted

**Cost estimate:**
- ~$0.015 per frame for semanticization
- ~$0.015 per trajectory for task descriptions
- 8-hour day: ~$175 per employee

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

### Analyze task patterns:
```bash
python analyze_user_tasks.py \
    --user_tasks_file output/user_tasks.json \
    --patterns
```

## Quick Test Run

Test with a short 5-minute session first:

```bash
# 1. Set API key
export GROK_API_KEY="your-key"

# 2. Record for 5 minutes
python record.py
# ... work for 5 minutes ...
# Press Ctrl+C

# 3. Process
python process_sessions.py --data_dir data --output_dir output

# 4. View results
python analyze_user_tasks.py --user_tasks_file output/user_tasks.json
```

## Alternative Scripts

### Generate Semantic Descriptions Only
If you already have aligned actions and just want descriptions:

```bash
python generate_semantic_descriptions.py \
    data/mahirbansal_session_001 \
    --model grok-2-vision-1212
```

### Generate Task Summary
Generate high-level task summary from descriptions:

```bash
python generate_task_summary.py \
    data/mahirbansal_session_001/descriptions.json \
    --model grok-4-1-fast-reasoning
```

## Configuration Options

### Process Sessions Options

```bash
python process_sessions.py \
    --data_dir data \
    --output_dir output \
    --grok_api_key $GROK_API_KEY \
    --max_gap_seconds 60 \          # Trajectory split threshold
    --min_trajectory_length 3 \     # Minimum actions per trajectory
    --skip_alignment \              # Skip if already aligned
    --skip_semanticization \        # Skip if already semanticized
    --skip_grouping \               # Skip if already grouped
    --skip_task_descriptions        # Skip if already generated
```

## Troubleshooting

### "Grok API key required"
```bash
# Check if set
echo $GROK_API_KEY

# Set it
export GROK_API_KEY="your-key"
```

### "Permission denied" (macOS)
- System Settings → Privacy & Security → Screen Recording
- Enable for Terminal/Python

### Processing is slow
- Normal! Each frame requires an API call (~2-3 seconds)
- Pipeline supports checkpointing - can resume if interrupted
- Consider processing overnight or in batches

### Module not found errors
```bash
# Reinstall dependencies
pip install -r requirements.txt
```

### API rate limits
- Grok API has rate limits
- Pipeline includes automatic retries with exponential backoff
- If hitting limits, add delays between requests

## Output Files Explained

```
output/
├── aligned_pairs.jsonl              # Frames matched to raw actions
├── semanticized_actions.jsonl        # Actions with UI element labels
├── trajectories.jsonl                # Grouped action sequences
├── trajectories_with_tasks.jsonl    # Trajectories + task descriptions
└── user_tasks.json                   # ⭐ Main file - Per-user summaries
```

## Models Used

- **`grok-2-vision-1212`**: Vision tasks (screenshot analysis, UI element identification)
- **`grok-4-1-fast-reasoning`**: Text/reasoning tasks (task summarization)

## Next Steps

1. ✅ Test with a short 5-minute session
2. ✅ Set up `USER_ID` for each employee/user
3. ✅ Run `record.py` during work hours
4. ✅ Process sessions at end of day
5. ✅ Use `analyze_user_tasks.py` to view results

## Additional Resources

- `QUICKSTART.md` - Quick reference guide
- `WORKFLOW.md` - Detailed workflow documentation
- `ALIGNMENT_EXPLAINED.md` - How frame-action alignment works
- `README.md` - Project overview

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the documentation files
3. Check API key and permissions
4. Verify dependencies are installed correctly
