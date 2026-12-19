"""Compara dois diretórios de estudo. Não exige repetir a análise nem abrir os originais."""
import argparse
import collections
import json
import sys
from pathlib import Path

from estudo import ESQUEMA_CLI, ErroCLI, sha


def _validar_estado_e_manifesto(d):
    estado_path = d/"estado.json"
    if not estado_path.is_file():
        return "legado"
    try:
        estado = json.loads(estado_path.read_text("utf8"))
    except (OSError, ValueError) as exc:
        raise ErroCLI("Arquivo estado.json inválido", codigo=4, fase="integridade",
                      correcao="Refaça o estudo em pasta nova antes de comparar.") from exc
    if estado.get("status") != "concluido":
        fase = estado.get("fase", "desconhecida")
        raise ErroCLI(f"Estudo incompleto ({estado.get('status')}) na fase '{fase}'",
                      codigo=4, fase="integridade",
                      correcao="Conclua o estudo antes de comparar ou use --somente-inventario para ZIP comum.")
    resumo_path = d/"resumo.json"
    if not resumo_path.is_file():
        raise ErroCLI("Pasta de estudo incompleta: resumo.json ausente", codigo=4, fase="integridade",
                      correcao="Refaça o estudo até a conclusão.")
    if estado.get("resumo_sha256") and sha(resumo_path) != estado["resumo_sha256"]:
        raise ErroCLI("Resumo divergente do estado final", codigo=4, fase="integridade",
                      correcao="Descarte a pasta alterada e repita o estudo.")
    md_path = d/"estudo.md"
    if estado.get("estudo_md_sha256") and (not md_path.is_file() or sha(md_path) != estado["estudo_md_sha256"]):
        raise ErroCLI("Relatório estudo.md ausente ou divergente", codigo=4, fase="integridade",
                      correcao="Descarte a pasta alterada e repita o estudo.")
    man_path = d/"manifesto.json"
    if estado.get("manifesto_sha256"):
        if not man_path.is_file() or sha(man_path) != estado["manifesto_sha256"]:
            raise ErroCLI("Manifesto ausente ou divergente", codigo=4, fase="integridade",
                          correcao="Descarte a pasta alterada e repita o estudo.")
        try:
            man = json.loads(man_path.read_text("utf8"))
        except (OSError, ValueError) as exc:
            raise ErroCLI("Arquivo manifesto.json inválido", codigo=4, fase="integridade",
                          correcao="Refaça o estudo em pasta nova.") from exc
        for nome_arq, esperado in man.get("saidas_sha256", {}).items():
            alvo = d/nome_arq
            if alvo.resolve().parent != d.resolve() or not alvo.is_file() or sha(alvo) != esperado:
                raise ErroCLI(f"Saída '{nome_arq}' ausente ou divergente do manifesto", codigo=4, fase="integridade",
                              correcao="Descarte a cópia alterada e repita o estudo.")
    return "novo"


def _normalizar_inventario(info):
    members = dict(info.get("membros", {}))
    hashes = dict(info.get("conteudo", {}))
    omitidos = dict(info.get("conteudo_omitido", {}))
    tem_metadado_omissao = "conteudo_omitido" in info
    def registrar(nome, tamanho, valor=None):
        if nome in members:
            raise ErroCLI("Identificador de membro duplicado: "+nome, codigo=4, fase="integridade",
                          correcao="Corrija o inventário duplicado antes de comparar.")
        members[nome] = tamanho
        if valor is not None:
            hashes[nome] = valor
    for item in info.get("itens", []):
        registrar(item["nome"], item["bytes"], item.get("sha256"))
    for pkg in info.get("pacotes", []):
        prefix = pkg["nome"]+"::" if pkg.get("nome") else ""
        if pkg.get("nome") and pkg.get("sha256"):
            if pkg["nome"] not in members:
                raise ErroCLI("Pacote ausente do inventário DMG", codigo=4, fase="integridade",
                              correcao="Refaça a leitura do DMG.")
            hashes[pkg["nome"]] = pkg["sha256"]
        for c in pkg["componentes"]:
            nome = prefix+c["componente"]
            registrar(nome, c["bytes"], c["sha256"])
            for item in c.get("membros", []):
                registrar(nome+"::"+item["nome"], item["bytes"], item.get("sha256"))
    for v in info.get("origens", {}).values():
        nome, valor = v["origem"], v["sha256"]
        if nome in hashes and hashes[nome] != valor:
            raise ErroCLI("Hashes de conteúdo contraditórios", codigo=4, fase="integridade",
                          correcao="Descarte o inventário inconsistente e refaça o estudo.")
        hashes[nome] = valor
    if hashes.keys() - members.keys():
        raise ErroCLI("Hash de membro ausente do inventário", codigo=4, fase="integridade",
                      correcao="Refaça o estudo para restaurar a consistência do inventário.")
    return members, hashes, omitidos, tem_metadado_omissao


