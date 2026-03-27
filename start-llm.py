#!/usr/bin/env python3
"""
本地模型启动器 (5090 极限优化版)
在 WSL 中运行: python3 start-llm.py
"""

import os
import subprocess
import time
import platform


def is_wsl():
    return "microsoft" in platform.uname().release.lower() or os.path.exists(
        "/proc/version"
    )


def run_cmd(cmd):
    result = subprocess.run(
        f"bash -c '{cmd}'", shell=True, capture_output=True, text=True
    )
    return result.returncode, result.stdout, result.stderr


def check_port(port):
    code, out, _ = run_cmd(f"lsof -i:{port} -t")
    return code == 0 and out.strip() != ""


def kill_port(port):
    if check_port(port):
        run_cmd(f"lsof -i:{port} -t | xargs kill -9")
        time.sleep(1)


def start_35b():
    if check_port(8888):
        print("[跳过] Qwen3.5-35B 视觉版 已在运行 (端口 8888)")
        return

    if check_port(8887):
        print("[警告] 正在关闭 35B-Opus 以释放显存...")
        kill_port(8887)

    print("[启动] Qwen3.5-35B 视觉版 (端口 8888)...")
    cmd = """cd /home/dreamerzho/projects/llama.cpp/build/bin && nohup ./llama-server -m /home/dreamerzho/models/Qwen3.5-35B-A3B-Q4_K_M.gguf --mmproj /home/dreamerzho/models/Qwen3.5-35B-A3B-mmproj-F16.gguf --ctx-size 8192 -ngl 99 --flash-attn on -b 1024 -t 8 --port 8888 -a qwen3.5-35b > /home/dreamerzho/qwen35b.log 2>&1 &"""
    subprocess.Popen(f"bash -c '{cmd}'", shell=True)
    print("[OK] 已启动，等待加载...")


def start_35b_opus():
    if check_port(8887):
        print("[跳过] Qwen3.5-35B-Opus 已在运行 (端口 8887)")
        return

    if check_port(8888):
        print("[警告] 正在关闭 35B 视觉版以释放显存...")
        kill_port(8888)

    print("[启动] Qwen3.5-35B-Opus (端口 8887)...")
    cmd = """cd /home/dreamerzho/projects/llama.cpp/build/bin && nohup ./llama-server -m /home/dreamerzho/models/Qwen3.5-35B-A3B-Claude-4.6-Opus-Reasoning-Distilled.Q4_K_M.gguf --ctx-size 16384 -ngl 99 --flash-attn on -b 1024 -t 8 --port 8887 -a qwen3.5-35b-opus > /home/dreamerzho/opus.log 2>&1 &"""
    subprocess.Popen(f"bash -c '{cmd}'", shell=True)
    print("[OK] 已启动，等待加载...")


def start_embed():
    if check_port(8891):
        print("[跳过] nomic-embed 已在运行 (端口 8891)")
        return
    print("[启动] nomic-embed (端口 8891)...")
    cmd = """cd /home/dreamerzho/projects/llama.cpp/build/bin && nohup ./llama-server -m /home/dreamerzho/models/nomic-embed-text-v1.5-Q4_K_M.gguf --ctx-size 2048 --embeddings -ngl 99 -t 8 --port 8891 -a nomic-embed > /home/dreamerzho/embed.log 2>&1 &"""
    subprocess.Popen(f"bash -c '{cmd}'", shell=True)
    print("[OK] 已启动，等待加载...")


def start_has():
    if check_port(8889):
        print("[跳过] HAS 已在运行 (端口 8889)")
        return
    print("[启动] HAS (端口 8889)...")
    cmd = """cd /home/dreamerzho/projects/llama.cpp/build/bin && nohup ./llama-server -m /home/dreamerzho/models/has_4.0_0.6B_q4.gguf --ctx-size 4096 -ngl 99 -t 8 --port 8889 -a has > /home/dreamerzho/has.log 2>&1 &"""
    subprocess.Popen(f"bash -c '{cmd}'", shell=True)
    print("[OK] 已启动，等待加载...")


def start_asr():
    if check_port(8890):
        print("[跳过] Whisper ASR 已在运行 (端口 8890)")
        return
    print("[启动] Whisper ASR (端口 8890)...")
    cmd = """export HF_HOME=/tmp/huggingface && cd /home/dreamerzho && nohup python3 asr-server.py > /home/dreamerzho/asr.log 2>&1 &"""
    subprocess.Popen(f"bash -c '{cmd}'", shell=True)
    print("[OK] 已启动，等待加载...")


def show_status():
    print("\n=== 服务状态 ===")
    ports = {
        8888: "Qwen3.5-35B(视觉)",
        8887: "Qwen3.5-35B-Opus",
        8891: "nomic-embed",
        8889: "HAS",
        8890: "Whisper ASR",
    }
    for port, name in ports.items():
        status = "✓ 运行中" if check_port(port) else "✗ 未运行"
        print(f"  端口 {port} ({name}): {status}")
    print()


def stop_all():
    print("[停止] 清理所有模型服务进程...")
    run_cmd("pkill -f llama-server")
    run_cmd("pkill -f asr-server.py")
    print("[OK] 所有端口已释放")


def main():
    if is_wsl():
        print("✓ 检测到 WSL 环境")

    code, _, _ = run_cmd("which lsof")
    if code != 0:
        print("[警告] 未安装 lsof，请先运行: sudo apt install lsof")

    while True:
        print("\n" + "=" * 45)
        print("   LLaMA 模型编排中枢 (5090 优化版)")
        print("=" * 45)
        show_status()
        print("可选操作:")
        print("  1. 启动 Qwen3.5-35B (视觉版)")
        print("  2. 启动 Qwen3.5-35B-Opus (推理版, 会自动踢掉视觉版)")
        print("  3. 启动 nomic-embed")
        print("  4. 启动 HAS 0.6B")
        print("  5. 启动 Whisper ASR")
        print("  6. 启动轻量集群 (Embed + HAS + ASR)")
        print("  7. 启动战斗形态 (Opus推理 + 轻量集群)")
        print("  8. 停止所有模型")
        print("  0. 退出管理面板")
        print()

        choice = input("请选择指令: ").strip()

        if choice == "0":
            break
        elif choice == "1":
            start_35b()
        elif choice == "2":
            start_35b_opus()
        elif choice == "3":
            start_embed()
        elif choice == "4":
            start_has()
        elif choice == "5":
            start_asr()
        elif choice == "6":
            start_embed()
            start_has()
            start_asr()
        elif choice == "7":
            start_35b_opus()
            start_embed()
            start_has()
            start_asr()
        elif choice == "8":
            stop_all()

        if choice in ["1", "2", "3", "4", "5", "6", "7"]:
            print("\n等待模型分配显存...")
            time.sleep(5)


if __name__ == "__main__":
    main()
