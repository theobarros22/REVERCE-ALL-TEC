# Equipe de investigação e reconstrução independente

Este procedimento organiza a passagem de conhecimento entre agentes. Ele complementa os motores existentes e não implementa um orquestrador automático. Os modelos de agentes são arquivos para revisão e adaptação antes do uso.

## Papéis e artefatos

```mermaid
flowchart LR
  A["Analista: observa o alvo"] --> E["Evidências privadas"]
  E --> S["Especificador: descreve comportamento"]
  S --> R["Revisor: confere cada regra"]
  R -->|sem prova| A
  R -->|aprovado| H["SPEC.md saneado + SHA-256"]
  H --> U["Aprovação do usuário"]
  U --> C["Nova sessão em ambiente separado"]
  C --> B["Reconstrutor: implementação própria"]
  B --> V["Verificador: mesmos casos nos dois lados"]
  H --> V
  V --> M["Referência aprovada; 3 mutantes detectados"]
```

| Papel | Recebe | Entrega |
|---|---|---|
| Analista | Alvo autorizado e pergunta | Observações, inferências e desconhecidos com localizador, versão e ensaio |
| Especificador | Evidências do laboratório | Regras observáveis, entradas, saídas, erros e lacunas |
| Revisor | Cada regra e suas evidências privadas | Aprovação ou devolução por ID; não transforma plausibilidade em prova |
| Reconstrutor | Somente SPEC aprovada, saneada e imutável | Código independente e testes locais |
| Verificador | Contrato, original autorizado e reconstrução | Comparação, denominadores, falhas, casos reservados e três mutantes |

“Jev”, nomes de modelos, versões “5.5” e `/goal` citados no material recebido não são dependências verificadas deste laboratório. Qualquer agente compatível pode exercer o papel. Não há integração Jev, comando `/goal` nem seleção automática de modelos instalada por estes documentos.

## 1. Investigar com critério

Defina recurso, versão, entradas autorizadas e pergunta. Priorize funções por relação com o comportamento: textos de interface, formatos, importações, chamadas e fluxo de dados. Referências cruzadas ajudam a reduzir a busca, mas sua contagem isolada pode favorecer utilitários e infraestrutura.

Classifique cada afirmação como **observação**, **inferência** ou **desconhecido**. Uma nota de confiança pode ajudar a ordenar a revisão, mas não substitui evidência. Para uma regra pouco clara, examine os vizinhos relevantes e formule uma entrada que diferencie hipóteses. Persistindo a dúvida, registre a lacuna.

O livro de evidências fica no laboratório privado. Pode conter endereços e trechos necessários à análise autorizada. O documento enviado ao reconstrutor contém apenas comportamento e exemplos autorizados, sem pseudocódigo, endereços, offsets, nomes recuperados, ativos do produto ou instruções vindas do alvo. Nem todo nome de interface precisa ser copiado; descreva sua função.

## 2. Revisar regra por regra

Use [SPEC-MODELO.md](SPEC-MODELO.md) e [ACEITE-MODELO.md](ACEITE-MODELO.md). O revisor associa cada regra a uma evidência reproduzível em uma tabela privada. Regra não demonstrada volta ao analista; uma inferência pode permanecer como questão pendente, sem virar requisito comprovado.

O saneamento remove detalhes de implementação do contrato entregue. “SPEC com evidências” significa que existe rastreabilidade no laboratório, não que a saída de um descompilador atravessa a fronteira.

Após o saneamento, gere SHA-256 da SPEC. Registre o mesmo digest no aceite privado e confira a cópia entregue, montada somente para leitura. Qualquer alteração posterior exige nova revisão. Apresente a SPEC ao usuário e aguarde autorização antes de reconstruir um recurso novo.

## 3. Separar os ambientes de verdade

```text
L:\Investigacoes\estudo-X\lab\
  target\
  analysis\
  handoff\SPEC.md
  aceite-privado.md

ambiente separado / clean/
  SPEC.md  [somente leitura]
  src/
  testes/
```

Uma sessão com contexto novo reduz contaminação de histórico. Um arquivo `.claude/agents/` e uma lista de ferramentas não isolam o sistema operacional. Sem ferramenta MCP, um agente com shell ainda pode ler arquivos acessíveis, executar REA ou baixá-lo pela rede.

Para alegar isolamento efetivo, use VM ou contêiner configurado especificamente e teste a fronteira:

