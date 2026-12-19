"""Piloto offline. A busca usa apenas imagens e sons. EDL e multicam pontuam depois."""
import argparse
import array
import csv
import hashlib
import json
import math
import re
import statistics as stats
import subprocess
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
FPS, VIDEO, AUDIO = 24000 / 1001, 4, 50
PIX = 16 * 9
JANELAS_AUDIO, SEGUNDOS_JANELA, BLOCOS_DIFERENCA = 7, 8, 2
MIN_VALORES_UTEIS = JANELAS_AUDIO * SEGUNDOS_JANELA * AUDIO  # 2.800 valores úteis (2.802 blocos = 56,04 s)


def ffmpeg(path, *opts):
    return subprocess.check_output(["ffmpeg", "-nostdin", "-hide_banner", "-v", "error",
        "-xerror", "-protocol_whitelist", "file,pipe", "-threads", "2", "-i", str(path),
        *opts, "pipe:1"], timeout=180)


def quadros(path):
    raw = ffmpeg(path, "-map", "0:v:0", "-an", "-vf",
                 f"fps={VIDEO},scale=16:9:flags=area,format=gray", "-f", "rawvideo", "-pix_fmt", "gray")
    if not raw or len(raw) % PIX:
        raise ValueError(f"Quadros incompletos em {path.name}")
    return [raw[i:i+PIX] for i in range(0, len(raw), PIX)]


def envelope_pcm(pcm):
    # Amplitude em escala logarítmica a cada 20 ms; diferença com 2 blocos anteriores reduz 2 valores.
    n = 8000 // AUDIO
    levels = [math.log1p(math.sqrt(math.sumprod(b, b) / n))
              for i in range(0, len(pcm) - n + 1, n) if (b := pcm[i:i+n])]
    return [levels[i] - levels[i-BLOCOS_DIFERENCA] for i in range(BLOCOS_DIFERENCA, len(levels))]


def envelope(path):
    # O áudio dos proxies fica em memória. Amplitude em escala logarítmica a cada 20 ms.
    raw = ffmpeg(path, "-map", "0:a:0", "-vn", "-af", "highpass=f=160", "-ac", "1",
                 "-ar", "8000", "-f", "s16le")
    return envelope_pcm(array.array("h", raw))


def alinhar(a, b):
    """Estima t_b - t_a sem receber EDL, nomes de câmeras ou sincronismo prévio."""
    n = SEGUNDOS_JANELA * AUDIO
    minimo_s = (MIN_VALORES_UTEIS + BLOCOS_DIFERENCA) / AUDIO
    if min(len(a), len(b)) < MIN_VALORES_UTEIS:
        return {
            "offset": None,
            "motivo": "audio_curto",
            "detalhe": (f"mínimo de {MIN_VALORES_UTEIS} valores úteis "
                        f"({minimo_s:.2f} s considerando {BLOCOS_DIFERENCA} blocos iniciais da diferença); "
                        f"recebido {min(len(a), len(b))}"),
            "suporte": 0,
            "janelas": [],
        }
    sums, squares = [0.], [0.]
    for x in b:
        sums.append(sums[-1] + x)
        squares.append(squares[-1] + x*x)
    scales = [math.sqrt(max(0., squares[i+n]-squares[i] - (sums[i+n]-sums[i])**2/n))
              for i in range(len(b)-n+1)]
    hits = []
    for k in range(JANELAS_AUDIO):
        start = (2*k+1)*len(a)//(2*JANELAS_AUDIO) - n//2
        window = a[start:start+n]
        mu = stats.fmean(window)
        centered = [x-mu for x in window]
        norm = math.sqrt(math.sumprod(centered, centered))
        if norm < 1e-6:
            continue
        scores = [math.sumprod(centered, b[i:i+n])/(norm*scale) if scale > 1e-6 else 0.
                  for i, scale in enumerate(scales)]
        peak = max(scores)
        j = scores.index(peak)
        second = max(s for i,s in enumerate(scores) if abs(i-j) >= AUDIO)
        hits.append({"t": start/AUDIO, "delta": (j-start)/AUDIO, "r": round(peak, 4),
                     "margem": round(peak-second, 4)})
    # Recusa silêncio, repetições e picos inconsistentes (mantendo limiares originais).
    reliable = [h["delta"] for h in hits if h["r"] >= .25 and h["margem"] >= .05]
    groups = [[v for v in reliable if abs(x-v) <= .08] for x in reliable]
    best = max(groups, key=len, default=[])
    ok = len(best) >= 3 and 2*len(best) > len(reliable)
    if ok:
        motivo = None
    elif not hits:
        motivo = "silencio"
    elif not reliable:
        if any(h["r"] >= .25 and h["margem"] < .05 for h in hits):
            motivo = "repeticao_ou_pico_ambiguo"
        else:
            motivo = "correlacao_fraca"
    else:
        motivo = "janelas_inconsistentes"
    return {"offset": stats.median(best) if ok else None, "motivo": motivo, "suporte": len(best), "janelas": hits}


