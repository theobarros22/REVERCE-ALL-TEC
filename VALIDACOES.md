# Índice de validações por revisão

Registro central das validações do laboratório. Cada entrada separa ambiente, revisão (SHA), escopo efetivamente executado e limites. Relatórios datados individuais são preservados como histórico.

| Data | Revisão / PR | Ambiente | Escopo validado | Registro |
|---|---|---|---|---|
| 2026-12-13 | Linha de base inicial | Windows x64, Python 3.14, REA 7.0.0, Ghidra 12.2, FFmpeg | 14 testes locais, 4 integrações sintéticas, leitura nativa Ghidra e pilotos de cor | [VALIDACAO-INSTALACAO.md](VALIDACAO-INSTALACAO.md) |
| 2026-12-13–17 | Validação Claude Code MCP | Windows x64, perfil isolado | Conexão e chamadas MCP do REA em clone limpo | [VALIDACAO-CLAUDE-MCP-CLONE-LIMPO.md](VALIDACAO-CLAUDE-MCP-CLONE-LIMPO.md) |
| 2026-12-17 | PR #1 | Windows x64, Python 3.14.7 | 30 testes locais (conteúdo + equipe) e 4 leituras sintéticas | [VALIDACAO-CONTEUDO-E-EQUIPE.md](VALIDACAO-CONTEUDO-E-EQUIPE.md) |
| 2026-12-17 | PR #4 / #5 | Windows x64, Python 3.14 + 3.13 (GhidraMCP) | 30 testes locais, 5 do adaptador GhidraMCP e leitura PE/ELF | [VALIDACAO-GHIDRA-MCP.md](VALIDACAO-GHIDRA-MCP.md) · [VALIDACAO-GHIDRAMCP-CLONE-LIMPO.md](VALIDACAO-GHIDRAMCP-CLONE-LIMPO.md) |
| 2026-12-18 | PR #7 (`P0-01`) | GitHub Actions `ubuntu-24.04` (`20261129.29.1`, Python 3.14.10) e `windows-2025` (`20261213.340.1`, Python 3.14.11) | 30/30 testes locais oficiais sem motores externos | [.github/workflows/testes.yml](.github/workflows/testes.yml) |
| 2026-12-18 | PR #8 (`P0-02`, `P0-03`) | GitHub Actions `ubuntu-24.04` e `windows-2025` (Python 3.14) | 34/34 testes locais (contrato CLI, estado final, ZIP `--somente-inventario` e cobertura) | [.github/workflows/testes.yml](.github/workflows/testes.yml) |
| 2026-12-19 | PR #9 (`P1-04`, `P1-05`) | GitHub Actions `ubuntu-24.04` e `windows-2025` (Python 3.14) | 35/35 testes únicos (`testes.py` = `unittest discover`), `ghidra/test_ghidramcp.py` isolado e contagens/recusas de mídia | [.github/workflows/testes.yml](.github/workflows/testes.yml) |
| 2026-12-19 | PR #10 (`P1-02`, `P1-03`) | GitHub Actions `ubuntu-24.04` e `windows-2025` (Python 3.14) | 37/37 testes (manifesto privado, exportação por lista fechada, limites de timeout/saída e encerramento de processos) | [.github/workflows/testes.yml](.github/workflows/testes.yml) |
| 2026-12-19 | PR #11 (`P1-01`, `P1-06`) | Windows x64 + GitHub Actions `ubuntu-24.04` / `windows-2025` | 38/38 testes, `npm ci --ignore-scripts` idêntico em 2 cópias limpas (33 pacotes), pacote leve 169,8 KB (`< 1 MiB`, 0 links quebrados) | [distribuicao.py](distribuicao.py) · [package-lock.json](package-lock.json) |
| 2026-12-19 | PR #2 (`P1-07`) | Windows x64 + WSL2 Ubuntu (`bubblewrap 0.11.1`, `Python 3.14.4`) | 13/13 testes reais de isolamento + recusa explícita no Windows + resolução de conflito com `main` | [PR #2](https://github.com/theobarros22/REVERCE-ALL-TEC/pull/2) |
| 2026-12-19 | PR #12 (`P2-01`, `P2-03`) | Windows x64 (`FFmpeg 9.0`) + GitHub Actions `ubuntu-24.04` / `windows-2025` | 39/39 testes (modularização + orçamento CPIO compartilhado) e piloto sintético reservado em 2 sessões de mídia + cor FFmpeg (MLT separado/pendente) | Seção abaixo |
| 2026-12-19 | `P2-04` (`rea-agents@7.2.0`) | WSL2 Ubuntu (`Node v24.23.0`, `npm 11.21.3`, `Python 3.14.4`) + GitHub Actions `ubuntu-24.04` / `windows-2025` | Comparação controlada `7.0.0` vs `7.2.0`: `0` vulnerabilidades (`npm audit`), `npm ci` idêntico, sem regressão nos provedores exercitados | Seção abaixo |

