# Motion Velocity-Based Checkpoint Detection Plan

## Overview

This document outlines the implementation plan for detecting good checkpoint frames based on motion velocity analysis. The method analyzes changes in dark points between before/after image pairs to identify inflection points where significant actions occur.

## Algorithm Pipeline

```
1. Load Image Pairs (before_image, after_image)
   ↓
2. Compress Images (reduce resolution for faster processing)
   ↓
3. Convert to Grayscale
   ↓
4. Detect Dark Points (pixels below threshold)
   ↓
5. Calculate Dark Point Velocity (movement/displacement)
   ↓
6. Compute Velocity Changes (acceleration/deceleration)
   ↓
7. Detect Inflection Points (where velocity changes significantly)
   ↓
8. Flag Frames as Checkpoints
```

---

## Implementation Components

### 1. Image Compression

**Purpose**: Reduce image resolution to speed up processing while maintaining enough detail for motion detection.

**Method**:
- Use Pillow's `resize()` with LANCZOS resampling
- Target resolution: 320x240 or 640x480 (configurable)
- Maintain aspect ratio
- Store compressed images temporarily or process in-memory

**Implementation**:
```python
def compress_image(image_path: str, target_width: int = 320) -> Image:
    """
    Compress image to target width while maintaining aspect ratio.
    
    Args:
        image_path: Path to original image
        target_width: Target width in pixels
        
    Returns:
        Compressed PIL Image
    """
    img = Image.open(image_path)
    aspect_ratio = img.height / img.width
    target_height = int(target_width * aspect_ratio)
    return img.resize((target_width, target_height), Image.LANCZOS)
```

**Considerations**:
- Balance between speed and accuracy
- Too small: lose important details
- Too large: slow processing
- Default: 320px width (good balance)

---

### 2. Grayscale Conversion

**Purpose**: Convert RGB images to grayscale for dark point detection.

**Method**:
- Use Pillow's `convert('L')` for standard luminance conversion
- Formula: `L = 0.299*R + 0.587*G + 0.114*B`
- Convert to numpy array for efficient processing

**Implementation**:
```python
def to_grayscale(image: Image) -> np.ndarray:
    """
    Convert PIL Image to grayscale numpy array.
    
    Args:
        image: PIL Image (RGB or grayscale)
        
    Returns:
        2D numpy array of grayscale values (0-255)
    """
    if image.mode != 'L':
        image = image.convert('L')
    return np.array(image)
```

**Considerations**:
- Standard luminance weights preserve perceived brightness
- Alternative: Use single channel (e.g., red) if color-specific motion needed

---

### 3. Dark Point Detection

**Purpose**: Identify pixels that are "dark" (below a threshold) which likely represent UI elements, text, or significant visual features.

**Method**:
- Threshold grayscale values (e.g., pixels < 128 or configurable threshold)
- Extract coordinates of dark points
- Optionally: Apply morphological operations to reduce noise
- Store as list of (x, y) coordinates or binary mask

**Implementation**:
```python
def find_dark_points(grayscale: np.ndarray, threshold: int = 128) -> List[Tuple[int, int]]:
    """
    Find coordinates of dark points in grayscale image.
    
    Args:
        grayscale: 2D numpy array of grayscale values
        threshold: Grayscale threshold (0-255), pixels below this are "dark"
        
    Returns:
        List of (x, y) coordinates of dark points
    """
    dark_mask = grayscale < threshold
    y_coords, x_coords = np.where(dark_mask)
    return list(zip(x_coords, y_coords))
```

**Alternative Approaches**:
- **Centroid-based**: Calculate centroid of dark regions
- **Contour-based**: Use OpenCV to find contours of dark regions
- **Density-based**: Use spatial clustering to find dense dark regions

**Considerations**:
- Threshold selection: Too low = miss subtle changes, Too high = too many points
- Adaptive threshold: Use Otsu's method or local thresholds
- Noise reduction: Apply Gaussian blur before thresholding

---

### 4. Velocity Calculation

**Purpose**: Measure how dark points move between before/after images.

**Method**:
- Match dark points between images (using optical flow or nearest neighbor)
- Calculate displacement vectors for each matched point
- Compute velocity magnitude: `v = sqrt(dx² + dy²) / dt`
- Aggregate velocities (mean, median, max, or weighted)

**Implementation Options**:

#### Option A: Optical Flow (Dense)
```python
def calculate_optical_flow(before_gray: np.ndarray, after_gray: np.ndarray) -> np.ndarray:
    """
    Calculate dense optical flow between two frames.
    
    Returns:
        3D array: (height, width, 2) where last dimension is (dx, dy)
    """
    # Requires OpenCV
    flow = cv2.calcOpticalFlowFarneback(
        before_gray, after_gray, None, 0.5, 3, 15, 3, 5, 1.2, 0
    )
    return flow
```

