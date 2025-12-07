#!/usr/bin/env python3
"""
Hybrid Frame Capture: Record at 4 FPS, Flag Meaningful Context Changes

Records frames at fixed 4 FPS for complete coverage, but flags frames that
represent meaningful context changes. Only flagged frames are processed
with vision API, reducing costs by 80-90% while maintaining full coverage.
"""

import os
import time
import json
from collections import defaultdict
from mss import mss
from PIL import Image
from pynput.mouse import Listener as MouseListener
from pynput.keyboard import Listener as KeyboardListener

# ---------------------------------------------------
# USER TRACKING
# ---------------------------------------------------
USER_ID = os.getenv("USER_ID") or os.getenv("USER") or "unknown_user"

# ---------------------------------------------------
# AUTO-INCREMENT SESSION FOLDER
# ---------------------------------------------------
def get_new_session_path(base="data", user_id=None):
    os.makedirs(base, exist_ok=True)
    i = 1
    while True:
        if user_id:
            session = f"{user_id}_session_{i:03d}"
        else:
            session = f"session_{i:03d}"
        path = os.path.join(base, session)
        if not os.path.exists(path):
            os.makedirs(path)
            os.makedirs(os.path.join(path, "frames"))
            return path
        i += 1

SESSION_DIR = get_new_session_path(user_id=USER_ID)
FRAME_DIR = os.path.join(SESSION_DIR, "frames")
ACTIONS_PATH = os.path.join(SESSION_DIR, "actions.json")
METADATA_PATH = os.path.join(SESSION_DIR, "metadata.json")
FRAME_FLAGS_PATH = os.path.join(SESSION_DIR, "frame_flags.json")  # NEW: Frame flags
ACTIONS_WITH_IMAGES_PATH = os.path.join(SESSION_DIR, "actions_with_images.json")
ACTIONS_WITH_IMAGES_GROUPED_PATH = os.path.join(SESSION_DIR, "actions_with_images_grouped.json")

print(f"Recording new session → {SESSION_DIR}")
print(f"User: {USER_ID}")
print("Mode: 4 FPS recording with context change flags")

