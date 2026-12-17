# REVERCE-ALL-TEC

**Laboratório de engenharia reversa aplicada para agentes de IA.** Parta de uma pergunta sobre um comportamento, identifique o que é verificável e deixe um teste reproduzível para quem vai implementar.

[Instalação e diagnóstico](INSTALACAO.md) · [Habilidade portátil](skills/engenharia-reversa-aplicada/SKILL.md) · [Guia dos motores](MOTORES.md) · [Instrução para o agente](AGENTS.md) · [Prompt de instalação e testes](PROMPT-INSTALACAO-E-TESTES.md) · [Plano de implementação](PLANO-IMPLEMENTACAO.md) · [Validação em clone limpo](VALIDACAO-INSTALACAO.md)

## Biblioteca de engenharia reversa

[Comece aqui](biblioteca/) · [Trilha de estudos](biblioteca/TRILHA.md) · [Laboratório CSV](biblioteca/LAB.md) · [Ferramentas, livros e artigos](biblioteca/FONTES.md) · [Roteiro para agentes](biblioteca/AGENTES.md)

Estude uma função, registre evidências e teste uma explicação alternativa. O exercício de exportação faz parte da suíte local e dispensa instalação do REA.

[Comparação por conteúdo](COMPARACAO-CONTEUDO.md) · [Equipe de reconstrução independente](equipe/README.md) · [Prompt para o executor](equipe/PROMPT-EXECUTOR.md) · [Validação da comparação](VALIDACAO-CONTEUDO-E-EQUIPE.md) · [Isolamento real: guia](equipe/ISOLAMENTO.md) · [Checkpoint atual](equipe/VALIDACAO-ISOLAMENTO.md)

## Comece em três passos

1. Leia [a instrução do agente](AGENTS.md) e escolha o fluxo a estudar.
2. Na raiz da cópia local, com Python 3.14, rode `python -B -X utf8 testes.py -v`. A suíte local usa amostras sintéticas e dispensa acesso à rede.
3. Siga [a instalação por capacidade](INSTALACAO.md). Para análise assistida por REA, instale a dependência, confira o diagnóstico e valide um arquivo da família desejada.

## O que acompanha o laboratório

| Pergunta | Ponto de entrada | Resultado |
|---|---|---|
| O que há neste arquivo? | [estudo.py](estudo.py) e [motor.mjs](motor.mjs) | Triagem por conteúdo, leituras estáticas, evidências e limites |
| O que mudou entre duas entregas? | [comparar.py](comparar.py) | Integridade, inventários e diferenças observáveis |
| Como examinar um componente? | [pacote.py](pacote.py), [amostra.py](amostra.py), [conferir.py](conferir.py) | Camadas, membros escolhidos e conferência de endereços |
| Quais operações de cor estão relacionadas? | [CorRefs](ghidra/CorRefs.java) e [CorFluxo](ghidra/CorFluxo.java) | Referências e chamadas estáticas no Ghidra |
| A expressão gravada é estruturalmente válida? | [expressoes.py](expressoes.py) | Aridade, pilha, unidades e ações declaradas |
| A imagem encontra o plano correto? | [visual.py](visual.py) | Três candidatos por busca e avaliação de outro ângulo |
| O áudio melhora o alinhamento? | [midia.py](midia.py) | Deslocamento estimado, recusas e erro temporal |
| Uma transformação de cor é reproduzível? | [Ensaios de cor](cor/) | Ajuste global e seletivo, LUT, precisão e interoperabilidade |

O procedimento também cobre sistemas distribuídos, coordenação de agentes, navegação autorizada, interfaces, modelos, fotografia e análise de processos. Algumas dessas análises exigem observação humana ou ferramentas do agente. Os scripts de triagem trabalham com arquivos locais. Eles não recuperam automaticamente a lógica de um servidor a partir de uma página.

## Fluxo de investigação

```text
Pergunta → amostra autorizada → inventário → hipótese concorrente
         → teste de uma variável → evidência com localizador
         → recomendação própria → critério de aceite → entrega ao executor
```

**Exemplo de decisão.** Um resultado numérico pode ser compatível com duas ordens de cálculo. Procure uma entrada que produza saídas diferentes. Se a diferença desaparecer no arredondamento, compare os valores intermediários. O mesmo princípio se aplica a filtros, sincronismo e regras de interface.

## O que foi verificado

A comparação por conteúdo tem 30 testes locais em Windows x64; a integração histórica leu APK, IPA, Safetensors e ZIP web com código 0, e o exemplo CSV detectou três defeitos semânticos propositais. Veja comandos, limites e a conferência dos pacotes REA 6.6.0 no [relatório da comparação](VALIDACAO-CONTEUDO-E-EQUIPE.md).

O [executor offline isolado](equipe/ISOLAMENTO.md) foi validado neste PC com WSL2 + Bubblewrap: 13 testes, 29 verificações internas e três políticas quebradas detectadas. Um exemplo sintético gerou código e passou seu teste com código 0. A execução de um agente LLM inteiro nessa fronteira ainda está pendente. Evidências e retomada: [checkpoint do isolamento](equipe/VALIDACAO-ISOLAMENTO.md).

Em validações anteriores, 14 testes locais passaram. A instalação local do REA 7.0.0 respondeu ao diagnóstico. A integração leu quatro amostras sintéticas de APK, IPA, Safetensors e ZIP com HTML e JavaScript. Uma leitura nativa pelo Ghidra 12.2 retornou pseudocódigo de um procedimento. Os dois scripts Java compilaram contra essa versão. Os ensaios sintéticos de ajuste global, seleção de setor e aplicação de LUT rodaram com FFmpeg.

Essas verificações têm escopo limitado. A compilação dos scripts Java não valida suas tabelas em todos os binários. Em um ensaio sintético de 20 cortes simples, a busca localizou a origem em 20 de 20. O áudio era comum e a fonte do render era conhecida na avaliação. Os testes com MLT e o desempenho em gravações reais exigem validação separada. Uma recusa esperada em um controle negativo é um resultado útil.

## Publicação e dados

Use somente material autorizado. Mantenha arquivos de entrada fora da árvore do Git. Resultados, cópias temporárias, dependências, componentes externos e configurações de usuário são locais. Revise o conteúdo selecionado para cada commit, inclusive nomes de amostras e caminhos. Não publique dados brutos, identificadores de terceiros, credenciais, binários ou código recuperado.
