# Validação da apresentação — 17/12/2026

## Escopo e resultado

Produção de mídia no Windows. O motor de engenharia reversa não foi alterado. O conjunto foi preparado em L:\PROJETOS\rea-biblioteca-publicacao, na branch feat/apresentacao-cinematografica. O PR de isolamento não faz parte desta entrega.

| Verificação executada | Resultado real |
|---|---|
| Suíte do projeto: `python -B -X utf8 testes.py -v` | 30 testes, 2,128 s, OK; código 0 |
| Hyperframes 0.10.46: composição | Relatório aprovado; veja [JSON](video/check-final.json) |
| Render do filme | Código 0; 720 quadros; 24 segundos |
| FFprobe do MP4 final | 1920 × 1080, 30/1 fps, H.264, yuv420p |
| Áudio no MP4 final | AAC, 48.000 Hz, estéreo |
| Duração e tamanho finais | 24,000 s; 10.264.126 bytes |
| FFmpeg: decodificação integral com `-v error -xerror` | Código 0; nenhum erro de decodificação |
| FFmpeg volumedetect | Média -23,9 dB; pico amostral -2,4 dB |
| Capa | PNG 1600 × 900 |
| Infográfico | PNG 1600 × 2050; SVG editável incluído |
| Símbolo | PNG 512 × 512; SVG editável incluído |
| Utilitário de imagem: `node --check exportar-social.mjs` | Código 0 |
| Utilitário de vídeo: análise de sintaxe PowerShell | Nenhum erro |
| Texto para X | 228 caracteres usando contagem de 23 para o link |
| Revisão visual | Capa, infográfico e seis quadros do MP4 final inspecionados |

O pico acima mede amostras decodificadas, não é medição de true peak nem de loudness integrado em LUFS. Não foi feita escuta humana assistida nesta validação; a aprovação final de pronúncia e mixagem cabe ao responsável que reproduzir o vídeo.

## Evidência no filme

O terminal da terceira cena resume a execução real da suíte local: 30 testes aprovados. Trata-se de uma composição gráfica baseada no resultado, não de uma gravação de terminal. O comando abreviado exibido é `python testes.py -v`; a execução usou os parâmetros adicionais `-B -X utf8`.

Esse resultado não prova equivalência com qualquer programa externo, desempenho universal nem isolamento real entre processos. As cenas de laboratório são metáforas visuais geradas por IA. A cena de ambientes independentes inclui uma ressalva sobre a necessidade de validar o isolamento.

## Comandos de conferência

Na raiz do repositório:

```powershell
python -B -X utf8 testes.py -v
ffprobe -v error -show_entries format=duration,size:stream=codec_name,codec_type,width,height,r_frame_rate,nb_frames,sample_rate,channels,pix_fmt -of json .\apresentacao\video\reverce-cinema-1080p.mp4
ffmpeg -v error -xerror -i .\apresentacao\video\reverce-cinema-1080p.mp4 -f null NUL
ffmpeg -hide_banner -i .\apresentacao\video\reverce-cinema-1080p.mp4 -vn -af volumedetect -f null NUL
```

As chamadas externas desta produção foram executadas pelo RTK. [exportar-video.ps1](exportar-video.ps1) registra as opções de renderização e acabamento. O [contato visual](video/revisao/contact-sheet.jpg) foi extraído do MP4 final, nos quadros 0, 60, 195, 345, 510 e 660.

A composição foi verificada antes da renderização sem erros ou avisos. A gravação do relatório foi repetida após a exportação para preservar o resultado JSON fora da pasta temporária do renderizador.

## Limitações e continuidade

- A animação move imagens estáticas; não há vídeo generativo de personagens ou simulação física.
- A voz é sintética em português e a trilha foi sintetizada localmente.
- A primeira revisão de composição apontou textos pequenos; eles foram ampliados antes do render final.
- Não se comprou crédito nem se submeteu geração externa de vídeo.
- O pacote não altera a instalação do REA, o motor ou o isolamento do laboratório.
- A publicação no X não foi realizada. O [texto está pronto](share-copy.txt).
- A integração dos materiais na página principal é acompanhada no [PR #3](https://github.com/theobarros22/REVERCE-ALL-TEC/pull/3).
- Antes de uma revisão criativa, veja o vídeo completo. Não repita os testes do motor sem mudança ou suspeita de regressão.

## Revisão para integração — PR #3

- Revistos o diff, os utilitários, as referências de licença, a capa, o infográfico e o contato visual do MP4 final.
- Suíte Python executada novamente conforme CONTRIBUTING.md: 30 testes, 1,871 s, OK; código 0.
- FFprobe confirmou 24 segundos, 720 quadros, 1920 × 1080 a 30 fps, H.264 e AAC estéreo. A decodificação integral com FFmpeg terminou com código 0.
- Sintaxe JavaScript, Python e PowerShell conferida; links locais e assets das composições validados.
- Reutilizado o relatório de composição aprovado; os arquivos de mídia e as cenas não foram alterados nesta revisão.
- Ajustado o README principal: a capa abre o vídeo e o infográfico pode ser expandido na própria página.
- O GitHub não apresentou checks automáticos para este PR. A avaliação usa as verificações locais registradas; não se afirma aprovação de CI.
- Não foram encontrados bloqueios técnicos para esta publicação. Continua aplicável a limitação de escuta humana descrita acima.

## Revisão de simplicidade

Cada cena tem seu arquivo, e há dois utilitários pequenos de exportação. Reutilizaram-se o navegador e o FFmpeg instalados. Não foram criados um serviço, uma camada de abstração ou um motor novo. Caches e dependências ficam fora do Git. A revisão removeu um import não utilizado.
