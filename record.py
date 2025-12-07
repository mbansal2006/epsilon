import os, time, json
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
ACTIONS_WITH_IMAGES_PATH = os.path.join(SESSION_DIR, "actions_with_images.json")
ACTIONS_WITH_IMAGES_GROUPED_PATH = os.path.join(SESSION_DIR, "actions_with_images_grouped.json")

print(f"Recording new session → {SESSION_DIR}")
print(f"User: {USER_ID}")

# ---------------------------------------------------
# RECORDING SETUP
# ---------------------------------------------------
actions = []
current_frame_id = [0]  # Use list for thread-safe access

def on_click(x, y, button, pressed):
    actions.append({
        "time": time.time(),
        "frame_id": current_frame_id[0],
        "x": x,
        "y": y,
        "button": str(button),
        "pressed": pressed,
        "type": "click" if pressed else "release"
    })

def on_press(key):
    try:
        key_str = key.char if hasattr(key, 'char') and key.char else str(key)
    except AttributeError:
        key_str = str(key)
    
    actions.append({
        "time": time.time(),
        "frame_id": current_frame_id[0],
        "key": key_str,
        "pressed": True,
        "type": "key_press"
    })

def on_release(key):
    try:
        key_str = key.char if hasattr(key, 'char') and key.char else str(key)
    except AttributeError:
        key_str = str(key)
    
    actions.append({
        "time": time.time(),
        "frame_id": current_frame_id[0],
        "key": key_str,
        "pressed": False,
        "type": "key_release"
    })

# ---------------------------------------------------
# RECORD LOOP
# ---------------------------------------------------
i = 0

try:
    with MouseListener(on_click=on_click) as mouse_listener:
        with KeyboardListener(on_press=on_press, on_release=on_release) as keyboard_listener:
            with mss() as sct:
                print("Recording... press Ctrl+C to stop.")

                while True:
                    frame = sct.grab(sct.monitors[0])
                    img = Image.frombytes("RGB", frame.size, frame.rgb)
                    img.save(f"{FRAME_DIR}/{i:04d}.png")
                    current_frame_id[0] = i  # Update current frame ID
                    i += 1

                    time.sleep(0.25)  # 4 FPS

except KeyboardInterrupt:
    print("\nStopping recording...")

finally:
    # Save actions.json safely
    with open(ACTIONS_PATH, "w") as f:
        json.dump(actions, f, indent=2)
    
    # Save metadata
    metadata = {
        "user_id": USER_ID,
        "session_dir": SESSION_DIR,
        "num_frames": i,
        "num_actions": len(actions),
        "start_time": actions[0]["time"] if actions else time.time(),
        "end_time": actions[-1]["time"] if actions else time.time(),
        "duration": (actions[-1]["time"] - actions[0]["time"]) if len(actions) > 1 else 0
    }
    with open(METADATA_PATH, "w") as f:
        json.dump(metadata, f, indent=2)

    # Create actions_with_images.json
    actions_with_images = []
    for action in actions:
        frame_id = action.get("frame_id", 0)
        
        # Before image: the frame when the action was recorded
        before_frame_id = max(0, frame_id)
        before_image_path = os.path.join("frames", f"{before_frame_id:04d}.png")
        
        # After image: the next frame after the action (or same frame if it's the last one)
        after_frame_id = min(i - 1, frame_id + 1)
        after_image_path = os.path.join("frames", f"{after_frame_id:04d}.png")
        
        # Create new action entry with image paths
        action_with_images = action.copy()
        action_with_images["before_image"] = before_image_path
        action_with_images["after_image"] = after_image_path
        actions_with_images.append(action_with_images)
    
    # Save actions_with_images.json
    with open(ACTIONS_WITH_IMAGES_PATH, "w") as f:
        json.dump(actions_with_images, f, indent=2)
    
    # Group actions by before_image and after_image
    grouped = defaultdict(list)
    for action in actions_with_images:
        before = action.get("before_image")
        after = action.get("after_image")
        key = (before, after)
        grouped[key].append(action)
    
    # Convert to list of dictionaries
    grouped_actions = []
    for (before_image, after_image), action_list in sorted(grouped.items()):
        grouped_actions.append({
            "before_image": before_image,
            "after_image": after_image,
            "actions": action_list
        })
    
    # Save actions_with_images_grouped.json
    with open(ACTIONS_WITH_IMAGES_GROUPED_PATH, "w") as f:
        json.dump(grouped_actions, f, indent=2)
    
    print(f"Saved {i} frames → {FRAME_DIR}")
    print(f"Saved actions → {ACTIONS_PATH}")
    print(f"Saved metadata → {METADATA_PATH}")
    print(f"Saved actions with images → {ACTIONS_WITH_IMAGES_PATH}")
    print(f"Saved grouped actions → {ACTIONS_WITH_IMAGES_GROUPED_PATH}")
    print(f"Grouped {len(actions_with_images)} actions into {len(grouped_actions)} frame transitions")