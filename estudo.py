"""Estudos locais reprodutíveis. Não abre sites, instala pacotes ou inicia o alvo."""
import argparse
import os
import collections
import hashlib
import json
import platform
import plistlib
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import pacote
from conteudo import Orcamento, coletar

BASE = Path(__file__).resolve().parent
NODE = os.environ.get("REA_NODE") or "node"
OUT = BASE/"resultados"
TMP = BASE/"tmp"
MIB = 1024**2
JS = (".js",".cjs",".mjs")
ESQUEMA_CLI = "reverce.cli.v1"
ESQUEMA_ESTADO = "reverce.estado.v1"
ESQUEMA_MANIFESTO = "reverce.manifesto.v1"
ESQUEMA_EXPORTACAO = "reverce.exportacao.v1"
TIMEOUT_PADRAO_S = 300.0
MAX_SAIDA_EXTERNA = 2 * MIB
_CAMPOS_NUMERICOS_EXPORT = (
    "membros", "arquivos_regulares", "diretorios", "hashes_calculados",
    "bytes_regulares", "js_total", "html_total", "html_lidos",
    "arquivos_com_sintaxe_valida", "modelos_por_extensao",
    "tensores_listados", "class_count", "type_count", "method_count", "tensor_count",
)


class ErroCLI(ValueError):
    def __init__(self, mensagem, codigo=2, fase="entrada", correcao=None):
        super().__init__(mensagem)
        self.codigo = codigo
        self.fase = fase
        self.correcao = correcao or "Revise os argumentos e tente novamente."


def _rea_root():
    return Path(os.environ.get("REA_ROOT") or (BASE/"node_modules"/"rea-agents")).resolve()


def _agora_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _revisao_lab():
    head = BASE/".git"/"HEAD"
    if not head.is_file():
        return "sem-git"
    try:
        ref = head.read_text("utf8").strip()
        if ref.startswith("ref: "):
            alvo = BASE/".git"/ref[5:]
            if alvo.is_file():
                return alvo.read_text("utf8").strip()[:12]
        return ref[:12] if ref else "sem-git"
    except OSError:
        return "sem-git"


def encerrar_arvore(proc):
    if proc.poll() is not None:
        return
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, timeout=10)
        except OSError:
            pass
        if proc.poll() is None:
            proc.kill()
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            if proc.poll() is None:
                proc.kill()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def executar_controlado(cmd, cwd=None, timeout_s=TIMEOUT_PADRAO_S, max_saida=MAX_SAIDA_EXTERNA,
                        env=None, fase="motor"):
    if timeout_s <= 0 or max_saida <= 0:
        raise ErroCLI("Limites de execução devem ser positivos", codigo=2, fase="entrada",
                      correcao="Informe --timeout maior que zero.")
    kw = {"cwd": cwd, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "env": env}
    if os.name == "nt":
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    proc = subprocess.Popen(cmd, **kw)
    bufs = [[], []]
    excedeu = threading.Event()
    def drenar(stream, idx):
        total = 0
        try:
            while True:
                bloco = stream.read(min(65536, max(1, max_saida - total + 1)))
                if not bloco:
                    break
                total += len(bloco)
                if total > max_saida:
                    excedeu.set()
                    encerrar_arvore(proc)
                    break
                bufs[idx].append(bloco)
        finally:
            stream.close()
    t_out = threading.Thread(target=drenar, args=(proc.stdout, 0), daemon=True)
    t_err = threading.Thread(target=drenar, args=(proc.stderr, 1), daemon=True)
    t_out.start()
    t_err.start()
    try:
        proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired as exc:
        encerrar_arvore(proc)
        t_out.join(timeout=2)
        t_err.join(timeout=2)
        raise ErroCLI(f"Tempo limite de {timeout_s:g}s excedido na execução externa", codigo=5, fase=fase,
                      correcao="Reduza o escopo ou ajuste --timeout apenas para insumos controlados.") from exc
    except KeyboardInterrupt:
        encerrar_arvore(proc)
        t_out.join(timeout=2)
        t_err.join(timeout=2)
        raise
    t_out.join(timeout=2)
    t_err.join(timeout=2)
    if excedeu.is_set():
        raise ErroCLI(f"Saída externa excedeu o teto de {max_saida} bytes", codigo=5, fase=fase,
                      correcao="Reduza o volume da leitura; o limite não é ampliado automaticamente.")
    return proc.returncode, b"".join(bufs[0]).decode("utf8", "replace"), b"".join(bufs[1]).decode("utf8", "replace")


