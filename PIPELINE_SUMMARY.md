# Pipeline Summary: Current vs Improved

## Current Pipeline (Produces Granular Descriptions)

```
┌─────────────────┐
│ 1. Alignment     │ Frames ↔ Actions matched
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 2. Semanticize  │ ⚠️ Labels each action individually
│    Actions       │    "clicked button", "typed text"
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 3. Group into    │ ⚠️ Splits on 30-second gaps
│    Trajectories  │    Creates many small fragments
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 4. Generate      │ ⚠️ Prompt lists individual actions:
│    Description   │    "Action 1: clicked button
│                   │     Action 2: typed text
│                   │     Action 3: clicked link"
└────────┬────────┘
         │
         ▼
    ❌ OUTPUT: "User clicked button, typed text, clicked link"
```

## Improved Pipeline (Produces Accomplishment Descriptions)

```
┌─────────────────┐
│ 1. Alignment     │ Frames ↔ Actions matched
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 2. Coarse        │ ✅ Uses metadata (time gaps, frame transitions)
│    Boundary      │    Identifies likely task boundaries
│    Detection     │    Creates chunks (500+ frames, 2+ minutes)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 3. Chunk-Level   │ ✅ Analyzes visual progression:
│    Description   │    Start frame → End frame
│                  │    Focuses on "what changed"
│                  │    NO action lists in prompt
└────────┬────────┘
         │
         ▼
    ✅ OUTPUT: "User edited Dockerfile and fixed build errors"
```

## Key Differences

| Aspect | Current | Improved |
|--------|---------|----------|
| **Chunk Size** | 30-second gaps (small) | 500+ frames (2+ minutes) |
| **Prompt Content** | Lists individual actions | Focuses on visual progression |
| **Input** | Action list + 3 frames | Start + End frames only |
| **Output Style** | "User clicked X, typed Y" | "User accomplished Z" |
| **Granularity** | Action-level | Task-level |

## Why Current Approach Fails

1. **Action List Bias**: Prompt explicitly lists actions → model describes actions
2. **Small Chunks**: 30-second gaps create fragments, not complete tasks
3. **No Visual Context**: Relies on action list, not visual changes
4. **Granular Data**: Semanticization creates granular labels

## Why Improved Approach Works

1. **Visual Focus**: Analyzes start → end frame changes
2. **No Action Lists**: Prompt emphasizes accomplishments, not actions
3. **Large Chunks**: 500+ frames represent complete workflows
4. **Accomplishment-Focused**: Describes what was done, not how

## Example Comparison

### Input: User fills out contact form

**Current Pipeline Output**:
```
❌ "User clicked name field, typed 'John Doe', clicked email field, 
    typed 'john@example.com', clicked submit button"
```

**Improved Pipeline Output**:
```
✅ "User filled out contact form and submitted it"
```

### Input: User edits Dockerfile and fixes build

**Current Pipeline Output**:
```
❌ "User clicked file, typed text, ran terminal command, clicked button, 
    viewed errors, typed more text, ran command again"
```

**Improved Pipeline Output**:
```
✅ "User edited Dockerfile configuration and resolved build errors"
```

## Implementation Steps

1. **Update `grok_labeler.py`**:
   - Add `summarize_chunk()` method (from `grok_labeler_improved.py`)
   - Remove action lists from prompts
   - Focus on visual progression

2. **Update `process_sessions.py`**:
   - Add coarse boundary detection step
   - Create chunks (500+ frames) instead of small trajectories
   - Use chunk-level description generation

3. **Update `trajectory_grouper.py`**:
   - Increase `max_gap_seconds` to 120 (2 minutes)
   - Increase `min_trajectory_length` to account for larger chunks

4. **Test**:
   - Run on sample sessions
   - Verify descriptions are accomplishment-focused
   - Adjust prompts if needed

## Files to Update

- ✅ `grok_labeler_improved.py` - New improved implementation (created)
- ⚠️ `grok_labeler.py` - Update `summarize_trajectory()` method
- ⚠️ `process_sessions.py` - Add chunk-based processing
- ⚠️ `trajectory_grouper.py` - Adjust grouping parameters

## Quick Fix (Minimal Changes)

If you want a quick fix without major refactoring:

1. Update `_create_trajectory_summary_prompt()` in `grok_labeler.py`:
   - Remove action list
   - Add visual progression focus
   - Emphasize accomplishments

2. Increase trajectory grouping parameters:
   - `max_gap_seconds = 120` (2 minutes instead of 30 seconds)
   - `min_trajectory_length = 10` (more actions per trajectory)

This will help, but full chunk-based approach is better.
