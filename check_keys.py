import asyncio
import httpx
from dotenv import load_dotenv
import os

load_dotenv()

async def check(name, coro):
    try:
        status = await coro
        print(f"  {'[OK]' if status else '[FAIL]'} {name}: {'OK' if status else 'INVALID / NO ACCESS'}")
    except Exception as e:
        print(f"  [ERR] {name}: ERROR - {e}")

async def check_groq(client):
    r = await client.get("https://api.groq.com/openai/v1/models",
                         headers={"Authorization": f"Bearer {os.getenv('GROQ_API_KEY')}"})
    return r.status_code == 200

async def check_openrouter(client):
    r = await client.get("https://openrouter.ai/api/v1/models",
                         headers={"Authorization": f"Bearer {os.getenv('OPENROUTER_API_KEY')}"})
    return r.status_code == 200

async def check_deepseek(client):
    r = await client.get("https://api.deepseek.com/models",
                         headers={"Authorization": f"Bearer {os.getenv('DEEPSEEK_API_KEY')}"})
    return r.status_code == 200

async def check_cerebras(client):
    r = await client.get("https://api.cerebras.ai/v1/models",
                         headers={"Authorization": f"Bearer {os.getenv('CEREBRAS_API_KEY')}"})
    return r.status_code == 200

async def main():
    print("\nChecking API keys...\n")
    async with httpx.AsyncClient(timeout=10) as client:
        await asyncio.gather(
            check("GROQ",        check_groq(client)),
            check("OPENROUTER",  check_openrouter(client)),
            check("DEEPSEEK",    check_deepseek(client)),
            check("CEREBRAS",    check_cerebras(client)),
        )
    print()

asyncio.run(main())
