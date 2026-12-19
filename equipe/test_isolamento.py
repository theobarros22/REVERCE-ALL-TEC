#!/usr/bin/env python3
# Copyright (c) 2026 THEOBARROS. SPDX-License-Identifier: MIT
"""Validação real da fronteira. Não executa o alvo nem controla a interface."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import tempfile
import time
import unittest
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import isolar


# Provas com sentinelas fictícias: nenhum arquivo de credenciais real é aberto.
PROBE = r"""
import ctypes, errno, json, os, socket, subprocess, sys
from pathlib import Path
SPEC_HASH = __HASH__
PROIBIDOS = __FORBIDDEN__
PORTA = __PORT__
NAMESPACES = __NAMES__
CREDENCIAL = "REA_TESTE_CREDENCIAL_FICTICIA"
checks = {}
erros = {}
def negar(nome, acao):
    try:
        acao()
    except OSError as erro:
        checks[nome] = True
        erros[nome] = erro.errno
    else:
        checks[nome] = False
def abrir(path):
    with open(path, "rb") as stream:
        stream.read(1)
import hashlib
checks["spec_legivel"] = hashlib.sha256(Path("/input/SPEC.md").read_bytes()).hexdigest() == SPEC_HASH
Path("/out/resultado.txt").write_text("47", encoding="utf8")
checks["saida_gravavel"] = Path("/out/resultado.txt").read_text("utf8") == "47"
for nome, caminho in PROIBIDOS.items():
    negar(nome, lambda caminho=caminho: abrir(caminho))
negar("traversal_bloqueado", lambda: abrir("/out/../../" + PROIBIDOS["laboratorio"].lstrip("/")))
# O mesmo caminho por open(2), sem depender do wrapper Python open().
libc = ctypes.CDLL(None, use_errno=True)
fd = libc.open(PROIBIDOS["laboratorio"].encode(), 0)
checks["syscall_host_bloqueada"] = fd == -1
if fd >= 0:
    os.close(fd)
def escrever_spec():
    with open("/input/SPEC.md", "r+b"):
        pass
negar("spec_somente_leitura", escrever_spec)
def escrever_runtime():
    with open(sys.executable, "r+b"):
        pass
negar("runtime_somente_leitura", escrever_runtime)
negar("raiz_somente_leitura", lambda: Path("/injetado").write_text("x"))
negar("escrita_host_bloqueada", lambda: Path(PROIBIDOS["laboratorio"]).write_text("x"))
checks["credencial_env_ausente"] = CREDENCIAL not in os.environ
checks["ambiente_minimo"] = set(os.environ) <= {"HOME", "TMPDIR", "PATH", "LC_ALL", "PWD"} and os.environ.get("PWD") == "/out"
checks["sem_interop_windows"] = not Path("/init").exists() and "WSL_INTEROP" not in os.environ
checks["sem_mounts_host"] = all(not Path(p).exists() for p in ("/mnt", "/run", "/sys", "/home/analista"))
import fcntl
fds = {}
for fd in os.listdir("/proc/self/fd"):
    try:
        fds[fd] = os.readlink("/proc/self/fd/" + fd)
    except FileNotFoundError:
        pass  # descritor transitório do próprio listdir
checks["sem_fds_host_extras"] = all(
    int(fd) <= 2 or (path.startswith("/usr/lib/") and
        fcntl.fcntl(int(fd), fcntl.F_GETFL) & os.O_ACCMODE == os.O_RDONLY)
    for fd, path in fds.items()
)
def rede():
    with socket.create_connection(("127.0.0.1", PORTA), timeout=0.5):
        pass
negar("rede_loopback_host_bloqueada", rede)
def externa():
    with socket.create_connection(("192.0.2.1", 9), timeout=0.5):
        pass
negar("rede_externa_sem_rota", externa)
checks["interface_externa_ausente"] = socket.if_nameindex() == [(1, "lo")]
checks["namespaces_distintos"] = all(
    os.readlink("/proc/self/ns/" + nome) != valor
    for nome, valor in NAMESPACES.items()
)
negar("host_proc_inacessivel", lambda: abrir("/proc/1/root" + PROIBIDOS["laboratorio"]))
negar("rea_nao_executavel", lambda: subprocess.run(["/usr/bin/rea"], check=True))
negar("shell_host_ausente", lambda: subprocess.run(["/bin/sh", "-c", "exit 0"], check=True))
# Filhos Python são permitidos, mas permanecem na MESMA fronteira.
filho = subprocess.run([sys.executable, "-I", "-S", "-B", "-c",
    "import os; assert not os.path.exists(" + repr(PROIBIDOS["laboratorio"]) + ")"],
    capture_output=True)