# ---------------------------------------------------
# CONTEXT CHANGE DETECTOR (for flagging)
# ---------------------------------------------------
class ContextChangeDetector:
    """
    Detects meaningful context changes to flag frames.
    
    Flags frames when:
    1. Action type transitions (typing → scrolling, typing → clicking)
    2. Significant actions (clicks, navigation keys)
    3. Sampling during continuous actions (every Nth keystroke/scroll)
    4. Time-based fallback (every 5 seconds max)
    """
    
    def __init__(
        self,
        min_flag_interval=0.1,      # Minimum 100ms between flags
        max_flag_interval=5.0,      # Maximum 5s between flags (fallback)
        typing_sample_rate=50,      # Flag every Nth keystroke
        scroll_sample_rate=10       # Flag every Nth scroll
    ):
        self.last_action_type = None
        self.last_flagged_time = 0
        self.min_flag_interval = min_flag_interval
        self.max_flag_interval = max_flag_interval
        self.typing_sample_rate = typing_sample_rate
        self.scroll_sample_rate = scroll_sample_rate
        self.action_counts = defaultdict(int)
        self.flagged_frames = set()
        self.flag_count = 0
    
    def should_flag_frame(self, action, current_frame_id):
        """
        Determine if current frame should be flagged for processing.
        
        Args:
            action: Current action dict
            current_frame_id: Current frame ID
        
        Returns:
            bool: True if frame should be flagged
        """
        current_time = time.time()
        action_type = self._classify_action(action)
        
        # Enforce minimum interval between flags
        if current_time - self.last_flagged_time < self.min_flag_interval:
            return False
        
        # Always flag first action
        if self.last_action_type is None:
            self.last_action_type = action_type
            self.last_flagged_time = current_time
            self.flagged_frames.add(current_frame_id)
            self.flag_count += 1
            return True
        
        # Flag on action type transition
        if action_type != self.last_action_type:
            self.last_action_type = action_type
            self.last_flagged_time = current_time
            self.action_counts.clear()  # Reset counters
            self.flagged_frames.add(current_frame_id)
            self.flag_count += 1
            return True
        
        # Always flag clicks (significant UI interactions)
        if action_type == "click":
            self.last_flagged_time = current_time
            self.flagged_frames.add(current_frame_id)
            self.flag_count += 1
            return True
        
        # Sample scrolling (first + every Nth)
        if action_type == "scrolling":
            self.action_counts["scroll"] += 1
            if (self.action_counts["scroll"] == 1 or 
                self.action_counts["scroll"] % self.scroll_sample_rate == 0):
                self.last_flagged_time = current_time
                self.flagged_frames.add(current_frame_id)
                self.flag_count += 1
                return True
        
        # Sample typing (first + every Nth keystroke)
        if action_type == "typing":
            self.action_counts["typing"] += 1
            if (self.action_counts["typing"] == 1 or 
                self.action_counts["typing"] % self.typing_sample_rate == 0):
                self.last_flagged_time = current_time
                self.flagged_frames.add(current_frame_id)
                self.flag_count += 1
                return True
        
        # Flag deleting (always significant)
        if action_type == "deleting":
            self.last_flagged_time = current_time
            self.flagged_frames.add(current_frame_id)
            self.flag_count += 1
            return True
        
        # Flag navigation keys (Enter, Tab, Esc)
        if action_type == "navigation":
            self.last_flagged_time = current_time
            self.flagged_frames.add(current_frame_id)
            self.flag_count += 1
            return True
        
        # Time-based fallback
        if current_time - self.last_flagged_time > self.max_flag_interval:
            self.last_flagged_time = current_time
            self.flagged_frames.add(current_frame_id)
            self.flag_count += 1
            return True
        
        return False
    
    def _classify_action(self, action):
        """Classify action into semantic types."""
        action_type = action.get("type", "")
        
        if action_type == "key_press":
            key = action.get("key", "")
            if key in ["Key.backspace", "Key.delete"]:
                return "deleting"
            elif key in ["Key.enter", "Key.tab", "Key.esc", "Key.space"]:
                return "navigation"
            else:
                return "typing"
        elif action_type == "click":
            return "click"
        elif action_type == "scroll":
            return "scrolling"
        else:
            return "unknown"
    
    def get_stats(self):
        """Get flagging statistics."""
        return {
            "total_flagged_frames": self.flag_count,
            "flagged_frame_ids": sorted(list(self.flagged_frames)),
            "last_action_type": self.last_action_type,
            "action_counts": dict(self.action_counts)
        }

# ---------------------------------------------------
# RECORDING SETUP
# ---------------------------------------------------
actions = []
current_frame_id = [0]
detector = ContextChangeDetector()

def on_click(x, y, button, pressed):
    """Handle mouse click events."""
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
    
    # Check if frame should be flagged
    if pressed:
        detector.should_flag_frame(action, current_frame_id[0])

def on_press(key):
    """Handle keyboard press events."""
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
    
    # Check if frame should be flagged
    detector.should_flag_frame(action, current_frame_id[0])

def on_release(key):
    """Handle keyboard release events."""
    try:
        key_str = key.char if hasattr(key, 'char') and key.char else str(key)
    except AttributeError:
        key_str = str(key)
    
    action = {
        "time": time.time(),
        "frame_id": current_frame_id[0],
        "key": key_str,
        "pressed": False,
        "type": "key_release"
    }
    actions.append(action)

# ---------------------------------------------------
# RECORD LOOP (4 FPS)
# ---------------------------------------------------
i = 0

try:
    with MouseListener(on_click=on_click) as mouse_listener:
        with KeyboardListener(on_press=on_press, on_release=on_release) as keyboard_listener:
            with mss() as sct:
                print("Recording at 4 FPS... press Ctrl+C to stop.")
                print("Frames will be flagged for processing based on context changes.")

                while True:
                    frame = sct.grab(sct.monitors[0])
                    img = Image.frombytes("RGB", frame.size, frame.rgb)
                    img.save(f"{FRAME_DIR}/{i:04d}.png")
                    current_frame_id[0] = i
                    i += 1

                    time.sleep(0.25)  # 4 FPS

except KeyboardInterrupt:
    print("\nStopping recording...")

