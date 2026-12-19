# Prompt para instalar e testar o REVERCE-ALL-TEC

Envie este arquivo completo ao agente executor. Ele prepara o laboratório; não autoriza executar amostras nem implementar um produto.

**Referência medida em 17/12/2026:** [validação independente em clone limpo](VALIDACAO-GHIDRAMCP-CLONE-LIMPO.md), publicada na main pelo PR #5, commit a020d003e986f063d720f14ac76895e86ab31f29. Foram 54 testes aprovados, 23 desmarcados, GhidraMCP real PE/ELF e análise nativa REA com código 0. Esses resultados pertencem àquela rodada, não aprovam automaticamente uma nova instalação.

## Missão e documentos

Prepare e valide o REVERCE-ALL-TEC no Windows x64, usando PowerShell e mantendo os novos arquivos do laboratório em **L:**.

- GitHub: https://github.com/theobarros22/REVERCE-ALL-TEC
- Destino sugerido para instalação nova: L:\PROJETOS\REVERCE-ALL-TEC.
- Clone da validação anterior: L:\PROJETOS\rea-validacao-ghidramcp-retomada-20261217. Preserve-o como evidência; não o sobrescreva nem o apresente como clone limpo de um novo ensaio.
- Branch de referência: main. Registre o commit efetivamente usado.

Leia nesta ordem: [AGENTS.md](AGENTS.md), [habilidade](skills/engenharia-reversa-aplicada/SKILL.md), [INSTALACAO.md](INSTALACAO.md), [MOTORES.md](MOTORES.md), [GHIDRA-MCP.md](GHIDRA-MCP.md), [relatório em clone limpo](VALIDACAO-GHIDRAMCP-CLONE-LIMPO.md) e [CLAUDE-MCP.md](CLAUDE-MCP.md). O [ensaio anterior do Claude](VALIDACAO-CLAUDE-MCP-CLONE-LIMPO.md) complementa o teste de soma_rea.

## 1. Preserve o ambiente e escolha a cópia

Confira git status --short --branch, git remote -v e git rev-parse HEAD, sempre via RTK. Preserve alterações de outros agentes. Para atualização normal, reutilize a cópia funcional em L: e não repita testes já aprovados na mesma revisão/ambiente sem motivo. Para validar instalação do zero, use um diretório novo em L:, com dependências, venv e build novos; não chame uma atualização de clone limpo.

Antes de clonar ou instalar, confira o volume e o espaço. Reserve pelo menos 5 GiB livres além do necessário para os downloads, dependências e amostras. Se houver erro de dispositivo, gravação ou integridade, suspenda novas gravações e registre o problema; não repita instalações automaticamente. O teste de gravação anterior foi pontual e não garante estabilidade permanente.

Não mova nem reinstale ferramentas funcionais. Instalações existentes em C: podem ser reutilizadas; novas ferramentas ficam em L:\FERRAMENTAS, e downloads em L:\PACOTES. Checkouts, ambientes, dependências, caches, perfis do ensaio, mídia, logs e resultados ficam em L:. Não altere PATH global, perfil permanente do REA, Ghidra funcional ou configurações de outros agentes. Não instale IDA Pro MCP nem radare2.

## 2. Configure a sessão em L: antes das instalações

Use uma janela descartável do PowerShell, na raiz do clone. Feche-a ao terminar: as variáveis abaixo valem apenas nessa sessão e seus processos filhos. Confira também se junções/vínculos das pastas usadas continuam apontando para L:.

