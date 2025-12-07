#!/usr/bin/env python3
"""
Detect Motion-Based Checkpoints

Standalone script to detect checkpoint frames based on motion velocity analysis.
Processes session data and generates checkpoint flags JSON file.
"""

import os
import json
import argparse
from pathlib import Path
from motion_velocity_detector import MotionVelocityDetector


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Detect checkpoint frames using motion velocity analysis"
    )
    parser.add_argument(
        "session_dir",
        help="Path to session directory (e.g., data/mbansal_session_001)"
    )
    parser.add_argument(
        "--grouped-actions-file",
        default="actions_with_images_grouped.json",
        help="Name of grouped actions JSON file (default: actions_with_images_grouped.json)"
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output file path (default: session_dir/motion_checkpoint_flags.json)"
    )
    parser.add_argument(
        "--compression-width",
        type=int,
        default=320,
        help="Target width for image compression (default: 320)"
    )
    parser.add_argument(
        "--dark-threshold",
        type=int,
        default=128,
        help="Grayscale threshold for dark point detection (0-255, default: 128)"
    )
    parser.add_argument(
        "--velocity-method",
        choices=["centroid", "optical_flow", "feature_matching"],
        default="centroid",
        help="Velocity calculation method (default: centroid)"
    )
    parser.add_argument(
        "--acceleration-threshold",
        type=float,
        default=0.5,
        help="Minimum acceleration change to flag as checkpoint (default: 0.5)"
    )
    parser.add_argument(
        "--smoothing-window",
        type=int,
        default=3,
        help="Moving average window size for velocity smoothing (default: 3)"
    )
    parser.add_argument(
        "--min-velocity",
        type=float,
        default=1.0,
        help="Minimum velocity to consider (default: 1.0)"
    )
    parser.add_argument(
        "--use-adaptive-threshold",
        action="store_true",
        help="Use Otsu's method for adaptive thresholding"
    )
    parser.add_argument(
        "--no-noise-reduction",
        action="store_true",
        help="Disable Gaussian blur noise reduction"
    )
    parser.add_argument(
        "--blur-radius",
        type=float,
        default=3.0,
        help="Gaussian blur radius for noise reduction (default: 3.0)"
    )
    parser.add_argument(
        "--save-velocity-data",
        action="store_true",
        help="Save detailed velocity data to separate JSON file"
    )
    
    args = parser.parse_args()
    
    # Validate session directory
    session_dir = os.path.abspath(args.session_dir)
    if not os.path.isdir(session_dir):
        print(f"Error: Session directory not found: {session_dir}")
        return 1
    
    # Initialize detector
    print("Initializing motion velocity detector...")
    detector = MotionVelocityDetector(
        compression_width=args.compression_width,
        dark_threshold=args.dark_threshold,
        use_adaptive_threshold=args.use_adaptive_threshold,
        noise_reduction=not args.no_noise_reduction,
        blur_radius=args.blur_radius,
        velocity_method=args.velocity_method,
        acceleration_threshold=args.acceleration_threshold,
        smoothing_window=args.smoothing_window,
        min_velocity=args.min_velocity
    )
    
    print(f"Configuration:")
    print(f"  Compression width: {args.compression_width}")
    print(f"  Dark threshold: {args.dark_threshold}")
    print(f"  Velocity method: {args.velocity_method}")
    print(f"  Acceleration threshold: {args.acceleration_threshold}")
    print(f"  Smoothing window: {args.smoothing_window}")
    print(f"  Min velocity: {args.min_velocity}")
    print()
    
    # Process session
    try:
        results = detector.process_session(
            session_dir=session_dir,
            grouped_actions_file=args.grouped_actions_file
        )
    except Exception as e:
        print(f"Error processing session: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Determine output file
    output_file = args.output
    if output_file is None:
        output_file = os.path.join(session_dir, "motion_checkpoint_flags.json")
    
    # Save checkpoint flags
    checkpoint_flags = results["checkpoint_flags"]
    with open(output_file, 'w') as f:
        json.dump(checkpoint_flags, f, indent=2)
    
    print(f"\n✓ Saved checkpoint flags to: {output_file}")
    print(f"\nResults:")
    print(f"  Total frames: {checkpoint_flags['total_frames']}")
    print(f"  Checkpoint frames: {checkpoint_flags['checkpoint_count']}")
    print(f"  Checkpoint percentage: {checkpoint_flags['checkpoint_percentage']:.2f}%")
    
    # Save velocity data if requested
    if args.save_velocity_data:
        velocity_file = os.path.join(session_dir, "motion_velocity_data.json")
        with open(velocity_file, 'w') as f:
            json.dump(results["velocity_data"], f, indent=2)
        print(f"\n✓ Saved velocity data to: {velocity_file}")
    
    # Print sample checkpoint frame IDs
    checkpoint_ids = results["checkpoint_frame_ids"]
    if checkpoint_ids:
        print(f"\nSample checkpoint frame IDs: {checkpoint_ids[:10]}")
        if len(checkpoint_ids) > 10:
            print(f"  ... and {len(checkpoint_ids) - 10} more")
    
    return 0


if __name__ == "__main__":
    exit(main())
