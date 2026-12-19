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
