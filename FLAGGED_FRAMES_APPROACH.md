# Flagged Frames Approach: Best of Both Worlds

## Overview

**Hybrid approach**: Record at 4 FPS (complete coverage) + Flag meaningful frames (selective processing)

This gives us:
- ✅ Complete temporal coverage (don't miss anything)
- ✅ Selective processing (only meaningful frames)
- ✅ 80-90% cost reduction
- ✅ Flexibility (can reprocess different frames later)

---

## How It Works

### Recording Phase

1. **Record at 4 FPS** (every 0.25 seconds)
   - Captures all frames for complete coverage
   - Frames stored: `frames/0000.png`, `frames/0001.png`, etc.

2. **Flag meaningful frames** based on context changes:
   - Action type transitions (typing → scrolling)
   - Significant actions (clicks, navigation)
   - Sampling (every Nth keystroke/scroll)
   - Time fallback (every 5 seconds max)

3. **Save frame flags** to `frame_flags.json`:
   ```json
   {
     "flagged_frame_ids": [0, 5, 12, 25, 38, ...],
     "total_frames": 2400,
     "flagged_count": 300,
     "flag_percentage": 12.5
   }
   ```

### Processing Phase

1. **Load frame flags** from `frame_flags.json`
2. **Filter aligned pairs** to only flagged frames
3. **Process only flagged frames** with vision API
4. **Result**: 80-90% fewer API calls

---

## Example

### Recording Session (10 minutes)

```
Frames captured: 2,400 (4 FPS × 10 min × 60 sec)
Flagged frames: 300 (12.5%)
```

**Frame flags:**
```json
{
  "flagged_frame_ids": [0, 5, 12, 25, 38, 50, 75, ...],
  "total_frames": 2400,
  "flagged_count": 300
}
```

### Processing Session

**Before (process all frames):**
- API calls: 2,400
- Cost: ~$24-48

**After (process only flagged frames):**
- API calls: 300
- Cost: ~$3-6
- **Savings: 87.5%**

---

## File Structure

```
data/
└── user_session_001/
    ├── frames/
    │   ├── 0000.png  ← Flagged ✓
    │   ├── 0001.png
    │   ├── 0002.png
    │   ├── 0003.png
    │   ├── 0004.png
    │   ├── 0005.png  ← Flagged ✓
    │   └── ...
    ├── actions.json
    ├── frame_flags.json  ← NEW: Flagged frame IDs
    └── metadata.json
```

---

## Implementation

### Recording (`record_with_flags.py`)

```python
# Record at 4 FPS
while True:
    capture_frame()  # Always capture
    time.sleep(0.25)
    
    # Flag frame if context changed
    if detector.should_flag_frame(action, frame_id):
        flagged_frames.add(frame_id)

# Save flags
frame_flags = {
    "flagged_frame_ids": list(flagged_frames),
    "total_frames": total_frames,
    "flagged_count": len(flagged_frames)
}
```

### Processing (`process_sessions_with_flags.py`)

```python
# Load flags
flagged_ids = load_frame_flags(session_dir)

# Filter pairs
filtered_pairs = [
    pair for pair in pairs 
    if is_frame_flagged(pair["frame_path"], flagged_ids)
]

# Process only flagged frames
for pair in filtered_pairs:
    semantic_action = labeler.label_action(pair["frame_path"], pair["raw_action"])
```

---

## Benefits

### 1. Complete Coverage
- All frames recorded (4 FPS)
- Never miss anything
- Can reprocess later if needed

### 2. Selective Processing
- Only process meaningful frames
- 80-90% cost reduction
- Faster processing

### 3. Flexibility
- Can change flagging criteria later
- Can reprocess different frames
- Can process all frames if needed (`--process_all_frames`)

### 4. Backward Compatible
- Existing sessions work (no flags = process all)
- Can add flags to old sessions
- Gradual migration

---

## Usage

### Recording

```bash
# Record with flags
python record_with_flags.py

# Output:
# Recording at 4 FPS... press Ctrl+C to stop.
# Frames will be flagged for processing based on context changes.
# ...
# Total frames: 2400
# Flagged frames: 300 (12.5%)
```

### Processing

```bash
# Process only flagged frames (default)
python process_sessions_with_flags.py --data_dir data --output_dir output

# Process all frames (ignore flags)
python process_sessions_with_flags.py --data_dir data --output_dir output --process_all_frames
```

---

## Flagging Criteria

Frames are flagged when:

1. **Action type transitions**
   - `typing` → `scrolling`
   - `typing` → `clicking`
   - `clicking` → `typing`

2. **Significant actions**
   - Clicks (always flagged)
   - Navigation keys (Enter, Tab, Esc)
   - Deleting (Backspace, Delete)

3. **Sampling during continuous actions**
   - Every 50th keystroke (typing)
   - Every 10th scroll event

4. **Time-based fallback**
   - Every 5 seconds maximum (prevents missing idle periods)

---

## Configuration

```python
CONFIG = {
    "min_flag_interval": 0.1,      # 100ms minimum between flags
    "max_flag_interval": 5.0,      # 5 seconds max (fallback)
    "typing_sample_rate": 50,      # Flag every 50th keystroke
    "scroll_sample_rate": 10,       # Flag every 10th scroll
    "always_flag": ["click"],       # Always flag these actions
    "transition_flag": True,         # Flag on action type changes
    "time_fallback": True           # Use time-based fallback
}
```

---

## Comparison

| Aspect | Fixed 4 FPS | Event-Driven | Flagged Frames |
|--------|-------------|--------------|----------------|
| **Coverage** | Complete | Selective | Complete |
| **Storage** | High | Low | High |
| **Processing** | All frames | Flagged only | Flagged only |
| **Cost** | High | Low | Low |
| **Flexibility** | Low | Low | High |
| **Best For** | Video analysis | Simple tasks | **This use case** |

---

## Migration Path

1. **Use `record_with_flags.py`** for new sessions
2. **Use `process_sessions_with_flags.py`** for processing
3. **Existing sessions**: Can add flags retroactively or process all frames
4. **Gradual migration**: Test flagged approach, then switch

---

## Advantages Over Event-Driven Only

1. **Complete coverage**: Never miss frames
2. **Reprocessing**: Can reprocess different frames later
3. **Debugging**: Can see all frames if needed
4. **Flexibility**: Change flagging criteria without re-recording

---

## Conclusion

**Flagged frames approach is ideal** because:
- ✅ Complete temporal coverage (record at 4 FPS)
- ✅ Selective processing (only flagged frames)
- ✅ 80-90% cost reduction
- ✅ Maximum flexibility
- ✅ Best of both worlds

This is the recommended approach for your use case!
