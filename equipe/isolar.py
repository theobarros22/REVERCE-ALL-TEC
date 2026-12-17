#!/usr/bin/env python3
# Copyright (c) 2026 THEOBARROS. SPDX-License-Identifier: MIT
"""Executor Python offline, com fronteira de arquivos/rede no Linux/WSL2."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import sysconfig

LIMITE_ENTRADA = 1024 * 1024


def entrada(caminho):
    """Somente arquivo regular UTF-8 de tamanho delimitado, antes da execução."""
    caminho = Path(caminho)
    if caminho.is_symlink() or not caminho.is_file():
        raise ValueError("Entrada deve ser arquivo regular, sem link simbólico")
    with caminho.open("rb") as arquivo:
        dados = arquivo.read(LIMITE_ENTRADA + 1)
    if len(dados) > LIMITE_ENTRADA:
        raise ValueError("Entrada excede 1 MiB")
    dados.decode("utf-8")
    return dados


def conferir_spec(dados, digest):
    calculado = hashlib.sha256(dados).hexdigest()
    if len(digest) != 64 or digest.lower() != calculado:
        raise ValueError("SHA-256 da SPEC não corresponde ao aceite")
    return calculado


def comando(pasta, bwrap):
    """Não recebe opções extras de montagem/rede nem comando arbitrário."""
    python = Path(sys.executable).resolve()
    versao = f"python{sys.version_info.major}.{sys.version_info.minor}"
    stdlib = Path("/usr/lib") / versao
    arch = sysconfig.get_config_var("MULTIARCH")
    if (python.parent != Path("/usr/bin") or not arch or
            "/" in arch or not stdlib.is_dir()):
        raise RuntimeError("Requer Python de sistema /usr/bin e layout Ubuntu/Debian")
    bibliotecas = Path("/usr/lib") / arch
    if not bibliotecas.is_dir() or not Path("/usr/lib64").is_dir():
        raise RuntimeError("Layout de bibliotecas não suportado; execução recusada")
    return [
        bwrap, "--unshare-all", "--unshare-user", "--die-with-parent",
        "--new-session", "--disable-userns", "--assert-userns-disabled",
        "--cap-drop", "ALL", "--clearenv", "--hostname", "clean",
        "--ro-bind", str(python), str(python),
        "--ro-bind", str(stdlib), str(stdlib),
        "--ro-bind", str(bibliotecas), str(bibliotecas),
        "--ro-bind", "/usr/lib64", "/usr/lib64",
        "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
        "--ro-bind", str(pasta / "input/SPEC.md"), "/input/SPEC.md",
        "--ro-bind", str(pasta / "input/worker.py"), "/input/worker.py",
        "--bind", str(pasta / "output"), "/out",
        "--proc", "/proc", "--dev", "/dev",
        "--size", str(16 * 1024**2), "--tmpfs", "/tmp",
        "--dir", "/home/builder", "--remount-ro", "/",
        "--setenv", "HOME", "/home/builder", "--setenv", "TMPDIR", "/tmp",
        "--setenv", "PATH", "/usr/bin", "--setenv", "LC_ALL", "C.UTF-8",
        "--chdir", "/out", "--", str(python), "-I", "-S", "-B", "/input/worker.py",
    ]


def limites(segundos):
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    for chave, valor in (
        (resource.RLIMIT_AS, 512 * 1024**2),
        (resource.RLIMIT_FSIZE, 8 * 1024**2),
        (resource.RLIMIT_NOFILE, 64),
        (resource.RLIMIT_CPU, math.ceil(segundos) + 1),
    ):
        resource.setrlimit(chave, (valor, valor))


def conferir_saidas(pasta):
    """Saídas são dados não confiáveis; não seguir links ao devolvê-las ao host."""
    manifesto = []
    total = 0
    for raiz, dirs, files in os.walk(pasta, followlinks=False):
        for nome in dirs + files:
            arquivo = Path(raiz) / nome
            info = arquivo.lstat()
            if stat.S_ISLNK(info.st_mode) or not (
                    stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
                raise ValueError("Saída contém link ou arquivo especial; não importar")
            if stat.S_ISDIR(info.st_mode):
                continue
            total += info.st_size
            if len(manifesto) >= 256 or total > 64 * 1024**2:
                raise ValueError("Saída excede 256 arquivos ou 64 MiB; não importar")
            with arquivo.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            manifesto.append({
                "arquivo": arquivo.relative_to(pasta).as_posix(),
                "bytes": info.st_size,
                "sha256": digest,
            })
    return manifesto

def executar(spec, digest, programa, trabalho, segundos=30):
    """Apenas o launcher confiável roda no host. Nunca faz fallback sem bwrap."""
    if sys.platform != "linux":
        raise RuntimeError("Execute este arquivo pelo Ubuntu/WSL2; não no Python Windows")
    if not 0 < segundos <= 300:
        raise ValueError("Prazo deve ser maior que zero e no máximo 300 s")
    bwrap = shutil.which("bwrap")
    if not bwrap:
        raise RuntimeError("Bubblewrap ausente; execução recusada")
    dados = entrada(spec)
    hash_spec = conferir_spec(dados, digest)
    codigo = entrada(programa)
    pasta = Path(trabalho).absolute()
    if ".." in pasta.parts:
        raise ValueError("Pasta de trabalho deve ser canônica, sem ..")
    for parte in (pasta, *pasta.parents):
        if parte.is_symlink():
            raise ValueError("Pasta de trabalho não pode atravessar link simbólico")
    if str(pasta).lower().startswith("/mnt/c/") or pasta == Path("/mnt/c"):
        raise ValueError("Use disco de dados; C: não é destino de trabalho")
    # mkdir sem exist_ok impede reutilizar uma saída contaminada por outra sessão.
    pasta.mkdir(parents=True, exist_ok=False)
    (pasta / "input").mkdir()
    (pasta / "output").mkdir()
    (pasta / "input/SPEC.md").write_bytes(dados)
    (pasta / "input/worker.py").write_bytes(codigo)
    args = comando(pasta, bwrap)
    # Logs fora de /out; os únicos descritores herdados são stdin/out/err.
    with (pasta / "stdout.txt").open("wb") as saida, (pasta / "stderr.txt").open("wb") as erro:
        processo = subprocess.Popen(
            args, stdin=subprocess.DEVNULL, stdout=saida, stderr=erro,
            close_fds=True, start_new_session=True,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8"},
            preexec_fn=lambda: limites(segundos),
        )
        try:
            retorno = processo.wait(timeout=segundos)
        except BaseException:
            try:
                os.killpg(processo.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            processo.wait()
            raise
    # Conferência independente da cópia depois de o processo sair.
    conferir_spec((pasta / "input/SPEC.md").read_bytes(), hash_spec)
    resultado = {
        "codigo": retorno, "spec_sha256": hash_spec,
        "worker_sha256": hashlib.sha256(codigo).hexdigest(),
        "arquivos": conferir_saidas(pasta / "output"),
        "rede": "namespace separado; sem interfaces externas",
        "ambiente": "lista fixa; sem credenciais herdadas",
        "runtime": "Python de sistema somente leitura",
        "saida": str(pasta / "output"),
    }
    (pasta / "execucao.json").write_text(
        json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--programa", required=True,
                        help="Worker operacional revisado; não pode conter material do analista")
    parser.add_argument("--trabalho", required=True, help="Pasta nova, fora do laboratório")
    parser.add_argument("--segundos", type=float, default=30)
    args = parser.parse_args()
    try:
        resultado = executar(args.spec, args.sha256, args.programa, args.trabalho, args.segundos)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as erro:
        print(f"RECUSADO: {type(erro).__name__}: {erro}", file=sys.stderr)
        return 2
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
    return 0 if resultado["codigo"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