def gravar_estado(dest, status, tipo, modo, fase=None, **extras):
    dados = {"esquema": ESQUEMA_ESTADO, "status": status, "tipo": tipo, "modo": modo}
    if fase is not None:
        dados["fase"] = fase
    dados.update(extras)
    alvo = dest/"estado.json"
    tmp = dest/".estado.json.tmp"
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf8")
    os.replace(tmp, alvo)


def diagnostico_local():
    root = _rea_root()
    sdk_ok = any(
        (cand/"@modelcontextprotocol"/"client"/"dist"/"index.mjs").is_file()
        for cand in (root/"node_modules", BASE/"node_modules")
    )
    rea_ok = (root/"scripts"/"rea.mjs").is_file() and sdk_ok
    rea_ver = None
    if rea_ok and (root/"package.json").is_file():
        try:
            rea_ver = json.loads((root/"package.json").read_text("utf8")).get("version")
        except (OSError, ValueError):
            rea_ver = None
    jadx = Path(os.environ.get("REA_JADX_MCP_JAR") or (BASE/"tools"/"jadx-headless-mcp-0.8.0-all.jar"))
    sz_env = os.environ.get("SEVENZIP")
    sz_ok = bool((sz_env and Path(sz_env).is_file()) or shutil.which("7z"))
    return {
        "modo": "diagnostico-local",
        "servidores_iniciados": False,
        "capacidades": {
            "python": {"estado": "validado", "versao": platform.python_version()},
            "node": {"estado": "detectado" if shutil.which(NODE) else "ausente"},
            "rea": {"estado": "detectado" if rea_ok else "ausente",
                    **({"versao": rea_ver} if rea_ver else {})},
            "jadx_jar": {"estado": "detectado" if jadx.is_file() else "ausente"},
            "sevenzip": {"estado": "detectado" if sz_ok else "ausente"},
            "ffmpeg": {"estado": "detectado" if shutil.which("ffmpeg") else "ausente"},
        },
        "modos_locais": ["ios", "pkg", "zip (--somente-inventario)"],
    }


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


def iniciar_rea(dest, q, timeout_s=TIMEOUT_PADRAO_S, max_saida=MAX_SAIDA_EXTERNA):
    save(dest/"pedido.json",q)
    if not shutil.which(NODE):
        raise ErroCLI("Node.js não encontrado para o modo assistido", codigo=3, fase="motor",
                      correcao="Instale o Node compatível (INSTALACAO.md) ou use --somente-inventario para ZIP comum.")
    rc, stdout, stderr = executar_controlado([NODE, str(BASE/"motor.mjs"), str(dest)],
                                             cwd=BASE, timeout_s=timeout_s, max_saida=max_saida, fase="motor")
    if rc != 0:
        saida = stderr + "\n" + stdout
        if any(tok in saida for tok in ("ERR_MODULE_NOT_FOUND","Cannot find module","Cannot find package")):
            raise ErroCLI("Módulo Node/REA ausente; a análise assistida não foi concluída", codigo=3, fase="motor",
                          correcao="Instale o perfil Node/REA (INSTALACAO.md) ou use --somente-inventario para ZIP comum.")
        if "REA requires Node.js" in saida:
            raise ErroCLI("Versão do Node.js incompatível com rea-agents@7.0.0", codigo=3, fase="motor",
                          correcao="Use Node 22.23.4+, 24.22.1+ ou 26.12.1+ (ou defina REA_NODE) conforme package.json.")
        raise ErroCLI("O motor REA falhou antes de concluir a análise", codigo=3, fase="motor",
                      correcao="Rode --diagnostico-local para conferir dependências e revise os arquivos da pasta de estudo.")
    amb = dest/"ambiente.json"
    if not amb.is_file():
        raise ErroCLI("O motor REA não gravou ambiente.json", codigo=3, fase="motor",
                      correcao="Rode --diagnostico-local e valide a instalação do perfil Node/REA.")
    return json.loads(amb.read_text("utf8"))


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


