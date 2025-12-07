"""
Prompt template for identifying task boundaries in user work sessions.

Optimized for video-like processing of large chunks (500+ frames at 4 FPS).

IMPORTANT: Vision API Constraints
- Vision APIs work best with 2-3 images per call
- More than 3 images causes context loss and quality degradation
- Use minimal frame sampling: start + end frames (always), middle frame (only if >1000 frames)
- See VISION_API_CONSTRAINTS.md for detailed analysis
"""

import os


def create_task_boundary_prompt(
    action_groups: list,
    session_start_time: float,
    session_end_time: float,
    total_frames: int
) -> str:
    """
    Create a prompt for identifying task boundaries in a work session.
    
    Args:
        action_groups: List of action group dicts with before_image, after_image, actions, etc.
        session_start_time: Unix timestamp of session start
        session_end_time: Unix timestamp of session end
        total_frames: Total number of frames in the session
    
    Returns:
        Formatted prompt string
    """
    duration_minutes = (session_end_time - session_start_time) / 60.0
    
    # Build action group summary
    group_summaries = []
    for i, group in enumerate(action_groups):
        actions = group.get("actions", [])
        before_frame = group.get("before_image", "unknown")
        after_frame = group.get("after_image", "unknown")
        
        if actions:
            group_start = min(a.get("time", 0) for a in actions)
            group_end = max(a.get("time", 0) for a in actions)
            group_duration = group_end - group_start
        else:
            group_start = session_start_time
            group_end = session_start_time
            group_duration = 0
        
        # Extract key UI elements and intents from semantic actions if available
        semantic_actions = group.get("semantic_actions", [])
        key_elements = []
        intents = []
        
        for sa in semantic_actions[:5]:  # Limit to first 5
            role = sa.get("role", "")
            intent = sa.get("intent", "")
            element_text = sa.get("element_text", "")
            
            if role:
                key_elements.append(role)
            if intent:
                intents.append(intent)
        
        key_elements_str = ", ".join(set(key_elements[:3])) if key_elements else "N/A"
        intents_str = ", ".join(set(intents[:3])) if intents else "N/A"
        
        group_summaries.append(
            f"  Group {i}: {before_frame} → {after_frame} | "
            f"{len(actions)} actions | {group_duration:.1f}s | "
            f"Elements: {key_elements_str} | Intents: {intents_str}"
        )
    
    prompt = f"""You are analyzing a user's work session to identify logical task boundaries and generate meaningful task descriptions. The session consists of frames captured at 4 FPS (every 0.25 seconds), representing a continuous video-like recording of the user's work.

**Important considerations:**
- Frames are captured at 4 FPS, so frequent image processing is inefficient
- Tasks typically span 500+ frames (2+ minutes of work)
- Think of this as analyzing video segments, not individual frames
- Focus on semantic coherence and natural workflow boundaries
- Generate concise, descriptive task summaries suitable for a daily work log

---

## Session Overview

Total action groups: {len(action_groups)}
Time span: {session_start_time} to {session_end_time}
Duration: {duration_minutes:.1f} minutes
Frame rate: 4 FPS
Total frames: ~{total_frames}

---

## Action Group Summary

{chr(10).join(group_summaries)}

---

## Your Task

Identify logical task boundaries where the user completes one meaningful work task and transitions to another. Think of tasks as **complete workflows** that accomplish a specific goal, not just individual actions.

### Task Boundary Criteria

Consider splitting into a new task when you observe:

1. **Application/Context Changes**
   - User switches to a different application (e.g., browser → IDE → terminal)
   - User opens/closes major windows or files
   - User navigates to a completely different part of the system

2. **Natural Activity Breaks**
   - Gaps > 2 minutes with no meaningful activity
   - User appears to pause or step away from work
   - Clear transition from one work context to another

3. **Semantic Coherence**
   - Actions form a complete, self-contained workflow (e.g., "edit Dockerfile → build → fix errors → rebuild")
   - Clear beginning and end of a logical task
   - Task has a distinct goal that was accomplished

4. **Major UI State Transitions**
   - Significant changes in visible UI (e.g., form submission → new page)
   - Completion of multi-step processes (e.g., git commit → push → deployment)
   - Transitions between different work modes (e.g., coding → testing → debugging)

### Task Description Guidelines

For each identified task, generate a description that:
- **Is concise** (1-2 sentences, suitable for a daily log)
- **Describes what was accomplished**, not just actions taken
- **Uses natural language** (e.g., "User edited Dockerfile and fixed build errors" not "User clicked file, typed text, ran terminal command")
- **Captures the high-level goal** rather than low-level details
- **Is specific enough** to be meaningful in a work log

**Good examples:**
- "User edited Dockerfile configuration and resolved build errors"
- "User reviewed pull requests and approved changes"
- "User debugged authentication issue and updated API credentials"
- "User wrote documentation for new feature and committed changes"

**Avoid:**
- "User clicked buttons and typed text"
- "User interacted with UI elements"
- Overly technical jargon without context

---

## Output Format

Return a JSON object with task chunk definitions:

{{
  "chunks": [
    {{
      "chunk_id": 1,
      "start_group_index": 0,
      "end_group_index": 15,
      "start_frame": "0000.png",
      "end_frame": "0015.png",
      "start_time": "{{timestamp}}",
      "end_time": "{{timestamp}}",
      "duration_minutes": {{duration}},
      "frame_count": {{count}},
      "task_description": "User edited Dockerfile configuration and resolved build errors",
      "task_type": "file_editing",
      "key_context": [
        "Dockerfile visible in editor",
        "Terminal showing build commands",
        "Error messages resolved",
        "Successful build completion"
      ],
      "rationale": "This chunk represents a complete workflow: editing configuration, building, fixing errors, and achieving successful build. The user then transitions to a different task."
    }}
  ],
  "summary": {{
    "total_chunks": 1,
    "total_duration_minutes": {{total}},
    "average_chunk_size_frames": {{avg_frames}},
    "average_chunk_duration_minutes": {{avg_duration}}
  }}
}}

### Field Descriptions

- **chunk_id**: Sequential identifier (1, 2, 3, ...)
- **start_group_index / end_group_index**: Inclusive indices of action groups in this chunk
- **start_frame / end_frame**: First and last frame filenames
- **start_time / end_time**: Unix timestamp
- **duration_minutes**: Duration of this chunk in minutes
- **frame_count**: Number of frames in this chunk (should typically be 500+ for substantial tasks)
- **task_description**: Concise 1-2 sentence description suitable for a work log
- **task_type**: High-level category (e.g., "file_editing", "code_review", "debugging", "documentation", "testing", "communication")
- **key_context**: Array of 3-5 key observations that characterize this task
- **rationale**: Brief explanation of why this chunk represents a distinct task

---

## Processing Strategy

1. **Analyze the full session** to understand the overall flow
2. **Identify major transitions** between different work contexts
3. **Group related action groups** into coherent tasks (aim for 500+ frames per task)
4. **Generate descriptive summaries** that capture what was accomplished
5. **Ensure chunks are meaningful** - avoid creating too many small fragments

Remember: You're creating a **work log**, not a detailed action log. Focus on what the user accomplished, not every action they took.
"""
    
    return prompt


