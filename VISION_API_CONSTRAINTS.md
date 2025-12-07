# Vision API Constraints & Better Strategies

## The Problem

Vision APIs (Grok, OpenAI GPT-4 Vision, etc.) have significant constraints when processing multiple images:

### Known Limits

1. **Image Count Limits**
   - OpenAI GPT-4 Vision: ~10 images per call (practical limit, not hard limit)
   - Grok Vision: Similar limits (typically 5-10 images)
   - Performance degrades significantly beyond 3-5 images

2. **Context Window Constraints**
   - Each image consumes ~85-170 tokens (depending on detail level)
   - 5 images = ~425-850 tokens just for images
   - Plus prompt tokens (~500-1000 tokens)
   - Total: ~1000-2000 tokens per call
   - Context window: 128K tokens (GPT-4) but vision models have lower effective limits

3. **Quality Degradation**
   - With 5+ images, models struggle to maintain context across all images
   - Earlier images may be "forgotten" or given less weight
   - Temporal relationships between frames become harder to track

4. **Cost & Latency**
   - Each image increases API cost linearly
   - Processing time increases with more images
   - Risk of timeouts with too many images

## Current Approach Issues

The proposed approach of using 5 representative frames per chunk has problems:

❌ **5 images is pushing the limit** - Quality may degrade
❌ **No temporal context** - Model sees discrete frames, not progression
❌ **Context loss** - Earlier frames may be forgotten
❌ **Expensive** - Still requires 5 API calls worth of images per chunk

## Better Strategies

### Strategy 1: Metadata-First with Minimal Validation (Recommended)

**Approach**: Use action metadata to identify boundaries, validate with 1-2 key frames only.

```python
def identify_task_boundaries_metadata_first(action_groups):
    """
    Stage 1: Identify boundaries using metadata only (no API calls)
    """
    boundaries = []
    
    for i, group in enumerate(action_groups):
        # Use heuristics:
        # - Time gaps > 2 minutes
        # - Semantic intent changes (from previous semanticization)
        # - Application context changes (infer from frame filenames/indices)
        if should_split(group, action_groups[i-1]):
            boundaries.append(i)
    
    return boundaries

def validate_boundary_with_minimal_images(boundary_idx, action_groups, frame_paths):
    """
    Stage 2: Validate boundary with 1-2 key frames
    """
    # Only process 2 frames: one before boundary, one after
    before_frame = get_frame_before_boundary(boundary_idx, frame_paths)
    after_frame = get_frame_after_boundary(boundary_idx, frame_paths)
    
    prompt = f"""Compare these two frames from a work session.

Frame 1 (before): {before_frame}
Frame 2 (after): {after_frame}

Does this represent a task boundary? (e.g., different application, completed workflow, major context change)

Return JSON: {{"is_boundary": true/false, "confidence": 0.0-1.0, "reason": "..."}}
"""
    
    # Only 2 images - well within limits
    return call_vision_api([before_frame, after_frame], prompt)
```

**Benefits:**
- ✅ Minimal API calls (1-2 images per boundary check)
- ✅ Fast processing
- ✅ Low cost
- ✅ Good quality (model can focus on 2 frames)

### Strategy 2: Hierarchical Summarization

**Approach**: Summarize sub-chunks, then summarize summaries.

```python
def hierarchical_task_identification(action_groups, frame_paths):
    """
    Break into sub-chunks, summarize each, then summarize summaries.
    """
    # Stage 1: Create small sub-chunks (100-200 frames each)
    sub_chunks = create_sub_chunks(action_groups, chunk_size=150)
    
    # Stage 2: Summarize each sub-chunk with 2-3 frames
    sub_summaries = []
    for sub_chunk in sub_chunks:
        frames = select_representative_frames(sub_chunk, max_frames=3)
        summary = summarize_sub_chunk(frames, sub_chunk)
        sub_summaries.append(summary)
    
    # Stage 3: Analyze summaries to identify task boundaries
    # This uses text-only API (cheaper, faster)
    task_boundaries = identify_boundaries_from_summaries(sub_summaries)
    
    # Stage 4: Generate final task descriptions
    task_descriptions = generate_task_descriptions(task_boundaries, sub_summaries)
    
    return task_descriptions
```

**Benefits:**
- ✅ Keeps image count low (2-3 per sub-chunk)
- ✅ Uses text API for boundary detection (cheaper)
- ✅ Maintains context through summaries
- ✅ Scalable to large sessions

### Strategy 3: Sequential Processing with Context

**Approach**: Process chunks sequentially, maintaining context from previous chunks.

