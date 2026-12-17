# Validação GhidraMCP — 17/12/2026

## Escopo e ambiente

Integração opcional de leitura para o analista, em Windows x64, na branch `feat/ghidramcp`, a partir da main `9eab5ac`. Cópia de trabalho: `L:\PROJETOS\rea-biblioteca-publicacao`. REA 7.0.0, `motor.mjs` e configurações permanentes dos agentes preservados.

- Fonte: [LaurieWired/GhidraMCP](https://github.com/LaurieWired/GhidraMCP/tree/1e980252087b2479a21b9ca6d82d5829538651a7), Apache-2.0, pacote 2.0.0.
- Ghidra 12.2 PUBLIC e JDK 25.0.5 existentes, sem substituição.
- Python 3.13.14 no ambiente opcional em `tools/GhidraMCP/.venv`; Python 3.14 na suíte principal.
- Dependências resolvidas pelo `uv.lock` upstream: MCP SDK 1.30.0 e PyGhidra 3.1.0.
- Gradle 9.8.0, distribuição/cache/build em L:. Extensão Java compilada contra o Ghidra instalado.

A primeira preparação do uv criou o ambiente em L:, mas a configuração de cache falhou por expansão de variáveis no comando PowerShell. O cache padrão de infraestrutura pôde receber arquivos em C:. A sequência publicada no guia corrige isso definindo `UV_CACHE_DIR` antes do comando. Não foi feita limpeza ampla em C: nem migração de ferramentas já instaladas.

## Resultado medido

| Verificação | Resultado |
|---|---|
| Compilação `buildExtension` | Código 0; BUILD SUCCESSFUL; 4 tarefas executadas |
| Controles do adaptador | 5 testes aprovados, 0 falhas |
| Unitários upstream `-m "not ghidra"` | 19 aprovados, 23 desmarcados; código 0 |
| Suíte principal `testes.py -v` | 30 aprovados, 0 falhas; código 0 |
| MCP stdio real, PE e ELF | Identidade, decompilação, chamadas e memória aprovadas; código 0 |
| Tentativa MCP `rename_function` | Recusada nos dois formatos; nome original conferido após recusa |
| Arquivos de entrada | SHA-256 preservado antes/depois |
| Catálogo MCP | Exatamente 19 ferramentas, sem modificadores |

Os 23 testes de integração do upstream foram excluídos nesse comando: incluem alterações no projeto que este adaptador deliberadamente recusa. Não são 23 testes aprovados. A integração real de leitura foi coberta pelo nosso ensaio separado, descrito abaixo.

### Amostras públicas, nunca executadas

| Arquivo | SHA-256 | Funções identificadas |
|---|---|---:|
| `sample_x86_64.exe` | `cda678f987d773bdf64a56ec7e6e413ea2dd4f93357c75e1ecfe2f0960dbf87b` | 532 |
| `sample_x86_64.elf` | `74709a7a7dae1067cbc987d680079ec487159b283b52dde472155628d193a440` | 16 |

Origem: `tests/fixtures/` na revisão upstream fixada. O fonte C está junto. Os binários são mantidos somente na dependência ignorada, sem copiar para nosso Git.

Em cada arquivo, `ghidra/validar_mcp.py`:

1. Importou e analisou o arquivo em projeto temporário headless, sem iniciar o executável.
2. Abriu sessão pelo transporte MCP stdio real e conferiu a lista de 19 ferramentas.
3. Chamou `get_program_info`, comparou o SHA-256 esperado e leu as funções.
4. Decompilou `add_numbers` e encontrou a soma; decompilou `compute`.
5. Conferiu no grafo de `compute` os destinos `add_numbers` e `mul_numbers`.
6. Leu oito bytes de memória do programa importado.
7. Tentou `rename_function`, recebeu erro, releu o nome e confirmou que não mudou.
8. Fechou a sessão e conferiu novamente o SHA-256 do arquivo.

Não foi comparado comportamento executado do binário com pseudocódigo, nem se demonstrou correção geral da decompilação.

### Controles negativos

`test_ghidramcp.py` usa backend simulado e servidor MCP verdadeiro do SDK para conferir: URL externa/credenciais/caminho recusados; POST e endpoint desconhecido sem encaminhamento; SHA malformado ou programa trocado recusado; resultado descartado se o hash muda durante a consulta; backend indisponível/incompatível recusado; ferramentas de escrita e uma ferramenta futura fictícia ausentes/invocação recusada.

### Falha inicial e correção

O primeiro ensaio headless encerrou com código 1 antes do handshake: `User home directory does not exist`. A pasta do perfil Java tinha sido indicada antes de ser criada. A pasta foi criada e a rodada seguinte passou. O adaptador agora cria o perfil e os temporários dentro de `tmp/ghidramcp/` antes de iniciar o Ghidra. O ensaio completo PE/ELF foi repetido com essa criação automática; ambos passaram. O código de saída e o JSON da rodada final são guardados em `tmp/`.

### Revisão da integração

O diff mantém a instalação como opção do analista, reutiliza o servidor upstream e não acrescenta dependências à suíte principal. A revisão de complexidade removeu uma constante de revisão sem uso em execução; a revisão permanece fixada nos comandos e nas fontes. Graphify atualizado sem LLM: 467 nós, 690 relações e 44 comunidades. `git diff --check` sem erros.

## Repetição e continuidade

Os comandos completos de instalação, configuração por projeto, testes e o prompt do próximo agente estão em [GHIDRA-MCP.md](GHIDRA-MCP.md). Resultados e logs brutos permanecem em `tmp/`, ignorado pelo Git. As tabelas acima não contêm pseudocódigo de terceiros nem credenciais.

Leia os limites do guia: backend HTTP local sem token, verificação de hash não atômica na GUI e ausência de isolamento real entre agentes. Não habilitar o MCP para o reconstrutor. Uma investigação posterior deve registrar o próprio alvo, hash e endereços em evidências privadas, sem reutilizar este ensaio como prova de cobertura de outro formato.
