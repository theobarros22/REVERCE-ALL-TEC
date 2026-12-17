"""Compara dois diretórios de estudo. Não exige repetir a análise nem abrir os originais."""
import argparse
import json
from pathlib import Path

from estudo import sha


def carregar(d):
    r = json.loads((d/"resumo.json").read_text("utf8"))
    inv = d/"inventario.json"
    if r.get("inventario_sha256") and (not inv.is_file() or sha(inv)!=r["inventario_sha256"]):
        raise ValueError("Inventário divergente")
    if r.get("sintaxe_sha256") and sha(d/"sintaxe.json") != r["sintaxe_sha256"]:
        raise ValueError("Registro de sintaxe divergente")
    for item in r["evidencias"]:
        p = d/item["arquivo"]
        if p.resolve().parent!=d.resolve() or sha(p)!=item["sha256"]:
            raise ValueError("Evidência ausente ou modificada")
    info = json.loads(inv.read_text("utf8")) if inv.exists() else {}
    members = info.get("membros",{})
    for pkg in info.get("pacotes",[]):
        for c in pkg["componentes"]:
            members[c["componente"]] = c["sha256"]
    return r,members,{v["origem"]:v["sha256"] for v in info.get("origens",{}).values()}


def comparar(esq,dir_):
    a,x,hx = carregar(esq)
    b,y,hy = carregar(dir_)
    if a["tipo"]!=b["tipo"] or a["tipo"]=="diagnostico":
        raise ValueError("Selecione dois estudos do mesmo formato")
    if a["sha256"]==b["sha256"] and (x!=y or any(hx[k]!=hy[k] for k in hx.keys()&hy.keys())):
        raise ValueError("Inventários divergentes para o mesmo arquivo")
    comuns = hx.keys()&hy.keys()
    conteudo_alterado = {k for k in comuns if hx[k]!=hy[k]}
    return dict(tipo=a["tipo"],originais_iguais=a["sha256"]==b["sha256"],
                mesma_selecao=a["fontes"]==b["fontes"],inventario_comparavel=bool(x and y),
                adicionados=sorted(y.keys()-x.keys()),removidos=sorted(x.keys()-y.keys()),
                alterados=sorted(k for k in x.keys()&y.keys() if x[k]!=y[k] or k in conteudo_alterado),
                conteudo_comparado=sorted(comuns),
                conteudo_alterado=sorted(conteudo_alterado),
                sem_hash_comum=sorted((x.keys()&y.keys())-comuns),
                limite="ZIP e ASAR comparam nomes e tamanhos, com SHA-256 adicional nas fontes registradas em ambos os estudos. PKG compara SHA-256 dos payloads. Nenhum resultado confirma comportamento.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("anterior",type=Path)
    parser.add_argument("atual",type=Path)
    args = parser.parse_args()
    print(json.dumps(comparar(args.anterior,args.atual),ensure_ascii=False,indent=2))
