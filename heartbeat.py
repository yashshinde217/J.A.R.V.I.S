"""
J.A.R.V.I.S. Heartbeat - heartbeat.py
Phase 1: Verifies the full Brain <-> Local Agent connection.
Run this to confirm the Nervous System is operational.
"""

import os
import sys
import asyncio
import httpx
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

AGENT_URL = os.getenv("AGENT_URL", "http://127.0.0.1:8000")
AGENT_TOKEN = os.getenv("AGENT_SECRET_TOKEN", "jarvis-dev-token")
TIMEOUT = 8


def print_status(label: str, ok: bool, detail: str = ""):
    icon = "✅" if ok else "❌"
    detail_str = f" — {detail}" if detail else ""
    print(f"  {icon} {label}{detail_str}")


async def check_agent_health() -> bool:
    """Pings the local agent /health endpoint."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            r = await client.get(f"{AGENT_URL}/health")
            r.raise_for_status()
            data = r.json()
            print_status("Local Agent", True, f"ID={data.get('agent_id')} | {data.get('timestamp')}")
            return True
    except Exception as e:
        print_status("Local Agent", False, str(e))
        return False


async def check_brain_router() -> bool:
    """Sends a test message through the agent's /chat endpoint to verify brain routing."""
    try:
        headers = {"Authorization": f"Bearer {AGENT_TOKEN}"}
        payload = {"message": "Respond with exactly: JARVIS_ONLINE", "history": []}

        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(f"{AGENT_URL}/chat", json=payload, headers=headers)
            r.raise_for_status()
            data = r.json()
            reply = data.get("reply", "")
            ok = bool(reply)
            print_status("Cloud Brain Router", ok, f"Reply preview: {reply[:80]}")
            return ok
    except Exception as e:
        print_status("Cloud Brain Router", False, str(e))
        return False


async def check_auth() -> bool:
    """Verifies the agent rejects invalid tokens."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            r = await client.get(f"{AGENT_URL}/skills", headers={"Authorization": "Bearer wrong-token"})
            blocked = r.status_code == 401
            print_status("Auth Guard", blocked, "Correctly rejected bad token" if blocked else f"SECURITY ISSUE: returned {r.status_code}")
            return blocked
    except Exception as e:
        print_status("Auth Guard", False, str(e))
        return False


async def check_dangerous_command_block() -> bool:
    """Verifies that dangerous commands are blocked without approval."""
    try:
        headers = {"Authorization": f"Bearer {AGENT_TOKEN}"}
        payload = {"command": "rm -rf /", "require_approval": False}
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            r = await client.post(f"{AGENT_URL}/execute", json=payload, headers=headers)
            blocked = r.status_code == 403
            print_status("Danger Firewall", blocked, "rm -rf correctly blocked" if blocked else f"SECURITY ISSUE: returned {r.status_code}")
            return blocked
    except Exception as e:
        print_status("Danger Firewall", False, str(e))
        return False


async def run_heartbeat():
    print("\n" + "═" * 55)
    print("  ⚡ J.A.R.V.I.S. HEARTBEAT CHECK")
    print(f"  {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print("═" * 55)

    results = []

    print("\n[1] Local Agent Connectivity")
    agent_ok = await check_agent_health()
    results.append(agent_ok)

    if not agent_ok:
        print("\n  ⚠️  Agent offline — skipping remaining checks.")
        print("  → Run: python server.py\n")
        sys.exit(1)

    print("\n[2] Auth Guard")
    results.append(await check_auth())

    print("\n[3] Danger Firewall")
    results.append(await check_dangerous_command_block())

    print("\n[4] Cloud Brain Router")
    brain_ok = await check_brain_router()
    results.append(brain_ok)

    # ─── Summary ──────────────────────────────────────────────────────────────
    passed = sum(results)
    total = len(results)
    all_ok = passed == total

    print("\n" + "═" * 55)
    if all_ok:
        print(f"  🟢 ALL SYSTEMS OPERATIONAL ({passed}/{total} checks passed)")
        print("  J.A.R.V.I.S. Nervous System is ONLINE.")
    else:
        print(f"  🔴 {total - passed} CHECK(S) FAILED ({passed}/{total} passed)")
        print("  Review the errors above and check your .env keys.")
    print("═" * 55 + "\n")

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    asyncio.run(run_heartbeat())
