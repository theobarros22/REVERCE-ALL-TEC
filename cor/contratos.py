"""Ensaio de LUT e exemplo local de mescla parcial de parâmetros."""
from pathlib import Path
from itertools import product
import subprocess, os, tempfile, json

def executar(pasta, *args, dados=None):
    p=subprocess.run(args, cwd=pasta, input=dados, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                     timeout=120, env=dict(os.environ,TEMP=str(pasta),TMP=str(pasta),
                     PYTHONDONTWRITEBYTECODE="1"))
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors="replace")[-1600:] + p.stdout.decode(errors="replace")[-600:])
    return p.stdout


def video(pasta):
    # Entrada YUV neutra em 12 faixas de 160 px. Apenas níveis legais e interiores.
    niveis = (16,23,37,55,79,94,116,145,178,201,221,235)
    entrada = b"".join(bytes([y])*160 for y in niveis)*1080 + bytes([128])*(1920*540)
    for nome,ganho in [("identidade",1),("escala",.75)]:
        with (pasta/(nome+".cube")).open("w", encoding="ascii") as out:
            out.write("LUT_3D_SIZE 2\n")
            for b,g,red in product((0,ganho),repeat=3):
                out.write(f"{red} {g} {b}\n")
    resultados={}
    for nome,arquivo,fator in [("origem","escala.cube",.75),
                              ("substituir","identidade.cube",1),
                              ("desligar",None,1)]:
        vf = "lut3d="+arquivo if arquivo else "null"
        assert vf.count("lut3d=")==int(nome!="desligar")
        raw=executar(pasta,"ffmpeg","-v","error","-f","rawvideo","-pix_fmt","yuv420p",
                     "-s","1920x1080","-i","pipe:0","-vf",vf,"-frames:v","1","-pix_fmt","yuv420p",
                     "-f","rawvideo","pipe:1",dados=entrada)
        assert len(raw)==len(entrada)
        ys=[raw[540*1920+80+i*160] for i in range(12)]
        err=max(abs(obt-round(16+(y-16)*fator)) for y,obt in zip(niveis,ys))
        resultados[nome]=dict(Y=ys,erro_maximo_Y=err)
        if err>2:
            raise ValueError(resultados)
    return dict(entrada=niveis,casos=resultados)


def foto():
    base = dict(recorte=[0.1,0.8],temperatura=5100,exposicao=0.45,saturacao=3)
    ajuste = dict(contraste=7,saturacao=-6)
    novo = base | ajuste
    assert novo | ajuste == novo and novo["saturacao"] == -6
    assert all(novo[k]==base[k] for k in base.keys()-ajuste.keys())
    return novo


if __name__=="__main__":
    if not __debug__: raise ValueError("Use Python sem -O")
    with tempfile.TemporaryDirectory() as work:
        pasta=Path(work)
        print(json.dumps(dict(video=video(pasta),foto=foto()),indent=2))
