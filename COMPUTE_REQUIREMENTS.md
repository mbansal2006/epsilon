# Compute Requirements for Qwen2.5-VL-72B-Instruct Fine-Tuning

## Overview
This document details the compute requirements for fine-tuning Qwen2.5-VL-72B-Instruct as a semantic UI agent.

**Current Dataset:**
- ~5,730 frames across 8 sessions
- ~5,730 auto-labeling calls needed
- Estimated training examples: ~4,000-5,000 (after filtering)

---

## Phase 1: Auto-Labeling (Inference)

### Option A: Using Qwen2.5-VL-72B-Instruct Locally

**Memory Requirements:**
- **Full Precision (FP32)**: ~288 GB GPU memory (72B params × 4 bytes)
- **Half Precision (FP16/BF16)**: ~144 GB GPU memory
- **8-bit Quantization**: ~72 GB GPU memory
- **4-bit Quantization (QLoRA)**: ~36 GB GPU memory

**Recommended Setup:**
- **Minimum**: 2× A100 80GB (with 4-bit quantization)
- **Comfortable**: 4× A100 80GB (with 8-bit quantization)
- **Optimal**: 8× A100 80GB (full precision, faster)

**Inference Speed:**
- With 4-bit quantization: ~2-5 seconds per image
- With 8-bit quantization: ~1-3 seconds per image
- Full precision: ~0.5-2 seconds per image

**Time Estimate:**
- 5,730 frames × 3 seconds = ~4.8 hours (single GPU, 8-bit)
- With 4 GPUs: ~1.2 hours
- With 8 GPUs (parallel batches): ~30-45 minutes

### Option B: Using Qwen API (Recommended for Auto-Labeling)

**Advantages:**
- No local GPU needed
- Pay per API call
- Faster setup
- Handles scaling automatically

**Cost Estimate:**
- Assuming ~$0.01-0.02 per image (vision-language API pricing)
- 5,730 images × $0.015 = **~$86-115** for auto-labeling
- Time: ~2-4 hours (API rate limits)

**Recommendation:** Use API for auto-labeling phase to avoid GPU setup complexity.

---

## Phase 2: Fine-Tuning (Training)

### Model Size Breakdown
- **Qwen2.5-VL-72B-Instruct**: 72 billion parameters
- **Vision Encoder**: ~2B parameters (separate from LLM)
- **Total**: ~74B parameters

### Memory Requirements for Training

#### Full Fine-Tuning (Not Recommended)
- **FP32**: ~592 GB GPU memory (74B × 4 bytes × 2 for gradients)
- **FP16/BF16**: ~296 GB GPU memory
- **Requires**: 8-16× A100 80GB GPUs
- **Cost**: Prohibitively expensive

#### LoRA Fine-Tuning (Recommended)
**Memory Breakdown:**
- Base model (FP16): ~144 GB
- LoRA adapters: ~1-2 GB (rank 8-16)
- Optimizer states: ~2-4 GB
- Activations: ~20-40 GB (batch size dependent)
- **Total**: ~170-190 GB

**Setup Options:**
- **Minimum**: 2× A100 80GB (with gradient checkpointing, batch size 1)
- **Comfortable**: 4× A100 80GB (batch size 2-4)
- **Optimal**: 8× A100 80GB (batch size 4-8, faster training)

#### QLoRA Fine-Tuning (Most Efficient)
**Memory Breakdown:**
- Base model (4-bit): ~36 GB
- LoRA adapters: ~1-2 GB
- Optimizer states: ~1-2 GB
- Activations: ~10-20 GB
- **Total**: ~50-60 GB

**Setup Options:**
- **Minimum**: 1× A100 80GB (batch size 1, gradient checkpointing)
- **Comfortable**: 2× A100 80GB (batch size 2-4)
- **Optimal**: 4× A100 80GB (batch size 4-8)

**Recommendation:** Use QLoRA with 4-bit quantization for cost efficiency.

