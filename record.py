import os, time, json
from mss import mss
from PIL import Image
from pynput.mouse import Listener as MouseListener
from pynput.keyboard import Listener as KeyboardListener

# ---------------------------------------------------
# AUTO-INCREMENT SESSION FOLDER
# ---------------------------------------------------
def get_new_session_path(base="data"):
    os.makedirs(base, exist_ok=True)
    i = 1
    while True:
        session = f"session_{i:03d}"
        path = os.path.join(base, session)
        if not os.path.exists(path):
            os.makedirs(path)
            os.makedirs(os.path.join(path, "frames"))
            return path
        i += 1

SESSION_DIR = get_new_session_path()
FRAME_DIR = os.path.join(SESSION_DIR, "frames")
ACTIONS_PATH = os.path.join(SESSION_DIR, "actions.json")

print(f"Recording new session → {SESSION_DIR}")

# ---------------------------------------------------
# RECORDING SETUP
# ---------------------------------------------------
actions = []

def on_click(x, y, button, pressed):
    actions.append({
        "time": time.time(),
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
                    i += 1

                    time.sleep(0.25)  # 4 FPS

except KeyboardInterrupt:
    print("\nStopping recording...")

finally:
    # Save actions.json safely
    with open(ACTIONS_PATH, "w") as f:
        json.dump(actions, f, indent=2)

    print(f"Saved {i} frames → {FRAME_DIR}")
    print(f"Saved actions → {ACTIONS_PATH}")