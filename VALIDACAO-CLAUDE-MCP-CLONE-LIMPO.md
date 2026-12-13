# Validação independente do REA permanente no Claude Code

Em 13/12/2026, um novo clone da `main` no commit `59c0012c610980bb82b0c8ee8167fce65111947b` foi usado para executar os passos do Claude Code do [prompt de instalação e testes](PROMPT-INSTALACAO-E-TESTES.md). O clone começou com o estado do Git limpo. Este relatório cobre o teste nativo `soma_rea`.

## Ambiente e reprodução

- Windows x64 com PowerShell, Claude Code 2.1.346, modelo `claude-haiku-5-5`, REA 7.0.0 e Ghidra 12.2.
- `claude mcp get rea` identificou o servidor no escopo do usuário. `env.ENABLE_TOOL_SEARCH` tinha o valor `"false"` no arquivo de configurações do perfil. A variável estava ausente no processo do terminal.
- O executável foi compilado a partir do C do [guia MCP](CLAUDE-MCP.md) com `gcc -g -O0 tmp/amostras/soma.c -o tmp/amostras/soma.exe`. Nesta máquina, o comando `gcc` apontava para Clang 23.1.4 no alvo `x86_64-w64-windows-gnu`. O compilador saiu com código 0.
- O teste lançou uma sessão nova com os parâmetros do prompt, sem arquivo MCP do projeto, sem `--mcp-config`, sem `--settings` e sem executar a amostra. O log estruturado foi guardado localmente em `tmp/claude-rea-permanente.jsonl`.

## Resultado observado

| Verificação | Resultado |
| --- | --- |
| Inicialização do MCP | `rea` conectado, `source: user` |
| `open_binary` | Amostra PE x86_64 aberta |
| `procedure_pseudo_code` | Ghidra retornou `return a + b;` |
| `close_binary` | Resposta `{"result":null}`, sem erro MCP |
| Resultado final do Claude Code | `subtype: success`, `is_error: false`, resposta final entregue e código de saída **0** |
| Integridade da amostra | SHA-256 igual antes e depois |
| HTTP 400 | Ausente nesta execução |

SHA-256 da amostra compilada antes e depois do teste

~~~text
518e9e88c19a3ff2c8e7fab6a88e6d5a300a8b747b511e4f0b323a119c5202e8
~~~

A compilação com símbolos preservou os nomes `a` e `b` no pseudocódigo. A função soma os mesmos dois parâmetros da amostra anterior. O clone novo validou o reaproveitamento de um perfil do Claude Code já configurado. Cada máquina que ainda não tem esse perfil deve aplicar a configuração permanente conforme o guia.

## Reteste com perfil novo do Claude Code

Em 13/12/2026, o teste foi repetido no mesmo clone com um diretório vazio de perfil, selecionado por `CLAUDE_CONFIG_DIR`. No início, `settings.json` estava ausente e `claude mcp get rea` informou que o servidor não existia. Nenhuma credencial do perfil anterior foi transferida.

- A instalação de `rea-agents@7.0.0` foi feita em um prefixo npm novo, com `--ignore-scripts --no-package-lock --no-audit --no-fund`, e saiu com código 0. O Node usado para rodar o REA foi o 24.22.1. Claude Code, Node compatível, JDK e Ghidra foram reaproveitados como dependências da máquina.
- O servidor foi registrado no escopo de usuário do perfil novo com `claude mcp add-json --scope user rea -`. O `settings.json` isolado recebeu `env.ENABLE_TOOL_SEARCH` com o valor `"false"`. A variável não foi exportada no processo do terminal.
- A nova sessão apresentou `rea` com `source: user` e `status: pending`. Ela encerrou com código **1** e a mensagem `Not logged in · Please run /login`, antes de chamar as ferramentas MCP. O SHA-256 da amostra permaneceu igual. O resultado de código 0 da seção anterior se refere ao perfil previamente autenticado.

Para reproduzir a autenticação inicial, mantenha `CLAUDE_CONFIG_DIR` apontando para o perfil novo e execute `claude auth login`. Confirme código 0 com `claude auth status` e repita os comandos do [prompt de instalação e testes](PROMPT-INSTALACAO-E-TESTES.md) nesse perfil.

### Resultado após o login

Após autenticar o perfil isolado com `claude auth login`, a primeira sessão respondeu antes de o servidor MCP ficar disponível. Ela retornou código 0 sem executar as ferramentas e foi descartada como validação. Em uma nova sessão, o agente pôde aguardar a conexão dando acesso ao recurso nativo `WaitForMcpServers` com `--tools WaitForMcpServers` e instruindo o modelo a esperar caso o servidor aparecesse como pendente.

No reteste, o Claude Code 2.1.346 com `claude-haiku-5-5` conectou o REA 7.0.0 com `source: user`. O log registrou `WaitForMcpServers`, `open_binary` identificando PE x86_64, `procedure_pseudo_code` retornando `return a + b;` pelo Ghidra 12.2 e `close_binary` respondendo `{"result":null}`. O resultado final foi `subtype: success`, `is_error: false` e **código de saída 0**. A resposta final foi entregue sem HTTP 400, e o SHA-256 antes e depois coincidiu com o da tabela acima.

`CLAUDE_CONFIG_DIR` serviu apenas para selecionar o perfil isolado. A sessão tomou o registro permanente e `ENABLE_TOOL_SEARCH=false` do perfil, sem exportar essa opção no terminal e sem usar `--settings` ou `--mcp-config`.

## Reprodução do prompt atualizado em outro clone e perfil novo

Base testada: `4edc76d3f3b0232652eba87f1e437623a7dcf5e0`, em um clone novo da `main`, inicialmente limpo. A verificação cobre especificamente o REA no Claude Code.

- O diretório isolado selecionado com `CLAUDE_CONFIG_DIR` começou vazio. A consulta `claude mcp get rea` confirmou a ausência do servidor, e `claude auth status` saiu com código 1 antes de qualquer configuração. Nenhum arquivo de autenticação ou configuração de outro perfil foi copiado.
- O pacote `rea-agents@7.0.0` foi instalado em um prefixo novo com `--ignore-scripts --no-package-lock --no-audit --no-fund`. A instalação aproveitou o cache local do npm. O executável do Claude Code, Node, JDK, Ghidra e compilador já existiam na máquina.
- O registro via `claude mcp add-json --scope user rea -` e `env.ENABLE_TOOL_SEARCH = "false"` foram gravados apenas no perfil novo.
- Uma amostra PE x86_64 foi recompilada a partir do C do guia com `gcc -g -O0` para reproduzir `soma_rea`. Ela não foi executada.

A primeira execução repetiu o comando do prompt com `--tools WaitForMcpServers`. O log identificou o REA como `connected` com `source: user`, mas a sessão terminou com código **1** e `Not logged in · Please run /login` antes das três chamadas. O SHA-256 permaneceu `4068d203cc2b83a1f2c0fa3226b901fb228f59e0109f2abf30e786f6070aeca1`. A validação da versão atualizada do prompt aguarda o login nesse perfil e uma sessão nova. O código 0 da seção anterior se refere ao outro perfil já autenticado.
