# Task Boundary Identification Prompt

## Context
You are analyzing a user's work session to identify logical task boundaries and generate meaningful task descriptions. The session consists of frames captured at 4 FPS (every 0.25 seconds), representing a continuous video-like recording of the user's work.

**Important considerations:**
- Frames are captured at 4 FPS, so frequent image processing is inefficient
- Tasks typically span 500+ frames (2+ minutes of work)
- Think of this as analyzing video segments, not individual frames
- Focus on semantic coherence and natural workflow boundaries
- Generate concise, descriptive task summaries suitable for a daily work log

---

## Session Overview

```
Total action groups: {N}
Time span: {start_time} to {end_time}
Duration: {duration} minutes
Frame rate: 4 FPS
Total frames: ~{total_frames}
```

---

## Action Group Summary

For each action group, you have:
- **Frame transitions**: `{before_frame}` → `{after_frame}`
- **Action count**: {num_actions} actions
- **Time span**: {group_start_time} to {group_end_time} ({group_duration}s)
- **Key UI elements**: {key_elements}
- **Semantic intents**: {intents}

[Action groups are presented in chronological order]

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

```json
{
  "chunks": [
    {
      "chunk_id": 1,
      "start_group_index": 0,
      "end_group_index": 15,
      "start_frame": "0000.png",
      "end_frame": "0015.png",
      "start_time": "{timestamp}",
      "end_time": "{timestamp}",
      "duration_minutes": {duration},
      "frame_count": {count},
      "task_description": "User edited Dockerfile configuration and resolved build errors",
      "task_type": "file_editing",
      "key_context": [
        "Dockerfile visible in editor",
        "Terminal showing build commands",
        "Error messages resolved",
        "Successful build completion"
      ],
      "rationale": "This chunk represents a complete workflow: editing configuration, building, fixing errors, and achieving successful build. The user then transitions to a different task."
    },
    {
      "chunk_id": 2,
      "start_group_index": 16,
      "end_group_index": 42,
      "start_frame": "0016.png",
      "end_frame": "0042.png",
      "start_time": "{timestamp}",
      "end_time": "{timestamp}",
      "duration_minutes": {duration},
      "frame_count": {count},
      "task_description": "User reviewed code changes and created pull request",
      "task_type": "code_review",
      "key_context": [
        "Git diff view",
        "Pull request creation form",
        "Code review interface"
      ],
      "rationale": "User switched from editing to reviewing, indicating a new task boundary. The workflow involves reviewing changes and creating a PR, which is semantically distinct from file editing."
    }
  ],
  "summary": {
    "total_chunks": 2,
    "total_duration_minutes": {total},
    "average_chunk_size_frames": {avg_frames},
    "average_chunk_duration_minutes": {avg_duration}
  }
}
```

### Field Descriptions

- **chunk_id**: Sequential identifier (1, 2, 3, ...)
- **start_group_index / end_group_index**: Inclusive indices of action groups in this chunk
- **start_frame / end_frame**: First and last frame filenames
- **start_time / end_time**: ISO timestamp or Unix timestamp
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