def _carregar_com_metadados(d):
    d = Path(d)
    if not d.is_dir():
        raise ErroCLI("Pasta de estudo não encontrada", codigo=2, fase="entrada",
                      correcao="Informe um diretório de estudo existente.")
    origem = _validar_estado_e_manifesto(d)
    resumo_path = d/"resumo.json"
    if not resumo_path.is_file():
        raise ErroCLI("Pasta de estudo incompleta: resumo.json ausente", codigo=4, fase="integridade",
                      correcao="Conclua o estudo até o fim antes de comparar; para ZIP comum sem REA, use --somente-inventario.")
    try:
        r = json.loads(resumo_path.read_text("utf8"))
    except (OSError, ValueError) as exc:
        raise ErroCLI("Arquivo resumo.json inválido", codigo=4, fase="integridade",
                      correcao="Refaça o estudo em pasta nova antes de comparar.") from exc
    inv = d/"inventario.json"
    if r.get("inventario_sha256") and (not inv.is_file() or sha(inv) != r["inventario_sha256"]):
        raise ErroCLI("Inventário divergente", codigo=4, fase="integridade",
                      correcao="Descarte a pasta alterada e refaça o estudo.")
    if r.get("sintaxe_sha256") and (not (d/"sintaxe.json").is_file() or sha(d/"sintaxe.json") != r["sintaxe_sha256"]):
        raise ErroCLI("Registro de sintaxe divergente", codigo=4, fase="integridade",
                      correcao="Descarte a pasta alterada e refaça o estudo.")
    for item in r.get("evidencias", []):
        p = d/item["arquivo"]
        if p.resolve().parent != d.resolve() or not p.is_file() or sha(p) != item["sha256"]:
            raise ErroCLI("Evidência ausente ou modificada", codigo=4, fase="integridade",
                          correcao="Descarte a pasta alterada e refaça o estudo.")
    info = json.loads(inv.read_text("utf8")) if inv.exists() else {}
    members, hashes, omitidos, tem_metadado_omissao = _normalizar_inventario(info)
    return r, members, hashes, omitidos, tem_metadado_omissao, origem


def carregar(d):
    r, members, hashes, _, _, _ = _carregar_com_metadados(d)
    return r, members, hashes


def _cobertura(x, y, comuns, om_a, om_b, has_om_a, has_om_b, alterados_conteudo):
    dirs_a = {k for k, v in om_a.items() if v == "diretorio"}
    dirs_b = {k for k, v in om_b.items() if v == "diretorio"}
    chaves_comuns = x.keys() & y.keys()
    diretorios_comuns = sorted(k for k in chaves_comuns if k in dirs_a or k in dirs_b)
    regulares_comuns = sorted(k for k in chaves_comuns if k not in dirs_a and k not in dirs_b)
    comparados_regulares = sorted(k for k in comuns if k in regulares_comuns)
    sem_hash_regulares = sorted(set(regulares_comuns) - set(comparados_regulares))
    denom = len(regulares_comuns)
    legado_sem_omissao = (not has_om_a or not has_om_b) and bool(sem_hash_regulares)

    if denom == 0:
        estado = "nao_aplicavel"
        taxa = "nao_aplicavel"
    elif legado_sem_omissao:
        estado = "desconhecida"
        taxa = "desconhecida"
    elif len(comparados_regulares) == denom:
        estado = "completa"
        taxa = f"{len(comparados_regulares)}/{denom}"
    else:
        estado = "parcial"
        taxa = f"{len(comparados_regulares)}/{denom}"

    bytes_info = {
        "anterior_total": sum(sz for k, sz in x.items() if k not in dirs_a),
        "anterior_comparados": sum(x[k] for k in comparados_regulares),
        "atual_total": sum(sz for k, sz in y.items() if k not in dirs_b),
        "atual_comparados": sum(y[k] for k in comparados_regulares),
    }
    omitidos_por_motivo = {
        "anterior": dict(collections.Counter(om_a.values())),
        "atual": dict(collections.Counter(om_b.values())),
    }
    if estado == "nao_aplicavel":
        resumo = "Nenhum arquivo regular em comum para comparar conteúdo."
    elif estado == "desconhecida":
        resumo = f"Comparei {len(comparados_regulares)} arquivo(s); cobertura desconhecida por falta de registro de omissões em estudo legado."
    else:
        extra_dir = f" ({len(diretorios_comuns)} diretório(s) fora do cálculo)" if diretorios_comuns else ""
        resumo = f"Comparei {taxa} arquivos regulares{extra_dir}; conteúdo diferente em {len(alterados_conteudo)}."
    return {
        "estado": estado,
        "arquivos_comparados": len(comparados_regulares),
        "arquivos_regulares_comuns": denom,
        "taxa_arquivos": taxa,
        "diretorios_comuns": len(diretorios_comuns),
        "totais": {
            "anterior_arquivos": len(x) - len(dirs_a),
            "anterior_diretorios": len(dirs_a),
            "atual_arquivos": len(y) - len(dirs_b),
            "atual_diretorios": len(dirs_b),
        },
        "bytes": bytes_info,
        "omitidos_por_motivo": omitidos_por_motivo,
        "resumo": resumo,
    }


