# Apresentação cinematográfica do REVERCE-ALL-TEC

[![Decifre o invisível](social/capa.png)](video/reverce-cinema-1080p.mp4)

**[Assistir / baixar o filme em Full HD](video/reverce-cinema-1080p.mp4)** · [Infográfico](social/infografico.png) · [Texto pronto para X](share-copy.txt) · [Validação](VALIDACAO.md)

Filme de 24 segundos sobre o método do laboratório, com voz sintética em português, trilha original, três imagens conceituais e gráficos próprios. As cenas animam imagens estáticas com movimentos de câmera e tipografia; não são uma filmagem do software nem uma simulação 3D. O resultado real da suíte aparece separado das metáforas visuais.

## Materiais

| Arquivo | Uso |
|---|---|
| [MP4 1920 × 1080](video/reverce-cinema-1080p.mp4) | Publicação de vídeo e apresentação |
| [Capa 1600 × 900](social/capa.png) | GitHub e postagem com imagem |
| [Infográfico 1600 × 2050](social/infografico.png) | Explicar a investigação e a entrega ao executor |
| [Infográfico editável](social/infografico.svg) | Adaptar texto, cores e diagrama |
| [Símbolo SVG](social/simbolo.svg) e [PNG](social/simbolo.png) | Identidade visual |
| [Laboratório](filme/assets/laboratorio-original.png), [evidências](filme/assets/evidencias-original.png), [ambientes independentes](filme/assets/salas-independentes-original.png) | Artes conceituais originais |
| [Narração](narracao.txt) | Transcrição integral da fala |
| [Composição HTML](filme/index.html) e [cenas](filme/compositions/) | Editar enquadramento, textos e movimento |
| [Roteiro](brag-plan.md) e [brief](composition-brief.md) | Direção e critérios criativos |
| [Fontes e licenças](FONTES-E-LICENCAS.md) | Origem dos materiais e ferramentas |

## Reproduzir no Windows, mantendo a produção em L:

Pré-requisitos: Node.js, Python 3.14, Chrome, FFmpeg e FFprobe já disponíveis. As ferramentas instaladas no sistema podem ser usadas; caches, ambiente Python, dependências de produção e saídas ficam em L:.

Na raiz desta pasta:

```powershell
. .\filme\ambiente.ps1
Set-Location .\filme
npx --yes hyperframes@0.10.46 check
npx --yes hyperframes@0.10.46 preview --background
```

Abra a URL informada pela prévia. O renderizador resolve as fontes e o GSAP; verificação e renderização podem exigir rede para resolver GSAP e fontes. Os WAV e as imagens estão versionados, portanto não é necessário gerar novamente os materiais para exportar.

Para exportar o MP4 com uma imagem legível no primeiro quadro:

```powershell
# Execute na pasta apresentacao:
.\exportar-video.ps1
```

O script usa um arquivo intermediário em L:\temp, exporta a capa a partir do segundo 2 e coloca essa imagem apenas no primeiro quadro. A duração, a narração e a trilha são preservadas. Não sobrescreva um render em andamento.

Para recriar as imagens de publicação:

```powershell
. .\filme\ambiente.ps1
npm install --prefix L:\temp\reverce-social-tools --no-package-lock puppeteer-core@25.19.0
node .\exportar-social.mjs L:\temp\reverce-social-tools\node_modules\puppeteer-core
```

A exportação entregue usou puppeteer-core 25.19.0, dependência já instalada pelo Hyperframes 0.10.46, sem baixar outro navegador. O script aceita o caminho desse módulo como argumento e usa o Chrome instalado.

Para mudar a voz, leia [as instruções e a procedência](FONTES-E-LICENCAS.md). Para recriar somente a trilha, na pasta filme execute `python -B criar-trilha.py`. Depois rode novamente a verificação e a exportação.

## Retomada por outro agente

1. Preserve o motor e os materiais antigos de divulgação.
2. Leia DECISIONS.md, VALIDACAO.md e FONTES-E-LICENCAS.md.
3. Mude somente a cena ou o material solicitado; revise quadros nos pontos alterados.
4. Confira dimensões, texto, áudio, decodificação do vídeo e o conteúdo do commit.
5. Abra um PR próprio. A postagem no X continua dependendo da decisão do responsável.

O infográfico apresenta o fluxo de trabalho. A separação efetiva entre analista e reconstrutor precisa de uma validação própria do ambiente; a imagem não comprova isolamento.
