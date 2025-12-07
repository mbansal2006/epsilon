# Motion Velocity Checkpoint Detection - Usage Guide

## Quick Start

### 1. Install Dependencies

```bash
pip install scipy opencv-python
```

Or install all requirements:
```bash
pip install -r requirements.txt
```

### 2. Run Detection

Basic usage:
```bash
python detect_motion_checkpoints.py data/mbansal_session_001
```

This will:
- Process all image pairs in `actions_with_images_grouped.json`
- Calculate motion velocities
- Detect inflection points
- Save checkpoint flags to `motion_checkpoint_flags.json`

### 3. Output

The script generates `motion_checkpoint_flags.json` in the session directory:
```json
{
  "checkpoint_frame_ids": [10, 25, 42, 67, ...],
  "total_frames": 100,
  "checkpoint_count": 15,
  "checkpoint_percentage": 15.0,
  "detection_method": "motion_velocity",
  "config": {
    "compression_width": 320,
    "dark_threshold": 128,
    "velocity_method": "centroid",
    "acceleration_threshold": 0.5,
    "smoothing_window": 3,
    "min_velocity": 1.0
  }
}
```

## Configuration Options

### Basic Options

```bash
# Custom output file
python detect_motion_checkpoints.py data/session --output custom_flags.json

# Save detailed velocity data
python detect_motion_checkpoints.py data/session --save-velocity-data
```

### Image Processing

```bash
# Adjust compression (smaller = faster, larger = more accurate)
python detect_motion_checkpoints.py data/session --compression-width 640

# Adjust dark point threshold (0-255, lower = more sensitive)
python detect_motion_checkpoints.py data/session --dark-threshold 100

# Use adaptive thresholding (Otsu's method)
python detect_motion_checkpoints.py data/session --use-adaptive-threshold

# Disable noise reduction
python detect_motion_checkpoints.py data/session --no-noise-reduction

# Adjust blur radius
python detect_motion_checkpoints.py data/session --blur-radius 5.0
```

### Velocity Detection

```bash
# Use optical flow method (more accurate, slower, requires OpenCV)
python detect_motion_checkpoints.py data/session --velocity-method optical_flow

# Use feature matching method
python detect_motion_checkpoints.py data/session --velocity-method feature_matching

# Use centroid method (default, fastest)
python detect_motion_checkpoints.py data/session --velocity-method centroid
```

### Inflection Detection

```bash
# Adjust acceleration threshold (higher = fewer checkpoints)
python detect_motion_checkpoints.py data/session --acceleration-threshold 1.0

# Adjust smoothing window (larger = smoother, less sensitive)
python detect_motion_checkpoints.py data/session --smoothing-window 5

# Adjust minimum velocity (filters out noise)
python detect_motion_checkpoints.py data/session --min-velocity 2.0
```

## Example: Full Configuration

```bash
python detect_motion_checkpoints.py \
    data/mbansal_session_001 \
    --compression-width 480 \
    --dark-threshold 120 \
    --velocity-method centroid \
    --acceleration-threshold 0.75 \
    --smoothing-window 5 \
    --min-velocity 1.5 \
    --save-velocity-data \
    --output motion_checkpoints.json
```

## Programmatic Usage

```python
from motion_velocity_detector import MotionVelocityDetector

# Initialize detector
detector = MotionVelocityDetector(
    compression_width=320,
    dark_threshold=128,
    velocity_method="centroid",
    acceleration_threshold=0.5
)

# Process session
results = detector.process_session("data/mbansal_session_001")

# Access results
checkpoint_ids = results["checkpoint_frame_ids"]
velocity_data = results["velocity_data"]
checkpoint_flags = results["checkpoint_flags"]

# Save checkpoint flags
import json
with open("checkpoints.json", "w") as f:
    json.dump(checkpoint_flags, f, indent=2)
```

## Understanding the Results

### Velocity Data

When using `--save-velocity-data`, you get detailed velocity information:
```json
[
  {
    "frame_id": 0,
    "before_image": "frames/0010.png",
    "after_image": "frames/0011.png",
    "velocity": 12.5,
    "is_checkpoint": false
  },
  {
    "frame_id": 1,
    "before_image": "frames/0011.png",
    "after_image": "frames/0012.png",
    "velocity": 8.3,
    "is_checkpoint": true
  }
]
```

### Checkpoint Detection Logic

A frame is flagged as a checkpoint when:
1. **Acceleration sign change**: Velocity changes from increasing to decreasing (or vice versa)
2. **Large acceleration**: Acceleration exceeds the threshold
3. **Peak/Valley**: Local maximum or minimum in velocity

## Troubleshooting

### "opencv-python required for optical_flow method"
- Install OpenCV: `pip install opencv-python`
- Or use `--velocity-method centroid` (doesn't require OpenCV)

### Too many/few checkpoints detected
- Adjust `--acceleration-threshold` (higher = fewer checkpoints)
- Adjust `--min-velocity` (higher = filters out small movements)
- Adjust `--smoothing-window` (larger = smoother, less sensitive)

### Processing is slow
- Reduce `--compression-width` (e.g., 240 instead of 320)
- Use `--velocity-method centroid` instead of `optical_flow`
- Disable `--save-velocity-data` if not needed

### No checkpoints detected
- Lower `--acceleration-threshold`
- Lower `--min-velocity`
- Check if images exist and are valid
- Verify `actions_with_images_grouped.json` exists

## Integration with Existing Pipeline

The checkpoint flags can be used alongside existing flagging:

```python
# Load motion-based checkpoints
with open("motion_checkpoint_flags.json") as f:
    motion_flags = json.load(f)
    motion_checkpoints = set(motion_flags["checkpoint_frame_ids"])

# Load action-based flags
with open("frame_flags.json") as f:
    action_flags = json.load(f)
    action_checkpoints = set(action_flags["flagged_frame_ids"])

# Combine (union)
all_checkpoints = motion_checkpoints | action_checkpoints
```

## Performance

Typical processing times (on modern hardware):
- **Centroid method**: ~100-200 ms per image pair
- **Optical flow**: ~500-1000 ms per image pair
- **Feature matching**: ~200-400 ms per image pair

For a session with 100 image pairs:
- Centroid: ~10-20 seconds
- Optical flow: ~50-100 seconds
- Feature matching: ~20-40 seconds
