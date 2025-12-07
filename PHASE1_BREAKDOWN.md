# Phase 1: Auto-Labeling Pipeline - Detailed Breakdown

## Overview
Phase 1 converts your raw screen recordings (low-level clicks/key presses) into semantic, structured actions that Qwen can learn from. This involves aligning frames with actions, then using Qwen itself to identify what UI elements were interacted with.

**Input**: Raw recordings (frames + low-level actions)  
**Output**: Semantic actions with UI element identification  
**Time Estimate**: 1 week  
**Cost**: ~$100 (Qwen API) or ~$12-24 (cloud GPU)

---

## Phase 1 Components

### 1.1 Frame-Action Alignment

**What it does:**
- Takes your existing `actions.json` files and frame sequences
- Aligns each frame with the action(s) that occurred before it
- Groups related events (click+release → single CLICK, key_press sequences → TYPE)

**Input:**
```
data/session_006/
├── frames/
│   ├── 0000.png (timestamp: 1764524978.0)
│   ├── 0001.png (timestamp: 1764524978.25)
│   └── ...
└── actions.json
    [
      {"time": 1764524978.1, "type": "click", "x": 1017, "y": 740},
      {"time": 1764524978.2, "type": "release", "x": 1017, "y": 740},
      ...
    ]
```

**Output:**
```json
[
  {
    "frame_path": "data/session_006/frames/0001.png",
    "frame_idx": 1,
    "raw_action": {
      "type": "CLICK",
      "x": 1017.75,
      "y": 740.55,
      "timestamp": 1764524978.1
    },
    "next_frame_path": "data/session_006/frames/0002.png"
  },
  ...
]
```

**Deliverables:**
- [ ] `auto_labeling/align_frames_actions.py` - Main alignment script
- [ ] Handles click/release pairing
- [ ] Handles key_press sequences → TYPE events
- [ ] Maps actions to frames by timestamp
- [ ] Outputs aligned pairs to JSON/JSONL

**Key Logic:**
```python
# Pseudocode
for each frame:
    find all actions that occurred before this frame
    group click+release pairs
    group key_press sequences into TYPE events
    create (frame, action) pair
```

---

### 1.2 Qwen Auto-Labeling Prompt Design

**What it does:**
- Designs prompts that ask Qwen to identify UI elements
- Handles different action types (CLICK, TYPE, SCROLL)
- Ensures JSON schema compliance

**Prompt Template (CLICK):**
```
You are analyzing a UI screenshot where a user performed an action.

Screenshot: [IMAGE]
Action performed: CLICK at coordinates (1017, 740)
Timestamp: 1764524978.1

Please identify:
1. What UI element was clicked (button, text field, link, etc.)
2. The bounding box of that element [x_min, y_min, x_max, y_max]
3. The text content of that element
4. The semantic role/type (button, input_field, link, menu_item, etc.)
5. The intended interaction (what the user was trying to do)

Return your answer as a JSON object with this exact schema:
{
    "element_type": "button",
    "element_text": "Submit",
    "bounding_box": [1000, 720, 1100, 760],
    "role": "submit_button",
    "intent": "submit_form",
    "confidence": 0.95
}
```

**Prompt Template (TYPE):**
```
You are analyzing a UI screenshot where a user typed text.

Screenshot: [IMAGE]
Action performed: TYPE at coordinates (500, 300)
Typed text: "username@example.com"
Timestamp: 1764524980.5

Please identify:
1. What text field was typed into
2. The bounding box of that field
3. The field's label/placeholder text
4. The semantic role (email_field, password_field, search_field, etc.)
5. The intended interaction

Return your answer as a JSON object...
```

**Deliverables:**
- [ ] `auto_labeling/prompts.py` - Prompt templates
- [ ] Different prompts for CLICK, TYPE, SCROLL
- [ ] JSON schema definitions
- [ ] Prompt validation functions

---

### 1.3 Qwen Inference Wrapper

**What it does:**
- Wraps Qwen API/model calls
- Handles image loading and preprocessing
- Parses JSON responses
- Implements retry logic and error handling

**Two Options:**

**Option A: Qwen API (Recommended)**
```python
# Using Qwen API
def label_with_qwen_api(frame_path, prompt):
    image = load_image(frame_path)
    response = qwen_api.chat(
        model="qwen2.5-vl-72b-instruct",
        messages=[
            {"role": "user", "content": [image, prompt]}
        ]
    )
    return parse_json_response(response)
```

**Option B: Local Model (If API unavailable)**
```python
# Using local Qwen model
def label_with_qwen_local(frame_path, prompt):
    image = load_image(frame_path)
    inputs = processor(images=image, text=prompt, return_tensors="pt")
    outputs = model.generate(**inputs)
    response = tokenizer.decode(outputs[0])
    return parse_json_response(response)
```

**Deliverables:**
- [ ] `auto_labeling/qwen_labeler.py` - Main labeling script
- [ ] API wrapper or local model wrapper
- [ ] Image preprocessing
- [ ] JSON parsing with validation
- [ ] Retry logic (3-5 retries on failure)
- [ ] Rate limiting (if using API)
- [ ] Batch processing support

**Key Features:**
- Handles API rate limits
- Retries on JSON parse errors
- Validates JSON schema
- Logs failures for manual review
- Progress tracking

---

### 1.4 Auto-Labeling Execution Script

**What it does:**
- Orchestrates the entire labeling process
- Processes all sessions and frames
- Saves results with checkpointing
- Generates statistics

**Process Flow:**
```
1. Load aligned (frame, action) pairs
2. For each pair:
   a. Load screenshot
   b. Construct prompt
   c. Call Qwen (API or local)
   d. Parse and validate response
   e. Save semantic action
3. Handle errors (retry, skip, log)
4. Generate statistics
```

