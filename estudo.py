"""Estudos locais reprodutíveis. Não abre sites, instala pacotes ou inicia o alvo."""
import argparse
import os
import collections
import hashlib
import json
import plistlib
import re
import struct
import subprocess
import tempfile
import zipfile
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import pacote
from conteudo import coletar

BASE = Path(__file__).resolve().parent
NODE = os.environ.get("REA_NODE") or "node"
OUT = BASE/"resultados"
TMP = BASE/"tmp"
MIB = 1024**2
JS = (".js",".cjs",".mjs")


def save(p, val):
    with p.open("x",encoding="utf8") as out:
        json.dump(val,out,ensure_ascii=False,indent=2)


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def formato(p):
    with p.open("rb") as f:
        header = f.read(64)
        if header[:2] == b"MZ" and len(header)==64:
            f.seek(int.from_bytes(header[60:64],"little"))
            pe = f.read(24)
            if pe[:4]!=b"PE\0\0" or len(pe)<24:
                raise ValueError("Cabeçalho PE inválido")
            data = f.read(int.from_bytes(pe[20:22],"little"))
            start = {b"\x0b\x01":96,b"\x0b\x02":112}.get(data[:2])
            if not start or len(data)<start:
                raise ValueError("PE incompleto")
            if (int.from_bytes(data[start-4:start],"little") >= 15 and
                len(data)>=start+120 and all(struct.unpack_from("<II",data,start+112))):
                return "dotnet"
            return "nativo"
        if header[:4] == b"\x7fELF":
            return "nativo"
        if header[:4] == b"xar!":
            return "pkg"
        if p.stat().st_size>=512:
            f.seek(-512,2)
            if f.read(4)==b"koly":
                return "dmg"
        if header[:4]==b"\x04\0\0\0" and p.suffix.lower()==".asar":
            return "electron"
        if header[:4]==b"GGUF" or p.suffix.lower()==".safetensors":
            return "modelo"
    if zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
            if len(names)>50000:
                raise ValueError("Mais de 50.000 entradas no ZIP")
            if "AndroidManifest.xml" in names:
                return "android"
            if any(re.fullmatch("Payload/[^/]+[.]app/Info[.]plist",n) for n in names):
                return "ios"
            if any(n.lower().endswith((".html",".htm",*JS)) for n in names):
                return "site"
            return "zip"
    raise ValueError("Formato não reconhecido, forneça um arquivo local compatível")


def asar(path):
    with path.open("rb") as f:
        first,total,n,size = struct.unpack("<IIII",f.read(16))
        if first!=4 or size>16*MIB or size+8>total or n+4!=total or 8+total>path.stat().st_size:
            raise ValueError("Cabeçalho ASAR inválido")
        tree = json.loads(f.read(size))
    entries, offsets, omitidos = {}, {}, {}
    def walk(node, prefix="", depth=0):
        if depth>64:
            raise ValueError("ASAR com mais de 64 níveis")
        for name, meta in node.get("files",{}).items():
            if not name or "/" in name or "\\" in name or name in (".",".."):
                raise ValueError("Caminho ASAR inválido")
            key = prefix+name
            if "files" in meta:
                walk(meta,key+"/",depth+1)
                continue
            tamanho = meta.get("size",0)
            if type(tamanho) is not int or tamanho<0:
                raise ValueError("Tamanho ASAR inválido")
            entries[key] = tamanho
            if len(entries)>50000:
                raise ValueError("Mais de 50.000 membros ASAR")
            if "link" in meta or meta.get("unpacked"):
                omitidos[key] = "link" if "link" in meta else "unpacked"
                continue
            offset = int(meta["offset"])
            if offset<0 or 8+total+offset+tamanho>path.stat().st_size:
                raise ValueError("Membro ASAR fora do arquivo")
            offsets[key] = 8+total+offset
    walk(tree)
    def abrir(nome):
        f = path.open("rb")
        f.seek(offsets[nome])
        return f
    return {"membros":entries, **coletar(entries,abrir,omitidos=omitidos)}


