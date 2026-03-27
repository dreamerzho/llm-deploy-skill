# Qwen3.5-35B-A3B MoE 模型在 RTX 5090 上的部署指南

> 本文档记录了在 WSL2 环境下，使用 llama.cpp 在 RTX 5090 (32GB VRAM) 上部署 Qwen3.5-35B-A3B MoE 模型的完整流程。

## 环境信息

| 项目 | 配置 |
|------|------|
| GPU | NVIDIA RTX 5090 |
| 显存 | 32GB |
| 系统 | WSL2 (Ubuntu) |
| 框架 | llama.cpp (原生 C++) |
| 模型格式 | GGUF (Q4_K_M) |

## 背景与问题

Qwen3.5-35B-A3B 是阿里云在 2026年2月发布的最新 MoE（混合专家）架构模型。由于发布时机较新，现有的 Python 推理框架存在支持滞后的问题。

### 遇到的问题

| 框架 | 版本 | 是否支持 |
|------|------|---------|
| vLLM | 0.16.0 / 0.16.1 nightly | ❌ 不支持 |
| transformers | 最新版 | ❌ 不支持 |
| llama-cpp-python | pip 包 | ❌ 底层 C++ 未合并 |

### 原因分析

第三方 Python 包（如 llama-cpp-python）的更新速度滞后，预编译的 Wheel 包中底层 C++ 核心尚未包含 `qwen35moe` 架构支持。

## 解决方案

使用 **llama.cpp 官方原生 C++ 服务程序**（llama-server），绕过第三方 Python 包，直接调用最新支持新架构的底层 C++ 代码。

### 优势

1. **及时支持新架构**：llama.cpp 官方在 2026年2月底即合并了 qwen35moe 支持
2. **兼容 OpenAI API**：llama-server 提供完全兼容 OpenAI 格式的 HTTP 接口
3. **免安装 Python 包**：无需 pip 安装，直接编译运行
4. **显存自动分配**：支持单卡和多卡张量切分

## 部署步骤

### 第一步：下载 GGUF 模型

模型下载地址（通过 hf-mirror 镜像）：

```bash
wget https://hf-mirror.com/unsloth/Qwen3.5-35B-A3B-GGUF/resolve/main/Qwen3.5-35B-A3B-Q4_K_M.gguf
```

或使用代理下载：

```bash
export http_proxy=http://127.0.0.1:7890
export https_proxy=http://127.0.0.1:7890
wget https://hf-mirror.com/unsloth/Qwen3.5-35B-A3B-GGUF/resolve/main/Qwen3.5-35B-A3B-Q4_K_M.gguf
```

将模型移动到 models 目录：

```bash
mkdir -p /home/dreamerzho/models
mv Qwen3.5-35B-A3B-Q4_K_M.gguf /home/dreamerzho/models/
```

### 第二步：下载并编译 llama.cpp

```bash
# 克隆源码
git clone https://github.com/ggerganov/llama.cpp.git /home/dreamerzho/projects/llama.cpp

# 进入目录
cd /home/dreamerzho/projects/llama.cpp

# 创建编译目录
mkdir build && cd build

# 配置 CMake（启用 CUDA 支持）
cmake .. -DGGML_CUDA=ON

# 编译（使用 8 线程）
cmake --build . --config Release -j 8
```

编译完成后，可执行文件位于 `build/bin/llama-server`。

### 第三步：启动服务

基本启动命令：

```bash
cd /home/dreamerzho/projects/llama.cpp/build/bin

./llama-server \
  -m /home/dreamerzho/models/Qwen3.5-35B-A3B-Q4_K_M.gguf \
  --ctx-size 8192 \
  -ngl 99 \
  -fa \
  -b 1024 \
  -t 8 \
  --port 8888 \
  --host 0.0.0.0
```

### 第四步：API 调用

使用 OpenAI Python 库调用：

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:8888/v1",
    api_key="sk-no-key-required"
)

response = client.chat.completions.create(
    model="qwen3.5-35b",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello!"}
    ],
    temperature=0.7,
    max_tokens=2048
)

print(response.choices[0].message.content)
```

## RTX 5090 优化参数

| 参数 | 值 | 说明 |
|------|-----|------|
| `-fa` | 启用 | Flash Attention，显著优化显存占用和长文本速度 |
| `-b 1024` | 1024 | 批处理大小，5090 优化值 |
| `-ngl 99` | 99 | 将所有层卸载到 GPU（999 = 最大可能） |
| `-t 8` | 8 | CPU 线程数，根据物理核心数设置 |
| `--ctx-size` | 8192/16384 | 上下文窗口大小 |

### 显存占用参考

| 模型 | 量化 | 上下文 | 预估显存 |
|------|------|--------|---------|
| Qwen3.5-35B-A3B | Q4_K_M | 8K | ~20GB |
| Qwen3.5-35B-A3B | Q4_K_M | 16K | ~24GB |

## 关键发现

### 1. 两个 35B 模型不能共存

32GB 显存无法同时运行两个 35B Q4_K_M 模型。实测发现：
- 运行 Opus（16K 上下文）占用约 24GB
- 此时无法再加载第二个 35B 模型

### 2. 稳定最大上下文

| 上下文大小 | 状态 |
|-----------|------|
| 16K | ✅ 稳定 |
| 20K | ❌ OOM |
| 24K | ❌ OOM |

### 3. VRAM 互斥逻辑

在 `start-llm.py` 中实现了端口检测和自动切换逻辑：

```python
def start_35b():
    if check_port(8887):
        print("[警告] 正在关闭 35B-Opus 以释放显存...")
        kill_port(8887)  # 关闭 Opus 释放显存
    # 启动视觉版...
