# Pipeline Explanation & Granularity Problem

## Current Pipeline Flow

```
1. Alignment
   └─> Matches frames to actions (temporal alignment)

2. Semanticization ⚠️ PROBLEM SOURCE
   └─> Labels each action individually:
       - "clicked submit button"
       - "typed email address"
       - "clicked save"
   └─> Creates granular action-level descriptions

3. Trajectory Grouping
   └─> Groups actions into sequences
   └─> Splits on 30-second gaps (too granular!)
   └─> Results in many small trajectories

4. Task Description Generation ⚠️ PROBLEM SOURCE
   └─> Prompt lists individual actions:
       "Action 1: submit_form on 'Submit' (button)
        Action 2: enter_email on 'Email' (input_field)
        Action 3: click_link on 'Settings' (link)"
   └─> Model sees action list → generates action-level description
   └─> Output: "User clicked submit button, typed email, clicked settings link"
```

## The Problem: Why You Get Granular Descriptions

### Current Prompt Structure (from `grok_labeler.py`)

```python
def _create_trajectory_summary_prompt(self, trajectory):
    actions = trajectory.get("semantic_actions", [])
    
    # Builds action list:
    action_summary = []
    for i, action in enumerate(actions[:10]):
        action_desc = f"Action {i+1}: {intent} on '{element_text}' ({element_type})"
        # Example: "Action 1: submit_form on 'Submit' (button)"
    
    prompt = f"""Actions performed:
{chr(10).join(action_summary)}

Based on the screenshots and actions, provide a concise task description...
"""
```

**Problem**: The prompt explicitly lists individual actions, which biases the model to describe actions rather than accomplishments.

### Example Output (Current)

**Input**: List of 10 actions like "clicked button", "typed text", "clicked link"

**Output**: 
- ❌ "User clicked submit button, typed email address, clicked settings link, updated preferences, clicked save"
- ❌ "User performed actions: clicked button, typed text, clicked link"

**What we want**:
- ✅ "User filled out contact form and submitted it"
- ✅ "User updated account settings and saved changes"

## Root Causes

1. **Action-Level Semanticization**: Each action is labeled individually, creating granular data
2. **Small Trajectories**: 30-second gaps create many small fragments
3. **Action List in Prompt**: Prompt explicitly lists actions, biasing toward granular descriptions
4. **No Visual Context**: Prompt relies on action list, not visual progression

## The Solution: Chunk-Level Analysis

### New Approach

Instead of:
```
Actions → List → Description
```

Do:
```
Chunk (500+ frames) → Visual Analysis → Accomplishment Description
```

### Key Changes

1. **Skip Action Lists**: Don't list individual actions in the prompt
2. **Use Visual Progression**: Analyze start → end frame changes
3. **Focus on Accomplishments**: Prompt emphasizes "what was accomplished"
4. **Larger Chunks**: 500+ frames (2+ minutes) instead of 30-second fragments

### New Prompt Structure

```python
def create_chunk_description_prompt(chunk, start_frame, end_frame):
    prompt = f"""Analyze this work chunk from a user's session.

Chunk Overview:
- Duration: {chunk['duration_minutes']:.1f} minutes
- Frame range: {chunk['start_frame']} to {chunk['end_frame']}
- Total frames: {chunk['frame_count']}

Visual Progression:
- Start frame: Shows initial state
- End frame: Shows final state

Based on the visual changes between these frames, describe what the user accomplished in 1-2 sentences suitable for a work log.

Focus on:
- What was the goal?
- What was accomplished?
- What changed?

DO NOT list individual actions. Describe the high-level task.

Examples:
- "User edited Dockerfile configuration and resolved build errors"
- "User reviewed pull requests and approved changes"
- "User debugged authentication issue and updated API credentials"

Task description:"""
    
    return prompt, [start_frame, end_frame]
```

