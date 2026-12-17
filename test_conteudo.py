"""Regressões com contêineres sintéticos; nenhum alvo ou provedor é executado."""
import gzip
import hashlib
import io
import json
import plistlib
import struct
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path
from unittest.mock import patch

import estudo
import comparar
import pacote


def digest(data):
    return hashlib.sha256(data).hexdigest()


def criar_asar(path, files):
    tree = {"files": {}}
    body = b""
    for name, data in files.items():
        tree["files"][name] = {"size": len(data), "offset": str(len(body))}
        body += data
    header = json.dumps(tree).encode()
    padded = header + b" " * (-len(header) % 4)
    total = len(padded) + 8
    path.write_bytes(struct.pack("<IIII", 4, total, total-4, len(header))+padded+body)


def criar_pkg(path, files):
    def rec(name, data=b""):
        name = name.encode()+b"\0"
        return b"070707"+b"0"*53+f"{len(name):06o}{len(data):011o}".encode()+name+data
    payload = gzip.compress(b"".join(rec(k,v) for k,v in files.items())+rec("TRAILER!!!"), mtime=0)
    toc = (f'<xar><toc><file><name>A.pkg</name><file><name>Payload</name><data>'
           f'<offset>0</offset><length>{len(payload)}</length>'
           f'<archived-checksum style="sha256">{digest(payload)}</archived-checksum>'
           '</data></file></file></toc></xar>').encode()
    packed = zlib.compress(toc)
    path.write_bytes(struct.pack(">4sHHQQI", b"xar!",28,1,len(packed),len(toc),0)+packed+payload)