## Comparação controlada do REA (`P2-04`, 2026-12-19)

Ensaio em duas cópias isoladas no WSL2 Ubuntu (`Node v24.23.0`, `npm 11.21.3`, `Python 3.14.4`) com o mesmo conjunto sintético, sem scripts automáticos de instalação (`--ignore-scripts`):

| Dimensão | `rea-agents@7.0.0` (referência) | `rea-agents@7.2.0` (candidata promovida) |
|---|---|---|
| `@modelcontextprotocol/client` / `@babel/parser` | `2.4.0` / `8.1.3` | `2.4.0` / `8.1.5` |
| Catálogo MCP / versão de skill | `274` ferramentas / skill `63` | `288` ferramentas / skill `64` |
| `npm audit` (vulnerabilidades) | `4` (`2` críticas, `2` moderadas — `cross-spawn 7.0.6`, `minimatch 10.2.5`) | **`0`** (`cross-spawn 8.0.0` + `7.1.2`, `minimatch 11.0.10`) |
| Diagnóstico (`binary_session`) | OK (`2,21 s`) | OK (`exportar_ok=true`) |
| Safetensors (`inspect_model_artifact`) | OK (`2,34 s`, 1 tensor / 2 params) | OK (`2,74 s`, saída idêntica, `comparar_ok=true`, `exportar_ok=true`) |
| Site ZIP (`analyze_javascript_application` + Babel) | OK (`4,71 s`, 11 nós AST, 0 falhas) | OK (`3,29 s`, saída idêntica, `comparar_ok=true`, `exportar_ok=true`) |
| ZIP comum via REA (`inspect_artifact`) | OK (`2,24 s`) | OK (`3,60 s`, saída idêntica, `comparar_ok=true`, `exportar_ok=true`) |
| Electron ASAR (`analyze_javascript_application`) | OK (`5,44 s`, 8 nós AST, 0 falhas) | OK (`4,32 s`, saída idêntica, `comparar_ok=true`, `exportar_ok=true`) |
| IPA (`ios`, **leitor local — sem chamar REA**) | OK (`0,07 s`, `modo=local`) | OK (`0,07 s`, `modo=local`) |

- **Limites explícitos da promoção:** `inspect_android_package` (JADX JAR), `nativo` (Ghidra) e `inspect_managed_artifact` (.NET — reportado `available=true` no diagnóstico, mas sem amostra PE+CLR nesta rodada) não foram exercitados em `7.2.0` no WSL2; validar separadamente na estação que possuir JDK/JADX/Ghidra antes de depender dessas famílias em `7.2.0`. Recuo documentado: reverter `package.json` e `package-lock.json` para `7.0.0` caso surja regressão em algum provedor pendente.

## Piloto reservado de mídia e cor (`P2-03`, 2026-12-19)

Ensaio sintético controlado com **duas sessões independentes** (sementes distintas, 5 cortes EDL NDF a 24000/1001 por sessão: 4 reconhecidos e 1 câmera ausente descartada) e ensaios de cor em **FFmpeg 9.0** (sem MLT; manter revisão humana antes de automação em gravações reais):

| Sessão sintética | Deslocamento real / estimado | Visual (`visual.py`, origem top-1 / top-3) | Híbrida (`midia.py`, origem / cobertura / recusas) | Erro alt. visual (med / p95 / máx) | Erro alt. híbrida (med / p95 / máx) |
|---|---:|---|---|---:|---:|
| `sessao-sintetica-1` | `+0,400 s` / `+0,400 s` | `4/4` / `4/4` | `4/4` / `4/4` / `0` | `26,4455 s` / `52,594 s` / `52,594 s` | `0,1025 s` / `0,1190 s` / `0,1190 s` |
| `sessao-sintetica-2` | `-0,620 s` / `-0,620 s` | `4/4` / `4/4` | `4/4` / `4/4` / `0` | `20,0410 s` / `32,354 s` / `32,354 s` | `0,1025 s` / `0,1190 s` / `0,1190 s` |

