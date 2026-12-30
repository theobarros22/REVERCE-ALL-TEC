"""Gera e verifica uma distribuição leve (sem mídia de divulgação) por lista positiva."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
LIMITE_PACOTE_BYTES = 1024 * 1024  # Meta proposta no P1-06: < 1 MiB antes de dependências
ESQUEMA_PACOTE = "reverce.distribuicao-leve.v1"

# Lista positiva de diretórios/arquivos do núcleo (exclui apresentacao/ e midia-divulgacao/).
ARQUIVOS_RAIZ = (
    ".gitattributes", ".gitignore", "AGENTS.md", "CLAUDE-MCP.md",
    "COMPARACAO-CONTEUDO.md", "CONTRIBUTING.md", "GHIDRA-MCP.md",
    "INSTALACAO.md", "LICENSE", "MOTORES.md", "PLANO-IMPLEMENTACAO.md",
    "PROMPT-INSTALACAO-E-TESTES.md", "README.md",
    "VALIDACAO-CLAUDE-MCP-CLONE-LIMPO.md", "VALIDACAO-CONTEUDO-E-EQUIPE.md",
    "VALIDACAO-GHIDRA-MCP.md", "VALIDACAO-GHIDRAMCP-CLONE-LIMPO.md",
    "VALIDACAO-INSTALACAO.md", "VALIDACOES.md",
    "amostra.py", "comparar.py", "conferir.py", "conteudo.py",
    "distribuicao.py", "estudo.py", "expressoes.py", "ghidra_mcp_leitura.py",
    "midia.py", "motor.mjs", "package.json", "pacote.py",
    "test_conteudo.py", "testes.py", "visual.py",
)
DIRETORIOS_PERMITIDOS = (
    ".github/workflows",
    "biblioteca", "pomerado",
    "cor",
    "equipe",
    "ghidra",
    "skills",
)
EXTENSOES_PERMITIDAS = {".py", ".mjs", ".java", ".md", ".yml", ".json"}
# A pasta raiz resultados/ já fica fora de DIRETORIOS_PERMITIDOS; preserva relatórios públicos em equipe/resultados/.
IGNORAR_PARTES = {"__pycache__", "tmp", "node_modules", ".git"}


def _revisao(raiz):
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=raiz,
                           capture_output=True, text=True, encoding="utf8", timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except OSError:
        pass
    return "sem-git"


def listar_nucleo(raiz=BASE):
    raiz = Path(raiz)
    itens = []
    for rel in ARQUIVOS_RAIZ:
        if (raiz/rel).is_file():
            itens.append(rel)
    if (raiz/"package-lock.json").is_file():
        itens.append("package-lock.json")
    for sub in DIRETORIOS_PERMITIDOS:
        pasta = raiz/sub
        if not pasta.is_dir():
            continue
        for p in sorted(pasta.rglob("*")):
            if not p.is_file():
                continue
            rel_parts = p.relative_to(raiz).parts
            if any(part in IGNORAR_PARTES for part in rel_parts):
                continue
            if p.suffix.lower() not in EXTENSOES_PERMITIDAS:
                continue
            itens.append(p.relative_to(raiz).as_posix())
    return sorted(set(itens))


def adaptar_readme_leve(texto):
    """Remove referências a apresentacao/ e midia-divulgacao/ preservando o restante."""
    texto = re.sub(r"<p align=\"center\">[\s\S]*?(?:apresentacao|midia-divulgacao)/[\s\S]*?</p>\s*", "", texto)
    texto = re.sub(r"## Conheça o laboratório[\s\S]*?(?=^## )", "", texto, flags=re.MULTILINE)
    texto = re.sub(r"## Galeria do laboratório[\s\S]*?(?=^## )", "", texto, flags=re.MULTILINE)
    nota = (
        "> **Edição leve:** este pacote contém o núcleo de código, testes, skill e documentação "
        "sem `apresentacao/` e `midia-divulgacao/`. A edição completa permanece no repositório "
        "principal (`https://github.com/theobarros22/REVERCE-ALL-TEC`).\n\n"
    )
    return re.sub(r"(^# REVERCE-ALL-TEC\s*\n\n)", r"\1" + nota, texto, count=1, flags=re.MULTILINE)


def licencas_detectadas(raiz, arquivos):
    encontradas = {"MIT": ["LICENSE"]}
    for rel in arquivos:
        p = Path(raiz)/rel
        if p.suffix.lower() not in (".py", ".mjs", ".java"):
            continue
        cab = p.read_text("utf8", errors="ignore")[:300]
        m = re.search(r"SPDX-License-Identifier:\s*([^\s*]+)", cab)
        if m:
            encontradas.setdefault(m.group(1), []).append(rel)
    return encontradas


def verificar_links_markdown(pasta):
    pasta = Path(pasta)
    quebrados = []
    for md in sorted(pasta.rglob("*.md")):
        txt = re.sub(r"```[\s\S]*?```", "", md.read_text("utf8"))
        for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", txt):
            alvo = m.group(1).split("#")[0].strip()
            if not alvo or alvo.startswith(("http://", "https://", "mailto:")):
                continue
            if not (md.parent/alvo).exists():
                quebrados.append((md.relative_to(pasta).as_posix(), alvo))
        for m in re.finditer(r'(?:src|href)="([^"]+)"', txt):
            alvo = m.group(1).split("#")[0].strip()
            if not alvo or alvo.startswith(("http://", "https://", "mailto:")):
                continue
            if not (md.parent/alvo).exists():
                quebrados.append((md.relative_to(pasta).as_posix(), alvo))
    return quebrados


def gerar_pacote(destino_zip, raiz=BASE):
    raiz = Path(raiz)
    destino_zip = Path(destino_zip)
    destino_zip.parent.mkdir(parents=True, exist_ok=True)
    arquivos = listar_nucleo(raiz)
    revisao = _revisao(raiz)
    checksums = {}
    conteudo_mem = {}
    for rel in arquivos:
        raw = (raiz/rel).read_bytes()
        if rel == "README.md":
            raw = adaptar_readme_leve(raw.decode("utf8")).encode("utf8")
        conteudo_mem[rel] = raw
        checksums[rel] = hashlib.sha256(raw).hexdigest()

    guia = (
        "# Guia da distribuição leve — REVERCE-ALL-TEC\n\n"
        f"- **Revisão de origem:** `{revisao}`\n"
        f"- **Arquivos incluídos:** {len(arquivos)}\n"
        "- **Licenças:** MIT ([LICENSE](LICENSE)) e cabeçalhos SPDX específicos (ex.: Apache-2.0 em `cor/probe.py` e `cor/depth.py`).\n\n"
        "## Verificação após extrair em pasta nova\n\n"
        "```sh\n"
        "python -B -X utf8 testes.py -v\n"
        "python -B -X utf8 biblioteca/mutacoes.py\n"
        "python -B -X utf8 estudo.py --diagnostico-local --json\n"
        "```\n"
    ).encode("utf8")
    conteudo_mem["GUIA-DISTRIBUICAO-LEVE.md"] = guia
    checksums["GUIA-DISTRIBUICAO-LEVE.md"] = hashlib.sha256(guia).hexdigest()

    manifesto = {
        "esquema": ESQUEMA_PACOTE,
        "revisao": revisao,
        "arquivos_total": len(checksums),
        "bytes_brutos": sum(len(b) for b in conteudo_mem.values()),
        "licencas": licencas_detectadas(raiz, arquivos),
        "excluidos": ["apresentacao/", "midia-divulgacao/"],
        "publicacao_automatica": False,
        "sha256": checksums,
    }
    man_bytes = (json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n").encode("utf8")
    conteudo_mem["DISTRIBUICAO-LEVE.json"] = man_bytes

    with zipfile.ZipFile(destino_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel in sorted(conteudo_mem):
            zi = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, conteudo_mem[rel])

    zip_sha = hashlib.sha256(destino_zip.read_bytes()).hexdigest()
    sha_file = destino_zip.with_suffix(destino_zip.suffix + ".sha256")
    sha_file.write_text(f"{zip_sha}  {destino_zip.name}\n", encoding="utf8")
    return {
        "arquivo": str(destino_zip),
        "sha256_arquivo": str(sha_file),
        "zip_sha256": zip_sha,
        "zip_bytes": destino_zip.stat().st_size,
        "arquivos_total": len(conteudo_mem),
        "revisao": revisao,
    }


def verificar_pacote(destino_zip, executar_suite=False):
    destino_zip = Path(destino_zip)
    tamanho = destino_zip.stat().st_size
    if tamanho >= LIMITE_PACOTE_BYTES:
        raise ValueError(f"Pacote leve excedeu 1 MiB: {tamanho} bytes")
    sha_file = destino_zip.with_suffix(destino_zip.suffix + ".sha256")
    esperado_zip = sha_file.read_text("utf8").strip().split()[0]
    atual_zip = hashlib.sha256(destino_zip.read_bytes()).hexdigest()
    if atual_zip != esperado_zip:
        raise ValueError("SHA-256 do ZIP não confere com o arquivo .sha256")
    with tempfile.TemporaryDirectory() as td:
        extraido = Path(td)/"pacote"
        with zipfile.ZipFile(destino_zip) as z:
            for nome in z.namelist():
                if nome.startswith(("/", "\\")) or ".." in Path(nome).parts:
                    raise ValueError("Caminho inseguro no pacote: " + nome)
            z.extractall(extraido)
        man = json.loads((extraido/"DISTRIBUICAO-LEVE.json").read_text("utf8"))
        for rel, esperado in man["sha256"].items():
            alvo = extraido/rel
            if not alvo.is_file() or hashlib.sha256(alvo.read_bytes()).hexdigest() != esperado:
                raise ValueError("Checksum divergente no pacote: " + rel)
        quebrados = verificar_links_markdown(extraido)
        if quebrados:
            raise ValueError(f"Links locais quebrados no pacote leve: {quebrados}")
        suite_ok = None
        if executar_suite:
            r = subprocess.run([sys.executable, "-B", "-X", "utf8", "testes.py"],
                               cwd=extraido, capture_output=True, text=True, encoding="utf8", timeout=120)
            if r.returncode != 0:
                raise ValueError("Suíte falhou na cópia extraída:\n" + r.stderr)
            suite_ok = True
        return {
            "ok": True, "zip_bytes": tamanho, "zip_sha256": atual_zip,
            "arquivos_verificados": len(man["sha256"]), "links_quebrados": 0,
            "suite_executada": suite_ok,
        }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--saida", type=Path, required=True, help="Caminho local do arquivo .zip a gerar")
    ap.add_argument("--verificar", action="store_true", help="Extrai em pasta nova e verifica checksums e links")
    ap.add_argument("--executar-suite", action="store_true", help="Com --verificar, roda testes.py na pasta extraída")
    args = ap.parse_args(argv)
    res = gerar_pacote(args.saida)
    if args.verificar:
        res["verificacao"] = verificar_pacote(args.saida, executar_suite=args.executar_suite)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
