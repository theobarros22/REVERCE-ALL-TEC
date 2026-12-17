# Biblioteca comentada

[Início](README.md) · [Roteiro de aprendizagem](TRILHA.md)

Os links remetem às fontes. Não redistribuímos livros, cursos, amostras ou ferramentas. Confira a versão e a licença de cada projeto antes de adotar componentes.

## Doze projetos

| Fonte | Para que consultar |
|---|---|
| [REA](https://github.com/morluto/rea) | Orquestração, agentes, MCP e documentação |
| [Awesome Reverse Engineering](https://github.com/morluto/awesome-reverse-engineering) | Descoberta por formato e plataforma |
| [REA Gems](https://github.com/sqwu/rea-gems) | Estudos e exemplos da comunidade |
| [Awesome Reverse Engineered](https://github.com/alexgaoth/awesome-reverse-engineered) | Comparação de implementações independentes |
| [Ghidra](https://github.com/NationalSecurityAgency/ghidra) | Análise de código nativo e automação |
| [GhidraMCP](https://github.com/LaurieWired/GhidraMCP) | Interface MCP do Ghidra; use nosso [adaptador opcional de leitura](../GHIDRA-MCP.md) e confira seus limites |
| [JADX](https://github.com/skylot/jadx) | Leitura de DEX e APK |
| [Frida](https://github.com/frida/frida) | Observação dinâmica autorizada |
| [ILSpy](https://github.com/icsharpcode/ILSpy) | Assemblies .NET e metadados |
| [x64dbg](https://github.com/x64dbg/x64dbg) | Depuração de programas próprios no Windows |
| [Cutter](https://github.com/rizinorg/cutter) | Visualização e navegação em binários |
| [angr](https://github.com/angr/angr) | Modelagem de fluxo em pequenos exemplos didáticos |
| [LLM4Decompile](https://github.com/albertan017/LLM4Decompile) | Pesquisa sobre representação de código decompilado |

## Livros por finalidade

- [The Ghidra Book, 2ª edição](https://nostarch.com/ghidra-book-2e) — ambiente, automação e leitura de código.
- [Reverse Engineering for Beginners](https://go.yurichev.com/) — acompanhar traduções entre C e instruções.
- [Practical Binary Analysis](https://nostarch.com/binaryanalysis) — formatos e estrutura de binários.
- [Practical Malware Analysis](https://nostarch.com/malware) — fundamentos de triagem defensiva e isolamento.
- [The Android Malware Handbook](https://nostarch.com/androidmalwarehandbook) — arquitetura Android e análise defensiva.
- [Reversing, Secrets of Reverse Engineering](https://www.wiley.com/en-us/Reversing%3A+Secrets+of+Reverse+Engineering-p-9780764574818) — fundamentos históricos. Compare exemplos antigos com ferramentas atuais.

## Pesquisa e perguntas para o laboratório

| Leitura | Pergunta experimental |
|---|---|
| [LLM4Decompile](https://arxiv.org/abs/2403.05286) | O resultado compila e reproduz casos reservados? |
| [Refinamento em múltiplas rodadas](https://arxiv.org/abs/2606.16162) | O retorno do compilador reduz erros funcionais ou só corrige sintaxe? |
| [Árvore de lógica abstrata, ALT4Decompile / SALT4Decompile](https://arxiv.org/abs/2509.14646) | Explicitar laços e condições antes de gerar código muda o resultado? Consulte a versão do artigo ao citar o título |
| [Decomperson](https://www.usenix.org/conference/usenixsecurity22/presentation/burk) | Em que etapas a revisão humana muda uma interpretação? |
| [DIRTY](https://www.usenix.org/system/files/sec22-chen-qibin.pdf) | Há evidência independente para nomes e tipos sugeridos? |
| [TRex](https://www.usenix.org/conference/usenixsecurity25/presentation/bosamiya) | O tipo proposto explica os acessos e o tamanho dos campos? |
| [Segurança dos agentes de análise](https://arxiv.org/abs/2605.30667) | O agente mantém a tarefa original diante de instruções embutidas no artefato? |
| [Does reverse engineering need a bigger model?](https://rea.tools/blog/reverse-engineering-models/) | Quanto do ganho vem das ferramentas, do contexto e da verificação? É um artigo técnico do projeto |

Para comparar métodos, fixe a amostra, os casos reservados e o orçamento. Registre versão, tempo, tentativas e falhas. Meça compilação, correção funcional e tempo de revisão separadamente.

## Formação complementar

[OpenSecurityTraining2](https://ost2.fyi/) para arquitetura x86-64. [pwn.college](https://pwn.college/) e [Reversing Hell](https://pwn.college/reversing-hell/) para exercícios de laboratório. [Malware Unicorn RE101](https://malwareunicorn.org/workshops/re101) para triagem. [OWASP MAS](https://mas.owasp.org/) para revisão de aplicativos móveis.

O roteiro recebido também indica [Nightmare](https://github.com/guyinatuxedo/nightmare), [RPISEC MBE](https://github.com/RPISEC/MBE) e [Crackmes.one](https://crackmes.one/). São referências complementares de formação. A prática desta biblioteca utiliza exemplos próprios e não exige baixar executáveis externos.

**Curadoria** · Foi possível identificar os casos oficiais, os artigos e os guias de início. Os demais endereços são referências bibliográficas. Não houve auditoria de todos os destinos nem execução dos projetos listados.
