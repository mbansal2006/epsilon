# Task Boundary Identification - Refined Prompt & Pipeline

## Overview

This document describes the refined approach for identifying task boundaries in user work sessions, optimized for video-like processing of large chunks (500+ frames at 4 FPS).

## Key Improvements

### 1. Video-Like Processing
- **Before**: Processed every frame individually
- **After**: Process chunks as video segments, using representative frame sampling
- **Benefit**: 99% reduction in API calls, faster processing

### 2. Appropriate Chunk Sizes
- **Before**: Tasks split on 30-second gaps (too granular)
- **After**: Tasks span 500+ frames (2+ minutes), representing complete workflows
- **Benefit**: More meaningful task boundaries aligned with actual work

### 3. Better Task Descriptions
- **Before**: "User clicked button, typed text, ran command"
- **After**: "User edited Dockerfile configuration and resolved build errors"
- **Benefit**: Descriptions suitable for work logs, focus on accomplishments

## Prompt Structure

The refined prompt (`task_boundary_prompt.md` and `task_boundary_prompt.py`) includes:

1. **Context**: Explains 4 FPS frame rate and video-like nature
2. **Session Overview**: Total groups, time span, duration, frame count
3. **Action Group Summary**: Chronological list with key metadata
4. **Task Boundary Criteria**: Clear rules for splitting tasks
5. **Task Description Guidelines**: How to write good descriptions
6. **Output Format**: Structured JSON with chunk definitions

## Usage

### Basic Usage

```python
from task_boundary_prompt import create_task_boundary_prompt

# Load action groups from session
action_groups = load_action_groups(session_dir)

# Create prompt
prompt = create_task_boundary_prompt(
    action_groups=action_groups,
    session_start_time=start_time,
    session_end_time=end_time,
    total_frames=len(frames)
)

# Call vision API with prompt
chunks = call_vision_api(prompt)
```

### With Representative Frame Sampling

```python
from task_boundary_prompt import create_representative_frames_prompt

# For each chunk, analyze with representative frames only
for chunk in chunks:
    prompt, frame_paths = create_representative_frames_prompt(
        chunk=chunk,
        frame_paths=all_frames,
        max_frames=5
    )
    
    # Only process 5 frames instead of 500+
    description = call_vision_api(frame_paths, prompt)
```

## Output Format

```json
{
  "chunks": [
    {
      "chunk_id": 1,
      "start_group_index": 0,
      "end_group_index": 15,
      "start_frame": "0000.png",
      "end_frame": "0015.png",
      "start_time": 1234567890.0,
      "end_time": 1234568100.0,
      "duration_minutes": 3.5,
      "frame_count": 840,
      "task_description": "User edited Dockerfile configuration and resolved build errors",
      "task_type": "file_editing",
      "key_context": [
        "Dockerfile visible in editor",
        "Terminal showing build commands",
        "Error messages resolved"
      ],
      "rationale": "Complete workflow: editing, building, fixing errors, successful build"
    }
  ],
  "summary": {
    "total_chunks": 1,
    "total_duration_minutes": 3.5,
    "average_chunk_size_frames": 840,
    "average_chunk_duration_minutes": 3.5
  }
}
```

## Task Description Examples

### Good Descriptions ✅
- "User edited Dockerfile configuration and resolved build errors"
- "User reviewed pull requests and approved changes"
- "User debugged authentication issue and updated API credentials"
- "User wrote documentation for new feature and committed changes"
- "User set up development environment and installed dependencies"

### Poor Descriptions ❌
- "User clicked buttons and typed text"
- "User interacted with UI elements"
- "User performed actions on screen"
- "User clicked at (100, 200), typed 'docker', clicked submit"

## Chunk Size Guidelines

- **Minimum**: 500 frames (~2 minutes)
- **Typical**: 1000-2000 frames (4-8 minutes)
- **Maximum**: 5000 frames (~20 minutes) before considering split

## Boundary Detection Criteria

Split into new task when:
1. **Application/Context Change**: Different app, major window/file change
2. **Natural Break**: Gap > 2 minutes with no activity
3. **Semantic Completion**: Task goal achieved, moving to new goal
4. **Major UI Transition**: Significant state change (form submit, page navigation)

## Implementation Recommendations

See `PIPELINE_IMPROVEMENTS.md` for detailed implementation plan:

1. **Two-stage processing**: Metadata-based preprocessing + minimal API calls
2. **Representative sampling**: 3-5 frames per chunk instead of all frames
3. **Chunk-level analysis**: Treat as video segments, not individual frames
4. **Accomplishment-focused descriptions**: What was done, not how

## Files

- `task_boundary_prompt.md`: Full prompt documentation
- `task_boundary_prompt.py`: Python implementation with helper functions
- `PIPELINE_IMPROVEMENTS.md`: Detailed implementation plan and improvements
- `TASK_BOUNDARY_REFINEMENT.md`: This summary document

## Next Steps

1. Integrate prompt into existing pipeline
2. Implement representative frame sampling
3. Test with real sessions
4. Compare outputs with current approach
5. Iterate based on results
