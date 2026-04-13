#!/bin/bash
# ================================================================
# PharmaOps Intelligence -- Remote GPU Setup Script
# ================================================================
# Run this on your L4 GPU server (Ubuntu 22.04) after cloning the repo
# Usage: chmod +x setup.sh && ./setup.sh
# ================================================================

set -e

echo "============================================"
echo "PharmaOps Intelligence -- Server Setup"
echo "============================================"

# 1. Verify GPU
echo ""
echo "[1/7] Checking GPU..."
if ! command -v nvidia-smi &> /dev/null; then
    echo "ERROR: nvidia-smi not found. Install NVIDIA drivers first."
    exit 1
fi
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "GPU check passed."

# 2. Install Docker if needed
echo ""
echo "[2/7] Checking Docker..."
if ! command -v docker &> /dev/null; then
    echo "Installing Docker..."
    curl -fsSL https://get.docker.com | sh
    sudo usermod -aG docker $USER
    echo "Docker installed. You may need to log out and back in."
fi
docker --version

# 3. Install Docker Compose plugin
echo ""
echo "[3/7] Checking Docker Compose..."
if ! docker compose version &> /dev/null; then
    echo "Installing Docker Compose plugin..."
    sudo apt-get update
    sudo apt-get install -y docker-compose-plugin
fi
docker compose version

# 4. Install NVIDIA Container Toolkit
echo ""
echo "[4/7] Checking NVIDIA Container Toolkit..."
if ! dpkg -l | grep -q nvidia-container-toolkit; then
    echo "Installing NVIDIA Container Toolkit..."
    distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
    curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
    curl -s -L https://nvidia.github.io/libnvidia-container/$distribution/libnvidia-container.list | \
        sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
        sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
    sudo apt-get update
    sudo apt-get install -y nvidia-container-toolkit
    sudo nvidia-ctk runtime configure --runtime=docker
    sudo systemctl restart docker
fi
echo "NVIDIA Container Toolkit ready."

# 5. Download Qwen3-14B GGUF model
echo ""
echo "[5/7] Downloading Qwen3-14B model..."
mkdir -p models
if [ ! -f "models/qwen3-14b-q4_k_m.gguf" ]; then
    echo "Downloading Qwen3-14B Q4_K_M (approx 9 GB)..."
    # Using huggingface-cli or wget
    if command -v huggingface-cli &> /dev/null; then
        huggingface-cli download bartowski/Qwen3-14B-GGUF --include "Qwen3-14B-Q4_K_M.gguf" --local-dir models/
        mv models/Qwen3-14B-Q4_K_M.gguf models/qwen3-14b-q4_k_m.gguf 2>/dev/null || true
    else
        pip install huggingface-hub
        huggingface-cli download bartowski/Qwen3-14B-GGUF --include "Qwen3-14B-Q4_K_M.gguf" --local-dir models/
        mv models/Qwen3-14B-Q4_K_M.gguf models/qwen3-14b-q4_k_m.gguf 2>/dev/null || true
    fi
    echo "Model downloaded."
else
    echo "Model already exists."
fi

# 6. Copy production env
echo ""
echo "[6/7] Setting up environment..."
if [ ! -f ".env" ] || [ "$1" == "--reset-env" ]; then
    cp .env.production .env
    echo "Production .env created. Review and update API_KEY before going live."
else
    echo ".env already exists. Using existing configuration."
fi

# 7. Start all services
echo ""
echo "[7/7] Starting services..."
docker compose up -d

echo ""
echo "Waiting for services to start..."
sleep 30

# Pull embedding model into Ollama
echo "Pulling nomic-embed-text embedding model..."
docker exec pharmaops-intelligence-ollama-1 ollama pull nomic-embed-text

echo ""
echo "============================================"
echo "PharmaOps Intelligence is starting up!"
echo "============================================"
echo ""
echo "Services:"
echo "  Frontend:    http://localhost:3000"
echo "  Backend API: http://localhost:8000"
echo "  API Docs:    http://localhost:8000/docs"
echo "  Health:      http://localhost:8000/health"
echo "  OpenSearch:  https://localhost:9200"
echo "  Neo4j:       http://localhost:7474"
echo "  Langflow:    http://localhost:7860"
echo "  llama.cpp:   http://localhost:8080"
echo ""
echo "Check service status: docker compose ps"
echo "View logs:            docker compose logs -f"
echo "Stop all:             docker compose down"
echo ""
