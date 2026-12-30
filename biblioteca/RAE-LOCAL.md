# API local com reverse-api-engineer e Codex

A pergunta é se um cliente gerado a partir da página consegue ler dados que o agente nunca viu. O [ensaio](rae_local.py) abre um servidor HTTP em 127.0.0.1, em porta temporária. A página consulta um catálogo fictício. O agente recebe a URL da página e a tarefa de gerar um cliente Python. A verificação ocorre depois de desligar o servidor inicial, usando o mesmo endereço e respostas novas.

## Resultado no Windows

Em 30/12/2026, no disco L:, com Python 3.13.14, reverse-api-engineer 0.19.0, Node 24.21.0 e Chrome em modo headless, a verificação prévia confirmou a sessão do Codex. O agente terminou com código 0. O servidor contou duas consultas ao catálogo durante a geração. O resultado indicou o modo chrome-mcp e um arquivo api_client.py. O campo har_path ficou vazio.

A revisão do cliente confirmou uma requisição GET para /api/catalog, limite de 10 segundos, redirecionamentos desativados e leitura do JSON. A verificação executou o mesmo arquivo três vezes, em processos novos. Cada execução fez uma consulta ao catálogo, devolveu o JSON esperado e terminou com código 0.

| Caso | Resposta esperada | Resultado |
|---|---|---|
| Amostra | Caneca e Lapis, com preços em centavos | 2 itens conferidos |
| Alterado | Apenas Café, ID 43, preço 999 | 1 item conferido |
| Vazio | Lista vazia | 0 itens conferidos |

O caso alterado distingue uma leitura real da repetição da amostra inicial. A comparação inclui campos, valores e ordem dos itens. O cliente desta rodada fixou a porta na URL. O verificador reabre a mesma porta e interrompe o teste se ela estiver ocupada. O ensaio cobre apenas a leitura de dados públicos fictícios em uma API própria. A geração pode variar entre execuções.

## Repetir em PowerShell

Use uma sessão nova do PowerShell 7 com Chrome, Node com npx, uv e Python 3.13 disponíveis. Confirme o login do Codex com `codex login status`. A instalação e o modelo precisam de acesso à rede. O agente usa o SDK do Codex e pode executar código. Use somente o catálogo sintético e uma pasta de trabalho vazia. O SDK pode criar um vínculo local com o login do Codex. Mantenha todo o estado e as saídas fora do Git.

```powershell
$repo = 'L:\PROJETOS\REVERCE-ALL-TEC'
$lab = Join-Path 'L:\DADOS' ('rae-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $lab | Out-Null
Set-Location $lab
$env:TEMP = $env:TMP = $lab
$env:UV_CACHE_DIR = Join-Path $lab 'uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $lab 'python'
$env:npm_config_cache = Join-Path $lab 'npm-cache'
$env:PIP_CACHE_DIR = Join-Path $lab 'pip-cache'
$env:RAE_HOME = Join-Path $lab 'state'
$env:OPENAI_API_KEY = $null
$env:ANTHROPIC_API_KEY = $null
New-Item -ItemType Directory -Path $env:RAE_HOME | Out-Null
'{"sdk":"codex","agent_provider":"chrome-mcp","codex_effort":"low"}' |
    Set-Content -Encoding utf8NoBOM "$env:RAE_HOME\config.json"
uv venv .venv --python 'L:\ferramentas\python\cpython-3.13.14-windows-x86_64-none\python.exe'
if ($LASTEXITCODE) { throw 'Ambiente indisponível' }
uv pip install --system-certs --python .\.venv\Scripts\python.exe 'reverse-api-engineer[codex]==0.19.0'
if ($LASTEXITCODE) { throw 'Instalação incompleta' }
$env:Path = "$lab\.venv\Scripts;$env:Path"
$ensaio = Join-Path $repo 'biblioteca\rae_local.py'
python -B -X utf8 $ensaio
if ($LASTEXITCODE) { throw 'Falha na geração' }
```

Ajuste os caminhos do clone e do interpretador à máquina. Leia o arquivo indicado no final da geração. Confirme que o cliente acessa somente o catálogo local, sem outros destinos, operações de escrita ou comandos externos. Se a revisão passar, execute na mesma sessão e pasta.

```powershell
python -B -X utf8 $ensaio --verificar result.json
if ($LASTEXITCODE) { throw 'Validação falhou' }
```

O aceite exige quatro linhas de confirmação, uma por caso (`amostra`, `alterado`, `vazio` e `indisponivel` com HTTP 503 recusado sem saída JSON). Em caso de erro, preserve o resultado local e registre a etapa e o código de saída. Para repetir a geração, use uma pasta nova. O verificador executa o cliente revisado diretamente, sem isolamento adicional. Use apenas o resultado da própria execução.

## Integração com o laboratório

Na base `58ed631`, o REA 7.2.0 com Node 24.24.0 passou na integração em Windows (código 0) para APK, IPA, Safetensors e ZIP de site, com entradas sintéticas.

O ensaio é opcional e usa um ambiente Python próprio. Para voltar ao REA, feche essa sessão e use o procedimento de [instalação](../INSTALACAO.md). A verificação de regressão usa `python -B -X utf8 testes.py` e `python -B -X utf8 testes.py --integrar` no clone, com o Node compatível apontado em REA_NODE.

## Continuidade

O cenário de indisponibilidade HTTP 503 foi incorporado ao verificador (`rae_local.py`) e validado contra o cliente revisado (1 GET, recusa com código 1 e stdout vazio) e em testes unitários (`biblioteca/test_web_local.py`). Na próxima rodada de geração, use uma pasta nova e registre a versão, as chamadas observadas, a revisão do cliente e as quatro comparações. Publique somente o resumo e o teste sintético.
