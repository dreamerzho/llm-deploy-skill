#!/bin/bash
# tmux 模型服务管理脚本

SESSION="llm-services"
LLAMA_DIR="/home/dreamerzho/projects/llama.cpp/build/bin"
MODEL_DIR="/home/dreamerzho/models"
LOG_DIR="/home/dreamerzho"

# 如果已存在则附加
if tmux has-session -t "$SESSION" 2>/dev/null; then
    echo "会话已存在，附加中..."
    tmux attach -t "$SESSION"
    exit 0
fi

# 创建新会话（不自动绑定窗口）
tmux new-session -d -s "$SESSION" -n "monitor"

# 启动 Opus 推理版 (端口 8887)
tmux send-keys -t "$SESSION:monitor" "cd $LLAMA_DIR && ./llama-server -m $MODEL_DIR/Qwen3.5-35B-A3B-Claude-4.6-Opus-Reasoning-Distilled.Q4_K_M.gguf --ctx-size 16384 -ngl 99 --flash-attn on -b 1024 -t 8 --port 8887 -a qwen3.5-35b-opus" Enter
tmux send-keys -t "$SESSION:monitor" "" Enter

# 分割窗口，启动 Embedding
tmux split-window -t "$SESSION:monitor" -v
tmux send-keys -t "$SESSION:monitor.right" "cd $LLAMA_DIR && ./llama-server -m $MODEL_DIR/nomic-embed-text-v1.5-Q4_K_M.gguf --ctx-size 2048 --embeddings -ngl 99 -t 8 --port 8891 -a nomic-embed" Enter

# 分割窗口，启动 HAS
tmux split-window -t "$SESSION:monitor" -v
tmux send-keys -t "$SESSION:monitor.right" "cd $LLAMA_DIR && ./llama-server -m $MODEL_DIR/has_4.0_0.6B_q4.gguf --ctx-size 4096 -ngl 99 -t 8 --port 8889 -a has" Enter

# 分割窗口，启动 Whisper ASR
tmux split-window -t "$SESSION:monitor" -v
tmux send-keys -t "$SESSION:monitor.right" "export HF_HOME=/tmp/huggingface && cd /home/dreamerzho && python3 asr-server.py" Enter

# 布局
tmux select-layout -t "$SESSION:monitor" tiled

echo "✅ 模型服务已在后台启动 (tmux session: $SESSION)"
echo ""
echo "命令:"
echo "  tmux attach -t $SESSION   # 查看服务状态"
echo "  tmux kill-session -t $SESSION  # 停止所有服务"
echo "  Ctrl+B D                 # 分离会话（服务继续运行）"
