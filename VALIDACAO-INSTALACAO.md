# Validação em clone limpo — 13/12/2026

Um segundo agente clonou a branch `main` no mesmo PC Windows x64 e testou o commit `a38d0ea6e20b7864cdeb708deccac5a65a9d6fad`. O clone começou sem dependências locais e sem carregar o perfil do agente anterior. O agente instalou REA 7.0.0 novamente com cache npm novo, copiou o JAR do JADX 0.8.0 após verificar o SHA-256 e aproveitou as ferramentas do sistema. O Node padrão (24.21.0) estava abaixo da faixa exigida. A instalação passou com o Node 24.22.1 selecionado na sessão. O npm registrou um aviso de descontinuação de uma dependência transitiva.

| Ensaio | Resultado |
| --- | --- |
| `testes.py -v` e `testes.py --integrar` | 14/14 testes locais e 4/4 integrações. A cobertura de Android foi o manifesto do APK sintético. |
| Diagnóstico REA | REA 7.0.0, 274 ferramentas no catálogo e Ghidra disponível. O cliente do laboratório iniciou o servidor MCP por stdio. |
| PE nativo e Ghidra | Ghidra 12.2 retornou 80 caracteres de pseudocódigo de `soma_rea` em 55 s. SHA-256 da amostra preservado. `CorRefs.java` e `CorFluxo.java` compilaram, rodaram e produziram saídas com cabeçalhos. A amostra não exercitou marcadores de cor positivos. |
| .NET, 7-Zip e navegador | A DLL sintética foi identificada, o 7-Zip listou e verificou o arquivo de teste e o Playwright conferiu conteúdo em uma página local com Chromium. |
| Localização da fonte do corte | Na mesma amostra sintética de referência, a busca visual acertou 20/20 na primeira sugestão e 20/20 entre as três primeiras. |
| Alinhamento de outro ângulo | Com busca visual, a primeira sugestão ficou dentro de 2 s em 1/20 cortes (mediana 19,463 s, máximo 55,989 s). Com áudio, foram 20/20 dentro de 2 s (mediana 0,0949 s, máximo 0,1277 s). Comparação sobre os mesmos 20 cortes. Os pilotos também diferem na estratégia visual, portanto a diferença observada mede o fluxo combinado. |
| Cor e MLT | Os três ensaios de cor e as duas sondas MLT terminaram com código zero. Uma saída padrão que declarava 10 bits preservou 220 níveis dos 877 da referência. O caminho RGBA64 de controle preservou 877. A sonda registrou aviso de módulo opcional. |

## Pendências e próxima ação

1. Execute o piloto de mídia em gravações autorizadas independentes. Inclua mudança de ângulo, áudio ausente ou ambíguo e deriva. Compare busca visual e busca com áudio nos mesmos cortes e registre recusas. Até essa validação, use a busca visual para sugerir a fonte do corte e mantenha revisão humana para sugestões de alinhamento.
2. Meça a precisão do caminho de cor escolhido em cada formato de entrega, incluindo a profundidade efetiva. Use as tolerâncias e a comparação propostas no [plano de implementação](PLANO-IMPLEMENTACAO.md).
3. Se o agente precisar do REA como ferramenta nativa do seu próprio cliente MCP, repita o teste do mesmo procedimento nesse cliente. O reteste confirmou o servidor iniciado pelo laboratório. Uma instalação em outro PC e a verificação do ZIP original do Ghidra também seguem pendentes. O reteste usou a instalação existente.

Os logs de comandos, códigos de saída e arquivos de evidência ficam na cópia local de validação. O procedimento está no [prompt de instalação e testes](PROMPT-INSTALACAO-E-TESTES.md).