```

## 服务端口配置

| 端口 | 模型 | 用途 |
|------|------|------|
| 8887 | Qwen3.5-35B-Opus | 纯文本推理（最大 16K 上下文） |
| 8888 | Qwen3.5-35B（视觉版） | 支持图片理解 |
| 8891 | nomic-embed | Embedding 服务 |
| 8889 | HAS 0.6B | 隐私内容处理 |
| 8890 | Whisper ASR | 语音转文字 |

## Cherry Studio 配置

在 Cherry Studio 中添加自定义 API 提供者：

| 配置项 | 值 |
|--------|-----|
| 提供者名称 | Local LLM |
| API 类型 | OpenAI 兼容 |
| API 地址 | `http://localhost` |
| 模型名称 | `qwen3.5-35b-opus`（对应端口 8887） |

## 启动脚本

### tmux 启动脚本 (`start-tmux.sh`)

```bash
#!/bin/bash
SESSION="llm-services"
LLAMA_DIR="/home/dreamerzho/projects/llama.cpp/build/bin"
MODEL_DIR="/home/dreamerzho/models"

tmux new-session -d -s "$SESSION" -n "monitor"

# 启动 Opus
tmux send-keys -t "$SESSION:monitor" "cd $LLAMA_DIR && ./llama-server -m $MODEL_DIR/Qwen3.5-35B-A3B-Claude-4.6-Opus-Reasoning-Distilled.Q4_K_M.gguf --ctx-size 16384 -ngl 99 -fa -b 1024 -t 8 --port 8887 -a qwen3.5-35b-opus" Enter

# 分割窗口启动 Embedding
tmux split-window -t "$SESSION:monitor" -v
tmux send-keys -t "$SESSION:monitor.right" "cd $LLAMA_DIR && ./llama-server -m $MODEL_DIR/nomic-embed-text-v1.5-Q4_K_M.gguf --ctx-size 2048 --embeddings -ngl 99 -t 8 --port 8891 -a nomic-embed" Enter

# 启动 HAS
tmux split-window -t "$SESSION:monitor" -v
tmux send-keys -t "$SESSION:monitor.right" "cd $LLAMA_DIR && ./llama-server -m $MODEL_DIR/has_4.0_0.6B_q4.gguf --ctx-size 4096 -ngl 99 -t 8 --port 8889 -a has" Enter

tmux select-layout -t "$SESSION:monitor" tiled
```

### tmux 命令

```bash
# 启动所有服务
./start-tmux.sh

# 查看服务状态
tmux attach -t llm-services

# 分离会话（服务继续运行）
Ctrl+B D

# 停止所有服务
tmux kill-session -t llm-services
```

## 故障排除

### 模型加载超时

如果模型加载时间过长（超过 5 分钟），可能是：
1. 磁盘 I/O 瓶颈 - 考虑使用 NVMe 存储
2. 显存碎片 - 重启服务释放显存

### OOM（显存不足）

降低上下文大小：
```bash
--ctx-size 8192  # 从 16384 降低
```

### API 连接失败

检查服务是否正常运行：
```bash
curl http://localhost:8888/v1/models
```

## 相关文件路径

| 文件 | 路径 |
|------|------|
| 主启动器 | `/home/dreamerzho/start-llm.py` |
| tmux 启动脚本 | `/home/dreamerzho/start-tmux.sh` |
| tmux 状态查看 | `/home/dreamerzho/status-tmux.sh` |
| Opus 模型 | `/home/dreamerzho/models/Qwen3.5-35B-A3B-Claude-4.6-Opus-Reasoning-Distilled.Q4_K_M.gguf` |
| 视觉版模型 | `/home/dreamerzho/models/Qwen3.5-35B-A3B-Q4_K_M.gguf` |
| Vision Projector | `/home/dreamerzho/models/Qwen3.5-35B-A3B-mmproj-F16.gguf` |

## 总结

通过使用 llama.cpp 原生 C++ 服务程序，成功绕过了 Python 包的更新滞后问题，实现了 Qwen3.5-35B-A3B MoE 模型在 RTX 5090 上的高效部署。关键优化包括 Flash Attention 和合适的批处理大小，确保了模型的稳定运行和良好的推理性能。

---

*文档生成时间：2026年3月*
*适用环境：WSL2 + RTX 5090 + llama.cpp*
