"""Testes unitários dos auxiliares web locais, RAE local e adaptador Pomerado."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from biblioteca import rae_local, tabela_local, web_local

RAIZ = Path(__file__).resolve().parents[1]


def _porta_livre():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class TabelaLocal(unittest.TestCase):
    def test_extrai_tabela_valida(self):
        src = "const registros = `\n1|Caneca|1500\n2|Café|999\n`;"
        self.assertEqual(
            tabela_local.extract(src, "registros", ["id", "nome", "valor"]),
            [
                {"id": "1", "nome": "Caneca", "valor": "1500"},
                {"id": "2", "nome": "Café", "valor": "999"},
            ],
        )

    def test_recusa_controles_negativos(self):
        casos = [
            ("const a = `1|2`;", "1invalido", ["x", "y"]),
            ("const a = `1|2`;", "a", ["x", "x"]),
            ("const a = `1|2`; const a = `3|4`;", "a", ["x", "y"]),
            ("const a = `1|${x}`;", "a", ["x", "y"]),
            (r"const a = `1|\n2`;", "a", ["x", "y"]),
            ("const a = `1|2\n3`;", "a", ["x", "y"]),
            ("const a = ``;", "a", ["x"]),
        ]
        for src, nome, colunas in casos:
            with self.subTest(nome=nome, src=src):
                with self.assertRaises(ValueError):
                    tabela_local.extract(src, nome, colunas)


class RaeLocal(unittest.TestCase):
    def _setup_cliente(self, raiz, codigo_cliente):
        porta = _porta_livre()
        pasta = raiz / "runs" / "scripts" / "r1"
        pasta.mkdir(parents=True)
        client = pasta / "api_client.py"
        client.write_text(codigo_cliente.format(porta=porta), encoding="utf-8")
        res = raiz / "result.json"
        res.write_text(
            json.dumps({
                "status": "ok",
                "url": f"http://127.0.0.1:{porta}/",
                "script_path": str(client),
            }),
            encoding="utf-8",
        )
        return res

    def test_verify_aceita_cliente_que_recusa_503(self):
        codigo = (
            "import sys, urllib.request\n"
            "try:\n"
            "    with urllib.request.urlopen('http://127.0.0.1:{porta}/api/catalog', timeout=5) as r:\n"
            "        sys.stdout.write(r.read().decode('utf-8'))\n"
            "except Exception:\n"
            "    sys.exit(1)\n"
        )
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            res = self._setup_cliente(raiz, codigo)
            with mock.patch.dict(os.environ, {"RAE_HOME": str(raiz)}):
                products = rae_local.verify(res)
            self.assertEqual(products, rae_local.SAMPLE)

    def test_verify_recusa_cliente_que_engole_503_como_lista_vazia(self):
        codigo = (
            "import sys, urllib.request\n"
            "try:\n"
            "    with urllib.request.urlopen('http://127.0.0.1:{porta}/api/catalog', timeout=5) as r:\n"
            "        sys.stdout.write(r.read().decode('utf-8'))\n"
            "except Exception:\n"
            "    sys.stdout.write('[]')\n"
        )
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            res = self._setup_cliente(raiz, codigo)
            with mock.patch.dict(os.environ, {"RAE_HOME": str(raiz)}):
                with self.assertRaisesRegex(ValueError, "HTTP 503"):
                    rae_local.verify(res)

    def test_verify_recusa_script_fora_do_laboratorio(self):
        with tempfile.TemporaryDirectory() as td:
            raiz = Path(td)
            fora = raiz / "fora"
            fora.mkdir()
            client = fora / "api_client.py"
            client.write_text("print('[]')\n", encoding="utf-8")
            home = raiz / "state"
            home.mkdir()
            res = raiz / "result.json"
            res.write_text(
                json.dumps({
                    "status": "ok",
                    "url": "http://127.0.0.1:9999/",
                    "script_path": str(client),
                }),
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {"RAE_HOME": str(home)}):
                with self.assertRaisesRegex(ValueError, "fora do laboratório"):
                    rae_local.verify(res)


class WebLocalEPomerado(unittest.TestCase):
    def test_wsl_path_aceita_discos_de_dados_e_recusa_c(self):
        class FakePath:
            def __init__(self, drive, posix):
                self.drive = drive
                self._posix = posix

            def resolve(self, strict=True):
                return self

            def as_posix(self):
                return self._posix

        self.assertEqual(
            web_local.wsl_path(FakePath("L:", "L:/DADOS/x.html")),
            "/mnt/l/DADOS/x.html",
        )
        self.assertEqual(
            web_local.wsl_path(FakePath("H:", "H:/PROJETOS/REVERCE-ALL-TEC/pomerado/verificar.py")),
            "/mnt/h/PROJETOS/REVERCE-ALL-TEC/pomerado/verificar.py",
        )
        with self.assertRaisesRegex(ValueError, "fora de C:"):
            web_local.wsl_path(FakePath("C:", "C:/Users/teste/x.html"))

    def test_verificar_valida_argumentos(self):
        script = RAIZ / "pomerado" / "verificar.py"
        r = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(script), "dest", "--route", "sem-barra"],
            capture_output=True, text=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("Rota ou identificador", r.stderr)

    def test_adapter_parseia_sucesso_ferramenta_e_limite_de_uso(self):
        node = os.environ.get("REA_NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node indisponível no ambiente")
        adapter = (RAIZ / "pomerado" / "adapter.mjs").as_uri()
        script = f"""
        import assert from 'node:assert/strict';
        import {{extractCodexMessage, buildOutputItem}} from {json.dumps(adapter)};

        const ok = extractCodexMessage({{
          status: 0,
          stdout: JSON.stringify({{type: 'item.completed', item: {{type: 'agent_message', text: '```json\\n{{"call":"dom_read","args":{{"sel":"h3"}}}}\\n```'}}}})
        }});
        assert.deepEqual(ok, {{call: 'dom_read', args: {{sel: 'h3'}}}});
        const fc = buildOutputItem(ok, [{{name: 'dom_read'}}]);
        assert.equal(fc.type, 'function_call');
        assert.equal(fc.name, 'dom_read');

        const ans = buildOutputItem({{answer: {{titulo: 'Ok', etapas: ['A']}}}}, []);
        assert.equal(ans.type, 'message');
        assert.equal(JSON.parse(ans.content[0].text).titulo, 'Ok');

        assert.throws(
          () => extractCodexMessage({{
            status: 1,
            stdout: JSON.stringify({{type: 'error', message: "You've hit your usage limit. Try again at 7:01 PM."}})
          }}),
          /Limite de uso do Codex atingido:.*usage limit/
        );
        console.log('ADAPTER_UNIT_OK');
        """
        r = subprocess.run(
            [node, "--input-type=module", "-e", script],
            capture_output=True, text=True, encoding="utf-8", timeout=20,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ADAPTER_UNIT_OK", r.stdout)
