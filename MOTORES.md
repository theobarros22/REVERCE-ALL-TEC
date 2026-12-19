# Guia dos motores

Trabalhe com amostras locais autorizadas, pequenas e descartáveis. Preserve SHA-256 e versão. O suporte a um formato descreve uma leitura delimitada. Um nome de biblioteca ou uma declaração de manifesto nunca basta para comprovar uso em execução.

## 1. Software, site e aplicativo

```powershell
python -B -X utf8 estudo.py
python -B -X utf8 estudo.py 'D:\Amostras\pagina.zip' --foco calculo --maximo 3
python -B -X utf8 estudo.py 'D:\Amostras\app.asar' --foco editor
python -B -X utf8 estudo.py 'D:\Amostras\modulo.dll'
python -B -X utf8 estudo.py 'D:\Amostras\pacote.apk'
python -B -X utf8 estudo.py 'D:\Amostras\pesos.safetensors'
python -B -X utf8 comparar.py 'resultados\leitura-a' 'resultados\leitura-b'
```

Os caminhos são exemplos. Substitua os dois últimos diretórios pelos nomes impressos nas leituras. O diagnóstico sem alvo informa o catálogo do processo iniciado pelo cliente local. Observe um fluxo web autorizado com o navegador do agente ou Playwright já configurado, se disponível. Para o leitor offline, forneça os arquivos HTML e JS em ZIP. O comando `estudo.py` não recebe URL.

| Entrada | Método | Fronteira da evidência |
|---|---|---|
| PE, ELF | Identificação do formato, separação do diretório CLR e seleção do leitor | Procedimento nativo selecionado ou metadados .NET |
| ASAR | Índice local e seleção JS, CJS ou MJS | Módulos escolhidos. Ausência de IPC na seleção não vale para o aplicativo inteiro |
| ZIP web | HTML, origens locais e análise sintática em módulos individuais | Até 500 páginas, 2 MiB por página e 24 MiB de HTML somado. Uma correção experimental em memória continua sendo hipótese |
| APK e IPA | Metadados de pacote ou plist | Sem instalação em dispositivo |
| Safetensors e GGUF | Leitura de cabeçalhos e estrutura | Sem inferência ou execução dos pesos |
| DMG e PKG | Inventário, XAR, checksum, gzip, CPIO odc, metadados e Mach-O | O fluxo automático de DMG considera um PKG único de até 2 GiB |
| ZIP genérico | Inventário e inspeção de artefato | HTML ou JS podem levar à classificação heurística de site |

Use `--foco` mais de uma vez para selecionar por trecho literal de caminho. O limite padrão é seis fontes, até 2 MiB por fonte e 4 MiB no conjunto. Os nomes temporários do ZIP podem perder relações de importação. O extrator de PKG limita o índice a 16 MiB e percorre até 100 mil membros e 5 GiB por payload. Em material desconhecido use isolamento do sistema e limites de disco e tempo adicionais.

Em `resultados/`, confira `resumo.json` e `estudo.md`. Quando gerados, consulte `inventario.json`, `sintaxe.json` e `evidencias.rea`. Uma projeção resumida pode apontar para o registro pai. O comparador confere a integridade local e compara o arquivo completo, nomes, tamanhos e SHA-256 dos membros registrados nos dois estudos. A coleta agora cobre ZIP, APK, IPA, web, ASAR e membros CPIO de PKG, além dos hashes já disponíveis em DMG. Nativos, .NET e modelos mantêm comparação do arquivo completo. `sem_hash_comum` identifica cobertura parcial; estudos antigos continuam utilizáveis com seus limites. Consulte [cobertura, orçamento e exemplos](COMPARACAO-CONTEUDO.md). Uma divergência de bytes não comprova mudança funcional.

Para reconstrução independente, siga o [fluxo de equipe](equipe/README.md): evidências privadas, SPEC saneada, revisão por regra e construtor em ambiente separado. Os modelos não provisionam isolamento.

### GhidraMCP opcional para aprofundar um nativo

Use [GHIDRA-MCP.md](GHIDRA-MCP.md) para decompilação, chamadas, referências, strings e bytes por MCP stdio. O adaptador `ghidra_mcp_leitura.py` oferece 19 ferramentas de leitura, SHA-256 obrigatório e recusa de operações de escrita. O modo headless dedicado foi validado com PE e ELF no Ghidra 12.2. Ele complementa o REA; não substitui `motor.mjs` nem comprova isolamento do reconstrutor. Veja [resultados e limites](VALIDACAO-GHIDRA-MCP.md).

## 2. Seleção de componentes e conferência

