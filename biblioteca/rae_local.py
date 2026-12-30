"""Ensaio local do reverse-api-engineer com dados fictícios."""
import argparse
import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

PAGE = b"""<!doctype html><meta charset="utf-8"><title>Catalog</title>
<h1>Catalog</h1><ul id="products"></ul>
<script>
fetch('/api/catalog').then(r => r.json()).then(items => {
  for (const item of items) {
    const row = document.createElement('li');
    row.textContent = item.name + ' - ' + item.price_cents;
    document.querySelector('#products').append(row);
  }
});
</script>"""
SAMPLE = [{"id": 1, "name": "Caneca", "price_cents": 1500},
          {"id": 2, "name": "Lapis", "price_cents": 250}]
PROMPT = ("Use only the local synthetic catalog at this URL. Read the displayed products. "
          "Generate a Python client that prints the JSON array of products to stdout, "
          "with no other output, using the observed read-only endpoint. "
          "No other sites, files or installations.")


class Catalog(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            body, kind = PAGE, "text/html"
        elif self.path == "/api/catalog":
            self.server.calls += 1
            body, kind = json.dumps(self.server.items).encode(), "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


def verify(result_file):
    result = json.loads(result_file.read_text(encoding="utf-8"))
    url = urlsplit(result["url"])
    client = Path(result["script_path"]).resolve()
    if (result["status"] != "ok" or url.scheme != "http" or url.hostname != "127.0.0.1"
            or not url.port or client.name != "api_client.py"
            or not client.is_relative_to(Path(os.environ["RAE_HOME"]).resolve())):
        raise ValueError("Resultado fora do laboratório")
    cases = [
        ("amostra", SAMPLE),
        ("alterado", [{"id": 43, "name": "Café", "price_cents": 999}]),
        ("vazio", []),
    ]
    with ThreadingHTTPServer(("127.0.0.1", url.port), Catalog) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            for label, expected in cases:
                server.items = expected
                server.calls = 0
                run = subprocess.run([sys.executable, "-B", client], cwd=client.parent,
                                     capture_output=True, timeout=20, check=True)
                received = json.loads(run.stdout)
                if server.calls != 1 or received != expected:
                    raise ValueError(f"Falha em {label}")
                print(f"{label}: 1 GET, JSON conferido, código 0", file=sys.stderr)
                if label == "amostra":
                    products = received
        finally:
            server.shutdown()
    return products


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verificar", type=Path, help="Resultado de uma geração já revisada")
    args = parser.parse_args()
    if args.verificar:
        verify(args.verificar)
        return 0
    if Path("result.json").exists():
        raise SystemExit("Use uma pasta nova para cada geração.")
    with ThreadingHTTPServer(("127.0.0.1", 0), Catalog) as server:
        server.calls = 0
        server.items = SAMPLE
        url = f"http://127.0.0.1:{server.server_port}/"
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            result = subprocess.run(
                ["reverse-api-engineer", "agent", "--headless", "--no-interactive",
                 "--json", "-u", url, "-p", PROMPT],
                capture_output=True, text=True, encoding="utf-8", errors="replace")
            Path("result.json").write_text(result.stdout, encoding="utf-8")
            print("agent", result.returncode, "catalog calls", server.calls, flush=True)
            if result.returncode == 0:
                print(json.loads(result.stdout)["script_path"])
            return result.returncode
        finally:
            server.shutdown()


if __name__ == "__main__":
    sys.exit(main())
