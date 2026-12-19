"""Referência de busca por imagem para comparar com a medição híbrida."""
from pathlib import Path
import argparse
import json
import tempfile
from midia import BASE, VIDEO, quadros, cortes_detalhado, selecionar_amostra, camera


def melhores(quadro, fontes, excluir=None):
    ordem = sorted((sum(abs(x-y) for x,y in zip(quadro,f)),cam,j/VIDEO)
                   for cam,frames in fontes.items() if cam!=excluir for j,f in enumerate(frames))
    resultado = []
    for _,cam,t in ordem:
        if all(cam!=c or abs(t-u)>=2 for c,u in resultado):
            resultado.append((cam,t))
            if len(resultado)==3:
                break
    return resultado


def executar(evento, proxies, quantidade):
    fontes = {p.stem.removesuffix("_proxy"):quadros(p) for p in sorted(proxies.glob("*_proxy.mp4"))}
    render = quadros(evento/"video_1080.mp4")
    itens, excluidos = cortes_detalhado((evento/"timeline.edl").read_text("utf-8-sig"), fontes)
    amostra = sorted(selecionar_amostra(len(itens), quantidade))
    rel = {}
    if (evento/"multicam.json").is_file():
        meta = json.loads((evento/"multicam.json").read_text("utf8"))
        rel[camera(meta["mestre"],fontes)] = (0,1)
        for item in meta["cameras"]:
            if item["status"]=="OK":
                rel[camera(item["arquivo"],fontes)] = (item["desloc_s"],1+(item.get("deriva_ppm") or 0)*1e-6)
    saida = []
    for idx in amostra:
        n,orig,a,b,ini,fim = itens[idx]
        t = (ini+fim)/2
        quadro = render[int(t*VIDEO)]
        top = melhores(quadro,fontes)
        linha = dict(corte=n,tempo=t,top3=top,acerto=any(c==orig and a<=s<b for c,s in top))
        if orig in rel:
            alternativas = melhores(quadro,{c:f for c,f in fontes.items() if c in rel},orig)
            mestre = (a+t-ini-rel[orig][0])/rel[orig][1]
            linha["outras"]=[dict(camera=c,tempo=s,erro_s=abs(s-mestre*rel[c][1]-rel[c][0]))
                              for c,s in alternativas]
        saida.append(linha)
    pasta = BASE/"resultados"
    pasta.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="visual-",dir=pasta))/"busca.json"
    dest.write_text(json.dumps(saida,ensure_ascii=False,indent=2),"utf8")
    print(dest, sum(x["acerto"] for x in saida), "/", len(saida),
          f"(lidos={len(itens)+len(excluidos)}, reconhecidos={len(itens)}, excluidos={len(excluidos)})")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evento",type=Path)
    cli.add_argument("proxies",type=Path)
    cli.add_argument("--quantidade",type=int,default=20)
    executar(**vars(cli.parse_args()))
