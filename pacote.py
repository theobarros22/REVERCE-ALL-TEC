"""Leitura delimitada de imagens DMG pelo 7-Zip local, sem montar volumes."""
from pathlib import Path
import hashlib
import plistlib
import re
import struct
import subprocess

import os
from conteudo import Orcamento

SETE = os.environ.get("SETE_ZIP") or "7z"


def inventario(path):
    r = subprocess.run([SETE, "l", "-slt", "-sccUTF-8", "--", path],
                       capture_output=True, check=True, timeout=150)
    txt = r.stdout.decode("utf8").replace("\r","")
    cab, sep, entries = txt.partition("\n----------\n")
    if not sep or len(entries) > 32*1024**2:
        raise ValueError("Inventário indisponível ou maior que 32 MiB")
    items = []
    for rec in entries.strip().split("\n\n"):
        fields = dict(line.split(" = ",1) for line in rec.splitlines() if " = " in line)
        if "Path" in fields:
            items.append({"nome":fields["Path"].replace("\\","/"), "bytes":int(fields.get("Size") or 0)})
    return [line[7:] for line in cab.splitlines() if line.startswith("Type = ")], items


def membro(path, item, target, maximo):
    # O nome do membro nunca determina o caminho de saída.
    nome, tamanho = item["nome"], item["bytes"]
    if not 0 < tamanho <= maximo or nome.startswith(("@","-","/")) or ".." in nome.split("/"):
        raise ValueError("Membro fora dos limites")
    if nome.lower().endswith(".pkg"):
        # O fluxo -so do APFS pode incluir outros fluxos além do membro solicitado.
        import tempfile
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,150}[.]pkg",nome,re.I):
            raise ValueError("Esperado PKG regular na raiz do volume")
        with tempfile.TemporaryDirectory(dir=target.parent) as td:
            subprocess.run([SETE,"e","-spd","-bso0","-bsp0","-aos","-o"+td,"-i!"+nome,path],
                           check=True,stdin=subprocess.DEVNULL,timeout=900)
            src = Path(td)/nome
            if (src.is_symlink() or not src.is_file() or src.stat().st_size!=tamanho
                or src.resolve().parent!=Path(td).resolve() or target.exists()):
                raise ValueError("Arquivo PKG diferente do esperado")
            src.rename(target)
        with target.open("rb") as f:
            return hashlib.file_digest(f,"sha256").hexdigest()
    h = hashlib.sha256()
    with target.open("xb") as out, subprocess.Popen(
            [SETE,"x","-so","-spd","-bso0","-bsp0","-bse2","-i!"+nome,path],stdout=subprocess.PIPE,stdin=subprocess.DEVNULL) as proc:
        try:
            n = 0
            while data := proc.stdout.read(1024**2):
                n += len(data)
                if n > tamanho:
                    raise ValueError(f"Tamanho excedido em {n-tamanho} bytes")
                h.update(data)
                out.write(data)
            if proc.wait(timeout=30) or n != tamanho:
                raise ValueError("Extração parcial")
        finally:
            if proc.poll() is None:
                proc.kill()
    return h.hexdigest()


def arquitetura(header, size):
    # CAFEBABE também aparece em classes Java. Exigir tabela e fatias plausíveis.
    cpu = {7:"x86",0x1000007:"x86_64",12:"arm",0x100000c:"arm64",18:"ppc",0x1000012:"ppc64"}
    if len(header)<8:
        return []
    tag = header[:4].hex()
    if tag in ("cffaedfe","cefaedfe","feedfacf","feedface"):
        endian = "little" if tag.startswith(("cf","ce")) else "big"
        arch = cpu.get(int.from_bytes(header[4:8],endian))
        return [arch] if arch and size>=28 else []
    if tag not in ("cafebabe","cafebabf"):
        return []
    n = int.from_bytes(header[4:8],"big")
    st = struct.Struct(">IIIII" if tag=="cafebabe" else ">IIQQII")
    end = 8+n*st.size
    if not 1<=n<=16 or end>len(header):
        return []
    archs = []
    for i in range(n):
        code,_,off,sz,*_ = st.unpack_from(header,8+i*st.size)
        if code not in cpu or off<end or sz<28 or off+sz>size:
            return []
        archs.append(cpu[code])
    return archs