def estudar(path, focos=(), maximo=6, procedimento="entry", somente_inventario=False,
            emitir=True, timeout_s=TIMEOUT_PADRAO_S, orcamento=None):
    OUT.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)
    if timeout_s <= 0:
        raise ErroCLI("O limite --timeout deve ser maior que zero", codigo=2, fase="entrada",
                      correcao="Informe um número positivo de segundos.")
    if somente_inventario and not path:
        raise ErroCLI("Informe um arquivo ZIP local para --somente-inventario", codigo=2, fase="entrada",
                      correcao="Passe o caminho de um arquivo .zip local.")
    if path and str(path).startswith(("\\\\","//")):
        raise ErroCLI("Informe arquivo local existente", codigo=2, fase="entrada",
                      correcao="Forneça um caminho local fora de compartilhamentos de rede.")
    if path and not path.is_file():
        raise ErroCLI("Arquivo local não encontrado", codigo=2, fase="entrada",
                      correcao="Verifique o caminho informado e confirme que o arquivo existe.")
    p = path.resolve() if path else None
    if p and p.stat().st_size == 0:
        raise ErroCLI("Arquivo vazio; formato não reconhecido", codigo=2, fase="triagem",
                      correcao="Forneça um arquivo local não vazio em formato compatível.")
    try:
        tipo = formato(p) if p else "diagnostico"
    except ValueError as exc:
        raise ErroCLI(str(exc), codigo=2, fase="triagem",
                      correcao="Forneça um arquivo local compatível (ZIP, IPA, APK, ASAR, PKG, DMG, PE, ELF, GGUF ou Safetensors).") from exc
    if somente_inventario and tipo != "zip":
        raise ErroCLI(f"Modo --somente-inventario disponível apenas para ZIP comum (detectado: {tipo})",
                      codigo=2, fase="triagem",
                      correcao="Remova --somente-inventario para usar o fluxo próprio dessa família.")
    modo = ("somente-inventario" if somente_inventario else
            "local" if tipo in ("dmg","pkg","ios") else
            "diagnostico" if tipo == "diagnostico" else "assistido")
    budget = orcamento or Orcamento()
    inicio_utc = _agora_utc()
    t0 = time.monotonic()
    fases_s = {}
    dest = Path(tempfile.mkdtemp(prefix=tipo+"-",dir=OUT))
    gravar_estado(dest, "em_andamento", tipo, modo, fase="inicio")
    before = sha(p) if p else None
    q = dict(tipo=tipo, path=str(p), sha256=before, procedimento=procedimento)
    report = dict(tipo=tipo,modo=modo,arquivo=p.name if p else None,sha256=before,escopo="estático",
                  fontes=[],achados={},evidencias=[],limites=["Sem executar o alvo ou validar seu comportamento."])
    info, obs = {},report["achados"]
    fase_atual = "inventario"
    try:
        t_inv = time.monotonic()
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
                        raise ErroCLI("ZIP com nomes duplicados", codigo=2, fase="inventario",
                                      correcao="Use um ZIP sem entradas duplicadas.")
                    info["membros"] = entries
                    omitidos = {i.filename:("diretorio" if i.is_dir() else "criptografado")
                                for i in z.infolist() if i.is_dir() or i.flag_bits & 1}
                    info.update(coletar(entries,z.open,orcamento=budget,omitidos=omitidos))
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
                omit_map = info.get("conteudo_omitido",{})
                dirs_count = sum(1 for v in omit_map.values() if v=="diretorio")
                obs.update(membros=len(entries),js_total=sum(k.lower().endswith(JS) for k in entries))
                if tipo=="zip":
                    obs.update(
                        arquivos_regulares=len(entries)-dirs_count,
                        diretorios=dirs_count,
                        hashes_calculados=len(info.get("conteudo",{})),
                        bytes_regulares=sum(sz for k,sz in entries.items() if omit_map.get(k)!="diretorio"),
                        omitidos_por_motivo=dict(collections.Counter(omit_map.values())),
                    )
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
            fases_s["inventario"] = round(time.monotonic() - t_inv, 4)
            if somente_inventario:
                report["limites"].append("Modo somente-inventario: coletou apenas inventário e hashes SHA-256 locais, sem acionar REA ou motores externos.")
            elif tipo not in ("dmg","pkg","ios"):
                fase_atual = "motor"
                t_mot = time.monotonic()
                report["ambiente"] = (iniciar_rea(dest, q) if timeout_s == TIMEOUT_PADRAO_S
                                      else iniciar_rea(dest, q, timeout_s=timeout_s))
                fases_s["motor"] = round(time.monotonic() - t_mot, 4)
                if (dest/"sintaxe.json").is_file():
                    syntax = json.loads((dest/"sintaxe.json").read_bytes())
                    if {k:v["sha256"] for k,v in syntax["files"].items()} != {k:v["sha256"] for k,v in info["origens"].items()}:
                        raise ErroCLI("A seleção JavaScript mudou durante o estudo", codigo=4, fase="integridade",
                                      correcao="Repita a leitura sem modificar arquivos temporários.")
                    obs.update(babel=syntax["versao"],arquivos_com_sintaxe_valida=sum(v["ok"] for v in syntax["files"].values()))
                    obs["falhas_de_sintaxe"] = [info["origens"][k]["origem"] for k,v in syntax["files"].items() if not v["ok"]]
                    if any("hipotese" in v for v in syntax["files"].values()):
                        report["limites"].append("Uma cópia em memória aceitou correções de espaçamento. A hipótese não conta como fonte válida e não foi enviada ao REA.")
                    report["sintaxe_sha256"] = sha(dest/"sintaxe.json")
                for efile in dest.glob("*.json"):
                    if efile.stem in ("inventario","pedido","ambiente","close_binary","open_binary","sintaxe","estado","manifesto"):
                        continue
                    e = json.loads(efile.read_text("utf8"))
                    if not e.get("evidence_id"):
                        raise ErroCLI("Faltou ID de evidência em "+efile.name, codigo=4, fase="integridade",
                                      correcao="Revise a resposta do motor antes de considerar o estudo válido.")
                    report["evidencias"].append(dict(arquivo=efile.name,id=e["evidence_id"],sha256=sha(efile),
                                                        motor=e.get("provider")))
                    n = resultado(dest,e,report)
                    if tipo=="nativo":
                        obs.update(procedimento=procedimento,caracteres_pseudocodigo=len(n))
                    elif isinstance(n,dict):
                        extrair(n, report)
                if p and not report["evidencias"]:
                    raise ErroCLI("O motor não produziu evidências", codigo=3, fase="motor",
                                  correcao="Confira o diagnóstico (--diagnostico-local) e os provedores da família.")
            fase_atual = "integridade"
            if p and sha(p)!=before:
                raise ErroCLI("Arquivo mudou durante a leitura, descarte esta execução", codigo=4, fase="integridade",
                              correcao="Repita a leitura em cópia imóvel do arquivo.")
        report["integridade"] = "SHA-256 idêntico antes e depois" if p else "sem alvo"
        fase_atual = "publicacao"
        meta = {
            "inicio_utc": inicio_utc, "t0": t0, "fases_s": fases_s,
            "parametros": {"maximo": maximo, "somente_inventario": somente_inventario, "focos_qtd": len(focos)},
            "limites_efetivos": {
                "timeout_s": timeout_s, "max_saida_bytes": MAX_SAIDA_EXTERNA,
                "max_membro_bytes": budget.max_membro, "max_total_bytes": budget.max_total,
            },
            "omitidos_por_motivo": dict(collections.Counter(info.get("conteudo_omitido", {}).values())),
        }
        publicar(dest, report, emitir=emitir, meta=meta)
        return dest
    except KeyboardInterrupt:
        gravar_estado(dest, "interrompido", tipo, modo, fase=fase_atual)
        raise
    except ErroCLI as exc:
        st = "limite" if exc.codigo == 5 else "erro"
        gravar_estado(dest, st, tipo, modo, fase=exc.fase, motivo=str(exc))
        raise
    except Exception as exc:
        gravar_estado(dest, "erro", tipo, modo, fase=fase_atual, motivo=type(exc).__name__)
        raise