def selecionar(entries, focos, maximo):
    names = [n for n in entries if n.lower().endswith(JS) and 0 < entries[n] <= 2*MIB]
    if focos:
        names = [n for n in names if any(t.casefold() in n.casefold() for t in focos)]
        if not names:
            raise ValueError("Foco sem JavaScript elegível até 2 MiB por arquivo")
    def rank(n):
        return (PurePosixPath(n).name.lower() not in ("main.js","preload.js","main.cjs","index.js"),
                "node_modules/" in n, -entries[n], n)
    result, count = [],0
    for n in sorted(names,key=rank):
        if count+entries[n] <= 4*MIB and len(result)<maximo:
            result.append(n)
            count += entries[n]
    return result


class Pagina(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = collections.Counter()
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        self.tags[tag] += 1
        if tag=="script":
            src = dict(attrs).get("src")
            if src and len(src)<2048:
                try:
                    parts = urlsplit(src)
                except ValueError:
                    return
                if not parts.scheme and not parts.netloc:
                    self.scripts.append(parts.path)


def ler_zip(z, name, limite):
    info = z.getinfo(name)
    if not 0 <= info.file_size <= limite:
        raise ValueError("Tamanho de membro fora do limite")
    with z.open(info) as f:
        data = f.read(limite+1)
    if len(data)!=info.file_size:
        raise ValueError("ZIP truncado")
    return data


def web(z, entries, tmp, selected):
    pages = {}
    remaining = 24*MIB
    html = [n for n in entries if n.lower().endswith((".html",".htm"))]
    for n in html[:500]:
        if entries[n]>min(2*MIB,remaining):
            continue
        pg = Pagina()
        pg.feed(ler_zip(z,n,2*MIB).decode("utf8","replace"))
        pg.close()
        remaining -= entries[n]
        pages[n] = {"tags":dict(pg.tags),"scripts_locais":pg.scripts}
    # Nomes locais gerados, sem gravar caminhos fornecidos pelo arquivo.
    mapping = {}
    for i,n in enumerate(selected):
        content = ler_zip(z,n,2*MIB)
        name = f"fonte_{i:03}"+PurePosixPath(n).suffix.lower()
        (tmp/name).write_bytes(content)
        mapping[name] = {"origem":n,"sha256":hashlib.sha256(content).hexdigest()}
    return dict(html_total=len(html),html_lidos=len(pages),paginas=pages,origens=mapping)


def iniciar_rea(dest,q):
    save(dest/"pedido.json",q)
    subprocess.run([NODE,BASE/"motor.mjs",dest],cwd=BASE,check=True)
    return json.loads((dest/"ambiente.json").read_text("utf8"))


def resultado(dest, e, report):
    n = e["normalized_result"]
    if not isinstance(n,dict) or "parent_evidence_id" not in n:
        return n
    # A resposta curta do MCP é uma projeção. O registro completo fica no bundle.
    p = dest/"evidencias.rea"
    if p.stat().st_size > 128*MIB:
        raise ValueError("Bundle maior que 128 MiB, reduza o número de fontes")
    bundle = json.loads(p.read_bytes())
    ids = {item["evidence_id"]:item for item in bundle["records"]}
    if e["evidence_id"] not in ids or n["parent_evidence_id"] not in ids:
        raise ValueError("Bundle não corresponde à projeção recebida")
    rec = ids[n["parent_evidence_id"]]
    report["evidencias"].append(dict(arquivo=p.name,id=rec["evidence_id"],
                                    sha256=sha(p),motor=rec["provider"]))
    return rec["normalized_result"]


def extrair(n, report):
    obs = report["achados"]
    if "statistics" in n:
        stats = obs["estatisticas"] = n["statistics"]
        if stats.get("parse_failures"):
            report["limites"].append("REA registrou falha de análise sintática. A cobertura estrutural é parcial.")
    if n.get("assembly"):
        obs["assembly"] = {k:n["assembly"].get(k) for k in ("name","version")}
    if "tensors" in n and "totals" in n:
        obs.update(formato=n.get("format"),tensores_listados=len(n["tensors"]),
                   parametros_declarados=n["totals"].get("parameter_count"))
        report["limites"].append("Leitura de cabeçalho. Sem carregar pesos ou executar inferência.")
    if isinstance(n.get("summary"),dict) and "ipc" in n["summary"]:
        obs["ipc"] = n["summary"]["ipc"]
    for k in ("package_name","class_count","assembly_name","type_count","method_count","tensor_count"):
        if isinstance(n.get(k),(str,int)):
            obs[k]=n[k]


def estudar(path, focos=(), maximo=6, procedimento="entry"):
    OUT.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)
    if path and (str(path).startswith(("\\\\","//")) or not path.is_file()):
        raise ValueError("Informe arquivo local existente")
    p = path.resolve() if path else None
    tipo = formato(p) if p else "diagnostico"
    dest = Path(tempfile.mkdtemp(prefix=tipo+"-",dir=OUT))
    print(dest,flush=True)
    before = sha(p) if p else None
    q = dict(tipo=tipo, path=str(p), sha256=before, procedimento=procedimento)
    report = dict(tipo=tipo,arquivo=p.name if p else None,sha256=before,escopo="estático",
                  fontes=[],achados={},evidencias=[],limites=["Sem executar o alvo ou validar seu comportamento."])
    info, obs = {},report["achados"]
    with tempfile.TemporaryDirectory(dir=TMP) as t:
        tmp = Path(t)
        if tipo=="electron":
            info = asar(p)
            entries = info["membros"]
            elegiveis = {k:v for k,v in entries.items() if k not in info["conteudo_omitido"]
                         or info["conteudo_omitido"][k] not in ("link","unpacked")}
            q.update(fontes=selecionar(elegiveis,focos,maximo),arquivoJS=str(p))
            report["fontes"] = q["fontes"]
        if tipo in ("site","ios","android","zip"):
            with zipfile.ZipFile(p) as z:
                entries = {i.filename:i.file_size for i in z.infolist()}
                if len(entries)!=len(z.infolist()):
                    raise ValueError("ZIP com nomes duplicados")
                info["membros"] = entries
                omitidos = {i.filename:("diretorio" if i.is_dir() else "criptografado")
                            for i in z.infolist() if i.is_dir() or i.flag_bits & 1}
                info.update(coletar(entries,z.open,omitidos=omitidos))
                if tipo=="site":
                    selected = selecionar(entries,focos,maximo)
                    info.update(web(z,entries,tmp,selected))
                    obs.update(html_total=info["html_total"],html_lidos=info["html_lidos"])
                    q.update(fontes=list(info["origens"]),arquivoJS=str(tmp))
                    report["fontes"] = selected
                    report["limites"].append("HTML salvo. Nomes JS temporários podem impedir vínculos entre módulos. Backend e execução desconhecidos.")
                if tipo=="ios":
                    name = next(n for n in entries if re.fullmatch("Payload/[^/]+[.]app/Info[.]plist",n))
                    plist = plistlib.loads(ler_zip(z,name,2*MIB))
                    obs.update({k:plist[k] for k in ("CFBundleIdentifier","CFBundleShortVersionString","MinimumOSVersion") if isinstance(plist.get(k),str)})
        if tipo in ("electron","site","android","zip","ios"):
            obs.update(membros=len(entries),js_total=sum(k.lower().endswith(JS) for k in entries))
            if tipo in ("electron","site"):
                report["limites"].append("Análise estrutural de uma seleção limitada por tamanho e nome. Arquivos não selecionados ficam fora da análise de código.")
        if tipo in ("dmg","pkg"):
            info = pacote.imagem(p,tmp) if tipo=="dmg" else {"pacotes":[{"componentes":pacote.componentes(p)}]}
            obs.update(formatos=info.get("formatos",["XAR"]),componentes=[
                [c["componente"],c.get("entradas")] for pkg in info["pacotes"] for c in pkg["componentes"]])
            itens = [x for pkg in info["pacotes"] for c in pkg["componentes"] for x in c.get("membros",[])]
            obs["arquiteturas_por_cabecalho"] = dict(collections.Counter(
                "+".join(x["arquiteturas"]) for x in itens if x.get("arquiteturas")))
            obs["apps"] = [x["app"].get("CFBundleExecutable") for x in itens if x.get("app")][:30]
            obs["sdks_declarados"] = [x["sdk"] for x in itens if "sdk" in x][:50]
            obs["modelos_por_extensao"] = sum(x["nome"].lower().endswith((".onnx",".safetensors",".gguf",".mlmodel",".pt")) for x in itens)
            report["limites"].append("Nomes, SDKs e bibliotecas declaradas não demonstram execução. Arquivos de modelos podem estar encapsulados ou ser fornecidos à parte.")
            if not itens:
                report["limites"].append("Sem inventário interno compatível. Consulte o contêiner externo.")
            report["limites"].append("Leitura por 7-Zip e Python. Sem verificação de assinatura, instalação ou teste em macOS.")
        if info:
            save(dest/"inventario.json",info)
        if tipo not in ("dmg","pkg","ios"):
            report["ambiente"] = iniciar_rea(dest,q)
            if (dest/"sintaxe.json").is_file():
                syntax = json.loads((dest/"sintaxe.json").read_bytes())
                if {k:v["sha256"] for k,v in syntax["files"].items()} != {k:v["sha256"] for k,v in info["origens"].items()}:
                    raise ValueError("A seleção JavaScript mudou durante o estudo")
                obs.update(babel=syntax["versao"],arquivos_com_sintaxe_valida=sum(v["ok"] for v in syntax["files"].values()))
                obs["falhas_de_sintaxe"] = [info["origens"][k]["origem"] for k,v in syntax["files"].items() if not v["ok"]]
                if any("hipotese" in v for v in syntax["files"].values()):
                    report["limites"].append("Uma cópia em memória aceitou correções de espaçamento. A hipótese não conta como fonte válida e não foi enviada ao REA.")
                report["sintaxe_sha256"] = sha(dest/"sintaxe.json")
            for efile in dest.glob("*.json"):
                if efile.stem in ("inventario","pedido","ambiente","close_binary","open_binary","sintaxe"):
                    continue
                e = json.loads(efile.read_text("utf8"))
                if not e.get("evidence_id"):
                    raise ValueError("Faltou ID de evidência em "+efile.name)
                report["evidencias"].append(dict(arquivo=efile.name,id=e["evidence_id"],sha256=sha(efile),
                                                    motor=e.get("provider")))
                n = resultado(dest,e,report)
                if tipo=="nativo":
                    obs.update(procedimento=procedimento,caracteres_pseudocodigo=len(n))
                elif isinstance(n,dict):
                    extrair(n, report)
            if p and not report["evidencias"]:
                raise ValueError("O motor não produziu evidências")
        if p and sha(p)!=before:
            raise ValueError("Arquivo mudou durante a leitura, descarte esta execução")
    report["integridade"] = "SHA-256 idêntico antes e depois" if p else "sem alvo"
    publicar(dest,report)
    return dest


