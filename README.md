# LLM Deploy Skill

本地 LLM 模型部署技能，基于 llama.cpp 在 WSL2 + RTX 5090 环境下运行 Qwen3.5-35B-A3B MoE 模型。

## 文件说明

| 文件 | 说明 |
|------|------|
| `llm-deploy.skill` | Claude Code 技能包，可直接安装 |
| `SKILL.md` | 技能源码 |
| `QWEN35_MOE_RTX5090_DEPLOYMENT_GUIDE.md` | 详细部署指南 |
| `start-llm.py` | 交互式启动脚本 |
| `start-tmux.sh` | tmux 一键启动脚本 |

## 快速使用

1. 下载 `llm-deploy.skill`
2. 复制到 `~/.claude/skills/` 目录
3. 重启 Claude Code 即可使用

## 触发关键词

- "启动 LLM"
- "deploy model"
- "stop model"
- "check model status"
- "llm service"

## 服务端口

| 端口 | 模型 |
|------|------|
| 8887 | Opus 推理版 |
| 8888 | 视觉版 |
| 8891 | Embedding |
| 8889 | HAS |
| 8890 | Whisper ASR |

详情见 `QWEN35_MOE_RTX5090_DEPLOYMENT_GUIDE.md`