### Training Time Estimates

**Assumptions:**
- Training examples: ~4,000-5,000
- Batch size: 4 (with gradient accumulation)
- Gradient accumulation steps: 4 (effective batch size 16)
- Epochs: 2-3
- Sequence length: 2048 tokens
- Image resolution: 1024×1024

**Time per Epoch:**
- 1× A100 80GB (QLoRA): ~8-12 hours
- 2× A100 80GB (QLoRA): ~4-6 hours
- 4× A100 80GB (QLoRA): ~2-3 hours
- 8× A100 80GB (LoRA): ~1-1.5 hours

**Total Training Time:**
- 1× A100: ~24-36 hours (3 epochs)
- 2× A100: ~12-18 hours
- 4× A100: ~6-9 hours
- 8× A100: ~3-4.5 hours

---

## Phase 3: Trajectory Generation (Inference)

### Memory Requirements
Same as auto-labeling phase (inference only).

**Setup:**
- **Minimum**: 1× A100 80GB (4-bit quantization)
- **Comfortable**: 2× A100 80GB (8-bit quantization)
- **Optimal**: 4× A100 80GB (faster generation)

**Generation Speed:**
- ~1-3 seconds per action prediction
- For 100-step trajectory: ~2-5 minutes

---

## Cloud Provider Options

### AWS
**Instance Types:**
- **g5.48xlarge**: 8× A10G (24GB each) - $16.34/hour
- **p4d.24xlarge**: 8× A100 (40GB each) - $32.77/hour
- **p5.48xlarge**: 8× H100 (80GB each) - $98.32/hour

**Recommendation:**
- **p4d.24xlarge** (8× A100 40GB) - sufficient for QLoRA
- Cost: ~$32.77/hour × 12 hours = **~$393** for training

### Google Cloud Platform (GCP)
**Instance Types:**
- **a2-highgpu-8g**: 8× A100 (40GB each) - ~$30-35/hour
- **a3-highgpu-8g**: 8× H100 (80GB each) - ~$90-100/hour

**Recommendation:**
- **a2-highgpu-8g** for QLoRA fine-tuning
- Cost: ~$35/hour × 12 hours = **~$420** for training

### RunPod / Vast.ai (Budget Option)
**Spot Instances:**
- 2× A100 80GB: ~$1.50-2.50/hour
- 4× A100 80GB: ~$3-5/hour
- 8× A100 80GB: ~$6-10/hour

**Recommendation:**
- 4× A100 80GB spot: ~$4/hour × 6 hours = **~$24** for training
- **Warning**: Spot instances can be interrupted

### Lambda Labs
**Instance Types:**
- **8× A100 80GB**: ~$8/hour (reserved)
- **4× A100 80GB**: ~$4/hour

**Recommendation:**
- 4× A100 80GB: ~$4/hour × 6 hours = **~$24** for training
- **Best value** for consistent access

---

## Cost Breakdown Summary

### Scenario 1: Budget-Conscious (QLoRA, Spot Instances)
- **Auto-labeling**: Use API (~$100)
- **Fine-tuning**: 4× A100 spot (RunPod/Vast.ai) - ~$24
- **Generation**: 2× A100 spot - ~$12
- **Total**: **~$136**

### Scenario 2: Balanced (QLoRA, Reserved Instances)
- **Auto-labeling**: Use API (~$100)
- **Fine-tuning**: 4× A100 (Lambda Labs) - ~$24
- **Generation**: 2× A100 (Lambda Labs) - ~$12
- **Total**: **~$136**

### Scenario 3: Fast & Reliable (LoRA, AWS/GCP)
- **Auto-labeling**: Use API (~$100)
- **Fine-tuning**: 8× A100 (AWS p4d) - ~$393
- **Generation**: 4× A100 (AWS p4d) - ~$50
- **Total**: **~$543**

