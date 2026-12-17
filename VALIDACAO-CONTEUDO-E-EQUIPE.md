# Validação de conteúdo e checkpoint da equipe

Data: 17/12/2026. Repositório: REVERCE-ALL-TEC. Base anterior: `1e0f27544d017f9d9b3f542ce8377e6514e93f1c`. Trabalho preparado na branch `feat/comparacao-conteudo-e-equipe`.

> Atualização posterior de 17/12/2026: PR #1 integrado em `b3adeee`. A fronteira do executor offline foi implementada e validada em outra entrega; veja [o novo checkpoint](equipe/VALIDACAO-ISOLAMENTO.md). Os trechos abaixo descrevem o estado histórico desta validação, inclusive suas pendências naquele momento. A integração de um agente LLM completo continua pendente.

## Resultado

A comparação de conteúdo foi ampliada sem executar os aplicativos analisados. A suíte local final concluiu **30 testes, zero falhas, em 2,960 s**. A integração real com REA concluiu os quatro estudos sintéticos com **código 0**. O exemplo CSV aprovou sua referência e detectou **3/3 mutantes semânticos**.

Ambiente: Windows x64 10.0.26300; Python 3.14.7. Na integração: REA 7.0.0 e Node 24.22.1; JADX Headless MCP 0.8.0 com SHA-256 conferido pelo cliente. A instalação existente de infraestrutura do agente foi reutilizada; não houve instalação ou downgrade para REA 6.6.0. Checkouts, resultados e temporários novos permaneceram em L:. O JAR existente em outro disco foi somente reutilizado.

## O que mudou

- Coletor compartilhado `conteudo.py`: hashes em blocos e orçamento por membro, bytes acumulados e prazo cooperativo.
- `estudo.py`: membros elegíveis de ZIP/APK/IPA/web e ASAR, além da seleção de fontes já existente.
- `pacote.py`: hashes de membros CPIO odc, mantendo checksums e metadados já existentes.
- `comparar.py`: hashes dos membros e das camadas PKG/DMG; arquivo original completo explicitamente separado; recusa de inventários contraditórios.
- `motor.mjs`: permite usar `REA_JADX_MCP_JAR` externo, submetido ao mesmo digest fixado do JAR padrão.
- `biblioteca/mutacoes.py`: exercício reprodutível de três defeitos.
- `equipe/`: procedimento, contrato, aceite, prompt e cinco modelos de agentes. Não há orquestrador ou isolamento provisionado.

Cobertura e limites completos: [COMPARACAO-CONTEUDO.md](COMPARACAO-CONTEUDO.md).

## Evidência dos testes

Antes da implementação, os novos casos de mesmo tamanho produziram **6 falhas em 0,664 s**: cinco subcasos ZIP/APK/IPA/web/ASAR e o caso de membros PKG não detectavam o conteúdo alterado.

A execução final carregou a mesma suíte de `testes.py` com `unittest.defaultTestLoader.loadTestsFromName("testes")` e `unittest.TextTestRunner(verbosity=2)`, com a saída dos coletores capturada. Trecho literal do resultado:

```text
----------------------------------------------------------------------
Ran 30 tests in 2.960s

OK
```

Comando usual para repetir a suíte:

```powershell
py -3.14 -B -X utf8 testes.py -v
```

Os dez testes adicionais sobre a base de vinte cobrem mudanças de mesmo tamanho em cinco famílias, recompactação sem alteração dos membros, payload e membros PKG, camada DMG, comparação integral de nativo/.NET/modelo, orçamento/truncamento, cobertura parcial, ASAR externo/link inválido, hashes contraditórios e o conjunto dos três mutantes. Alguns métodos têm subcasos: a contagem de famílias não equivale à de métodos.

A ponte REA é simulada nos novos testes unitários do comparador; no teste DMG também são simulados inventário e extração do 7-Zip. O PKG sintético é analisado pelo leitor real. Isso não valida DMGs reais nem instalação em Android ou iOS.

### Integração real

Foi executado `testes.py --integrar` em subprocesso Python 3.14, com `REA_ROOT`, `REA_NODE`, `JAVA_HOME`, `GHIDRA_INSTALL_DIR` e `REA_JADX_MCP_JAR` apontando para ferramentas existentes apenas no ambiente daquele ensaio. Nenhum perfil permanente foi alterado.

| Amostra sintética | Evidência resultante |
|---|---|
| APK | `package_name=br.estudo.exemplo`, 1 membro |
| IPA | `CFBundleIdentifier=br.estudo.exemplo`, versão 1.0, 1 membro |
| Safetensors | 1 tensor listado, 2 parâmetros declarados |
| ZIP web | 1 HTML lido e 1 JS analisado; sintaxe válida; nenhuma falha de parse |

