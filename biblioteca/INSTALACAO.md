# Instalação e inventário do laboratório

[Início](README.md) · [Trilha](TRILHA.md)

## Windows e agentes

Confirme a disponibilidade de Node.js, npm e Git. No computador do projeto use L: para as pastas de trabalho. O instalador pode propor alterações em perfis do agente. Examine os destinos e preserve uma cópia da configuração antes de aprovar.

```powershell
$lab = 'L:\PROJETOS\rea-lab'
New-Item -ItemType Directory -Force -Path $lab | Out-Null
$env:TEMP = $lab
$env:TMP = $lab
$env:npm_config_cache = Join-Path $lab 'npm-cache'
Set-Location -LiteralPath $lab
node --version
npm --version
npm view rea-agents version
npx rea-agents@latest setup
```

O comando de instalação segue o [site do REA](https://rea.tools/). Escolha o cliente correto, revise o plano e reinicie o agente. Registre as versões resolvidas. Para repetir o ambiente, substitua `latest` pela versão registrada. Em instalação já funcional, comece pelo diagnóstico.

[Projeto oficial](https://github.com/morluto/rea) · [Instalação](https://github.com/morluto/rea/blob/main/docs/getting-started/installation.md) · [Guias](https://rea.tools/guides/) · [Prompts MCP](https://github.com/morluto/rea/blob/main/docs/getting-started/mcp-prompts.md)

## Nossos motores

Use a cópia atual deste repositório. Registre a revisão com `git rev-parse HEAD`. Siga o [roteiro completo de instalação e testes](../PROMPT-INSTALACAO-E-TESTES.md) para as dependências. O [catálogo dos motores](../MOTORES.md) contém os comandos e os limites por formato.

| Trabalho | Ponto de entrada | O que conferir |
|---|---|---|
| Inventário | `estudo.py` | ZIP com HTML e JS, ASAR, PE, ELF, APK, IPA, DMG, PKG e cabeçalhos de modelos. A análise web offline pede arquivo local |
| Diferenças | `comparar.py` | Conservar relatórios de ambas as versões e repetir o mesmo caso |
| Pacote e componentes | `pacote.py` e `conferir.py` | Identificar quais componentes a amostra realmente contém |
| Cálculos | `expressoes.py` | Precisão, unidades, arredondamento e entradas inválidas |
| Áudio, vídeo e imagem | `midia.py` e `visual.py` | Deslocamento, repetição e falsos positivos |
| Cor | `cor/` | Espaço de entrada, transformação e saída |
| Ensaios | `amostra.py`, `testes.py` e `ghidra/` | Reproduzir usando amostras controladas |

## Prova de integração com Claude Code

1. Abra uma sessão nova. Aguarde o REA conectar. Registre a origem da configuração e o hash da amostra local `soma_rea`.
2. Peça ao agente para usar `open_binary` com Ghidra, `procedure_pseudo_code` sobre `soma_rea` em detalhe completo e `close_binary`. Confirme os resultados das três chamadas. Feche mesmo quando a leitura falhar.
3. Confira se a função retorna a soma dos dois argumentos, se o hash continua igual, se o encerramento teve sucesso e se a sessão terminou com código 0. Uma resposta em texto pode estar correta mesmo quando a integração falhou.
4. Se ocorrer HTTP 400, compare cliente, modelo e descoberta de ferramentas com o [guia do Claude](../CLAUDE-MCP.md). O ajuste histórico `ENABLE_TOOL_SEARCH=false` é específico do ambiente estudado. Guarde a configuração anterior para reversão.

[Registro histórico em clone limpo](../VALIDACAO-CLAUDE-MCP-CLONE-LIMPO.md). Não extrapole esse resultado para uma instalação nova.