### Scenario 4: Maximum Speed (Full Precision, H100)
- **Auto-labeling**: Use API (~$100)
- **Fine-tuning**: 8× H100 (AWS p5) - ~$1,180
- **Generation**: 4× H100 (AWS p5) - ~$150
- **Total**: **~$1,430**

---

## RTX 5090 Setup (32GB VRAM per GPU)

### Your Hardware: RTX 5090 GPUs
- **VRAM per GPU**: 32GB (GDDR7)
- **Memory Bandwidth**: Excellent (GDDR7)
- **Compute**: Excellent (Ada Lovelace architecture)

### Configuration Options

#### Option 1: Single RTX 5090 (32GB)
**QLoRA with 4-bit Quantization:**
- Base model (4-bit): ~36 GB → **Won't fit** (exceeds 32GB)
- **Solution**: Use CPU offloading or model sharding

**Alternative: Use Smaller Model**
- Qwen2.5-VL-7B-Instruct (7B parameters)
- 4-bit: ~14 GB → **Fits comfortably**
- 8-bit: ~28 GB → **Fits with small batch**
- Batch size: 1-2
- Training time: ~12-18 hours per epoch

**Recommendation**: Not ideal for 72B model. Use 2+ GPUs or smaller model.

#### Option 2: 2× RTX 5090 (64GB total)
**QLoRA with 4-bit Quantization:**
- Base model (4-bit): ~36 GB
- Model sharding across 2 GPUs: ~18 GB per GPU
- Activations/optimizer: ~10-15 GB per GPU
- **Total per GPU**: ~28-33 GB → **Fits with gradient checkpointing**
- Batch size: 1-2 (per GPU)
- Effective batch size: 2-4 (with gradient accumulation)
- Training time: ~8-12 hours per epoch

**Recommendation**: ✅ **Works, but tight**. Use gradient checkpointing and small batches.

#### Option 3: 4× RTX 5090 (128GB total) ⭐ **RECOMMENDED**
**QLoRA with 4-bit Quantization:**
- Base model (4-bit): ~36 GB
- Model sharding: ~9 GB per GPU
- Activations/optimizer: ~10-15 GB per GPU
- **Total per GPU**: ~19-24 GB → **Comfortable fit**
- Batch size: 2-4 (per GPU)
- Effective batch size: 8-16 (with gradient accumulation)
- Training time: ~4-6 hours per epoch

**8-bit LoRA (if you want better quality):**
- Base model (8-bit): ~72 GB
- Model sharding: ~18 GB per GPU
- Activations/optimizer: ~10-15 GB per GPU
- **Total per GPU**: ~28-33 GB → **Fits with gradient checkpointing**
- Batch size: 1-2 (per GPU)
- Training time: ~6-8 hours per epoch

**Recommendation**: ✅ **Optimal setup**. Can do 4-bit QLoRA comfortably or 8-bit LoRA with checkpointing.

#### Option 4: 8× RTX 5090 (256GB total)
**QLoRA with 4-bit Quantization:**
- Model sharding: ~4.5 GB per GPU
- **Very comfortable**
- Batch size: 4-8 (per GPU)
- Effective batch size: 32-64
- Training time: ~2-3 hours per epoch

**8-bit LoRA:**
- Model sharding: ~9 GB per GPU
- **Comfortable**
- Batch size: 2-4 (per GPU)
- Training time: ~3-4 hours per epoch

**Recommendation**: ✅ **Overkill but fastest**. Great for experimentation.

### RTX 5090 Specific Optimizations

1. **Use DeepSpeed ZeRO Stage 3**:
   - Distributes model parameters across GPUs
   - Reduces memory per GPU significantly
   - Built into HuggingFace Accelerate

2. **Gradient Checkpointing**:
   - Trade compute for memory
   - Reduces activation memory by ~50%
   - Essential for 2× RTX 5090 setup

3. **Flash Attention 2**:
   - Reduces memory for attention layers
   - Faster than standard attention
   - Works great on RTX 5090

