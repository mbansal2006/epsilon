# Event-Driven Frame Capture: Context Change Based

## Problem with Fixed 4 FPS

**Current approach:**
- Captures frames every 0.25 seconds regardless of activity
- Results in thousands of redundant frames
- Most frames show no meaningful change
- Expensive to process and store

**Example:**
```
User types for 30 seconds → 120 frames (all look identical)
User scrolls → 1 frame captures the scroll
User deletes text → 1 frame captures the deletion
```

**Better approach:** Capture frames only when context changes meaningfully.

---

## Context Change Types

### 1. Action Type Transitions

**Capture frame when action type changes:**
- `typing` → `scrolling`
- `typing` → `clicking`
- `clicking` → `typing`
- `scrolling` → `clicking`
- `deleting` → `typing`

**Rationale:** Different action types indicate different work contexts.

### 2. Significant Actions

**Capture frame for "significant" actions:**
- Clicks (always capture)
- Scrolls (capture start/end)
- Window switches
- Application changes
- File operations (open, save, close)

**Skip frames for:**
- Continuous typing (capture start/end only)
- Continuous scrolling (capture start/end only)
- Idle periods

### 3. UI State Changes

**Capture frame when UI state changes:**
- Window focus changes
- Application switches
- Tab changes (browser)
- File opens/closes
- Dialog appears/disappears

### 4. Time-Based Fallback

**Capture frame if no context change for X seconds:**
- Prevents missing long idle periods
- Ensures minimum coverage
- Example: Capture every 5 seconds if no other trigger

---

## Implementation Strategies

### Strategy 1: Action Type Transition Detection

```python
class ContextChangeDetector:
    def __init__(self):
        self.last_action_type = None
        self.last_frame_time = 0
        self.min_frame_interval = 0.1  # Minimum 100ms between frames
    
    def should_capture_frame(self, action):
        """
        Determine if frame should be captured based on action.
        """
        current_action_type = self._classify_action(action)
        
        # Always capture first action
        if self.last_action_type is None:
            self.last_action_type = current_action_type
            return True
        
        # Capture on action type change
        if current_action_type != self.last_action_type:
            self.last_action_type = current_action_type
            return True
        
        # Capture clicks (always significant)
        if current_action_type == "click":
            return True
        
        # Capture window/app changes
        if self._is_window_change(action):
            return True
        
        # Time-based fallback (every 5 seconds)
        if time.time() - self.last_frame_time > 5.0:
            return True
        
        return False
    
    def _classify_action(self, action):
        """Classify action into types."""
        action_type = action.get("type", "")
        
        if action_type == "key_press":
            key = action.get("key", "")
            # Check for special keys
            if key in ["Key.backspace", "Key.delete"]:
                return "deleting"
            elif key in ["Key.enter", "Key.tab"]:
                return "navigation"
            else:
                return "typing"
        elif action_type == "click":
            return "clicking"
        elif action_type == "scroll":
            return "scrolling"
        else:
            return "unknown"
    
    def _is_window_change(self, action):
        """Detect window/application changes."""
        # Would need window title tracking
        # For now, detect based on large mouse movements
        # (indicates window switch)
        return False
```

### Strategy 2: Action Sequence Grouping

```python
class ActionSequenceCapture:
    def __init__(self):
        self.current_sequence = []
        self.sequence_start_time = None
        self.max_sequence_duration = 2.0  # 2 seconds
    
    def should_capture_frame(self, action):
        """
        Capture frame at start and end of action sequences.
        """
        action_type = self._classify_action(action)
        
        # Start new sequence
        if not self.current_sequence:
            self.current_sequence = [action]
            self.sequence_start_time = time.time()
            return True  # Capture start
        
        # Continue sequence if same type
        last_type = self._classify_action(self.current_sequence[-1])
        if action_type == last_type:
            self.current_sequence.append(action)
            
            # Capture end if sequence too long
            if time.time() - self.sequence_start_time > self.max_sequence_duration:
                self.current_sequence = []
                return True  # Capture end
            
            return False
        
        # Type changed - capture end of previous, start of new
        self.current_sequence = [action]
        self.sequence_start_time = time.time()
        return True  # Capture transition
```

### Strategy 3: Hybrid Approach (Recommended)

