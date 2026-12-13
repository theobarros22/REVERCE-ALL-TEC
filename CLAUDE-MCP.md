# REA como servidor MCP no Claude Code

## Preparação no Windows

1. Prepare o REA e o Ghidra conforme [Instalação e diagnóstico](INSTALACAO.md). Confira a versão ativa do Node. O teste usou REA 7.0.0, Ghidra 12.2, Node 24.22.1 e JDK 25. Use uma sessão autenticada do Claude Code.
2. Em um diretório local ignorado pelo Git, como `tmp/claude-mcp`, crie `mcp.json`. Substitua os caminhos pelos da sua máquina. Para o teste nativo, configure apenas o Node, o script do servidor, o JDK e o Ghidra.

~~~json
{
  "mcpServers": {
    "rea": {
      "type": "stdio",
      "command": "D:/Ferramentas/node/node.exe",
      "args": ["D:/Laboratorio/node_modules/rea-agents/scripts/rea.mjs", "mcp"],
      "env": {
        "JAVA_HOME": "D:/Ferramentas/jdk-25",
        "GHIDRA_INSTALL_DIR": "D:/Ferramentas/ghidra_12.2_PUBLIC"
      }
    }
  }
}
~~~

3. Abra uma sessão isolada. O parâmetro `--strict-mcp-config` restringe a sessão à configuração fornecida. Na interface interativa, confira o estado do servidor em `/mcp`. [Documentação do Claude Code sobre MCP](https://code.claude.com/docs/en/mcp).

~~~powershell
claude --strict-mcp-config --mcp-config ./tmp/claude-mcp/mcp.json
~~~

4. Use a amostra sintética do laboratório, se disponível. Para um teste funcional equivalente, compile um executável próprio e preserve o símbolo `soma_rea` com símbolos de depuração e otimização desativada. Um exemplo em C segue abaixo. Com GCC x64 já instalado, use `gcc -g -O0 soma.c -o soma.exe`. Calcule o SHA-256 antes e depois da análise. A recompilação pode produzir um hash diferente.

~~~c
int soma_rea(int a, int b) {
    return a + b;
}

int main(int argc, char **argv) {
    (void)argv;
    return soma_rea(argc, 2);
}
~~~

5. Peça ao Claude para chamar `open_binary` com o caminho absoluto do executável e `provider_id: ghidra`, depois `procedure_pseudo_code` com `procedure: soma_rea` e `detail: complete`. Encerre com `close_binary`. O artefato é analisado estaticamente. Faça os testes nativos pesados em sequência.
6. Para coletar evidência em automação, use `-p --output-format stream-json --verbose` e guarde o resultado localmente. Confirme o evento MCP conectado, a resposta real da ferramenta com pseudocódigo e o fechamento. O texto final do modelo por si só é insuficiente. O código de saída e os hashes complementam a evidência. [Referência da CLI](https://code.claude.com/docs/en/cli-reference).

## Resultado deste PC

Claude Code 2.1.346 registrou o servidor `rea` como conectado. A tentativa inicial com Sonnet recebeu HTTP 503 do gateway por falta de cota disponível antes de chamar ferramentas. Uma nova sessão com o Haiku (`--model haiku`, resolvido como `claude-haiku-5-5`) concluiu com código zero.

O registro estruturado contém as três chamadas MCP e suas respostas. `open_binary` identificou PE x86_64, `procedure_pseudo_code` retornou a soma de dois inteiros por meio do Ghidra 12.2 e `close_binary` encerrou a sessão. A amostra foi a mesma da validação em clone limpo. Seu SHA-256 antes e depois foi `3d7ef36283a065e2e14a1b258a9763686e605b9242c5f1ac3183acff5a1129af`. A configuração foi aplicada à sessão do ensaio.

~~~c
int soma_rea(int param_1, int param_2)
{
    return param_1 + param_2;
}
~~~