def dependencias(data, archs):
    """Somente nomes de bibliotecas declaradas por fatias Mach-O de 64 bits."""
    parts = [(0,len(data))]
    if data[:4].hex() in ("cafebabe","cafebabf"):
        st = struct.Struct(">IIIII" if data[:4].hex()=="cafebabe" else ">IIQQII")
        parts = [st.unpack_from(data,8+i*st.size)[2:4] for i in range(len(archs))]
    result = {}
    for arch,(offset,size) in zip(archs,parts):
        if size<32 or offset+size>len(data) or data[offset:offset+4].hex()!="cffaedfe":
            continue
        n, length = struct.unpack_from("<II",data,offset+16)
        if n>4096 or length+32>size:
            continue
        pos, end = offset+32,offset+32+length
        libs = set()
        for _ in range(n):
            if pos+8>end:
                break
            code,step = struct.unpack_from("<II",data,pos)
            if step<8 or pos+step>end:
                break
            if code & 0x7fffffff in (0xc,0x18,0x1f,0x23) and step>=24:
                start = struct.unpack_from("<I",data,pos+8)[0]
                if 24<=start<step:
                    name = data[pos+start:pos+min(step,start+1024)].split(b"\0")[0].split(b"/")[-1]
                    if re.fullmatch(rb"[\w.+ -]{1,120}",name):
                        libs.add(name.decode("ascii"))
            pos += step
        else:
            if pos==end:
                result[arch] = sorted(libs)[:256]
    return result


def metadados(path, data, size):
    result = {}
    archs = arquitetura(data, size)
    if archs:
        result.update(magic=data[:4].hex(),arquiteturas=archs)
    if len(data)!=size or not size:
        return result
    if archs and ("/Contents/MacOS/" in path or path.endswith((".bundle",".dylib")) or "/Contents/PlugIns/" in path):
        result["dependencias"] = dependencias(data,archs)
    if path.endswith(".app/Contents/Info.plist"):
        try:
            props = plistlib.loads(data)
        except (ValueError, plistlib.InvalidFileException):
            return result
        if isinstance(props,dict):
            result["app"] = {k:props[k][:180] for k in ("CFBundleExecutable","CFBundleIdentifier",
                "CFBundleShortVersionString","CFBundleVersion","LSMinimumSystemVersion") if isinstance(props.get(k),str)}
    elif "/share/sdkversions/" in path:
        version = " ".join(data.decode("utf8","replace").split())
        match = re.fullmatch(r'Name = "([^"]{1,96})"; Version = "([^"]{1,64})";',version)
        if match:
            result["sdk"] = dict(nome=match[1],versao=match[2])
        elif re.fullmatch(r"[\w.+ /():,=_\x27\x22-]{1,150}",version):
            result["sdk"] = version
    elif path.lower().endswith((".json", ".xml", ".cfg")):
        result["sha256"] = hashlib.sha256(data).hexdigest()
        result["referencias"] = sorted(set(s.decode("ascii") for s in re.findall(
            rb"[a-zA-Z0-9_.-]{1,128}\.(?:onnx|safetensors|mlmodel|pt|bin)\b",data,re.I)))[:24]
    return result


class Intervalo:
    """Impede que o descompressor consuma bytes fora do payload XAR verificado."""
    def __init__(self, file, length):
        self.file, self.remaining = file, length

    def read(self, n=-1):
        data = self.file.read(self.remaining if n<0 else min(n,self.remaining))
        self.remaining -= len(data)
        return data


def ler_toc_xar(f):
    """Valida cabeçalho XAR e devolve (toc_xml, base_offset_payloads)."""
    import zlib
    import xml.etree.ElementTree as ET
    magic, header, version, packed, length, _ = struct.unpack(">4sHHQQI", f.read(28))
    if magic != b"xar!" or version != 1 or header < 28 or max(packed, length) > 16*1024**2:
        raise ValueError("XAR não suportado")
    f.seek(header)
    xml = zlib.decompressobj().decompress(f.read(packed), length+1)
    if len(xml) != length or b"<!DOCTYPE" in xml.upper():
        raise ValueError("Índice XAR inválido")
    return ET.fromstring(xml), header + packed


def verificar_payload_xar(f, node, base_offset, tamanho_arquivo):
    """Confere limites e checksum declarado de um Payload XAR; devolve (offset, size, item) ou None."""
    payload = next((c for c in node.findall("file") if c.findtext("name")=="Payload"), None)
    if payload is None:
        return None
    off = base_offset + int(payload.findtext("data/offset"))
    size = int(payload.findtext("data/length"))
    if off < base_offset or size <= 0 or off+size > tamanho_arquivo:
        raise ValueError("Payload fora do arquivo")
    check = payload.find("data/archived-checksum")
    algo = check.get("style") if check is not None else None
    if algo not in ("sha1", "sha256", "sha512"):
        raise ValueError("Checksum ausente ou desconhecido")
    f.seek(off)
    h, sha = hashlib.new(algo), hashlib.sha256()
    rest = size
    while rest:
        chunk = f.read(min(rest, 1024**2))
        if not chunk:
            raise ValueError("Payload truncado")
        rest -= len(chunk)
        h.update(chunk)
        sha.update(chunk)
    if h.hexdigest() != check.text.strip().lower():
        raise ValueError("Divergência no checksum XAR")
    item = dict(componente=node.findtext("name"), bytes=size, sha256=sha.hexdigest(),
                checksum_xar=algo, cpio="não suportado")
    return off, size, item


