#!/usr/bin/env python3
"""
Motion Velocity-Based Checkpoint Detection

Detects checkpoint frames by analyzing motion velocity of dark points
between before/after image pairs. Identifies inflection points where
velocity changes significantly, indicating action boundaries.
"""

import os
import json
import numpy as np
from typing import List, Tuple, Dict, Any, Optional
from PIL import Image
from tqdm import tqdm

# Optional scipy imports with fallbacks
try:
    from scipy.ndimage import gaussian_filter
    from scipy.signal import find_peaks
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False
    def gaussian_filter(arr, sigma):
        """Placeholder - scipy required for noise reduction."""
        raise ImportError("scipy required for noise reduction. Install scipy or disable noise_reduction.")
    
    def find_peaks(data, height=None):
        """Fallback peak detection using simple local maxima."""
        peaks = []
        for i in range(1, len(data) - 1):
            if data[i] > data[i-1] and data[i] > data[i+1]:
                if height is None or data[i] >= height:
                    peaks.append(i)
        return np.array(peaks), {}



class MotionVelocityDetector:
    """
    Detects checkpoint frames based on motion velocity analysis.
    """
    
    def __init__(
        self,
        compression_width: int = 320,
        dark_threshold: int = 128,
        use_adaptive_threshold: bool = False,
        noise_reduction: bool = True,
        blur_radius: float = 3.0,
        velocity_method: str = "centroid",
        time_delta: float = 0.25,
        acceleration_threshold: float = 0.5,
        smoothing_window: int = 3,
        min_velocity: float = 1.0
    ):
        """
        Initialize detector with configuration.
        
        Args:
            compression_width: Target width for image compression
            dark_threshold: Grayscale threshold for dark point detection (0-255)
            use_adaptive_threshold: Use Otsu's method for adaptive thresholding
            noise_reduction: Apply Gaussian blur before thresholding
            blur_radius: Gaussian blur radius
            velocity_method: "centroid" (default), "optical_flow", or "feature_matching"
            time_delta: Time between frames in seconds (default 0.25 for 4 FPS)
            acceleration_threshold: Minimum acceleration change to flag as checkpoint
            smoothing_window: Moving average window size for velocity smoothing
            min_velocity: Minimum velocity to consider (filters out noise)
        """
        self.compression_width = compression_width
        self.dark_threshold = dark_threshold
        self.use_adaptive_threshold = use_adaptive_threshold
        self.noise_reduction = noise_reduction
        self.blur_radius = blur_radius
        self.velocity_method = velocity_method
        self.time_delta = time_delta
        self.acceleration_threshold = acceleration_threshold
        self.smoothing_window = smoothing_window
        self.min_velocity = min_velocity
        
        # Validate velocity method
        if velocity_method not in ["centroid", "optical_flow", "feature_matching"]:
            raise ValueError(f"Unknown velocity_method: {velocity_method}")
        
        # Check for OpenCV if using optical flow
        if velocity_method == "optical_flow":
            try:
                import cv2
                self.cv2 = cv2
            except ImportError:
                raise ImportError("opencv-python required for optical_flow method. Install with: pip install opencv-python")
    
    def compress_image(self, image_path: str) -> Image.Image:
        """
        Compress image to target width while maintaining aspect ratio.
        
        Args:
            image_path: Path to original image
            
        Returns:
            Compressed PIL Image
        """
        img = Image.open(image_path)
        aspect_ratio = img.height / img.width
        target_height = int(self.compression_width * aspect_ratio)
        return img.resize((self.compression_width, target_height), Image.LANCZOS)
    
    def to_grayscale(self, image: Image.Image) -> np.ndarray:
        """
        Convert PIL Image to grayscale numpy array.
        
        Args:
            image: PIL Image (RGB or grayscale)
            
        Returns:
            2D numpy array of grayscale values (0-255)
        """
        if image.mode != 'L':
            image = image.convert('L')
        return np.array(image, dtype=np.uint8)
    
    def find_dark_points(
        self, 
        grayscale: np.ndarray,
        threshold: Optional[int] = None
    ) -> List[Tuple[int, int]]:
        """
        Find coordinates of dark points in grayscale image.
        
        Args:
            grayscale: 2D numpy array of grayscale values
            threshold: Grayscale threshold (0-255). If None, uses self.dark_threshold
            
        Returns:
            List of (x, y) coordinates of dark points
        """
        if threshold is None:
            threshold = self.dark_threshold
        
        # Apply noise reduction if enabled
        if self.noise_reduction:
            if not HAS_SCIPY:
                import warnings
                warnings.warn("scipy required for noise reduction. Skipping noise reduction. Install scipy or disable noise_reduction.")
            else:
                grayscale = gaussian_filter(grayscale.astype(float), sigma=self.blur_radius)
                grayscale = grayscale.astype(np.uint8)
        
        # Adaptive thresholding using Otsu's method
        if self.use_adaptive_threshold:
            try:
                import cv2
                threshold_value, _ = cv2.threshold(grayscale, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                dark_mask = grayscale < threshold_value
            except ImportError:
                # Fallback to fixed threshold if OpenCV not available
                dark_mask = grayscale < threshold
        else:
            dark_mask = grayscale < threshold
        
        # Extract coordinates
        y_coords, x_coords = np.where(dark_mask)
        dark_points = list(zip(x_coords, y_coords))
        
        return dark_points
    
    def calculate_centroid(self, points: List[Tuple[int, int]]) -> Optional[np.ndarray]:
        """
        Calculate centroid of a list of points.
        
        Args:
            points: List of (x, y) coordinates
            
        Returns:
            Centroid as numpy array [x, y], or None if empty
        """
        if not points:
            return None
        points_array = np.array(points)
        return np.mean(points_array, axis=0)
    
    def calculate_velocity_centroid(
        self,
        before_points: List[Tuple[int, int]],
        after_points: List[Tuple[int, int]]
    ) -> float:
        """
        Calculate velocity using centroid displacement method.
        
        Args:
            before_points: Dark points from before image
            after_points: Dark points from after image
            
        Returns:
            Velocity magnitude in pixels/second
        """
        before_centroid = self.calculate_centroid(before_points)
        after_centroid = self.calculate_centroid(after_points)
        
        if before_centroid is None or after_centroid is None:
            return 0.0
        
        displacement = np.linalg.norm(after_centroid - before_centroid)
        velocity = displacement / self.time_delta
        
        return velocity
    
    def calculate_velocity_optical_flow(
        self,
        before_gray: np.ndarray,
        after_gray: np.ndarray
    ) -> float:
        """
        Calculate velocity using dense optical flow.
        
        Args:
            before_gray: Grayscale before image
            after_gray: Grayscale after image
            
        Returns:
            Average velocity magnitude in pixels/second
        """
        # Calculate optical flow
        flow = self.cv2.calcOpticalFlowFarneback(
            before_gray, after_gray, None,
            pyr_scale=0.5,
            levels=3,
            winsize=15,
            iterations=3,
            poly_n=5,
            poly_sigma=1.2,
            flags=0
        )
        
        # Calculate magnitude of flow vectors
        magnitude = np.sqrt(flow[..., 0]**2 + flow[..., 1]**2)
        
        # Return mean velocity
        mean_magnitude = np.mean(magnitude)
        velocity = mean_magnitude / self.time_delta
        
        return velocity
    
    def calculate_velocity_feature_matching(
        self,
        before_points: List[Tuple[int, int]],
        after_points: List[Tuple[int, int]],
        max_distance: int = 50
    ) -> float:
        """
        Calculate velocity using feature matching (nearest neighbor).
        
        Args:
            before_points: Dark points from before image
            after_points: Dark points from after image
            max_distance: Maximum distance for matching
            
        Returns:
            Average velocity magnitude in pixels/second
        """
        if not before_points or not after_points:
            return 0.0
        
        # Convert to numpy arrays for efficient computation
        before_array = np.array(before_points)
        after_array = np.array(after_points)
        
        # Calculate distances between all pairs
        distances = []
        for bp in before_points:
            bp_array = np.array(bp)
            dists = np.sqrt(np.sum((after_array - bp_array)**2, axis=1))
            min_dist = np.min(dists)
            min_idx = np.argmin(dists)
            
            if min_dist < max_distance:
                distances.append(min_dist)
        
        if not distances:
            return 0.0
        
        # Calculate average displacement
        avg_displacement = np.mean(distances)
        velocity = avg_displacement / self.time_delta
        
        return velocity
    
    def process_image_pair(
        self,
        before_path: str,
        after_path: str
    ) -> float:
        """
        Process a single before/after image pair and return velocity.
        
        Args:
            before_path: Path to before image
            after_path: Path to after image
            
        Returns:
            Velocity magnitude in pixels/second
        """
        # Compress images
        before_img = self.compress_image(before_path)
        after_img = self.compress_image(after_path)
        
        # Convert to grayscale
        before_gray = self.to_grayscale(before_img)
        after_gray = self.to_grayscale(after_img)
        
        # Calculate velocity based on method
        if self.velocity_method == "centroid":
            before_points = self.find_dark_points(before_gray)
            after_points = self.find_dark_points(after_gray)
            velocity = self.calculate_velocity_centroid(before_points, after_points)
        elif self.velocity_method == "optical_flow":
            velocity = self.calculate_velocity_optical_flow(before_gray, after_gray)
        elif self.velocity_method == "feature_matching":
            before_points = self.find_dark_points(before_gray)
            after_points = self.find_dark_points(after_gray)
            velocity = self.calculate_velocity_feature_matching(before_points, after_points)
        else:
            raise ValueError(f"Unknown velocity_method: {self.velocity_method}")
        
        return velocity
    
    def smooth_velocities(self, velocities: List[float]) -> List[float]:
        """
        Apply moving average smoothing to velocity sequence.
        
        Args:
            velocities: List of velocity values
            
        Returns:
            Smoothed velocity list
        """
        if len(velocities) < self.smoothing_window:
            return velocities
        
        smoothed = []
        for i in range(len(velocities)):
            start_idx = max(0, i - self.smoothing_window // 2)
            end_idx = min(len(velocities), i + self.smoothing_window // 2 + 1)
            window = velocities[start_idx:end_idx]
            smoothed.append(np.mean(window))
        
        return smoothed
    
    def detect_inflection_points(self, velocities: List[float]) -> List[int]:
        """
        Detect inflection points in velocity sequence.
        
        Args:
            velocities: List of velocity values for consecutive frame pairs
            
        Returns:
            List of frame indices (0-indexed) where inflections occur
        """
        if len(velocities) < 2:
            return []
        
        # Smooth velocities
        smoothed_velocities = self.smooth_velocities(velocities)
        
        # Filter out velocities below minimum threshold
        filtered_velocities = [
            v if v >= self.min_velocity else 0.0 
            for v in smoothed_velocities
        ]
        
        inflections = []
        
        # Calculate accelerations
        accelerations = []
        for i in range(1, len(filtered_velocities)):
            acceleration = filtered_velocities[i] - filtered_velocities[i-1]
            accelerations.append(acceleration)
        
        # Detect sign changes and large accelerations
        for i in range(1, len(accelerations)):
            # Check for sign change (inflection)
            if (accelerations[i] > 0 and accelerations[i-1] < 0) or \
               (accelerations[i] < 0 and accelerations[i-1] > 0):
                inflections.append(i)
            
            # Check for large acceleration change
            if abs(accelerations[i]) > self.acceleration_threshold:
                if i not in inflections:
                    inflections.append(i)
        
        # Also detect peaks and valleys
        try:
            # Find peaks (local maxima)
            peaks_result = find_peaks(filtered_velocities, height=self.min_velocity)
            if isinstance(peaks_result, tuple):
                peaks, _ = peaks_result
            else:
                peaks = peaks_result
            inflections.extend(peaks.tolist() if hasattr(peaks, 'tolist') else list(peaks))
            
            # Find valleys (local minima) by inverting
            if filtered_velocities:
                inverted = [-v for v in filtered_velocities]
                max_val = max(filtered_velocities) if filtered_velocities else 0
                valleys_result = find_peaks(inverted, height=-max_val)
                if isinstance(valleys_result, tuple):
                    valleys, _ = valleys_result
                else:
                    valleys = valleys_result
                inflections.extend(valleys.tolist() if hasattr(valleys, 'tolist') else list(valleys))
        except Exception as e:
            # If peak detection fails, continue with acceleration-based detection
            pass
        
        # Remove duplicates and sort
        inflections = sorted(list(set(inflections)))
        
        return inflections
    
    def process_session(
        self,
        session_dir: str,
        grouped_actions_file: str = "actions_with_images_grouped.json"
    ) -> Dict[str, Any]:
        """
        Process entire session and detect checkpoint frames.
        
        Args:
            session_dir: Path to session directory
            grouped_actions_file: Name of grouped actions JSON file
            
        Returns:
            Dictionary containing:
            - checkpoint_frame_ids: List of flagged frame IDs
            - velocity_data: List of velocity info for each frame pair
            - checkpoint_flags: JSON-compatible dict for saving
        """
        session_dir = os.path.abspath(session_dir)
        grouped_file_path = os.path.join(session_dir, grouped_actions_file)
        
        if not os.path.exists(grouped_file_path):
            raise FileNotFoundError(f"Grouped actions file not found: {grouped_file_path}")
        
        # Load grouped actions
        with open(grouped_file_path, 'r') as f:
            grouped_actions = json.load(f)
        
        if not grouped_actions:
            return {
                "checkpoint_frame_ids": [],
                "velocity_data": [],
                "checkpoint_flags": {
                    "checkpoint_frame_ids": [],
                    "total_frames": 0,
                    "checkpoint_count": 0,
                    "checkpoint_percentage": 0.0
                }
            }
        
        # Process each image pair
        velocities = []
        velocity_data = []
        
        print(f"Processing {len(grouped_actions)} image pairs...")
        for idx, group in enumerate(tqdm(grouped_actions, desc="Calculating velocities")):
            before_image = group.get("before_image", "")
            after_image = group.get("after_image", "")
            
            if not before_image or not after_image:
                velocities.append(0.0)
                velocity_data.append({
                    "frame_id": idx,
                    "before_image": before_image,
                    "after_image": after_image,
                    "velocity": 0.0,
                    "is_checkpoint": False
                })
                continue
            
            # Resolve image paths
            before_path = os.path.join(session_dir, before_image)
            after_path = os.path.join(session_dir, after_image)
            
            # Check if images exist
            if not os.path.exists(before_path) or not os.path.exists(after_path):
                velocities.append(0.0)
                velocity_data.append({
                    "frame_id": idx,
                    "before_image": before_image,
                    "after_image": after_image,
                    "velocity": 0.0,
                    "is_checkpoint": False,
                    "error": "Image not found"
                })
                continue
            
            # Calculate velocity
            try:
                velocity = self.process_image_pair(before_path, after_path)
                velocities.append(velocity)
                
                velocity_data.append({
                    "frame_id": idx,
                    "before_image": before_image,
                    "after_image": after_image,
                    "velocity": float(velocity),
                    "is_checkpoint": False  # Will be set later
                })
            except Exception as e:
                print(f"Error processing pair {idx}: {e}")
                velocities.append(0.0)
                velocity_data.append({
                    "frame_id": idx,
                    "before_image": before_image,
                    "after_image": after_image,
                    "velocity": 0.0,
                    "is_checkpoint": False,
                    "error": str(e)
                })
        
        # Detect inflection points
        inflection_indices = self.detect_inflection_points(velocities)
        
        # Map inflection indices to actual frame IDs
        # Inflection indices are 0-indexed relative to velocity list
        # We need to map them to the actual frame IDs from the grouped actions
        checkpoint_frame_ids = []
        
        for inflection_idx in inflection_indices:
            if inflection_idx < len(grouped_actions):
                # Get the frame ID from the after_image
                group = grouped_actions[inflection_idx]
                after_image = group.get("after_image", "")
                
                # Extract frame ID from path (e.g., "frames/0010.png" -> 10)
                try:
                    frame_filename = os.path.basename(after_image)
                    frame_id = int(frame_filename.replace(".png", ""))
                    checkpoint_frame_ids.append(frame_id)
                    
                    # Mark in velocity_data
                    if inflection_idx < len(velocity_data):
                        velocity_data[inflection_idx]["is_checkpoint"] = True
                except (ValueError, AttributeError):
                    # Fallback: use index as frame ID
                    checkpoint_frame_ids.append(inflection_idx)
        
        # Remove duplicates and sort
        checkpoint_frame_ids = sorted(list(set(checkpoint_frame_ids)))
        
        # Determine total frames
        # Try to get from metadata.json first, then from max frame ID, then from count
        total_frames = len(grouped_actions)
        metadata_path = os.path.join(session_dir, "metadata.json")
        if os.path.exists(metadata_path):
            try:
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                    total_frames = metadata.get("num_frames", total_frames)
            except:
                pass
        
        # If we have checkpoint frames, ensure total_frames is at least max(checkpoint_frame_ids) + 1
        if checkpoint_frame_ids:
            max_frame_id = max(checkpoint_frame_ids)
            total_frames = max(total_frames, max_frame_id + 1)
        
        # Create checkpoint flags dict
        checkpoint_flags = {
            "checkpoint_frame_ids": checkpoint_frame_ids,
            "total_frames": total_frames,
            "checkpoint_count": len(checkpoint_frame_ids),
            "checkpoint_percentage": (len(checkpoint_frame_ids) / total_frames * 100) if total_frames > 0 else 0.0,
            "detection_method": "motion_velocity",
            "config": {
                "compression_width": self.compression_width,
                "dark_threshold": self.dark_threshold,
                "velocity_method": self.velocity_method,
                "acceleration_threshold": self.acceleration_threshold,
                "smoothing_window": self.smoothing_window,
                "min_velocity": self.min_velocity
            }
        }
        
        return {
            "checkpoint_frame_ids": checkpoint_frame_ids,
            "velocity_data": velocity_data,
            "checkpoint_flags": checkpoint_flags
        }
