"""Companheiro MCP opcional do analista; reutiliza GhidraMCP, sem ferramentas de escrita."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import logging
import os
import re
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlsplit

FERRAMENTAS = frozenset("""
get_program_info list_functions search_functions_by_name list_classes list_namespaces
list_segments list_imports list_exports list_data_items list_strings
get_function_by_address decompile_function decompile_function_by_address disassemble_function
get_xrefs_to get_xrefs_from get_function_xrefs get_function_calls read_memory
""".split())
ENDPOINTS = frozenset("""
program_info functions classes namespaces segments imports exports data strings function
decompile decompile_function disassemble_function xrefs_to xrefs_from function_xrefs
function_calls read_memory
""".split())


def url_local(value: str) -> str:
    """Somente IPv4 loopback literal, sem credenciais nem caminhos adicionais."""
    u = urlsplit(value)
    if (u.scheme != "http" or u.hostname != "127.0.0.1" or u.username is not None
            or u.password is not None or u.path not in ("", "/") or u.query or u.fragment
            or u.port is None or not 1 <= u.port <= 65535):
        raise ValueError("Use http://127.0.0.1:PORTA/ sem credenciais ou caminho.")
    return f"http://127.0.0.1:{u.port}/"


class BackendLeitura:
    """Bloqueia POST e confere o hash declarado pelo Ghidra antes/depois da leitura.

    Isto detecta troca de programa, mas não autentica o processo HTTP nem torna
    atômicas as três consultas. O modo headless dedicado evita troca pela GUI.
    """
    def __init__(self, backend, sha256: str):
        if not re.fullmatch(r"[a-fA-F0-9]{64}", sha256):
            raise ValueError("SHA-256 esperado deve conter 64 dígitos hexadecimais.")
        self.backend, self.sha256 = backend, sha256.lower()

    def conferir(self):
        from ghidra_mcp.backend import BackendError
        info = self.backend.get("program_info")
        if not isinstance(info, dict) or info.get("sha256", "").lower() != self.sha256:
            raise BackendError("TARGET_CHANGED", "O programa não corresponde ao SHA-256 esperado.")
        return info

    def request(self, method, endpoint, params=None):
        from ghidra_mcp.backend import BackendError
        if method != "GET" or endpoint not in ENDPOINTS:
            raise BackendError("READ_ONLY", "Operação fora da lista de leitura permitida.")
        self.conferir()
        result = self.backend.request(method, endpoint, params)
        self.conferir()
        return result


async def criar_servidor(backend, sha256):
    from ghidra_mcp.server import create_server
    health = backend.health()
    if not isinstance(health, dict) or health.get("status") != "ok" or health.get("version") != "2.0.0":
        raise RuntimeError("Backend ausente ou incompatível; é necessário GhidraMCP 2.0.0.")
    leitura = BackendLeitura(backend, sha256)
    leitura.conferir()
    server = create_server(leitura, capabilities=set())
    for tool in await server.list_tools():
        if tool.name not in FERRAMENTAS:
            server.remove_tool(tool.name)
    return server


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--url", type=url_local, help="Backend de um Ghidra já aberto.")
    mode.add_argument("--binary", type=Path, help="Importação estática em projeto temporário.")
    p.add_argument("--sha256", required=True, help="Hash do arquivo autorizado, calculado antes de iniciar.")
    p.add_argument("--ghidra-install-dir", type=Path)
    p.add_argument("--extension-jar", type=Path)
    return p


def main():
    args = parser().parse_args()
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
    if version("ghidra-mcp") != "2.0.0":
        raise RuntimeError("Instale a revisão fixada no guia GHIDRA-MCP.md.")
    # Valida o hash antes de iniciar a JVM.
    BackendLeitura(None, args.sha256)
    from ghidra_mcp.backend import DeferredBackend, GhidraBackend
    session = None
    headless = args.binary is not None
    code = 0
    try:
        if headless:
            binary = args.binary.resolve(strict=True)
            with binary.open("rb") as f:
                actual = hashlib.file_digest(f, "sha256").hexdigest()
            if actual != args.sha256.lower():
                raise ValueError("Hash do arquivo diferente do esperado; importação recusada.")
            from ghidra_mcp.headless import HeadlessOptions, HeadlessSession, protect_stdout
            protect_stdout()
            runtime = Path(__file__).resolve().parent / "tmp" / "ghidramcp"
            profile = runtime / "perfil"
            profile.mkdir(parents=True, exist_ok=True)
            os.environ.update(
                TEMP=str(runtime), TMP=str(runtime),
                JAVA_TOOL_OPTIONS=f'-Duser.home="{profile.as_posix()}" -Djava.io.tmpdir="{runtime.as_posix()}"')
            tempfile.tempdir = str(runtime)
            backend = DeferredBackend(5, 90, 120)
            session = HeadlessSession(HeadlessOptions(
                binary=binary, save=False, ghidra_install_dir=args.ghidra_install_dir,
                extension_jar=args.extension_jar), backend)
            # APIs de projeto do PyGhidra permanecem na thread principal.
            session.start()
            session.load()
        else:
            backend = GhidraBackend(args.url)
        backend.session.max_redirects = 0
        server = asyncio.run(criar_servidor(backend, args.sha256))
        server.run(transport="stdio")
    except Exception as exc:
        logging.error("%s: %s", type(exc).__name__, exc)
        code = 1
    finally:
        if session is not None:
            try:
                session.close()
            except Exception as exc:
                logging.error("Falha ao fechar projeto: %s", type(exc).__name__)
                code = 1
    if headless:
        # JVM pode manter threads vivas após fechar projeto; saída somente após close.
        for stream in (sys.stdout, sys.stderr):
            try:
                stream.flush()
            except (OSError, ValueError):
                pass
        os._exit(code)
    return code


if __name__ == "__main__":
    sys.exit(main())
