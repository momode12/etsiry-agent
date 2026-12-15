import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from src.agent.agent import Agent


def show(r):
    tools = ", ".join(c["tool"] for c in r["calls"]) or "aucun"
    print(f"\n{r['answer']}")
    print(f"\n[route: {r['route']} | outils: {tools} | injections retirées: {r['injections_removed']} "
          f"| {r['duration_ms']} ms]")


async def main():
    async with Agent() as agent:
        if len(sys.argv) > 1:
            show(await agent.ask(" ".join(sys.argv[1:])))
            return
        print("Assistant Vahatra (Ctrl+C pour quitter)")
        while True:
            q = (await asyncio.to_thread(input, "\n> ")).strip()
            if q:
                show(await agent.ask(q))

try:
    asyncio.run(main())
except (KeyboardInterrupt, EOFError):
    pass