1. Leia um PKG pelo `estudo.py`. Escolha nomes exatos no inventário. Use `python -B amostra.py pacote.pkg "caminho/interno"`. O coletor atende de 1 a 16 nomes únicos de até 40 MiB cada. Ele usa nomes locais gerados e seleciona a fatia x86_64 quando reconhecida em um binário universal compatível. Consulte `hashes.json`.
2. No agente com REA, use `inspect_macho_function_starts` sobre a cópia que será aberta no Ghidra. Exporte a evidência com `export_evidence_bundle`. Confira o digest e o caminho do módulo. Use um único registro de inícios por caminho.
3. No Ghidra, abra a mesma cópia e execute `CorRefs.java` e `CorFluxo.java` com uma pasta de saída existente como primeiro argumento. O primeiro relaciona marcadores de cor e funções em `.tsv`. O segundo registra chamadas selecionadas em `.fluxo`. Um segundo argumento opcional identifica o marcador ou a função que deseja examinar localmente. Mantenha qualquer arquivo `.local` fora do Git.
4. Rode `python -B conferir.py pasta_da_amostra arquivo.rea pasta_das_tabelas`. Use o mesmo caminho local e a mesma base de endereços. Um resultado falso pode indicar realocação, cobertura parcial ou divergência de análise. Confira o endereço antes de concluir.

## 3. Expressões e unidades

```xml
<calculo>
  <e type="valor">2</e>
  <e type="valor">3</e>
  <e type="operador" args="2">+</e>
</calculo>
```

Salve como XML UTF-8 externo e rode `python -B expressoes.py exemplo.xml`. O leitor verifica a pilha após cada operador e exige uma entrada final por sequência. Uma aridade negativa, consumo acima da profundidade ou sobra de entradas falha. O limite é 8 MiB por documento. Não há avaliação matemática. Compare o valor efetivo com um cálculo independente.

## 4. Busca visual e sincronização

Estrutura de entrada para os dois pilotos, com nomes fictícios e arquivos próprios.

```text
evento/
  timeline.edl
  video_1080.mp4
  multicam.json
proxies/
  A_proxy.mp4
  B_proxy.mp4
```

```text
FCM: NON-DROP FRAME
001 AX V C 00:00:01:00 00:00:02:00 00:00:01:00 00:00:02:00
* FROM CLIP NAME: A.mp4
002 AX V C 00:00:02:00 00:00:03:00 00:00:02:00 00:00:03:00
* FROM CLIP NAME: A.mp4
```

```json
{"mestre":"A.mp4","cameras":[{"arquivo":"B.mp4","status":"OK","desloc_s":0.25,"deriva_ppm":0}]}
```

Os tempos estão em segundos. A referência usa `tempo_da_câmera = tempo_mestre × (1 + deriva_ppm/1000000) + desloc_s`. O leitor espera cortes simples a 24000/1001 NDF, tempo de gravação relativo ao início do render e nomes identificáveis. Use dois ou mais cortes. Com o exemplo mínimo, use `--quantidade 2`. Para 20, forneça ao menos 20 cortes reconhecidos.

```powershell
python -B visual.py evento proxies --quantidade 20
python -B midia.py evento proxies --quantidade 20
```

- `visual.py` reduz os quadros para 16 × 9 em cinza a 4 quadros por segundo. Busca os três candidatos mais próximos do centro do corte, com separação de dois segundos por câmera. Grava `busca.json`. Com referência de sincronismo calcula também o erro em outros ângulos. Essa segunda consulta exclui a origem conhecida.
- `midia.py` combina três consultas visuais com o deslocamento por correlação de áudio. Requer ao menos dois proxies com 2.800 valores úteis de envelope (56,04 s a 50 Hz, considerando os 2 blocos iniciais da diferença). Estima a diferença em sete janelas de oito segundos. Descarta picos fracos ou ambíguos com motivo explícito (`audio_curto`, `silencio`, `repeticao_ou_pico_ambiguo`, `correlacao_fraca` ou `janelas_inconsistentes`) e separa cortes lidos, reconhecidos, excluídos, amostrados e restantes. O modelo de deslocamento constante pode falhar em gravações interrompidas e com deriva. Consulte `metricas.json` e `cortes.csv`.

Use trechos curtos. As imagens reduzidas e os envelopes ficam em memória. Compare as mesmas perguntas e denominadores. Acerto entre três candidatos e acerto da primeira escolha são métricas distintas. Conte cortes ignorados, erros da origem, recusas e erros temporais. Reserve sessões independentes antes de automatizar decisões.

## 5. Cor

| Comando Python | Ensaio | Leitura recomendada |
|---|---|---|
| `cor/piloto.py` | Estima exposição, contraste e saturação em RGB linear sintético e compara LUTs de 17, 33 e 65 pontos | Compare erro máximo, percentil 95 e aceitação |
| `cor/setores.py` | Seleção por setor e controles negativos | Uma transformação de dois setores pode exceder o modelo de um setor |
| `cor/contratos.py` | LUT herdada, substituída ou desligada e exemplo de atualização parcial de ajustes | Verifique níveis Y, preservação de campos e idempotência |
| `cor/probe.py PASTA_MLT` | Compara interpoladores e caminhos de pixel | Compare diferenças por modo e avisos do ambiente |
| `cor/depth.py PASTA_MLT` | Rampa de dez bits | Confira níveis distintos e erro máximo, além do formato declarado |

A semelhança numérica em dados sintéticos não determina a qualidade perceptual de uma cena. Antes de adotar uma transformação, valide o espaço de cor, os primários, a curva, a faixa, a ordem, o monitoramento e a exportação em dados autorizados.
