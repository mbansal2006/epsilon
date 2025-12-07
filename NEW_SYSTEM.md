# New System: Employee Activity Tracking with Grok Vision API

## Overview

The codebase has been refactored to use **Grok Vision API** for generating semanticized trajectory data and task descriptions. The goal is to understand what employees are doing during work hours.

## What Changed

### ✅ New Files Created

1. **`grok_labeler.py`** - Grok Vision API wrapper
   - `GrokLabeler` class for semanticizing actions
   - `label_action()` - Identifies UI elements from screenshots
   - `summarize_trajectory()` - Generates task descriptions

2. **`trajectory_grouper.py`** - Groups actions into logical sequences
   - `group_into_trajectories()` - Splits actions based on time gaps and intent changes
   - Configurable thresholds for trajectory boundaries

3. **`process_sessions.py`** - Main pipeline script
   - Orchestrates the complete workflow
   - Supports checkpointing and resume
   - Generates per-user task summaries

4. **`analyze_user_tasks.py`** - Analysis and reporting tool
   - View user summaries
   - Analyze task patterns
   - Time distribution analysis

5. **`WORKFLOW.md`** - Complete usage guide

### 🔄 Modified Files

1. **`record.py`** - Added user tracking
   - Now saves `USER_ID` in metadata
   - Creates user-specific session directories: `{USER_ID}_session_001/`
   - Saves `metadata.json` with user info

### ❌ No Longer Needed

- Training-related code (`training/`, `generation/generate_trajectories.py`) - Can be removed if not needed
- Qwen-specific code (`auto_labeling/qwen_labeler.py`, `auto_labeling/run_labeling.py`) - Replaced by Grok

## How It Works

```
┌─────────────────┐
│  record.py      │  Employee records screenshots + actions
│  (with USER_ID) │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ process_sessions │  Pipeline:
│      .py        │  1. Align frames ↔ actions
└────────┬────────┘  2. Semanticize with Grok API
         │           3. Group into trajectories
         ▼           4. Generate task descriptions
┌─────────────────┐  5. Aggregate by user
│  user_tasks.json │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│analyze_user_tasks│  View what employees are doing
│      .py        │
└─────────────────┘
```

## Key Features

1. **User Tracking**: Each session is tagged with `USER_ID`
2. **Semanticization**: Grok Vision API identifies UI elements and intents
3. **Trajectory Grouping**: Actions grouped into logical work sequences
4. **Task Descriptions**: Natural language summaries (e.g., "User filled out contact form")
5. **Per-User Aggregation**: See all tasks for each employee
6. **Checkpointing**: Resume processing if interrupted

## Quick Example

```bash
# 1. Set user ID
export USER_ID="john_doe"
export GROK_API_KEY="your-key"

# 2. Record work session
python record.py  # Press Ctrl+C when done

# 3. Process session
python process_sessions.py --data_dir data --output_dir output

# 4. View results
python analyze_user_tasks.py --user_id john_doe
```

## Output Structure

```
output/
├── aligned_pairs.jsonl              # Frames ↔ actions
├── semanticized_actions.jsonl        # Actions with UI element labels
├── trajectories.jsonl                # Grouped action sequences
├── trajectories_with_tasks.jsonl    # Trajectories + task descriptions
└── user_tasks.json                   # ⭐ Main output: per-user summaries
```

## Example Output

`user_tasks.json`:
```json
{
  "users": {
    "john_doe": {
      "user_id": "john_doe",
      "num_tasks": 12,
      "total_duration_hours": 3.2,
      "tasks": [
        {
          "task_description": "User filled out a contact form and submitted it",
          "duration": 180.5,
          "num_actions": 15
        },
        {
          "task_description": "User searched documentation and read an article",
          "duration": 420.0,
          "num_actions": 8
        }
      ]
    }
  }
}
```

## Cost Estimate

For an 8-hour workday:
- ~11,520 frames × $0.015 = **~$173** (semanticization)
- ~150 trajectories × $0.015 = **~$2.25** (task descriptions)
- **Total: ~$175/day per employee**

## Next Steps

1. **Test the pipeline** with a small session
2. **Set up user IDs** for each employee
3. **Configure Grok API** key
4. **Run on existing sessions** if you have recorded data
5. **Analyze results** to understand work patterns

See `WORKFLOW.md` for detailed usage instructions.
