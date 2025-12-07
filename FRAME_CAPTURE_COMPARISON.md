# Frame Capture Comparison: Fixed 4 FPS vs Event-Driven

## Summary

| Aspect | Fixed 4 FPS | Event-Driven | Improvement |
|--------|-------------|--------------|-------------|
| **Frame Rate** | Every 0.25s (constant) | On context change | Variable |
| **Frames (10 min)** | ~2,400 frames | ~200-500 frames | **80-90% reduction** |
| **Storage** | High | Low | **80-90% less** |
| **API Calls** | 2,400+ | 200-500 | **80-90% reduction** |
| **Cost** | High | Low | **80-90% savings** |
| **Quality** | Many redundant frames | Only meaningful changes | **Better** |
| **Processing Speed** | Slow | Fast | **5-10x faster** |

---

## Example Scenarios

### Scenario 1: User Types for 30 Seconds

**Fixed 4 FPS:**
```
Time:  0.00s   0.25s   0.50s   0.75s   ...   30.00s
Frame: 0000 →  0001 →  0002 →  0003 →  ...  → 0119
Total: 120 frames (all identical - user typing)
```

**Event-Driven:**
```
Time:  0.00s   ...   15.00s   ...   30.00s
Frame: 0000    ...   0001     ...   0002
Total: 3 frames (start, middle sample, end)
Reduction: 97.5%
```

### Scenario 2: User Clicks → Types → Scrolls → Clicks

**Fixed 4 FPS:**
```
Action: Click → Type → Type → ... → Scroll → Scroll → ... → Click
Frames: 0000 → 0001 → 0002 → ... → 0040 → 0041 → ... → 0080
Total: ~80 frames (many redundant)
```

**Event-Driven:**
```
Action: Click → Type → ... → Scroll → ... → Click
Frames: 0000 → 0001 → ... → 0002 → ... → 0003
Total: 4 frames (one per transition)
Reduction: 95%
```

### Scenario 3: User Scrolls Continuously

**Fixed 4 FPS:**
```
Time:  0.00s   0.25s   0.50s   ...   30.00s
Frame: 0000 →  0001 →  0002 →  ...  → 0119
Total: 120 frames (all similar scrolling)
```

**Event-Driven:**
```
Time:  0.00s   2.50s   5.00s   ...   30.00s
Frame: 0000 →  0001 →  0002 →  ...  → 0011
Total: 12 frames (every 10th scroll + transitions)
Reduction: 90%
```

---

## When Frames Are Captured

### Fixed 4 FPS
- ✅ Every 0.25 seconds
- ❌ Even when nothing changes
- ❌ Even during idle periods
- ❌ Even during continuous typing

### Event-Driven
- ✅ On action type transitions (typing → scrolling)
- ✅ On significant actions (clicks)
- ✅ On navigation (Enter, Tab, Esc)
- ✅ On deleting (Backspace, Delete)
- ✅ Sampling during continuous actions (every Nth keystroke/scroll)
- ✅ Time fallback (every 5 seconds max)

---

## Cost Analysis

### 10-Minute Session

**Fixed 4 FPS:**
- Frames: 2,400
- API calls (semanticization): 2,400
- Cost: ~$24-48 (@ $0.01-0.02 per image)

**Event-Driven:**
- Frames: ~300 (estimated)
- API calls (semanticization): ~300
- Cost: ~$3-6 (@ $0.01-0.02 per image)
- **Savings: $21-42 (87.5%)**

### 1-Hour Session

**Fixed 4 FPS:**
- Frames: 14,400
- Cost: ~$144-288

**Event-Driven:**
- Frames: ~1,800 (estimated)
- Cost: ~$18-36
- **Savings: $126-252 (87.5%)**

---

## Storage Analysis

### 10-Minute Session

**Fixed 4 FPS:**
- Frames: 2,400
- Storage: ~240-480 MB (assuming 100-200 KB per frame)

**Event-Driven:**
- Frames: ~300
- Storage: ~30-60 MB
- **Savings: 210-420 MB (87.5%)**

---

## Processing Speed

### 10-Minute Session

**Fixed 4 FPS:**
- Frames to process: 2,400
- Time: ~40-80 minutes (assuming 1-2s per API call)

**Event-Driven:**
- Frames to process: ~300
- Time: ~5-10 minutes
- **Speedup: 8x faster**

---

## Quality Comparison

### Fixed 4 FPS
- ❌ Many redundant frames (user typing - all frames identical)
- ❌ Hard to identify meaningful changes
- ❌ Requires processing all frames to find transitions
- ✅ Complete coverage (never miss anything)

### Event-Driven
- ✅ Only captures meaningful changes
- ✅ Easier to identify task boundaries
- ✅ Frames naturally align with context changes
- ⚠️ Might miss very rapid changes (mitigated by min interval)

---

## Migration Path

1. **Test event-driven capture** alongside fixed 4 FPS
2. **Compare results** on same sessions
3. **Validate** no important context is missed
4. **Gradually migrate** to event-driven
5. **Keep fixed 4 FPS** as fallback option

---

## Configuration Options

```python
# Conservative (more frames, safer)
CONFIG_CONSERVATIVE = {
    "min_interval": 0.05,      # 50ms minimum
    "max_interval": 3.0,       # 3 seconds max
    "typing_sample_rate": 30,  # Every 30th keystroke
    "scroll_sample_rate": 5    # Every 5th scroll
}

# Balanced (recommended)
CONFIG_BALANCED = {
    "min_interval": 0.1,       # 100ms minimum
    "max_interval": 5.0,       # 5 seconds max
    "typing_sample_rate": 50,  # Every 50th keystroke
    "scroll_sample_rate": 10   # Every 10th scroll
}

# Aggressive (fewer frames, more savings)
CONFIG_AGGRESSIVE = {
    "min_interval": 0.2,       # 200ms minimum
    "max_interval": 10.0,      # 10 seconds max
    "typing_sample_rate": 100, # Every 100th keystroke
    "scroll_sample_rate": 20   # Every 20th scroll
}
```

---

## Conclusion

**Event-driven capture is superior for this use case:**

1. ✅ **80-90% reduction** in frames
2. ✅ **80-90% cost savings**
3. ✅ **5-10x faster processing**
4. ✅ **Better quality** (only meaningful changes)
5. ✅ **Natural alignment** with task boundaries

**Fixed 4 FPS is better for:**
- Video playback/analysis
- Complete temporal coverage
- When you need every frame

**For task boundary identification and work logs, event-driven is the clear winner.**
