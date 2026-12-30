"""Valida o leitor HTML no WSL e o cliente de API do catálogo no Windows."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

try:
    from biblioteca.rae_local import verify
except ImportError:
    from rae_local import verify


def wsl_path(path):
    path = path.resolve(strict=True)
    drive = path.drive[:-1].lower() if path.drive.endswith(":") else ""
    if not drive or drive == "c":
        raise ValueError("Use arquivos em disco de dados fora de C:")
    return f"/mnt/{drive}/" + path.as_posix()[3:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resultado", type=Path)
    parser.add_argument("artefato", type=Path)
    parser.add_argument("html", type=Path)
    parser.add_argument("referencia", type=Path)
    parser.add_argument("--route", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--heading")
    group.add_argument("--section")
    args = parser.parse_args()
    if sys.platform != "win32" or os.environ.get("OPENAI_API_KEY"):
        parser.error("Use Windows sem OPENAI_API_KEY")
    script = Path(__file__).resolve().parents[1] / "pomerado" / "verificar.py"
    base = "/opt/pom-test"
    selector = ["--section", args.section] if args.section else ["--heading", args.heading]
    command = [
        "wsl.exe", "-d", "Pomerado", "--cd", base, "--", "env",
        f"TMPDIR={base}/tmp", f"PLAYWRIGHT_BROWSERS_PATH={base}/browsers",
        f"PATH={base}/node/bin:/usr/bin:/bin", f"POM_LIB={base}/node_modules",
        f"LD_LIBRARY_PATH={base}/deps/usr/lib/x86_64-linux-gnu",
        "python3", "-B", wsl_path(script), wsl_path(args.artefato),
        "--html", wsl_path(args.html), "--expected", wsl_path(args.referencia),
        "--route", args.route, *selector, "--json",
    ]
    wsl_path(args.resultado)
    run = subprocess.run(command, capture_output=True, timeout=500)
    stderr_text = run.stderr.decode("utf-8", errors="replace")
    if stderr_text:
        print(stderr_text, file=sys.stderr, end="")
    if run.returncode:
        raise SystemExit("Pomerado falhou. Confira o artefato e o ambiente WSL.")
    page = json.loads(run.stdout)
    products = verify(args.resultado)
    print(json.dumps({"pagina": page, "api_catalogo_sintetico": products}, ensure_ascii=False))


if __name__ == "__main__":
    main()
