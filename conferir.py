"""Confere hashes e cruza endereços de entrada registrados por dois leitores."""
import csv
import json
from pathlib import Path
import sys
from estudo import sha

def cruzar(pasta, bundle, tabelas):
    arquivos = json.loads((pasta/"hashes.json").read_bytes())["membros"]
    rea = json.loads(bundle.read_bytes())
    saida = {"rea_sha256":sha(bundle),"componentes":{}}
    for h in arquivos.values():
        nome = h["arquivo"]
        arq = (pasta/nome).resolve()
        if arq.parent!=pasta.resolve() or sha(arq)!=h["gravado"]:
            raise ValueError("Amostra divergente")
        refs = [tabelas/(nome+s) for s in (".tsv",".fluxo") if (tabelas/(nome+s)).is_file()]
        if not refs:
            continue
        if not any(x["digest"]["sha256"]==h["gravado"] for x in rea["artifacts"]):
            raise ValueError("Hash ausente do REA")
        candidatos = [r for r in rea["records"] if r.get("locations")
                      and Path(r["locations"][0].get("path","")).resolve()==arq
                      and isinstance(r.get("normalized_result"),dict)
                      and "starts" in r["normalized_result"]]
        if len(candidatos)!=1:
            raise ValueError("Exija um único registro de inícios para o caminho local")
        reg = candidatos[0]
        entradas={int(e["vmaddr"],16) for e in reg["normalized_result"]["starts"]}
        itens=[]
        for tabela in refs:
            with tabela.open(encoding="utf8") as entrada:
                for linha in csv.DictReader(entrada,delimiter="\t"):
                    itens.append(dict(linha,entrada_no_REA=int(linha["entry"],16) in entradas))
        saida["componentes"][nome]=dict(id=reg["evidence_id"],inicios=len(entradas),referencias=itens)
    if not saida["componentes"]:
        raise ValueError("Nenhuma tabela correspondente")
    return saida

if __name__=="__main__":
    print(json.dumps(cruzar(*map(Path,sys.argv[1:])),ensure_ascii=False,indent=2))