class Conteudo(unittest.TestCase):
    def setUp(self):
        estudo.TMP.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=estudo.TMP)
        self.addCleanup(self.temp.cleanup)
        self.d = Path(self.temp.name)
        self.out = self.d/"resultados"
        self.out.mkdir()
        self.addCleanup(patch.stopall)
        patch.object(estudo, "OUT", self.out).start()
        # Simula apenas a ponte externa, nunca o coletor de conteúdo.
        def ponte(dest, pedido):
            estudo.save(dest/"ensaio.json", dict(evidence_id="sintetica-local", normalized_result={}))
            return {"simulado": True}
        patch.object(estudo, "iniciar_rea", ponte).start()

    def par(self, tipo, files):
        dirs = []
        for i, data in enumerate((b"abc", b"abd")):
            path = self.d/f"{i}.{tipo}"
            entries = dict(files)
            entries["dados.bin"] = data
            if tipo == "asar":
                criar_asar(path, entries)
            elif tipo == "pkg":
                criar_pkg(path, entries)
            else:
                with zipfile.ZipFile(path,"w") as z:
                    for k,v in entries.items():
                        z.writestr(k,v)
            dirs.append(estudo.estudar(path))
        return comparar.comparar(*dirs)

    def test_zip_apk_ipa_site_asar_mesmo_tamanho(self):
        cases = [
            ("zip", {}, "zip"),
            ("apk", {"AndroidManifest.xml": b"manifesto-sintetico"}, "android"),
            ("ipa", {"Payload/A.app/Info.plist": plistlib.dumps({"CFBundleIdentifier":"teste.local"})}, "ios"),
            ("zip", {"index.html": b"<html></html>", "main.js": b"const x=1;"}, "site"),
            ("asar", {"main.js": b"const x=1;"}, "electron"),
        ]
        for ext, files, kind in cases:
            with self.subTest(tipo=kind):
                result = self.par(ext,files)
                self.assertEqual(result["tipo"],kind)
                self.assertEqual(result["conteudo_alterado"],["dados.bin"])
                self.assertEqual(result["sem_hash_comum"],[])
                self.assertIn("dados.bin",result["alterados"])

    def test_reempacotado_sem_mudanca_de_membros(self):
        dirs = []
        for i,compression in enumerate((zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)):
            path = self.d/f"{i}.zip"
            with zipfile.ZipFile(path,"w",compression=compression) as z:
                z.writestr("dado.bin", b"abc"*100)
            dirs.append(estudo.estudar(path))
        r = comparar.comparar(*dirs)
        self.assertTrue(r["original_alterado"])
        self.assertEqual(r["conteudo_alterado"],[])
        self.assertEqual(r["conteudo_comparado"],["dado.bin"])

    def test_pkg_membros_e_payload(self):
        r = self.par("pkg",{"outro.bin": b"igual"})
        self.assertIn("A.pkg::dados.bin",r["conteudo_alterado"])
        self.assertIn("A.pkg",r["conteudo_alterado"])
        self.assertEqual(r["sem_hash_comum"],[])

    def test_dmg_camada_pkg_e_html(self):
        dirs = []
        for i,data in enumerate((b"abc",b"abd")):
            pkg = self.d/f"{i}.pkg"
            criar_pkg(pkg,{"dados.bin":data})
            dmg = self.d/f"{i}.dmg"
            dmg.write_bytes(data+b"koly"+bytes(508))
            def extrair(path,item,target,maximo):
                raw = pkg.read_bytes() if item["nome"]=="app.pkg" else data
                target.write_bytes(raw)
                return digest(raw)
            with patch.object(pacote,"inventario",return_value=(["APFS"],[
                    {"nome":"app.pkg","bytes":pkg.stat().st_size},
                    {"nome":"nota.html","bytes":len(data)},
                    {"nome":"sem_leitura.bin","bytes":10}])), patch.object(pacote,"membro",side_effect=extrair):
                dirs.append(estudo.estudar(dmg))
        r = comparar.comparar(*dirs)
        self.assertIn("nota.html",r["conteudo_alterado"])
        self.assertIn("app.pkg::A.pkg::dados.bin",r["conteudo_alterado"])
        self.assertIn("sem_leitura.bin",r["sem_hash_comum"])

    def test_nativo_dotnet_modelo_hash_do_original(self):
        for tipo in ("nativo","dotnet","modelo"):
            with self.subTest(tipo=tipo):
                dirs = []
                for i in range(2):
                    d=self.d/f"{tipo}-{i}"
                    d.mkdir()
                    estudo.save(d/"resumo.json",dict(tipo=tipo,sha256=digest(bytes([i])),fontes=[],evidencias=[]))
                    dirs.append(d)
                r=comparar.comparar(*dirs)
                self.assertTrue(r["original_alterado"])
                self.assertFalse(r["inventario_comparavel"])
                self.assertEqual(r["conteudo_comparado"],[])

    def test_orcamento_e_truncamento(self):
        from conteudo import Orcamento
        budget=Orcamento(max_membro=3,max_total=4,segundos=10)
        self.assertEqual(budget.calcular(io.BytesIO(b"abc"),3),(digest(b"abc"),None))
        self.assertEqual(budget.calcular(io.BytesIO(b"de"),2),(None,"bytes"))
        self.assertEqual(budget.calcular(io.BytesIO(b"abcd"),4),(None,"tamanho"))
        with self.assertRaisesRegex(ValueError,"truncado"):
            Orcamento().calcular(io.BytesIO(b"a"),2)
        with patch("conteudo.time.monotonic",side_effect=[0,2]):
            self.assertEqual(Orcamento(segundos=1).calcular(io.BytesIO(b"a"),1),(None,"tempo"))

    def test_coleta_parcial_e_selecao_independente(self):
        from conteudo import coletar, Orcamento
        data={"grande.bin": b"abc", "pequeno.bin": b"a"}
        got=coletar({k:len(v) for k,v in data.items()},lambda k:io.BytesIO(data[k]),
                    Orcamento(max_membro=2))
        self.assertEqual(got["conteudo"],{"pequeno.bin":digest(b"a")})
        self.assertEqual(got["conteudo_omitido"],{"grande.bin":"tamanho"})

    def test_asar_invalido_unpacked_e_link(self):
        path=self.d/"app.asar"
        criar_asar(path,{"ok.bin":b"abc"})
        raw=path.read_bytes()
        path.write_bytes(raw[:-1])
        with self.assertRaises(ValueError):
            estudo.asar(path)
        tree={"files":{"fora.bin":{"size":3,"unpacked":True},
                       "atalho":{"link":"../fora"},"ok.bin":{"size":3,"offset":"0"}}}
        header=json.dumps(tree).encode()
        padded=header+b" "*(-len(header)%4)
        total=len(padded)+8
        path.write_bytes(struct.pack("<IIII",4,total,total-4,len(header))+padded+b"abc")
        got=estudo.asar(path)
        self.assertEqual(got["conteudo"],{"ok.bin":digest(b"abc")})
        self.assertEqual(got["conteudo_omitido"],{"fora.bin":"unpacked","atalho":"link"})

    def test_hashes_contraditorios_recusados(self):
        d=self.d/"contraditorio"
        d.mkdir()
        estudo.save(d/"inventario.json",{"membros":{"app.js":3},"conteudo":{"app.js":digest(b"abc")},
            "origens":{"temporario.js":{"origem":"app.js","sha256":digest(b"abd")}}})
        estudo.save(d/"resumo.json",dict(tipo="site",sha256=digest(b"zip"),fontes=[],evidencias=[],
            inventario_sha256=estudo.sha(d/"inventario.json")))
        with self.assertRaisesRegex(ValueError,"contradit"):
            comparar.carregar(d)
