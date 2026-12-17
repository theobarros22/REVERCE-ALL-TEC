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
    members = dict(info.get("membros",{}))
    hashes = dict(info.get("conteudo",{}))
    def registrar(nome, tamanho, valor=None):
        if nome in members:
            raise ValueError("Identificador de membro duplicado: "+nome)
        members[nome] = tamanho
        if valor is not None:
            hashes[nome] = valor
    for item in info.get("itens",[]):
        registrar(item["nome"],item["bytes"],item.get("sha256"))
    for pkg in info.get("pacotes",[]):
        prefix = pkg["nome"]+"::" if pkg.get("nome") else ""
        if pkg.get("nome") and pkg.get("sha256"):
            if pkg["nome"] not in members:
                raise ValueError("Pacote ausente do inventário DMG")
            hashes[pkg["nome"]] = pkg["sha256"]
        for c in pkg["componentes"]:
            nome = prefix+c["componente"]
            registrar(nome,c["bytes"],c["sha256"])
            for item in c.get("membros",[]):
                registrar(nome+"::"+item["nome"],item["bytes"],item.get("sha256"))
    for v in info.get("origens",{}).values():
        nome, valor = v["origem"], v["sha256"]
        if nome in hashes and hashes[nome]!=valor:
            raise ValueError("Hashes de conteúdo contraditórios")
        hashes[nome] = valor
    if hashes.keys()-members.keys():
        raise ValueError("Hash de membro ausente do inventário")
    return r,members,hashes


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
                original_comparado=True,original_alterado=a["sha256"]!=b["sha256"],
                mesma_selecao=a["fontes"]==b["fontes"],inventario_comparavel=bool(x and y),
                adicionados=sorted(y.keys()-x.keys()),removidos=sorted(x.keys()-y.keys()),
                alterados=sorted(k for k in x.keys()&y.keys() if x[k]!=y[k] or k in conteudo_alterado),
                conteudo_comparado=sorted(comuns),
                conteudo_alterado=sorted(conteudo_alterado),
                sem_hash_comum=sorted((x.keys()&y.keys())-comuns),
                limite="SHA-256 do original completo e dos membros registrados nos dois estudos. sem_hash_comum indica cobertura parcial, inclusive em estudos antigos. Nativos, .NET e modelos comparam o arquivo completo, sem localizar funções ou tensores alterados. Nenhum resultado confirma comportamento.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("anterior",type=Path)
    parser.add_argument("atual",type=Path)
    args = parser.parse_args()
    print(json.dumps(comparar(args.anterior,args.atual),ensure_ascii=False,indent=2))
