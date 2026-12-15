"""Interface web : python scripts/serve.py  ->  http://127.0.0.1:8000"""
import asyncio
import json
import sys
import threading
from concurrent.futures import Future
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from src.agent.agent import Agent

UI_DIR = ROOT / "ui"
HOST, PORT = "127.0.0.1", 8000
MAX_BODY, MAX_QUESTION, ASK_TIMEOUT = 4096, 1000, 90

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/script.js": ("script.js", "application/javascript; charset=utf-8"),
}
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}

state = {"loop": None, "queue": None, "error": None}
ready = threading.Event()


async def worker():
    """Possède l'agent du début à la fin et traite les demandes une par une."""
    state["queue"] = asyncio.Queue()
    try:
        async with Agent() as agent:
            ready.set()
            while True:
                kind, payload, fut = await state["queue"].get()
                if kind == "stop":
                    fut.set_result(None)
                    break
                try:
                    if kind == "reset":
                        agent.history = []
                        fut.set_result({"ok": True})
                    else:
                        fut.set_result(await asyncio.wait_for(agent.ask(payload), ASK_TIMEOUT))
                except Exception as e:
                    fut.set_exception(e)
    except Exception as e:
        state["error"] = e
    finally:
        ready.set()


def submit(kind, payload=None, timeout=ASK_TIMEOUT + 10):
    if state["error"]:
        raise RuntimeError("agent indisponible")
    fut = Future()
    state["loop"].call_soon_threadsafe(state["queue"].put_nowait, (kind, payload, fut))
    return fut.result(timeout=timeout)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'")
        self.end_headers()
        self.wfile.write(body)

    def _host_ok(self):
        return self.headers.get("Host", "") in ALLOWED_HOSTS

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, {"error": "hôte refusé"})
        item = STATIC.get(self.path.split("?")[0])
        path = UI_DIR / item[0] if item else None
        if not item or not path.exists():
            return self._send(404, {"error": "introuvable"})
        self._send(200, path.read_bytes(), item[1])

    def do_POST(self):
        if not self._host_ok():
            return self._send(403, {"error": "hôte refusé"})
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self._send(415, {"error": "JSON attendu"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._send(413, {"error": "requête trop grande"})
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._send(400, {"error": "JSON invalide"})

        try:
            if self.path == "/api/reset":
                submit("reset")
                return self._send(200, {"ok": True})
            if self.path == "/api/chat":
                q = str(data.get("question", "")).strip()
                if not q or len(q) > MAX_QUESTION:
                    return self._send(400, {"error": f"question vide ou > {MAX_QUESTION} caractères"})
                r = submit("ask", q)
                return self._send(200, {
                    "answer": r["answer"],
                    "route": r["route"],
                    "calls": [{"tool": c["tool"], "status": c["status"], "ms": c.get("ms")}
                              for c in r["calls"]],
                    "injections_removed": r["injections_removed"],
                    "duration_ms": r["duration_ms"],
                })
            return self._send(404, {"error": "introuvable"})
        except Exception as e:
            print(f"Erreur : {type(e).__name__}: {e}")
            return self._send(502, {"error": "L'agent n'a pas pu répondre (voir la console)."})


def main():
    loop = asyncio.new_event_loop()
    state["loop"] = loop

    def run():
        asyncio.set_event_loop(loop)
        loop.run_until_complete(worker())

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    print("Démarrage de l'agent et du serveur MCP...")
    ready.wait(30)
    if state["error"] or not ready.is_set():
        print(f"Échec du démarrage : {state['error']!r}")
        sys.exit(1)

    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Interface : http://{HOST}:{PORT}   (Ctrl+C pour arrêter)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        stop = Future()
        loop.call_soon_threadsafe(state["queue"].put_nowait, ("stop", None, stop))
        thread.join(10)


main()
