# J.A.R.V.I.S.
### *Just A Rather Very Intelligent System*

> v4.0 — Autonomous AI Agent Platform  
> Hybrid Cloud Brain + Local Execution Engine + Cyberpunk Desktop HUD

J.A.R.V.I.S. is a **modular, autonomous AI agent** that goes beyond chatbots — it has real terminal access, file system control, a plug-and-play skill system, and a glassmorphic desktop HUD. Built entirely on free-tier infrastructure.

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  Desktop HUD  (Tauri + React + Three.js)            │
│  Cyberpunk glassmorphic overlay — always on top     │
└────────────────────┬────────────────────────────────┘
                     │ HTTP (Bearer token)
┌────────────────────▼────────────────────────────────┐
│  Local Agent  (FastAPI — server.py)                 │
│  /chat  /execute  /files/*  /skills/*               │
└──────┬──────────────────────────┬───────────────────┘
       │                          │
┌──────▼──────┐          ┌────────▼────────┐
│ Cloud Brain │          │  Skill Registry │
│  brain.py   │          │  skill_loader.py│
│             │          │  /skills/*.py   │
│ Groq        │          └─────────────────┘
│ OpenRouter  │
│ DeepSeek    │
│ Cerebras    │
└─────────────┘
```

| Layer | Technology |
|---|---|
| Desktop Shell | Tauri 2 (Rust) + React 18 + Three.js |
| UI Styling | Tailwind CSS v4 + Framer Motion |
| Local Agent | Python 3 + FastAPI + Uvicorn |
| Cloud Brain | Groq / OpenRouter / DeepSeek / Cerebras (auto-failover) |
| Shell Bridge | Python `subprocess` + PowerShell |
| Skill System | Python ABC + `importlib` hot-reload |

---

## Features

- **Cloud Brain Router** — auto-rotates across 4 free-tier LLM providers on rate limits or auth failures
- **Terminal Execution** — runs PowerShell/CMD commands with a self-correction loop (Brain fixes failed commands and retries)
- **File System API** — full CRUD over files and directories via REST, sandboxed to `JARVIS_SANDBOX`
- **Approval Gate** — blocks destructive commands (`rm`, `del`, `format`, etc.) until operator types Y/N in terminal
- **Modular Skill System** — drop a `.py` file into `/skills`, it's auto-registered with hot-reload (no restart needed)
- **Skill-Aware Brain** — system prompt is dynamically rebuilt with all loaded skill names/descriptions
- **Cyberpunk HUD** — transparent, always-on-top, borderless desktop overlay with a kinetic 3D orb

---

## Project Structure

```
J.A.R.V.I.S/
├── server.py           ← FastAPI local agent (all routes)
├── brain.py            ← Cloud Brain failover router
├── executor.py         ← Shell bridge + self-correction + approval gate
├── file_manager.py     ← File system operations (sandboxed)
├── skill_loader.py     ← Dynamic skill loader + hot-reload watchdog
├── base_skill.py       ← Skill abstract base class
├── heartbeat.py        ← Connection + auth verifier
├── requirements.txt
├── .env                ← secrets (never commit)
├── skills/
│   └── system_info.py  ← example skill (disk, RAM, CPU)
└── src/                ← React HUD frontend
    ├── App.tsx
    ├── components/
    │   ├── KineticOrb.tsx
    │   ├── HoloLog.tsx
    │   └── InputBar.tsx
    └── hooks/
        └── useJarvisAPI.ts
```

---

## Prerequisites

- [Node.js](https://nodejs.org/) 18+
- [Rust](https://rustup.rs/) (stable)
- Python 3.10+
- [Tauri CLI prerequisites](https://tauri.app/start/prerequisites/) for your OS

---

## Setup

### 1. Clone & configure environment

```bash
git clone https://github.com/<your-username>/J.A.R.V.I.S.git
cd J.A.R.V.I.S
```

Copy the env template and fill in your API keys:

```bash
cp .env.example .env
```

```env
AGENT_SECRET_TOKEN=your-secret-token
AGENT_PORT=8000
AGENT_URL=http://127.0.0.1:8000
AGENT_ID=jarvis-local-001

GROQ_API_KEY=<your-groq-key>
OPENROUTER_API_KEY=<your-openrouter-key>
DEEPSEEK_API_KEY=<your-deepseek-key>
CEREBRAS_API_KEY=<your-cerebras-key>

JARVIS_SANDBOX=C:\dev\J.A.R.V.I.S
```

### 2. Python backend

```bash
pip install -r requirements.txt
python server.py
```

Agent runs at `http://127.0.0.1:8000`.

### 3. Desktop HUD (development)

```bash
npm install
npm run tauri dev
```

### 4. Build desktop app

```bash
npm run tauri build
```

---

## API Reference

All routes require `Authorization: Bearer <AGENT_SECRET_TOKEN>`.

| Method | Route | Description |
|---|---|---|
| GET | `/` | Agent info + phase |
| GET | `/health` | Health check |
| POST | `/chat` | Chat with the Brain |
| POST | `/execute` | Run a shell command |
| POST | `/files/list` | List directory |
| POST | `/files/read` | Read a file |
| POST | `/files/write` | Write a file |
| POST | `/files/append` | Append to a file |
| POST | `/files/mkdir` | Create directory |
| POST | `/files/move` | Move/rename |
| POST | `/files/info` | File metadata |
| POST | `/files/delete` | Delete (approval gated) |
| GET | `/skills` | List loaded skills |
| POST | `/skills/execute` | Run a skill by name |
| POST | `/skills/reload` | Force skill rescan |

---

## Adding a Skill

Create a file in `/skills/`:

```python
from base_skill import JarvisSkill

class MySkill(JarvisSkill):
    @property
    def name(self) -> str:
        return "my_skill"

    @property
    def description(self) -> str:
        return "Does something useful"

    def execute(self, **kwargs):
        return {"result": "done"}
```

Save the file — it's registered automatically within 3 seconds. No restart needed.

---

## Verify Everything Works

```bash
python heartbeat.py
```

Runs 4 checks: agent connectivity, auth guard, danger firewall, and Brain router.

---

## Roadmap

| Version | Feature |
|---|---|
| v1.1 | Vision — screen reading, OCR, diagram analysis |
| v1.2 | Voice synthesis — offline TTS via Piper / Bark |
| v2.0 | Self-hosting — one-click switch to local Ollama LLMs |

---

## Security Notes

- Never commit `.env` — it contains your API keys
- `JARVIS_SANDBOX` restricts all file and shell operations to a single directory
- Destructive commands are blocked behind a terminal Y/N approval gate
- All API routes are protected by Bearer token auth

---

## License

MIT
