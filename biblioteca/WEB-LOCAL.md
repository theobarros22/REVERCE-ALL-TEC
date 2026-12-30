# Análise web local

Use uma pasta privada em L: para cada caso. O inventário de ZIP identifica os arquivos. O leitor de tabela extrai dados estáticos. O Pomerado confere o DOM. O reverse-api-engineer valida um cliente em uma API de laboratório. Cada evidência tem uma origem própria.

## Tabela estática

Confira a atribuição e o esquema no arquivo antes de usar o leitor. Ele aceita uma atribuição literal única com linhas separadas por quebra de linha e campos separados por barra vertical. O reconhecimento é textual, inclusive em comentários. Compare o resultado com o parser do aplicativo. O leitor recusa interpolação, escapes, colunas duplicadas, largura divergente e atribuições ambíguas. Todos os campos saem como texto.

~~~powershell
python -B -X utf8 biblioteca/tabela_local.py L:\DADOS\caso\app.js registros id nome valor
~~~

Use somente arquivos pequenos e revisados. Valide chaves, referências e totais antes de utilizar os dados. Preserve o hash da entrada e a versão do extrator.

## Ensaio combinado no Windows

Prepare o [laboratório de API](RAE-LOCAL.md) e o [ambiente WSL](../pomerado/README.md). Revise o cliente e o artefato antes de executá-los. Use a distribuição Pomerado com as dependências em /opt/pom-test. O exemplo pressupõe a rota /demo e uma seção com h2#etapas e oito h3. Use a rota e o identificador do artefato real. O JSON de referência precisa conter titulo e etapas em ordem, obtidos de maneira independente.

~~~powershell
$env:TEMP = 'L:\DADOS\tmp'
$env:TMP = $env:TEMP
$env:RAE_HOME = 'L:\DADOS\rae-lab\state'
$env:OPENAI_API_KEY = $null
$env:PYTHONIOENCODING = 'utf-8'
$d = 'L:\DADOS\pomerado-integrations'
python -B -X utf8 biblioteca/web_local.py L:\DADOS\rae-lab\result.json "$d\artefato-revisado" "$d\pagina.html" "$d\expected.json" --route /demo --heading etapas
~~~

A saída JSON contém pagina e api_catalogo_sintetico. Diagnósticos seguem para stderr. O cliente consulta somente o servidor local de teste. O replay usa os artefatos anteriores e dispensa o modelo. Mantenha entradas e saídas privadas.

## Evidências

- Windows e WSL2. O artefato de leitura retornou título e oito itens iguais à referência. O controle com textos novos passou. A página com sete itens terminou com código 1 esperado.
- O cliente local fez um GET por caso. Amostra com dois produtos, item alterado e lista vazia coincidiram integralmente. A execução conjunta terminou com código 0.
- A suíte local passou em 40 testes após incluir a pasta Pomerado na distribuição. Uma execução anterior também excedeu o prazo de um teste. A repetição isolada da suíte passou com o limite original.
- O mint com o adaptador revisado ainda precisa de uma execução bem-sucedida. O ensaio reutilizou a versão anterior do artefato. A cobertura de API se limita ao catálogo sintético.

## Próxima ação para o agente

1. Reproduza a verificação e guarde os resultados locais. Para outra página, identifique o esquema e construa uma referência independente. Compare uma entrada válida, uma alterada e outra incompleta.
2. Para um novo mint, confirme o login do Codex e use uma pasta inédita com dados fictícios. Faça a revisão antes do replay. Registre o código de saída e o primeiro erro saneado.
3. Para uma API própria, use uma amostra local com contrato conhecido. Registre método, campos, casos vazios e erros. Mantenha os dados da página e os dados do laboratório associados às suas fontes.
4. Rode a suíte e verifique o pacote portátil. Deixe o REA independente. Registre versão, comandos, divergências, limites e próximo passo no checkpoint.
