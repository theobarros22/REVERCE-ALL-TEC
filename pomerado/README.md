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

O exemplo usa um artefato previamente gerado para a mesma rota e o mesmo seletor. Ajuste ambos para o caso real. O JSON de referência contém titulo e etapas, extraídos pelo leitor independente local. Revise o código gerado antes de reutilizá-lo. O replay dispensa o modelo. Para gerar outro artefato com dados fictícios, use um destino novo. O adaptador depende das interfaces internas da versão indicada. Configure POM_MODEL se necessário.

```bash
python3 -B "$repo/pomerado/verificar.py" "$d/ensaio-02" --mint
```

## Evidência e próxima ação

O protótipo do adaptador concluiu o mint em modo read com código 0. O verificador publicado repetiu o artefato no HTML do ZIP com título e oito etapas idênticos ao leitor independente (0), valores alterados (0) e sete etapas (1 esperado). A suíte local passou em 40 testes. O diagnóstico encontrou REA ausente no PATH dessa sessão.

A nova geração sintética com o adaptador revisado falhou com código 1 na chamada ao CLI. Confira a sessão e o modelo com uma solicitação simples antes de repetir. O diagnóstico disponível não distingue indisponibilidade de limite de uso. Se persistir, use o inventário de ZIP de estudo.py e valide a seção por leitura local independente. Registre a cobertura real antes de ampliar o fluxo.
