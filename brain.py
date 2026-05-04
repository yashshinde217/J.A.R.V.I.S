"""
J.A.R.V.I.S. Cloud Brain - brain.py
Phase 1: API Failover Router
Rotates across multiple free-tier LLM providers on 429 Rate Limit errors.
"""

import os
import asyncio
import logging
import httpx
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("JARVIS.Brain")

# ─── Provider Registry ────────────────────────────────────────────────────────
# Add or remove providers freely. Order = priority.

PROVIDERS = [
    {
        "name": "Groq",
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "api_key": os.getenv("GROQ_API_KEY", ""),
        "model": "llama-3.3-70b-versatile",
        "headers_extra": {}
    },
    {
        "name": "OpenRouter",
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "api_key": os.getenv("OPENROUTER_API_KEY", ""),
        "model": "meta-llama/llama-3.3-70b-instruct:free",
        "headers_extra": {
            "HTTP-Referer": "https://jarvis-local.dev",
            "X-Title": "JARVIS"
        }
    },
    {
        "name": "DeepSeek",
        "url": "https://api.deepseek.com/v1/chat/completions",
        "api_key": os.getenv("DEEPSEEK_API_KEY", ""),
        "model": "deepseek-chat",
        "headers_extra": {}
    },
    {
        "name": "Cerebras",
        "url": "https://api.cerebras.ai/v1/chat/completions",
        "api_key": os.getenv("CEREBRAS_API_KEY", ""),
        "model": "llama3.3-70b",
        "headers_extra": {}
    },
]

BASE_SYSTEM_PROMPT = """You are J.A.R.V.I.S. (Just A Rather Very Intelligent System).
You are a terminal-first autonomous AI assistant. You are precise, efficient, and developer-centric.
When asked to perform tasks, think step-by-step and provide clear, actionable responses.
You can explain, mentor, review code, and orchestrate complex workflows."""

TIMEOUT = 20  # seconds per provider attempt

# Injected by skill_loader at runtime — do not edit manually
_skill_registry = None

def set_skill_registry(registry):
    """Called by server.py after init_skill_loader() to wire skills into the Brain."""
    global _skill_registry
    _skill_registry = registry
    logger.info(f"[Brain] 🧩 Skills wired into Brain: {registry.names()}")

def _build_system_prompt() -> str:
    """Builds the system prompt, appending live skill descriptions if available."""
    if _skill_registry is None:
        return BASE_SYSTEM_PROMPT
    manifests = _skill_registry.manifests()
    if not manifests:
        return BASE_SYSTEM_PROMPT
    skill_lines = "\n".join(
        f"  - {m['name']}: {m['description']}" for m in manifests
    )
    return (
        BASE_SYSTEM_PROMPT
        + f"\n\nAVAILABLE SKILLS (callable via the /skills/execute API):\n{skill_lines}"
        + "\n\nWhen a user request matches a skill, mention the skill name in your response "
        "so the operator knows which skill to invoke."
    )


# ─── Core Router ──────────────────────────────────────────────────────────────

async def ask_brain(message: str, history: list = []) -> str:
    """
    Sends a message to the first available provider.
    On 429 (rate limit) or key error, rotates to the next provider.
    Returns the final response text or an error string.
    """
    messages = _build_messages(message, history)

    for provider in PROVIDERS:
        if not provider["api_key"]:
            logger.info(f"[Router] Skipping {provider['name']} — no API key set")
            continue

        try:
            result = await _call_provider(provider, messages)
            logger.info(f"[Router] ✅ Responded via {provider['name']}")
            return result

        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if status == 429:
                logger.warning(f"[Router] ⚡ Rate limited by {provider['name']} — rotating...")
            elif status in (401, 403):
                logger.warning(f"[Router] 🔑 Auth failed for {provider['name']} — rotating...")
            elif status == 402:
                logger.warning(f"[Router] 💸 Insufficient balance for {provider['name']} — rotating...")
            elif status == 404:
                logger.warning(f"[Router] 🔍 Model not found for {provider['name']} — rotating...")
            else:
                logger.error(f"[Router] ❌ {provider['name']} HTTP {status}: {e.response.text[:200]}")
            continue  # always rotate on any HTTP error

        except (httpx.ConnectError, httpx.TimeoutException) as e:
            logger.warning(f"[Router] 🌐 {provider['name']} unreachable: {e} — rotating...")
            continue

        except Exception as e:
            logger.error(f"[Router] Unexpected error with {provider['name']}: {e}")
            continue

    return "⚠️ All providers exhausted or unavailable. Check your API keys in .env and try again."


async def _call_provider(provider: dict, messages: list) -> str:
    """Makes a single API call to a provider using the OpenAI-compatible format."""
    headers = {
        "Authorization": f"Bearer {provider['api_key']}",
        "Content-Type": "application/json",
        **provider.get("headers_extra", {})
    }
    payload = {
        "model": provider["model"],
        "messages": messages,
        "max_tokens": 1024,
        "temperature": 0.7
    }

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        response = await client.post(provider["url"], headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()


def _build_messages(message: str, history: list) -> list:
    """Constructs the messages array from history + new user message."""
    messages = [{"role": "system", "content": _build_system_prompt()}]
    for turn in history:
        if "user" in turn:
            messages.append({"role": "user", "content": turn["user"]})
        if "assistant" in turn:
            messages.append({"role": "assistant", "content": turn["assistant"]})
    messages.append({"role": "user", "content": message})
    return messages


# ─── Quick CLI test ───────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    query = " ".join(sys.argv[1:]) or "What is your primary function?"
    print(f"\n🧠 Querying Brain: {query}\n")
    result = asyncio.run(ask_brain(query))
    print(f"J.A.R.V.I.S.: {result}\n")