#### Option B: Feature Matching (Sparse)
```python
def match_dark_points(before_points: List[Tuple], after_points: List[Tuple], 
                      max_distance: int = 50) -> List[Tuple[Tuple, Tuple, float]]:
    """
    Match dark points between images using nearest neighbor.
    
    Returns:
        List of (before_point, after_point, distance) tuples
    """
    matched = []
    for bp in before_points:
        distances = [np.sqrt((bp[0]-ap[0])**2 + (bp[1]-ap[1])**2) 
                    for ap in after_points]
        min_idx = np.argmin(distances)
        if distances[min_idx] < max_distance:
            matched.append((bp, after_points[min_idx], distances[min_idx]))
    return matched
```

#### Option C: Centroid Displacement (Simplest)
```python
def calculate_centroid_displacement(before_points: List[Tuple], 
                                   after_points: List[Tuple]) -> float:
    """
    Calculate displacement of dark point centroids.
    
    Returns:
        Displacement magnitude in pixels
    """
    before_centroid = np.mean(before_points, axis=0)
    after_centroid = np.mean(after_points, axis=0)
    displacement = np.linalg.norm(after_centroid - before_centroid)
    return displacement
```

**Velocity Calculation**:
```python
def calculate_velocity(displacement: float, time_delta: float = 0.25) -> float:
    """
    Calculate velocity from displacement and time.
    
    Args:
        displacement: Pixel displacement
        time_delta: Time between frames (default 0.25s for 4 FPS)
        
    Returns:
        Velocity in pixels/second
    """
    return displacement / time_delta
```

**Considerations**:
- **Optical Flow**: Most accurate but computationally expensive
- **Feature Matching**: Good balance, requires good feature detection
- **Centroid**: Simplest, fast, but less sensitive to local changes
- **Recommendation**: Start with centroid, upgrade to optical flow if needed

---

### 5. Inflection Point Detection

**Purpose**: Identify frames where velocity changes significantly, indicating action boundaries.

**Method**:
- Track velocity over time (across multiple frame pairs)
- Calculate velocity change (acceleration): `a = (v2 - v1) / dt`
- Detect sign changes in acceleration (inflection points)
- Flag frames where acceleration changes sign or exceeds threshold

**Implementation**:
```python
def detect_inflection_points(velocities: List[float], 
                            acceleration_threshold: float = 0.5) -> List[int]:
    """
    Detect inflection points in velocity sequence.
    
    Args:
        velocities: List of velocity values for consecutive frame pairs
        acceleration_threshold: Minimum acceleration change to flag
        
    Returns:
        List of frame indices where inflections occur
    """
    inflections = []
    
    for i in range(1, len(velocities)):
        # Calculate acceleration
        acceleration = velocities[i] - velocities[i-1]
        
        # Check for sign change (inflection)
        if i > 1:
            prev_acceleration = velocities[i-1] - velocities[i-2]
            if (acceleration > 0 and prev_acceleration < 0) or \
               (acceleration < 0 and prev_acceleration > 0):
                inflections.append(i)
        
        # Check for large acceleration change
        if abs(acceleration) > acceleration_threshold:
            inflections.append(i)
    
    return inflections
```

**Alternative Methods**:
- **Second Derivative**: Use second derivative of velocity (jerk)
- **Peak Detection**: Find local maxima/minima in velocity
- **Statistical Outliers**: Flag frames with velocity significantly different from mean
- **Moving Average**: Compare velocity to moving average

**Considerations**:
- **Smoothing**: Apply moving average to reduce noise
- **Thresholds**: Tune based on typical velocity ranges
- **Context**: Consider velocity magnitude, not just change
- **Edge Cases**: Handle first/last frames appropriately

---

## Complete Implementation Structure

### Module: `motion_velocity_detector.py`

```python
class MotionVelocityDetector:
    """
    Detects checkpoint frames based on motion velocity analysis.
    """
    
    def __init__(self, 
                 compression_width: int = 320,
                 dark_threshold: int = 128,
                 velocity_method: str = "centroid",
                 inflection_threshold: float = 0.5):
        """
        Initialize detector with configuration.
        """
        pass
    
    def process_image_pair(self, before_path: str, after_path: str) -> float:
        """
        Process a single before/after image pair and return velocity.
        """
        # 1. Compress images
        # 2. Convert to grayscale
        # 3. Find dark points
        # 4. Calculate velocity
        # 5. Return velocity value
        pass
    
    def process_session(self, session_dir: str, 
                       grouped_actions_file: str = "actions_with_images_grouped.json") -> Dict:
        """
        Process entire session and detect checkpoint frames.
        """
        # 1. Load grouped actions
        # 2. Process each image pair
        # 3. Build velocity sequence
        # 4. Detect inflection points
        # 5. Return checkpoint frames
        pass
    
    def detect_checkpoints(self, velocities: List[float]) -> List[int]:
        """
        Detect checkpoint frames from velocity sequence.
        """
        # Detect inflection points
        pass
```

---

## Integration Points

### 1. Input Data Format

**Source**: `actions_with_images_grouped.json`
```json
{
  "before_image": "frames/0010.png",
  "after_image": "frames/0011.png",
  "actions": [...]
}
```

**Processing**: Extract `before_image` and `after_image` paths, resolve relative to session directory.

### 2. Output Format

