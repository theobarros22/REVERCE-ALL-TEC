"""Testes locais e integração opcional, sem instalar ou executar o material de estudo."""
import gzip
import hashlib
import json
import plistlib
import random
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

from biblioteca.test_exportar import Exportacao
from test_conteudo import Conteudo

import estudo
import comparar
import pacote
import midia
import visual
import conferir
import subprocess


def manifesto():
    # Manifesto Android binário mínimo, sem DEX e sem assinatura.
    u = lambda *x: struct.pack("<"+"I"*len(x),*x)
    chunk = lambda kind,n,b: struct.pack("<HHI",kind,n,len(b)+8)+b
    strings = ["manifest","package","br.estudo.exemplo","application"]
    offsets,blob = [],b""
    for s in strings:
        offsets.append(len(blob))
        blob += bytes([len(s),len(s)])+s.encode()+b"\0"
    pool = chunk(1,28,u(len(strings),0,256,28+4*len(strings),0,*offsets)+blob+b"\0"*(-len(blob)%4))
    none = 0xffffffff
    tag = lambda i,attr=b"":chunk(258,16,u(1,none,none,i)+struct.pack("<6H",20,20,len(attr)//20,0,0,0)+attr)
    end = lambda i:chunk(259,16,u(1,none,none,i))
    return chunk(3,8,pool+tag(0,u(none,1,2,0x03000008,2))+tag(3)+end(3)+end(0))


def exemplos(d):
    with zipfile.ZipFile(d/"exemplo.apk","w") as z:
        z.writestr("AndroidManifest.xml",manifesto())
    with zipfile.ZipFile(d/"exemplo.ipa","w") as z:
        z.writestr("Payload/Exemplo.app/Info.plist",plistlib.dumps(
            dict(CFBundleIdentifier="br.estudo.exemplo",CFBundleShortVersionString="1.0")))
    header = json.dumps({"amostra":{"dtype":"F32","shape":[2],"data_offsets":[0,8]}}).encode()
    header += b" "*(-len(header)%8)
    (d/"exemplo.safetensors").write_bytes(struct.pack("<Q",len(header))+header+struct.pack("<ff",.5,1))


class Midia(unittest.TestCase):
    def test_visual(self):
        fontes={"A":[b"a"]*10,"B":[b"b"]}
        self.assertEqual(visual.melhores(b"a",fontes),[("A",0),("A",2),("B",0)])
        self.assertEqual(visual.melhores(b"a",fontes,"A"),[("B",0)])

    def test_audio(self):
        gen = random.Random(9)
        a = [gen.gauss(0,1) for _ in range(3100)]
        self.assertEqual(midia.alinhar(a,[0.]*115+a)["offset"],2.3)
        self.assertEqual(midia.alinhar(a,a[75:])["offset"],-1.5)

    def test_sem_evidencia(self):
        self.assertIsNone(midia.alinhar([0.]*3000,[0.]*3000)["offset"])
        self.assertIsNone(midia.alinhar([1.,0.]*1600,[1.,0.]*1600)["offset"])
        self.assertIsNone(midia.alinhar([],[])["offset"])

    def test_cortes(self):
        self.assertAlmostEqual(midia.segundos("00:00:01:00"),1.001)
        with self.assertRaises(ValueError):
            midia.segundos("00:00:00:24")
        self.assertEqual(midia.camera("CAM_001_0123_A.mp4",["CAM_0123"]),"CAM_0123")
        self.assertIsNone(midia.camera("CAM_AB1.mp4",["CAM_AB"]))

class Software(unittest.TestCase):
    def test_zip(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d = Path(td)
            zpath = d/"teste.zip"
            with zipfile.ZipFile(zpath,"w") as z:
                z.writestr("index.html",'<script src="app.js?query=pessoal"></script>')
                z.writestr("../fora.js","throw Error('não executar')")
            self.assertEqual(estudo.formato(zpath),"site")
            with zipfile.ZipFile(zpath) as z:
                info = estudo.web(z,{i.filename:i.file_size for i in z.infolist()},d,["../fora.js"])
            self.assertEqual(info["paginas"]["index.html"]["scripts_locais"],["app.js"])
            self.assertFalse((d.parent/"fora.js").exists())
            self.assertEqual(info["origens"]["fonte_000.js"]["origem"],"../fora.js")

    def test_foco(self):
        self.assertEqual(estudo.selecionar({"outro.js":15,"teste.cjs":29},["test"],1),["teste.cjs"])
        with self.assertRaises(ValueError):
            estudo.selecionar({"outro.js":1},["test"],1)

    def test_pacotes(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d = Path(td)
            exemplos(d)
            for suffix,tipo in (("ipa","ios"),("apk","android"),("safetensors","modelo")):
                self.assertEqual(estudo.formato(d/("exemplo."+suffix)),tipo)
            f = d/"invalido.exe"
            f.write_bytes(b"MZ"+bytes(62))
            with self.assertRaises(ValueError):
                estudo.formato(f)

    def test_arquiteturas(self):
        h = struct.pack(">IIIIIII",0xcafebabe,1,0x100000C,0,128,96,2)
        self.assertEqual(pacote.arquitetura(h,224),["arm64"])
        self.assertFalse(pacote.arquitetura(h,223))
        self.assertFalse(pacote.arquitetura(bytes.fromhex("cafebabe00000037"),200))

    def test_bibliotecas(self):
        cmd = struct.pack("<6I",12,40,24,0,0,0)+b"libTeste.dylib".ljust(16,b"\0")
        head = struct.pack("<8I",0xfeedfacf,0x100000c,0,2,1,len(cmd),0,0)
        self.assertEqual(pacote.dependencias(head+cmd,["arm64"]),{"arm64":["libTeste.dylib"]})
        self.assertEqual(pacote.dependencias(head+cmd[:-1],["arm64"]),{})
        data = b'Name = "Teste";\nVersion = "1.2.3";'
        self.assertEqual(pacote.metadados("/share/sdkversions/x",data,len(data))["sdk"]["versao"],"1.2.3")

    def test_xar(self):
        def rec(name, data=b""):
            name = name.encode()+b"\0"
            return b"070707"+b"0"*53+f"{len(name):06o}{len(data):011o}".encode()+name+data
        payload = gzip.compress(rec("../fora",b"conteudo")+rec("TRAILER!!!"))
        digest = hashlib.sha256(payload).hexdigest()
        toc = (f'<xar><toc><file><name>A.pkg</name><file><name>Payload</name>'
               f'<data><offset>0</offset><length>{len(payload)}</length>'
               f'<archived-checksum style="sha256">{digest}</archived-checksum>'
               '</data></file></file></toc></xar>').encode()
        packed = zlib.compress(toc)
        raw = struct.pack(">4sHHQQI",b"xar!",28,1,len(packed),len(toc),0)+packed+payload
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            p = Path(td)/"app.pkg"
            p.write_bytes(raw)
            self.assertEqual(pacote.componentes(p)[0]["entradas"],1)
            self.assertFalse((p.parent.parent/"fora").exists())
            membros = {}
            pacote.componentes(p,{"../fora"},lambda k,v:membros.update({k:v}))
            self.assertEqual(membros,{"../fora":b"conteudo"})
            p.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
            with self.assertRaisesRegex(ValueError,"checksum"):
                pacote.componentes(p)

    def test_comparar(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            a,b = Path(td)/"a",Path(td)/"b"
            for d,files in ((a,{"a":1,"b":2}),(b,{"a":2,"c":3})):
                d.mkdir()
                inv = d/"inventario.json"
                estudo.save(inv,{"membros":files})
                estudo.save(d/"resumo.json",dict(tipo="zip",sha256=d.name,fontes=[],evidencias=[],
                                                inventario_sha256=estudo.sha(inv)))
            diff = comparar.comparar(a,b)
            self.assertEqual([diff[k] for k in ("adicionados","removidos","alterados")],[["c"],["b"],["a"]])
            (a/"inventario.json").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                comparar.comparar(a,b)

    def test_comparar_conteudo(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            a,b = Path(td)/"a",Path(td)/"b"
            for d,conteudo in ((a,b"const x=1"),(b,b"const x=2")):
                d.mkdir()
                estudo.save(d/"inventario.json",dict(
                    membros={"app.js":len(conteudo),"sem_hash.js":4},
                    origens={"fonte_000.js":dict(origem="app.js",
                        sha256=hashlib.sha256(conteudo).hexdigest())}))
                estudo.save(d/"resumo.json",dict(tipo="site",sha256=d.name,
                    fontes=["app.js"],evidencias=[],
                    inventario_sha256=estudo.sha(d/"inventario.json")))
            r=comparar.comparar(a,b)
            self.assertEqual(r["alterados"],["app.js"])
            self.assertEqual(r["conteudo_alterado"],["app.js"])
            self.assertEqual(r["conteudo_comparado"],["app.js"])
            self.assertEqual(r["sem_hash_comum"],["sem_hash.js"])
            self.assertEqual(comparar.comparar(a,a)["alterados"],[])
            resumo=json.loads((b/"resumo.json").read_text("utf8"))
            resumo["sha256"]="a"
            (b/"resumo.json").write_text(json.dumps(resumo),encoding="utf8")
            with self.assertRaisesRegex(ValueError,"Inventários divergentes"):
                comparar.comparar(a,b)

    def test_xml(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            arq=Path(td)/"teste.xml"
            for termos,ok in [('<e/><e/><e args="2"/>',True),('<e args="1"/>',False),('<e/><e/>',False)]:
                arq.write_text("<doc>"+termos+"</doc>",encoding="utf8")
                r=subprocess.run([sys.executable,"-B",estudo.BASE/"expressoes.py",arq],capture_output=True)
                self.assertEqual(r.returncode==0,ok,r.stderr)

    def test_cruzar(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d=Path(td)
            f=d/"item_00.bin"
            f.write_bytes(b"abc")
            h=estudo.sha(f)
            estudo.save(d/"hashes.json",dict(membros={"item":dict(arquivo=f.name,gravado=h)}))
            reg=dict(evidence_id="E1",locations=[dict(path=str(f))],normalized_result=dict(starts=[dict(vmaddr="0x18")]))
            estudo.save(d/"dados.rea",dict(records=[reg],artifacts=[dict(digest=dict(sha256=h))]))
            (d/"item_00.bin.tsv").write_text("entry\n18\n19\n","utf8")
            r=conferir.cruzar(d,d/"dados.rea",d)
            self.assertEqual([x["entrada_no_REA"] for x in r["componentes"][f.name]["referencias"]],[True,False])
            f.write_bytes(b"mudou")
            with self.assertRaises(ValueError):
                conferir.cruzar(d,d/"dados.rea",d)

    def test_cobertura(self):
        report = {"achados":{},"limites":[]}
        estudo.extrair({"statistics":{"parse_failures":1}},report)
        self.assertIn("parcial",report["limites"][0])


def integrar():
    if not __debug__: raise ValueError("Execute sem -O")
    with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
        d = Path(td)
        exemplos(d)
        with zipfile.ZipFile(d/"exemplo.zip","w") as z:
            z.writestr("index.html",'<script src="calculo.js"></script>')
            z.writestr("calculo.js","export const dobro = x => x * 2")
        for f in sorted(d.glob("exemplo.*")):
            dst = estudo.estudar(f)
            r = json.loads((dst/"resumo.json").read_text("utf8"))
            if f.suffix in (".apk",".ipa"):
                assert any("br.estudo.exemplo" in p.read_text("utf8")
                           for p in dst.glob("*.json") if p.name!="pedido.json")
            elif f.suffix==".zip":
                assert r["tipo"]=="site" and (dst/"sintaxe.json").is_file()
            else:
                assert r["achados"]["tensores_listados"]==1 and str(r["achados"]["parametros_declarados"])=="2"
            comparar.carregar(dst)


if __name__=="__main__":
    estudo.TMP.mkdir(exist_ok=True)
    if "--integrar" in sys.argv:
        integrar()
    else:
        unittest.main()