def _metricas_agregadas(report, omitidos_por_motivo):
    agg = {}
    ach = report.get("achados", {})
    for k in _CAMPOS_NUMERICOS_EXPORT:
        if isinstance(ach.get(k), int) and not isinstance(ach.get(k), bool):
            agg[k] = ach[k]
    agg["evidencias_qtd"] = len(report.get("evidencias", []))
    agg["fontes_selecionadas_qtd"] = len(report.get("fontes", []))
    agg["omitidos_por_motivo"] = {str(k): int(v) for k, v in omitidos_por_motivo.items()
                                  if isinstance(v, int) and not isinstance(v, bool)}
    return agg


def publicar(dest, report, emitir=True, meta=None):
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
    saidas = {"resumo.json": sha(dest/"resumo.json"), "estudo.md": sha(dest/"estudo.md")}
    if report.get("inventario_sha256"):
        saidas["inventario.json"] = report["inventario_sha256"]
    if report.get("sintaxe_sha256"):
        saidas["sintaxe.json"] = report["sintaxe_sha256"]
    for e in report.get("evidencias", []):
        saidas[e["arquivo"]] = e["sha256"]
    meta = meta or {}
    omit_motivos = meta.get("omitidos_por_motivo", {})
    manifesto = {
        "esquema": ESQUEMA_MANIFESTO,
        "execucao_id": dest.name,
        "revisao": _revisao_lab(),
        "inicio_utc": meta.get("inicio_utc", _agora_utc()),
        "fim_utc": _agora_utc(),
        "duracao_s": round(time.monotonic() - meta["t0"], 4) if "t0" in meta else 0.0,
        "plataforma": {"sistema": platform.system(), "arquitetura": platform.machine()},
        "ferramentas": {"python": platform.python_version()},
        "modo": report.get("modo", "legado"),
        "tipo": report["tipo"],
        "status": "concluido",
        "parametros": meta.get("parametros", {}),
        "limites_efetivos": meta.get("limites_efetivos", {}),
        "entrada_sha256": report.get("sha256"),
        "saidas_sha256": saidas,
        "metricas_agregadas": _metricas_agregadas(report, omit_motivos),
        "fases_s": meta.get("fases_s", {}),
    }
    save(dest/"manifesto.json", manifesto)
    gravar_estado(dest, "concluido", report["tipo"], report.get("modo","legado"),
                  resumo_sha256=saidas["resumo.json"], estudo_md_sha256=saidas["estudo.md"],
                  manifesto_sha256=sha(dest/"manifesto.json"))
    if emitir:
        print(dest,flush=True)
        print(json.dumps(report["achados"],ensure_ascii=False)[:1000])


