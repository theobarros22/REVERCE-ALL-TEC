# Procedência dos materiais

Produção: 17/12/2026. Projeto: REVERCE-ALL-TEC.

## Arte e composição

- As três imagens em filme/assets foram geradas por IA nesta produção: laboratório com cubo em camadas, inspeção óptica de evidências e dois ambientes separados por uma parede. Não representam instalações físicas, imagens do programa em execução nem resultados de análise.
- A capa combina a primeira imagem com texto e símbolo próprios. O infográfico e o símbolo foram desenhados em SVG editável para este projeto.
- Não foi fornecida imagem de produto comercial, código recuperado ou binário de terceiro à geração dessas cenas.
- Não se presume exclusividade autoral sobre saídas de IA. O material é destinado à apresentação deste projeto, sujeito aos termos aplicáveis da ferramenta de geração.
- Os novos arquivos de composição, textos e utilitários seguem a [licença MIT do repositório](../LICENSE). Dependências externas mantêm as próprias licenças.

## Direção e ferramentas

- [Brag](https://github.com/latent-spaces/brag): referência de fluxo para roteiro, materiais, movimento e texto de divulgação. Projeto externo sob MIT; não é o motor de engenharia reversa.
- Hyperframes 0.10.46: composição e renderização HTML. As cenas foram escritas para esta apresentação. O pacote e suas dependências ficam fora do Git.
- GSAP 3.15.0: dependência de animação resolvida por CDN. Consulte os termos da distribuição antes de incorporar o pacote em outro produto.
- Inter e Space Mono: fontes resolvidas pelo renderizador, sem distribuição dos arquivos de fonte neste diretório.
- Chrome e FFmpeg: renderização e acabamento locais; não são distribuídos no repositório.

## Voz e trilha

Narração sintética local: kokoro-onnx 0.4.7, voz pm_alex, idioma pt-br, velocidade 1.02. Não é imitação ou clonagem da voz do usuário. Duração do WAV entregue: 18,261 segundos; início na edição: 0,8 segundo.

O [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) declara licença MIT para o código e Apache 2.0 para o modelo. O [cartão do Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) também identifica os pesos como Apache 2.0. Pesos e pacotes não estão incluídos neste commit.

Para sintetizar uma nova fala, crie um ambiente Python em L:, instale kokoro-onnx 0.4.7 e soundfile, obtenha os arquivos oficiais de modelo e vozes e use:

```python
from kokoro_onnx import Kokoro
import soundfile as sf
from pathlib import Path

# Caminhos locais; obtenha os arquivos na distribuição oficial do kokoro-onnx.
k = Kokoro(r"L:\temp\modelos\kokoro-v1.0.onnx", r"L:\temp\modelos\voices-v1.0.bin")
text = Path("narracao.txt").read_text(encoding="utf-8")
audio, sample_rate = k.create(text, voice="pm_alex", speed=1.02, lang="pt-br")
sf.write("filme/assets/narracao.wav", audio, sample_rate)
```

O exemplo é uma instrução de retomada, não o comando literal executado pelo renderizador. A geração entregue usou a interface de áudio do Hyperframes com os mesmos parâmetros e os pesos oficiais em cache no L:.

A trilha foi sintetizada localmente por [criar-trilha.py](filme/criar-trilha.py), usando ondas, envelopes e pulsos determinísticos. Não contém música de catálogo nem gravação comercial. O arquivo de 26 segundos é recortado e recebe fades na composição de 24 segundos.

## Evidências e limites

A tela de terminal do filme refere-se ao resultado real de 30 testes locais, executados nesta produção. Veja [VALIDACAO.md](VALIDACAO.md). Não é uma demonstração de todos os formatos ou um benchmark de investigação.

A geração externa de vídeo foi apenas cotada e não foi submetida por falta de saldo suficiente. O vídeo entregue é uma animação de imagens estáticas com gráficos e áudio locais.

Nenhum material foi publicado no X por este trabalho.
