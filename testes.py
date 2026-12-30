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
        r_sil = midia.alinhar([0.]*3000,[0.]*3000)
        self.assertIsNone(r_sil["offset"])
        self.assertEqual(r_sil["motivo"],"silencio")
        r_rep = midia.alinhar([1.,0.]*1600,[1.,0.]*1600)
        self.assertIsNone(r_rep["offset"])
        self.assertEqual(r_rep["motivo"],"repeticao_ou_pico_ambiguo")
        r_curto = midia.alinhar([],[])
        self.assertIsNone(r_curto["offset"])
        self.assertEqual(r_curto["motivo"],"audio_curto")

    def test_limiar_56s_e_atraso_400ms(self):
        import array
        gen = random.Random(701)
        # 56,00 s a 8 kHz = 448.000 amostras -> 2.800 blocos -> 2.798 valores úteis (curto)
        pcm_5600 = array.array("h", (gen.randint(-20000, 20000) for _ in range(56 * 8000)))
        env_5600 = midia.envelope_pcm(pcm_5600)
        self.assertEqual(len(env_5600), 2798)
        r_5600 = midia.alinhar(env_5600, env_5600)
        self.assertIsNone(r_5600["offset"])
        self.assertEqual(r_5600["motivo"], "audio_curto")
        # 56,04 s = +2 blocos (320 amostras) -> 2.800 valores úteis -> aceito
        pcm_5604 = array.array("h", pcm_5600)
        pcm_5604.extend(gen.randint(-20000, 20000) for _ in range(320))
        env_5604 = midia.envelope_pcm(pcm_5604)
        self.assertEqual(len(env_5604), 2800)
        r_5604 = midia.alinhar(env_5604, env_5604)
        self.assertEqual(r_5604["offset"], 0.0)
        self.assertIsNone(r_5604["motivo"])
        # Recupera atraso conhecido de +0,400 s (+20 blocos de 20 ms) com tolerância de 20 ms
        pcm_60 = array.array("h", (gen.randint(-20000, 20000) for _ in range(60 * 8000)))
        atraso_amostras = int(0.400 * 8000)
        pcm_b = array.array("h", [0] * atraso_amostras)
        pcm_b.extend(pcm_60[:-atraso_amostras])
        r_400 = midia.alinhar(midia.envelope_pcm(pcm_60), midia.envelope_pcm(pcm_b))
        self.assertIsNone(r_400["motivo"])
        self.assertIsNotNone(r_400["offset"])
        self.assertLessEqual(abs(r_400["offset"] - 0.400), 0.020)

    def test_cortes(self):
        self.assertAlmostEqual(midia.segundos("00:00:01:00"),1.001)
        with self.assertRaises(ValueError):
            midia.segundos("00:00:00:24")
        self.assertEqual(midia.camera("CAM_001_0123_A.mp4",["CAM_0123"]),"CAM_0123")
        self.assertIsNone(midia.camera("CAM_AB1.mp4",["CAM_AB"]))
        edl = "\n".join([
            "FCM: NON-DROP FRAME",
            "001 AX V C 00:00:01:00 00:00:02:00 00:00:01:00 00:00:02:00",
            "* FROM CLIP NAME: A.mp4",
            "002 AX V C 00:00:12:00 00:00:13:00 00:00:12:00 00:00:13:00",
            "* FROM CLIP NAME: B.mp4",
            "003 AX V C 00:00:30:00 00:00:31:00 00:00:30:00 00:00:31:00",
            "* FROM CLIP NAME: A.mp4",
            "004 AX V C 00:00:50:00 00:00:51:00 00:00:50:00 00:00:51:00",
            "* FROM CLIP NAME: B.mp4",
            "005 AX V C 00:00:55:00 00:00:56:00 00:00:55:00 00:00:56:00",
            "* FROM CLIP NAME: C.mp4",
        ])
        rec, exc = midia.cortes_detalhado(edl, {"A": None, "B": None})
        amostra = midia.selecionar_amostra(len(rec), 2)
        self.assertEqual(len(rec) + len(exc), 5)
        self.assertEqual(len(rec), 4)
        self.assertEqual(len(exc), 1)
        self.assertEqual(exc[0]["motivo"], "camera_nao_reconhecida")
        self.assertEqual(len(amostra), 2)
        self.assertEqual(len(rec) - len(amostra), 2)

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

    def test_cpio_orcamento_compartilhado_entre_componentes(self):
        from conteudo import Orcamento
        def rec(name, data=b""):
            name = name.encode()+b"\0"
            return b"070707"+b"0"*53+f"{len(name):06o}{len(data):011o}".encode()+name+data
        p1 = gzip.compress(rec("um.bin", b"123456")+rec("TRAILER!!!"), mtime=0)
        p2 = gzip.compress(rec("dois.bin", b"abcdef")+rec("TRAILER!!!"), mtime=0)
        d1, d2 = hashlib.sha256(p1).hexdigest(), hashlib.sha256(p2).hexdigest()
        toc = (
            f'<xar><toc>'
            f'<file><name>A.pkg</name><file><name>Payload</name><data><offset>0</offset>'
            f'<length>{len(p1)}</length><archived-checksum style="sha256">{d1}</archived-checksum></data></file></file>'
            f'<file><name>B.pkg</name><file><name>Payload</name><data><offset>{len(p1)}</offset>'
            f'<length>{len(p2)}</length><archived-checksum style="sha256">{d2}</archived-checksum></data></file></file>'
            f'</toc></xar>'
        ).encode()
        packed = zlib.compress(toc)
        raw = struct.pack(">4sHHQQI", b"xar!", 28, 1, len(packed), len(toc), 0)+packed+p1+p2
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            pkg = Path(td)/"multi.pkg"
            pkg.write_bytes(raw)
            comps = pacote.componentes(pkg, orcamento=Orcamento(max_membro=10, max_total=8, segundos=10))
            self.assertEqual([c["componente"] for c in comps], ["A.pkg", "B.pkg"])
            self.assertEqual(comps[0]["membros"][0]["sha256"], hashlib.sha256(b"123456").hexdigest())
            self.assertNotIn("sha256", comps[1]["membros"][0])
            self.assertEqual(comps[1]["membros"][0]["hash_omitido"], "bytes")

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


