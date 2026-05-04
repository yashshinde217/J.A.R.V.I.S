# 🤖 J.A.R.V.I.S. — Product Requirements Document (PRD)
### *Just A Rather Very Intelligent System*
> **Version:** v3.0  
> **Type:** Autonomous AI Agent Platform  
> **Architecture:** Hybrid Cloud + Local Execution  
> **Philosophy:** Modular • Autonomous • Zero-Cost • Terminal-First

# ✅ Current Progress — Phase 3: The Library (Modular Skill Loader)

> **Status:** Complete  
> **Date:** 2025  
> **Phase Goal:** Give J.A.R.V.I.S. a plug-and-play skill ecosystem with hot-reload

## What Was Built

### 1. `base_skill.py` — Skill Abstract Base Class
- Defines the `JarvisSkill` ABC that every skill must inherit
- Required interface: `name` (str property), `description` (str property), `execute(**kwargs)` method
- `to_manifest()` helper returns a dict used by the loader and Brain prompt injection
- Skills raise exceptions freely — the registry catches and reports them safely

### 2. `skill_loader.py` — Dynamic Skill Loader + Hot-Reload Watchdog
- `SkillRegistry` — thread-safe central store of all loaded `JarvisSkill` instances
- `scan_skills()` — on startup, scans `/skills/*.py`, imports each via `importlib`, finds all `JarvisSkill` subclasses, and registers them
- **Hot-reload watchdog** — background daemon thread polls `/skills` every 3 seconds:
  - 🆕 New file → load and register automatically (no server restart)
  - 🔄 Changed file → unregister old instance, force re-import, register updated version
  - 🗑️ Deleted file → unregister cleanly
- `registry.execute(name, **kwargs)` — unified entrypoint to run any skill by name

### 3. `brain.py` — Skill-Aware System Prompt
- `set_skill_registry(registry)` — called at startup to wire the live registry into the Brain
- `_build_system_prompt()` — dynamically builds the system prompt, appending all loaded skill names and descriptions so the Brain always knows what tools are available
- Brain will now mention a skill name in its response when a user request maps to one

### 4. `server.py` — Phase 3 Routes
- FastAPI `lifespan` event: initialises `SkillRegistry` and wires it into `brain.py` on startup
- **`GET /skills`** — returns full manifest (name, description, class) of all loaded skills
- **`POST /skills/execute`** — runs a skill by name with optional `kwargs`
- **`POST /skills/reload`** — force-triggers a directory scan (hot-reload also runs automatically)

### 5. `skills/system_info.py` — Example Skill
- Demonstrates the complete skill contract
- Returns: disk usage (all drives, GB + %), RAM stats, CPU count, Python version
- Falls back gracefully if `psutil` is not installed (disk-only mode)
- Install full stats: `pip install psutil`

## Folder Structure (Phase 3)
```
J.A.R.V.I.S/
├── server.py           ← FastAPI agent (Phase 1+2+3)
├── brain.py            ← Cloud Brain router (Phase 1, updated Phase 3)
├── executor.py         ← Shell bridge (Phase 2)
├── file_manager.py     ← File system ops (Phase 2)
├── heartbeat.py        ← Connection verifier (Phase 1)
├── skill_loader.py     ← Dynamic loader + watchdog (Phase 3)
├── base_skill.py       ← Skill ABC (Phase 3)
├── .env
├── requirements.txt
└── skills/
    ├── system_info.py  ← Example skill (Phase 3)
    └── (drop new .py skills here)
```

## Tech Stack (Phase 3)
| Component | Technology |
|---|---|
| Skill Interface | Python ABC (`abc.abstractmethod`) |
| Dynamic Loading | `importlib.util.spec_from_file_location` |
| Hot-Reload | `threading.Thread` daemon + `os.stat` mtime polling |
| Brain Integration | Dynamic system prompt injection |

---

# ✅ Current Progress — Phase 2: The Executor (Terminal Sovereignty)

