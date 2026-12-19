"""Testes do adaptador opcional; execute com o Python do ambiente GhidraMCP."""
import asyncio
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_RAIZ = str(Path(__file__).resolve().parent.parent)
if _RAIZ not in sys.path:
    sys.path.insert(0, _RAIZ)

from ghidra_mcp.backend import BackendError
from mcp.server.fastmcp.exceptions import ToolError

from ghidra_mcp_leitura import BackendLeitura, FERRAMENTAS, criar_servidor, url_local

HASH = "a" * 64


def dados(result):
    return result[1] if isinstance(result, tuple) else json.loads(result[0].text)


class BackendSimulado:
    def __init__(self):
        self.hash = HASH
        self.calls = []
        self.health_result = {"status": "ok", "version": "2.0.0"}
        self.trocar = False

    def health(self):
        return self.health_result

    def get(self, endpoint):
        assert endpoint == "program_info"
        return {"name": "sintetico", "sha256": self.hash}

    def request(self, method, endpoint, params):
        self.calls.append((method, endpoint, params))
        if self.trocar:
            self.hash = "b" * 64
        return self.get("program_info") if endpoint == "program_info" else {"items": []}


class GhidraMCPLeitura(unittest.TestCase):
    def test_url_recusa_acesso_externo_e_credenciais(self):
        self.assertEqual(url_local("http://127.0.0.1:8080"), "http://127.0.0.1:8080/")
        for u in ("https://127.0.0.1:8080/", "http://localhost:8080/", "http://[::1]:8080/",
                  "http://192.168.0.1:8080/", "http://127.0.0.1.evil:8080/",
                  "http://x:y@127.0.0.1:8080/", "http://127.0.0.1:8080/path",
                  "http://127.0.0.1:8080/?x=1", "http://127.0.0.1:8080/#x",
                  "http://127.0.0.1:0/", "http://127.0.0.1:99999/", "http://127.0.0.1/"):
            with self.subTest(url=u), self.assertRaises(ValueError):
                url_local(u)

    def test_backend_recusa_post_e_endpoint_desconhecido_sem_encaminhar(self):
        b = BackendSimulado()
        leitura = BackendLeitura(b, HASH)
        for method, endpoint in (("POST", "renameFunction"), ("GET", "future_write")):
            with self.assertRaisesRegex(BackendError, "READ_ONLY"):
                leitura.request(method, endpoint)
        self.assertEqual(b.calls, [])

    def test_hash_invalido_e_programa_trocado(self):
        b = BackendSimulado()
        with self.assertRaises(ValueError):
            BackendLeitura(b, "nao-e-hash")
        leitura = BackendLeitura(b, HASH)
        b.hash = "b" * 64
        with self.assertRaisesRegex(BackendError, "TARGET_CHANGED"):
            leitura.request("GET", "functions")
        self.assertEqual(b.calls, [])
        b.hash, b.trocar = HASH, True
        with self.assertRaisesRegex(BackendError, "TARGET_CHANGED"):
            leitura.request("GET", "functions")
        self.assertEqual(len(b.calls), 1)  # resultado descartado após troca

    def test_backend_indisponivel_ou_incompativel_recusado(self):
        b = BackendSimulado()
        for health in (None, {}, {"status": "ok", "version": "1.0"}, {"status": "starting", "version": "2.0.0"}):
            b.health_result = health
            with self.subTest(health=health), self.assertRaises(RuntimeError):
                asyncio.run(criar_servidor(b, HASH))

    def test_ferramentas_de_escrita_e_futuras_nao_sao_expostas(self):
        from ghidra_mcp.server import create_server

        def com_futura(*args, **kwargs):
            server = create_server(*args, **kwargs)

            @server.tool()
            def future_write() -> str:
                raise AssertionError("Não deve ser executada")

            return server

        async def ensaio():
            b = BackendSimulado()
            with patch("ghidra_mcp.server.create_server", side_effect=com_futura):
                server = await criar_servidor(b, HASH)
            self.assertEqual({t.name for t in await server.list_tools()}, FERRAMENTAS)
            self.assertEqual(dados(await server.call_tool("list_functions", {})), {"items": []})
            for name, args in (
                    ("rename_function", {"old_name": "a", "new_name": "b"}),
                    ("set_decompiler_comment", {"address": "0x1", "comment": "teste"}),
                    ("future_write", {})):
                with self.subTest(tool=name), self.assertRaises(ToolError):
                    await server.call_tool(name, args)
            self.assertEqual([c[0] for c in b.calls], ["GET"])

        asyncio.run(ensaio())


if __name__ == "__main__":
    unittest.main()