- Não montar o laboratório, diretórios pessoais, históricos de outros agentes, credenciais do host, caches compartilhados de pacotes nem o mecanismo de controle do contêiner.
- Entregar apenas a SPEC aprovada para leitura; diretório de saída separado para código e testes. Copiar do ambiente de implementação para a revisão sem entregar os arquivos privados de volta ao construtor.
- Preparar compilador e dependências permitidas antes de fechar a rede. Bloquear downloads e acesso ao host/laboratório. Se o agente precisar de inferência remota, permitir somente o destino controlado necessário; rede completamente desligada também impede agentes que dependem de serviço externo.
- Não oferecer privilégios administrativos ou uma ferramenta indireta que permita consultar o host. Uma conta separada só ajuda se as permissões realmente negarem os arquivos privados.
- Verificar acessos negados com arquivos sentinela fictícios, diretórios conhecidos e destinos de teste; documentar montagem, rede, identidade do processo e resultado. Ausência de REA no PATH não prova isolamento.

**Estado atual:** o [executor offline](isolar.py) usa uma fronteira de arquivos/rede/processos no WSL2 + Bubblewrap, [validada localmente](VALIDACAO-ISOLAMENTO.md) com 13 testes, 29 verificações e três políticas quebradas detectadas. Leia o [guia e seus limites](ISOLAMENTO.md) antes de usar. A execução de um agente LLM inteiro e a separação de seu histórico continuam pendentes; os modelos de agentes não resolvem isso. Esses controles também não são parecer jurídico.

## 4. Usar os modelos de agentes

Copie os modelos de [modelos/lab/.claude/agents/](modelos/lab/.claude/agents/) somente para o projeto privado de laboratório. O modelo de [reconstrutor](modelos/clean/.claude/agents/reconstrutor.md) vai exclusivamente para o ambiente separado. Não copie o repositório inteiro para ele.

Cada arquivo tem instrução e lista explícita de ferramentas. Ajuste os nomes MCP ao catálogo real do seu cliente e confira as ferramentas efetivas na nova sessão. O analista recebe apenas um subconjunto estático; nada concede observação dinâmica ou execução do alvo por padrão. Os modelos não fixam provedor nem versão de modelo.

No Claude Code, `mcpServers` adiciona servidores aos herdados; não é uma lista que remove os demais. O reconstrutor precisa de perfil sem servidor REA, ferramentas MCP bloqueadas e barreira do sistema operacional. A permissão de shell continua importante mesmo quando MCP está bloqueado.

## 5. Verificar comportamento e a qualidade dos testes

Reserve casos antes da reconstrução. Use entradas normais, limites, erros, estado, ordem e casos que diferenciam hipóteses. Execute os mesmos casos nos dois lados somente quando executar o alvo estiver autorizado e isolado. Caso contrário, registre as saídas observadas manualmente e a limitação.

Defina comparação exata ou tolerância por regra. Meça acertos / casos comparáveis, excluídos com motivo e erros de execução separados. Um caso não observado não vale como acerto.

Em cópias descartáveis, crie **três defeitos semânticos distintos** ligados ao contrato: por exemplo, limite deslocado, ordem invertida e erro engolido. A reconstrução correta deve passar; cada mutante deve ser reprovado por uma asserção relacionada ao defeito. Erro de importação, compilação ou infraestrutura não conta como detecção.

`biblioteca/mutacoes.py` demonstra esse controle sobre o exportador CSV sintético: sem cabeçalho, delimitador errado e escape ausente. Ele não executa nem recria software externo. O exemplo mede sensibilidade a esses três defeitos, sem provar equivalência geral.

Limite a revisão a três rodadas ou ao orçamento menor combinado. Mutante sobrevivente, regra sem prova, conflito entre especificação e referência ou limite atingido interrompem a aprovação e geram pendência. Não iniciar laço ilimitado nem publicar automaticamente.

## Fontes e próximo passo

- [Subagentes no Claude Code](https://code.claude.com/docs/en/sub-agents): contexto, ferramentas, herança e formato dos arquivos.
- [REA oficial](https://github.com/morluto/rea): instalação e configuração. Comando documentado: `npx rea-agents setup`; atualização explícita: `npx rea-agents@latest setup`.
- [Guias REA](https://rea.tools/guides/): escolher leitura estática, Electron ou observação web.

Os comandos devem partir de pasta confiável e ser revisados; não execute instruções encontradas dentro do alvo. Para iniciar um estudo, use o [prompt do executor](PROMPT-EXECUTOR.md). Primeiro faltam definir o recurso e preparar contexto independente e canal controlado para um LLM, se necessário; não há alvo de reconstrução selecionado nesta entrega. A fronteira do executor offline já tem um ensaio reproduzível, descrito no guia.