> **Status:** Complete  
> **Date:** 2025  
> **Phase Goal:** Give J.A.R.V.I.S. real hands — shell execution, file control, self-correction

## What Was Built

### 1. `executor.py` — Shell Bridge
- Executes commands via **PowerShell** (default) or **CMD** using Python `subprocess`
- Captures `stdout`, `stderr`, `returncode` and returns them as structured JSON
- **Sandbox enforcement**: reads `JARVIS_SANDBOX` from `.env`; blocks any `cwd` outside the sandbox path
- **60-second timeout** per command with clean error reporting
- **Self-Correction Loop**: on command failure, sends the error + original goal to `brain.py`, receives a fixed command from the Brain, and retries — up to `MAX_SELF_CORRECT_ATTEMPTS` (default: 3)
- All Brain-suggested fix commands are also passed through the destructive-pattern check

### 2. `file_manager.py` — File System Operations
- `list_directory(path)` — lists files and dirs with type, size, path
- `read_file(path)` — reads UTF-8 text files (truncates at 50,000 chars, flags truncation)
- `write_file(path, content, overwrite)` — writes files, auto-creates parent directories
- `append_file(path, content)` — appends to existing or new file
- `create_directory(path)` — `mkdir -p` equivalent
- `delete_path(path)` — removes files or full directory trees
- `move_path(src, dst)` — moves/renames files or directories
- `file_info(path)` — returns metadata (size, type, extension)
- All operations enforce sandbox boundary via `JARVIS_SANDBOX`

### 3. Approval Gate (`executor.py → approval_gate()`)
- Triggered automatically when any command matches a destructive pattern list
- Patterns include: `rm`, `del`, `rmdir`, `rd /s`, `format`, `reg delete`, `taskkill /f`, `shutdown`, fork bomb pattern, and more
- Blocks the server thread and prints a **terminal Y/N prompt** — execution is frozen until the operator responds
- Any Brain-suggested self-correction command is also gated if destructive
- `/files/delete` endpoint runs the gate independently before calling `delete_path()`

### 4. `server.py` — Updated to Phase 2
- `/execute` — now calls real `executor.py`; routes through approval gate and self-correction
- `/files/list`, `/files/read`, `/files/write`, `/files/append`, `/files/mkdir`, `/files/move`, `/files/info`, `/files/delete` — full file system API
- Phase bumped to `2 - Terminal Sovereignty` in `/` and `/health`

## New `.env` Variables (Phase 2)
```
JARVIS_SANDBOX=C:\Users\YourName\JarvisWorkspace   # optional but recommended
```

## Tech Stack (Phase 2)
| Component | Technology |
|---|---|
| Shell Bridge | Python `subprocess` + PowerShell |
| File Manager | Python `pathlib` + `shutil` |
| Self-Correction | `brain.py` failover router (Phase 1) |
| Safety Gate | Blocking terminal Y/N prompt |
| Sandbox | `JARVIS_SANDBOX` env var + path boundary check |

---

# ✅ Current Progress — Phase 1: The Nervous System

> **Status:** Complete

## What Was Built

### 1. `server.py` — Local Agent (FastAPI)
- Lightweight FastAPI server running on `http://127.0.0.1:8000`
- Bearer token auth on all protected routes via `AGENT_SECRET_TOKEN`
- All secrets loaded via `python-dotenv`

### 2. `brain.py` — API Failover Router
- Supports 4 free-tier LLM providers: **Groq**, **OpenRouter**, **DeepSeek**, **Cerebras**
- Auto-rotates on `429`, `401`, `402`, `403`, `404`, and connection errors
- Can be tested standalone: `python brain.py "your question"`

### 3. `heartbeat.py` — Secure Connection Verifier
- 4 automated checks: Agent connectivity, Auth guard, Danger firewall, Brain router

---

# 🌌 1. Project Overview & Vision

## 🔹 What is J.A.R.V.I.S.?