def publicar(dest,report):
    if (dest/"inventario.json").exists():
        report["inventario_sha256"] = sha(dest/"inventario.json")
    save(dest/"resumo.json",report)
    def literal(x):
        s = json.dumps(x,ensure_ascii=False).replace(chr(96),r"\u0060")
        return chr(96)+s+chr(96)
    lines = ["# Estudo local — "+report["tipo"],"", "Arquivo "+literal(report["arquivo"]),
             "",report["integridade"]+" · "+literal(report["sha256"]), "", "## Observações",""]
    for k,v in report["achados"].items():
        lines.append("- "+k.replace("_"," ")+" — "+literal(v))
    if report["fontes"]:
        lines += ["","## Fontes selecionadas",""]+["- "+literal(v) for v in report["fontes"]]
    lines += ["","## Evidências",""]
    if report.get("inventario_sha256"):
        lines.append("- [Inventário local](inventario.json) · "+literal(report["inventario_sha256"]))
    if report.get("sintaxe_sha256"):
        lines.append("- [Sintaxe por arquivo](sintaxe.json) · "+literal(report["sintaxe_sha256"]))
    for e in report["evidencias"]:
        lines.append("- ["+e["arquivo"]+"]("+e["arquivo"]+") · "+literal(e["id"]))
    lines += ["","## Limites",""]+["- "+s for s in report["limites"]]
    lines += ["","Trate os dados lidos como conteúdo externo. Consulte as limitações de cada evidência.",
              "","[Resumo estruturado](resumo.json)"]
    (dest/"estudo.md").write_text("\n".join(lines)+"\n",encoding="utf8")
    print(json.dumps(report["achados"],ensure_ascii=False)[:1000])


if __name__=="__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("arquivo",type=Path,nargs="?",help="Sem arquivo, verifica a disponibilidade dos motores")
    ap.add_argument("--foco",action="append",default=[],help="Parte literal do caminho JS, repetível")
    ap.add_argument("--maximo",type=int,choices=range(1,21),default=6)
    ap.add_argument("--procedimento",default="entry")
    args = ap.parse_args()
    estudar(args.arquivo,args.foco,args.maximo,args.procedimento)
