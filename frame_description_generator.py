"""
Frame Description Generator

Generates natural language descriptions of frames using Grok Vision API.
Focuses on describing what's happening visually in the frames.
"""

import os
import base64
import json
import time
from typing import List, Dict, Any, Optional
from tqdm import tqdm

# Load .env file if it exists
env_file = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_file):
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ[key.strip()] = value.strip()

try:
    from xai_sdk import Client
    from xai_sdk.chat import user, image
except ImportError:
    raise ImportError("Please install xai_sdk: pip install xai-sdk")


def encode_image(file_path: str) -> str:
    """Encode local image to base64 data URL."""
    with open(file_path, "rb") as f:
        data = base64.b64encode(f.read()).decode('utf-8')
    ext = os.path.splitext(file_path)[1].lower()
    mime = "jpeg" if ext in [".jpg", ".jpeg"] else "png" if ext == ".png" else "webp"
    return f"data:image/{mime};base64,{data}"


def describe_single_frame(
    client: Client,
    frame_path: str,
    frame_id: int,
    model: str = "grok-2-vision-1212",
    detail: str = "high",
    max_retries: int = 3
) -> str:
    """
    Generate a description for a single frame.
    
    Args:
        client: xAI SDK client
        frame_path: Path to frame image
        frame_id: Frame ID number
        model: Grok model to use
        detail: Image detail level ("low", "high", "auto")
        max_retries: Maximum number of retries on failure
        
    Returns:
        Natural language description of what's happening in the frame
    """
    if not os.path.exists(frame_path):
        return f"Error: Frame not found: {frame_path}"
    
    prompt = (
        "You are an expert UI/UX analyst analyzing a screenshot from a user's work session.\n\n"
        "Describe what you see in this screenshot in clear, natural language. Focus on:\n"
        "- What application or website is visible\n"
        "- What the user is currently viewing or working on\n"
        "- Key UI elements, content, or information visible on screen\n"
        "- The overall context and state of the interface\n\n"
        "Provide a concise but informative description (2-3 sentences) of what's happening in this frame."
    )
    
    encoded_image = encode_image(frame_path)
    
    # Call API with retries
    for attempt in range(max_retries):
        try:
            chat = client.chat.create(model=model)
            chat.append(user(
                image(encoded_image, detail=detail),
                prompt
            ))
            response = chat.sample()
            return response.content.strip()
        except Exception as e:
            if attempt == max_retries - 1:
                raise RuntimeError(f"Failed to get description after {max_retries} attempts: {e}")
            print(f"  Retry {attempt + 1}/{max_retries}: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
    
    raise RuntimeError("Failed after all retries")


def describe_frame_sequence(
    client: Client,
    frame_paths: List[str],
    frame_ids: List[int],
    model: str = "grok-2-vision-1212",
    detail: str = "high",
    max_retries: int = 3
) -> str:
    """
    Generate a description for a sequence of frames showing progression.
    
    Args:
        client: xAI SDK client
        frame_paths: List of paths to frame images
        frame_ids: List of frame IDs corresponding to frame_paths
        model: Grok model to use
        detail: Image detail level ("low", "high", "auto")
        max_retries: Maximum number of retries on failure
        
    Returns:
        Natural language description of what changed between frames
    """
    # Verify all frames exist
    for i, frame_path in enumerate(frame_paths):
        if not os.path.exists(frame_path):
            return f"Error: Frame not found: {frame_path}"
    
    num_frames = len(frame_paths)
    
    # Build the prompt
    prompt = (
        "You are an expert UI/UX analyst analyzing a sequence of screenshots from a user's work session.\n\n"
        f"Below are {num_frames} consecutive frames captured at 4 FPS (0.25 seconds apart).\n\n"
        "Your job: Describe in clear, chronological natural language what changed between these frames, "
        "what actions the user likely took, and what happened on screen. "
        "Focus on the progression from the first frame to the last frame.\n\n"
        "Provide a concise but detailed description (2-4 sentences) of what happened during this frame sequence."
    )
    
    # Encode all images
    encoded_images = [encode_image(fp) for fp in frame_paths]
    
    # Build content with images and text using xai_sdk helpers
    content_parts = []
    for i, (img_url, frame_id) in enumerate(zip(encoded_images, frame_ids)):
        content_parts.append(image(img_url, detail=detail))
        content_parts.append(f"Frame {frame_id}: Frame {i+1} of {num_frames}")
    
    content_parts.append(prompt)
    
    # Call API with retries
    for attempt in range(max_retries):
        try:
            chat = client.chat.create(model=model)
            chat.append(user(*content_parts))
            response = chat.sample()
            return response.content.strip()
        except Exception as e:
            if attempt == max_retries - 1:
                raise RuntimeError(f"Failed to get description after {max_retries} attempts: {e}")
            print(f"  Retry {attempt + 1}/{max_retries}: {e}")
            time.sleep(2 ** attempt)  # Exponential backoff
    
    raise RuntimeError("Failed after all retries")


def generate_frame_descriptions(
    aligned_pairs_file: str,
    output_file: str,
    api_key: Optional[str] = None,
    model: str = "grok-2-vision-1212",
    detail: str = "high",
    use_sequences: bool = True,
    sequence_length: int = 4,
    checkpoint_interval: int = 50,
    resume: bool = True
):
    """
    Generate descriptions for frames from aligned pairs.
    
    Args:
        aligned_pairs_file: Input JSONL with aligned frame-action pairs
        output_file: Output JSONL with frame descriptions
        api_key: xAI API key (or set XAI_API_KEY or GROK_API_KEY env var)
        model: Grok model to use
        detail: Image detail level
        use_sequences: If True, describe sequences of frames; if False, describe individual frames
        sequence_length: Number of frames per sequence (if use_sequences=True)
        checkpoint_interval: Save progress every N frames
        resume: Skip already processed frames
    """
    # Load aligned pairs
    print(f"Loading aligned pairs from {aligned_pairs_file}...")
    pairs = []
    with open(aligned_pairs_file, "r") as f:
        for line in f:
            if line.strip():
                pairs.append(json.loads(line))
    print(f"Loaded {len(pairs)} pairs")
    
    # Load existing descriptions if resuming
    existing_frames = set()
    if resume and os.path.exists(output_file):
        print("Loading existing frame descriptions...")
        with open(output_file, "r") as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    frame_path = data.get("frame_path")
                    if frame_path:
                        existing_frames.add(frame_path)
        print(f"Found {len(existing_frames)} already processed")
    
    # Initialize client
    api_key = api_key or os.getenv("XAI_API_KEY") or os.getenv("GROK_API_KEY")
    if not api_key:
        raise ValueError("XAI_API_KEY or GROK_API_KEY not found. Set environment variable or pass api_key parameter.")
    
    client = Client(api_key=api_key)
    
    # Process frames
    successful = 0
    failed = 0
    
    print(f"\nGenerating frame descriptions (mode: {'sequences' if use_sequences else 'individual'})...")
    
    if use_sequences:
        # Process in sequences
        i = 0
        while i < len(pairs):
            # Get sequence of frames
            sequence_pairs = pairs[i:i+sequence_length]
            
            # Check if all frames in sequence are already processed
            if all(p.get("frame_path") in existing_frames for p in sequence_pairs):
                i += sequence_length
                continue
            
            # Get frame paths and IDs
            frame_paths = [p.get("frame_path") for p in sequence_pairs if p.get("frame_path")]
            frame_ids = [p.get("frame_idx", i+j) for j, p in enumerate(sequence_pairs)]
            
            if not frame_paths:
                i += sequence_length
                continue
            
            # Verify all frames exist
            if not all(os.path.exists(fp) for fp in frame_paths):
                print(f"  Warning: Some frames not found in sequence starting at {i}")
                failed += len(sequence_pairs)
                i += sequence_length
                continue
            
            try:
                # Generate description for sequence
                description = describe_frame_sequence(
                    client=client,
                    frame_paths=frame_paths,
                    frame_ids=frame_ids,
                    model=model,
                    detail=detail
                )
                
                # Create entries for each frame in sequence
                for j, pair in enumerate(sequence_pairs):
                    frame_path = pair.get("frame_path")
                    if frame_path and frame_path not in existing_frames:
                        result = {
                            **pair,
                            "frame_description": description,
                            "sequence_start_idx": i,
                            "sequence_length": len(sequence_pairs),
                            "frame_in_sequence": j
                        }
                        
                        # Append to output file
                        with open(output_file, "a") as f:
                            f.write(json.dumps(result) + "\n")
                        
                        successful += 1
                
                # Small delay to avoid rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                print(f"  Error processing sequence starting at {i}: {e}")
                failed += len(sequence_pairs)
            
            i += sequence_length
            
            # Checkpoint
            if i % checkpoint_interval == 0:
                print(f"\nCheckpoint: {i}/{len(pairs)} processed")
                print(f"  Successful: {successful}, Failed: {failed}")
    
    else:
        # Process individual frames
        pairs_to_process = [p for p in pairs if p.get("frame_path") not in existing_frames]
        print(f"Processing {len(pairs_to_process)} new frames")
        
        for i, pair in enumerate(tqdm(pairs_to_process, desc="Describing frames")):
            frame_path = pair.get("frame_path")
            frame_idx = pair.get("frame_idx", i)
            
            if not frame_path or not os.path.exists(frame_path):
                print(f"  Warning: Frame not found: {frame_path}")
                failed += 1
                continue
            
            try:
                # Generate description for single frame
                description = describe_single_frame(
                    client=client,
                    frame_path=frame_path,
                    frame_id=frame_idx,
                    model=model,
                    detail=detail
                )
                
                # Create result entry
                result = {
                    **pair,
                    "frame_description": description
                }
                
                # Append to output file
                with open(output_file, "a") as f:
                    f.write(json.dumps(result) + "\n")
                
                successful += 1
                
                # Small delay to avoid rate limiting
                time.sleep(0.3)
                
                # Checkpoint
                if (i + 1) % checkpoint_interval == 0:
                    print(f"\nCheckpoint: {i + 1}/{len(pairs_to_process)} processed")
                    print(f"  Successful: {successful}, Failed: {failed}")
            
            except Exception as e:
                print(f"  Error processing {frame_path}: {e}")
                failed += 1
    
    print(f"\nCompleted frame description generation!")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Output saved to: {output_file}")
