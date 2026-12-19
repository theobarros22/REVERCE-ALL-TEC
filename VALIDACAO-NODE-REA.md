# Validação Node portátil e REA ao vivo — 19/12/2026

## Resultado

Na cópia Windows x64 `L:\PROJETOS\reverce-node-live`, baseada na main `8e5ed35ee4ccca16df2b043205c2c691bf098c76`, `python -B -X utf8 testes.py --integrar` terminou com **código 0**, usando REA **7.0.0** e Node **24.24.0**. A suíte `python -B -X utf8 testes.py -v` passou: **40 testes em 17,825 s, nenhuma falha**, código 0.

## Causa e correção

O Node global `C:\Program Files\nodejs\node.exe` é 24.21.0. O manifesto exige `^22.23.4 || ^24.22.1 || >=26.12.1`. Foi instalado somente o executável portátil oficial em `L:\ferramentas\node-rea\node.exe`, sem atualizar o Node global, o REA permanente ou o Ghidra.

SHA-256 do executável, conferido contra o arquivo oficial SHASUMS256.txt: `48d1892809ac34d21aed7b21b3fbf6d6a4273b34a6637215e02f2d8fcefcb38e`.

Fontes: [Node 24.24.0 Windows x64](https://nodejs.org/dist/v24.24.0/win-x64/node.exe), [checksums oficiais](https://nodejs.org/dist/v24.24.0/SHASUMS256.txt).

O mecanismo existente `REA_NODE` foi suficiente. `motor.mjs` inicia o servidor com `process.execPath`, mantendo cliente e servidor no mesmo Node. Não foi necessário modificar código, dependências, lock ou PATH global. Atenção: `npm.cmd` selecionou o Node global mesmo após alterar o PATH da sessão; a forma explícita `$node $npmCli` elimina essa seleção ambígua.

## Evidência funcional da instalação própria

O comando `node.exe npm-cli.js ls rea-agents --depth=0`, usando os caminhos explícitos de Node portátil e npm existente, retornou `rea-agents@7.0.0`. A instalação utiliza o lock da raiz, sem scripts de instalação. As saídas abaixo pertencem à rodada com `REA_ROOT` apontando para a própria cópia nova:

| Amostra sintética | Resultado comprovado | Pasta local em `resultados/` |
| --- | --- | --- |
| APK | MCP: `package_name=br.estudo.exemplo`, `class_count=0` | `android-voucwoai` |
| IPA | Leitura local: `CFBundleIdentifier=br.estudo.exemplo`, versão `1.0` | `ios-_hb483qg` |
| Safetensors | MCP: 1 tensor, 2 parâmetros declarados | `modelo-q4x5zxus` |
| ZIP web | MCP + Babel 8.1.3: 1 HTML, 1 JS, sintaxe válida, nenhuma falha de parse | `site-9ptg59y8` |

Saída final literal: `INTEGRACAO_LOCAL_EXIT=0`. O teste também chamou `comparar.carregar` em cada resultado. O servidor reportou REA 7.0.0, skill 63 e catálogo de 274 ferramentas. Uma primeira rodada completa, reaproveitando o pacote REA da cópia anterior em L: sem alterá-lo, também passou; ela não foi apresentada como instalação nova.

Houve uma tentativa preliminar enquanto a extração npm ainda estava incompleta: erro de módulo ausente, código 1. Depois da instalação terminar (`added 33 packages`), a rodada própria acima passou. O npm inicial registrou EBADENGINE por ter sido iniciado via npm.cmd e aviso de depreciação de `prebuild-install@7.1.3`. Nenhum desses avisos foi ocultado ou tratado como prova funcional.

## Retomada e preservação

Leia [a instalação](INSTALACAO.md#node-portátil-no-windows--validação-em-19122026) e [o prompt atualizado](PROMPT-INSTALACAO-E-TESTES.md). Nesta máquina há um arquivo local ignorado `tools/ambiente-local.ps1`; leia-o antes de carregar com `. .\tools\ambiente-local.ps1`. Ele define `REA_NODE`, `REA_ROOT`, temporários, cache e perfis em L:, somente para a sessão atual. Nenhuma credencial foi copiada. Novos binários, dependências, resultados e caches ficaram em L:. Python, npm e Java já existentes foram reutilizados em seus locais originais; não foram migrados ou reinstalados.

As evidências brutas permanecem locais, fora do Git. As mudanças publicadas são somente documentação. Não houve controle de mouse/teclado, alteração no cliente Claude, modificação do perfil permanente REA ou configuração do Ghidra.

## Limites

Esta integração usa amostras mínimas, não aplicativos de terceiros. IPA é leitura local; não representa chamada REA. O APK comprova manifesto, sem DEX real. Não houve nova decompilação nativa nem reteste GhidraMCP/Claude nesta rodada. O catálogo sinalizar Ghidra disponível não comprova decompilação. O isolamento de perfis direciona processos filhos, mas não constitui auditoria de todas as gravações do Windows. A CI unitária Linux/Windows não instala o REA e não substitui esta integração local ao vivo.
## Revisão da entrega

Mudança restrita à documentação, reutilizando REA_NODE e npm-cli.js existentes. Revisão Ponytail: sem nova abstração ou dependência. Foram preservados o manifesto, lock, motor.mjs e estudo.py. O Node global continuou respondendo 24.21.0 depois dos testes.
