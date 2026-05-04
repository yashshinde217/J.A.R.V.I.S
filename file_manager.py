"""
J.A.R.V.I.S. File Manager - file_manager.py
Phase 2: Terminal Sovereignty
Handles all file system operations: list, read, write, create, delete.
"""

import os
import shutil
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("JARVIS.FileManager")

# ─── Sandbox enforcement ──────────────────────────────────────────────────────

def _resolve(path: str) -> Path:
    """Resolves a path and enforces sandbox if JARVIS_SANDBOX is set."""
    resolved = Path(path).resolve()
    sandbox = os.getenv("JARVIS_SANDBOX", "")
    if sandbox:
        sandbox_path = Path(sandbox).resolve()
        if not str(resolved).startswith(str(sandbox_path)):
            raise PermissionError(f"Sandbox violation: '{resolved}' is outside sandbox '{sandbox_path}'")
    return resolved


# ─── Operations ───────────────────────────────────────────────────────────────

def list_directory(path: str = ".") -> dict:
    """Lists files and directories at the given path."""
    try:
        target = _resolve(path)
        if not target.exists():
            return {"success": False, "error": f"Path not found: {path}"}
        if not target.is_dir():
            return {"success": False, "error": f"Not a directory: {path}"}

        entries = []
        for entry in sorted(target.iterdir()):
            entries.append({
                "name": entry.name,
                "type": "dir" if entry.is_dir() else "file",
                "size_bytes": entry.stat().st_size if entry.is_file() else None,
                "path": str(entry)
            })
        logger.info(f"[FileManager] Listed {len(entries)} entries in {target}")
        return {"success": True, "path": str(target), "entries": entries, "count": len(entries)}
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def read_file(path: str, max_chars: int = 50000) -> dict:
    """Reads the content of a text file."""
    try:
        target = _resolve(path)
        if not target.exists():
            return {"success": False, "error": f"File not found: {path}"}
        if not target.is_file():
            return {"success": False, "error": f"Not a file: {path}"}

        content = target.read_text(encoding="utf-8", errors="replace")
        truncated = len(content) > max_chars
        logger.info(f"[FileManager] Read {len(content)} chars from {target}")
        return {
            "success": True,
            "path": str(target),
            "content": content[:max_chars],
            "truncated": truncated,
            "total_chars": len(content)
        }
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def write_file(path: str, content: str, overwrite: bool = True) -> dict:
    """Writes content to a file. Creates parent directories if needed."""
    try:
        target = _resolve(path)
        if target.exists() and not overwrite:
            return {"success": False, "error": f"File exists and overwrite=False: {path}"}

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        logger.info(f"[FileManager] Wrote {len(content)} chars to {target}")
        return {"success": True, "path": str(target), "bytes_written": len(content.encode("utf-8"))}
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def append_file(path: str, content: str) -> dict:
    """Appends content to an existing file (or creates it)."""
    try:
        target = _resolve(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"[FileManager] Appended {len(content)} chars to {target}")
        return {"success": True, "path": str(target)}
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def create_directory(path: str) -> dict:
    """Creates a directory (and any missing parents)."""
    try:
        target = _resolve(path)
        target.mkdir(parents=True, exist_ok=True)
        logger.info(f"[FileManager] Created directory: {target}")
        return {"success": True, "path": str(target)}
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def delete_path(path: str) -> dict:
    """Deletes a file or directory. Called only after approval_gate clears it."""
    try:
        target = _resolve(path)
        if not target.exists():
            return {"success": False, "error": f"Path not found: {path}"}
        if target.is_dir():
            shutil.rmtree(target)
            logger.warning(f"[FileManager] 🗑️ Deleted directory tree: {target}")
        else:
            target.unlink()
            logger.warning(f"[FileManager] 🗑️ Deleted file: {target}")
        return {"success": True, "deleted": str(target)}
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def move_path(src: str, dst: str) -> dict:
    """Moves or renames a file or directory."""
    try:
        source = _resolve(src)
        destination = _resolve(dst)
        if not source.exists():
            return {"success": False, "error": f"Source not found: {src}"}
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(destination))
        logger.info(f"[FileManager] Moved {source} → {destination}")
        return {"success": True, "from": str(source), "to": str(destination)}
    except PermissionError as e:
        return {"success": False, "error": str(e)}
    except Exception as e:
        return {"success": False, "error": str(e)}


def file_info(path: str) -> dict:
    """Returns metadata about a file or directory."""
    try:
        target = _resolve(path)
        if not target.exists():
            return {"success": False, "error": f"Path not found: {path}"}
        stat = target.stat()
        return {
            "success": True,
            "path": str(target),
            "type": "dir" if target.is_dir() else "file",
            "size_bytes": stat.st_size,
            "extension": target.suffix,
            "name": target.name,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