```python
class HybridFrameCapture:
    """
    Combines multiple strategies:
    1. Action type transitions
    2. Significant actions (clicks, scrolls)
    3. Time-based fallback
    4. Minimum interval enforcement
    """
    
    def __init__(self):
        self.last_action_type = None
        self.last_frame_time = 0
        self.min_interval = 0.1  # 100ms minimum between frames
        self.max_interval = 5.0  # 5 seconds max between frames
        self.action_counts = defaultdict(int)
    
    def should_capture_frame(self, action):
        """
        Determine if frame should be captured.
        """
        current_time = time.time()
        current_action_type = self._classify_action(action)
        
        # Enforce minimum interval
        if current_time - self.last_frame_time < self.min_interval:
            return False
        
        # Always capture first action
        if self.last_action_type is None:
            self.last_action_type = current_action_type
            self.last_frame_time = current_time
            return True
        
        # Capture on action type transition
        if current_action_type != self.last_action_type:
            self.last_action_type = current_action_type
            self.last_frame_time = current_time
            return True
        
        # Always capture clicks (significant UI interactions)
        if current_action_type == "click":
            self.last_frame_time = current_time
            return True
        
        # Capture scroll start/end (not every scroll event)
        if current_action_type == "scrolling":
            self.action_counts["scroll"] += 1
            # Capture first scroll and every 10th scroll
            if self.action_counts["scroll"] == 1 or self.action_counts["scroll"] % 10 == 0:
                self.last_frame_time = current_time
                return True
        
        # Capture typing start/end (not every keystroke)
        if current_action_type == "typing":
            self.action_counts["typing"] += 1
            # Capture first keystroke and every 50th keystroke
            if self.action_counts["typing"] == 1 or self.action_counts["typing"] % 50 == 0:
                self.last_frame_time = current_time
                return True
        
        # Time-based fallback
        if current_time - self.last_frame_time > self.max_interval:
            self.last_frame_time = current_time
            return True
        
        return False
    
    def _classify_action(self, action):
        """Classify action into semantic types."""
        action_type = action.get("type", "")
        
        if action_type == "key_press":
            key = action.get("key", "")
            if key in ["Key.backspace", "Key.delete"]:
                return "deleting"
            elif key in ["Key.enter", "Key.tab", "Key.esc"]:
                return "navigation"
            else:
                return "typing"
        elif action_type == "click":
            return "click"
        elif action_type == "scroll":
            return "scrolling"
        else:
            return "unknown"
```

---

## Updated `record.py` Implementation