def localizar(render, t, fontes):
    # Localiza um plano pela vizinhança de três amostras, sem filtrar por câmera.
    i = int(t*VIDEO)
    if not 0 <= i < len(render):
        raise ValueError("Consulta fora do render")
    votos = []
    for d in (0, -1, 1):
        if 0 <= i+d < len(render):
            q = render[i+d]
            _, cam, j = min((sum(abs(x-y) for x,y in zip(q,f)), cam, j)
                            for cam, frames in fontes.items() for j,f in enumerate(frames))
            votos.append((cam, (j-d+.5)/VIDEO))
    cam = stats.mode(c for c,_ in votos)
    return cam, stats.median(s for c,s in votos if c == cam)


def segundos(tc):
    h,m,s,f = map(int, tc.split(":"))
    if f >= 24 or m >= 60 or s >= 60:
        raise ValueError("Esperado timecode NDF nominal de 24 fps")
    return (((h*60+m)*60+s)*24+f)/FPS


def camera(name, keys):
    stem = Path(name.strip()).stem
    matches = [k for k in keys if k == stem or ("_" in k and stem.startswith(k.split("_",1)[0]+"_") and f"_{k.split('_',1)[1]}_" in stem)]
    if len(matches) > 1:
        raise ValueError("Identificação de câmera ambígua")
    return matches[0] if matches else None


def cortes_detalhado(text, keys):
    if "NON-DROP FRAME" not in text:
        raise ValueError("Este piloto exige EDL NDF a 24000/1001")
    raw = re.findall(r"(?m)^(\d+)\s+\S+\s+V\s+C\s+([\d:]+)\s+([\d:]+)\s+([\d:]+)\s+([\d:]+)\s*\n\* FROM CLIP NAME: ([^\r\n]+)", text)
    reconhecidos, excluidos = [], []
    for cut, *tc, src in raw:
        cam = camera(src, keys)
        if cam is None:
            excluidos.append({"corte": cut, "origem": src.strip(), "motivo": "camera_nao_reconhecida"})
        else:
            reconhecidos.append((cut, cam, *map(segundos, tc)))
    return reconhecidos, excluidos


def cortes(text, keys):
    return cortes_detalhado(text, keys)[0]


def selecionar_amostra(total, quantidade):
    if not 2 <= quantidade <= total:
        raise ValueError(f"Selecione de 2 a {total} cortes")
    return {round(i*(total-1)/(quantidade-1)) for i in range(quantidade)}


