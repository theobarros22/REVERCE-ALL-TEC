"""Lê uma tabela delimitada em um literal JS conhecido, sem executar a página."""
import argparse
import json
from pathlib import Path
import re


def extract(source, name, columns):
    if not re.fullmatch(r"[a-zA-Z_$][a-zA-Z0-9_$]*", name):
        raise ValueError("Identificador inválido")
    if not columns or len(set(columns)) != len(columns):
        raise ValueError("Colunas inválidas")
    pattern = rf"(?<![\w$]){re.escape(name)}\s*=\s*`"
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise ValueError("Atribuição ausente ou ambígua")
    start = matches[0].end()
    end = source.find(chr(96), start)
    block = source[start:end]
    if end < 0 or "${" in block or chr(92) in block:
        raise ValueError("Literal incompleto, interpolado ou com escapes")
    rows = [line.split("|") for line in block.strip().splitlines()]
    if not rows or any(len(row) != len(columns) for row in rows):
        raise ValueError("Tabela vazia ou com largura inconsistente")
    return [dict(zip(columns, row)) for row in rows]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("js", type=Path)
    parser.add_argument("nome")
    parser.add_argument("colunas", nargs="+")
    args = parser.parse_args()
    data = extract(args.js.read_text("utf8"), args.nome, args.colunas)
    print(json.dumps(data, ensure_ascii=False, indent=2))
