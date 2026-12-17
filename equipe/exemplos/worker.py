# Copyright (c) 2026 THEOBARROS. SPDX-License-Identifier: MIT
"""Demonstrador determinístico. Não é um agente LLM nem usa um alvo original."""
from pathlib import Path
import re
import subprocess
import sys

spec = Path("/input/SPEC.md").read_text("utf8")
valor = re.search(r"(?m)^Valor autorizado: ([0-9]{1,6})$", spec)
if not valor:
    raise ValueError("Contrato sintético não reconhecido; não inferir regra")
numero = int(valor[1])
codigo = f"def resposta():\n    return {numero}\n"
Path("/out/resposta.py").write_text(codigo, encoding="utf8")
Path("/out/teste_resposta.py").write_text(
    f"from resposta import resposta\nassert resposta() == {numero}\n", encoding="utf8")
subprocess.run([sys.executable, "-E", "-S", "-B", "/out/teste_resposta.py"], check=True)
print("Contrato sintético atendido; saída deve passar por revisão externa.")