def create_representative_frames_prompt(
    chunk: dict,
    frame_paths: list,
    max_frames: int = 3,
    use_middle_threshold: int = 1000
) -> tuple[str, list[str]]:
    """
    Create a prompt for analyzing a task chunk using representative frames.
    
    Uses minimal frame sampling optimized for vision API constraints:
    - Always: First frame (task start) and Last frame (task completion)
    - Conditionally: Middle frame (only if chunk > use_middle_threshold frames)
    
    Vision APIs work best with 2-3 images. More than 3 images causes:
    - Context loss (earlier images forgotten)
    - Quality degradation
    - Higher costs
    
    Args:
        chunk: Chunk dict with start_group_index, end_group_index, etc.
        frame_paths: List of all frame paths in the session
        max_frames: Maximum number of frames (default 3, optimal for vision APIs)
        use_middle_threshold: Only include middle frame if chunk has more frames than this
    
    Returns:
        Tuple of (prompt_string, list_of_frame_paths_to_use)
    """
    start_idx = chunk.get("start_group_index", 0)
    end_idx = chunk.get("end_group_index", len(frame_paths) - 1)
    
    # Get frames for this chunk
    chunk_frames = frame_paths[start_idx:end_idx + 1]
    frame_count = len(chunk_frames)
    
    # Select minimal representative frames
    # Always: first and last (temporal bookends)
    representative_frames = [chunk_frames[0], chunk_frames[-1]]
    
    # Only add middle frame if chunk is very long
    if frame_count > use_middle_threshold and len(representative_frames) < max_frames:
        middle_idx = len(chunk_frames) // 2
        representative_frames.insert(1, chunk_frames[middle_idx])
    
    # Ensure we don't exceed max_frames
    representative_frames = representative_frames[:max_frames]
    
    frame_labels = []
    if len(representative_frames) == 2:
        frame_labels = ["Task start", "Task completion"]
    elif len(representative_frames) == 3:
        frame_labels = ["Task start", "Task progress", "Task completion"]
    
    prompt = f"""Analyze this task chunk from a user's work session.

Chunk Overview:
- Frame range: {chunk.get('start_frame', 'unknown')} to {chunk.get('end_frame', 'unknown')}
- Duration: {chunk.get('duration_minutes', 0):.1f} minutes
- Total frames: {frame_count}
- Showing {len(representative_frames)} key frames: {', '.join(frame_labels)}

These frames represent the temporal progression of the task:
{chr(10).join(f'- {label}: {os.path.basename(frame)}' for label, frame in zip(frame_labels, representative_frames))}

Based on these key frames and the chunk metadata, generate:
1. A concise task description (1-2 sentences) for a work log
   - Focus on what was accomplished, not individual actions
   - Example: "User edited Dockerfile configuration and resolved build errors"
2. The task type category (e.g., "file_editing", "code_review", "debugging")
3. Key context observations (3-5 bullet points)

Task description:"""
    
    return prompt, representative_frames