class ContratoCLI(unittest.TestCase):
    def _run(self, script, *args, env=None):
        import os
        run_env = os.environ.copy()
        run_env.pop("REA_ROOT", None)
        run_env.pop("REA_NODE", None)
        if env:
            run_env.update(env)
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(estudo.BASE/script), *map(str, args)],
            cwd=estudo.BASE, capture_output=True, text=True, encoding="utf8", env=run_env, timeout=30,
        )

    def _json_unico(self, proc):
        linhas = [l for l in proc.stdout.splitlines() if l.strip()]
        self.assertEqual(len(linhas), 1, f"Esperava 1 objeto JSON em stdout, obtive:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        return json.loads(linhas[0])

    def _criar_zip(self, path, itens, compressao=zipfile.ZIP_STORED):
        with zipfile.ZipFile(path, "w") as z:
            for nome, dado in itens:
                z.writestr(zipfile.ZipInfo(nome), dado, compress_type=compressao)

    def test_diagnostico_local_sem_servidor(self):
        r = self._run("estudo.py", "--diagnostico-local", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = self._json_unico(r)
        self.assertEqual(data["esquema"], "reverce.cli.v1")
        self.assertTrue(data["ok"])
        self.assertFalse(data["servidores_iniciados"])
        self.assertEqual(data["capacidades"]["python"]["estado"], "validado")

    def test_erros_previsiveis_em_json_e_legado(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d = Path(td)
            ausente = d/"nao_existe.ipa"
            vazio = d/"vazio.txt"
            vazio.write_bytes(b"")
            zcomum = d/"comum.zip"
            self._criar_zip(zcomum, [("nota.txt", b"oi")])
            sem_rea = d/"sem-rea"
            sem_rea.mkdir()

            # 1. Caminho ausente
            r = self._run("estudo.py", ausente, "--json")
            self.assertEqual(r.returncode, 2)
            j = self._json_unico(r)
            self.assertFalse(j["ok"])
            self.assertEqual(j["erro"]["fase"], "entrada")
            self.assertNotIn(str(d), json.dumps(j))

            # 2. Arquivo vazio
            r = self._run("estudo.py", vazio, "--json")
            self.assertEqual(r.returncode, 2)
            j = self._json_unico(r)
            self.assertEqual(j["erro"]["fase"], "triagem")
            self.assertNotIn(str(d), json.dumps(j))

            # 3. Limite inválido (--maximo 0 e 21)
            for lim in ("0", "21"):
                r = self._run("estudo.py", "--maximo", lim, "--json")
                self.assertEqual(r.returncode, 2)
                j = self._json_unico(r)
                self.assertFalse(j["ok"])
                self.assertEqual(j["erro"]["fase"], "entrada")

            # 4. Módulo ausente no modo assistido (sem fallback silencioso) e estado.json marcado como erro
            antes = set(estudo.OUT.iterdir()) if estudo.OUT.exists() else set()
            r = self._run("estudo.py", zcomum, "--json", env={"REA_ROOT": str(sem_rea)})
            criadas = (set(estudo.OUT.iterdir()) if estudo.OUT.exists() else set()) - antes
            for pasta_erro in criadas:
                self.addCleanup(lambda p=pasta_erro: __import__("shutil").rmtree(p, ignore_errors=True))
            self.assertEqual(r.returncode, 3)
            j = self._json_unico(r)
            self.assertFalse(j["ok"])
            self.assertEqual(j["erro"]["fase"], "motor")
            self.assertIn("--somente-inventario", j["erro"]["correcao"])
            self.assertNotIn(str(d), json.dumps(j))
            self.assertEqual(len(criadas), 1)
            pasta_erro = next(iter(criadas))
            est_erro = json.loads((pasta_erro/"estado.json").read_text("utf8"))
            self.assertEqual(est_erro["status"], "erro")
            self.assertEqual(est_erro["fase"], "motor")
            r_rec = self._run("comparar.py", pasta_erro, pasta_erro, "--json")
            self.assertEqual(r_rec.returncode, 4)
            self.assertIn("incompleto", self._json_unico(r_rec)["erro"]["mensagem"].lower())

            # 5. Modo legado sem traceback em erro previsível
            r_leg = self._run("estudo.py", ausente)
            self.assertEqual(r_leg.returncode, 1)
            self.assertNotIn("Traceback", r_leg.stderr)
            self.assertIn("Erro [entrada]", r_leg.stderr)

    def test_ipa_valido_estado_final_e_pasta_incompleta(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d = Path(td)
            ipa = d/"app.ipa"
            plist = plistlib.dumps({"CFBundleIdentifier": "br.teste.p0", "CFBundleShortVersionString": "1.0"})
            self._criar_zip(ipa, [("Payload/App.app/Info.plist", plist), ("docs/", b""), ("docs/dado.txt", b"ABC")])

            # CLI legada (sem --json) preserva pasta na linha 1 e achados na linha 2
            r_leg = self._run("estudo.py", ipa)
            self.assertEqual(r_leg.returncode, 0, r_leg.stderr)
            linhas_leg = r_leg.stdout.splitlines()
            pasta_leg = Path(linhas_leg[0])
            self.assertTrue((pasta_leg/"estado.json").is_file())
            self.assertEqual(json.loads(linhas_leg[1])["CFBundleIdentifier"], "br.teste.p0")
            self.addCleanup(lambda p=pasta_leg: __import__("shutil").rmtree(p, ignore_errors=True))

            # CLI --json + estado.json gravado por último
            r = self._run("estudo.py", ipa, "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            j = self._json_unico(r)
            self.assertTrue(j["ok"])
            self.assertEqual(j["modo"], "local")
            pasta_ok = estudo.BASE/j["pasta"]
            self.addCleanup(lambda p=pasta_ok: __import__("shutil").rmtree(p, ignore_errors=True))
            estado = json.loads((pasta_ok/"estado.json").read_text("utf8"))
            self.assertEqual(estado["status"], "concluido")
            self.assertEqual(estado["resumo_sha256"], estudo.sha(pasta_ok/"resumo.json"))

            # Pasta interrompida (com estado.json != concluido) recusada
            interrompida = d/"interrompida"
            interrompida.mkdir()
            estudo.gravar_estado(interrompida, "interrompido", "zip", "assistido", fase="motor")
            rc = self._run("comparar.py", pasta_ok, interrompida, "--json")
            self.assertEqual(rc.returncode, 4)
            jc = self._json_unico(rc)
            self.assertFalse(jc["ok"])
            self.assertEqual(jc["erro"]["fase"], "integridade")
            self.assertIn("incompleto", jc["erro"]["mensagem"].lower())

            # Pasta legada incompleta (sem estado.json e sem resumo.json) recusada
            sem_resumo = d/"sem_resumo"
            sem_resumo.mkdir()
            estudo.save(sem_resumo/"pedido.json", {"tipo": "zip"})
            rc2 = self._run("comparar.py", pasta_ok, sem_resumo, "--json")
            self.assertEqual(rc2.returncode, 4)
            self.assertIn("incompleta", self._json_unico(rc2)["erro"]["mensagem"].lower())

            # Estudo legado íntegro (sem estado.json, com resumo.json válido) continua aceito
            legado = d/"legado"
            legado.mkdir()
            for nome in ("resumo.json", "inventario.json", "estudo.md"):
                (legado/nome).write_bytes((pasta_ok/nome).read_bytes())
            rc3 = self._run("comparar.py", legado, pasta_ok, "--json")
            self.assertEqual(rc3.returncode, 0, rc3.stderr)
            j3 = self._json_unico(rc3)
            self.assertTrue(j3["ok"])
            self.assertEqual(j3["resultado"]["cobertura"]["taxa_arquivos"], "2/2")
            self.assertEqual(j3["resultado"]["cobertura"]["diretorios_comuns"], 1)

    def test_zip_somente_inventario_e_cobertura_completa_parcial_e_zero(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d = Path(td)
            sem_env = {"REA_ROOT": str(d/"inexistente"), "REA_NODE": str(d/"node-inexistente")}
            za = d/"a.zip"
            zb = d/"b.zip"
            zc = d/"c.zip"
            zd = d/"so_dir.zip"
            self._criar_zip(za, [("docs/", b""), ("docs/um.txt", b"ABC"), ("docs/dois.txt", b"XYZ")], zipfile.ZIP_STORED)
            self._criar_zip(zb, [("docs/", b""), ("docs/um.txt", b"ABD"), ("docs/dois.txt", b"XYZ")], zipfile.ZIP_STORED)
            self._criar_zip(zc, [("docs/", b""), ("docs/um.txt", b"ABC"), ("docs/dois.txt", b"XYZ")], zipfile.ZIP_DEFLATED)
            self._criar_zip(zd, [("vazia/", b"")], zipfile.ZIP_STORED)

            pastas = {}
            for nome, arq in (("a", za), ("a2", za), ("b", zb), ("c", zc), ("d", zd)):
                r = self._run("estudo.py", "--somente-inventario", arq, "--json", env=sem_env)
                self.assertEqual(r.returncode, 0, r.stderr)
                j = self._json_unico(r)
                self.assertEqual(j["modo"], "somente-inventario")
                p = estudo.BASE/j["pasta"]
                pastas[nome] = p
                self.addCleanup(lambda path=p: __import__("shutil").rmtree(path, ignore_errors=True))

            # Identidade (A x A2): 2/2 arquivos, 1 diretório fora do cálculo
            d_id = self._json_unico(self._run("comparar.py", pastas["a"], pastas["a2"], "--json"))["resultado"]
            self.assertFalse(d_id["original_alterado"])
            self.assertEqual(d_id["conteudo_alterado"], [])
            self.assertEqual(d_id["cobertura"]["taxa_arquivos"], "2/2")
            self.assertEqual(d_id["cobertura"]["diretorios_comuns"], 1)
            self.assertEqual(d_id["cobertura"]["estado"], "completa")
            self.assertEqual(d_id["modos"], {"anterior": "somente-inventario", "atual": "somente-inventario"})

            # Troca de 1 byte com mesmo tamanho (A x B)
            d_byte = self._json_unico(self._run("comparar.py", pastas["a"], pastas["b"], "--json"))["resultado"]
            self.assertTrue(d_byte["original_alterado"])
            self.assertEqual(d_byte["conteudo_alterado"], ["docs/um.txt"])
            self.assertEqual(d_byte["cobertura"]["taxa_arquivos"], "2/2")

            # Recompactação sem alterar membros (A x C)
            d_recomp = self._json_unico(self._run("comparar.py", pastas["a"], pastas["c"], "--json"))["resultado"]
            self.assertTrue(d_recomp["original_alterado"])
            self.assertEqual(d_recomp["conteudo_alterado"], [])
            self.assertEqual(d_recomp["cobertura"]["taxa_arquivos"], "2/2")

            # Denominador zero (apenas diretório)
            d_zero = self._json_unico(self._run("comparar.py", pastas["d"], pastas["d"], "--json"))["resultado"]
            self.assertEqual(d_zero["cobertura"]["estado"], "nao_aplicavel")
            self.assertEqual(d_zero["cobertura"]["taxa_arquivos"], "nao_aplicavel")
            self.assertEqual(d_zero["cobertura"]["arquivos_regulares_comuns"], 0)

            # Cobertura parcial (1 arquivo regular omitido por tamanho)
            p1, p2 = d/"parcial1", d/"parcial2"
            for p_dir, h_map, om_map in (
                (p1, {"ok.txt": estudo.sha(za)}, {"grande.bin": "tamanho", "docs/": "diretorio"}),
                (p2, {"ok.txt": estudo.sha(za)}, {"grande.bin": "tamanho", "docs/": "diretorio"}),
            ):
                p_dir.mkdir()
                inv = p_dir/"inventario.json"
                estudo.save(inv, {"membros": {"ok.txt": 3, "grande.bin": 99, "docs/": 0},
                                  "conteudo": h_map, "conteudo_omitido": om_map})
                estudo.save(p_dir/"resumo.json", dict(tipo="zip", modo="somente-inventario", sha256="x",
                                                      fontes=[], evidencias=[], inventario_sha256=estudo.sha(inv)))
            diff_p = comparar.comparar(p1, p2)
            self.assertEqual(diff_p["cobertura"]["estado"], "parcial")
            self.assertEqual(diff_p["cobertura"]["taxa_arquivos"], "1/2")
            self.assertEqual(diff_p["cobertura"]["omitidos_por_motivo"]["anterior"], {"tamanho": 1, "diretorio": 1})

            # --somente-inventario não muda silenciosamente de família (ex.: IPA)
            ipa = d/"app.ipa"
            self._criar_zip(ipa, [("Payload/A.app/Info.plist", plistlib.dumps({"CFBundleIdentifier": "x"}))])
            r_bad = self._run("estudo.py", "--somente-inventario", ipa, "--json", env=sem_env)
            self.assertEqual(r_bad.returncode, 2)
            self.assertEqual(self._json_unico(r_bad)["erro"]["fase"], "triagem")

    def test_manifesto_exportacao_saneada_adulteracao_e_limpeza(self):
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d = Path(td)/"CLIENTE_SECRETO_XYZ"
            d.mkdir()
            ipa = d/"amostra_confidencial_999.ipa"
            plist = plistlib.dumps({"CFBundleIdentifier": "br.privado.MARCADOR_ID_777",
                                    "CFBundleShortVersionString": "1.0"})
            self._criar_zip(ipa, [
                ("Payload/App.app/Info.plist", plist),
                ("segredo_conteudo_888.txt", b"TEXTO_BRUTO_PRIVADO_666"),
            ])
            hash_privado = estudo.sha(ipa)
            r = self._run("estudo.py", ipa, "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            j = self._json_unico(r)
            pasta = estudo.BASE/j["pasta"]
            self.addCleanup(lambda p=pasta: __import__("shutil").rmtree(p, ignore_errors=True))

            # Manifesto privado e estado final coerentes
            man = json.loads((pasta/"manifesto.json").read_text("utf8"))
            est = json.loads((pasta/"estado.json").read_text("utf8"))
            self.assertEqual(man["esquema"], "reverce.manifesto.v1")
            self.assertEqual(est["manifesto_sha256"], estudo.sha(pasta/"manifesto.json"))

            # Prévia e exportação compartilhável sem nenhum marcador privado
            r_exp = self._run("estudo.py", "--exportar", pasta, "--json")
            self.assertEqual(r_exp.returncode, 0, r_exp.stderr)
            j_exp = self._json_unico(r_exp)
            self.assertTrue(j_exp["previa"])
            texto_exp = json.dumps(j_exp["resumo_exportavel"], ensure_ascii=False)
            for marcador in ("CLIENTE_SECRETO_XYZ", "amostra_confidencial_999", "MARCADOR_ID_777",
                             "segredo_conteudo_888", "TEXTO_BRUTO_PRIVADO_666", hash_privado):
                self.assertNotIn(marcador, texto_exp)
            self.assertTrue(j_exp["resumo_exportavel"]["compartilhavel"])
            self.assertFalse(j_exp["resumo_exportavel"]["envio_automatico"])

            # Comparação distingue estudo novo de estudo legado
            legado = Path(td)/"legado"
            legado.mkdir()
            for nome in ("resumo.json", "inventario.json", "estudo.md"):
                (legado/nome).write_bytes((pasta/nome).read_bytes())
            diff_orig = comparar.comparar(legado, pasta)
            self.assertEqual(diff_orig["origem_estudos"], {"anterior": "legado", "atual": "novo"})

            # Adulteração de saída em cópia é detectada por comparar e exportar
            copia = Path(td)/"copia_adulterada"
            __import__("shutil").copytree(pasta, copia)
            (copia/"estudo.md").write_text("adulterado\n", encoding="utf8")
            self.assertEqual(self._run("comparar.py", pasta, copia, "--json").returncode, 4)
            self.assertEqual(self._run("estudo.py", "--exportar", copia, "--json").returncode, 4)

            # Retenção explícita: recusa fora de resultados/ e remove somente a pasta autorizada
            self.assertEqual(self._run("estudo.py", "--limpar", copia, "--json").returncode, 2)
            self.assertTrue(copia.exists())
            r_limp = self._run("estudo.py", "--limpar", pasta, "--json")
            self.assertEqual(r_limp.returncode, 0, r_limp.stderr)
            self.assertTrue(self._json_unico(r_limp)["removido"])
            self.assertFalse(pasta.exists())

    def test_limites_recursos_timeout_saida_e_fronteira_coleta(self):
        import time
        from conteudo import Orcamento
        # 1. Timeout encerra processo sintético inerte sem travar
        t0 = time.monotonic()
        with self.assertRaises(estudo.ErroCLI) as ctx:
            estudo.executar_controlado([sys.executable, "-c", "import time; time.sleep(30)"], timeout_s=0.4)
        self.assertEqual(ctx.exception.codigo, 5)
        self.assertLess(time.monotonic() - t0, 5.0)

        # 2. Teto de bytes de saída interrompe processo barulhento
        with self.assertRaises(estudo.ErroCLI) as ctx_out:
            estudo.executar_controlado([sys.executable, "-c", "print('A' * 100000)"], timeout_s=5.0, max_saida=1024)
        self.assertEqual(ctx_out.exception.codigo, 5)

        # 3. Limite exato vs valor seguinte no orçamento de coleta + estado 'limite' preservando original
        import io
        b = Orcamento(max_membro=4, max_total=4, segundos=10)
        self.assertIsNotNone(b.calcular(io.BytesIO(b"1234"), 4)[0])
        self.assertEqual(Orcamento(max_membro=4, max_total=10, segundos=10).calcular(io.BytesIO(b"12345"), 5),
                         (None, "tamanho"))

        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d = Path(td)
            z = d/"alvo.zip"
            self._criar_zip(z, [("a.txt", b"ok")])
            antes_sha = estudo.sha(z)
            out_local = d/"resultados"
            out_local.mkdir()
            from unittest.mock import patch
            def motor_lento(dest, q, timeout_s=300.0):
                return estudo.executar_controlado([sys.executable, "-c", "import time; time.sleep(30)"],
                                                  timeout_s=timeout_s, fase="motor")
            with patch.object(estudo, "OUT", out_local), patch.object(estudo, "iniciar_rea", motor_lento):
                with self.assertRaises(estudo.ErroCLI) as ctx_est:
                    estudo.estudar(z, emitir=False, timeout_s=0.4)
            self.assertEqual(ctx_est.exception.codigo, 5)
            self.assertEqual(estudo.sha(z), antes_sha)
            pastas = list(out_local.iterdir())
            self.assertEqual(len(pastas), 1)
            est = json.loads((pastas[0]/"estado.json").read_text("utf8"))
            self.assertEqual(est["status"], "limite")
            with self.assertRaises(estudo.ErroCLI) as ctx_cmp:
                comparar.comparar(pastas[0], pastas[0])
            self.assertEqual(ctx_cmp.exception.codigo, 4)

    def test_distribuicao_preserva_relatorio_publico_sem_resultados_privados(self):
        import distribuicao
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            raiz = Path(td)
            for rel in ("equipe/resultados/publico.json", "resultados/privado.json"):
                alvo = raiz/rel
                alvo.parent.mkdir(parents=True, exist_ok=True)
                alvo.write_text("{}", encoding="utf8")
            self.assertEqual(distribuicao.listar_nucleo(raiz),
                             ["equipe/resultados/publico.json"])

    def test_distribuicao_leve_verificavel(self):
        import distribuicao
        with tempfile.TemporaryDirectory(dir=estudo.TMP) as td:
            d = Path(td)
            z = d/"reverce-all-tec-leve.zip"
            res = distribuicao.gerar_pacote(z)
            self.assertLess(res["zip_bytes"], distribuicao.LIMITE_PACOTE_BYTES)
            self.assertTrue(Path(res["sha256_arquivo"]).is_file())
            ver = distribuicao.verificar_pacote(z, executar_suite=False)
            self.assertTrue(ver["ok"])
            self.assertEqual(ver["links_quebrados"], 0)
            # Extrai em pasta nova e roda exercício CSV + diagnóstico local sem a árvore original
            extraido = d/"limpa"
            with zipfile.ZipFile(z) as zf:
                zf.extractall(extraido)
            self.assertFalse((extraido/"apresentacao").exists())
            self.assertFalse((extraido/"midia-divulgacao").exists())
            r_mut = subprocess.run([sys.executable, "-B", "-X", "utf8", "biblioteca/mutacoes.py"],
                                   cwd=extraido, capture_output=True, text=True, encoding="utf8", timeout=30)
            self.assertEqual(r_mut.returncode, 0, r_mut.stderr)
            r_diag = subprocess.run([sys.executable, "-B", "-X", "utf8", "estudo.py", "--diagnostico-local", "--json"],
                                    cwd=extraido, capture_output=True, text=True, encoding="utf8", timeout=30)
            self.assertEqual(r_diag.returncode, 0, r_diag.stderr)
            self.assertTrue(json.loads(r_diag.stdout.strip())["ok"])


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


def load_tests(loader, tests, pattern):
    from biblioteca import test_exportar, test_web_local
    suite = unittest.TestSuite([tests])
    suite.addTests(loader.loadTestsFromModule(test_exportar))
    suite.addTests(loader.loadTestsFromModule(test_web_local))
    return suite


if __name__=="__main__":
    estudo.TMP.mkdir(exist_ok=True)
    if "--integrar" in sys.argv:
        integrar()
    else:
        filtros = [a for a in sys.argv[1:] if not a.startswith("-")]
        if filtros:
            unittest.main()
        else:
            loader = unittest.defaultTestLoader
            suite = loader.discover(str(estudo.BASE), pattern="test*.py")
            runner = unittest.TextTestRunner(verbosity=2 if "-v" in sys.argv else 1)
            res = runner.run(suite)
            raise SystemExit(0 if res.wasSuccessful() else 1)
