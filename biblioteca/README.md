# Engenharia reversa aplicada · Biblioteca REA

**Uma função por vez.** A meta é demonstrar como um comportamento funciona e entregar uma especificação que outra pessoa consiga testar de forma independente.

[Instalação e motores](INSTALACAO.md) · [Trilha de estudos](TRILHA.md) · [Método de investigação](METODO.md) · [Biblioteca comentada](FONTES.md) · [Missão para um agente](AGENTES.md) · [Contribuir](CONTRIBUTING.md)

## Comece em cinco minutos

1. Abra o [exercício de exportação](LAB.md). Use Python 3.14 como no laboratório principal. Faça uma previsão antes de olhar a implementação.
2. Execute `py -3 -B -m unittest -v` na pasta `biblioteca`. Compare a saída com os casos esperados. Isso valida o exemplo local.
3. Para investigar aplicativos, configure o REA pelo [guia de instalação](INSTALACAO.md) e valide o canal MCP separadamente.
4. Escolha uma hipótese e registre observações, alternativas e um contraexemplo na [ficha de investigação](RELATORIO.md).

```mermaid
flowchart LR
 A[Alvo autorizado] --> B[Uma pergunta]
 B --> C[Evidências locais]
 C --> D[Regra e limites]
 D --> E[Implementação independente]
 E --> F{Testes reservados}
 F -->|divergência| C
 F -->|compatível nos casos medidos| G[Relatório e revisão]
```

## Laboratório integrado

[Voltar ao projeto](../README.md) · [Habilidade](../skills/engenharia-reversa-aplicada/SKILL.md) · [Motores](../MOTORES.md) · [Instalação completa](../PROMPT-INSTALACAO-E-TESTES.md)

A coleção inclui Windows, web, Electron, Android, código gerenciado, mídia, cor, cálculos e avaliação de resultados 3D. Estudos privados entram como lições de método. Mantenha artefatos de clientes e dados pessoais fora do Git.

**Estado** · Edição inicial em português. A bibliografia combina fontes oficiais, referências indicadas pelo autor e comentários próprios. Um link catalogado não certifica o curso, o software ou o desempenho descrito.