**Key Differences**:
- ✅ No action list
- ✅ Focus on visual progression (start → end)
- ✅ Emphasis on accomplishments
- ✅ Explicit instruction: "DO NOT list individual actions"

## Updated Pipeline

### Option 1: Skip Semanticization for Task Description (Recommended)

```
1. Alignment
   └─> Matches frames to actions

2. Coarse Boundary Detection (NEW)
   └─> Uses metadata (time gaps, frame transitions)
   └─> Identifies likely task boundaries
   └─> Creates chunks (500+ frames)

3. Task Description Generation (UPDATED)
   └─> Uses start + end frames only
   └─> Analyzes visual progression
   └─> Generates accomplishment-focused descriptions
   └─> NO action lists in prompt

4. Optional: Semanticization (if needed for other purposes)
   └─> Can still semanticize actions for detailed analysis
   └─> But NOT used for task descriptions
```

### Option 2: Use Semanticization Differently

If you want to keep semanticization:

```
1. Alignment
2. Semanticization (for context, not description)
3. Chunk Creation (500+ frames)
4. Task Description:
   └─> Use semantic intents as context (not action list)
   └─> Focus on visual frames
   └─> Prompt: "User's actions suggest [intent pattern]. Based on visual changes..."
```

## Implementation

### Updated `grok_labeler.py`

```python
def summarize_chunk(self, chunk: Dict[str, Any], max_retries: int = 3) -> str:
    """
    Generate task description for a chunk using visual progression.
    NO action lists - focuses on accomplishments.
    """
    frames = chunk.get("frames", [])
    if not frames:
        return "No frames in chunk"
    
    # Use only start and end frames
    start_frame = frames[0]
    end_frame = frames[-1]
    
    prompt = f"""Analyze this work chunk from a user's session.

Chunk Overview:
- Duration: {chunk.get('duration_minutes', 0):.1f} minutes
- Frame range: {chunk.get('start_frame', 'unknown')} to {chunk.get('end_frame', 'unknown')}
- Total frames: {len(frames)}

Visual Progression:
- Start frame: Initial state of the task
- End frame: Final state after task completion

Based on the visual changes between these frames, describe what the user accomplished in 1-2 sentences suitable for a work log.

Focus on:
- What was the goal?
- What was accomplished?
- What changed between start and end?

DO NOT list individual actions like "clicked button" or "typed text". 
Describe the high-level task and what was accomplished.

Examples:
- "User edited Dockerfile configuration and resolved build errors"
- "User reviewed pull requests and approved changes"
- "User debugged authentication issue and updated API credentials"
- "User wrote documentation for new feature and committed changes"

Avoid:
- "User clicked button, typed text, clicked link"
- "User performed actions on screen"
- Listing individual UI interactions

Task description:"""
    
    # Call API with 2 frames only
    return self._call_chunk_api([start_frame, end_frame], prompt)
```

## Comparison

### Current Output (Granular)
```
❌ "User clicked submit button, typed email address, clicked settings link, updated preferences, clicked save button"
❌ "User performed actions: clicked button, typed text, clicked link"
❌ "User interacted with form elements: clicked submit, entered email, clicked settings"
```

### New Output (Accomplishment-Focused)
```
✅ "User filled out contact form and submitted it"
✅ "User updated account settings and saved changes"
✅ "User edited Dockerfile configuration and resolved build errors"
✅ "User reviewed pull requests and approved changes"
```

## Key Takeaways

1. **Problem**: Current pipeline lists individual actions → granular descriptions
2. **Solution**: Use chunk-level visual analysis → accomplishment descriptions
3. **Change**: Remove action lists from prompts, focus on start→end visual progression
4. **Result**: High-level task descriptions suitable for work logs

## Next Steps

1. Update `grok_labeler.py` with new `summarize_chunk()` method
2. Update `process_sessions.py` to use chunk-based approach
3. Test with real sessions to verify descriptions are accomplishment-focused
4. Optionally: Keep semanticization for other purposes, but don't use for descriptions
