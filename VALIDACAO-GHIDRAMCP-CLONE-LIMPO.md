# Validação independente do GhidraMCP em clone limpo

**Data:** 17/12/2026 (UTC). **Estado: parcial, sem aprovação dos ensaios reais.**

Um segundo agente criou um clone novo e repetiu a instalação. As três suítes passaram, mas a instalação local do REA e o build novo do GhidraMCP falharam. As gravações foram interrompidas após erros de armazenamento. **Esta rodada não comprova decompilação pelo GhidraMCP novo nem análise nativa pelo REA local.** Resultados de [ensaios anteriores](VALIDACAO-GHIDRA-MCP.md) não foram reaproveitados como aprovação desta execução.

## Origem, ambiente e preservação

- Código validado: main `c421dfc0f3a3c922a853967ee3addb52c43053f0`; clone novo, árvore inicial limpa, sem copiar venv, dependências ou JAR anterior.
- Dependência: [GhidraMCP](https://github.com/LaurieWired/GhidraMCP/tree/1e980252087b2479a21b9ca6d82d5829538651a7), revisão `1e980252087b2479a21b9ca6d82d5829538651a7`, Apache-2.0; checkout inicialmente limpo.
- Windows x64, build `26300.10251`, DisplayVersion `26H2`.
- Python principal `3.14.8`; venv nova `3.13.14`; uv `0.12.10`.
- Ghidra `12.2 PUBLIC`, JDK Temurin `25.0.5.1+2`, Gradle `9.8.0`.
- Pacotes na venv nova: GhidraMCP `2.0.0`, MCP SDK `1.30.0`, PyGhidra `3.1.0`, pytest `9.1.1`.
- npm `11.19.0`; Node compatível selecionado apenas para o ensaio: `24.24.0`. O Node padrão `24.21.0` não atende ao manifesto; não foi atualizado.
- Clone, venv, build, caches npm/uv/Gradle, perfil Java, temporários e logs novos foram direcionados ao disco de dados L:. As instalações existentes foram reutilizadas.
- REA permanente, configurações dos agentes e código do motor preservados. Nenhuma instalação de IDA Pro MCP ou radare2.
- Nenhuma amostra foi executada; nenhum controle de mouse ou teclado foi realizado.

Graphify foi executado sem LLM antes da exploração: código 0, 468 nós, 691 relações e 45 comunidades. O relatório foi lido e `graphify explain validar_mcp` foi usado. Três JSON sem nós extraídos limitaram o mapa.

## Resultados novos

Os códigos foram capturados no encerramento dos processos. As saídas dos testes foram relidas pelo agente validador e conferidas pelo integrador, sem repetir as suítes.

| Verificação | Resultado | Código |
|---|---|---:|
| Clones e revisão fixada | Revisões esperadas; árvores inicialmente limpas | 0 |
| `uv sync --frozen --extra headless` | Venv nova preparada | 0 |
| `testes.py -v` | 30 testes aprovados | 0 |
| `unittest -v test_ghidramcp` | 5 testes aprovados | 0 |
| pytest upstream, `-m "not ghidra"` | 19 aprovados, 23 desmarcados | 0 |
| `buildExtension` | Falhou; JAR novo ausente | 1 |
| npm local | Falhou: dispositivo não pronto | Nativo -1; PowerShell 1 |
| MCP real PE/ELF com build novo | **Não executado** | — |
| REA local: identidade e análise nativa | **Não executado** | — |
| Diff rastreado e `git diff --check`, antes deste documento | Vazio / sem erros | 0 |

Saídas preservadas:

```text
Ran 30 tests in 2.487s
OK

Ran 5 tests in 0.215s
OK

19 passed, 23 deselected in 8.34s
```

Os 23 testes desmarcados ficaram fora da rodada; não são aprovações. Os cinco testes do adaptador usam backend simulado e verificam controles. Eles não demonstram decompilação no Ghidra. O total aprovado nesta rodada foi **54 testes**, com os ensaios reais ainda pendentes.

## Falhas e diagnóstico

### Build

Gradle iniciou o build novo contra o Ghidra existente. A saída de encerramento apontou falha na criação de `build/classes/java/main`, seguida de:

```text
com/google/common/collect/EnumMultiset
> com.google.common.collect.EnumMultiset

BUILD FAILED in 1m 27s
```

O log persistido terminava em `> Task :copyDependencies NO-SOURCE`; sua cobertura difere da saída de encerramento capturada. A integridade completa dos logs após o incidente não foi certificada. A checagem posterior não encontrou `extension/build/libs/GhidraMCP.jar`. Nenhum JAR antigo foi copiado.

### npm

A instalação foi tentada com `--ignore-scripts --no-package-lock --no-audit --no-fund`, sem mudar configuração global. Encerrou com:

```text
O dispositivo não está pronto.
```

O log npm registrava HTTP 200 para o tarball REA 7.0.0. Isso comprova download, não instalação concluída. `node_modules/rea-agents/package.json` estava ausente na checagem posterior.

### Armazenamento e interrupção

O integrador consultou os eventos do Windows próximos às falhas:

- NTFS 140 menciona explicitamente L:, falha ao liberar dados e dispositivo inexistente.
- NTFS 55 menciona corrupção de MFT em outro identificador de volume, sem associação confirmada ao L: atual.

**Não está comprovada corrupção de MFT do L: atual nem a causa exata das falhas npm/Gradle.** A correlação temporal com erros de armazenamento motivou a suspensão de novas gravações. Uma prova pontual de escrita/leitura havia passado antes do aviso; isso não elimina o incidente.

H: e J: foram consultados como alternativas e apresentaram `Warning / Scan Needed`; nenhum clone foi criado nesses volumes. Não houve reparo, exclusão ou migração. Após a suspensão, foram realizadas somente leituras e verificações do serviço permanente. Nenhum npm ou Java do ensaio permaneceu em execução.

A publicação deste relatório foi feita pela API do GitHub, sem novo build ou gravação de projeto no disco afetado.

## REA permanente: checagem separada

O integrador chamou `binary_session` antes e depois do incidente. Ambas as respostas indicaram REA `7.0.0`, nenhuma análise aberta e Ghidra `available`. O identificador de inicialização e o digest de catálogo permaneceram iguais.

Essa observação confirma que **o serviço permanente continuou respondendo**. Não incluiu nova decompilação, não comprova a instalação local incompleta e não substitui o ensaio nativo pendente.

## Amostras e integridade

Origem: [fixtures do upstream fixado](https://github.com/LaurieWired/GhidraMCP/tree/1e980252087b2479a21b9ca6d82d5829538651a7/tests/fixtures). São amostras sintéticas com fonte C disponível, apenas lidas para hash nesta rodada.

| Arquivo | Bytes | SHA-256 |
|---|---:|---|
| `sample_x86_64.exe` | 220672 | `cda678f987d773bdf64a56ec7e6e413ea2dd4f93357c75e1ecfe2f0960dbf87b` |
| `sample_x86_64.elf` | 8320 | `74709a7a7dae1067cbc987d680079ec487159b283b52dde472155628d193a440` |
| `sample.c` | 1302 | `fc994dfc701372dd2a855d6a6d929e61deb31e90eb2ec6961708d735625d8531` |

Última leitura de hashes pelo validador: `2026-12-17T20:46:13.959231+00:00`.

| Arquivo | SHA-256 |
|---|---|
| `package.json` | `cc2fbd2cdf0cdcf2fd8fc0be0633d5d9f4d1ce8c86be820a1d0117fedc61d512` |
| `ghidra_mcp_leitura.py` | `bc55df2b76426eda67f6d5249a9c772b59142d040a25734221f14790dc38d973` |
| `ghidra/validar_mcp.py` | `834ab4d072cad0ae7bdacb8307cec07def15a106d91481a1e48c14570a18bbd1` |
| `tools/GhidraMCP/uv.lock` | `c0561dd4e17a16a7f4e596aacfc3c5bba14b7827cdc7771cb7436c30da0dfa44` |

Os hashes do adaptador e do ensaio também foram conferidos pelo integrador. São identidades dos arquivos lidos, não conferências antes/depois de uma análise nativa, que não ocorreu.

## Reproduzir e retomar

Leia primeiro [AGENTS.md](AGENTS.md), [GHIDRA-MCP.md](GHIDRA-MCP.md) e [INSTALACAO.md](INSTALACAO.md). Use **outro clone novo em destino adequado e autorizado**; não continue instalações no volume afetado apenas porque um teste de escrita passou.

Defina os caminhos das instalações existentes em `$py313`, `$py314`, `$uv`, `$node` e `$npmCli`; escolha Node compatível. Defina `GHIDRA_INSTALL_DIR`, `JAVA_HOME` e as variáveis de cache/perfil/temporários conforme o guia, antes das instalações. Não atualize as configurações permanentes para contornar uma falha local.

Comandos centrais executados, com caminhos pessoais substituídos por variáveis:

```powershell
rtk proxy git clone --filter=blob:none https://github.com/LaurieWired/GhidraMCP.git tools/GhidraMCP
rtk proxy git -C tools/GhidraMCP checkout --detach 1e980252087b2479a21b9ca6d82d5829538651a7
rtk proxy $uv sync --project tools/GhidraMCP --frozen --extra headless --python $py313

$py = "$lab/tools/GhidraMCP/.venv/Scripts/python.exe"
rtk proxy $py314 -B -X utf8 testes.py -v
rtk proxy $py -B -X utf8 -m unittest -v test_ghidramcp
rtk proxy $py -B -X utf8 -m pytest -c tools/GhidraMCP/pyproject.toml tools/GhidraMCP/tests -q -m "not ghidra" -p no:cacheprovider

# Na pasta tools/GhidraMCP/extension:
rtk proxy "$env:GHIDRA_INSTALL_DIR/support/gradle/gradlew.bat" --no-daemon buildExtension

# De volta à raiz do clone:
rtk proxy $node $npmCli install --ignore-scripts --no-package-lock --no-audit --no-fund
```

Confira `$LASTEXITCODE` imediatamente após cada comando; pare a etapa dependente se o código não for 0. Em timeout ou execução em segundo plano, consulte `fullstop.exe status` pelo caminho da instalação existente e retome o processo já iniciado, sem duplicá-lo.

### Critérios ainda pendentes

1. **Build novo e npm:** ambos concluídos com código 0 em ambiente novo.
2. **GhidraMCP real:** definir `GHIDRA_MCP_EXTENSION_JAR` com o JAR novo e rodar `ghidra/validar_mcp.py`. Exigir código 0 e resultados PE **e** ELF: 19 ferramentas, SHA-256, funções esperadas, decompilação de `add_numbers` e `compute`, destinos chamados por `compute`, leitura de memória, recusa de `rename_function`, nome e arquivo preservados. O ensaio existente verifica callees; callers exigem checagem adicional se incluídos no escopo.
3. **REA local real:** confirmar REA 7.0.0 e exercitar o fluxo nativo em processo próprio, com a mesma amostra. `motor.mjs` já abre o arquivo com SHA-256 e solicita pseudocódigo. Um comando previsto, **ainda não executado nesta rodada**, é:

```powershell
$env:REA_NODE = $node
rtk proxy $py314 -B -X utf8 estudo.py tools/GhidraMCP/tests/fixtures/sample_x86_64.exe --procedimento add_numbers
```

Conferir corpo não vazio e soma, registrar chamadas e código, e fechar somente a sessão criada pelo ensaio. Uma listagem de funções deve ser medida adicionalmente se exigida. Descobrir os esquemas atuais em vez de presumir nomes de APIs.

Depois dos ensaios, conferir hashes/processos/diff e atualizar este relatório separando a tentativa interrompida da nova execução.

## Limites e checkpoint

Os resultados aprovados cobrem as três suítes indicadas, com **dois ensaios reais pendentes**. Não demonstram cobertura de todas as 19 ferramentas, GUI, Mach-O, ARM, macOS/Linux, autenticação do backend ou isolamento entre agentes. REA e GhidraMCP podem usar o mesmo decompilador Ghidra; concordância não seria prova independente de comportamento executado.

Logs brutos ficam em `tmp/logs/`, `tmp/npm/_logs/` e `tmp/gradle/`, fora do Git, com a ressalva de possível persistência parcial. Nenhum pseudocódigo, dependência, projeto Ghidra ou segredo acompanha este documento.

A documentação foi revisada pelo integrador para não confundir testes unitários aprovados, serviço permanente disponível e integração nativa ainda não executada. **Próxima ação:** obter destino autorizado para uma nova instalação limpa e completar os dois ensaios reais.