4. **Mixed Precision (BF16)**:
   - Use bfloat16 for training
   - RTX 5090 has excellent BF16 support
   - Reduces memory vs. FP32

5. **CPU Offloading (if needed)**:
   - Offload optimizer states to CPU
   - Slower but works with limited VRAM
   - Use only if absolutely necessary

### Recommended Setup for RTX 5090s

#### If You Have 2× RTX 5090:
- **Method**: QLoRA (4-bit) + DeepSpeed ZeRO Stage 3
- **Batch size**: 1 per GPU (effective 4 with gradient accumulation)
- **Gradient checkpointing**: Yes
- **Training time**: ~8-12 hours per epoch
- **Total**: ~24-36 hours for 3 epochs

#### If You Have 4× RTX 5090: ⭐ **BEST**
- **Method**: QLoRA (4-bit) + DeepSpeed ZeRO Stage 3
- **Batch size**: 2-4 per GPU (effective 16-32)
- **Gradient checkpointing**: Optional (not needed)
- **Training time**: ~4-6 hours per epoch
- **Total**: ~12-18 hours for 3 epochs

#### If You Have 8× RTX 5090:
- **Method**: LoRA (8-bit) + DeepSpeed ZeRO Stage 3
- **Batch size**: 4-8 per GPU (effective 64-128)
- **Gradient checkpointing**: No
- **Training time**: ~2-3 hours per epoch
- **Total**: ~6-9 hours for 3 epochs

## Recommended Setup

### For RTX 5090 Owners: **Use Your Local GPUs**
- **Auto-labeling**: Qwen API (~$100, no GPU needed) OR use your GPUs
- **Fine-tuning**: Your RTX 5090s (free, just electricity)
- **Generation**: Your RTX 5090s (free)
- **Total Cost**: **~$100** (just API for auto-labeling)
- **Total Time**: Depends on number of GPUs (see above)

### Why This Setup?
1. **Cost-effective**: No cloud rental costs
2. **Fast**: RTX 5090s are excellent GPUs
3. **Convenient**: No setup delays, work locally
4. **Scalable**: Can use all your GPUs efficiently

---

## Hardware Alternatives

### If You Have Local GPUs

**Minimum Local Setup:**
- 1× A100 80GB or 2× A100 40GB
- Use QLoRA with 4-bit quantization
- Batch size 1, gradient checkpointing
- Training time: ~24-36 hours

**Comfortable Local Setup:**
- 2× A100 80GB or 4× A100 40GB
- Use QLoRA with 4-bit quantization
- Batch size 2-4
- Training time: ~12-18 hours

**Optimal Local Setup:**
- 4× A100 80GB or 8× A100 40GB
- Use LoRA with 8-bit quantization
- Batch size 4-8
- Training time: ~6-9 hours

### RTX 5090 Specific Notes

**Key Advantages:**
- Excellent memory bandwidth (GDDR7)
- Great BF16 performance
- Flash Attention 2 support
- Multi-GPU scaling works well

**Limitations:**
- 32GB per GPU is tight for 72B model
- Need 2+ GPUs for comfortable training
- Model sharding required (DeepSpeed ZeRO)

**Workarounds:**
- Use DeepSpeed ZeRO Stage 3 (distributes model)
- Gradient checkpointing (reduces activations)
- CPU offloading for optimizer states (if needed)
- 4-bit quantization essential (QLoRA)

---

## Software Requirements

### Required Libraries
- PyTorch 2.0+ (CUDA 11.8+ or 12.1+)
- transformers >= 4.37.0 (Qwen2.5-VL support)
- peft (for LoRA/QLoRA)
- bitsandbytes (for 4-bit quantization)
- accelerate (for multi-GPU)
- flash-attention (optional, faster attention)

### Disk Space
- Model weights: ~144 GB (FP16) or ~36 GB (4-bit)
- Training data: ~10-20 GB (images + JSON)
- Checkpoints: ~5-10 GB (LoRA adapters)
- **Total**: ~150-200 GB

