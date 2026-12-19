# Laboratório 01 · Por que uma nota virou três colunas?

[Início](README.md) · [Ficha](RELATORIO.md)

O exemplo é original e funciona em memória. A pergunta é se uma vírgula no título cria outra coluna. Antes de abrir o código, preveja a saída para um título com vírgula e outro com aspas.

Na raiz do projeto, entre em `biblioteca` para executar estes comandos.

```powershell
py -3 -B -c "from exportar import exportar; print(repr(exportar([('Um, dois','texto')])))"
py -3 -B -m unittest -v
```

**Hipótese A.** O programa simplesmente junta os campos com vírgula. **Hipótese B.** O programa protege delimitadores em campos de texto. Uma nota sem pontuação é compatível com ambas.

Inspecione [a função](exportar.py). Siga a criação do destino, a escolha do terminador, a escrita do cabeçalho e a emissão dos dados. Compare o texto bruto com o que um leitor CSV recupera. Conte registros lógicos, pois uma quebra de linha pode estar dentro de um campo.

Os [seis testes](test_exportar.py) (cinco casos originais de formato mais o controle de três mutantes semânticos) cobrem entrada vazia, Unicode, campo vazio, vírgula, aspas, ordem, repetição e quebra de linha. A saída esperada para o primeiro exemplo é `'titulo,texto\r\n"Um, dois",texto\r\n'`.

**Desafio independente.** Um colega descreve o formato sem mostrar a implementação. Outro escreve um exportador com a mesma interface. O revisor reserva um caso com vírgula, aspas e quebra no mesmo campo. Compare valores e bytes separadamente. Registre o primeiro desvio. Use somente dados fictícios e inspecione a saída como texto.

Este exercício cobre o formato CSV. A etapa de interface e IPC pertence ao [estudo oficial de notas](https://rea.tools/first-investigation/).