Código final: **0**. O teste também carrega e verifica os estudos gerados pelo comparador. O APK não contém classes de aplicação; o IPA testa plist. A leitura de modelo é de estrutura, sem inferência. O JavaScript é analisado estaticamente.

Diagnósticos anteriores à conclusão, preservados como limitações de instalação:

1. A cópia de publicação estava sem `node_modules`: `ERR_MODULE_NOT_FOUND`.
2. Apontando para REA existente com Node do PATH 24.21.0, o servidor encerrou a conexão. Ao usar o Node 24.22.1 da configuração REA funcional, o handshake avançou. Não foi realizado isolamento adicional da causa do encerramento; o manifesto exige Node compatível.
3. O leitor Android informou `REA_JADX_MCP_JAR is not set`. Foi acrescentado suporte ao caminho externo na ponte local, reutilizando o JAR existente e verificando seu hash.
4. Com os instrumentos explicitamente selecionados, as quatro integrações concluíram com código 0.

Esses erros não foram contabilizados como testes aprovados. A nova execução bem-sucedida não comprova todas as capacidades do REA ou do Ghidra.

### Controles de mutação

Comando para repetir:

```powershell
py -3.14 -B -X utf8 biblioteca\mutacoes.py
```

O exemplo foi executado através de sua função `verificar()` na suíte e separadamente. Resultado obtido:

```json
{
  "sem_cabecalho": [0, 1, 2],
  "delimitador_errado": [0, 1, 2],
  "sem_escape": [2]
}
```

Os números identificam casos reprovados por diferença semântica de saída, a partir de zero. A referência correta passou nos três casos. Exceção inesperada propaga e não conta como mutante detectado. Este teste mede apenas esses defeitos do exercício CSV.

## Conferência dos dois arquivos REA 6.6.0 fornecidos

Leitura estática com `zipfile`, `tarfile` e o orçamento do novo coletor. Sem extração, instalação ou execução de scripts. Foi removido apenas o prefixo comum `rea-rea-agents-6.6.0/` ao comparar nomes.

| Arquivo | Tamanho | SHA-256 do arquivo |
|---|---:|---|
| `rea-rea-agents-6.6.0.zip` | 16.277.983 bytes | `17ee3de75a1ab7963ac5948495324cb4b10ad7fca7c15b859b9d5d5ab597e77d` |
| `rea-rea-agents-6.6.0.tar.gz` | 13.546.577 bytes | `740c4ed8f18c27e26173612039e1c9a4adcdb46ccddbfb2a1706bde59b14e12a` |

Cada pacote contém **4.332 arquivos regulares**, somando **56.377.677 bytes**. Foram calculados hashes completos dos 4.332 arquivos em cada lado, sem omissões. Nenhum arquivo regular exclusivo e nenhum conteúdo divergente. Ambos também apresentaram 373 entradas não regulares; a equivalência de modos, proprietários e demais atributos não foi avaliada.

O `package.json` interno declara `rea-agents`, versão `6.6.0`, Node `^22.19.0 || ^24.11.0 || >=26.0.0`, comandos `rea` e `rea-agents` em `scripts/rea.mjs`. O README interno usa `npx rea-agents setup` e `npx rea-agents@latest setup`.

A igualdade entre esses arquivos fornecidos não autentica a origem oficial nem substitui assinatura ou hash publicado por uma fonte independente. O conteúdo completo não foi auditado. TAR.GZ continua fora dos formatos aceitos automaticamente pelo motor; foi usado somente nesta conferência pontual.

## Próximo agente

1. Leia [o prompt pronto](equipe/PROMPT-EXECUTOR.md), [a cobertura](COMPARACAO-CONTEUDO.md) e [o fluxo de equipe](equipe/README.md).
2. Preserve a comparação e os testes entregues. Não reinstale REA nem implemente novamente o coletor.
3. Defina app/recurso autorizado ou use o exercício CSV. Produza e revise a SPEC; aguarde aprovação antes da reconstrução.
4. Provisione e teste a separação efetiva de arquivos, contexto, credenciais e rede. Os modelos sozinhos não fazem isso.
5. Somente então execute um piloto de reconstrução independente com casos reservados e três defeitos semânticos. Não declarar equivalência geral a partir de três mutantes.

Pendências deliberadas: comparação semântica de funções/tensores; DMG com coleta completa; interrupção externa de leituras bloqueadas; suporte automático TAR; contêiner e fronteira entre agentes; execução dos modelos em Claude Code; confirmação independente da proveniência dos arquivos recebidos.
