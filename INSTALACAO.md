# Instalação e diagnóstico

Ambiente verificado em Windows x64 e PowerShell. Execute na raiz de uma cópia local do REVERCE-ALL-TEC, em um disco de dados com espaço para a instalação, a amostra e os resultados. Prefira caminhos curtos. Os exemplos alteram apenas a sessão atual. Não é necessário copiar o perfil, as credenciais ou a configuração de outro agente.

## 1. Instale conforme a tarefa

| Componente | Finalidade | Como preparar |
|---|---|---|
| Git | Obter e atualizar a cópia | Use o instalador oficial ou o gerenciador do sistema |
| Python 3.14 x64 | Triagem, testes, comparação e cálculos | Instale o interpretador com o lançador ou adicione ao PATH. As rotinas Python usam a biblioteca padrão |
| Node.js 24.22.1 e npm | Cliente MCP e REA | Instale uma versão compatível com a faixa do `package.json`. Confira o executável ativo |
| JDK 25 x64 | Ghidra e adaptador Android | Instale o kit completo com `java` e `javac` |
| Ghidra 12.2 | Leitura de procedimentos nativos | Extraia a distribuição oficial verificada conforme a seção 3 |
| 7-Zip | Leitura de DMG e listagem de pacotes | Instale a edição com `7z.exe` e indique o caminho se necessário |
| FFmpeg com FFprobe | Vídeo, áudio, LUT e ensaios de cor | Instale uma distribuição com os filtros indicados na seção 5. A versão testada foi 9.0 |
| JADX Headless MCP 0.8.0 | Leitura estática de APK | Copie o JAR verificado conforme a seção 4 |
| MLT com Melt | Ensaios opcionais de composição | Instale uma distribuição confiável com os executáveis, módulos e perfis descritos na seção 5 |

Use os canais oficiais de distribuição. Confira versão, arquitetura e integridade antes de executar dependências. Se uma ferramenta já estiver instalada, teste-a primeiro. As versões indicadas descrevem uma combinação verificada. O catálogo, os argumentos e os formatos podem mudar em outras versões.

```powershell
git --version
python --version
python -B -X utf8 testes.py -v
node --version
npm --version
```

Se o comando `python` não apontar para a versão desejada, use `py -3.14` no lugar dele. A suíte atual deve concluir 30 testes com `OK`; veja [o relatório atual](VALIDACAO-CONTEUDO-E-EQUIPE.md). Não use o modo otimizado que desliga verificações.

## 2. Instale o REA no diretório do laboratório

```powershell
npm ci --ignore-scripts --no-audit --no-fund
npm ls rea-agents --depth=0
node --check motor.mjs
python -B -X utf8 estudo.py --diagnostico-local --json
python -B -X utf8 estudo.py
```

O manifesto fixa `rea-agents@7.2.0` (atualizado de `7.0.0` após a comparação controlada **P2-04** em [VALIDACOES.md](VALIDACOES.md), zerando vulnerabilidades transitivas de `cross-spawn` e `minimatch`) e o arquivo `package-lock.json` na raiz registra a árvore resolvida e as integridades SHA-512 para reprodução limpa com `npm ci --ignore-scripts --no-audit --no-fund`. O campo `private` impede publicação acidental no registro npm. O motor inicia um servidor MCP próprio por stdio usando o Node ativo e `node_modules/rea-agents/scripts/rea.mjs mcp`, com resolução explícita do cliente MCP (`@modelcontextprotocol/client`) e erro legível se o perfil não estiver instalado. Essa combinação foi validada sem scripts automáticos de instalação.

Para usar uma instalação compatível já existente, defina `REA_ROOT` com o caminho absoluto da pasta que contém o `package.json` do pacote REA. Para escolher outro executável Node, use `REA_NODE` e confira se atende ao campo `engines` do manifesto. Um Node incompatível pode encerrar o servidor antes do handshake. Remova essas substituições quando desejar voltar ao padrão.

**Integração direta com um agente MCP** é opcional. Use o comando abaixo se quiser registrar a ferramenta também no agente. Revise as alterações propostas, selecione o cliente correto e reinicie a sessão. Se o agente já possui um servidor ativo, verifique a versão antes de fazer o registro novamente.

```powershell
node .\node_modules\rea-agents\scripts\rea.mjs setup
```

