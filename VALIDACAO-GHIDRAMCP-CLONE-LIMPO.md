# Validação independente do GhidraMCP em clone limpo

**Data:** 17/12/2026 (UTC). **Estado: segunda rodada concluída, com os dois ensaios reais aprovados no escopo descrito.**

A retomada usou outro clone real novo, venv nova, dependências locais novas e JAR compilado nessa rodada. As três suítes passaram novamente (**30 + 5 + 19 = 54 testes; 23 desmarcados**). O GhidraMCP analisou PE e ELF pelo MCP real; o REA local 7.0.0 abriu o mesmo PE e produziu pseudocódigo da soma pelo fluxo público `estudo.py → motor.mjs`. As amostras foram importadas para análise estática, nunca executadas.

A tentativa interrompida e seu diagnóstico permanecem registrados abaixo. Os resultados da [validação anterior](VALIDACAO-GHIDRA-MCP.md) e da primeira tentativa não foram usados como aprovação desta nova execução.

## Origem e ambiente da segunda rodada

- Clone novo `rea-validacao-ghidramcp-retomada-20261217`, em L:, sem worktree e sem reaproveitar venv, node_modules, caches ou JAR da tentativa interrompida.
- HEAD inicial: `063a7d62e369e3da2236c126145440c49951a60c`, branch `docs/validacao-ghidramcp-clone-limpo`, árvore inicialmente limpa. Esse commit acrescentava somente este relatório à main.
- Main remota conferida: `c421dfc0f3a3c922a853967ee3addb52c43053f0`. O código de produção permaneceu nessa revisão; nenhum arquivo do motor foi alterado.
- [GhidraMCP upstream](https://github.com/LaurieWired/GhidraMCP/tree/1e980252087b2479a21b9ca6d82d5829538651a7): checkout novo, inicialmente limpo, pin `1e980252087b2479a21b9ca6d82d5829538651a7`, Apache-2.0.
- Windows x64, build `26300.10251`, DisplayVersion `26H2`.
- Python principal `3.14.8`; Python da venv `3.13.14`; uv `0.12.10`.
- Ghidra `12.2 PUBLIC`; JDK Temurin `25.0.5.1+2`; Gradle `9.8.0`.
- Venv congelada pelo lock: GhidraMCP `2.0.0`, MCP SDK `1.30.0`, PyGhidra `3.1.0`, pytest `9.1.1`.
- Instalação local: REA `7.0.0`, npm `11.19.0`, Node `24.24.0` existente e selecionado somente para os processos do ensaio. O Node padrão `24.21.0` não atende ao manifesto e não foi atualizado.

Artefatos, caches e perfis do ensaio foram configurados em L: (`TEMP`, `TMP`, `TMPDIR`, uv, npm, Gradle, perfil Java e perfil do REA). Ferramentas existentes foram reutilizadas. Isso descreve a configuração adotada; não é uma auditoria de todas as gravações do sistema operacional. O espaço livre medido após instalação e análise permaneceu acima de 20 GiB, superior ao mínimo reservado de 5 GiB.

Graphify sem LLM foi executado antes da exploração: código 0, **481 nós, 707 relações, 46 comunidades**. O relatório foi lido e `graphify explain validar_mcp` foi usado. `graphify-out/` ficou no exclude local. Não houve refatoração, alteração de configuração permanente, instalação de IDA Pro MCP/radare2 ou controle de mouse/teclado.

## Resultados novos da segunda rodada

Códigos e horários foram capturados no encerramento dos processos. Os tempos da coluna são os dos processos completos; as saídas curtas abaixo preservam também os tempos internos das ferramentas.

| Verificação | Janela UTC em 17/12 | Duração | Resultado | Código |
|---|---|---:|---|---:|
| uv frozen, venv nova | 21:15:23–21:15:43 | 20,261 s | Preparação concluída | 0 |
| Build novo `buildExtension` | 21:15:23–21:17:08 | 104,877 s | JAR e ZIP novos; 4 tarefas executadas | 0 |
| npm local, scripts desativados | 21:15:23–21:18:12 | 168,971 s | 33 pacotes adicionados | 0 |
| Suíte principal | 21:16:17–21:16:20 | 3,673 s | 30 aprovados | 0 |
| Controles do adaptador | 21:16:16–21:16:21 | 4,525 s | 5 aprovados | 0 |
| pytest upstream sem ghidra | 21:16:16–21:16:27 | 10,777 s | 19 aprovados, 23 desmarcados | 0 |
| GhidraMCP real PE + ELF | 21:17:59–21:19:35 | 96,326 s | Identidade, leitura e controles descritos abaixo | 0 |
| Descoberta MCP do REA local | 21:20:37–21:20:52 | 14,685 s | Esquemas atuais, REA 7.0.0, Ghidra disponível | 0 |
| REA local pelo CLI público | 21:22:04–21:23:29 | 84,333 s | PE aberto, funções listadas, soma decompilada, sessão própria fechada | 0 |

```text
BUILD SUCCESSFUL in 1m 44s
4 actionable tasks: 4 executed

added 33 packages in 3m

Ran 30 tests in 2.628s
OK
Ran 5 tests in 0.196s
OK
19 passed, 23 deselected in 8.18s

{"procedimento": "add_numbers", "caracteres_pseudocodigo": 133}
```

Os 23 testes desmarcados não são aprovações. Os cinco controles do adaptador usam backend simulado; a prova de decompilação vem dos ensaios reais separados. As mensagens npm de depreciação e as advertências Java/Gradle não mudaram o código final 0. Nenhuma correção de fonte foi necessária.

## GhidraMCP real: PE e ELF

O ensaio original [ghidra/validar_mcp.py](ghidra/validar_mcp.py) foi executado com o JAR novo, sem alterar sua fonte. Um invólucro privado em `tmp/` somente registrou argumentos e retornos MCP para revisão posterior; não substituiu respostas nem fez chamadas adicionais.

| Amostra | Funções informadas | Catálogo exposto | Leitura em add_numbers | Resultado |
|---|---:|---:|---|---|
| PE x86_64 | 532 | Exatamente 19 ferramentas | `55 48 89 e5 8d 04 11 5d` | Código 0 |
| ELF x86_64 | 16 | Exatamente 19 ferramentas | `55 48 89 e5 8d 04 37 5d` | Código 0 |

Em cada formato foram conferidos o SHA-256 do programa, a presença de `add_numbers` e `mul_numbers`, o corpo de soma em `add_numbers`, a resposta de decompilação de `compute`, os destinos `add_numbers` e `mul_numbers` no grafo de `compute`, leitura de memória, recusa de `rename_function`, nome original após a recusa e SHA-256 do arquivo após fechar a sessão.

A captura contém **16 chamadas**, oito por formato, distribuídas por sete nomes: `get_program_info`, `list_functions`, `decompile_function` (duas vezes), `get_function_calls`, `read_memory`, `rename_function` e `get_function_by_address`. Portanto, **catálogo de 19 não significa 19 ferramentas exercitadas**. A tentativa de renomeação foi recusada como ferramenta desconhecida, com `isError=true`.

A conferência dos retornos preservados confirmou oito bytes, `gaps=[]`, e um caller de `compute` em cada formato: `FUN_140001100` no PE e `main` no ELF. Essa leitura posterior dos callers complementa as asserções do ensaio, que verificam os callees.

O pseudocódigo de `add_numbers` contém `return param_1 + param_2;` nos dois formatos. Em `compute`, são visíveis `add_numbers(...,3)` e `mul_numbers(...,2)`, mas o Ghidra emitiu **“Could not recover jumptable” / “Treating indirect jump as call”**, apresentou retorno `void` e um parâmetro de salto não recuperado. Não foi demonstrada equivalência integral à fonte, recuperação perfeita da assinatura nem correção geral da decompilação.

## REA local: prova nativa pelo fluxo público

Após instalar o REA no novo clone, um processo próprio de descoberta MCP salvou os esquemas atuais. O ensaio nativo usou o `estudo.py` e o `motor.mjs` existentes, sem modificar fontes. Foi selecionada a mesma amostra pública PE, com hash da tabela abaixo.

Um pré-carregamento Node privado, fora do Git, delegou as chamadas originais ao SDK, capturou os retornos e **inseriu uma consulta de leitura `list_procedures` depois de `open_binary`**, na mesma sessão. A listagem adicional não é comportamento do CLI original. Isso cobriu a exigência de inventário sem abrir novamente o arquivo em outra análise.

| Ordem | Chamada real | Constatação |
|---:|---|---|
| 1 | `binary_session({refresh_candidates:true})` | REA 7.0.0; sem alvo inicial; Ghidra `available` |
| 2 | `open_binary({path: amostra, provider_id:"ghidra"})` | PE x86_64; SHA-256 esperado |
| 3 | `list_procedures({detail:"complete"})` | 573 entradas; `add_numbers` em `0x140001000` |
| 4 | `procedure_pseudo_code({procedure:"add_numbers",detail:"complete"})` | Corpo real, 133 caracteres; soma explícita |
| 5 | `close_binary({})` | Concluída no processo criado pelo ensaio |

Nenhuma das cinco respostas retornou `isError=true` (o campo estava ausente nas respostas reais). A listagem aguardou a análise do provedor antes de concluir; não foi tomada a resposta inicial de abertura como prova de análise pronta. A contagem REA de 573 entradas foi observada em seu próprio inventário e não precisa coincidir com as 532 funções informadas pelo GhidraMCP, cuja superfície e contexto de análise são distintos.

O CLI produziu evidência de pseudocódigo do provedor Ghidra 12.2, resumo com **“SHA-256 idêntico antes e depois”** e código 0. O corpo de soma foi conferido; pseudocódigo não é execução. O REA local tem catálogo informado de 274 ferramentas, sem que isso implique cobertura de todas elas.

## Amostras e hashes da segunda rodada

Origem: [fixtures do upstream fixado](https://github.com/LaurieWired/GhidraMCP/tree/1e980252087b2479a21b9ca6d82d5829538651a7/tests/fixtures), com fonte C disponível. Arquivos mantidos na dependência ignorada, sem incorporar binários ou projetos Ghidra ao repositório.

| Arquivo | Bytes | SHA-256 |
|---|---:|---|
| `sample_x86_64.exe` | 220672 | `cda678f987d773bdf64a56ec7e6e413ea2dd4f93357c75e1ecfe2f0960dbf87b` |
| `sample_x86_64.elf` | 8320 | `74709a7a7dae1067cbc987d680079ec487159b283b52dde472155628d193a440` |
| `sample.c` | 1302 | `fc994dfc701372dd2a855d6a6d929e61deb31e90eb2ec6961708d735625d8531` |
| JAR compilado novo | 68761 | `201d18ffde71a83a678eae607de265861f37e5a00b989d91958c1197664d2b43` |
| ZIP da extensão novo | 81279 | `ff0f35c3f087cb23b2f8e8fa08e4aeb865c75c6096906a7f0d8cb5501c69e17e` |

| Arquivo de referência | SHA-256 |
|---|---|
| `package.json` | `cc2fbd2cdf0cdcf2fd8fc0be0633d5d9f4d1ce8c86be820a1d0117fedc61d512` |
| `motor.mjs` | `7d5125e85a4e687d56a18f161e2134001f7cb6ebd3bc8c8c23f3db0c702967f0` |
| `estudo.py` | `2fe1f1769cd539c30e5e544fa4f251b0672eef72a0c02fa69b60cfced1dc988c` |
| `ghidra_mcp_leitura.py` | `bc55df2b76426eda67f6d5249a9c772b59142d040a25734221f14790dc38d973` |
| `ghidra/validar_mcp.py` | `834ab4d072cad0ae7bdacb8307cec07def15a106d91481a1e48c14570a18bbd1` |
| `tools/GhidraMCP/uv.lock` | `c0561dd4e17a16a7f4e596aacfc3c5bba14b7827cdc7771cb7436c30da0dfa44` |
| `node_modules/rea-agents/package.json` | `ba1f9440e3f1b4e4fa8b8ba3b88725e7e7bc512cf825026ead9e244c9259abaf` |

Metadados completos, horários, códigos e hashes foram consolidados em JSON local ignorado. Hash identifica o artefato medido; não se promete build byte a byte reproduzível nem autenticação do executável.

## Tentativa 1: histórico preservado

O primeiro clone, `rea-validacao-ghidramcp-limpa-20261217`, partiu da main `c421dfc0f3a3c922a853967ee3addb52c43053f0`, inicialmente limpa. A dependência foi clonada no mesmo pin, a venv frozen terminou com código 0 e o Graphify sem LLM registrou 468 nós, 691 relações e 45 comunidades.

As suítes dessa tentativa, distintas das novas aprovações, terminaram com código 0: **30 testes em 2,487 s; cinco em 0,215 s; 19 aprovados e 23 desmarcados em 8,34 s**.

O build falhou com código 1 após 1m27s, dificuldade ao criar `build/classes/java/main` e mensagem `com/google/common/collect/EnumMultiset`. Não havia JAR novo após a falha. O npm terminou com código nativo -1 / PowerShell 1 e **“O dispositivo não está pronto.”**; HTTP 200 no download não comprovou instalação, e o manifesto local REA estava ausente na checagem posterior.

Na tentativa 1, **o GhidraMCP real PE/ELF e a análise nativa REA local não foram executados**. A integridade completa de seus logs não foi certificada: a persistência parcial diferiu da saída de encerramento. Não houve repetição automática após a falha. Esse clone foi preservado.

### Armazenamento, suspensão e retomada autorizada

O integrador consultou o Windows próximo às falhas: **NTFS 140 mencionou explicitamente L:, falha ao liberar dados e dispositivo inexistente**. Eventos **NTFS 55** apontaram MFT em outro identificador de volume, cuja associação não foi confirmada como L:. Não está comprovada corrupção de MFT do L: atual nem a causa exata das falhas npm/Gradle; existe correlação temporal com erros de armazenamento.

As gravações foram suspensas. H: e J: foram consultados e apresentaram `Warning / Scan Needed`; não foram usados para clone. Não houve reparo de volume ou migração. O relatório parcial foi publicado pela API, sem repetir instalação no volume.

Posteriormente, o usuário autorizou testar L: e, passando a prova, concluir tudo nele. O integrador executou **três rodadas independentes de 16 MiB (48 MiB totais)**: escrita, flush/fsync, fechamento, renomeação, reabertura, SHA-256 igual e exclusão; código 0, pasta removida. Janela UTC **21:12:26.964847–21:12:29.158498** de 17/12/2026; 23.019.552.768 bytes livres após a remoção. Essa prova pontual autorizou a retomada; não garante estabilidade permanente.

Na consulta do integrador às 21:17:39 UTC, L: seguia Healthy, sem novo NTFS 140 na janela consultada. Quatro avisos NTFS 55 referiam-se ao GUID `cb622ee6-bb38-464d-9bc2-270a6b320414`, sem letra, tamanho zero e estado Unknown; o L: atual tinha GUID `90959674-f208-4eeb-b540-74d799e95274`. Não se atribuiu esses avisos ao L: atual. Na consulta final do integrador às 21:24:50.1720146 UTC, L: estava Healthy/OK e tinha 22.402.850.816 bytes livres; os eventos da janela desde 21:12:20 continuavam restritos ao NTFS 55 do outro GUID, sem evento 140 nem evento atribuído ao L: nessa consulta. A segunda rodada usou outro clone novo, preservando o anterior. **Se erro de dispositivo ou integridade reincidir, interromper novas gravações e registrar a ocorrência antes de outra tentativa.**

## REA permanente: observação separada do integrador

O integrador consultou `binary_session` antes/depois do incidente e antes da retomada. As respostas indicaram REA 7.0.0, nenhuma análise aberta e Ghidra `available`, com o mesmo identificador de inicialização e digest do catálogo.

Após a análise local, o integrador conferiu novamente REA 7.0.0, o mesmo identificador de inicialização e digest, sem alvo aberto, cleanup_pending=false e Ghidra disponível. Isso comprova resposta do serviço permanente nessas consultas, sem nova decompilação nele. A prova nativa relatada aqui pertence à instalação local nova, em processo próprio. O ensaio não abriu ou fechou alvo na sessão compartilhada permanente.

## Reprodução em outro clone autorizado

Leia [AGENTS.md](AGENTS.md), [GHIDRA-MCP.md](GHIDRA-MCP.md), [INSTALACAO.md](INSTALACAO.md), [MOTORES.md](MOTORES.md) e o [diagnóstico da validação anterior](VALIDACAO-GHIDRA-MCP.md#falha-inicial-e-correção). As instruções abaixo complementam o guia com o Node compatível e a instalação local do REA; não exigem mudar o motor ou configurações permanentes.

Defina `$lab` como clone novo no volume autorizado e `$py313`, `$py314`, `$uv`, `$node`, `$npmCli`, `GHIDRA_INSTALL_DIR` e `JAVA_HOME` com instalações existentes. Confira versões, espaço e integridade antes de instalar. Todos os comandos foram envolvidos por RTK; comandos encadeados do ensaio usaram `rtk proxy powershell` com a mesma configuração de ambiente.

Execute os exemplos em uma sessão PowerShell descartável e feche-a ao terminar: HOME/USERPROFILE e demais variáveis são redirecionados somente nesse processo, sem alterar configurações permanentes. Antes de operações novas, configure nessa sessão:

```powershell
$env:TEMP = "$lab/tmp/system"
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:UV_CACHE_DIR = "$lab/tmp/uv"
$env:UV_PYTHON_DOWNLOADS = "never"
$env:npm_config_cache = "$lab/tmp/npm"
$env:GRADLE_USER_HOME = "$lab/tmp/gradle"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUTF8 = "1"
$env:JAVA_TOOL_OPTIONS = '-Duser.home="{0}" -Djava.io.tmpdir="{1}"' -f "$lab/tmp/ghidramcp/perfil", $env:TEMP
$env:Path = "$env:JAVA_HOME/bin;$env:Path"
rtk proxy powershell -NoProfile -Command 'New-Item -ItemType Directory -Force "$env:TEMP", "$env:UV_CACHE_DIR", "$env:GRADLE_USER_HOME" | Out-Null'
$perfilJava = "$lab/tmp/ghidramcp/perfil"
rtk proxy powershell -NoProfile -Command "New-Item -ItemType Directory -Force '$perfilJava' | Out-Null"
```

No clone, depois da navegação Graphify obrigatória:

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
$env:GHIDRA_MCP_EXTENSION_JAR = "$lab/tools/GhidraMCP/extension/build/libs/GhidraMCP.jar"
rtk proxy $py -B -X utf8 ghidra/validar_mcp.py
rtk proxy $node $npmCli install --ignore-scripts --no-package-lock --no-audit --no-fund

# Criar estes diretórios locais antes de iniciar o processo REA:
$env:HOME = "$lab/tmp/rea-profile/home"
$env:USERPROFILE = $env:HOME
$env:APPDATA = "$lab/tmp/rea-profile/config"
$env:LOCALAPPDATA = "$lab/tmp/rea-profile/cache"
rtk proxy powershell -NoProfile -Command 'New-Item -ItemType Directory -Force "$env:HOME", "$env:APPDATA", "$env:LOCALAPPDATA" | Out-Null'
$env:REA_NODE = $node
rtk proxy $py314 -B -X utf8 estudo.py tools/GhidraMCP/tests/fixtures/sample_x86_64.exe --procedimento add_numbers
```

O último comando reproduz abertura, pseudocódigo, fechamento e conferência de hash do CLI original. A listagem extra desta validação foi inserida pelo instrumentador privado. Para repeti-la em cliente MCP próprio, descobrir `list_tools` no processo REA local, aguardar a conexão e chamar `list_procedures` com `{"detail":"complete"}` após `open_binary`, antes de fechar a mesma sessão. Não usar a sessão compartilhada para trocar o alvo.

Confira `$LASTEXITCODE` imediatamente após cada processo. Em timeout/segundo plano, consulte `fullstop.exe status` pelo caminho da instalação existente antes de aguardar o processo original, sem duplicá-lo. Preserve pelo menos 5 GiB livres; pare novas gravações se reaparecer erro de dispositivo ou integridade.

## Cobertura, limites e checkpoint

- **Concluído nesta nova rodada:** instalação local REA, venv frozen, build novo, três suítes, integração GhidraMCP PE/ELF, análise nativa REA do PE, soma explícita, consulta de funções, integridade das entradas e fechamento dos processos próprios.
- **Cobertura limitada:** sete nomes MCP no adaptador (incluindo a escrita recusada); cinco chamadas no REA. Não houve teste de todas as ferramentas, Mach-O, ARM, GUI, execução de amostras ou plataformas Linux/macOS.
- **Limites do guia mantidos:** backend HTTP local sem token; hash não atômico em modo GUI; provisionamento de isolamento entre agentes não exercitado neste ensaio. Identidade reportada não é autenticação. Concordância entre REA e GhidraMCP, ambos usando Ghidra, não é prova independente de comportamento executado.
- **Desvios práticos documentados:** Node compatível existente selecionado apenas no processo; npm local separado; captura privada de respostas; consulta adicional de inventário. Nenhuma mudança de fonte ou instalação global.
- Logs, esquemas, capturas e metadados permanecem em `tmp/`; a saída pública local do CLI está em `resultados/`, ambos ignorados. Nada disso, nem dependências, JAR, projetos Ghidra, caminhos pessoais ou segredos, integra o diff público.
- Revisão final: somente este relatório difere da main; fontes do motor preservadas; `git diff --check` sem erros. A atualização destina-se ao mesmo PR de documentação, sem merge da main.

**Pendências técnicas deste escopo: nenhuma.** Permanecem as limitações expressas de cobertura e de armazenamento. Antes de publicar: revisão do integrador sobre documento e evidências locais. Para retomar outro estudo, criar resultados próprios, conferir o alvo/hash e nunca tratar esta aprovação como cobertura de um binário diferente.
