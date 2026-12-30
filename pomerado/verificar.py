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
    parser.add_argument("--section")
    parser.add_argument("--html", type=Path)
    parser.add_argument("--expected", type=Path)
    args = parser.parse_args()
    if bool(args.html) != bool(args.expected):
        parser.error("Informe --html e --expected juntos")
    target_id = args.section or args.heading
    if not re.fullmatch(r"/[a-zA-Z0-9/_-]*", args.route) or not re.fullmatch(r"[\w-]+", target_id):
        parser.error("Rota ou identificador inválido")
    if os.environ.get("OPENAI_API_KEY"):
        parser.error("Remova OPENAI_API_KEY deste processo")
    if args.mint and args.artifact.exists():
        parser.error("Use um destino novo para o mint")

    def fixture(count):
        items = "".join(f"<h3>Teste {i}</h3>" for i in range(count))
        if args.section:
            return (f'<title>Controle</title><section id="{args.section}"><h2>A</h2>'
                    f'{items}</section><section><h3>Fora</h3></section>').encode()
        return (f'<title>Controle</title><section><h2 id="{args.heading}">A</h2>'
                f'{items}</section><section><h3>Fora</h3></section>').encode()

    expected = (json.loads(args.expected.read_text(encoding="utf-8")) if args.expected else
                {"titulo": "Controle", "etapas": [f"Teste {i}" for i in range(8)]})
    count = len(expected.get("etapas", []))
    if not expected.get("titulo") or count < 1:
        parser.error("A referência exige título e ao menos uma etapa")
    body = args.html.read_bytes() if args.html else fixture(count)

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
            err = result.stderr.decode("utf-8", errors="replace").strip()
            if reference is None:
                if result.returncode != 1:
                    raise SystemExit("A página incompleta deveria ser recusada")
                return None
            if result.returncode:
                if err:
                    print(err, file=sys.stderr, flush=True)
                raise SystemExit(f"Falha na execução de {label} (código {result.returncode})")
            if reference == "mint":
                return None
            try:
                parsed = json.loads(result.stdout)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Saída inválida em {label}: {exc}") from None
            if parsed != reference:
                raise SystemExit(f"Divergência de conteúdo em {label}")
            return parsed

        try:
            if args.mint:
                scope = (f"section#{args.section}" if args.section
                         else f"the section containing h2#{args.heading}")
                intent = (f"Return structured JSON with titulo equal to document.title and etapas equal to "
                          f"the {count} h3 headings under {scope}, in document order. "
                          "Reject missing or extra headings. Use only local browser DOM. No shell commands.")
                run("mint", [Path(__file__).with_name("adapter.mjs"), "mint", "--effect", "read",
                             "--intent", intent, "--out", args.artifact, "--timeout-seconds", "300"], "mint")
            replay = [cli, "run", "--artifact", args.artifact]
            observed = run("referência", replay, expected)
            body = fixture(count)
            run("controle", replay, {"titulo": "Controle", "etapas": [f"Teste {i}" for i in range(count)]})
            body = fixture(count - 1)
            run("incompleta", replay, None)
            print(json.dumps(observed, ensure_ascii=False) if args.json else "Verificação concluída")
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