Para registro manual em um cliente com suporte a stdio, use como comando o caminho absoluto de `node.exe`. Passe dois argumentos separados, o caminho absoluto de `scripts/rea.mjs` dentro do pacote e `mcp`. Configure as variáveis de ambiente necessárias no processo do servidor. Não coloque segredos em arquivos versionados. O cliente do laboratório e o servidor do agente podem ser processos distintos. Teste a mesma amostra em ambos. Consulte [o procedimento validado no Claude Code](CLAUDE-MCP.md).

## 3. Ative o Ghidra

Obtenha o arquivo de distribuição `ghidra_12.2_PUBLIC_20261016.zip` na área oficial de versões do Ghidra. Escolha a distribuição compilada. Ajuste os três caminhos do exemplo. Para outra versão, confira os requisitos de Java e use o hash oficial daquela versão em um procedimento separado.

```powershell
$env:JAVA_HOME = 'D:\Ferramentas\jdk-25'
$zip = 'D:\Pacotes\ghidra_12.2_PUBLIC_20261016.zip'
$destino = 'D:\Ferramentas'
$esperado = '2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67'
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $esperado) {
    throw 'Arquivo incompatível com o SHA-256 esperado'
}
$env:GHIDRA_INSTALL_DIR = Join-Path $destino 'ghidra_12.2_PUBLIC'
if (-not (Test-Path -LiteralPath $env:GHIDRA_INSTALL_DIR)) {
    Expand-Archive -LiteralPath $zip -DestinationPath $destino
}
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
java -version
javac -version
Get-Content "$env:GHIDRA_INSTALL_DIR\Ghidra\application.properties" |
    Select-String 'application.version=|application.java.min='
python -B -X utf8 estudo.py
```

Procure `ghidra` com estado `available`. Para comprovar a leitura, escolha um binário nativo próprio ou uma amostra confiável autorizada. O exemplo usa o nome genérico `entry`. Se o símbolo não existir, selecione um procedimento conhecido do seu arquivo.

```powershell
python -B -X utf8 estudo.py 'D:\Amostras\exemplo.exe' --procedimento entry
```

Confira `resumo.json`, o tamanho positivo do pseudocódigo e a integridade da entrada. A leitura pode levar alguns minutos. A ausência de um resultado imediato não justifica iniciar uma segunda análise concorrente. Para os scripts Java opcionais, adicione a pasta `ghidra` deste laboratório no gerenciador de scripts do Ghidra. Consulte [o contrato de saída](MOTORES.md).

## 4. Habilite Android e valide as quatro integrações

Obtenha `jadx-headless-mcp-0.8.0-all.jar` na distribuição oficial de JADX Headless MCP 0.8.0. O caminho abaixo é ilustrativo. O cliente confere novamente o SHA-256 a cada inicialização quando encontra o JAR. Para reutilizar uma cópia existente, defina `REA_JADX_MCP_JAR` com seu caminho absoluto; esse caminho tem prioridade e passa pela mesma conferência de SHA-256. O padrão continua sendo `tools/jadx-headless-mcp-0.8.0-all.jar`.

```powershell
$jar = 'D:\Pacotes\jadx-headless-mcp-0.8.0-all.jar'
$esperado = '4b9a01c23845c123c217840182d2b5f2c26a7ca20dec3d08810b310fc80a2372'
if ((Get-FileHash -LiteralPath $jar -Algorithm SHA256).Hash -ne $esperado) {
    throw 'JAR incompatível com o SHA-256 esperado'
}
New-Item -ItemType Directory -Force -Path .\tools | Out-Null
Copy-Item -LiteralPath $jar -Destination .\tools
python -B -X utf8 estudo.py
python -B -X utf8 testes.py --integrar
```

Espere leituras de APK, IPA, Safetensors e ZIP com uma página e um módulo JS, com código de saída zero. O APK sintético testa o manifesto. O IPA testa o plist. Não há dispositivo ou emulador nessa verificação. Para o servidor externo, se necessário, defina `REA_JADX_MCP_JAR` apontando para a mesma cópia confirmada.

## 5. Complete os leitores e ensaios de mídia

```powershell
$env:SETE_ZIP = 'D:\Ferramentas\7-Zip\7z.exe'
& $env:SETE_ZIP i
$env:Path = "D:\Ferramentas\ffmpeg\bin;$env:Path"
ffmpeg -version
ffprobe -version
ffmpeg -hide_banner -filters | Select-String 'lut3d|highpass|scale|fps'
python -B -X utf8 cor/piloto.py
python -B -X utf8 cor/setores.py
python -B -X utf8 cor/contratos.py
```

