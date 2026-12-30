"""Validação opcional em WSL. Sirva apenas HTML autorizado em loopback."""
import argparse
import http.server
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("artifact", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--mint", action="store_true")
    parser.add_argument("--route", default="/demo")
    parser.add_argument("--heading", default="etapas")
    parser.add_argument("--html", type=Path)
    parser.add_argument("--expected", type=Path)
    args = parser.parse_args()
    if bool(args.html) != bool(args.expected):
        parser.error("Informe --html e --expected juntos")
    if not re.fullmatch(r"/[a-zA-Z0-9/_-]+", args.route) or not re.fullmatch(r"[\w-]+", args.heading):
        parser.error("Rota ou identificador inválido")
    if os.environ.get("OPENAI_API_KEY"):
        parser.error("Remova OPENAI_API_KEY deste processo")
    if args.mint and args.artifact.exists():
        parser.error("Use um destino novo para o mint")

    def fixture(count):
        items = "".join(f"<h3>Teste {i}</h3>" for i in range(count))
        return (f'<title>Controle</title><section><h2 id="{args.heading}">A</h2>'
                f'{items}</section><section><h3>Fora</h3></section>').encode()

    body = args.html.read_bytes() if args.html else fixture(8)
    expected = (json.loads(args.expected.read_text(encoding="utf-8")) if args.expected else
                {"titulo": "Controle", "etapas": [f"Teste {i}" for i in range(8)]})
    if not expected.get("titulo") or len(expected.get("etapas", [])) != 8:
        parser.error("A referência exige título e oito etapas")

    class Page(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ("/", args.route):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Security-Policy", "default-src 'none'")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    cli = Path(os.environ["POM_LIB"]) / "pomerado/dist/typescript/src/standalone/cli.js"
    with http.server.HTTPServer(("127.0.0.1", 0), Page) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}{args.route}"

        def run(label, command, reference):
            result = subprocess.run(["node", *command, "--url", url], capture_output=True, timeout=450)
            print(f"{label}: código {result.returncode}", file=sys.stderr, flush=True)
            if reference is None:
                if result.returncode != 1:
                    raise SystemExit("A página incompleta deveria ser recusada")
            elif result.returncode or (reference != "mint" and json.loads(result.stdout) != reference):
                raise SystemExit("Falha na execução ou divergência de conteúdo")

            if reference not in (None, "mint"):
                return json.loads(result.stdout)

        try:
            if args.mint:
                intent = (f"Return structured JSON with titulo equal to document.title and etapas equal to "
                          f"the eight h3 headings under the section containing h2#{args.heading}, in document order. "
                          "Reject missing or extra headings. Use only local browser DOM. No shell commands.")
                run("mint", [Path(__file__).with_name("adapter.mjs"), "mint", "--effect", "read",
                             "--intent", intent, "--out", args.artifact, "--timeout-seconds", "300"], "mint")
            replay = [cli, "run", "--artifact", args.artifact]
            observed = run("referência", replay, expected)
            body = fixture(8)
            run("controle", replay, {"titulo": "Controle", "etapas": [f"Teste {i}" for i in range(8)]})
            body = fixture(7)
            run("incompleta", replay, None)
            print(json.dumps(observed, ensure_ascii=False) if args.json else "Verificação concluída")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
