#!/bin/bash
# Qwen2.5-32B-Instruct vLLM 서빙 스크립트
# GPU: A100 (80GB) 기준
#
# 사전 설치:
#   pip install vllm
#
# 사용법:
#   bash scripts/vllm_serve.sh

MODEL="Qwen/Qwen2.5-32B-Instruct"
PORT=8000

echo "=== Legal RAG - vLLM Server ==="
echo "Model: ${MODEL}"
echo "Port:  ${PORT}"
echo "GPU:   A100"
echo "==============================="

python -m vllm.entrypoints.openai.api_server \
    --model "${MODEL}" \
    --port "${PORT}" \
    --tensor-parallel-size 1 \
    --max-model-len 8192 \
    --gpu-memory-utilization 0.90 \
    --dtype auto \
    --trust-remote-code \
    --served-model-name "${MODEL}"