```python
def sequential_chunk_processing(action_groups, frame_paths):
    """
    Process chunks one at a time, maintaining context.
    """
    context = []  # Running context of previous chunks
    
    for chunk in create_chunks(action_groups):
        # Use 2 frames: start and end of chunk
        start_frame = chunk['start_frame']
        end_frame = chunk['end_frame']
        
        prompt = f"""Analyze this work chunk in context of previous work.

Previous tasks: {format_context(context)}

Current chunk:
- Start frame: {start_frame}
- End frame: {end_frame}
- Duration: {chunk['duration']} minutes
- Actions: {chunk['action_count']} actions

Does this represent a new task or continuation of previous work?
Generate task description if new task.
"""
        
        # Only 2 images per chunk
        result = call_vision_api([start_frame, end_frame], prompt)
        
        if result['is_new_task']:
            context.append(result['task_description'])
            yield result
```

**Benefits:**
- ✅ Only 2 images per chunk
- ✅ Maintains temporal context
- ✅ Understands task relationships
- ✅ Efficient for long sessions

### Strategy 4: Two-Pass Approach (Best Balance)

**Approach**: Combine metadata-first with minimal image validation.

```python
def two_pass_task_identification(action_groups, frame_paths):
    """
    Pass 1: Metadata-based boundary detection
    Pass 2: Image-based validation and description
    """
    # PASS 1: Identify likely boundaries using metadata (no API calls)
    candidate_boundaries = identify_boundaries_metadata(action_groups)
    
    # PASS 2: Validate boundaries and generate descriptions
    validated_chunks = []
    for i, boundary in enumerate(candidate_boundaries):
        chunk = get_chunk(action_groups, boundary)
        
        # For each chunk, use minimal images:
        # - First frame (task start)
        # - Last frame (task completion)
        # Optionally: One middle frame if chunk is very long (>1000 frames)
        
        frames = [chunk['start_frame']]
        if chunk['frame_count'] > 1000:
            frames.append(chunk['middle_frame'])
        frames.append(chunk['end_frame'])
        
        # Max 3 frames - well within limits
        description = generate_task_description(frames, chunk)
        validated_chunks.append(description)
    
    return validated_chunks
```

**Benefits:**
- ✅ Fast first pass (no API calls)
- ✅ Minimal images in second pass (2-3 max)
- ✅ Good quality with low cost
- ✅ Best balance of speed and accuracy

## Recommended Implementation

**Use Strategy 4 (Two-Pass Approach)** with these parameters:

```python
TASK_BOUNDARY_CONFIG = {
    # Pass 1: Metadata-based (no API calls)
    "metadata_pass": {
        "time_gap_threshold_seconds": 120,  # 2 minutes
        "semantic_intent_change": True,
        "application_context_change": True
    },
    
    # Pass 2: Image validation
    "image_validation": {
        "max_images_per_chunk": 3,  # Start, middle (if >1000 frames), end
        "min_chunk_frames": 500,
        "use_middle_frame_threshold": 1000  # Only use middle if >1000 frames
    },
    
    # Description generation
    "description": {
        "max_images": 2,  # Start and end only
        "focus": "accomplishment",  # Not actions
        "max_length": 200  # characters
    }
}
```

## Image Selection Strategy

For chunks with 500+ frames:

1. **Always include**: First frame (task start)
2. **Always include**: Last frame (task completion)
3. **Conditionally include**: Middle frame (only if chunk > 1000 frames)

**Rationale:**
- 2 frames is optimal for vision APIs (maintains quality)
- 3 frames is acceptable but pushing limits
- More than 3 frames: quality degrades significantly

## Cost Comparison

For a session with 5000 frames (20 minutes at 4 FPS):

### Current Approach (5 frames per chunk)
- Assumes 5 chunks of 1000 frames each
- 5 chunks × 5 images = 25 API calls
- Cost: ~$0.25-0.50

### Recommended Approach (2-3 frames per chunk)
- 5 chunks × 2-3 images = 10-15 API calls
- Cost: ~$0.10-0.30
- **50% cost reduction** + better quality

## Conclusion

**Don't use 5 images per chunk.** Instead:

1. ✅ Use metadata-first approach for boundary detection
2. ✅ Validate with 2-3 images max per chunk
3. ✅ Focus on start + end frames (temporal bookends)
4. ✅ Use middle frame only for very long chunks (>1000 frames)

This approach:
- Maintains API quality (2-3 images is optimal)
- Reduces costs by 50%+
- Faster processing
- Better task descriptions (model can focus on key frames)
