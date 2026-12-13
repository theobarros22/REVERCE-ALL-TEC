"""Seleciona membros explícitos de um PKG e registra a origem e a fatia de análise."""
import argparse
import hashlib
from pathlib import Path
import struct
import tempfile
import estudo
import pacote

def coletar(src, nomes):
    if not 1 <= len(nomes) <= 16 or len(set(nomes)) != len(nomes):
        raise ValueError("Selecione entre 1 e 16 nomes únicos")
    estudo.OUT.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="amostra-",dir=estudo.OUT))
    print(dest, flush=True)
    orig = estudo.sha(src)
    hashes = {}
    def salvar(nome, dados):
        if nome in hashes or not dados:
            raise ValueError("Membro repetido ou vazio")
        info = {"sha256":hashlib.sha256(dados).hexdigest(),"bytes":len(dados)}
        arch = pacote.arquitetura(dados,len(dados))
        if dados.startswith(bytes.fromhex("cafebabe")) and "x86_64" in arch:
            _,_,o,n,_ = struct.unpack_from(">IIIII",dados,8+20*arch.index("x86_64"))
            dados = dados[o:o+n]
            if pacote.arquitetura(dados,len(dados))!=["x86_64"]:
                raise ValueError("Fatia divergente")
        fn = "item_%02d.bin" % len(hashes)
        with (dest/fn).open("xb") as out:
            out.write(dados)
        hashes[nome] = dict(info, arquivo=fn, gravado=hashlib.sha256(dados).hexdigest())
    pacote.componentes(src,set(nomes),salvar)
    if set(hashes)!=set(nomes) or estudo.sha(src)!=orig:
        raise ValueError("Seleção incompleta ou entrada alterada")
    estudo.save(dest/"hashes.json",dict(origem=orig,membros=hashes))

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pkg",type=Path)
    cli.add_argument("membros",nargs="+")
    args=cli.parse_args()
    coletar(args.pkg,args.membros)