- **Cor — FFmpeg 9.0 (separado de MLT):** `cor/piloto.py` (4.096 pontos RGB linear 0–1, limite `0,002`): LUT 17 máx `0,001635` (p95 `0,001329`), LUT 33 máx `0,000732` (p95 `0,000488`), LUT 65 máx `0,000331` (p95 `0,000074`), controle negativo `vermelho_seletivo` recusado (`aceito=false`, máx `0,1937`). `cor/setores.py`: setor `R` aceito (`forca≈0,35`), controle `dois_setores` recusado (`aceito=false`). `cor/contratos.py`: 12 níveis Y com erro máximo `1` (origem), `1` (substituir) e `0` (desligar).
- **MLT (`cor/probe.py`, `cor/depth.py`):** não executado nesta rodada; permanece separado dos resultados FFmpeg.

## Rotas portáteis de início (Linux e Windows)

- **Linux (`bash`):**
  ```sh
  python3.14 -B -X utf8 testes.py -v
  python3.14 -B -X utf8 -m unittest discover -v
  python3.14 -B -X utf8 biblioteca/mutacoes.py
  ```
- **Windows (`PowerShell`):**
  ```powershell
  py -3.14 -B -X utf8 testes.py -v
  py -3.14 -B -X utf8 -m unittest discover -v
  py -3.14 -B -X utf8 biblioteca\mutacoes.py
  ```

> **Nota sobre perfis de estação:** caminhos específicos de volume (como `L:` em [PROMPT-INSTALACAO-E-TESTES.md](PROMPT-INSTALACAO-E-TESTES.md) e [GHIDRA-MCP.md](GHIDRA-MCP.md)) descrevem um perfil local de estação Windows; adapte-os ao seu disco de dados. Testes opcionais do adaptador GhidraMCP ficam isolados em `ghidra/test_ghidramcp.py` e exigem o ambiente Python do GhidraMCP.

## Links do pacote leve após integração do isolamento (2026-12-19)

A CI da revisão `e59079c` falhou em Linux e Windows porque o filtro de
`distribuicao.py` removia qualquer diretório chamado `resultados`, inclusive
`equipe/resultados/isolamento-2026-12-17.json`, citado por dois documentos.
A correção `055109216203e47affb8717ad4edf1ebeea4d626`, já integrada por outro
agente, preserva os relatórios públicos nos diretórios permitidos; a pasta
privada `resultados/` da raiz permanece fora da lista de distribuição.

Validação independente em worktree no disco L:, Windows x64, Python 3.14.8:

- Suíte original da revisão corrigida: **39 testes aprovados**.
- Com a regressão adicional: **40 testes aprovados**, código 0.
- O novo teste usa arquivos sintéticos para exigir a inclusão do relatório
  público e a exclusão de resultados privados. Simulando em memória o filtro
  anterior, ele produz exatamente **uma falha esperada**, sem erros de execução.
- Pacote leve extraído em diretório temporário novo em L:: checksums válidos,
  tamanho inferior a 1 MiB, **zero links locais quebrados** e suíte executada
  com sucesso dentro da cópia extraída.
- CI da correção original: [Linux e Windows aprovados](https://github.com/theobarros22/REVERCE-ALL-TEC/actions/runs/50447114257).

Reprodução (execute na raiz do checkout em seu disco de dados):

```powershell
$env:TEMP = 'L:\temp'
$env:TMP = $env:TEMP
python -B -X utf8 testes.py -v
python -B -X utf8 -m unittest discover -v
python -B -X utf8 distribuicao.py --saida tmp/reverce-links.zip --verificar --executar-suite
```

Os resultados desta seção cobrem distribuição e testes locais, sem iniciar
REA, GhidraMCP, aplicações analisadas ou controles reais do computador.
A validação ao vivo do REA continua separada; este ensaio não a substitui.