finally:
    # Save actions.json
    with open(ACTIONS_PATH, "w") as f:
        json.dump(actions, f, indent=2)
    
    # Get flagging stats
    flag_stats = detector.get_stats()
    
    # Save frame flags
    frame_flags = {
        "flagged_frame_ids": flag_stats["flagged_frame_ids"],
        "total_frames": i,
        "flagged_count": flag_stats["total_flagged_frames"],
        "flag_percentage": (flag_stats["total_flagged_frames"] / i * 100) if i > 0 else 0,
        "flagging_stats": {
            "action_counts": flag_stats["action_counts"],
            "last_action_type": flag_stats["last_action_type"]
        }
    }
    with open(FRAME_FLAGS_PATH, "w") as f:
        json.dump(frame_flags, f, indent=2)
    
    # Save metadata
    metadata = {
        "user_id": USER_ID,
        "session_dir": SESSION_DIR,
        "num_frames": i,
        "num_flagged_frames": flag_stats["total_flagged_frames"],
        "flag_percentage": frame_flags["flag_percentage"],
        "num_actions": len(actions),
        "start_time": actions[0]["time"] if actions else time.time(),
        "end_time": actions[-1]["time"] if len(actions) > 1 else time.time(),
        "duration": (actions[-1]["time"] - actions[0]["time"]) if len(actions) > 1 else 0,
        "capture_mode": "4fps_with_flags",
        "fps": 4.0
    }
    with open(METADATA_PATH, "w") as f:
        json.dump(metadata, f, indent=2)
    
    # Create actions_with_images.json
    actions_with_images = []
    for action in actions:
        frame_id = action.get("frame_id", 0)
        
        before_frame_id = max(0, frame_id)
        before_image_path = os.path.join("frames", f"{before_frame_id:04d}.png")
        
        after_frame_id = min(i - 1, frame_id + 1)
        after_image_path = os.path.join("frames", f"{after_frame_id:04d}.png")
        
        # Check if frames are flagged
        before_flagged = before_frame_id in flag_stats["flagged_frame_ids"]
        after_flagged = after_frame_id in flag_stats["flagged_frame_ids"]
        
        action_with_images = action.copy()
        action_with_images["before_image"] = before_image_path
        action_with_images["after_image"] = after_image_path
        action_with_images["before_frame_flagged"] = before_flagged
        action_with_images["after_frame_flagged"] = after_flagged
        actions_with_images.append(action_with_images)
    
    # Save actions_with_images.json
    with open(ACTIONS_WITH_IMAGES_PATH, "w") as f:
        json.dump(actions_with_images, f, indent=2)
    
    # Group actions by before_image and after_image
    from collections import defaultdict
    grouped = defaultdict(list)
    for action in actions_with_images:
        before = action.get("before_image")
        after = action.get("after_image")
        key = (before, after)
        grouped[key].append(action)
    
    # Convert to list of dictionaries
    grouped_actions = []
    for (before_image, after_image), action_list in sorted(grouped.items()):
        # Check if this group has flagged frames
        first_action = action_list[0]
        has_flagged_frame = (
            first_action.get("before_frame_flagged", False) or
            first_action.get("after_frame_flagged", False)
        )
        
        grouped_actions.append({
            "before_image": before_image,
            "after_image": after_image,
            "actions": action_list,
            "has_flagged_frame": has_flagged_frame  # NEW: Flag indicator
        })
    
    # Save actions_with_images_grouped.json
    with open(ACTIONS_WITH_IMAGES_GROUPED_PATH, "w") as f:
        json.dump(grouped_actions, f, indent=2)
    
    print(f"\nRecording complete!")
    print(f"  Total frames: {i}")
    print(f"  Flagged frames: {flag_stats['total_flagged_frames']} ({frame_flags['flag_percentage']:.1f}%)")
    print(f"  Actions recorded: {len(actions)}")
    print(f"\nSaved to:")
    print(f"  Frames → {FRAME_DIR}")
    print(f"  Actions → {ACTIONS_PATH}")
    print(f"  Frame flags → {FRAME_FLAGS_PATH}")
    print(f"  Metadata → {METADATA_PATH}")
    print(f"  Actions with images → {ACTIONS_WITH_IMAGES_PATH}")
    print(f"  Grouped actions → {ACTIONS_WITH_IMAGES_GROUPED_PATH}")
    print(f"\n💡 Tip: Only process flagged frames with vision API to save costs!")
