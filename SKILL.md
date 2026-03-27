---
name: llm-deploy
description: Deploy and manage local LLM models using llama.cpp in WSL2 with NVIDIA RTX 5090. Use this skill when the user wants to start, stop, or manage local LLM services (Qwen3.5-35B, Opus, vision models, embedding, ASR). Triggers on phrases like "start LLM", "launch model", "deploy model", "stop model", "check model status", "llm service", "tmux LLM", or when working with llama-server.
---

# LLM Deploy Skill

## Overview

This skill enables deployment and management of local LLM models using llama.cpp in WSL2 environments with NVIDIA RTX 5090 GPU. It provides workflow for starting/stopping models, checking status, and troubleshooting.

## Quick Start

### Check Current Status

```bash
/home/dreamerzho/status-tmux.sh
```

Or check ports directly:
```bash
lsof -i:8887 -i:8888 -i:8889 -i:8890 -i:8891
```

### Start All Services (Recommended)

```bash
/home/dreamerzho/start-tmux.sh
```

### Interactive Menu

```bash
python3 /home/dreamerzho/start-llm.py
```

---

## Service Architecture

| Port | Model | Purpose | Command |
|------|-------|---------|---------|
| 8887 | Qwen3.5-35B-Opus | Pure text reasoning (max 16K ctx) | `--ctx-size 16384 --flash-attn on` |
| 8888 | Qwen3.5-35B (Vision) | Image understanding | `--mmproj mmproj.gguf` |
| 8891 | nomic-embed | Embedding service | `--embeddings` |
| 8889 | HAS 0.6B | Privacy sanitization | Standard |
| 8890 | Whisper ASR | Speech to text | Python Flask server |

---

## Model Files

| Model | Path | Size |
|-------|------|------|
| Opus | `/home/dreamerzho/models/Qwen3.5-35B-A3B-Claude-4.6-Opus-Reasoning-Distilled.Q4_K_M.gguf` | 20GB |
| Vision | `/home/dreamerzho/models/Qwen3.5-35B-A3B-Q4_K_M.gguf` | 21GB |
| Vision Projector | `/home/dreamerzho/models/Qwen3.5-35B-A3B-mmproj-F16.gguf` | 858MB |
| Embedding | `/home/dreamerzho/models/nomic-embed-text-v1.5-Q4_K_M.gguf` | 81MB |
| HAS | `/home/dreamerzho/models/has_4.0_0.6B_q4.gguf` | 379MB |

---

## llama-server Path

```
/home/dreamerzho/projects/llama.cpp/build/bin/llama-server
```

---

## Key Parameters

| Parameter | Value | Purpose |
|-----------|-------|---------|
| `--flash-attn on` | on | Flash Attention - improves VRAM usage and speed |
| `-b 1024` | 1024 | Batch size - RTX 5090 optimal |
| `-ngl 99` | 99 | GPU layers - maximum offload |
| `-t 8` | 8 | CPU threads |
| `--ctx-size` | 8192/16384 | Context window size |

**Important**: Use `--flash-attn on` NOT `-fa` (deprecated syntax).

---

## Workflow: Start Opus Model

```bash
cd /home/dreamerzho/projects/llama.cpp/build/bin

nohup ./llama-server \
  -m /home/dreamerzho/models/Qwen3.5-35B-A3B-Claude-4.6-Opus-Reasoning-Distilled.Q4_K_M.gguf \
  --ctx-size 16384 \
  -ngl 99 \
  --flash-attn on \
  -b 1024 \
  -t 8 \
  --port 8887 \
  -a qwen3.5-35b-opus \
  > /home/dreamerzho/opus.log 2>&1 &
```

---

## Workflow: Start Embedding Model

```bash
cd /home/dreamerzho/projects/llama.cpp/build/bin

nohup ./llama-server \
  -m /home/dreamerzho/models/nomic-embed-text-v1.5-Q4_K_M.gguf \
  --ctx-size 2048 \
  --embeddings \
  -ngl 99 \
  -t 8 \
  --port 8891 \
  -a nomic-embed \
  > /home/dreamerzho/embed.log 2>&1 &
```

---

## VRAM Management

**Critical**: 32GB VRAM cannot hold two 35B models simultaneously.

If port 8887 (Opus) is running and you want to start 8888 (Vision):
1. Kill port 8887 first: `kill $(lsof -t -i:8887)`
2. Wait 2 seconds
3. Start port 8888

The `start-llm.py` script handles this automatically.

---

## Testing API

### Check if Service is Running

```bash
curl http://localhost:8887/v1/models
```

### Test Chat Completion

```bash
curl -s http://localhost:8887/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3.5-35b-opus",
    "messages": [{"role": "user", "content": "Hello!"}],
    "max_tokens": 100
  }'
```

### Test Embedding

```bash
curl -s http://localhost:8891/v1/embeddings \
  -H "Content-Type: application/json" \
  -d '{"input": "Hello world", "model": "nomic-embed"}'
```

---

## tmux Commands

| Command | Description |
|---------|-------------|
| `tmux attach -t llm-services` | View running services |
| `Ctrl+B D` | Detach (services keep running) |
| `tmux kill-session -t llm-services` | Stop all services |
| `tmux list-windows -t llm-services` | List windows |

---

## Troubleshooting

### Model Won't Load / OOM

- Reduce `--ctx-size` (16K → 8K)
- Check if another 35B model is running: `lsof -i:8887 -i:8888`

### Port Already in Use

```bash
kill $(lsof -t -i:PORT)
```

### Flash Attention Error

If you see `error: unknown value for --flash-attn: '-b'`, the parameter syntax is wrong.

**Wrong**: `-fa -b 1024`
**Correct**: `--flash-attn on -b 1024`

### Check GPU Status

```bash
nvidia-smi
```

### Check VRAM Usage

```bash
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
```

---

## Startup Scripts

| Script | Purpose |
|--------|---------|
| `/home/dreamerzho/start-tmux.sh` | Start all services in tmux |
| `/home/dreamerzho/start-llm.py` | Interactive menu (choose which to start) |
| `/home/dreamerzho/status-tmux.sh` | Show service status |

---

## API Compatibility

All llama-server instances provide **OpenAI-compatible API**:

```
http://localhost:PORT/v1/chat/completions
http://localhost:PORT/v1/embeddings
http://localhost:PORT/v1/models
```

Use any OpenAI-compatible client:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8887/v1",
    api_key="sk-no-key-required"
)

response = client.chat.completions.create(
    model="qwen3.5-35b-opus",
    messages=[{"role": "user", "content": "Hello!"}]
)
```

---

## Notes

- Opus model outputs `<thinking>` tags - filter in downstream processing if needed
- Model loading takes 30-60 seconds
- Services are CPU-light, GPU-heavy
- Whisper ASR requires `HF_HOME=/tmp/huggingface` for model cache
