# Comparação por conteúdo

O comparador reutiliza os inventários locais de dois estudos. Não exige repetir o REA nem abrir os originais na comparação. A coleta inicial continua sendo estática; não inicia o aplicativo analisado.

## Cobertura

| Família reconhecida pelo laboratório | Conteúdo comparado |
|---|---|
| ZIP genérico, ZIP com HTML/JS, APK e IPA | SHA-256 dos bytes descomprimidos dos membros elegíveis, incluindo arquivos que não foram escolhidos para análise de código |
| Electron ASAR | SHA-256 de cada membro empacotado elegível, calculado por seu intervalo no ASAR |
| PKG XAR com Payload gzip/CPIO odc | SHA-256 do Payload comprimido e dos membros CPIO elegíveis |
| DMG | Hashes já coletados do PKG único, dos membros internos desse PKG e de até quatro notas HTML; demais itens mantêm cobertura parcial |
| Nativo PE/ELF, .NET, Safetensors e GGUF | SHA-256 do arquivo original completo; sem comparação de funções, CIL ou tensores individuais |

A extensão do arquivo não decide sozinha a família. Um ZIP com fontes JavaScript pode ser classificado como site. Essa heurística não prova que o conteúdo seja um site funcional.

## Executar

Na raiz do clone, em um disco de dados:

```powershell
py -3.14 -B -X utf8 estudo.py 'L:\Amostras\antes.zip'
py -3.14 -B -X utf8 estudo.py 'L:\Amostras\depois.zip'
py -3.14 -B -X utf8 comparar.py 'resultados\leitura-anterior' 'resultados\leitura-atual'
```

Substitua os dois últimos diretórios pelos caminhos impressos nos estudos. A coleta de novos estudos precisa das ferramentas pertinentes descritas em [INSTALACAO.md](INSTALACAO.md). Comparar dois estudos existentes dispensa esses processos externos.

| Campo de saída | Interpretação |
|---|---|
| `original_alterado` / `originais_iguais` | Compara o SHA-256 completo guardado nos resumos |
| `conteudo_comparado` | Membros com SHA-256 nos dois inventários |
| `conteudo_alterado` | Membros comuns cujos hashes diferem, mesmo que os tamanhos sejam iguais |
| `alterados` | União de diferenças de tamanho e de conteúdo verificadas |
| `adicionados` / `removidos` | Diferença entre nomes inventariados |
| `sem_hash_comum` | Membros presentes nos dois lados sem par de hashes; ausência de diferença não encerra a análise |
| `mesma_selecao` | Informa se as fontes selecionadas para análise são as mesmas |
| `inventario_comparavel` | Há membros nos dois inventários; não significa cobertura completa |

Recompactar um ZIP pode alterar o hash do original sem alterar os membros. Os dois resultados são compatíveis. Bytes idênticos não provam comportamento idêntico quando dependências, configurações ou serviços externos mudam.

## Limites e recusas

- A nova coleta de hashes admite até 40 MiB por membro e 128 MiB por contêiner. Consulta um prazo de 15 segundos entre leituras, em blocos de até 1 MiB.
- Esse prazo é cooperativo. Não interrompe uma leitura bloqueada e não limita a duração total da análise, do REA, dos metadados ou da descompressão para percorrer CPIO. Material hostil exige limites externos de CPU, memória, disco e tempo.
- Um mesmo orçamento é compartilhado pelos componentes CPIO de um PKG. O checksum do Payload e o hash do original são verificações separadas. Um metadado pequeno já lido integralmente pode conservar seu hash mesmo após esgotar esse orçamento.
- ZIP registra diretórios e membros criptografados como omitidos na coleta. Outros leitores podem rejeitar o pacote se precisarem de um membro criptografado. ASAR não segue links nem lê arquivos marcados `unpacked`.
- `conteudo_omitido` no inventário ou `hash_omitido` no membro CPIO distingue tamanho, bytes e tempo. Não são hashes parciais: um digest só é publicado quando o membro foi lido completamente.
- Um membro truncado, intervalo ASAR inválido, nome de inventário ambíguo ou hash contraditório falha explicitamente.
- Estudos antigos continuam utilizáveis com cobertura reduzida. Gere novos estudos se precisar localizar alterações de conteúdo antes não coletadas. Inventários divergentes com o mesmo hash de original são recusados.
- A organização `componente::membro` identifica a camada PKG. O código não extrai caminhos CPIO para o sistema de arquivos.
- TAR.GZ não passou a ser formato do comando `estudo.py`. A conferência dos dois arquivos REA foi uma leitura pontual com a biblioteca padrão.

## Testes e continuidade

```powershell
py -3.14 -B -X utf8 testes.py -v
py -3.14 -B -X utf8 testes.py --integrar
py -3.14 -B -X utf8 biblioteca\mutacoes.py
```

A primeira suíte usa amostras sintéticas e simula a ponte externa REA nos novos casos do comparador. O caso DMG também simula o inventário e a extração do 7-Zip; percorre um PKG real sintético. A segunda chamada é uma integração real separada e depende dos instrumentos instalados.

Resultados medidos, pendências e conferência dos arquivos REA: [VALIDACAO-CONTEUDO-E-EQUIPE.md](VALIDACAO-CONTEUDO-E-EQUIPE.md). O fluxo de reconstrução independente está em [equipe/README.md](equipe/README.md).
