# Plano de implementação e critérios de aceite

Este plano parte da [instalação e dos testes do laboratório](PROMPT-INSTALACAO-E-TESTES.md). Use a linha de base sintética para conferir o ambiente e reserve amostras independentes para decidir sobre a adoção dos motores.

| Ordem | Entrega | Critério de aceite |
| --- | --- | --- |
| 1 | Repetir a instalação com outro agente em uma cópia limpa no disco de dados | Registrar versões e commit em [VALIDACOES.md](VALIDACOES.md). Executar a suíte local oficial completa (`python -B -X utf8 testes.py -v`, 34+ testes locais na revisão atual) e as quatro integrações com código zero. Confirmar pseudocódigo de uma função conhecida, SHA-256 da entrada preservado e, se habilitado, resultado equivalente no MCP do agente. |
| 2 | Pilotar busca visual e sincronismo como sugestões revisáveis | Repetir os 20 cortes sintéticos. Em eventos autorizados independentes, registrar acerto da primeira sugestão e entre três, cobertura, recusas e distribuição do erro. Comparar busca visual e busca com áudio sobre os mesmos cortes. Fixar os limiares operacionais antes de avaliar as amostras reservadas. |
| 3 | Pilotar cor e LUT com resultado reproduzível | Repetir os três ensaios de cor e verificar as recusas dos controles negativos. Comparar a fórmula de referência com cada caminho de renderização. Medir o erro por canal e os níveis distintos em rampas de 10 bits. Aprovar cada caminho somente após atender à tolerância definida para a entrega. |
| 4 | Integrar as sugestões e a renderização validadas | Exibir evidência, confiança ou motivo de recusa e permitir revisão antes de aplicar. Salvar a decisão e a versão do motor. Provar que repetir a operação produz o mesmo resultado e que uma falha preserva a entrada. |

## Linha de base confirmada

- A busca visual identificou a fonte em 20 de 20 cortes sintéticos. Com áudio, as 20 consultas de ângulo alternativo ficaram dentro de dois segundos. O erro mediano foi 0,0949 s e o máximo foi 0,1277 s.
- Na comparação de LUT 33, a diferença máxima em relação à fórmula foi de 1 nível em RGB de 8 bits nos caminhos FFmpeg direto e MLT com RGBA explícito. O caminho padrão do MLT teve diferença máxima de 95 níveis na mesma amostra. A sonda de profundidade encontrou saídas declaradas de 10 bits com apenas 220 níveis onde a rampa de referência tinha 877.
- Use FFmpeg como referência nas próximas comparações, meça a profundidade efetiva de cada caminho e mantenha a revisão humana no piloto de mídia até verificar os resultados em amostras independentes.

Salve no checkpoint local os comandos, saídas, métricas e exceções. Publique somente resultados agregados e instruções reproduzíveis.
