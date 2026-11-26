#!/usr/bin/env bash
# ==============================================================================
# AWS Free Tier (EC2 t2.micro) Automated Deployment Script
# Project: AI Agentic Trip Concierge
# ==============================================================================
# This script prepares an AWS Free Tier instance (1 vCPU, 1 GB RAM):
# 1. Configures a 2GB Swapfile (CRUCIAL: prevents Out-Of-Memory crashes on 1GB RAM)
# 2. Installs Docker & Docker Compose
# 3. Builds and launches the Streamlit app container with auto-restart
# ==============================================================================

set -e

echo "=========================================================="
echo "🚀 Starting AWS Free Tier Deployment for Trip Concierge"
echo "=========================================================="

# ------------------------------------------------------------------------------
# 1. CONFIGURE 2GB SWAP FILE (Essential for t2.micro / 1GB RAM)
# ------------------------------------------------------------------------------
if [ ! -f /swapfile ]; then
    echo "[1/4] Configuring 2GB Swap space to prevent 1GB RAM OOM freezes..."
    sudo fallocate -l 2G /swapfile || sudo dd if=/dev/zero of=/swapfile bs=1M count=2048
    sudo chmod 600 /swapfile
    sudo mkswap /swapfile
    sudo swapon /swapfile
    echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
    echo "✅ 2GB Swap successfully created and activated."
else
    echo "[1/4] Swap space already configured."
fi

# ------------------------------------------------------------------------------
# 2. UPDATE SYSTEM & INSTALL DOCKER
# ------------------------------------------------------------------------------
echo "[2/4] Checking and installing Docker & Docker Compose..."
if ! command -v docker &> /dev/null; then
    sudo apt-get update -y
    sudo apt-get install -y docker.io docker-compose-v2 curl git
    sudo systemctl enable --now docker
    sudo usermod -aG docker "$USER"
    echo "✅ Docker installed."
else
    echo "✅ Docker is already installed."
fi

# ------------------------------------------------------------------------------
# 3. ENVIRONMENT FILE CHECK
# ------------------------------------------------------------------------------
echo "[3/4] Checking environment configuration..."
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "⚠️ Created .env from .env.example. Remember to edit .env with your real API keys:"
        echo "   nano .env"
    else
        touch .env
        echo "LLM_PROVIDER=groq" >> .env
        echo "GROQ_API_KEY=" >> .env
        echo "TAVILY_API_KEY=" >> .env
    fi
fi

# ------------------------------------------------------------------------------
# 4. BUILD & RUN WITH DOCKER COMPOSE
# ------------------------------------------------------------------------------
echo "[4/4] Building and launching the Trip Concierge container..."
sudo docker compose down || true
sudo docker compose up -d --build

# Retrieve public IP if running on EC2
PUBLIC_IP=$(curl -s -m 2 http://169.254.169.254/latest/meta-data/public-ipv4 || echo "YOUR_SERVER_IP")

echo "=========================================================="
echo "🎉 DEPLOYMENT COMPLETE!"
echo "=========================================================="
echo "Your app is running in the background."
echo ""
echo "🌐 Open your browser and visit:"
echo "   http://${PUBLIC_IP}:8501"
echo ""
echo "⚠️ IMPORTANT AWS SECURITY GROUP CHECK:"
echo "   Ensure your EC2 Security Group has an Inbound Rule allowing:"
echo "   - Port: 8501 (Custom TCP)"
echo "   - Source: 0.0.0.0/0 (Anywhere)"
echo "=========================================================="
