#!/usr/bin/env bash
# Download Qwen3-ASR model (default 0.6B）
# Usage:./download-model.sh [Qwen/Qwen3-ASR-1.7B]
set -euo pipefail
cd "$(dirname "$0")"

REPO="${1:-Qwen/Qwen3-ASR-0.6B}"
DIR="models/$(basename "$REPO")"

export HF_ENDPOINT="${HF_ENDPOINT:-https://hf-mirror.com}"
export HF_HUB_DISABLE_XET=1

echo "Download $REPO -> $DIR"
.venv/bin/hf download "$REPO" --local-dir "$DIR"
echo "Complete:$DIR"
