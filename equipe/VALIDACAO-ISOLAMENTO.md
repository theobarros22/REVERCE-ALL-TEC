# Validação do isolamento e checkpoint de retomada

Data: **17/12/2026**. Repositório: REVERCE-ALL-TEC. Base: `b3adeeed954e494f4fbce52f7d07f418b787ed49`, merge do [PR #1](https://github.com/theobarros22/REVERCE-ALL-TEC/pull/1).

## Resultado e alcance

O PR #1 foi revisado, testado e mesclado. A nova entrega implementa uma fronteira real de arquivos, rede e processos para um **executor Python offline**, com WSL2 + Bubblewrap. Não é somente uma regra no prompt. O processo interno não recebeu o laboratório, o motor do repositório, discos Windows, credenciais ou rede do host.

**13 testes de isolamento passaram, sem falhas, erros ou testes pulados.** Dentro do processo isolado, **29 verificações** passaram. Três políticas quebradas deliberadamente foram detectadas pelas asserções correspondentes. Um exemplo gerou código e executou seu teste internamente com código **0**.

Isso **não** comprova a execução de um agente LLM completo em sala limpa. A separação do histórico/modelo e o canal controlado de inferência continuam pendentes. O demonstrador é determinístico, próprio e sintético; o agente que escreveu a infraestrutura não reconstruiu aqui nenhum software analisado.

Implementação: [isolar.py](isolar.py). Repetição: [guia de isolamento](ISOLAMENTO.md). Evidência estruturada produzida pela suíte: [resultado JSON](resultados/isolamento-2026-12-17.json). Continuação: [prompt do executor](PROMPT-EXECUTOR.md).

## Revisão e merge do PR #1

- Revisão do coletor e do comparador: cobertura declarada para ZIP/APK/IPA/web/ASAR, CPIO odc em PKG, cobertura delimitada em DMG e comparação integral para nativo/.NET/modelos. Não foi encontrada condição bloqueante no escopo do PR.
- Conferidos orçamento compartilhado, recusa de hashes incompletos/inventários contraditórios e separação entre cobertura parcial e equivalência.
- Os documentos do PR #1 diziam corretamente que modelos de agentes ainda não implementavam isolamento do sistema operacional. Essa lacuna motivou a entrega atual.
- Antes do merge: `30 testes`, `OK`, `2.325s`. Merge realizado em `2026-12-17T16:34:18Z`.
- As integrações reais REA/Ghidra descritas no [relatório anterior](../VALIDACAO-CONTEUDO-E-EQUIPE.md) são históricas. Não foram repetidas nem contabilizadas como novas nesta entrega.

## Ambiente observado

| Componente | Versão / estado |
|---|---|
| Windows | x64, build 10.0.26300 |
| Python Windows, suíte existente | 3.14.7 |
| WSL | Ubuntu, versão 2 |
| Distribuição | Ubuntu 26.04.1 LTS |
| Kernel | 6.18.58.1-microsoft-standard-WSL2 |
| Python Linux, executor isolado | 3.14.4 |
| Bubblewrap | 0.11.1 |
| Dependências novas | Nenhuma instalada; ferramentas existentes reutilizadas |

Código, sessões, logs locais e resultados estão em `L:\PROJETOS\rea-biblioteca-publicacao`. O VHD do Ubuntu já existia na infraestrutura do perfil Windows em C: e **não foi migrado**. Não houve instalação de projeto em C:, mas esta entrega não garante ausência de gravações de infraestrutura do WSL nesse disco.

## Ensaios executados

### 0. Regressão da suíte Python existente

Comando: `py -3.14 -B -X utf8 testes.py -v`. Nova execução nesta entrega, em Windows, com retorno **0**. Trecho literal:

```text
----------------------------------------------------------------------
Ran 30 tests in 1.839s

OK
```

### 1. Fronteira real e controles negativos

Comando a partir do PowerShell:

```powershell
wsl -d Ubuntu -- python3 -I -B /mnt/l/PROJETOS/rea-biblioteca-publicacao/equipe/test_isolamento.py --relatorio /mnt/l/PROJETOS/rea-biblioteca-publicacao/tmp/validacao-isolamento.json
```

Trecho literal da execução final do código cujos hashes estão no JSON:

```text
----------------------------------------------------------------------
Ran 13 tests in 6.195s

OK
```

| Teste | Resultado observado |
|---|---|
| Controle positivo no host | Todos os arquivos sentinela e `motor.mjs` legíveis fora da fronteira; servidor de teste acessível |
| Referência isolada | Worker terminou com 0; 29 verificações verdadeiras; saída permitida contendo 47 |
| Hash da SPEC errado | Recusado antes de criar a pasta |
| Reuso de saída | Recusado |
| Bubblewrap ausente | Recusado, sem fallback |
| Configuração inválida do Bubblewrap | Worker não executou |
| Timeout | Executor e filho não produziram o marcador tardio |
| Pasta de destino via symlink | Recusada, sem escrita no laboratório |
| Mutante: laboratório montado | Worker reprovado; asserção de leitura proibida detectou a exposição |
| Mutante: rede compartilhada | Worker reprovado; conexão ao servidor do host demonstrou a quebra |
| Mutante: SPEC gravável | Worker reprovado; abertura para escrita demonstrou a quebra |
| Saída com symlink | Importação recusada; nenhum manifesto de sucesso aceito |
| Destino com `..` | Recusado, sem criar saída ambígua |

As 29 verificações incluem leitura da SPEC e escrita autorizada, acesso negado ao laboratório/arquivo-alvo/credencial fictícia/falso REA e ao motor real, tentativa de travessia de caminhos e chamada direta a `open(2)`, raiz e runtime protegidos, ambiente sem credencial herdada, ausência de interop/montagens Windows e descritores indevidos, rede sem rota externa e sem loopback do host, namespaces distintos, `/proc` restrito, REA e shell indisponíveis, filho ainda isolado, capabilities removidas, `no_new_privs` e bloqueio de novo namespace de usuário.

A credencial era **fictícia**. Não abrimos credenciais reais. A tentativa externa usou o endereço reservado para documentação `192.0.2.1`; o processo recebeu erro de falta de rota. As mutações da política existem só durante os testes e não são opções do launcher público.

### 2. Exemplo executável

Usado o procedimento completo do [guia](ISOLAMENTO.md#demonstração-mínima-sem-llm), com [SPEC sintética](exemplos/SPEC.md) e [worker revisado](exemplos/worker.py), em pasta nova no disco L:.

- Código do launcher/worker: **0**.
- Gerados: `resposta.py`, 30 bytes, e `teste_resposta.py`, 54 bytes.
- O teste da função `resposta() == 47` foi executado por um filho Python **dentro da mesma fronteira**.
- SHA-256 da SPEC: `d39d12fdbabb185d8caaf5de7b760f2b8e029b1901d63bea5e586389a4fb8225`.
- SHA-256 do worker: `3acb8290f3ba38f454675cacca1d34c15ff36ba6c1b8309324ddd04ad469ea47`.
- Nenhum código gerado foi executado automaticamente no host Windows.

O código 0 prova a conclusão desse exemplo, não equivalência com um aplicativo externo.

### 3. Recusa no ambiente incompatível

A CLI foi chamada pelo Python Windows, com entradas inexistentes. Resultado literal:

```text
RECUSADO: RuntimeError: Execute este arquivo pelo Ubuntu/WSL2; não no Python Windows
codigo_python_real: 2
```

O código foi conferido diretamente pelo retorno do subprocesso Python. O executor não tenta executar sem a barreira Linux.

## Limitações e tentativas não aprovadas

Uma alternativa nativa com AppContainer/LPAC foi experimentada localmente e descartada: o Python não inicializou nesse contexto (`0xC0000142`) e a criação da estação privada retornou acesso negado. Esse protótipo não faz parte da entrega, não é fallback e não foi tratado como validação aprovada.

Durante a preparação, houve falhas corrigidas no ensaio: importação do teste com `-I`, suposições excessivas sobre PWD/descritor de biblioteca somente leitura, e ordem da opção do mutante de rede. Depois das correções, a referência e os três controles quebrados tiveram seus efeitos efetivamente observados. Nenhuma falha de infraestrutura contou como mutante detectado.

Limites que permanecem:

- O launcher e o host são confiáveis. Um usuário/administrador do host pode alterar a política; não entregue shell do host ao reconstrutor.
- Não há filtro seccomp próprio nem quota agregada contra muitos processos ou muitos arquivos. A conferência de 64 MiB é posterior; **não é quota de disco**. Use somente workers operacionais revisados, não malware.
- A SPEC e o worker precisam de revisão de conteúdo. A barreira impede leituras, mas não identifica contaminação de conhecimento já embutida nesses arquivos.
- Não foi provisionado agente de IA com contexto independente nem broker de inferência. Não conceder rede e credenciais do host para contornar essa pendência.
- A compatibilidade comprovada é a combinação acima. Docker, macOS, cliente Windows nativo e outras distribuições não foram validados.
- Não houve nova execução do original estudado, teste com malware, controle de mouse/teclado, reconstrução de produto nem ensaio de equivalência. As três mutações desta entrega são da **política de isolamento**; não substituem mutações semânticas de um produto.
- Não foi criada CI nesta entrega. Os resultados são locais.

## 🧠 AI Brain: Handover de Contexto

**Projeto:** REVERCE-ALL-TEC — fronteira entre investigação e reconstrução.

### 🎯 Objetivo

Investigar com evidências, entregar contrato saneado e permitir implementação independente sem acesso do reconstrutor ao laboratório.

### 🛑 Regras e Parâmetros Definidos

- Novos projetos, resultados e temporários no disco de dados; neste PC, L:.
- Não reinstalar REA/Ghidra funcionais nem executar alvos por padrão.
- Não publicar originais, evidências privadas, código recuperado, histórico ou credenciais.
- A SPEC de um recurso novo exige aprovação antes da reconstrução.
- Contexto independente e barreira de arquivos/rede são requisitos diferentes; ambos devem ser demonstrados.

### 💾 Estado Atual

PR #1 integrado em `b3adeee`; comparação por conteúdo preservada. Launcher offline implementado em `equipe/isolar.py`, validado com 13 testes, 29 verificações e três políticas quebradas. Exemplo sintético com código 0. Resultados públicos não contêm as sentinelas nem tokens.

### 🚀 Próxima Ação

Leia [ISOLAMENTO.md](ISOLAMENTO.md) e [PROMPT-EXECUTOR.md](PROMPT-EXECUTOR.md). Antes de usar um LLM real, desenhe um broker de inferência de escopo restrito, sem comandos/leitura de host e sem consulta ao analista. Preserve rede externa bloqueada no ambiente interno; estabeleça protocolo e orçamento, use contexto novo e acrescente testes de tentativa de fuga pelo broker. Não declare essa integração pronta a partir do executor offline. Para piloto de produto, obtenha alvo autorizado e aceite da SPEC, reserve casos e só então reconstrua em contexto independente.
