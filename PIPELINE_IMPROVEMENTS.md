# Pipeline Improvements for Task Boundary Identification

## Current Challenges

1. **Frequent Image Processing**: Current approach processes every frame-action pair individually
2. **Small Chunks**: Tasks are split too granularly (30-second gaps)
3. **Inefficient API Usage**: Processing 500+ frames individually is expensive and slow
4. **Poor Task Descriptions**: Descriptions focus on actions rather than accomplishments

## Proposed Improvements

### 1. Two-Stage Processing Pipeline

#### Stage 1: Coarse Boundary Detection (No API Calls)
- Analyze action group metadata (timestamps, frame transitions, semantic intents)
- Use heuristics to identify likely task boundaries:
  - Time gaps > 2 minutes
  - Application context changes (infer from frame content using lightweight methods)
  - Semantic intent category changes
- Create initial chunk hypotheses

#### Stage 2: Refined Boundary Detection (Minimal API Calls)
- For each hypothesized chunk, use **representative frame sampling**:
  - Process only 3-5 frames per chunk (first, middle, last)
  - Use video understanding to analyze chunk as a whole
  - Refine boundaries based on visual coherence
- Generate task descriptions from chunk-level analysis

### 2. Representative Frame Sampling Strategy

**IMPORTANT**: Vision APIs have constraints - see `VISION_API_CONSTRAINTS.md`

Instead of processing all frames, use minimal sampling:
```
For a chunk with 500 frames:
- Process frame 0 (start) - ALWAYS
- Process frame 499 (end) - ALWAYS
- Process frame 250 (middle) - ONLY if chunk > 1000 frames
```

**Why only 2-3 frames?**
- Vision APIs work best with 2-3 images per call
- More than 3 images causes context loss and quality degradation
- Start + end frames provide temporal bookends (what changed)
- Middle frame only needed for very long chunks

**Benefits:**
- Reduces API calls by 99%+ (2-3 frames vs 500 frames)
- Maintains API quality (optimal image count)
- Still captures task progression
- Faster processing
- Lower costs (50%+ reduction vs 5 frames)

### 3. Video-Like Chunk Analysis

Treat chunks as video segments:
- Analyze frame-to-frame transitions (not individual frames)
- Use temporal understanding (what changed over time)
- Focus on major state transitions, not every action
- Generate descriptions from the overall narrative

### 4. Improved Task Description Generation

**Current approach:**
- Lists individual actions
- "User clicked button, typed text, ran command"

**Improved approach:**
- Analyzes the complete workflow
- "User edited Dockerfile configuration and resolved build errors"
- Focuses on **what was accomplished**, not **what actions were taken**

### 5. Chunk Size Optimization

**Target chunk characteristics:**
- Minimum: 500 frames (~2 minutes)
- Typical: 1000-2000 frames (4-8 minutes)
- Maximum: 5000 frames (~20 minutes) before splitting

**Splitting criteria:**
- Major context change (different application/file)
- Natural break (>2 minute gap)
- Semantic completion (task goal achieved)

## Implementation Plan

### Phase 1: Metadata-Based Preprocessing
```python
def identify_coarse_boundaries(action_groups):
    """
    Identify likely task boundaries using metadata only.
    No API calls.
    """
    boundaries = []
    current_chunk_start = 0
    
    for i, group in enumerate(action_groups):
        # Check for time gap
        if i > 0:
            gap = calculate_gap(action_groups[i-1], group)
            if gap > 120:  # 2 minutes
                boundaries.append((current_chunk_start, i-1))
                current_chunk_start = i
        
        # Check for semantic intent change
        if should_split_semantic(action_groups[i-1], group):
            boundaries.append((current_chunk_start, i-1))
            current_chunk_start = i
    
    return boundaries
```

### Phase 2: Representative Frame Analysis
```python
def analyze_chunk_with_representative_frames(chunk, frame_paths):
    """
    Analyze chunk using only representative frames.
    """
    representative_frames = select_representative_frames(
        chunk, frame_paths, max_frames=5
    )
    
    # Single API call with multiple frames
    prompt = create_chunk_analysis_prompt(chunk, representative_frames)
    description = call_vision_api(representative_frames, prompt)
    
    return description
```

### Phase 3: Chunk-Level Task Description
```python
def generate_task_description(chunk, representative_frames):
    """
    Generate task description from chunk-level analysis.
    """
    prompt = f"""Analyze this task chunk from a user's work session.

Chunk spans {chunk['duration_minutes']:.1f} minutes ({chunk['frame_count']} frames).
Representative frames show: start → progress → completion.

Based on the visual progression and action patterns, describe what the user accomplished in 1-2 sentences suitable for a work log.

Focus on:
- What was the goal?
- What was accomplished?
- What was the outcome?

Avoid listing individual actions. Describe the high-level task.
"""
    
    return call_vision_api(representative_frames, prompt)
```

## Expected Improvements

### Performance
- **API Calls**: Reduce from ~500 per task to ~5 per task (99% reduction)
- **Processing Time**: Reduce from hours to minutes for typical sessions
- **Cost**: Reduce API costs by 99%

### Quality
- **Task Descriptions**: More meaningful, accomplishment-focused
- **Chunk Boundaries**: Better aligned with actual work tasks
- **Chunk Sizes**: More appropriate (500+ frames vs current small fragments)

### Scalability
- Can process full-day sessions efficiently
- Can handle multiple users concurrently
- Real-time processing becomes feasible

## Migration Path

1. **Keep existing pipeline** as fallback
2. **Add new two-stage pipeline** alongside
3. **Compare outputs** to validate improvements
4. **Gradually migrate** to new approach
5. **Deprecate old approach** once validated

## Configuration Options

```yaml
task_boundary_detection:
  # Chunk size constraints
  min_chunk_frames: 500
  max_chunk_frames: 5000
  target_chunk_frames: 1000
  
  # Boundary detection
  time_gap_threshold_seconds: 120  # 2 minutes
  semantic_split_enabled: true
  
  # Frame sampling
  representative_frames_per_chunk: 5
  sampling_strategy: "first_middle_last"  # or "uniform", "keyframe"
  
  # Description generation
  description_style: "accomplishment"  # vs "action_list"
  max_description_length: 200  # characters
```