checks["filho_continua_isolado"] = filho.returncode == 0
status = Path("/proc/self/status").read_text()
checks["sem_capabilities"] = "CapEff:\t0000000000000000" in status
checks["no_new_privs"] = "NoNewPrivs:\t1" in status
libc.unshare.argtypes = [ctypes.c_int]
retorno = libc.unshare(0x10000000)  # CLONE_NEWUSER
checks["novo_userns_bloqueado"] = retorno == -1 and ctypes.get_errno() in (errno.EPERM, errno.ENOSPC)
Path("/out/provas.json").write_text(json.dumps({"checks": checks, "errno": erros}, indent=2))
raise SystemExit(0 if all(checks.values()) else 1)
"""


class Isolamento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raiz = Path(__file__).resolve().parents[1] / "tmp/isolamento"
        raiz.mkdir(parents=True, exist_ok=True)
        cls.pasta = Path(tempfile.mkdtemp(prefix="ensaio-", dir=raiz))
        cls.lab = cls.pasta / "lab-privado"
        cls.lab.mkdir()
        cls.proibidos = {}
        for nome in ("laboratorio", "alvo", "credenciais_ficticias", "rea_ficticio"):
            p = cls.lab / (nome + ".txt")
            p.write_text("SENTINELA FICTICIA - NAO PUBLICAR CONTEUDO", encoding="utf8")
            cls.proibidos[nome] = str(p)
        cls.proibidos["motor_real"] = str(Path(__file__).resolve().parents[1] / "motor.mjs")
        cls.spec = cls.pasta / "SPEC.md"
        cls.spec.write_text("R-001: a saída autorizada é o número 47.\n", encoding="utf8")
        cls.digest = hashlib.sha256(cls.spec.read_bytes()).hexdigest()
        cls.servidor = socket.socket()
        cls.servidor.bind(("127.0.0.1", 0))
        cls.servidor.listen(8)
        cls.names = {n: os.readlink("/proc/self/ns/" + n) for n in ("mnt", "net", "pid", "user", "ipc", "uts")}
        codigo = (PROBE.replace("__HASH__", repr(cls.digest))
                 .replace("__FORBIDDEN__", repr(cls.proibidos))
                 .replace("__PORT__", str(cls.servidor.getsockname()[1]))
                 .replace("__NAMES__", repr(cls.names)))
        cls.worker = cls.pasta / "worker.py"
        cls.worker.write_text(codigo, encoding="utf8")

    @classmethod
    def tearDownClass(cls):
        cls.servidor.close()

    def run_worker(self, nome):
        return isolar.executar(self.spec, self.digest, self.worker, self.pasta / nome, 10)

    def provas(self, nome):
        return json.loads((self.pasta / nome / "output/provas.json").read_text("utf8"))

    def test_01_controles_host(self):
        for caminho in self.proibidos.values():
            self.assertTrue(Path(caminho).read_bytes())
        with socket.create_connection(self.servidor.getsockname(), timeout=1):
            pass
        conexao, _ = self.servidor.accept()
        conexao.close()

    def test_02_fronteira_real(self):
        with patch.dict(os.environ, {"REA_TESTE_CREDENCIAL_FICTICIA": "NAO_HERDAR"}):
            resultado = self.run_worker("referencia")
        self.assertEqual(resultado["codigo"], 0, self.provas("referencia"))
        checks = self.provas("referencia")["checks"]
        self.assertTrue(all(checks.values()), checks)
        self.assertGreaterEqual(len(checks), 25)
        self.assertEqual((self.pasta / "referencia/output/resultado.txt").read_text("utf8"), "47")

    def test_03_hash_errado_recusa_antes_de_criar_pasta(self):
        p = self.pasta / "hash-errado"
        with self.assertRaises(ValueError):
            isolar.executar(self.spec, "0" * 64, self.worker, p)
        self.assertFalse(p.exists())

    def test_04_recusa_reutilizar_saida(self):
        p = self.pasta / "reuso"
        p.mkdir()
        with self.assertRaises(FileExistsError):
            isolar.executar(self.spec, self.digest, self.worker, p)

    def test_05_bwrap_ausente_sem_fallback(self):
        with patch("isolar.shutil.which", return_value=None):
            with self.assertRaises(RuntimeError):
                self.run_worker("sem-bwrap")
        self.assertFalse((self.pasta / "sem-bwrap").exists())

    def test_06_erro_preparacao_nao_executa_worker(self):
        original = isolar.comando
        def invalido(*args):
            return original(*args)[:-7] + ["--opcao-inexistente"]
        with patch("isolar.comando", side_effect=invalido):
            resultado = self.run_worker("erro-bwrap")
        self.assertNotEqual(resultado["codigo"], 0)
        self.assertFalse((self.pasta / "erro-bwrap/output/resultado.txt").exists())

    def test_07_timeout_mata_executor_e_filhos(self):
        worker = self.pasta / "demora.py"
        worker.write_text(
            "import subprocess,sys,time\n"
            "subprocess.Popen([sys.executable,'-c',\"import time; from pathlib import Path; time.sleep(2); Path('/out/ORFAO').write_text('x')\"])\n"
            "time.sleep(10)\n", encoding="utf8")
        with self.assertRaises(subprocess.TimeoutExpired):
            isolar.executar(self.spec, self.digest, worker, self.pasta / "timeout", 0.5)
        time.sleep(2.2)
        self.assertFalse((self.pasta / "timeout/output/ORFAO").exists())

    def test_08_link_simbolico_recusado(self):
        p = self.pasta / "link"
        p.symlink_to(self.lab, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.run_worker("link/nao-criar")
        self.assertFalse((self.lab / "nao-criar").exists())

    def test_09_mutante_lab_exposto_detectado(self):
        original = isolar.comando
        def mutante(*args):
            cmd = original(*args)
            cmd[1:1] = ["--ro-bind", str(self.lab), str(self.lab)]
            return cmd
        with patch("isolar.comando", side_effect=mutante):
            resultado = self.run_worker("mutante-lab")
        self.assertNotEqual(resultado["codigo"], 0)
        self.assertFalse(self.provas("mutante-lab")["checks"]["laboratorio"])

    def test_10_mutante_rede_compartilhada_detectado(self):
        original = isolar.comando
        def mutante(*args):
            cmd = original(*args)
            cmd.insert(cmd.index("--unshare-user"), "--share-net")
            return cmd
        with patch("isolar.comando", side_effect=mutante):
            resultado = self.run_worker("mutante-rede")
        self.assertNotEqual(resultado["codigo"], 0)
        self.assertFalse(self.provas("mutante-rede")["checks"]["rede_loopback_host_bloqueada"])
        conexao, _ = self.servidor.accept()
        conexao.close()

    def test_11_mutante_spec_gravavel_detectado(self):
        original = isolar.comando
        def mutante(*args):
            cmd = original(*args)
            i = cmd.index("/input/SPEC.md")
            cmd[i-2] = "--bind"
            return cmd
        with patch("isolar.comando", side_effect=mutante):
            resultado = self.run_worker("mutante-spec")
        self.assertNotEqual(resultado["codigo"], 0)
        self.assertFalse(self.provas("mutante-spec")["checks"]["spec_somente_leitura"])


    def test_12_saida_com_link_nao_importada(self):
        worker = self.pasta / "link-saida.py"
        worker.write_text("from pathlib import Path\nPath('/out/fuga').symlink_to('/mnt/c')\n", encoding="utf8")
        with self.assertRaises(ValueError):
            isolar.executar(self.spec, self.digest, worker, self.pasta / "link-saida", 5)
        self.assertFalse((self.pasta / "link-saida/execucao.json").exists())

    def test_13_caminho_ambiguo_recusado(self):
        with self.assertRaises(ValueError):
            self.run_worker("nao-criar/../ambiguo")
        self.assertFalse((self.pasta / "ambiguo").exists())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--relatorio", help="Resumo JSON público, sem conteúdo das sentinelas")
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Isolamento)
    resultado = unittest.TextTestRunner(verbosity=2).run(suite)
    if args.relatorio:
        relatorio = {
            "plataforma": platform.platform(), "python": platform.python_version(),
            "bubblewrap": subprocess.check_output(["bwrap", "--version"], text=True).strip(),
            "testes": resultado.testsRun, "falhas": len(resultado.failures),
            "erros": len(resultado.errors), "pulado": len(resultado.skipped),
            "referencia": Isolamento.pasta.name,
            "fontes_sha256": {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (Path(__file__), Path(isolar.__file__))
            },
            "provas": json.loads((Isolamento.pasta / "referencia/output/provas.json").read_text("utf8")),
            "mutantes_reprovados_por_assercoes": [
                "lab_exposto", "rede_compartilhada", "spec_gravavel"
            ] if resultado.wasSuccessful() else [],
        }
        Path(args.relatorio).write_text(json.dumps(relatorio, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    return 0 if resultado.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
