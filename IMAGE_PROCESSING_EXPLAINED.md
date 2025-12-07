# Image Processing: How Many Images & When?

## Current Pipeline: Two Different Processing Modes

### Step 2: Semanticization (Action Labeling)

**How many images per API call?**
- **1 image per API call** ✅

**Time gap between API calls?**
- **0.25 seconds** (4 FPS - every frame)
- Images are processed sequentially, one at a time

**Example:**
```
Frame 0000.png → API call #1 (1 image)
Frame 0001.png → API call #2 (1 image)  [0.25s later]
Frame 0002.png → API call #3 (1 image)  [0.25s later]
Frame 0003.png → API call #4 (1 image)  [0.25s later]
...
```

**Code location:** `process_sessions.py` → `semanticize_actions()`
```python
for pair in pairs_to_process:
    semantic_action = labeler.label_action(frame_path, raw_action)
    # ↑ This calls API with 1 image
```

**Total API calls:** 
- If you have 1000 frames = **1000 API calls** (1 image each)
- If you have 5000 frames = **5000 API calls** (1 image each)

---

### Step 4: Task Description Generation

**How many images per API call?**
- **3 images per API call** ✅

**Time gap between images in the SAME API call?**
- Depends on trajectory length
- If trajectory is 30 seconds (120 frames):
  - Image 1: Start frame (frame 0)
  - Image 2: Middle frame (frame 60) → **15 seconds later**
  - Image 3: End frame (frame 119) → **30 seconds from start**

**Time gap between API calls?**
- Depends on how many trajectories you have
- Each trajectory gets 1 API call with 3 images

**Example:**
```
Trajectory 1 (30 seconds, 120 frames):
  API call #1: [frame 0, frame 60, frame 119]  ← 3 images, 15s apart

Trajectory 2 (45 seconds, 180 frames):
  API call #2: [frame 120, frame 210, frame 299]  ← 3 images, 22.5s apart

Trajectory 3 (20 seconds, 80 frames):
  API call #3: [frame 300, frame 340, frame 379]  ← 3 images, 10s apart
```

**Code location:** `grok_labeler.py` → `summarize_trajectory()`
```python
representative_frames = [frames[0], frames[len(frames)//2], frames[-1]]
# ↑ Selects 3 frames: start, middle, end

# Then sends all 3 in ONE API call:
content = []
for frame_path in representative_frames:
    content.append({"type": "image_url", ...})  # 3 images total
```

**Total API calls:**
- If you have 10 trajectories = **10 API calls** (3 images each = 30 images total)
- Much fewer than semanticization step!

---

## Summary Table

| Step | Images per API Call | Time Gap Between Images | Time Gap Between API Calls | Total API Calls (1000 frames) |
|------|-------------------|------------------------|---------------------------|-------------------------------|
| **Semanticization** | 1 | N/A (single image) | 0.25 seconds | **1000 calls** |
| **Task Description** | 3 | ~15-30 seconds (depends on trajectory) | Depends on # trajectories | **~5-10 calls** |

---

## Visual Timeline Example

Let's say you have a 2-minute session (480 frames at 4 FPS):

### Semanticization Step:
```
Time:  0.00s    0.25s    0.50s    0.75s    ...    120.00s
Frame: 0000 →   0001 →   0002 →   0003 →   ...    → 0479
API:   Call1    Call2    Call3    Call4    ...    Call480
       (1 img)  (1 img)  (1 img)  (1 img)         (1 img)
```

**Result:** 480 API calls, each with 1 image

### Task Description Step:
```
Trajectory 1 (30s, 120 frames):
  API Call 1: [frame 0, frame 60, frame 119]
              ↑ start    ↑ middle   ↑ end
              (0s)       (15s)      (30s)

Trajectory 2 (45s, 180 frames):
  API Call 2: [frame 120, frame 210, frame 299]
              ↑ start     ↑ middle    ↑ end
              (30s)       (52.5s)     (75s)

... etc
```

**Result:** ~4-8 API calls, each with 3 images

---

## Key Insights

1. **Semanticization processes EVERY frame individually**
   - 1 image per call
   - Sequential processing (0.25s apart)
   - **Very expensive** if you have many frames

2. **Task description processes TRAJECTORIES**
   - 3 images per call (start, middle, end)
   - Images are far apart (seconds/minutes)
   - **Much cheaper** (fewer API calls)

3. **The "30 seconds apart" you're thinking of**
   - This is the **trajectory grouping** threshold
   - Trajectories split on gaps > 30 seconds
   - But images WITHIN a trajectory can be seconds/minutes apart

---

## Improved Approach (What We Should Do)

Instead of processing every frame individually:

### Option 1: Skip Semanticization for Task Description
```
1. Alignment (no API calls)
2. Coarse boundary detection (no API calls - uses metadata)
3. Task description: 2 images per chunk (start + end)
   - Much fewer API calls
   - Better quality (no context loss)
```

### Option 2: Batch Semanticization (if needed)
```
Process multiple frames together:
- Group frames into batches of 10-20
- Process batch with 1 API call
- Reduces API calls by 10-20x
```

---

## Answer to Your Question

**"Are we processing images 30 seconds apart?"**

**No** - it depends on which step:

- **Semanticization**: Images processed **0.25 seconds apart** (every frame)
- **Task Description**: Images in same API call are **15-30+ seconds apart** (start/middle/end of trajectory)

**"Is it every 2 images together?"**

**No** - it's:
- **1 image per call** in semanticization
- **3 images per call** in task description

The improved approach would be:
- **2 images per call** (start + end) for task descriptions
- **Skip semanticization** for task descriptions (use metadata instead)