def executar(root, proxy, quantidade=20):
    paths = {p.stem.removesuffix("_proxy"):p for p in sorted(proxy.glob("*_proxy.mp4"))}
    if len(paths) < 2:
        raise ValueError("São necessários dois ou mais proxies MP4 com áudio")
    edl, sync, video = root/"timeline.edl", root/"multicam.json", root/"video_1080.mp4"
    selected, excluidos = cortes_detalhado(edl.read_text("utf-8-sig"), paths)
    sample = selecionar_amostra(len(selected), quantidade)
    contagem_cortes = {
        "lidos": len(selected) + len(excluidos),
        "reconhecidos": len(selected),
        "excluidos": len(excluidos),
        "amostrados": len(sample),
        "restantes": len(selected) - len(sample),
        "descartados": excluidos,
    }
    out = BASE/"resultados"
    out.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="midia-", dir=out))
    print(dest, flush=True)
    hashes = {}
    for f in [video, edl, sync, *paths.values()]:
        with f.open("rb") as s:
            hashes[f.name] = hashlib.file_digest(s, "sha256").hexdigest()
    audio = {k:envelope(p) for k,p in paths.items()}
    ref = next(iter(paths))
    pares = {k:alinhar(audio[ref], audio[k]) for k in paths if k != ref}
    offsets = {ref:0., **{k:v["offset"] for k,v in pares.items()}}
    print("Deslocamentos estimados pelo áudio", offsets, flush=True)
    fontes = {k:quadros(p) for k,p in paths.items()}
    render = quadros(video)
    consultas = [(a+b)/2 for _,_,_,_,a,b in selected]
    palpites = [localizar(render, t, fontes) for t in consultas]
    # Os tempos de referência de multicam só entram na pontuação.
    gold = json.loads(sync.read_text("utf-8-sig"))
    rel = {camera(gold["mestre"], paths):(0., 1.)}
    for c in gold["cameras"]:
        if c["status"] == "OK":
            rel[camera(c["arquivo"], paths)] = (c["desloc_s"], 1+(c.get("deriva_ppm") or 0)*1e-6)
    rows = []
    for i, ((cut,orig,start,end,rin,_), (cam,tempo), t) in enumerate(zip(selected,palpites,consultas)):
        if orig not in rel:
            raise ValueError(f"Sem referência para {orig}")
        o,d = rel[orig]
        mestre = (start + t - rin - o)/d
        hit = cam == orig and start <= tempo < end
        for alt in sorted(set(paths)-{orig}):
            if alt not in rel:
                raise ValueError(f"Sem referência para {alt}")
            real = mestre*rel[alt][1] + rel[alt][0]
            valid = 0 <= real < len(fontes[alt])/VIDEO
            guess = None
            if alt != cam and offsets[cam] is not None and offsets[alt] is not None:
                predicted = tempo + offsets[alt] - offsets[cam]
                if 0 <= predicted < len(fontes[alt])/VIDEO:
                    guess = predicted
            error = abs(guess-real) if guess is not None and valid else None
            rows.append(dict(corte=cut, amostra=i in sample, origem=orig, detectada=cam,
                acerto_fonte=hit, consulta_s=round(t,4), fonte_s=tempo, outra=alt,
                coberta=valid, previsto_s=guess, referencia_s=round(real,4),
                erro_s=round(error,4) if error is not None else None,
                acerto_2s=hit and error is not None and error <= 2))
    with (dest/"cortes.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    def resumo(amostra):
        subset = [r for r in rows if r["amostra"] == amostra]
        covered = [r for r in subset if r["coberta"]]
        errors = [r["erro_s"] for r in covered if r["erro_s"] is not None]
        count = lambda rs: len({r["corte"] for r in rs})
        return {"cortes":count(subset), "fontes_corretas":count(r for r in subset if r["acerto_fonte"]),
                "cortes_com_alternativa":count(covered), "cortes_com_acerto_2s":count(r for r in covered if r["acerto_2s"]),
                "pares_cobertos":len(covered), "pares_acerto_2s":sum(r["acerto_2s"] for r in covered),
                "sem_previsao":len(covered)-len(errors), "erro_mediano_s":stats.median(errors) if errors else None,
                "erro_maximo_s":max(errors,default=None)}
    report = {"contagem_cortes":contagem_cortes, "amostra":resumo(True), "restantes":resumo(False),
              "referencia_audio":ref, "estimativas":pares, "sha256":hashes,
              "ffmpeg":subprocess.check_output(["ffmpeg","-version"], text=True).splitlines()[0]}
    (dest/"metricas.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), "utf8")
    print(report["amostra"], report["restantes"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pasta",type=Path)
    p.add_argument("proxies",type=Path)
    p.add_argument("--quantidade", type=int, default=20)
    args = p.parse_args()
    executar(args.pasta, args.proxies, args.quantidade)
