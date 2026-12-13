"""Confere a estrutura de expressões pós-fixas em documentos XML locais."""
from pathlib import Path
import sys
from collections import Counter
import xml.etree.ElementTree as ET

def xml(path):
    with Path(path).open("rb") as f:
        b = f.read(8*1024**2+1)
    if len(b)>8*1024**2 or b"\0" in b or b"<!DOCTYPE" in b.upper() or b"<!ENTITY" in b.upper():
        raise ValueError("XML fora dos limites")
    return ET.fromstring(b.decode("utf-8-sig"))

def tag(e):
    return e.tag.split("}")[-1]

if len(sys.argv)<2:
    raise SystemExit("Uso: python expressoes.py arquivo.xml [outro.xml]")
docs = [xml(n) for n in sys.argv[1:]]
print("documentos", Counter(map(tag,docs)))
tokens, stacks, results = Counter(), Counter(), Counter()
for root in docs:
    for parent in root.iter():
        if tag(parent) == "result":
            results[parent.get("action")] += 1
        items = [e for e in parent if tag(e) == "e"]
        if not items:
            continue
        depth = 0
        for term in items:
            kind = term.get("type")
            tokens[kind] += 1
            if kind == "bracket":
                continue
            arity = int(term.get("args", "0"))
            if not 0 <= arity <= depth: raise ValueError("Aridade inválida")
            depth += 1 - arity
        if depth != 1: raise ValueError("Pilha final diferente de 1")
        stacks[tag(parent)] += 1

print("tokens",tokens, "grupos", stacks, "resultados",results)
print("elementos",Counter(tag(x) for doc in docs for x in doc.iter()))
print("atributos",Counter(k for doc in docs for x in doc.iter() for k in x.attrib if k in {"offset","factor","baseunit"}))