### Network
- Model download: ~144 GB (one-time)
- Fast internet recommended (HuggingFace download)

---

## Action Plan

### Step 1: Auto-Labeling (Week 1)
- **Option A**: Use Qwen API (~$100, no GPU)
- **Option B**: Rent 2× A100 for ~$12 (if API unavailable)

### Step 2: Fine-Tuning (Week 3)
- **Recommended**: Rent 4× A100 80GB via Lambda Labs (~$24)
- **Alternative**: Use AWS/GCP if Lambda unavailable (~$400)
- **Budget**: Use spot instances (~$24, risk of interruption)

### Step 3: Generation (Week 4+)
- **Recommended**: Rent 2× A100 80GB via Lambda Labs (~$12)
- **Alternative**: Use same instance as training

---

## Summary Table

### Cloud Option (No Local GPUs)
| Phase | GPU Requirement | Cost (Cloud) | Time |
|-------|----------------|--------------|------|
| **Auto-Labeling** | API (no GPU) or 2× A100 | $100 (API) or $12 (GPU) | 2-4 hours |
| **Fine-Tuning** | 4× A100 80GB (QLoRA) | $24 (Lambda) or $400 (AWS) | 6-9 hours |
| **Generation** | 2× A100 80GB | $12 (Lambda) or $50 (AWS) | As needed |
| **Total** | - | **~$136** (budget) or **~$550** (premium) | ~20-30 hours |

### RTX 5090 Option (Your Setup) ⭐
| Phase | GPU Requirement | Cost | Time |
|-------|----------------|------|------|
| **Auto-Labeling** | API (no GPU) or 2× RTX 5090 | $100 (API) or $0 (local) | 2-4 hours |
| **Fine-Tuning** | 4× RTX 5090 (QLoRA + ZeRO) | $0 (local) | 12-18 hours |
| **Generation** | 2× RTX 5090 | $0 (local) | As needed |
| **Total** | - | **~$100** (just API) | ~15-25 hours |

---

## Next Steps

1. **Decide on budget**: Budget (~$136) vs. Premium (~$550)
2. **Set up cloud account**: Lambda Labs (recommended) or AWS/GCP
3. **Test auto-labeling**: Start with 10-20 frames via API
4. **Scale up**: Process all 5,730 frames
5. **Fine-tune**: Rent GPUs for training phase

---

## RTX 5090 Implementation Checklist

### Setup Steps:
1. ✅ **Install DeepSpeed**: `pip install deepspeed`
2. ✅ **Configure Accelerate**: `accelerate config` (select multi-GPU, ZeRO Stage 3)
3. ✅ **Install Flash Attention 2**: `pip install flash-attn --no-build-isolation`
4. ✅ **Test model loading**: Load Qwen2.5-VL-72B with 4-bit quantization
5. ✅ **Test inference**: Run a few forward passes to verify memory usage
6. ✅ **Start training**: Use DeepSpeed launcher or Accelerate

### Code Configuration:
```python
# Use DeepSpeed ZeRO Stage 3 config
deepspeed_config = {
    "zero_optimization": {
        "stage": 3,
        "offload_optimizer": {
            "device": "cpu",  # Optional: offload to CPU if needed
        }
    },
    "gradient_checkpointing": True,  # For 2× RTX 5090
    "bf16": {
        "enabled": True
    }
}
```

### Questions to Consider

1. **How many RTX 5090s do you have?** (2, 4, or 8?)
2. **API Access**: Can you use Qwen API for auto-labeling? (saves GPU time)
3. **Timeline**: How quickly do you need results? (affects batch size choices)
4. **Quality vs. Speed**: Prefer 4-bit QLoRA (faster) or 8-bit LoRA (better quality)?
5. **Local Setup**: Do you have DeepSpeed and multi-GPU setup configured?