**Checkpoint Flags**: Similar to existing `frame_flags.json`
```json
{
  "checkpoint_frame_ids": [10, 25, 42, 67, ...],
  "total_frames": 100,
  "checkpoint_count": 15,
  "checkpoint_percentage": 15.0,
  "velocity_data": [
    {"frame_id": 10, "velocity": 12.5, "is_checkpoint": true},
    {"frame_id": 11, "velocity": 8.3, "is_checkpoint": false},
    ...
  ]
}
```

### 3. Integration with Existing Pipeline

- **Option A**: Standalone script (`detect_motion_checkpoints.py`)
- **Option B**: Integrate into `record_with_flags.py` (real-time)
- **Option C**: Post-processing step (after recording)

**Recommendation**: Option A (standalone) for flexibility and testing.

---

## Configuration Parameters

### Image Processing
- `compression_width`: Target width for compression (default: 320)
- `compression_method`: Resampling method (default: LANCZOS)

### Dark Point Detection
- `dark_threshold`: Grayscale threshold (default: 128)
- `use_adaptive_threshold`: Use Otsu's method (default: False)
- `noise_reduction`: Apply Gaussian blur (default: True)
- `blur_radius`: Gaussian blur radius (default: 3)

### Velocity Calculation
- `velocity_method`: "centroid", "optical_flow", or "feature_matching" (default: "centroid")
- `max_match_distance`: Max distance for feature matching (default: 50)
- `time_delta`: Time between frames in seconds (default: 0.25)

### Inflection Detection
- `acceleration_threshold`: Minimum acceleration change (default: 0.5)
- `smoothing_window`: Moving average window size (default: 3)
- `min_velocity`: Minimum velocity to consider (default: 1.0)

---

## Dependencies

### Required
- `numpy`: Array operations
- `pillow`: Image processing
- `scipy`: Signal processing (for smoothing, peak detection)

### Optional
- `opencv-python`: For optical flow (if using dense method)
- `scikit-image`: Advanced image processing

**Add to requirements.txt**:
```
scipy>=1.10.0
opencv-python>=4.8.0  # Optional, for optical flow
```

---

## Testing Strategy

### Unit Tests
1. **Image Compression**: Verify output dimensions and quality
2. **Grayscale Conversion**: Verify correct luminance calculation
3. **Dark Point Detection**: Test with known images
4. **Velocity Calculation**: Test with synthetic displacements
5. **Inflection Detection**: Test with known velocity patterns

### Integration Tests
1. **End-to-End**: Process sample session
2. **Edge Cases**: Empty images, identical images, extreme velocities
3. **Performance**: Measure processing time per frame pair

### Validation
1. **Compare with existing flags**: Check overlap with action-based flags
2. **Manual review**: Visual inspection of detected checkpoints
3. **Tuning**: Adjust thresholds based on results

---

## Implementation Phases

### Phase 1: Core Components (Week 1)
- [ ] Image compression function
- [ ] Grayscale conversion
- [ ] Dark point detection
- [ ] Basic velocity calculation (centroid method)
- [ ] Unit tests

### Phase 2: Velocity Analysis (Week 1-2)
- [ ] Velocity sequence tracking
- [ ] Inflection point detection
- [ ] Smoothing and noise reduction
- [ ] Integration tests

### Phase 3: Integration (Week 2)
- [ ] Session processing script
- [ ] Output format (checkpoint flags JSON)
- [ ] Integration with existing pipeline
- [ ] Documentation

### Phase 4: Optimization (Week 2-3)
- [ ] Performance optimization
- [ ] Alternative velocity methods (optical flow)
- [ ] Adaptive thresholds
- [ ] Tuning and validation

---

## Example Usage

```python
from motion_velocity_detector import MotionVelocityDetector

# Initialize detector
detector = MotionVelocityDetector(
    compression_width=320,
    dark_threshold=128,
    velocity_method="centroid",
    inflection_threshold=0.5
)

# Process session
session_dir = "data/mbansal_session_001"
results = detector.process_session(session_dir)

# Results contain:
# - checkpoint_frame_ids: List of flagged frame IDs
# - velocity_data: Velocity for each frame pair
# - checkpoint_flags: JSON-compatible dict

# Save checkpoint flags
import json
with open(f"{session_dir}/motion_checkpoint_flags.json", "w") as f:
    json.dump(results["checkpoint_flags"], f, indent=2)
```

---

## Future Enhancements

1. **Multi-scale Analysis**: Analyze at multiple resolutions
2. **Directional Velocity**: Track velocity in x/y directions separately
3. **Temporal Smoothing**: Use Kalman filtering for velocity tracking
4. **Machine Learning**: Train model to classify checkpoints
5. **Real-time Processing**: Integrate into recording pipeline
6. **Visualization**: Generate plots of velocity over time

---

## Notes

- **Performance**: Centroid method processes ~1000 frame pairs/second
- **Accuracy**: Optical flow more accurate but ~10x slower
- **Tuning**: Thresholds may need adjustment based on UI characteristics
- **Hybrid Approach**: Combine with existing action-based flagging for best results
