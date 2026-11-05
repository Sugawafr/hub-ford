from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
import re
import threading
import uuid

PORT = int(os.environ.get("HUB_PORT", "4181"))
ROOT = Path(__file__).resolve().parent
DATA_FILE = Path(os.environ.get("HUB_DATA_FILE", str(ROOT / "hub-sites.json")))
ADMIN_CODE = os.environ.get("HUB_ADMIN_CODE", "")
LOCK = threading.Lock()


def load_sites():
    if not DATA_FILE.exists():
        return []
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def save_sites(sites):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = DATA_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(sites, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(DATA_FILE)


class HubHandler(SimpleHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?", 1)[0] == "/api/sites":
            self.send_json({"sites": load_sites()})
            return
        super().do_GET()

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/api/sites":
            self.send_error(404)
            return
        if not ADMIN_CODE:
            self.send_json({"error": "La gestion des sites doit être configurée sur le serveur."}, 503)
            return
        if self.headers.get("X-Hub-Admin-Code", "") != ADMIN_CODE:
            self.send_json({"error": "Code administrateur incorrect."}, 401)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size <= 0 or size > 8000:
                raise ValueError("Données invalides.")
            data = json.loads(self.rfile.read(size).decode("utf-8"))
            name = str(data.get("name", "")).strip()
            url = str(data.get("url", "")).strip()
            category = str(data.get("category", "")).strip() or "Outil"
            description = str(data.get("description", "")).strip()
            if not name or not description or not re.match(r"^https?://[^\s]+$", url):
                raise ValueError("Indiquez un nom, un lien valide et une description.")
            site = {"id": uuid.uuid4().hex, "name": name[:80], "url": url[:500], "category": category[:60], "description": description[:240]}
            with LOCK:
                sites = load_sites()
                sites.append(site)
                save_sites(sites)
            self.send_json(site, 201)
        except (ValueError, json.JSONDecodeError) as error:
            self.send_json({"error": str(error)}, 400)

if __name__ == "__main__":
    print(f"Hub disponible sur http://0.0.0.0:{PORT}")
    ThreadingHTTPServer(("0.0.0.0", PORT), HubHandler).serve_forever()
