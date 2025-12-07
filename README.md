# Epsilon: Qwen UI Agent Fine-Tuning Pipeline

Fine-tune Qwen2.5-VL-72B-Instruct to act as a semantic UI agent that maps screenshots to structured actions.

## Quick Start - Worker Management System

To start the full-stack worker management application:

```bash
# Option 1: Use the startup script (recommended)
./start.sh          # macOS/Linux
# or
python start.py     # Cross-platform

# Option 2: Manual start
cd backend && python app.py &    # Terminal 1
cd frontend && npm run dev        # Terminal 2
```

Then open http://localhost:3001 in your browser.

See [README_START.md](README_START.md) for detailed startup instructions.

## Project Structure

```
epsilon/
├── data/                          # Raw recordings (screenshots + actions)
├── auto_labeling/                 # Phase 1: Auto-labeling pipeline
│   ├── align_frames_actions.py
│   ├── prompts.py
│   ├── qwen_labeler.py
│   ├── run_labeling.py
│   └── validate_labels.py
├── datasets/
│   ├── aligned/                   # Aligned frame-action pairs
│   ├── auto_labeled/              # Semantic actions (Phase 1 output)
│   └── training/                  # Training datasets (Phase 2 output)
├── training/                      # Phase 3: Fine-tuning
│   ├── prepare_dataset.py
│   ├── dataset.py
│   └── train_qwen.py
├── generation/                    # Phase 4: RL trajectory generation
│   └── generate_trajectories.py
├── configs/                       # Configuration files
│   ├── labeling_config.yaml
│   ├── training_config.yaml
│   └── deepspeed_config.json
└── requirements.txt
```

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Qwen Model (Later)

The model will be downloaded automatically when you first run training. For now, you can set up the pipeline.

**Note**: Qwen2.5-VL-72B-Instruct is ~144GB (FP16) or ~36GB (4-bit). Ensure you have:
- Sufficient disk space
- GPU access (cloud or local)
- CUDA 11.8+ or 12.1+

## Pipeline Overview

### Phase 1: Auto-Labeling
Convert raw recordings → semantic actions using Qwen.

```bash
# 1. Align frames with actions
python auto_labeling/align_frames_actions.py

# 2. Auto-label (using local Qwen model)
python auto_labeling/run_labeling.py \
    --input_file datasets/aligned/all_sessions.jsonl \
    --output_file datasets/auto_labeled/all_labeled.jsonl \
    --use_local

# 3. Validate
python auto_labeling/validate_labels.py \
    --input_file datasets/auto_labeled/all_labeled.jsonl \
    --output_report datasets/labeling_report.json
```

### Phase 2: Dataset Preparation
Convert semantic actions → Qwen chat format for training.

```bash
python training/prepare_dataset.py \
    --input_file datasets/auto_labeled/all_labeled.jsonl \
    --output_dir datasets/training \
    --train_split 0.8 \
    --val_split 0.1 \
    --test_split 0.1
```

### Phase 3: Fine-Tuning
Fine-tune Qwen with LoRA/QLoRA.

```bash
python training/train_qwen.py \
    --model_name Qwen/Qwen2.5-VL-72B-Instruct \
    --train_file datasets/training/train.jsonl \
    --val_file datasets/training/val.jsonl \
    --output_dir models/checkpoints/qwen-ui-agent \
    --use_4bit \
    --batch_size 1 \
    --gradient_accumulation_steps 4 \
    --num_epochs 3
```

**Multi-GPU Training (DeepSpeed):**
```bash
deepspeed training/train_qwen.py \
    --model_name Qwen/Qwen2.5-VL-72B-Instruct \
    --train_file datasets/training/train.jsonl \
    --val_file datasets/training/val.jsonl \
    --output_dir models/checkpoints/qwen-ui-agent \
    --use_4bit \
    --use_deepspeed \
    --deepspeed_config configs/deepspeed_config.json
```

### Phase 4: Trajectory Generation
Generate RL trajectories using fine-tuned model.

```bash
python generation/generate_trajectories.py \
    --base_model Qwen/Qwen2.5-VL-72B-Instruct \
    --adapter_path models/checkpoints/qwen-ui-agent \
    --starting_frame data/session_001/frames/0000.png \
    --output_file trajectories/traj_001.json \
    --max_steps 10
```

## Configuration

Edit `configs/training_config.yaml` for training hyperparameters.

## Documentation

- `PLAN.md` - Full implementation plan
- `PHASE1_BREAKDOWN.md` - Phase 1 detailed breakdown
- `COMPUTE_REQUIREMENTS.md` - Compute requirements