**Deliverables:**
- [ ] `auto_labeling/run_labeling.py` - Main execution script
- [ ] Checkpointing (save progress every N frames)
- [ ] Resume capability (skip already labeled frames)
- [ ] Progress bar/logging
- [ ] Error handling and retry logic
- [ ] Statistics generation

**Output Structure:**
```
datasets/auto_labeled/
├── session_001.jsonl
├── session_002.jsonl
└── ...
```

**Each line in JSONL:**
```json
{
  "frame_path": "data/session_006/frames/0042.png",
  "frame_idx": 42,
  "raw_action": {
    "type": "CLICK",
    "x": 1017.75,
    "y": 740.55,
    "timestamp": 1764524978.340051
  },
  "semantic_action": {
    "action_type": "CLICK",
    "target_element": {
      "type": "button",
      "text": "Submit",
      "bounding_box": [1000, 720, 1100, 760],
      "role": "submit_button",
      "confidence": 0.95
    },
    "intent": "submit_form",
    "raw_coordinates": {"x": 1017.75, "y": 740.55}
  },
  "next_frame_path": "data/session_006/frames/0043.png"
}
```

---

### 1.5 Validation & Quality Control

**What it does:**
- Validates JSON schema compliance
- Checks bounding box validity
- Filters low-confidence labels
- Generates quality reports

**Deliverables:**
- [ ] `auto_labeling/validate_labels.py` - Validation script
- [ ] JSON schema validation
- [ ] Bounding box validation (within image bounds)
- [ ] Confidence threshold filtering
- [ ] Quality statistics report
- [ ] Visualization of labeled frames (optional)

**Quality Metrics:**
- JSON compliance rate (target: >95%)
- Average confidence score
- Distribution of element types
- Failed labelings (for manual review)

---

## Phase 1 File Structure

```
epsilon/
├── auto_labeling/
│   ├── align_frames_actions.py      # Frame-action alignment
│   ├── prompts.py                    # Prompt templates
│   ├── qwen_labeler.py              # Qwen API/model wrapper
│   ├── run_labeling.py              # Main execution script
│   ├── validate_labels.py           # Validation & QC
│   └── utils.py                     # Helper functions
├── datasets/
│   ├── aligned/                     # Aligned frame-action pairs
│   │   └── session_*.jsonl
│   └── auto_labeled/                # Semantic actions
│       └── session_*.jsonl
└── configs/
    └── labeling_config.yaml         # Configuration
```

---

## Phase 1 Execution Steps

### Step 1: Frame-Action Alignment
```bash
python auto_labeling/align_frames_actions.py \
    --data_dir data/ \
    --output_dir datasets/aligned/
```
**Output**: `datasets/aligned/session_*.jsonl` with aligned pairs

### Step 2: Test Labeling (Small Sample)
```bash
python auto_labeling/run_labeling.py \
    --input_dir datasets/aligned/ \
    --output_dir datasets/auto_labeled/ \
    --max_samples 10 \
    --use_api  # or --use_local_model
```
**Purpose**: Test prompt and API setup with 10 samples

### Step 3: Full Labeling
```bash
python auto_labeling/run_labeling.py \
    --input_dir datasets/aligned/ \
    --output_dir datasets/auto_labeled/ \
    --use_api \
    --checkpoint_interval 100 \
    --resume
```
**Processes**: All ~5,730 frames
**Time**: 2-4 hours (API) or 1-2 hours (cloud GPU)
**Cost**: ~$100 (API) or ~$12-24 (cloud GPU)

### Step 4: Validation
```bash
python auto_labeling/validate_labels.py \
    --input_dir datasets/auto_labeled/ \
    --output_report datasets/labeling_report.json
```
**Output**: Quality report and statistics

---

## Phase 1 Success Criteria

- [ ] All ~5,730 frames processed
- [ ] >90% valid JSON outputs
- [ ] >80% high-confidence labels (confidence > 0.7)
- [ ] All bounding boxes within image bounds
- [ ] Checkpointing works (can resume)
- [ ] Error handling works (failed labels logged)
- [ ] Quality report generated

---

## Phase 1 Dependencies

**Python Packages:**
- `openai` or `anthropic` (for Qwen API) OR `transformers` (for local model)
- `PIL` / `Pillow` (image loading)
- `json` / `jsonschema` (JSON validation)
- `tqdm` (progress bars)
- `pandas` (data processing)

**API Access:**
- Qwen API key (if using API)
- OR cloud GPU instance (if using local model)

**Data:**
- Existing `data/session_*/` directories
- `actions.json` files in each session

---

## Phase 1 Output → Phase 2 Input

**Phase 1 Output:**
- Semantic actions with UI element identification
- JSONL format: one semantic action per line

**Phase 2 Will Use:**
- Convert semantic actions to Qwen chat format
- Create training dataset for fine-tuning
- Format: `(image, prompt) → (JSON action response)`

---

## Estimated Time & Cost

**Time Breakdown:**
- Development: 2-3 days (alignment + labeling scripts)
- Testing: 0.5 days (test on 10-20 samples)
- Execution: 2-4 hours (process all frames)
- Validation: 0.5 days (QC and fixes)
- **Total**: ~1 week

**Cost Breakdown:**
- **Option A (API)**: ~$100 for 5,730 API calls
- **Option B (Cloud GPU)**: ~$12-24 for 1-2 hours of GPU time
- **Development**: Free (local development)

---

## Next Steps After Phase 1

1. Review labeling quality report
2. Fix any systematic issues (prompt improvements)
3. Re-label failed cases if needed
4. Proceed to Phase 2: Training Dataset Construction
