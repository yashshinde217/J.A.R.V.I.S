"""
J.A.R.V.I.S. Shell Bridge - executor.py
Phase 2: Terminal Sovereignty
Executes PowerShell/CMD commands, captures output, and triggers self-correction via brain.py.
"""

import os
import subprocess
import asyncio
import logging
from typing import Optional

logger = logging.getLogger("JARVIS.Executor")

# Commands that must never be auto-executed — require Y/N gate
DESTRUCTIVE_PATTERNS = [
    "rm ", "rm -", "del ", "del /", "rmdir", "rd /s",
    "format ", "mkfs", "dd if", "shutdown", ":(){",   # fork bomb
    "reg delete", "bcdedit", "diskpart", "cipher /w",
    "taskkill /f", "net user", "netsh", "attrib -s -h"
]

MAX_SELF_CORRECT_ATTEMPTS = 3  # max Brain retries per failed command


def is_destructive(command: str) -> bool:
    return any(p in command.lower() for p in DESTRUCTIVE_PATTERNS)


def approval_gate(command: str) -> bool:
    """
    Blocks execution until the operator types Y or N in the terminal.
    Returns True if approved, False if denied.
    """
    print("\n" + "⚠️ " * 20)
    print(f"  🚨 DESTRUCTIVE COMMAND DETECTED")
    print(f"  Command: {command}")
    print("⚠️ " * 20)
    while True:
        choice = input("  Approve execution? (Y/N): ").strip().upper()
        if choice == "Y":
            logger.info(f"[Gate] ✅ Operator APPROVED: {command}")
            return True
        elif choice == "N":
            logger.warning(f"[Gate] ❌ Operator DENIED: {command}")
            return False
        print("  Please enter Y or N.")


def run_command(command: str, cwd: Optional[str] = None, use_powershell: bool = True) -> dict:
    """
    Executes a command via PowerShell (default) or CMD.
    Returns dict with stdout, stderr, returncode, and success flag.
    """
    sandbox = os.getenv("JARVIS_SANDBOX", "")
    working_dir = cwd or sandbox or os.getcwd()

    # Ensure sandbox boundary
    if sandbox:
        abs_wd = os.path.abspath(working_dir)
        abs_sb = os.path.abspath(sandbox)
        if not abs_wd.startswith(abs_sb):
            return {
                "success": False,
                "stdout": "",
                "stderr": f"Sandbox violation: '{working_dir}' is outside '{sandbox}'",
                "returncode": -1,
                "command": command
            }

    if use_powershell:
        shell_cmd = ["powershell", "-NoProfile", "-NonInteractive", "-Command", command]
    else:
        shell_cmd = ["cmd", "/c", command]

    logger.info(f"[Executor] Running: {command}")
    try:
        result = subprocess.run(
            shell_cmd,
            capture_output=True,
            text=True,
            cwd=working_dir,
            timeout=60
        )
        # rc=0 but stderr may still contain PowerShell non-terminating errors
        POWERSHELL_ERROR_SIGNALS = [
            "Exception", "Error :", ": Cannot ", "not found",
            "FullyQualifiedErrorId", "CategoryInfo", "ItemNotFoundException"
        ]
        stderr_has_error = any(sig in result.stderr for sig in POWERSHELL_ERROR_SIGNALS)
        success = result.returncode == 0 and not stderr_has_error
        if success:
            logger.info(f"[Executor] ✅ Success (rc={result.returncode})")
        else:
            logger.warning(f"[Executor] ⚠️ Failed (rc={result.returncode}, stderr_error={stderr_has_error}): {result.stderr[:200]}")
        return {
            "success": success,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
            "returncode": result.returncode,
            "command": command
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "stdout": "", "stderr": "Command timed out after 60s", "returncode": -1, "command": command}
    except FileNotFoundError as e:
        return {"success": False, "stdout": "", "stderr": str(e), "returncode": -1, "command": command}


async def execute_with_self_correction(
    command: str,
    cwd: Optional[str] = None,
    use_powershell: bool = True,
    context: Optional[str] = ""
) -> dict:
    """
    Runs a command. If it fails, sends the error to the Brain for a fix.
    Retries up to MAX_SELF_CORRECT_ATTEMPTS times.
    Returns the final result dict with a 'corrections' log.
    """
    from brain import ask_brain

    corrections = []
    current_command = command

    for attempt in range(1, MAX_SELF_CORRECT_ATTEMPTS + 1):
        result = run_command(current_command, cwd=cwd, use_powershell=use_powershell)
        result["attempt"] = attempt
        result["corrections"] = corrections

        if result["success"]:
            return result

        # Command failed — ask the Brain to fix it
        logger.warning(f"[Self-Correct] Attempt {attempt} failed. Consulting Brain...")
        error_prompt = (
            "You are fixing a failed Windows 11 PowerShell command. Follow these rules STRICTLY:\n\n"
            "RULES:\n"
            "- Output ONLY a single PowerShell command. Nothing else. No explanation. No markdown. No backticks.\n"
            "- NEVER use && to chain commands. PowerShell uses semicolons: command1; command2\n"
            "- NEVER reference files that do not exist yet — create them inline using Set-Content or Out-File\n"
            "- Use PowerShell-native syntax only (New-Item, Set-Content, Remove-Item, not mkdir/touch/cat)\n"
            f"- The working directory is already set to: {cwd or os.getcwd()}\n\n"
            "CONTEXT:\n"
            f"Original goal: {context or command}\n"
            f"Failed command: {current_command}\n"
            f"Exit code: {result['returncode']}\n"
            f"stderr: {result['stderr']}\n"
            f"stdout: {result['stdout']}\n"
            f"Previous attempts: {len(corrections)}\n\n"
            "OUTPUT (single PowerShell command only):"
        )

        fixed_command = await ask_brain(error_prompt)
        # Strip markdown fences the Brain sometimes adds
        for unwanted in ["```powershell", "```ps1", "```", "`"]:
            fixed_command = fixed_command.replace(unwanted, "")
        fixed_command = fixed_command.strip()

        logger.info(f"[Self-Correct] Brain suggests: {fixed_command}")
        corrections.append({
            "attempt": attempt,
            "failed_command": current_command,
            "error": result["stderr"],
            "brain_fix": fixed_command
        })

        # Safety check on the brain-suggested command too — re-gate if destructive
        if is_destructive(fixed_command):
            logger.warning(f"[Self-Correct] Brain fix is destructive — re-running approval gate...")
            if not approval_gate(f"[BRAIN-SUGGESTED FIX] {fixed_command}"):
                result["stderr"] = "Self-correction command denied by operator at gate."
                result["corrections"] = corrections
                return result

        current_command = fixed_command

    result["corrections"] = corrections
    result["stderr"] = f"Self-correction exhausted after {MAX_SELF_CORRECT_ATTEMPTS} attempts. Last error: {result['stderr']}"
    return result
