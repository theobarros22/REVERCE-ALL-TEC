"""Ensaio real MCP stdio sobre as duas amostras públicas do GhidraMCP fixado.

Importa arquivos no Ghidra; não executa os binários. Saída contém apenas métricas.
"""
import asyncio
import hashlib
import json
import os
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ghidra_mcp_leitura import FERRAMENTAS


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


async def validar(binary):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    expected = sha(binary)
    temp = ROOT / "tmp"
    temp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
               TEMP=str(temp), TMP=str(temp))
    params = StdioServerParameters(
        command=sys.executable,
        args=["-B", "-X", "utf8", str(ROOT / "ghidra_mcp_leitura.py"),
              "--binary", str(binary), "--sha256", expected,
              "--ghidra-install-dir", env["GHIDRA_INSTALL_DIR"],
              "--extension-jar", env["GHIDRA_MCP_EXTENSION_JAR"]],
        env=env,
    )
    log = ROOT / "tmp" / ("mcp-" + binary.suffix[1:] + ".stderr.log")
    with log.open("w", encoding="utf-8") as err:
        async with stdio_client(params, errlog=err) as (reader, writer):
            async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=180)) as s:
                await s.initialize()
                tools = {t.name for t in (await s.list_tools()).tools}
                assert tools == FERRAMENTAS, tools

                async def call(tool, **args):
                    r = await s.call_tool(tool, args)
                    assert not r.isError, (tool, r.content)
                    return r.structuredContent or json.loads(r.content[0].text)

                info = await call("get_program_info")
                assert info["sha256"].lower() == expected
                functions = await call("list_functions", filter="numbers")
                assert {"add_numbers", "mul_numbers"} <= {f["name"] for f in functions["items"]}
                add = await call("decompile_function", name="add_numbers")
                assert "+" in add["code"]
                comp = await call("decompile_function", name="compute")
                calls = await call("get_function_calls", address=comp["function"]["address"])
                assert {"add_numbers", "mul_numbers"} <= {f["name"] for f in calls["callees"]["items"]}
                memory = await call("read_memory", address=add["function"]["address"], length=8)
                assert memory["hex"]
                denied = await s.call_tool("rename_function", {"old_name": "add_numbers", "new_name": "changed"})
                assert denied.isError
                after = await call("get_function_by_address", address=add["function"]["address"])
                assert after["name"] == "add_numbers"
    assert sha(binary) == expected, "O arquivo de entrada mudou."
    return {
        "amostra": binary.name, "sha256": expected, "formato": info["executable_format"],
        "funcoes": info["function_count"], "ferramentas_leitura": len(tools),
        "decompilacao": "ok", "grafo_chamadas": "ok", "memoria": "ok",
        "rename_function": "recusada", "entrada_preservada": True,
    }


async def main():
    results = []
    fixtures = ROOT / "tools" / "GhidraMCP" / "tests" / "fixtures"
    for name in ("sample_x86_64.exe", "sample_x86_64.elf"):
        results.append(await validar(fixtures / name))
    print(json.dumps({"resultados": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