def exportar_resumo(pasta, destino=None):
    d = Path(pasta)
    if not d.is_dir():
        raise ErroCLI("Pasta de estudo não encontrada", codigo=2, fase="entrada",
                      correcao="Informe um diretório de estudo concluído.")
    estado_p = d/"estado.json"
    if estado_p.is_file():
        est = json.loads(estado_p.read_text("utf8"))
        if est.get("status") != "concluido":
            raise ErroCLI(f"Estudo incompleto ({est.get('status')}); exportação recusada", codigo=4, fase="integridade",
                          correcao="Conclua o estudo antes de exportar um resumo compartilhável.")
        man_p = d/"manifesto.json"
        if est.get("manifesto_sha256") and (not man_p.is_file() or sha(man_p) != est["manifesto_sha256"]):
            raise ErroCLI("Manifesto ausente ou divergente", codigo=4, fase="integridade",
                          correcao="Descarte a pasta alterada e repita o estudo.")
    res_p = d/"resumo.json"
    if not res_p.is_file():
        raise ErroCLI("Pasta de estudo incompleta: resumo.json ausente", codigo=4, fase="integridade",
                      correcao="Conclua o estudo antes de exportar.")
    report = json.loads(res_p.read_text("utf8"))
    man_p = d/"manifesto.json"
    manifesto = json.loads(man_p.read_text("utf8")) if man_p.is_file() else {}
    for nome, esperado in manifesto.get("saidas_sha256", {}).items():
        alvo = d/nome
        if alvo.resolve().parent != d.resolve() or not alvo.is_file() or sha(alvo) != esperado:
            raise ErroCLI(f"Saída '{nome}' ausente ou alterada", codigo=4, fase="integridade",
                          correcao="Descarte a cópia modificada e refaça o estudo.")
    inv_p = d/"inventario.json"
    omit_motivos = {}
    if inv_p.is_file():
        inv = json.loads(inv_p.read_text("utf8"))
        omit_motivos = dict(collections.Counter(inv.get("conteudo_omitido", {}).values()))
    # Projeção estritamente por lista fechada: sem caminhos, nomes de arquivo, hashes privados ou IDs.
    projecao = {
        "esquema": ESQUEMA_EXPORTACAO,
        "compartilhavel": True,
        "envio_automatico": False,
        "revisao": manifesto.get("revisao", _revisao_lab()),
        "modo": report.get("modo", "legado"),
        "tipo": report["tipo"],
        "escopo": report.get("escopo", "estático"),
        "estado": "concluido",
        "origem": "novo" if manifesto else "legado",
        "metricas_agregadas": manifesto.get("metricas_agregadas") or _metricas_agregadas(report, omit_motivos),
        "limites": list(report.get("limites", [])),
    }
    if destino is not None:
        save(Path(destino), projecao)
    return projecao


