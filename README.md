# Phorvex Social — Setup & Deployment Guide

## Project Structure
```
phorvex-social/
├── backend/
│   ├── app.py              # Flask factory + extensions
│   ├── events.py           # Socket.IO events (chat, DM, WebRTC signaling, presence)
│   ├── requirements.txt
│   ├── models/
│   │   ├── user.py
│   │   ├── friendship.py
│   │   ├── channel.py
│   │   └── dm.py
│   └── routes/
│       ├── auth.py         # register, login, /me, update-profile
│       ├── users.py        # search, get by id/username
│       ├── friends.py      # list, requests, send, respond, remove, status
│       ├── channels.py     # list, create, delete, messages
│       ├── dms.py          # conversations list, history
│       └── calls.py        # call metadata/token
├── frontend/
│   └── index.html          # Full SPA — auth, channels, friends, DMs, calls
├── deploy/
│   └── fly.toml
└── Dockerfile
```

---

## Features
- ✅ User registration & login (JWT)
- ✅ Profile with avatar, bio, edit in-place
- ✅ Friends system — send/accept/decline requests, search users, remove friends
- ✅ Friend-only DMs with real-time Socket.IO delivery
- ✅ Public channels — text, voice, video
- ✅ Real-time channel chat
- ✅ Presence system (online/offline indicators)
- ✅ WebRTC audio & video calls between friends (peer-to-peer, free forever)
- ✅ Voice/video channel rooms with multi-participant signaling

---

## Deploy to Fly.io (Free)

### 1. Install Fly CLI
```bash
curl -L https://fly.io/install.sh | sh
```

### 2. Sign up & log in (free)
```bash
fly auth signup
# or
fly auth login
```

### 3. Create the app
```bash
cd phorvex-social
fly apps create phorvex-social
```

### 4. Provision free Postgres database
```bash
fly postgres create --name phorvex-db --region mia --vm-size shared-cpu-1x --volume-size 1
fly postgres attach phorvex-db --app phorvex-social
# This auto-sets DATABASE_URL env var
```

### 5. Set secrets
```bash
fly secrets set \
  SECRET_KEY="$(openssl rand -hex 32)" \
  JWT_SECRET_KEY="$(openssl rand -hex 32)"
```

### 6. Deploy
```bash
fly deploy
```

### 7. Point your hackathon domain
In your domain registrar DNS settings, add:
```
Type: CNAME
Name: @  (or www)
Value: phorvex-social.fly.dev
```
Then enable custom domain in Fly:
```bash
fly certs create yourdomain.xyz
```
Fly auto-provisions Let's Encrypt SSL — free HTTPS done.

---

## Local Development

```bash
cd backend
pip install -r requirements.txt
export SECRET_KEY=dev-secret
export JWT_SECRET_KEY=dev-jwt-secret
python app.py
```
Then open `frontend/index.html` in a browser — it will connect to `localhost:5000`.

For the frontend to find the right API when developing, the `API` constant in index.html is set to `window.location.origin` which works when Flask serves the HTML. For separate dev, change it to `http://localhost:5000`.

---

## WebRTC Notes
- Calls are peer-to-peer (WebRTC) — no media relay cost ever for most networks
- For users behind strict NAT (some corporate networks), you may optionally add a free TURN server via Metered.ca (free tier: 500MB/month)
- The STUN server used is Google's public stun.l.google.com:19302 — free and reliable

---

## Cost Breakdown
| Service | Cost |
|---|---|
| Fly.io app (shared-cpu-1x, 256MB) | Free |
| Fly.io Postgres (1GB) | Free |
| Let's Encrypt SSL | Free |
| WebRTC (P2P media) | Free |
| STUN server (Google) | Free |
| **Total** | **$0/month** |