```python
import os, time, json
from collections import defaultdict
from mss import mss
from PIL import Image
from pynput.mouse import Listener as MouseListener
from pynput.keyboard import Listener as KeyboardListener

class ContextChangeDetector:
    """Detects when to capture frames based on context changes."""
    
    def __init__(self):
        self.last_action_type = None
        self.last_frame_time = 0
        self.min_interval = 0.1  # 100ms minimum
        self.max_interval = 5.0  # 5 seconds maximum
        self.action_counts = defaultdict(int)
    
    def should_capture(self, action):
        """Determine if frame should be captured."""
        current_time = time.time()
        action_type = self._classify_action(action)
        
        # Minimum interval check
        if current_time - self.last_frame_time < self.min_interval:
            return False
        
        # First action
        if self.last_action_type is None:
            self.last_action_type = action_type
            self.last_frame_time = current_time
            return True
        
        # Action type transition
        if action_type != self.last_action_type:
            self.last_action_type = action_type
            self.last_frame_time = current_time
            self.action_counts.clear()  # Reset counters
            return True
        
        # Always capture clicks
        if action_type == "click":
            self.last_frame_time = current_time
            return True
        
        # Sample scrolling (first + every 10th)
        if action_type == "scrolling":
            self.action_counts["scroll"] += 1
            if self.action_counts["scroll"] == 1 or self.action_counts["scroll"] % 10 == 0:
                self.last_frame_time = current_time
                return True
        
        # Sample typing (first + every 50th keystroke)
        if action_type == "typing":
            self.action_counts["typing"] += 1
            if self.action_counts["typing"] == 1 or self.action_counts["typing"] % 50 == 0:
                self.last_frame_time = current_time
                return True
        
        # Time-based fallback
        if current_time - self.last_frame_time > self.max_interval:
            self.last_frame_time = current_time
            return True
        
        return False
    
    def _classify_action(self, action):
        """Classify action type."""
        action_type = action.get("type", "")
        
        if action_type == "key_press":
            key = action.get("key", "")
            if key in ["Key.backspace", "Key.delete"]:
                return "deleting"
            elif key in ["Key.enter", "Key.tab", "Key.esc"]:
                return "navigation"
            else:
                return "typing"
        elif action_type == "click":
            return "click"
        elif action_type == "scroll":
            return "scrolling"
        else:
            return "unknown"

# Global state
detector = ContextChangeDetector()
actions = []
current_frame_id = [0]
frame_counter = [0]

def on_click(x, y, button, pressed):
    action = {
        "time": time.time(),
        "frame_id": current_frame_id[0],
        "x": x,
        "y": y,
        "button": str(button),
        "pressed": pressed,
        "type": "click" if pressed else "release"
    }
    actions.append(action)
    
    # Check if we should capture frame
    if detector.should_capture(action):
        capture_frame()

def on_press(key):
    try:
        key_str = key.char if hasattr(key, 'char') and key.char else str(key)
    except AttributeError:
        key_str = str(key)
    
    action = {
        "time": time.time(),
        "frame_id": current_frame_id[0],
        "key": key_str,
        "pressed": True,
        "type": "key_press"
    }
    actions.append(action)
    
    # Check if we should capture frame
    if detector.should_capture(action):
        capture_frame()

def on_release(key):
    # Similar to on_press but for key releases
    pass

def capture_frame():
    """Capture a frame."""
    global current_frame_id, frame_counter
    
    with mss() as sct:
        frame = sct.grab(sct.monitors[0])
        img = Image.frombytes("RGB", frame.size, frame.rgb)
        img.save(f"{FRAME_DIR}/{frame_counter[0]:04d}.png")
        current_frame_id[0] = frame_counter[0]
        frame_counter[0] += 1

# Main recording loop
try:
    with MouseListener(on_click=on_click) as mouse_listener:
        with KeyboardListener(on_press=on_press, on_release=on_release) as keyboard_listener:
            print("Recording... press Ctrl+C to stop.")
            
            # Capture initial frame
            capture_frame()
            
            # Keep running (frames captured on events)
            while True:
                time.sleep(0.1)  # Small sleep to prevent CPU spinning
                
except KeyboardInterrupt:
    print("\nStopping recording...")
```

---

## Expected Improvements

### Frame Reduction

**Before (4 FPS):**
- 10-minute session: 2,400 frames
- Most frames identical/redundant

**After (Event-driven):**
- 10-minute session: ~200-500 frames (80-90% reduction)
- Only meaningful context changes captured

### Benefits

1. **Storage**: 80-90% less disk space
2. **Processing**: 80-90% fewer API calls
3. **Quality**: Frames capture actual changes, not redundant states
4. **Cost**: 80-90% reduction in vision API costs
5. **Speed**: Faster processing and analysis

### Example Scenarios

**Scenario 1: User types for 30 seconds**
- **4 FPS**: 120 frames (all identical)
- **Event-driven**: 2-3 frames (start, middle, end)

**Scenario 2: User clicks → types → scrolls → clicks**
- **4 FPS**: ~100 frames (many redundant)
- **Event-driven**: 4-5 frames (one per transition)

**Scenario 3: User scrolls continuously**
- **4 FPS**: 120 frames (all similar)
- **Event-driven**: 12 frames (every 10th scroll + transitions)

---

## Configuration Options

```python
CONFIG = {
    "min_frame_interval": 0.1,      # Minimum 100ms between frames
    "max_frame_interval": 5.0,      # Maximum 5s between frames (fallback)
    "typing_sample_rate": 50,        # Capture every Nth keystroke
    "scroll_sample_rate": 10,        # Capture every Nth scroll
    "always_capture": ["click"],      # Always capture these actions
    "transition_capture": True,       # Capture on action type changes
    "time_fallback": True             # Use time-based fallback
}
```

---

## Migration Considerations

1. **Backward Compatibility**: Existing sessions use 4 FPS
2. **Alignment**: Need to update alignment logic (no longer fixed FPS)
3. **Frame IDs**: Still sequential, but gaps between IDs
4. **Timestamps**: Frames have action timestamps (more accurate)

---

## Next Steps

1. Implement `ContextChangeDetector` class
2. Update `record.py` to use event-driven capture
3. Update alignment logic to handle variable frame intervals
4. Test with real sessions
5. Compare frame counts and quality