def limpar_estudo(pasta):
    d = Path(pasta).resolve()
    raiz = OUT.resolve()
    if d.parent != raiz or not d.is_dir():
        raise ErroCLI("Limpeza permitida apenas para subpastas diretas de resultados/", codigo=2, fase="entrada",
                      correcao="Informe uma pasta de estudo criada dentro de resultados/.")
    if not any((d/f).is_file() for f in ("estado.json", "resumo.json", "pedido.json")):
        raise ErroCLI("Pasta informada não contém marcadores de estudo", codigo=2, fase="entrada",
                      correcao="Selecione uma pasta gerada por estudo.py.")
    nome = d.name
    shutil.rmtree(d)
    return {"removido": True, "execucao_id": nome}


def _emitir_json(obj):
    print(json.dumps(obj, ensure_ascii=False))


def _pasta_relativa(dest):
    try:
        return dest.resolve().relative_to(BASE.resolve()).as_posix()
    except ValueError:
        return dest.name


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    em_json = "--json" in argv
    class _Parser(argparse.ArgumentParser):
        def error(self, message):
            if em_json:
                raise ErroCLI(message, codigo=2, fase="entrada",
                              correcao="Execute com --help para ver opções válidas (ex.: --maximo entre 1 e 20).")
            super().error(message)
    ap = _Parser(description=__doc__)
    ap.add_argument("arquivo",type=Path,nargs="?",help="Sem arquivo, verifica a disponibilidade dos motores")
    ap.add_argument("--foco",action="append",default=[],help="Parte literal do caminho JS, repetível")
    ap.add_argument("--maximo",type=int,choices=range(1,21),default=6)
    ap.add_argument("--procedimento",default="entry")
    ap.add_argument("--somente-inventario",action="store_true",
                    help="Para ZIP comum, gera apenas inventário e hashes SHA-256 locais sem acionar REA")
    ap.add_argument("--diagnostico-local",action="store_true",
                    help="Verifica capacidades locais sem iniciar servidores")
    ap.add_argument("--timeout",type=float,default=TIMEOUT_PADRAO_S,
                    help="Tempo limite em segundos para etapas externas")
    ap.add_argument("--exportar",type=Path,help="Gera resumo compartilhável por lista fechada a partir de uma pasta de estudo")
    ap.add_argument("--destino",type=Path,help="Arquivo local de saída para --exportar (omitir exibe apenas prévia)")
    ap.add_argument("--limpar",type=Path,help="Remove explicitamente uma subpasta de estudo dentro de resultados/")
    ap.add_argument("--json",action="store_true",help="Emite um único objeto JSON versionado em stdout")
    try:
        args = ap.parse_args(argv)
        if args.diagnostico_local:
            diag = diagnostico_local()
            if args.json:
                _emitir_json({"esquema": ESQUEMA_CLI, "ok": True, "codigo": 0, "comando": "estudo",
                              "estado": "concluido", **diag})
            else:
                print(json.dumps(diag, ensure_ascii=False, indent=2))
            return 0
        if args.exportar:
            proj = exportar_resumo(args.exportar, args.destino)
            if args.json:
                _emitir_json({"esquema": ESQUEMA_CLI, "ok": True, "codigo": 0, "comando": "exportar",
                              "estado": "concluido", "previa": args.destino is None, "resumo_exportavel": proj})
            else:
                print(json.dumps(proj, ensure_ascii=False, indent=2))
            return 0
        if args.limpar:
            res = limpar_estudo(args.limpar)
            if args.json:
                _emitir_json({"esquema": ESQUEMA_CLI, "ok": True, "codigo": 0, "comando": "limpar",
                              "estado": "concluido", **res})
            else:
                print(json.dumps(res, ensure_ascii=False))
            return 0
        dest = estudar(args.arquivo, args.foco, args.maximo, args.procedimento,
                       somente_inventario=args.somente_inventario, emitir=not args.json, timeout_s=args.timeout)
        if args.json:
            resumo = json.loads((dest/"resumo.json").read_text("utf8"))
            _emitir_json({
                "esquema": ESQUEMA_CLI, "ok": True, "codigo": 0, "comando": "estudo",
                "estado": "concluido", "modo": resumo.get("modo"), "tipo": resumo["tipo"],
                "arquivo": resumo["arquivo"], "pasta": _pasta_relativa(dest),
                "sha256": resumo["sha256"], "achados": resumo["achados"], "limites": resumo["limites"],
            })
        return 0
    except ErroCLI as exc:
        if em_json:
            _emitir_json({
                "esquema": ESQUEMA_CLI, "ok": False, "codigo": exc.codigo, "comando": "estudo",
                "estado": "erro", "erro": {"fase": exc.fase, "mensagem": str(exc), "correcao": exc.correcao},
            })
            return exc.codigo
        print(f"Erro [{exc.fase}]: {exc}. {exc.correcao}", file=sys.stderr)
        return 1
    except ValueError as exc:
        if em_json:
            _emitir_json({
                "esquema": ESQUEMA_CLI, "ok": False, "codigo": 2, "comando": "estudo",
                "estado": "erro", "erro": {"fase": "entrada", "mensagem": str(exc),
                                           "correcao": "Revise a entrada e os limites documentados."},
            })
            return 2
        print(f"Erro [entrada]: {exc}.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        if em_json:
            _emitir_json({
                "esquema": ESQUEMA_CLI, "ok": False, "codigo": 5, "comando": "estudo",
                "estado": "interrompido", "erro": {"fase": "execucao", "mensagem": "Execução interrompida pelo usuário",
                                                   "correcao": "Descarte pastas marcadas como interrompidas antes de comparar."},
            })
            return 5
        print("Erro [execucao]: Execução interrompida pelo usuário.", file=sys.stderr)
        return 130
    except Exception as exc:
        if em_json:
            _emitir_json({
                "esquema": ESQUEMA_CLI, "ok": False, "codigo": 1, "comando": "estudo",
                "estado": "erro", "erro": {"fase": "execucao", "mensagem": f"Falha interna ({type(exc).__name__})",
                                           "correcao": "Consulte o ambiente local e repita em cópia isolada."},
            })
            return 1
        print(f"Erro [execucao]: Falha interna ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
