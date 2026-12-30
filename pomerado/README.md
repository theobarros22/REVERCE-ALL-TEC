# Pomerado opcional no WSL

O ensaio usou Node 24.21.0, Pomerado 0.4.0-canary.1598, Chromium e Codex CLI autenticado pelo ChatGPT. O executor local do Pomerado exige Linux ou macOS. A distribuição Pomerado está em L:. A integração é independente do REA.

## Retomada pelo agente

No WSL, use a instalação existente. Mantenha o HTML autorizado e os resultados fora do Git. O servidor local bloqueia scripts e recursos externos. Durante o mint, o Codex recebe instruções e dados da página pela sessão. Use somente material autorizado para esse processamento.

```bash
mkdir -p /opt/pom-test/tmp
cd /opt/pom-test
export TMPDIR=$PWD/tmp
export npm_config_cache=$PWD/cache
export PLAYWRIGHT_BROWSERS_PATH=$PWD/browsers
export PATH=$PWD/node/bin:$PATH
unset OPENAI_API_KEY
export LD_LIBRARY_PATH=$PWD/deps/usr/lib/x86_64-linux-gnu
export POM_LIB=$PWD/node_modules
export POM_CODEX=/mnt/c/Users/theob/AppData/Local/Programs/OpenAI/Codex/bin/codex.exe

repo=/mnt/l/PROJETOS/reverce-rae-local
d=/mnt/l/DADOS/pomerado-integrations
"$POM_CODEX" login status
python3 -B "$repo/pomerado/verificar.py" "$d/artefato-revisado" --route /demo --heading etapas --html "$d/pagina.html" --expected "$d/expected.json"
```

O exemplo usa um artefato previamente gerado para a mesma rota e o mesmo seletor (`--heading ID` para `h2#ID` ou `--section ID` para `section#ID`, incluindo rota `/`). Ajuste ambos para o caso real. O JSON de referência contém `titulo` e `etapas` (com qualquer quantidade `>= 1`), extraídos pelo leitor independente local. Revise o código gerado antes de reutilizá-lo. O replay dispensa o modelo. Para gerar outro artefato com dados fictícios, use um destino novo. O adaptador depende das interfaces internas da versão indicada. Configure `POM_MODEL` se necessário.

```bash
python3 -B "$repo/pomerado/verificar.py" "$d/ensaio-02" --mint
```

## Evidência e próxima ação

O protótipo do adaptador concluiu o mint em modo `read` com código 0. O verificador publicado passou no replay em dois esquemas locais distintos: página com `h2#como-funciona` (8 etapas) e segunda página local em rota `/` com `section#oferta` (11 etapas), ambos validados em referência (0), controle alterado (0) e página incompleta (1 esperado).

A causa do código 1 no mint anterior foi confirmada diretamente no CLI do Codex: sessão autenticada, porém com limite de uso da conta atingido na janela da execução. O `adapter.mjs` foi ajustado para extrair o evento de erro JSON do Codex e distinguir limite de uso de indisponibilidade do CLI, com cobertura unitária em `biblioteca/test_web_local.py`. Quando a cota do Codex renovar, repita `--mint` em um destino novo e revise o artefato gerado antes do replay.
