# Alignment Explained: How Frames Connect to Actions

## The Problem

You have:
1. **Frames**: Screenshots saved every 0.25 seconds (4 FPS)
   - `0000.png` (time: 0.00s)
   - `0001.png` (time: 0.25s)
   - `0002.png` (time: 0.50s)
   - ...

2. **Actions**: Raw events with timestamps
   ```json
   [
     {"time": 1764524978.34, "x": 1017, "y": 740, "type": "click", "pressed": true},
     {"time": 1764524978.44, "x": 1017, "y": 740, "type": "release", "pressed": false},
     {"time": 1764524980.11, "x": 938, "y": 402, "type": "click", "pressed": true},
     ...
   ]
   ```

**Question**: Which action happened before which frame?

---

## What Alignment Does

Alignment connects each frame to the action that occurred **before** it.

### Step 1: Group Related Events

**Before grouping:**
```json
[
  {"time": 1764524978.34, "type": "click", "pressed": true, "x": 1017, "y": 740},
  {"time": 1764524978.44, "type": "release", "pressed": false, "x": 1017, "y": 740}
]
```

**After grouping:**
```json
{
  "type": "CLICK",
  "x": 1017,
  "y": 740,
  "timestamp": 1764524978.34,
  "duration": 0.10
}
```

**Why?** A click is actually two events (press + release). We group them into one semantic action.

### Step 2: Estimate Frame Timestamps

Frames don't have timestamps, so we estimate them:
- Session starts when first action occurs: `session_start = 1764524978.34`
- Frame 0000.png = session_start + (0 / 4) = `1764524978.34`
- Frame 0001.png = session_start + (1 / 4) = `1764524978.59`
- Frame 0002.png = session_start + (2 / 4) = `1764524978.84`

### Step 3: Match Frames to Actions

For each frame, find the most recent action that occurred **before** that frame's timestamp.

**Example:**
```
Actions:
  A1: time=1764524978.34 (CLICK at 1017, 740)
  A2: time=1764524980.11 (CLICK at 938, 402)
  A3: time=1764524980.21 (CLICK at 938, 390)

Frames:
  F0: time=1764524978.34 → matches A1 (most recent before F0)
  F1: time=1764524978.59 → matches A1 (A1 still most recent)
  F2: time=1764524978.84 → matches A1
  ...
  F7: time=1764524980.09 → matches A1 (A2 hasn't happened yet)
  F8: time=1764524980.34 → matches A2 (A2 is now most recent)
  F9: time=1764524980.59 → matches A3 (A3 is now most recent)
```

---

## Code Walkthrough

### 1. Group Click/Release Pairs

```python
def group_click_release_pairs(actions):
    grouped = []
    i = 0
    
    while i < len(actions):
        if action["type"] == "click" and action.get("pressed", True):
            # Find matching release
            for j in range(i + 1, min(i + 10, len(actions))):
                if next_action["type"] == "release":
                    # Create single CLICK action
                    grouped.append({
                        "type": "CLICK",
                        "x": click_x,
                        "y": click_y,
                        "timestamp": click_time
                    })
                    break
```

**What it does:**
- Finds `click` events
- Looks for matching `release` within 0.5 seconds
- Groups into single `CLICK` action

### 2. Group Key Sequences

```python
elif action["type"] == "key_press":
    typed_keys = []
    # Collect all key_press events until key_release
    while j < len(actions) and actions[j]["type"] in ["key_press", "key_release"]:
        if actions[j]["type"] == "key_press":
            typed_keys.append(actions[j]["key"])
        j += 1
    
    # Create TYPE action
    grouped.append({
        "type": "TYPE",
        "text": "".join(typed_keys),
        "timestamp": press_time
    })
```

**What it does:**
- Collects `key_press` events
- Groups into `TYPE` action with full text
- Example: `['h', 'e', 'l', 'l', 'o']` → `{"type": "TYPE", "text": "hello"}`

### 3. Align Frames with Actions

```python
def align_frames_with_actions(session_dir, fps=4.0):
    # Get session start time (first action)
    session_start_time = min(action["time"] for action in actions)
    
    for frame_idx, frame_path in enumerate(frame_files):
        # Estimate frame timestamp
        frame_time = session_start_time + (frame_idx / fps)
        
        # Find most recent action before this frame
        best_action = None
        for action in grouped_actions:
            if action["timestamp"] <= frame_time:
                best_action = action
            else:
                break
        
        # Create aligned pair
        aligned_pairs.append({
            "frame_path": frame_path,
            "raw_action": best_action
        })
```

**What it does:**
- Estimates each frame's timestamp
- Finds the most recent action that occurred before that frame
- Creates (frame, action) pairs

---

## Example Output

**Input (actions.json):**
```json
[
  {"time": 1764524978.34, "type": "click", "x": 1017, "y": 740, "pressed": true},
  {"time": 1764524978.44, "type": "release", "x": 1017, "y": 740, "pressed": false},
  {"time": 1764524980.11, "type": "click", "x": 938, "y": 402, "pressed": true},
  {"time": 1764524980.21, "type": "release", "x": 938, "y": 402, "pressed": false}
]
```

**Output (aligned pairs):**
```json
{
  "frame_path": "data/session_006/frames/0000.png",
  "frame_idx": 0,
  "raw_action": {
    "type": "CLICK",
    "x": 1017.75,
    "y": 740.55,
    "timestamp": 1764524978.34
  },
  "next_frame_path": "data/session_006/frames/0001.png"
}
```

---

## Why Alignment Matters

**Without alignment:**
- You have frames and actions separately
- No way to know which action corresponds to which frame
- Can't train a model to predict actions from frames

**With alignment:**
- Each frame is paired with the action that occurred before it
- You can train: "Given this frame, predict this action"
- This is what Qwen will learn from!

---

## Visual Example

```
Timeline:
0.00s  [Frame 0000] ──┐
0.25s  [Frame 0001]    │ Action A1 (CLICK at 1017, 740)
0.50s  [Frame 0002]    │ happened at 0.34s
0.75s  [Frame 0003] ──┘
1.00s  [Frame 0004]
...
2.00s  [Frame 0008] ──┐
2.25s  [Frame 0009]    │ Action A2 (CLICK at 938, 402)
                       │ happened at 2.11s
```

**Aligned pairs:**
- Frame 0000 → Action A1
- Frame 0001 → Action A1 (same action, still most recent)
- Frame 0002 → Action A1
- ...
- Frame 0008 → Action A2 (new action is now most recent)
- Frame 0009 → Action A2

---

## Key Points

1. **Grouping**: Combines related events (click+release → CLICK)
2. **Timestamp estimation**: Frames don't have timestamps, so we estimate from FPS
3. **Matching**: Each frame gets paired with the most recent action before it
4. **Result**: 5,723 aligned (frame, action) pairs ready for labeling

This alignment is the foundation - it tells us "for each screenshot, what action did the user perform?"