def percorrer_cpio(stream, budget, selecionar=(), salvar=None):
    """Percorre um fluxo CPIO odc compartilhando o Orcamento recebido."""
    from collections import Counter
    names = []
    for _ in range(100000):
        hdr = stream.read(76)
        if not names and hdr[:6] != b"070707":
            return None
        if len(hdr) != 76 or hdr[:6] != b"070707":
            raise ValueError("CPIO incompleto")
        n, size = int(hdr[59:65], 8), int(hdr[65:76], 8)
        if n < 1 or n > 4096 or stream.tell()+n+size > 5*1024**3:
            raise ValueError("Limite de leitura do CPIO")
        raw = stream.read(n)
        if len(raw) != n or raw[-1:] != b"\0":
            raise ValueError("Nome CPIO truncado")
        path = raw[:-1].decode("utf8", "replace")
        if path == "TRAILER!!!":
            return dict(cpio="odc", entradas=len(names), extensoes=dict(Counter(
                Path(x["nome"]).suffix.lower() for x in names if x["bytes"]).most_common(24)),
                membros=names)
        # Processa metadados pequenos e cabeçalhos. Sem extrair caminhos CPIO.
        if not 0 <= size <= 5*1024**3:
            raise ValueError("Tamanho inválido")
        meta = path.endswith((".app/Contents/Info.plist", ".json", ".xml", ".cfg")) or "/share/sdkversions/" in path
        binario = "/Contents/MacOS/" in path or path.endswith((".bundle", ".dylib")) or "/Contents/PlugIns/" in path
        limit = 65536 if meta else (1024**2 if binario and size <= 1024**2 else 520)
        if path in selecionar:
            if size > 40*1024**2:
                raise ValueError("Membro excede 40 MiB")
            limit = size
        inicio = stream.tell()
        tag = stream.read(min(limit, size))
        if len(tag) != min(limit, size):
            raise ValueError("Membro truncado")
        if path in selecionar:
            salvar(path, tag)
        rec = {"nome": path, "bytes": size}
        rec.update(metadados(path, tag, size))
        valor, motivo = budget.calcular(stream, size, inicio=tag)
        if valor is not None:
            rec["sha256"] = valor
        elif "sha256" not in rec:
            rec["hash_omitido"] = motivo
        names.append(rec)
        restante = size - (stream.tell() - inicio)
        if restante:
            if stream.seek(restante, 1) != inicio + size:
                raise ValueError("Membro CPIO truncado")
    raise ValueError("Mais de 100.000 membros")


def componentes(pkg, selecionar=(), salvar=None, orcamento=None):
    """Lê somente o sumário XAR, valida o checksum declarado dos Payloads e percorre CPIO odc."""
    import gzip
    tamanho_arquivo = pkg.stat().st_size
    with pkg.open("rb") as f:
        toc, base_offset = ler_toc_xar(f)
        results = []
        budget = orcamento or Orcamento()
        for node in toc.findall("./toc/file"):
            verificado = verificar_payload_xar(f, node, base_offset, tamanho_arquivo)
            if verificado is None:
                continue
            off, size, item = verificado
            results.append(item)
            f.seek(off)
            if f.read(2) != b"\x1f\x8b":
                continue
            f.seek(off)
            with gzip.GzipFile(fileobj=Intervalo(f, size), mode="rb") as stream:
                cpio_info = percorrer_cpio(stream, budget, selecionar=selecionar, salvar=salvar)
                if cpio_info:
                    item.update(cpio_info)
        return results


def imagem(path, tmp):
    formatos, itens = inventario(path)
    info = {"formatos":formatos, "itens":itens, "pacotes":[]}
    pkgs = [i for i in itens if i["nome"].lower().endswith(".pkg")]
    if len(pkgs)==1:
        target = tmp/"interno.pkg"
        digest = membro(path, pkgs[0], target, 2*1024**3)
        info["pacotes"].append({"sha256":digest,"nome":pkgs[0]["nome"],"componentes":componentes(target)})
    notas = [i for i in itens if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,150}\.html?",i["nome"],re.I)
             and 0 < i["bytes"] <= 2*1024**2]
    for i, note in enumerate(notas[:4]):
        target = tmp/f"nota-{i}.txt"
        try:
            note["sha256"] = membro(path,note,target,2*1024**2)
        except (ValueError,subprocess.SubprocessError):
            note["aviso"] = "Não foi possível confirmar os bytes do HTML"
            continue
        lines = target.read_text("utf8","replace").splitlines()
        note["titulos"] = [{"linha":k,"titulo":re.sub("<[^>]+>","",line)[:180]} for k,line in
                            enumerate(lines,1) if re.match("<h[1-3]>",line,re.I)][:120]
    return info