~~~powershell
$ErrorActionPreference = 'Stop'
$lab = (Resolve-Path -LiteralPath .).Path.Replace('\','/')
if (-not $lab.StartsWith('L:/', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Execute na raiz do clone em L:.'
}
$env:TEMP = "$lab/tmp/system"
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:UV_CACHE_DIR = "$lab/tmp/uv"
$env:UV_PYTHON_DOWNLOADS = 'never'
$env:npm_config_cache = "$lab/tmp/npm"
$env:GRADLE_USER_HOME = "$lab/tmp/gradle"
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:HOME = "$lab/tmp/perfis/home"
$env:USERPROFILE = $env:HOME
$env:APPDATA = "$lab/tmp/perfis/config"
$env:LOCALAPPDATA = "$lab/tmp/perfis/cache"
$env:CLAUDE_CONFIG_DIR = "$lab/tmp/perfis/claude"
$env:JAVA_TOOL_OPTIONS = '-Duser.home="{0}" -Djava.io.tmpdir="{1}"' -f "$lab/tmp/ghidramcp/perfil", $env:TEMP
rtk proxy powershell -NoProfile -Command 'New-Item -ItemType Directory -Force "$env:TEMP", "$env:UV_CACHE_DIR", "$env:npm_config_cache", "$env:GRADLE_USER_HOME", "$env:HOME", "$env:APPDATA", "$env:LOCALAPPDATA", "$env:CLAUDE_CONFIG_DIR" | Out-Null'
$perfilJava = "$lab/tmp/ghidramcp/perfil"
rtk proxy powershell -NoProfile -Command "New-Item -ItemType Directory -Force '$perfilJava' | Out-Null"
~~~

Isso direciona os arquivos dos processos do ensaio; não é uma auditoria de todas as gravações do Windows ou da infraestrutura dos agentes. Não copie credenciais entre perfis. Se existir tools/ambiente-local.ps1, leia antes de carregar e confira se não desfaz os destinos em L:.

Antes de varrer o código, leia graphify-out/GRAPH_REPORT.md e use graphify explain "Instalação" pelo RTK. Se o mapa não existir, execute graphify update . sem LLM. Mantenha a pasta fora do Git pelo exclude local.

## 3. Selecione ferramentas existentes e confira versões

Defina $py314, $py313, $uv, $node e $npmCli com caminhos absolutos conferidos, além de GHIDRA_INSTALL_DIR e JAVA_HOME. $npmCli é o arquivo npm-cli.js da instalação npm existente, executado pelo $node escolhido. Não use marcadores ou caminhos presumidos.

Combinação validada: Python principal 3.14.8; venv Python 3.13.14; uv 0.12.10; Node 24.24.0 com npm 11.19.0; JDK 25; Ghidra 12.2 PUBLIC; REA 7.0.0; GhidraMCP 2.0.0. São referências medidas, não uma exigência de atualizar tudo globalmente. Confira a faixa Node do package.json: o Node 24.21.0 padrão desse PC não a satisfazia. Python 3.14 atende à suíte principal; use 3.13 separado para PyGhidra.

~~~powershell
foreach ($arquivo in @($py314, $py313, $uv, $node, $npmCli)) {
    if (-not $arquivo -or -not (Test-Path -LiteralPath $arquivo -PathType Leaf)) {
        throw 'Defina todos os caminhos das ferramentas antes de continuar.'
    }
}
if (-not (Test-Path -LiteralPath "$env:GHIDRA_INSTALL_DIR/Ghidra/application.properties")) {
    throw 'Confira a instalação existente do Ghidra.'
}
if (-not (Test-Path -LiteralPath "$env:JAVA_HOME/bin/java.exe")) {
    throw 'Confira JAVA_HOME.'
}
$env:Path = "$env:JAVA_HOME/bin;$env:Path"
$env:REA_NODE = $node
$env:REA_ROOT = "$lab/node_modules/rea-agents"
rtk proxy $py314 --version
rtk proxy $py313 --version
rtk proxy $uv --version
rtk proxy $node --version
rtk proxy $node $npmCli --version
rtk proxy "$env:JAVA_HOME/bin/java.exe" -version
~~~

Para componente ausente, siga os canais oficiais e verificações de integridade de INSTALACAO.md, substituindo os caminhos ilustrativos por L:. Não baixe um pacote diferente apenas por ter nome parecido. Preserve avisos e licenças.

## 4. Prepare o REA local sem substituir o permanente

Na raiz do clone:

~~~powershell
rtk proxy $node $npmCli ci --ignore-scripts --no-audit --no-fund
if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar o REA local.' }
rtk proxy $node $npmCli ls rea-agents --depth=0
if ($LASTEXITCODE -ne 0) { throw 'REA local não confirmado.' }
rtk proxy $node --check motor.mjs
if ($LASTEXITCODE -ne 0) { throw 'Falha de sintaxe no cliente.' }
rtk proxy $py314 -B -X utf8 estudo.py
if ($LASTEXITCODE -ne 0) { throw 'Falha no diagnóstico REA.' }
~~~

O manifesto fixa REA 7.0.0. Confira a versão da resposta do processo local e Ghidra available; só detectar um executável não valida decompilação. Não rode setup indiscriminadamente nem registre outro servidor por cima do REA funcional. As dependências npm transitivas podem variar sem lock; registre as versões reais.

## 5. Prepare o GhidraMCP fixado e compile um JAR novo

O GhidraMCP é companheiro opcional do analista, mas deve ser incluído quando a missão for validar esta integração. Reutilize o mesmo Ghidra/JDK. Antes do build, leia a revisão externa que será executada.

Em instalação nova, use:

~~~powershell
rtk proxy git clone --filter=blob:none https://github.com/LaurieWired/GhidraMCP.git tools/GhidraMCP
if ($LASTEXITCODE -ne 0) { throw 'Falha ao obter GhidraMCP.' }
rtk proxy git -C tools/GhidraMCP checkout --detach 1e980252087b2479a21b9ca6d82d5829538651a7
if ($LASTEXITCODE -ne 0) { throw 'Falha ao selecionar a revisão fixada.' }
rtk proxy git -C tools/GhidraMCP rev-parse HEAD
rtk proxy $uv sync --project tools/GhidraMCP --frozen --extra headless --python $py313
if ($LASTEXITCODE -ne 0) { throw 'Falha no ambiente Python separado.' }

Push-Location tools/GhidraMCP/extension
try {
    rtk proxy "$env:GHIDRA_INSTALL_DIR/support/gradle/gradlew.bat" --no-daemon buildExtension
    if ($LASTEXITCODE -ne 0) { throw 'Falha no build da extensão.' }
} finally { Pop-Location }

$py = "$lab/tools/GhidraMCP/.venv/Scripts/python.exe"
$env:GHIDRA_MCP_EXTENSION_JAR = "$lab/tools/GhidraMCP/extension/build/libs/GhidraMCP.jar"
if (-not (Test-Path -LiteralPath $env:GHIDRA_MCP_EXTENSION_JAR -PathType Leaf)) {
    throw 'Build sem JAR; não prossiga com a análise.'
}
Get-FileHash -LiteralPath $env:GHIDRA_MCP_EXTENSION_JAR -Algorithm SHA256
~~~

Se tools/GhidraMCP já existir, confira origem, status e revisão antes de reutilizar. Não sobrescreva modificações. Para prova de instalação limpa, escolha outro clone novo em vez de apagar dados. Não use JAR antigo como resultado de build que falhou. Registre também o ZIP gerado em extension/dist; hashes de um rebuild podem variar.

## 6. Rode as três suítes e o MCP real PE/ELF

Execute em sequência e registre a saída e o código imediatamente após cada processo:

~~~powershell
rtk proxy $py314 -B -X utf8 testes.py -v
if ($LASTEXITCODE -ne 0) { throw 'Falha na suíte principal.' }
rtk proxy $py -B -X utf8 -m unittest -v ghidra/test_ghidramcp.py
if ($LASTEXITCODE -ne 0) { throw 'Falha nos controles do adaptador.' }
rtk proxy $py -B -X utf8 -m pytest -c tools/GhidraMCP/pyproject.toml tools/GhidraMCP/tests -q -m "not ghidra" -p no:cacheprovider
if ($LASTEXITCODE -ne 0) { throw 'Falha nos unitários upstream.' }
rtk proxy $py -B -X utf8 ghidra/validar_mcp.py
if ($LASTEXITCODE -ne 0) { throw 'Falha na integração MCP real.' }
~~~

Referência da revisão validada: **30 + 5 + 19 = 54 aprovados; 23 desmarcados**. Registre a contagem atual; os 23 desmarcados não contam como aprovados. Os cinco testes do adaptador usam backend simulado. A prova real é o último comando, com cliente SDK MCP stdio, importação estática das fixtures públicas PE e ELF e código 0.

A aceitação do ensaio real exige: catálogo exatamente igual às 19 ferramentas permitidas, SHA-256 correto, add_numbers/mul_numbers presentes, decompilação e chamadas de compute, bytes de memória, rename_function recusada, nome preservado e arquivo de entrada com hash igual após fechar. Confira o JSON final e tmp/mcp-*.stderr.log, não só uma mensagem de inicialização. Para aprofundar a revisão, preserve respostas MCP reais localmente; não invente campos que o JSON final não contém.

Foram exercitados sete nomes MCP, não todo o catálogo. A leitura adicional das respostas na rodada de referência confirmou oito bytes sem gaps e callers de compute. O Ghidra não recuperou perfeitamente a assinatura/salto indireto de compute; a aprovação não significa equivalência integral à fonte.

## 7. Comprove o REA nativo em processo próprio

Use a fixture pública PE da revisão fixada, sem executá-la:

~~~powershell
$amostra = (Resolve-Path -LiteralPath ./tools/GhidraMCP/tests/fixtures/sample_x86_64.exe).Path
$antes = (Get-FileHash -LiteralPath $amostra -Algorithm SHA256).Hash
rtk proxy $py314 -B -X utf8 estudo.py $amostra --procedimento add_numbers
$codigo = $LASTEXITCODE
$depois = (Get-FileHash -LiteralPath $amostra -Algorithm SHA256).Hash
"exit=$codigo sha256_before=$antes sha256_after=$depois"
if ($codigo -ne 0 -or $antes -ne $depois) { throw 'REA nativo não aprovado.' }
~~~

Confira no diretório de resultados impresso: resumo.json, estudo.md, pseudocódigo não vazio do procedimento correto e soma explícita dos dois parâmetros. A fixture PE fixada tem SHA-256 cda678f987d773bdf64a56ec7e6e413ea2dd4f93357c75e1ecfe2f0960dbf87b. Confira-o antes de interpretar resultados.

Para repetir também o inventário MCP da rodada de referência, use um cliente MCP próprio ligado ao REA local: descubra list_tools, aguarde a conexão, consulte binary_session, chame open_binary com provider_id ghidra, list_procedures com detail complete, procedure_pseudo_code de add_numbers com detail complete e close_binary. Aguarde a análise ficar pronta. Capture argumentos, respostas e códigos em L:, sem substituir retornos. Feche apenas a sessão criada pelo ensaio, inclusive em falha.

O CLI original não insere list_procedures: na validação essa consulta adicional foi instrumentada e declarada separadamente. Não dependa dos invólucros privados de tmp/ nem afirme que o comando anterior reproduz cinco chamadas. O inventário REA mostrou 573 entradas e o GhidraMCP 532 funções no PE; são superfícies diferentes, não um teste de contagens iguais.

## 8. Valide separadamente o REA no Claude Code

Preserve o registro permanente funcional. Para testar em perfil novo mantendo as gravações do ensaio em L:, use o CLAUDE_CONFIG_DIR e HOME/USERPROFILE da sessão acima. O perfil em L: começa sem login: confira rtk proxy claude auth status e, se necessário, aguarde o usuário concluir rtk proxy claude auth login. Não copie credenciais nem publique dados de autenticação. Login pendente é bloqueio, não aprovação.

Siga CLAUDE-MCP.md para criar o JSON stdio com o $node escolhido, o caminho absoluto de node_modules/rea-agents/scripts/rea.mjs, argumento mcp, JDK e Ghidra existentes. Registre-o no escopo de usuário **desse perfil de ensaio** com claude mcp add-json --scope user rea. Reaproveite uma entrada correta se já existir; confira com claude mcp get rea. Configure o ambiente do servidor para os mesmos temporários/perfis em L:. Não publique o arquivo de configuração preenchido.

No perfil selecionado, faça backup local do settings.json e acrescente "ENABLE_TOOL_SEARCH": "false" ao objeto env, preservando todas as demais chaves. Com CLAUDE_CONFIG_DIR definido, edite o settings.json dessa pasta em L:, **não** o perfil padrão em C:. Valide o JSON. Esse ajuste resolveu o HTTP 400 observado na combinação registrada; não promete corrigir todo HTTP 400.

Crie em tmp/amostras o exemplo C de soma_rea de CLAUDE-MCP.md e compile com GCC x64 existente, -g -O0, para tmp/amostras/soma.exe. Se não houver compilador/amostra compatível, registre a pendência. Não execute o EXE. Faça a análise em uma nova sessão do Claude, sem retomar conversa, sem --mcp-config, --strict-mcp-config ou --settings. Mantenha o mesmo perfil de ensaio em L:; remova a variável ENABLE_TOOL_SEARCH do terminal para comprovar que o ajuste vem do settings.json.

~~~powershell
Remove-Item Env:ENABLE_TOOL_SEARCH -ErrorAction SilentlyContinue
$amostra = (Resolve-Path -LiteralPath ./tmp/amostras/soma.exe).Path
$antes = (Get-FileHash -LiteralPath $amostra -Algorithm SHA256).Hash
$prompt = "Antes de analisar $amostra, use WaitForMcpServers se o REA estiver pendente e aguarde rea ficar conectado. Se não conectar, informe a falha e encerre. Depois use apenas o REA MCP para análise estática: open_binary com provider_id ghidra, procedure_pseudo_code de soma_rea com detail complete, close_binary. Aguarde as três respostas e informe o retorno observado e o fechamento. Não execute a amostra."
rtk proxy claude -p $prompt --model haiku --tools WaitForMcpServers --allowedTools 'mcp__rea__open_binary,mcp__rea__procedure_pseudo_code,mcp__rea__close_binary' --max-turns 7 --output-format stream-json --verbose --no-session-persistence > ./tmp/claude-rea-permanente.jsonl
$codigo = $LASTEXITCODE
$depois = (Get-FileHash -LiteralPath $amostra -Algorithm SHA256).Hash
"exit=$codigo sha256_before=$antes sha256_after=$depois"
~~~

Exija **todos** os critérios: código 0; REA status connected/source user; espera pela conexão quando inicial pending, antes de open_binary; três chamadas MCP na ordem com respostas reais sem erro; retorno somando os parâmetros; fechamento concluído; resposta final do Claude sem erro; hashes iguais. Código 0 sem as três chamadas é inconclusivo. Se repetir, use outra sessão somente após conferir o processo anterior e explicar a causa.

O teste soma_rea no Claude e o teste add_numbers pelo CLI são provas distintas. A rodada de 17/12 não repetiu soma_rea no Claude: consulte o relatório anterior para essa evidência. Não declare validação nova do Claude com base no CLI. O perfil novo em L: deve passar por seu próprio teste; a evidência anterior do Claude não valida automaticamente esse perfil.

## 9. Preserve os demais testes do laboratório

Conforme INSTALACAO.md e MOTORES.md, mantenha disponíveis: JADX Headless MCP/JAR verificado e testes.py --integrar (APK/manifesto, IPA/plist, Safetensors e ZIP HTML/JS), triagem 7-Zip/PE/.NET, FFmpeg/FFprobe e filtros, cor/piloto.py, cor/setores.py e cor/contratos.py. Testes de busca visual/sincronismo usam mídia sintética ou autorizada, com contagem de cortes, acertos, erro temporal e recusas.

MLT (cor/probe.py e cor/depth.py), Playwright em página local e scripts CorRefs.java/CorFluxo.java são verificações separadas conforme disponibilidade/escopo. Registre compilação e execução separadamente. Não instale uma coleção inteira para validar só GhidraMCP/REA; marque o que não rodou e a razão. Não trate estas capacidades como cobertas pelos 54 testes.

## 10. Entregue evidências, limites e checkpoint

- Capture cada comando, horário, duração e código real imediatamente. Sem o parâmetro otimizado Python -O, que desativa asserções.
- Em comando que demorar, expirar ou passar ao segundo plano, consulte rtk proxy fullstop status (ou o caminho da instalação existente do fullstop.exe) e acompanhe o mesmo processo; não inicie duplicado. Uma falha em bloco interrompe sua sequência dependente; preserve o erro e continue apenas verificações independentes e seguras.
- Mantenha originais, pseudocódigo, amostras, perfis, logs JSONL, dependências, JAR/ZIP e resultados fora do Git, em L:. Não publique tokens, credenciais ou caminhos pessoais.
- O adaptador expõe MCP stdio de leitura; o backend HTTP upstream local não tem token. Não exponha portas nem crie túneis. Não conceda MCP/originais ao reconstrutor. A instalação não comprova isolamento real entre agentes. REA e GhidraMCP usam o mesmo Ghidra; concordância não prova comportamento executado.
- Entregue relatório PT-BR com caminho, branch, commit, versões, hashes, contagens aprovadas/desmarcadas/falhas, chamadas exercitadas, códigos e limitações. Separe detectado, respondeu e validado com amostra. Marque não testado quando aplicável e indique a próxima ação para cada bloqueio.
- Antes de publicar, confira git diff --check, diff, links e ausência de material bruto/segredos. Registre o que ficou concluído e o próximo passo para outro agente. Salve apenas documentação saneada no GitHub dentro da autorização recebida e confirme a URL remota.

## Atualização: Node incompatível

Consulte o [procedimento de Node portátil em L:](INSTALACAO.md#node-portátil-no-windows--validação-em-19122026) e a [validação ao vivo de 19/12/2026](VALIDACAO-NODE-REA.md). Use o executável explícito via `REA_NODE` e rode o npm como `$node $npmCli ci --ignore-scripts --no-audit --no-fund`, respeitando o lock da raiz. Não confunda seleção pelo PATH com o Node efetivamente usado por `npm.cmd`.