Para MLT, confirme `bin/melt.exe`, `bin/ffmpeg.exe`, `bin/ffprobe.exe`, `lib/mlt` e `share/mlt/profiles` em uma mesma instalação confiável. As sondas executam esses programas. Nunca passe a pasta de um pacote desconhecido como instalação.

```powershell
python -B -X utf8 cor/probe.py 'D:\Ferramentas\MLT'
python -B -X utf8 cor/depth.py 'D:\Ferramentas\MLT'
```

## 6. Conecte a habilidade

Copie a pasta `skills/engenharia-reversa-aplicada` para a área de habilidades do agente ou forneça seu `SKILL.md` como instrução. Se o agente tiver acesso à cópia local, indique a raiz e use o [prompt de ativação](AGENTS.md). O Markdown leva o método. A execução local exige os motores, as permissões e as dependências correspondentes.

## GhidraMCP opcional

Para um segundo ponto de entrada no Ghidra, siga [o guia de integração](GHIDRA-MCP.md). Use ambiente Python 3.13 separado, fonte fixada e cache/build no disco de dados. O Ghidra 12.2/JDK 25 existente foi reaproveitado. Não instale outra versão nem altere o REA permanente para habilitar esse companheiro. [Ensaio real e pendências](VALIDACAO-GHIDRA-MCP.md).

## Diagnóstico rápido

| Sintoma | Verificação |
|---|---|
| Não encontra módulos | Rode `npm ls rea-agents --depth=0` na raiz e confira se `REA_ROOT` aponta para a instalação correta |
| Versão diferente entre terminal e agente | Compare executável, argumentos, ambiente e versão informada em cada sessão |
| Ghidra indisponível | Confira se a raiz contém `Ghidra/application.properties`, o JDK 25 e o acesso de escrita aos temporários |
| Android indisponível | Confira o nome, o hash, o JDK e a pasta local do JAR |
| Primeiro estudo deixou uma pasta incompleta | Consulte o erro e arquivos `erro-*.json`. Não use essa pasta como prova de sucesso |
| Faltou memória ou tempo | Reduza trechos, limite módulos com `--foco` e `--maximo` e confirme se o processo anterior terminou |

A validação é independente por família. Declare “não testado” para cada formato que ainda não recebeu uma amostra compatível.

## Node portátil no Windows — validação em 19/12/2026

Quando o Node global não satisfizer `engines.node`, preserve-o e selecione um executável portátil compatível. O ensaio atual e seus limites estão em [VALIDACOES.md](VALIDACOES.md).

Node usado: **24.24.0 Windows x64**, obtido em https://nodejs.org/dist/v24.24.0/win-x64/node.exe e conferido contra https://nodejs.org/dist/v24.24.0/SHASUMS256.txt. SHA-256: `48d1892809ac34d21aed7b21b3fbf6d6a4273b34a6637215e02f2d8fcefcb38e`.

Na raiz da cópia em L:, em uma sessão descartável, confira os caminhos antes de executar:

```powershell
$node = 'L:\ferramentas\node-rea\node.exe'
$npmCli = 'C:\Program Files\nodejs\node_modules\npm\bin\npm-cli.js'
$env:REA_NODE = $node
$env:REA_ROOT = "$PWD\node_modules\rea-agents"
$env:TEMP = 'L:\temp'
$env:TMP = $env:TEMP
$env:TMPDIR = $env:TEMP
$env:npm_config_cache = 'L:\ferramentas\cache\npm-rea'
rtk proxy $node --version
rtk proxy $node $npmCli ci --ignore-scripts --no-audit --no-fund
if ($LASTEXITCODE -ne 0) { throw 'Instalação incompleta' }
rtk proxy $node $npmCli ls rea-agents --depth=0
if ($LASTEXITCODE -ne 0) { throw 'REA não confirmado' }
rtk proxy python -B -X utf8 testes.py --integrar
if ($LASTEXITCODE -ne 0) { throw 'Integração falhou' }
```

Aplique também os destinos de perfil em L: do [prompt de instalação](PROMPT-INSTALACAO-E-TESTES.md), antes de iniciar o servidor. O caminho npm acima reutiliza a ferramenta existente em C:; os novos pacotes e o cache ficam em L:. `npm.cmd` pode escolher o `node.exe` ao lado dele, mesmo com outro Node no PATH. Executar `$node $npmCli` evita essa ambiguidade. O motor já oferece `REA_NODE` e inicia o servidor com `process.execPath`; não é necessário alterar o código ou o PATH global.
