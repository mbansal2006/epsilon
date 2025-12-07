# Vision API: Will It Work? (Short Answer)

## Your Concern: ✅ Valid!

You're right to be concerned. Processing 5+ images per API call will cause:
- **Context loss** - Earlier images get "forgotten"
- **Quality degradation** - Model struggles to track relationships
- **Higher costs** - More images = more expensive
- **Slower processing** - More data to process

## The Solution: Use 2-3 Images Max

### Optimal Strategy

**For each task chunk:**
1. **Always include**: First frame (task start)
2. **Always include**: Last frame (task completion)  
3. **Conditionally include**: Middle frame (only if chunk > 1000 frames)

**Why this works:**
- ✅ 2-3 images is optimal for vision APIs (maintains quality)
- ✅ Start + end frames show "what changed" (temporal bookends)
- ✅ Model can focus on key transitions, not every frame
- ✅ 50% cost reduction vs 5 images
- ✅ Better quality (no context loss)

### Example

```python
# Chunk with 500 frames
frames = [frame_0, frame_499]  # Start + End only

# Chunk with 1500 frames  
frames = [frame_0, frame_750, frame_1499]  # Start + Middle + End
```

## Why Not More Images?

Vision APIs (Grok, GPT-4 Vision) have practical limits:
- **2-3 images**: Optimal quality ✅
- **4-5 images**: Acceptable but quality degrades ⚠️
- **6+ images**: Significant context loss, poor quality ❌

Each image consumes ~85-170 tokens. With 5 images + prompt, you're using ~1000-2000 tokens just for images. The model struggles to maintain context across all of them.

## Better Approach: Metadata-First

Instead of relying on images for boundary detection:

1. **Pass 1**: Use metadata (time gaps, semantic intents, action types) to identify likely boundaries
   - No API calls needed
   - Fast and free

2. **Pass 2**: Validate boundaries with 2 images per chunk
   - Minimal API calls
   - High quality results

See `VISION_API_CONSTRAINTS.md` for detailed strategies.

## Updated Code

The `task_boundary_prompt.py` has been updated to:
- Default to 3 images max (instead of 5)
- Only use middle frame if chunk > 1000 frames
- Focus on start + end frames (temporal bookends)

## Bottom Line

**Yes, vision APIs will work**, but:
- ✅ Use 2-3 images max per call
- ✅ Focus on start + end frames
- ✅ Use metadata-first approach for boundaries
- ✅ Validate with minimal images

This gives you the best balance of quality, cost, and speed.
