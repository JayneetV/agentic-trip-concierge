# 🚀 AWS Free Tier Deployment Guide: AI Agentic Trip Concierge

> **Zero-Cost Deployment Guide**: Run this application 100% free under the **AWS Free Tier (12 Months Free)**.

---

## ⚠️ Important Free Tier Rules & Cost Warnings

| AWS Service | Free Tier Status | Cost Warning |
| :--- | :--- | :--- |
| **Amazon EC2 (`t2.micro` or `t3.micro`)** | **100% Free** (750 hours/month for 12 months) | ✅ **Use this option** (1 instance running 24/7 is completely free). |
| **EBS Storage (Disk)** | **100% Free** (Up to 30 GB gp3/gp2 for 12 months) | ✅ Use **20 GB gp3** storage when creating your instance. |
| **AWS App Runner** | ❌ **NOT in Free Tier** | ⚠️ Charges ~$5 - $20+/month continuously even when idle. Avoid for Free Tier! |
| **Application Load Balancer (ALB)** | ❌ **NOT in Free Tier** | ⚠️ Charges ~$18 - $25/month. Do NOT create an ALB. |

---

## 📋 Prerequisites

1. An **AWS Free Tier Account**.
2. An SSH Key Pair (`.pem` file) created in your AWS Region.
3. Your API Keys:
   - **Groq API Key** (Free tier at [console.groq.com](https://console.groq.com)) or **Gemini API Key** (Free tier at [aistudio.google.com](https://aistudio.google.com)).
   - **Tavily API Key** (Free tier at [tavily.com](https://tavily.com)).

---

## 🛠️ Step-by-Step Free Tier EC2 Setup

### Step 1: Launch your Free Tier EC2 Instance

1. Open the [AWS Management Console](https://console.aws.amazon.com/) and search for **EC2**.
2. Click **Launch Instance**:
   - **Name**: `Trip-Concierge-FreeTier`
   - **OS (AMI)**: **Ubuntu Server 24.04 LTS** (or 22.04 LTS) — ensure it says *"Free tier eligible"*.
   - **Architecture**: `64-bit (x86)`
   - **Instance Type**:
     - Select **`t2.micro`** (or **`t3.micro`** if `t2.micro` is unavailable in your region). Both offer 750 free hours/month.
   - **Key Pair**: Select your existing key pair or click *Create new key pair* (RSA, `.pem`) and save it to your computer.
3. **Network Settings (Firewall / Security Group)**:
   - Click **Edit**:
   - Check **Allow SSH traffic from Anywhere** (`0.0.0.0/0` or `My IP`).
   - Click **Add security group rule**:
     - **Type**: `Custom TCP`
     - **Port range**: `8501`
     - **Source type**: `Anywhere` (`0.0.0.0/0`)
     - **Description**: `Streamlit Web App`
4. **Configure Storage**:
   - Set to **`20 GiB`** gp3 (Free tier covers up to 30 GB).
5. Click **Launch Instance**.

---

### Step 2: Connect to your EC2 Instance via SSH

Open your local terminal (PowerShell, Command Prompt, or Mac/Linux Terminal) where your `.pem` key is stored:

```bash
# On Linux/macOS, restrict key permissions first:
chmod 400 my-key.pem

# SSH into your EC2 server (replace with your server's Public IPv4):
ssh -i "my-key.pem" ubuntu@<YOUR_EC2_PUBLIC_IP>
```

---

### Step 3: Run the 1-Command Automated Setup

Once connected to your EC2 terminal, run:

```bash
# 1. Clone your project repository (or transfer your files)
git clone <YOUR_GITHUB_REPO_URL>
cd "4 - Agentic-trip-concierge"

# 2. Make the deployment script executable and run it
chmod +x deploy_aws_freetier.sh
./deploy_aws_freetier.sh
```

#### What this script does automatically:
1. **Configures 2GB Swap Memory**: `t2.micro` only has 1 GB RAM. Without swap, Python AI packages or Docker builds will freeze the instance. The script creates a 2GB swap space (1GB RAM + 2GB Swap = 3GB virtual memory), ensuring rock-solid stability for free.
2. **Installs Docker & Docker Compose**.
3. **Builds the lightweight container** and starts it in the background (`docker compose up -d`).

---

### Step 4: Configure Your API Keys

You can configure your API keys in either of two ways:

#### Option A: Direct `.env` file on server (Recommended for persistence)
```bash
nano .env
```
Fill in:
```env
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_your_groq_api_key_here
TAVILY_API_KEY=tvly-your_tavily_key_here
```
Press `Ctrl + O` then `Enter` to save, and `Ctrl + X` to exit. Then restart the container:
```bash
sudo docker compose restart
```

#### Option B: Directly from the Streamlit UI
Simply open the web app, expand the **🔑 API Keys** section in the left sidebar, and enter your keys. They are dynamically loaded at runtime!

---

### Step 5: Access Your Live Web App

Open your browser and navigate to:
```
http://<YOUR_EC2_PUBLIC_IP>:8501
```

🎉 **Your AI Agentic Trip Concierge is live 24/7 on AWS at $0 cost!**

---

## 🔧 Useful Server Management Commands

| Action | Command |
| :--- | :--- |
| **Check App Status** | `sudo docker compose ps` |
| **View Real-Time Logs** | `sudo docker compose logs -f` |
| **Restart App** | `sudo docker compose restart` |
| **Update Code & Rebuild** | `git pull && sudo docker compose up -d --build` |
| **Check Memory & Swap** | `free -h` |

---

## 💡 Troubleshooting

- **Page doesn't load?**
  Go to EC2 Console -> Instances -> Select your instance -> Security tab -> Check Security Group Inbound Rules. Confirm port `8501` is open to `0.0.0.0/0`.
- **Instance freezing during build?**
  Run `free -h` to verify Swap is active. The `deploy_aws_freetier.sh` script handles this automatically.
- **Want to shut down to save time?**
  In EC2 Console, select the instance and click **Instance state -> Stop instance**. You can restart it anytime.
