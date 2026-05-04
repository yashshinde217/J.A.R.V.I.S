"""
J.A.R.V.I.S. Local Agent - server.py
Phase 2: Terminal Sovereignty
Full execution engine: Shell Bridge + File Manager + Approval Gate + Self-Correction.
"""

import os
import uuid
import logging
from datetime import datetime
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("JARVIS.Agent")

app = FastAPI(title="J.A.R.V.I.S. Local Agent", version="2.0.0")
AGENT_TOKEN = os.getenv("AGENT_SECRET_TOKEN", "jarvis-dev-token")


# ─── Models ───────────────────────────────────────────────────────────────────

class CommandPayload(BaseModel):
    command: str
    cwd: Optional[str] = None
    use_powershell: Optional[bool] = True
    require_approval: Optional[bool] = False
    context: Optional[str] = ""          # natural language goal for self-correction
    self_correct: Optional[bool] = True  # enable Brain-assisted retry on failure

class FileReadPayload(BaseModel):
    path: str

class FileWritePayload(BaseModel):
    path: str
    content: str
    overwrite: Optional[bool] = True

class FileAppendPayload(BaseModel):
    path: str
    content: str

class DirPayload(BaseModel):
    path: str

class MovePayload(BaseModel):
    src: str
    dst: str

class DeletePayload(BaseModel):
    path: str

class ChatPayload(BaseModel):
    message: str
    history: Optional[list] = []


# ─── Auth ─────────────────────────────────────────────────────────────────────

def verify_token(authorization: Optional[str] = None):
    if not authorization or authorization != f"Bearer {AGENT_TOKEN}":
        raise HTTPException(status_code=401, detail="Unauthorized")


# ─── Root / Health ────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "agent": "J.A.R.V.I.S. Local Agent",
        "status": "online",
        "phase": "2 - Terminal Sovereignty",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/health")
def health():
    return {
        "status": "alive",
        "agent_id": os.getenv("AGENT_ID", "jarvis-local-001"),
        "phase": "2",
        "sandbox": os.getenv("JARVIS_SANDBOX", "none"),
        "timestamp": datetime.utcnow().isoformat()
    }


# ─── Terminal Execution ───────────────────────────────────────────────────────

@app.post("/execute")
async def execute(payload: CommandPayload, authorization: Optional[str] = Header(None)):
    """
    Executes a shell command.
    - Destructive commands require require_approval=true (checked against approval_gate)
    - On failure, self-corrects via Brain if self_correct=true
    """
    verify_token(authorization)

    from executor import is_destructive, approval_gate, run_command, execute_with_self_correction

    if is_destructive(payload.command):
        if not payload.require_approval:
            return JSONResponse(status_code=403, content={
                "status": "blocked",
                "reason": "Destructive command requires require_approval=true",
                "command": payload.command
            })
        # Run approval gate (blocks until operator types Y/N in terminal)
        approved = approval_gate(payload.command)
        if not approved:
            return JSONResponse(status_code=403, content={
                "status": "denied",
                "reason": "Operator denied execution at approval gate",
                "command": payload.command
            })

    job_id = str(uuid.uuid4())[:8]
    logger.info(f"[{job_id}] Executing: {payload.command}")

    if payload.self_correct:
        result = await execute_with_self_correction(
            command=payload.command,
            cwd=payload.cwd,
            use_powershell=payload.use_powershell,
            context=payload.context or payload.command
        )
    else:
        result = run_command(payload.command, cwd=payload.cwd, use_powershell=payload.use_powershell)

    result["job_id"] = job_id
    return result


# ─── File System Routes ───────────────────────────────────────────────────────

@app.post("/files/list")
def files_list(payload: DirPayload, authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    from file_manager import list_directory
    return list_directory(payload.path)

@app.post("/files/read")
def files_read(payload: FileReadPayload, authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    from file_manager import read_file
    return read_file(payload.path)

@app.post("/files/write")
def files_write(payload: FileWritePayload, authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    from file_manager import write_file
    return write_file(payload.path, payload.content, payload.overwrite)

@app.post("/files/append")
def files_append(payload: FileAppendPayload, authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    from file_manager import append_file
    return append_file(payload.path, payload.content)

@app.post("/files/mkdir")
def files_mkdir(payload: DirPayload, authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    from file_manager import create_directory
    return create_directory(payload.path)

@app.post("/files/move")
def files_move(payload: MovePayload, authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    from file_manager import move_path
    return move_path(payload.src, payload.dst)

@app.post("/files/info")
def files_info(payload: FileReadPayload, authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    from file_manager import file_info
    return file_info(payload.path)

@app.post("/files/delete")
def files_delete(payload: DeletePayload, authorization: Optional[str] = Header(None)):
    """Delete requires require_approval=true handled at the executor level via approval_gate."""
    verify_token(authorization)
    from executor import approval_gate
    from file_manager import delete_path

    approved = approval_gate(f"DELETE: {payload.path}")
    if not approved:
        return JSONResponse(status_code=403, content={
            "status": "denied",
            "reason": "Operator denied deletion at approval gate"
        })
    return delete_path(payload.path)


# ─── Chat (Brain passthrough) ─────────────────────────────────────────────────

@app.post("/chat")
async def chat(payload: ChatPayload, authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    from brain import ask_brain
    response = await ask_brain(payload.message, payload.history)
    return {"reply": response}


# ─── Skills ───────────────────────────────────────────────────────────────────

@app.get("/skills")
def list_skills(authorization: Optional[str] = Header(None)):
    verify_token(authorization)
    skills_dir = os.path.join(os.path.dirname(__file__), "skills")
    if not os.path.exists(skills_dir):
        return {"skills": [], "note": "No skills directory found"}
    skills = [f for f in os.listdir(skills_dir) if f.endswith(".py")]
    return {"skills": skills, "count": len(skills)}


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("AGENT_PORT", 8000))
    logger.info(f"🚀 J.A.R.V.I.S. Phase 2 — Terminal Sovereignty — port {port}")
    uvicorn.run("server:app", host="127.0.0.1", port=port, reload=True)