def comparar(esq,dir_):
    a,x,hx,om_a,has_om_a,orig_a = _carregar_com_metadados(esq)
    b,y,hy,om_b,has_om_b,orig_b = _carregar_com_metadados(dir_)
    if a["tipo"]!=b["tipo"] or a["tipo"]=="diagnostico":
        raise ErroCLI("Selecione dois estudos do mesmo formato", codigo=2, fase="comparacao",
                      correcao="Compare duas pastas geradas para o mesmo tipo de arquivo (e não diagnósticos).")
    if a["sha256"]==b["sha256"] and (x!=y or any(hx[k]!=hy[k] for k in hx.keys()&hy.keys())):
        raise ErroCLI("Inventários divergentes para o mesmo arquivo", codigo=4, fase="integridade",
                      correcao="Descarte o estudo inconsistente e refaça a leitura.")
    comuns = hx.keys()&hy.keys()
    conteudo_alterado = {k for k in comuns if hx[k]!=hy[k]}
    return dict(tipo=a["tipo"],
                modos={"anterior": a.get("modo","legado"), "atual": b.get("modo","legado")},
                origem_estudos={"anterior": orig_a, "atual": orig_b},
                originais_iguais=a["sha256"]==b["sha256"],
                original_comparado=True,original_alterado=a["sha256"]!=b["sha256"],
                mesma_selecao=a["fontes"]==b["fontes"],inventario_comparavel=bool(x and y),
                adicionados=sorted(y.keys()-x.keys()),removidos=sorted(x.keys()-y.keys()),
                alterados=sorted(k for k in x.keys()&y.keys() if x[k]!=y[k] or k in conteudo_alterado),
                conteudo_comparado=sorted(comuns),
                conteudo_alterado=sorted(conteudo_alterado),
                sem_hash_comum=sorted((x.keys()&y.keys())-comuns),
                cobertura=_cobertura(x,y,comuns,om_a,om_b,has_om_a,has_om_b,conteudo_alterado),
                limite="SHA-256 do original completo e dos membros registrados nos dois estudos. sem_hash_comum indica cobertura parcial, inclusive em estudos antigos. Nativos, .NET e modelos comparam o arquivo completo, sem localizar funções ou tensores alterados. Nenhum resultado confirma comportamento.")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    em_json = "--json" in argv
    class _Parser(argparse.ArgumentParser):
        def error(self, message):
            if em_json:
                raise ErroCLI(message, codigo=2, fase="entrada",
                              correcao="Informe os dois diretórios de estudo: comparar.py <anterior> <atual> [--json].")
            super().error(message)
    parser = _Parser(description=__doc__)
    parser.add_argument("anterior",type=Path)
    parser.add_argument("atual",type=Path)
    parser.add_argument("--json",action="store_true",help="Emite um único objeto JSON versionado em stdout")
    try:
        args = parser.parse_args(argv)
        diff = comparar(args.anterior,args.atual)
        if args.json:
            print(json.dumps({"esquema": ESQUEMA_CLI, "ok": True, "codigo": 0, "comando": "comparar",
                              "estado": "concluido", "resultado": diff}, ensure_ascii=False))
        else:
            print(json.dumps(diff,ensure_ascii=False,indent=2))
        return 0
    except ErroCLI as exc:
        if em_json:
            print(json.dumps({"esquema": ESQUEMA_CLI, "ok": False, "codigo": exc.codigo, "comando": "comparar",
                              "estado": "erro", "erro": {"fase": exc.fase, "mensagem": str(exc),
                                                         "correcao": exc.correcao}}, ensure_ascii=False))
            return exc.codigo
        print(f"Erro [{exc.fase}]: {exc}. {exc.correcao}", file=sys.stderr)
        return 1
    except Exception as exc:
        if em_json:
            print(json.dumps({"esquema": ESQUEMA_CLI, "ok": False, "codigo": 1, "comando": "comparar",
                              "estado": "erro", "erro": {"fase": "comparacao", "mensagem": f"Falha interna ({type(exc).__name__})",
                                                         "correcao": "Confira as pastas informadas e repita o comando."}}, ensure_ascii=False))
            return 1
        print(f"Erro [comparacao]: Falha interna ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