**J.A.R.V.I.S. (Just A Rather Very Intelligent System)** is a **cross-platform modular AI agent** built to function as an **Autonomous Executor** rather than a traditional chatbot.

Unlike ordinary assistants that only generate text, J.A.R.V.I.S. has:

- 🖥️ Direct terminal access
- 📂 File system control
- 🧠 Autonomous reasoning
- 🔌 Plug-and-play skill learning
- 🛠️ Developer & SysAdmin capabilities

---

# 🧠 Core Philosophy

## 💸 Zero-Cost
Every component must remain on a **permanent free tier**.

## 🖥️ Terminal-First
> If a human can do it in a terminal, J.A.R.V.I.S. should do it autonomously.

## 🧩 Modular Learning
Every feature is a separate module. New skills are plug-and-play `.py` files.

---

# 🏗️ 2. System Architecture — Distributed Brain

## ☁️ A. Cloud Brain (Reasoning Layer)
Smart Router cycling: Groq → OpenRouter → DeepSeek → Cerebras

## 💻 B. Local Agent (Execution Layer)
FastAPI + PowerShell subprocess. Hands of J.A.R.V.I.S.

## 🖼️ C. Desktop UI (Future)
Tauri (Rust + React). Cyberpunk/glassmorphic. Approval gateway.

---

# 🧰 3. The "Zero-Cost" Tech Stack

| Component | Technology | Purpose |
|---|---|---|
| 🎛️ Orchestrator | LangChain / CrewAI | Agent loops and tool-calling |
| 🧠 Brain Router | Groq + OpenRouter + DeepSeek + Cerebras | Free-tier failover |
| 🖥️ Desktop Shell | Tauri (Rust + React) | Ultra-light desktop app |
| 🔗 Local Bridge | Python + FastAPI | UI ↔ terminal bridge |
| 🗄️ Database | Supabase (Free Tier) | Long-term memory + skill manifests |
| 👁️ Vision/OCR | Tesseract / Baidu OCR | Images, PDFs, scanned files |

---

# ⚙️ 4. Core Functional Requirements

## 🔐 R1: Terminal & File Sovereignty ✅ Phase 2
Full system access, self-healing terminal, sandbox mode.

## 🧩 R2: Modular Skill System
Drop `.py` files into `/skills` — auto-registered, no core changes.

## 👨‍🏫 R3: Mentor Mode
ELI5 explanations, code review, vulnerability detection.

---

# 🛡️ 5. Security & Safety

- Human-in-the-Loop: Y/N approval gate for destructive commands
- Sandbox Mode: `JARVIS_SANDBOX` restricts file/shell access to one directory
- Bearer token auth on all API routes

---

# 🚀 6. Future Scope & Roadmap

## v1.1 — Vision Integration
Screen reading, diagram analysis, OCR on scanned documents.

## v1.2 — Voice Synthesis
Offline TTS via Piper / Bark.

## v2.0 — Self-Hosting Mode
One-click switch from Cloud Brain to fully local Ollama LLMs.

---

# 🔮 Future Working — Long-Term Goals

> These goals remain fixed until explicitly changed.

| Goal | Description |
|---|---|
| 🪟 Tauri Desktop UI | A Rust + React desktop shell with cyberpunk/glassmorphic aesthetics. Acts as chat interface, approval gateway, and skill manager. |
| 👨‍🏫 Mentor / Teacher Persona | ELI5 explanations, code review, vulnerability detection, and architectural guidance built into the core persona. |
| 🎬 Vision / Media Processing (Local-First) | Screen reading, image analysis, OCR on PDFs and scanned documents, video processing — all running locally without cloud dependency. |
| 🔧 Self-Healing Terminal | On command failure, J.A.R.V.I.S. reads the error, searches for a fix, installs missing dependencies, and retries — without user intervention. |

---

# 🏁 End of PRD — J.A.R.V.I.S. v3.0
