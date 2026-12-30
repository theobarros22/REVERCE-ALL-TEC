# Análise web local

Use uma pasta privada em L: para cada caso. O inventário de ZIP identifica os arquivos. O leitor de tabela extrai dados estáticos. O Pomerado confere o DOM. O reverse-api-engineer valida um cliente em uma API de laboratório. Cada evidência tem uma origem própria.

## Tabela estática

Confira a atribuição e o esquema no arquivo antes de usar o leitor. Ele aceita uma atribuição literal única com linhas separadas por quebra de linha e campos separados por barra vertical. O reconhecimento é textual, inclusive em comentários. Compare o resultado com o parser do aplicativo. O leitor recusa interpolação, escapes, colunas duplicadas, largura divergente e atribuições ambíguas. Todos os campos saem como texto.

~~~powershell
python -B -X utf8 biblioteca/tabela_local.py L:\DADOS\caso\app.js registros id nome valor
~~~

Use somente arquivos pequenos e revisados. Valide chaves, referências e totais antes de utilizar os dados. Preserve o hash da entrada e a versão do extrator.

## Ensaio combinado no Windows

Prepare o [laboratório de API](RAE-LOCAL.md) e o [ambiente WSL](../pomerado/README.md). Revise o cliente e o artefato antes de executá-los. Use a distribuição Pomerado com as dependências em /opt/pom-test. O comando aceita `--heading ID` (para `h2#ID`) ou `--section ID` (para `section#ID`), rota raiz `/` ou subrota e qualquer quantidade positiva de etapas definidas no JSON de referência. Todos os caminhos precisam estar em discos de dados fora de `C:`. O JSON de referência precisa conter `titulo` e `etapas` em ordem, obtidos de maneira independente.

~~~powershell
$env:TEMP = 'L:\DADOS\tmp'
$env:TMP = $env:TEMP
$env:RAE_HOME = 'L:\DADOS\rae-lab\state'
$env:OPENAI_API_KEY = $null
$env:PYTHONIOENCODING = 'utf-8'
$d = 'L:\DADOS\pomerado-integrations'
python -B -X utf8 biblioteca/web_local.py L:\DADOS\rae-lab\result.json "$d\artefato-revisado" "$d\pagina.html" "$d\expected.json" --route /demo --heading etapas
~~~

A saída JSON contém `pagina` e `api_catalogo_sintetico`. Diagnósticos seguem para `stderr`. O cliente consulta somente o servidor local de teste (incluindo o caso de erro HTTP 503). O replay usa artefatos revisados e dispensa o modelo. Mantenha entradas e saídas privadas.

## Evidências

- Windows e WSL2 (clone em `H:` e dados em `L:`): validado em dois esquemas independentes — página com `h2#como-funciona` (8 etapas, controle alterado aprovado, 7 etapas recusadas com código 1) e segunda página HTML local em pasta privada com rota `/` e `section#oferta` (11 etapas, controle alterado aprovado, 10 etapas recusadas com código 1).
- O cliente local fez 1 GET por caso nos quatro cenários: amostra com dois produtos, item alterado, lista vazia e HTTP 503 recusado (código 1 sem saída JSON). Ambas as execuções conjuntas terminaram com código 0.
- A suíte local cobre `tabela_local.py`, `rae_local.py` (incluindo HTTP 503), `web_local.py` (discos de dados fora de `C:`), `pomerado/verificar.py` e o parser de eventos/erros de `pomerado/adapter.mjs`.
- Causa raiz do erro no mint anterior identificada: o CLI do Codex está autenticado, mas atingiu o limite de uso da conta ChatGPT na janela da rodada. O adaptador (`pomerado/adapter.mjs`) foi corrigido para reportar explicitamente `Limite de uso do Codex atingido` em vez de mascarar a causa com código 1 genérico. O novo mint ao vivo segue pendente apenas da liberação de cota do Codex.

## Próxima ação para o agente

1. Após a liberação de cota do Codex (`codex login status` + chamada simples), execute `pomerado/verificar.py <destino-novo> --mint` em pasta inédita com dados fictícios, revise o artefato gerado e repita o replay.
2. Para uma API própria, use uma amostra local com contrato conhecido. Registre método, campos, casos vazios e erros. Mantenha os dados da página e os dados do laboratório associados às suas fontes.
3. Rode a suíte completa (`python -B -X utf8 testes.py -v`) e verifique o pacote portátil. Deixe o REA independente.
