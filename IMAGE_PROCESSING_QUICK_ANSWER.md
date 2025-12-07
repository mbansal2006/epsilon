# Quick Answer: How Many Images Get Processed?

## Current Pipeline

### Step 2: Semanticization (Action Labeling)
```
1 image per API call
Processed every 0.25 seconds (every frame at 4 FPS)

Example with 100 frames:
API Call 1: [frame 0]        ← 0.00s
API Call 2: [frame 1]        ← 0.25s later
API Call 3: [frame 2]        ← 0.25s later
API Call 4: [frame 3]        ← 0.25s later
...
API Call 100: [frame 99]     ← 24.75s later

Total: 100 API calls, 100 images
```

### Step 4: Task Description
```
3 images per API call
Images are far apart (start, middle, end of trajectory)

Example trajectory (30 seconds = 120 frames):
API Call 1: [frame 0, frame 60, frame 119]
           ↑ start  ↑ middle  ↑ end
           (0s)     (15s)     (30s)

Total: 1 API call, 3 images
```

## Answer to Your Questions

**Q: "Is it every 2 images together?"**
- ❌ No. Semanticization: 1 image per call. Task description: 3 images per call.

**Q: "Are we processing images 30 seconds apart?"**
- ❌ No. Semanticization: 0.25 seconds apart. Task description: Images in same call are 15-30 seconds apart (depends on trajectory length).

## The Numbers

For a **10-minute session** (2400 frames at 4 FPS):

| Step | API Calls | Images per Call | Total Images | Time Between Calls |
|------|-----------|----------------|--------------|-------------------|
| **Semanticization** | **2,400** | 1 | 2,400 | 0.25 seconds |
| **Task Description** | **~10-20** | 3 | ~30-60 | Depends on trajectories |

## The Problem

**Semanticization is VERY expensive:**
- 2,400 API calls for a 10-minute session
- Each call processes 1 image
- Images are 0.25 seconds apart (every frame)

**Task description is more efficient:**
- Only ~10-20 API calls
- Each call processes 3 images
- But images are far apart (start/middle/end)

## Improved Approach

**Skip semanticization for task descriptions:**
- Use metadata to identify boundaries (no API calls)
- Process chunks with 2 images (start + end)
- Much fewer API calls, better quality

For same 10-minute session:
- **~5-10 API calls** (instead of 2,400)
- **2 images per call** (start + end)
- **99% reduction** in API calls!
