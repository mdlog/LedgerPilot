# Deploy LedgerPilot to Alibaba Cloud ECS

This guide deploys the LedgerPilot backend to a **free-tier-eligible Alibaba
Cloud ECS** instance in **Singapore** (the same region as the DashScope
International endpoint the app calls), and captures the **proof-of-deployment
recording** required for the hackathon submission.

Proof of deployment for Track 4 =
1. a short screen **recording** of the backend running on Alibaba Cloud (ECS
   console showing the running instance + a live `curl /health` returning the
   mode), **and**
2. a **code-file permalink** to the file that pins the Qwen Cloud endpoint and
   models: `backend/app/core/config.py`.

---

## 0. Prerequisites

- An Alibaba Cloud account (International site, <https://www.alibabacloud.com>).
- Billing enabled, but choose **free-tier-eligible** resources (see cost note).
- An **SSH key pair** created in the same region you will deploy to.
- Your **DashScope International API key** (only needed for *live* mode; replay
  mode runs with no key).
- The repository available on Git (GitHub) so you can `git clone` on the server.

---

## 1. Provision a free-tier ECS instance (Singapore)

1. ECS console → **Instances** → **Create Instance** (Pay-as-you-go is fine for
   free-tier-eligible types; or use a free-trial entitlement).
2. **Region:** `Singapore` (`ap-southeast-1`). Keep it in Singapore to minimise
   latency to `dashscope-intl.aliyuncs.com`.
3. **Instance type:** the smallest free-tier-eligible burstable type available to
   your account (e.g. a `t5`/`t6` 1 vCPU / 1–2 GB shared-core instance). 1 GB RAM
   is enough for the FastAPI backend in replay mode; 2 GB is comfortable.
4. **Image:** `Ubuntu 22.04 LTS` (64-bit).
5. **Storage:** default 20–40 GB ESSD/cloud disk (free-tier band).
6. **Public IP:** assign a public IPv4 (or bind an EIP). Note the IP.
7. **Key pair:** select the SSH key pair from prerequisites.
8. Create the instance and wait until **Status = Running**.

### Open the firewall (Security Group)

ECS console → the instance's **Security Group** → **Add Inbound Rule**:

| Purpose | Protocol | Port range | Source |
|---|---|---|---|
| SSH | TCP | `22` | your IP/CIDR (not `0.0.0.0/0`) |
| App (direct, demo) | TCP | `8000` | `0.0.0.0/0` (or restrict during judging) |
| HTTP (if using Nginx) | TCP | `80` | `0.0.0.0/0` |

> For the recording you can expose `8000` directly. For a tidier URL, put Nginx
> on `80` in front (Section 4b).

---

## 2. Connect and install base packages

```bash
ssh -i /path/to/key.pem root@<ECS_PUBLIC_IP>

apt-get update && apt-get -y upgrade
apt-get install -y git curl
```

---

## 3. Get the code and configure

```bash
git clone <YOUR_REPO_URL> ledgerpilot
cd ledgerpilot

# Generate the demo invoices + seed data (idempotent).
python3 seed/generate_demo_data.py
```

Create the backend environment file:

```bash
cp backend/.env.example backend/.env
nano backend/.env
```

- **Replay mode (no key, simplest for the proof recording):** leave
  `LEDGERPILOT_MODE=replay` and `DASHSCOPE_API_KEY=` empty.
- **Live mode (calls Qwen on Qwen Cloud):** set
  `LEDGERPILOT_MODE=live` and `DASHSCOPE_API_KEY=sk-...`. Keep
  `DASHSCOPE_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1`.

> Keep `backend/.env` out of Git (it is already in `.gitignore`).

---

## 4. Run the backend

Pick **one** path: Docker (4a) or uvicorn + systemd (4b).

### 4a. Docker (recommended)

```bash
# Install Docker Engine + compose plugin
curl -fsSL https://get.docker.com | sh

# Build from the repo root (the Dockerfile context needs backend/ + seed/)
docker build -f infra/Dockerfile -t ledgerpilot-backend .

# Replay mode:
docker run -d --name ledgerpilot -p 8000:8000 --restart unless-stopped \
  ledgerpilot-backend

# Live mode instead:
docker run -d --name ledgerpilot -p 8000:8000 --restart unless-stopped \
  -e LEDGERPILOT_MODE=live -e DASHSCOPE_API_KEY=sk-... \
  ledgerpilot-backend

# Or via compose (reads env from your shell / a .env beside the compose file):
docker compose -f infra/docker-compose.yml up -d --build
```

Verify:

```bash
curl -s http://localhost:8000/health
# -> {"status":"ok","version":"1.0.0","mode":"replay"}  (or "live")
```

### 4b. uvicorn + systemd (no Docker)

```bash
apt-get install -y python3.12 python3.12-venv     # or the distro's 3.12
cd /root/ledgerpilot/backend
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Create the service unit:

```bash
cat >/etc/systemd/system/ledgerpilot.service <<'UNIT'
[Unit]
Description=LedgerPilot backend (FastAPI)
After=network.target

[Service]
Type=simple
WorkingDirectory=/root/ledgerpilot/backend
EnvironmentFile=/root/ledgerpilot/backend/.env
Environment=PYTHONPATH=/root/ledgerpilot/backend
ExecStart=/root/ledgerpilot/backend/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now ledgerpilot
systemctl status ledgerpilot --no-pager
curl -s http://localhost:8000/health
```

### 4b-bis. Optional: Nginx reverse proxy on port 80

```bash
apt-get install -y nginx
cat >/etc/nginx/sites-available/ledgerpilot <<'NGINX'
server {
    listen 80;
    server_name _;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
NGINX
ln -sf /etc/nginx/sites-available/ledgerpilot /etc/nginx/sites-enabled/ledgerpilot
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl restart nginx
curl -s http://localhost/health
```

---

## 5. Confirm it is reachable from the internet

From your **laptop** (not the server):

```bash
curl -s http://<ECS_PUBLIC_IP>:8000/health      # direct
curl -s http://<ECS_PUBLIC_IP>/health           # via Nginx (port 80)
```

You should see `{"status":"ok",...,"mode":"replay"}` (or `"live"`).

---

## 6. Proof-of-deployment RECORDING checklist

Record a short (30–90s) screen capture that shows, in this order:

- [ ] **Alibaba Cloud ECS console** with the instance **Status = Running**,
      showing the **Region = Singapore** and the **public IP** clearly visible.
- [ ] The **Security Group inbound rule** for port `8000` (or `80`) — proves it
      is genuinely reachable.
- [ ] A terminal SSH'd into the instance running
      `curl -s http://localhost:8000/health` and printing
      `{"status":"ok","version":"1.0.0","mode":"..."}`.
- [ ] A **second curl from outside** the server (your laptop) hitting
      `http://<ECS_PUBLIC_IP>:8000/health` and returning the same JSON —
      proving public reachability, not just localhost.
- [ ] (If live mode) Upload a real invoice and show the response, or hit
      `/api/stats` and show `"mode":"live"` plus a non-zero token count.
- [ ] A quick pan to the **code-file permalink** in the browser:
      `backend/app/core/config.py` showing the pinned
      `dashscope_base_url` and the four Qwen model IDs.

**Deliverables to attach to the Devpost submission:**

- The screen recording (upload to the gallery or link it).
- The **permalink** to the proof code file. Pin it to a commit SHA, e.g.:
  `https://github.com/<owner>/<repo>/blob/<commit-sha>/backend/app/core/config.py`
  (on GitHub, open the file and press `y` to get a commit-pinned permalink).

> Tip: capture the recording in **replay mode** so it works deterministically and
> never depends on a live API key during judging. Keep a second short clip in
> live mode to demonstrate the real Qwen calls.

---

## 7. Cost / keep-alive note

- Use **free-tier-eligible** instance type + disk in **Singapore**. The $40
  voucher is **inference-only** (DashScope tokens) — it does **not** pay for ECS,
  so keep ECS within the free tier.
- Set a **billing alert / budget**: Billing console → **Budgets** → create a
  small budget (e.g. $5) with an email/SMS threshold so you are warned before any
  charge accrues.
- **Keep the instance live through July 31** (judging window). Do **not** release
  the instance or its EIP until judging is complete. With `--restart unless-stopped`
  (Docker) or `systemctl enable` (systemd) the app survives reboots.
- When finished, **Stop** or **Release** the instance and release the EIP to
  avoid idle charges, and revoke/rotate the DashScope key if it was used.
